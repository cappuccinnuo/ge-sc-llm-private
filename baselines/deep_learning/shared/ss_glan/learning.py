"""Use the two pinned SS-GLAN classifiers on one outer training partition."""
import ast
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader


class GATConv(nn.Module):
    """The homogeneous, default-argument DGL GATConv used by GraphLSTM."""

    def __init__(self, in_feats, out_feats, num_heads):
        super().__init__()
        self.fc = nn.Linear(in_feats, out_feats * num_heads, bias=False)
        self.attn_l = nn.Parameter(torch.empty(1, num_heads, out_feats))
        self.attn_r = nn.Parameter(torch.empty_like(self.attn_l))
        self.bias = nn.Parameter(torch.zeros(num_heads * out_feats))
        for weight in (self.fc.weight, self.attn_l, self.attn_r):
            nn.init.xavier_normal_(weight, gain=nn.init.calculate_gain("relu"))

    def forward(self, graph, features):
        src, dst = graph.edges
        h = self.fc(features).view(len(features), *self.attn_l.shape[1:])
        left = (h * self.attn_l).sum(-1)
        right = (h * self.attn_r).sum(-1)
        scores = F.leaky_relu(left[src] + right[dst], negative_slope=.2)
        # Stable softmax over each destination's incoming edges, per head.
        peak = torch.zeros_like(left).scatter_reduce_(
            0, dst[:, None].expand_as(scores), scores.detach(), "amax", include_self=False)
        weights = (scores - peak[dst]).exp()
        total = torch.zeros_like(left).index_add_(0, dst, weights)
        messages = h[src] * (weights / total[dst]).unsqueeze(-1)
        return torch.zeros_like(h).index_add_(0, dst, messages) + self.bias.view_as(self.attn_l)


class GraphBatch:
    """Disjoint graphs and the two DGL readout operations used in the release."""

    def __init__(self, sizes, edges):
        self.sizes = sizes
        self.edges = edges
        self.ndata = {}

    def unbatch(self):
        return [SimpleNamespace(ndata={"h": h}) for h in self.ndata["h"].split(self.sizes)]

    @staticmethod
    def mean_nodes(graph, key):
        return graph.ndata[key].mean(0, keepdim=True)


def classifier(task, device, model_dim=600, graph_api=GraphBatch, conv=GATConv):
    """Load only class definitions and LR, skipping the release CLI and GPU override."""
    stem = {"line": "GraphLSTM", "contract": "GraphLSTMContract"}[task]
    path = Path(__file__).with_name("upstream") / "model" / (stem + ".py")
    tree = ast.parse(path.read_bytes(), filename=str(path))
    tree.body = [node for node in tree.body if isinstance(node, ast.ClassDef)
                 or (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                     and node.targets[0].id == "LR")]
    scope = dict(torch=torch, nn=nn, F=F, optim=torch.optim, device=device,
                 dgl=graph_api, dglnn=SimpleNamespace(GATConv=conv), __name__=stem)
    exec(compile(tree, str(path), "exec"), scope)
    return scope[stem + "Model"](input_dim=600, model_dim=model_dim, class_weight=[1., 1.])


def tensorize(vectors, slots, edges):
    """Average each node's clean lines. Empty bags represent unmapped nodes."""
    if (vectors.ndim != 2 or vectors.shape[1] != 600 or not len(vectors)
            or vectors.dtype != np.float32 or not np.isfinite(vectors).all() or not slots):
        raise ValueError("expected nonempty graph and finite 600-dimensional float32 rows")
    rows = torch.from_numpy(vectors)
    flat, offsets = [], []
    for group in slots:
        offsets.append(len(flat))
        flat.extend(group)
    if any(type(i) is not int or not 0 <= i < len(rows) for i in flat):
        raise ValueError("invalid zero-based node line")
    nodes = F.embedding_bag(torch.tensor(flat, dtype=torch.long), rows,
                            torch.tensor(offsets), mode="mean")
    if any(len(pair) != 2 or any(type(i) is not int or not 0 <= i < len(slots)
                                for i in pair) for pair in edges):
        raise ValueError("invalid directed edge")
    # dgl.add_self_loop appends one edge per node, keeping parallel edges.
    pairs = torch.tensor(edges, dtype=torch.long).reshape(-1, 2).T
    loops = torch.arange(len(slots)).expand(2, -1)
    return rows, nodes, torch.cat((pairs, loops), dim=1)


def batch(inputs, names, device):
    rows, nodes, edges = zip(*(inputs[name] for name in names))
    sizes = [len(x) for x in nodes]
    offsets = [0]
    for n in sizes[:-1]:
        offsets.append(offsets[-1] + n)
    joined = torch.cat([index + offset for index, offset in zip(edges, offsets)], dim=1)
    # Both release heads ignore src_mask. The contract head averages the entire
    # padded sequence, so held-out batch size and file order must stay fixed.
    return (pad_sequence(rows, batch_first=True).to(device), None,
            GraphBatch(sizes, joined.to(device)), torch.cat(nodes).to(device))


def fit_predict(task, train, test, targets, *, device, epochs=100, batch_size=4, seed=1,
                model_dim=600, epoch_hook=None):
    """Return positive probabilities only for held-out files, in supplied order."""
    if (task not in ("line", "contract") or epochs < 1 or batch_size < 1 or not train
            or set(train) & set(test) or set(targets) != set(train)):
        raise ValueError("invalid experiment settings or fold membership")
    inputs = {name: tensorize(*data) for name, data in train.items()}
    labels = {}
    for name, value in targets.items():
        shape = (len(inputs[name][0]),) if task == "line" else ()
        y = torch.as_tensor(value)
        if y.shape != shape or not ((y == 0) | (y == 1)).all():
            raise ValueError("expected binary training labels matching the task and input length")
        labels[name] = y.long()

    torch.manual_seed(seed)
    # The published print_result filenames use 600. parser1.py defaults to 640.
    runner = classifier(task, device, model_dim)
    loader = DataLoader(list(train), batch_size=batch_size, shuffle=True)
    runner.model.train()
    for epoch in range(1, epochs + 1):
        for names in loader:
            ys = [labels[name] for name in names]
            y = (pad_sequence(ys, batch_first=True, padding_value=-1)
                 if task == "line" else torch.stack(ys))
            runner.optimizer.zero_grad()
            logits = runner.model(*batch(inputs, names, device))
            loss = runner.criterion(logits, y.to(device))
            if not torch.isfinite(loss):
                raise FloatingPointError("nonfinite SS-GLAN loss")
            loss.backward()
            runner.optimizer.step()
        if epoch == 1 or epoch % 10 == 0:
            print(f"SS-GLAN {task} epoch {epoch}/{epochs}", flush=True)
        if epoch_hook is not None:
            epoch_hook(epoch)

    inputs.clear()
    result = {}
    runner.model.eval()
    with torch.no_grad():
        for names in DataLoader(list(test), batch_size=batch_size, shuffle=False):
            items = {name: tensorize(*test[name]) for name in names}
            logits = runner.model(*batch(items, names, device))
            if not torch.isfinite(logits).all():
                raise FloatingPointError("nonfinite SS-GLAN prediction")
            # Compare strictly to .5 at evaluation to preserve argmax ties.
            scores = logits.double().softmax(-1)[..., 1].cpu()
            for name, score in zip(names, scores):
                result[name] = (score[:len(items[name][0])].tolist()
                                if task == "line" else score.item())
    return result
