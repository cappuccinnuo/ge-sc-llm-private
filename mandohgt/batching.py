"""Training and evaluation of upstream's HGT models in batches of whole files.

Files share no edges and HGT normalises per node (``edge_softmax(norm_by='dst')``,
per-node LayerNorm), so running the model on the subgraph of a set of files gives
exactly those nodes' outputs of the whole-graph forward; the subgraph keeps every
relation type (``dgl.node_subgraph``), so the mean over relation types is unchanged
too. Each batch's loss is its share of the epoch's loss (sum over its training
nodes or contracts divided by their total), gradients accumulate over the batches,
and the optimiser and one-cycle scheduler step once per epoch, as upstream's
whole-graph step does. Results therefore match whole-graph training up to
floating-point order and the dropout masks, while peak memory follows the batch.

``batch_files=0`` puts every file in one batch: the whole-graph step on the files of
the split (equal to upstream's, whose forward also covers the other files' nodes).

``directional_reflection``: upstream's ``reflect_graph`` stores every edge's reverse
under the same edge type, which merges both directions into one relation whenever
source and target node types are equal. The directional option stores reverses under
``rev_<edge type>`` instead (applied to every variant alike).
"""
import contextlib
from collections import defaultdict

import torch
import torch.nn.functional as F

from mandohgt import config


@contextlib.contextmanager
def directional_reflection(enabled):
    """Temporarily replace upstream's reflect_graph while a model is constructed."""
    if not enabled:
        yield
        return
    from sco_models import model_hgt
    original = model_hgt.reflect_graph

    def reflect(nx_g_data):
        out = {}
        for (src, etype, dst), (u, v) in nx_g_data.items():
            for key, pair in (((src, etype, dst), (u, v)), ((dst, "rev_" + etype, src), (v, u))):
                if key in out:
                    out[key] = (torch.cat((out[key][0], pair[0])), torch.cat((out[key][1], pair[1])))
                else:
                    out[key] = pair
        return out

    model_hgt.reflect_graph = reflect
    try:
        yield
    finally:
        model_hgt.reflect_graph = original


class FileIndex:
    """Per source file: its global node ids and, per node type, its hetero ids. Nodes of the
    auxiliary types (``config.AUXILIARY_NODE_TYPES``) pass messages but are never scored."""

    def __init__(self, model, skip_types=config.AUXILIARY_NODE_TYPES):
        self.model = model
        self.global_ids = defaultdict(list)
        self.typed = defaultdict(lambda: defaultdict(list))
        self.scored = defaultdict(list)                 # nodes that count for metrics
        for node, data in model.nx_graph.nodes(data=True):
            f = data["source_file"]
            self.global_ids[f].append(node)
            self.typed[f][data["node_type"]].append(data["node_hetero_id"])
            if data["node_type"] not in skip_types:
                self.scored[f].append(node)

    def subgraph(self, files):
        import dgl
        graph = self.model.symmetrical_global_graph
        nodes = {}
        for ntype in graph.ntypes:
            ids = [i for f in files for i in self.typed[f].get(ntype, [])]
            nodes[ntype] = torch.tensor(ids, dtype=torch.long, device=graph.device)
        return dgl.node_subgraph(graph, nodes)

    def hidden(self, sg):
        """{ntype: (global ids, hidden)} for a subgraph, as upstream's forward computes it."""
        import dgl
        model = self.model
        h = {}
        for ntype in sg.ntypes:
            h[ntype] = F.gelu(model.adapt_ws[model.ntypes_dict[ntype]](sg.nodes[ntype].data["inp"]))
        for layer in model.gcs:
            h = layer(sg, h)
        out = {}
        for ntype, feature in h.items():
            hetero = sg.nodes[ntype].data[dgl.NID].tolist()
            ids = [model.node_ids_dict[ntype][i] for i in hetero]
            out[ntype] = (ids, feature)
        return out


def batches(files, size):
    files = sorted(files)
    return [files[i:i + size] for i in range(0, len(files), size)] if size else [files]


# --------------------------------------------------------------------------- line level

def node_logits(index, files, batch_size):
    """{global node id: logits row} for the files' nodes (batched forward)."""
    rows = {}
    for chunk in batches(files, batch_size):
        for ids, feature in index.hidden(index.subgraph(chunk)).values():
            logits = index.model.classify(feature)
            for i, node in enumerate(ids):
                rows[node] = logits[i]
    return rows


def node_backward(model, index, train_files, targets, batch_size):
    """One epoch's gradient: mean cross-entropy over the training files' nodes."""
    train_nodes = {n for f in train_files for n in index.scored[f]}
    total = len(train_nodes)
    for chunk in batches(train_files, batch_size):
        loss = None
        for ids, feature in index.hidden(index.subgraph(chunk)).values():
            keep = [i for i, n in enumerate(ids) if n in train_nodes]
            if keep:
                y = targets[[ids[i] for i in keep]]
                part = F.cross_entropy(model.classify(feature[keep]), y, reduction="sum")
                loss = part if loss is None else loss + part
        if loss is not None:                   # a batch without scored nodes adds nothing
            (loss / total).backward()


def train_node(model, index, train_files, targets, epochs, lr, max_lr, batch_size):
    """Upstream's line-level step (Adam, one-cycle, cross-entropy on training nodes)."""
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, max_lr=max_lr, total_steps=epochs)
    model.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        node_backward(model, index, train_files, targets, batch_size)
        optimizer.step()
        scheduler.step()
    return model


def scored_logits(model, index, test_files, batch_size):
    model.eval()
    with torch.no_grad():
        rows = node_logits(index, test_files, batch_size)
    nodes = [n for f in sorted(test_files) for n in index.scored[f]]
    return nodes, torch.stack([rows[n] for n in nodes])


def evaluate_node(model, index, test_files, targets, batch_size):
    nodes, logits = scored_logits(model, index, test_files, batch_size)
    return targets[nodes], logits


# --------------------------------------------------------------------------- contract level

def contract_embeddings(model, index, files, batch_size, differentiable, readout="all"):
    """Mean of each file's node embeddings (upstream's pooling, or the differentiable one),
    over all its nodes or, with ``readout="aligned"``, over its scored (V0-aligned) nodes:
    every node still passes messages, only the average leaves auxiliary nodes out."""
    pool = index.global_ids if readout == "all" else index.scored
    if readout not in ("all", "aligned"):
        raise ValueError(f"unknown readout {readout!r}")
    pooled = []
    for chunk in batches(files, batch_size):
        hidden = {}
        # upstream's pooling cuts the gradient before the HGT layers, so they need none
        with (contextlib.nullcontext() if differentiable else torch.no_grad()):
            parts = index.hidden(index.subgraph(chunk))
        for ids, feature in parts.values():
            for i, node in enumerate(ids):
                hidden[node] = feature[i]
        for f in chunk:
            mean = torch.stack([hidden[n] for n in pool[f]]).mean(0)
            pooled.append(mean if differentiable else mean.detach())
    return torch.stack(pooled)


def contract_backward(model, index, train_files, labels, batch_size, differentiable, readout="all"):
    """One epoch's gradient: mean cross-entropy over the training contracts."""
    train_files = sorted(train_files)
    for chunk in batches(train_files, batch_size):
        embedded = contract_embeddings(model, index, chunk, 0, differentiable, readout)
        y = torch.tensor([labels[f] for f in chunk], device=embedded.device)
        loss = F.cross_entropy(model.classify(embedded), y, reduction="sum") / len(train_files)
        loss.backward()


def train_contract(model, index, train_files, labels, epochs, lr, max_lr, batch_size, differentiable,
                   readout="all"):
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, max_lr=max_lr, total_steps=epochs)
    model.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        contract_backward(model, index, train_files, labels, batch_size, differentiable, readout)
        optimizer.step()
        scheduler.step()
    return model


def contract_logits(model, index, test_files, batch_size, differentiable, readout="all"):
    model.eval()
    with torch.no_grad():
        return model.classify(contract_embeddings(model, index, sorted(test_files), batch_size,
                                                  differentiable, readout))


def evaluate_contract(model, index, test_files, labels, batch_size, differentiable, readout="all"):
    test_files = sorted(test_files)
    logits = contract_logits(model, index, test_files, batch_size, differentiable, readout)
    y = torch.tensor([labels[f] for f in test_files], device=logits.device)
    return y, logits



# --------------------------------------------------------------------------- equivalence gate

def _gradients(model):
    """{name: gradient}; a parameter without one has a zero gradient. Newer PyTorch/DGL
    give an exactly zero gradient where older ones give none (a node type without
    training nodes): with the training files fixed for a run, such a parameter is zero
    in every epoch and Adam leaves it unchanged either way."""
    import torch
    return {n: (p.grad.detach().clone() if p.grad is not None else torch.zeros_like(p))
            for n, p in model.named_parameters()}


def check(model, level, labels, batch_size, differentiable=False):
    """Largest differences between whole-graph (upstream forward) and batched outputs and
    gradients, with dropout off. ``labels``: node targets (line) or {file: target}."""
    model.eval()
    index = FileIndex(model)
    files = sorted(labels) if level == "contract" else sorted(index.global_ids)
    train_files = files[: int(0.7 * len(files))]
    model.zero_grad()
    if level == "node":
        full = model()
        nodes = [n for f in files for n in index.scored[f]]
        train_nodes = [n for f in train_files for n in index.scored[f]]
        F.cross_entropy(full[train_nodes], labels[train_nodes]).backward()
        reference = _gradients(model)
        model.zero_grad()
        with torch.no_grad():
            rows = node_logits(index, files, batch_size)
        batched = torch.stack([rows[n] for n in nodes])
        full = full.detach()[nodes]
        node_backward(model, index, train_files, labels, batch_size)
    else:
        full, _ = model(files)
        y = torch.tensor([labels[f] for f in train_files], device=full.device)
        F.cross_entropy(full[: len(train_files)], y).backward()
        reference = _gradients(model)
        model.zero_grad()
        with torch.no_grad():
            batched = model.classify(contract_embeddings(model, index, files, batch_size, differentiable))
        full = full.detach()
        contract_backward(model, index, train_files, labels, batch_size, differentiable)
    gradients = _gradients(model)
    # relative to the largest whole-graph gradient: parameters whose gradient is ~0 (e.g.
    # relation_att at 1e-16) would otherwise turn rounding noise into large ratios
    scale = max(g.abs().max().item() for g in reference.values())
    gradient_gap = max((gradients[n] - reference[n]).abs().max().item() for n in reference) / scale
    return {"outputs": len(full), "batches": len(batches(files, batch_size)),
            "logit_max_abs_diff": (full - batched).abs().max().item(),
            "gradient_max_rel_diff": gradient_gap,
            "parameters_with_gradient": sum(bool(g.any()) for g in reference.values())}
