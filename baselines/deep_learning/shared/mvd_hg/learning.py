"""Fit one training partition and return only its held-out aggregate metrics."""
import gzip
import json
import random
from collections import OrderedDict, deque

import numpy as np
import torch
from gensim.models import Word2Vec

from .evaluation import score_fold
from .upstream import layers


def cutoff(probabilities, actual):
    """Upstream ascending unique[::4], maximize P+R+accuracy+F1, first tie wins."""
    p = np.asarray(probabilities, dtype=np.float32).reshape(-1)
    y = np.asarray(actual, dtype=np.int64).reshape(-1)
    if (p.size != y.size or not p.size or not np.isfinite(p).all()
            or not 0 < y.sum() < y.size or not np.isin(y, [0, 1]).all()):
        raise ValueError("threshold requires finite training probabilities and both labels")
    order = p.argsort(kind="stable")
    ordered = p[order]
    starts = np.flatnonzero(np.r_[True, ordered[1:] != ordered[:-1]])[::4]
    tp = np.cumsum(y[order][::-1])[::-1][starts]
    fp = p.size - starts - tp
    fn = y.sum() - tp
    tn = starts - fn
    # Match the precision of the upstream torch ratios.
    value = (tp / (tp + fp)).astype("float32")
    value += (tp / (tp + fn)).astype("float32")
    value += ((tp + tn) / p.size).astype("float32")
    value += (2 * tp / (2 * tp + fp + fn + 1e-8)).astype("float32")
    return float(ordered[starts[value.argmax()]])


def read_graph(work, key):
    with gzip.open(work / "graphs" / (key + ".json.gz"), "rb") as stream:
        doc = json.load(stream)
    if doc["key"] != key:
        raise ValueError("graph key mismatch")
    return doc


def sentences(graph):
    """BFS followed by stack-order DFS, including the upstream synthetic nodes."""
    children = [[] for _ in graph["tokens"]]
    for source, target in graph["edges"][0]:
        children[source].append(target)
    for depth in (False, True):
        queue = deque([graph["root"]])
        tokens = []
        while queue:
            n = queue.pop() if depth else queue.popleft()
            tokens.extend(graph["tokens"][n])
            queue.extend(children[n])
        yield tokens


def embeddings(train, work, index, seed):
    class Corpus:
        def __iter__(self):
            for name in train:
                yield from sentences(read_graph(work, index[name]["key"]))

    vectors = Word2Vec(sentences=Corpus(), vector_size=300, workers=1, sg=1,
                       min_count=1, seed=seed, epochs=5).wv
    return vectors.key_to_index, torch.from_numpy(vectors.vectors)


def tensorize(rec, table, task):
    ids, vectors = table
    # Held-out words absent from the training vocabulary contribute zero.
    offsets, word_ids = [], []
    for parts in rec["tokens"]:
        offsets.append(len(word_ids))
        word_ids.extend(ids[word] for word in parts if word in ids)
    x = torch.nn.functional.embedding_bag(torch.tensor(word_ids, dtype=torch.long),
                                          vectors, torch.tensor(offsets), mode="sum")
    blocks = [torch.tensor(pairs, dtype=torch.long).reshape(-1, 2) for pairs in rec["edges"]]
    edge = torch.cat(blocks).t().contiguous()
    rel = torch.cat([torch.full((len(b),), i, dtype=torch.long) for i, b in enumerate(blocks)])
    if task == "line":
        groups = torch.tensor(rec["lines"], dtype=torch.long) - 1
        size = rec["nlines"]
    else:
        groups = torch.tensor(rec["owners"], dtype=torch.long)
        size = int(groups.max()) + 1
    if size < 1 or int(groups.max()) >= size:
        raise ValueError("bad pooling geometry")
    return x, edge, rel, groups, size


def pool(x, groups, size, task):
    # Never allow an unowned node (-1) to wrap around to the last row.
    keep = groups >= 0
    owner = groups[keep]
    counts = x.new_zeros(size).index_add_(0, owner, x.new_ones(owner.shape))
    pooled = x.new_zeros(size, x.size(1)).index_add_(0, owner, x[keep])
    means = pooled / counts.clamp_min(1).unsqueeze(1)
    return means.mean(0, keepdim=True) if task == "contract" else means


def forward(model, batch, task, device):
    x, edge, rel, groups = (v.to(device) for v in batch[:4])
    for layer in (model.RGCNconv1, model.RGCNconv2, model.RGCNconv3, model.RGCNconv4):
        x = model.relu(model.dropout(layer(x, edge, rel)))
    result = pool(x, groups, batch[4], task)
    return model.sigmoid(model.final_Linear(result)).flatten()


def targets(task, label, nlines):
    if task == "contract":
        return torch.tensor([label], dtype=torch.float32)
    if not label or min(label) < 1 or max(label) > nlines:
        raise ValueError("line outside input")
    y = torch.zeros(nlines)
    y[torch.tensor(label, dtype=torch.long) - 1] = 1
    return y


class Cache:
    """Bound host tensors per training fold. Do not retain trainable weights."""
    def __init__(self, work, index, table, task, capacity):
        self.work, self.index, self.table, self.task = work, index, table, task
        self.cache, self.size, self.limit = OrderedDict(), 0, capacity * 1024**2

    def __call__(self, name):
        entry = self.index[name]
        key = entry["key"]
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key][0]
        rec = read_graph(self.work, key)
        if rec["nlines"] != entry["nlines"]:
            raise ValueError("cached graph has different physical row count")
        batch = tensorize(rec, self.table, self.task)
        cost = sum(v.element_size() * v.numel() for v in batch[:4])
        while self.cache and self.size + cost > self.limit:
            self.size -= self.cache.popitem(last=False)[1][1]
        if cost <= self.limit:
            self.cache[key] = (batch, cost)
            self.size += cost
        return batch


def train_epoch(model, names, labels, cache, task, optimizer, device, keep_scores):
    model.train()
    width = 1 if task == "contract" else 32
    predictions, truth = [], []
    for start in range(0, len(names), width):
        batch = names[start:start + width]
        denominator = sum(labels[name].numel() for name in batch)
        optimizer.zero_grad(set_to_none=True)
        # Sum per-file losses with the concatenated batch denominator. Free each
        # file's autograd graph immediately, preserving the single optimizer step.
        for name in batch:
            p = forward(model, cache(name), task, device)
            y = labels[name]
            loss = torch.nn.functional.binary_cross_entropy(p, y.to(device), reduction="sum")
            (loss / denominator).backward()
            if keep_scores:
                predictions.append(p.detach().cpu().numpy())
                truth.append(y.numpy())
        optimizer.step()
    if keep_scores:
        return cutoff(np.concatenate(predictions), np.concatenate(truth))


def fit(bench, category, task, fold, work, index, files, device, epochs, cache_mb):
    seed = 1
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    examples = bench.training_examples(category, task, fold)
    inputs = bench.test_inputs(category, task, fold)
    labels = {s.name: targets(task, y, index[s.name]["nlines"]) for s, y in examples
              if index[s.name]["status"] == "ok"}
    train = list(labels)
    random.Random(seed).shuffle(train)
    if not train or set(train).intersection(s.name for s in inputs):
        raise ValueError("empty training set or fold leakage")
    table = embeddings(train, work, index, seed)
    cache = Cache(work, index, table, task, cache_mb)
    model = layers(work / "upstream", task, device)
    if task == "contract":
        optimizer = torch.optim.SGD(model.parameters(), lr=.005, weight_decay=.005)
    else:
        optimizer = torch.optim.Adam(model.parameters(), lr=.005)
    for epoch in range(1, epochs + 1):
        for group in optimizer.param_groups:
            group["lr"] = .005 * .75 ** (epoch // 10)
        threshold = train_epoch(model, train, labels, cache, task, optimizer, device, epoch == epochs)
        if epochs > 1 and (epoch == 1 or epoch % 10 == 0):
            print(f"{category} {task} fold {fold} epoch {epoch}/{epochs}", flush=True)
    decisions = {}
    model.eval()
    with torch.no_grad():
        for source in inputs:
            name = source.name
            if index[name]["status"] != "ok":
                continue
            p = forward(model, cache(name), task, device)
            if not torch.isfinite(p).all():
                raise FloatingPointError("nonfinite test prediction")
            if task == "contract":
                decisions[name] = bool((p >= threshold).item())
            else:
                decisions[name] = (p >= threshold).nonzero().flatten().tolist()
    result = score_fold(bench, category, task, fold, decisions, index, files)
    return dict(result, threshold=threshold, training_files=len(train),
                training_excluded=len(examples) - len(train), vocabulary_size=len(table[0]))
