"""One MV-SCVD view. Only training graphs determine the metapath vocabulary.

Reference: Xiguo-Gu/MV-SCVD 2b58b6db, graph_utils.py and model_hetero.py.
Supports are disjoint across files. Large Boolean adjacency products are
evaluated in row blocks instead of storing the full two-hop projection.
"""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass, replace

import numpy as np
import torch
from scipy.sparse import csr_matrix
from torch import nn
from torch.nn import functional as F
from torch.utils.checkpoint import checkpoint


# Limit the number of edges whose 256-wide messages coexist. A single
# destination with more neighbors than this gets its own block.
_BLOCK = 16384
_EXPAND = 65536


def _relations(view):
    types = view["nodes"]
    n = len(types)
    if any(not isinstance(t, str) or not t for t in types):
        raise ValueError("expected nonempty node type strings")
    for i, j, rel in view["edges"]:
        if not (0 <= i < n and 0 <= j < n and isinstance(rel, str) and rel):
            raise ValueError("invalid relation or endpoint")
        # reflect_graph: retain the label in the reverse direction.
        yield (types[i], rel, types[j]), i, j
        yield (types[j], rel, types[i]), j, i


def _vocabulary(train_views):
    by_type = defaultdict(set)
    for view in train_views:
        for (a, r, b), _, _ in _relations(view):
            by_type[a, b].add(r)
    # A self-typed relation also supplies a one-hop path in get_length_2_metapath.
    paths = []
    for (a, b), labels in by_type.items():
        for r in labels:
            if a == b:
                paths.append((a, r, b, ""))
            for s in labels:
                if (a, r, b) != (b, s, a):
                    paths.append((a, r, b, s))
    return tuple(sorted(paths))


def _initial(view, counts, seed, dim, record_id):
    """Reproduce the *distribution* of the released MetaPath2Vec readout.

    Upstream materializes PyG's initial N(0,1) embedding once per path and
    immediately averages, without a skip-gram update. The mean of k such
    independent draws is N(0,1/k). Distinct files get distinct node rows
    even if they share a cached graph. Use the opaque benchmark ID only
    to select a reproducible stream, independent of packing or fold order.
    """
    types = view["nodes"]
    stream = hashlib.sha256(f"mv-scvd-v2/{seed}/{record_id}".encode()).digest()
    rng = torch.Generator().manual_seed(int.from_bytes(stream[:8], "little"))
    scale = torch.tensor([counts[t] ** -.5 if counts[t] else 0. for t in types])
    return torch.randn(len(types), dim, generator=rng) * scale[:, None]


def _adj(rows, cols, shape):
    return csr_matrix((np.ones(len(rows), dtype=bool), (rows, cols)), shape=shape)


def _support(first, second):
    """Return active nodes and a destination-by-source Boolean product."""
    if second is None:
        ids, ij = np.unique(first.ravel(), return_inverse=True)
        i, j = ij.reshape(-1, 2).T
        return ids, _adj(j, i, (len(ids), len(ids))), None
    mid = np.intersect1d(first[:, 1], second[:, 1])
    if not mid.size:
        return None
    if first is not second:
        first = first[np.isin(first[:, 1], mid)]
        second = second[np.isin(second[:, 1], mid)]
    ids = np.union1d(first[:, 0], second[:, 0])
    left = _adj(np.searchsorted(ids, second[:, 0]), np.searchsorted(mid, second[:, 1]),
                (len(ids), len(mid)))
    right = _adj(np.searchsorted(mid, first[:, 1]), np.searchsorted(ids, first[:, 0]),
                 (len(mid), len(ids)))
    return ids, left, right


def _pairs(matrix):
    matrix.sort_indices()
    rows = np.repeat(np.arange(matrix.shape[0]), np.diff(matrix.indptr))
    return np.stack([matrix.indices, rows]).astype(np.int64, copy=False)


def _ranges(cost):
    limits = np.cumsum(cost, dtype=np.int64)
    start = 0
    while start < len(limits):
        before = limits[start - 1] if start else 0
        end = int(np.searchsorted(limits, before + _BLOCK, side="right"))
        end = max(start + 1, end)
        yield start, end
        start = end


@dataclass(frozen=True)
class _Edges:
    start: int
    stop: int
    # Explicit edges use local destination indices and global source indices.
    edges: torch.Tensor | None = None
    # Implicit blocks share the two CPU sparse matrices.
    factors: tuple | None = None

    def pairs(self, device):
        if self.edges is not None:
            return self.edges
        left, right, base = self.factors
        ij = _pairs(left[self.start - base:self.stop - base] @ right)
        ij[0] += base
        return torch.from_numpy(ij).to(device)


class _Projection:
    """Combine small paths into contiguous blocks and stream very large paths."""
    def __init__(self):
        self.blocks = []
        self.size = self.base = 0
        self.pending = []

    def flush(self):
        if not self.pending:
            return
        ij = np.concatenate(self.pending, axis=1)
        cost = np.bincount(ij[1] - self.base, minlength=self.size - self.base)
        offset = 0
        for lo, hi in _ranges(cost):
            n = int(cost[lo:hi].sum())
            part = ij[:, offset:offset + n].copy()
            part[1] -= self.base + lo
            self.blocks.append(_Edges(self.base + lo, self.base + hi,
                                      edges=torch.from_numpy(part)))
            offset += n
        self.base = self.size
        self.pending.clear()

    def add(self, left, right):
        if right is not None:
            # Number of walks upper-bounds unique reachable pairs.
            cost = left @ np.diff(right.indptr).astype(np.int64)
            if cost.sum() > _EXPAND:
                self.flush()
                for lo, hi in _ranges(cost):
                    self.blocks.append(_Edges(self.size + lo, self.size + hi,
                                              factors=(left, right, self.size)))
                self.size += left.shape[0]
                self.base = self.size
                return
            left = left @ right
        self.pending.append(_pairs(left) + self.size)
        self.size += left.shape[0]


@dataclass(frozen=True)
class ViewBatch:
    x: torch.Tensor
    nodes: torch.Tensor
    owner: torch.Tensor
    weight: torch.Tensor
    present: torch.Tensor
    path_ids: torch.Tensor
    sizes: tuple
    blocks: tuple

    def to(self, device):
        tensors = (self.x, self.nodes, self.owner, self.weight, self.present, self.path_ids)
        blocks = tuple(replace(b, edges=b.edges.to(device)) if b.edges is not None else b
                       for b in self.blocks)
        return ViewBatch(*(v.to(device) for v in tensors), self.sizes, blocks)


class ViewEncoder(nn.Module):
    """A fold-local GAT per metapath, followed by the binary graph head."""
    def __init__(self, train_views, gradient="connected", seed=1, *,
                 in_features=128, heads=8, width=32, dropout=.6):
        super().__init__()
        if gradient not in ("connected", "detached"):
            raise ValueError("expected connected or detached")
        self.paths = _vocabulary(train_views)
        self.counts = Counter(path[0] for path in self.paths)
        self.gradient = gradient
        self.seed = int(seed)
        self.in_features = in_features
        self.heads, self.width = heads, width
        self.out_features = heads * width
        self.dropout = dropout
        p = len(self.paths)
        # Each HANLayer in the release has a single path. SemanticAttention
        # softmax over that singleton is identically one.
        self.proj = nn.Parameter(torch.empty(p, self.out_features, in_features))
        self.left = nn.Parameter(torch.empty(p, heads, width))
        self.right = nn.Parameter(torch.empty(p, heads, width))
        self.bias = nn.Parameter(torch.zeros(p, self.out_features))
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(self.seed)
            for i in range(p):
                nn.init.xavier_normal_(self.proj[i], gain=2 ** .5)
                nn.init.xavier_normal_(self.left[i:i + 1], gain=2 ** .5)
                nn.init.xavier_normal_(self.right[i:i + 1], gain=2 ** .5)
            self.classify = nn.Linear(self.out_features, 2)

    def pack(self, views, *, record_ids):
        """Pack files in supplied order. No observed vocabulary is updated here."""
        edges = defaultdict(list)
        features, owners, factors, present = [], [], [], []
        offset = 0
        for file_id, (view, record_id) in enumerate(zip(views, record_ids, strict=True)):
            types = view["nodes"]
            for rel, i, j in _relations(view):
                edges[rel].append((offset + i, offset + j))
            features.append(_initial(view, self.counts, self.seed, self.in_features, record_id))
            within = Counter(types)
            owners.extend([file_id] * len(types))
            factors.extend(1. / (within[t] * self.counts[t]) if self.counts[t] else 0.
                           for t in types)
            present.append([1. / self.counts[t] if t in within else 0.
                            for t, *_ in self.paths])
            offset += len(types)
        if not features:
            raise ValueError("empty batch")
        edges = {k: np.asarray(v, dtype=np.int64) for k, v in edges.items()}
        projection = _Projection()
        nodes, sizes = [], []
        for p, (a, r, b, s) in enumerate(self.paths):
            if (a, r, b) not in edges or (s and (a, s, b) not in edges):
                continue
            support = _support(edges[a, r, b], edges[a, s, b] if s else None)
            if support is None:
                continue
            ids, left, right = support
            nodes.append(ids)
            sizes.append((p, len(ids)))
            projection.add(left, right)
        projection.flush()
        ids = np.concatenate(nodes) if nodes else np.empty(0, dtype=np.int64)
        path_ids = np.repeat([p for p, _ in sizes], [n for _, n in sizes]).astype(np.int64)
        return ViewBatch(torch.cat(features), torch.from_numpy(ids),
                         torch.from_numpy(np.asarray(owners, dtype=np.int64)[ids]),
                         torch.from_numpy(np.asarray(factors, dtype=np.float32)[ids, None]),
                         torch.tensor(present, dtype=torch.float32),
                         torch.from_numpy(path_ids), tuple(sizes), tuple(projection.blocks))

    def _aggregate(self, z, left, right, block):
        src, dst = block.pairs(z.device).unbind(0)
        score = F.leaky_relu(left[src] + right[block.start:block.stop][dst], .2)
        peak = score.new_zeros((block.stop - block.start, self.heads))
        peak.scatter_reduce_(0, dst[:, None].expand_as(score), score.detach(),
                             "amax", include_self=False)
        weights = (score - peak[dst]).exp()
        denom = torch.zeros_like(peak).index_add_(0, dst, weights)
        alpha = F.dropout(weights / denom[dst], self.dropout, self.training)
        messages = z[src] * alpha[..., None]
        return messages.new_zeros((*peak.shape, self.width)).index_add_(0, dst, messages)

    def _encode(self, batch):
        # DGL GATConv adds its trainable bias even for zero in-degree nodes.
        # Start with that baseline for *all* paths and add active-node deltas.
        base = F.elu(self.bias)
        h = batch.present @ base
        if not batch.sizes:
            return h
        x = F.dropout(batch.x[batch.nodes], self.dropout, self.training)
        rows = x.split([n for _, n in batch.sizes])
        params = self.proj.unbind()
        z = torch.cat([F.linear(row, params[p]) for row, (p, _) in zip(rows, batch.sizes)])
        z = z.view(-1, self.heads, self.width)
        left = (z * self.left[batch.path_ids]).sum(-1)
        right = (z * self.right[batch.path_ids]).sum(-1)
        # Keep the projected activations. Recreate large edge messages and
        # any lazy Boolean product during backward, preserving dropout masks.
        chunks = []
        for block in batch.blocks:
            if torch.is_grad_enabled() and len(batch.blocks) > 1:
                out = checkpoint(self._aggregate, z, left, right, block, use_reentrant=False)
            else:
                out = self._aggregate(z, left, right, block)
            chunks.append(out)
        y = torch.cat(chunks).flatten(1)
        delta = F.elu(y + self.bias[batch.path_ids]) - base[batch.path_ids]
        return h.index_add(0, batch.owner, delta * batch.weight)

    def forward(self, batch):
        # Same numeric pooling in both arms. The released tolist()/tensor()
        # cuts autograd exactly here. Keep its trainable linear head.
        if self.gradient == "detached":
            with torch.no_grad():
                h = self._encode(batch)
        else:
            h = self._encode(batch)
        return self.classify(h), h
