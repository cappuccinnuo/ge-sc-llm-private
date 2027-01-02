"""MRN-GCN for the shared contract benchmark (Liu et al., JSS 204, 111775).

Inputs are integer MRFGs and a call graph per file. No label, category, file
name or split is passed to the network. See UPSTREAM.md for interpretation
of the paper where it differs from the authors' experimental scripts.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.checkpoint import checkpoint

WIDTH = 64
CHANNELS = 8
LAYERS = 16
HEADS = 4
TOP_K = 16
DROPOUT = .2


@dataclass(frozen=True)
class _Graph:
    nodes: np.ndarray
    edges: np.ndarray
    calls: np.ndarray
    sizes: np.ndarray
    counts: np.ndarray


def prepare_graph(graph):
    """Validate local endpoints before adding offsets. Cache per fold if desired."""
    functions = graph["functions"]
    if not functions or any(not f["nodes"] for f in functions):
        raise ValueError("empty contract or function")
    sizes = np.array([len(f["nodes"]) for f in functions], dtype=np.int64)
    counts = np.array([len(f["edges"]) for f in functions], dtype=np.int64)
    nodes = np.concatenate([f["nodes"] for f in functions])
    edges = np.asarray([e for f in functions for e in f["edges"]], dtype=np.int64).reshape(-1, 4)
    calls = np.asarray(graph["calls"], dtype=np.int64).reshape(-1, 2).copy()
    if nodes.dtype.kind not in "iu" or nodes.ndim != 1 or (nodes < 0).any():
        raise ValueError("expected nonnegative node IDs")
    if (calls < 0).any() or (calls >= len(functions)).any():
        raise ValueError("call outside its contract")
    if ((edges[:, :3] < 0).any() or (edges[:, 3] < -1).any() or
            (edges[:, :2] >= np.repeat(sizes, counts)[:, None]).any()):
        raise ValueError("invalid MRFG edge")
    edges[:, :2] += np.repeat(sizes.cumsum() - sizes, counts)[:, None]
    # The source adapter supplies these loops. Complete a missing diagonal
    # for edgeless input without doubling a supplied self connection.
    loop = calls[calls[:, 0] == calls[:, 1], 0]
    missing = np.flatnonzero(np.bincount(loop, minlength=len(sizes)) == 0)
    if missing.size:
        calls = np.vstack((calls, np.column_stack((missing, missing))))
    return _Graph(nodes.astype(np.int64, copy=False), edges, calls, sizes, counts)


@dataclass(frozen=True)
class _Functions:
    nodes: torch.Tensor
    edges: torch.Tensor
    function: torch.Tensor
    sizes: torch.Tensor


@dataclass(frozen=True)
class Batch:
    blocks: tuple[_Functions, ...]
    calls: torch.Tensor
    degree: torch.Tensor
    contract: torch.Tensor
    n_contracts: int


def pack(graphs, device, *, block_nodes=None):
    """Batch disjoint contracts. Chunk only between independent function graphs.

    The call graph and the loss are applied after reassembly. The grouping
    therefore changes neither a contract's context nor the optimizer batch.
    """
    rows = [g if isinstance(g, _Graph) else prepare_graph(g) for g in graphs]
    if not rows:
        raise ValueError("empty batch")
    device = torch.device(device)
    limit = block_nodes or (32768 if device.type == "cuda" else 4096)
    if limit < 1:
        raise ValueError("block_nodes must be positive")

    def tensor(x):
        return torch.from_numpy(np.ascontiguousarray(x)).to(device)

    sizes = np.concatenate([g.sizes for g in rows])
    nodes = np.concatenate([g.nodes for g in rows])
    edges = np.concatenate([g.edges for g in rows])
    calls = np.concatenate([g.calls for g in rows])
    functions = [len(g.sizes) for g in rows]
    n = f = c = e = 0
    for g in rows:
        edges[e:e + len(g.edges), :2] += n
        calls[c:c + len(g.calls)] += f
        n, f = n + len(g.nodes), f + len(g.sizes)
        c, e = c + len(g.calls), e + len(g.edges)

    node_ptr = np.r_[0, sizes.cumsum()]
    edge_ptr = np.r_[0, np.concatenate([g.counts for g in rows]).cumsum()]
    blocks = []
    lo = 0
    while lo < len(sizes):
        hi = max(lo + 1, min(
            np.searchsorted(node_ptr, node_ptr[lo] + limit, side="right") - 1,
            np.searchsorted(edge_ptr, edge_ptr[lo] + 4 * limit, side="right") - 1))
        local = edges[edge_ptr[lo]:edge_ptr[hi]]
        local[:, :2] -= node_ptr[lo]
        owner = np.repeat(np.arange(hi - lo), sizes[lo:hi])
        blocks.append(_Functions(tensor(nodes[node_ptr[lo]:node_ptr[hi]]),
                                 tensor(local.T), tensor(owner), tensor(sizes[lo:hi])))
        lo = hi
    degree = np.bincount(calls[:, 1], minlength=len(sizes))
    return Batch(tuple(blocks), tensor(calls.T), tensor(degree[:, None]),
                 tensor(np.repeat(np.arange(len(rows)), functions)), len(rows))


class EdgeConv(nn.Module):
    """Sparse channel form of Eqs. 2–4 with normalization per receiving node.

    A single XW is shared by P edge channels. A learned scalar score on
    concatenated endpoints reweights each channel's previous coefficient.
    Keep log coefficients to avoid 16 successive unbounded products.
    """

    def __init__(self):
        super().__init__()
        d = WIDTH // CHANNELS
        self.project = nn.Linear(WIDTH, d, bias=False)
        self.score = nn.Linear(2 * d, 1, bias=False)
        nn.init.kaiming_normal_(self.project.weight, nonlinearity="relu")

    def forward(self, x, log_edge, src, dst):
        h = self.project(x)
        # Apply the two halves of the same linear form before gathering.
        left, right = F.linear(h, self.score.weight.view(2, -1)).unbind(1)
        z = log_edge + F.leaky_relu(left[dst] + right[src], .2)[:, None]
        peak = z.new_zeros((len(h), CHANNELS))
        peak.scatter_reduce_(0, dst[:, None].expand_as(z), z.detach(), "amax", include_self=False)
        shifted = z - peak[dst]
        norm = torch.zeros_like(peak).index_add_(0, dst, shifted.exp())
        log_coeff = shifted - norm[dst].log()
        messages = log_coeff.exp()[:, :, None] * h[src, None, :]
        summed = x.new_zeros(x.shape).index_add_(0, dst, messages.flatten(1))
        return F.relu(summed), log_coeff


def sort_pool(x, function, sizes):
    """DGL SortPooling order. Break equal node maxima by original node order."""
    rank = x.detach().amax(1).argsort(descending=True, stable=True)
    order = rank[function[rank].argsort(stable=True)]
    col = torch.arange(TOP_K, device=x.device)
    idx = (sizes.cumsum(0) - sizes)[:, None] + col
    chosen = order[idx.clamp_max(len(x) - 1)]
    sorted_nodes = x[chosen].sort(dim=-1, stable=True).values
    return sorted_nodes.masked_fill((col >= sizes[:, None])[:, :, None], 0.).flatten(1)


def call_mean(x, calls, degree):
    """D^-1 A X, where A[destination, source] includes the self loops."""
    src, dst = calls.unbind(0)
    return torch.zeros_like(x).index_add_(0, dst, x[src]) / degree


def contract_logits(logits, contract, count):
    """A file is positive if any function is positive. Only file labels supervise."""
    margin = logits[:, 1] - logits[:, 0]
    pooled = margin.new_zeros(count).scatter_reduce_(0, contract, margin, "amax", include_self=False)
    return torch.stack((torch.zeros_like(pooled), pooled), dim=1)


class MRNGCN(nn.Module):
    """Nested encoder with an existential contract readout."""

    def __init__(self, num_nodes, num_relations):
        super().__init__()
        self.nodes = nn.Embedding(num_nodes, WIDTH)
        self.relations = nn.Embedding(num_relations, CHANNELS)
        self.register_buffer("frequencies", 10000. ** (-torch.arange(0, CHANNELS, 2) / CHANNELS))
        self.convs = nn.ModuleList(EdgeConv() for _ in range(LAYERS))
        self.attention = nn.MultiheadAttention(WIDTH, HEADS, batch_first=True)
        depth = WIDTH * LAYERS
        self.merge = nn.Sequential(nn.Linear(depth, WIDTH), nn.GELU(),
                                   nn.Linear(WIDTH, depth), nn.GELU(),
                                   nn.Linear(depth, WIDTH), nn.ReLU())
        self.outer = nn.ModuleList([nn.Linear(WIDTH * TOP_K, WIDTH, bias=False),
                                    nn.Linear(WIDTH, WIDTH, bias=False)])
        self.head = nn.Sequential(nn.Linear(WIDTH, WIDTH), nn.ReLU(), nn.Dropout(DROPOUT),
                                  nn.Linear(WIDTH, WIDTH), nn.ReLU(), nn.Dropout(DROPOUT),
                                  nn.Linear(WIDTH, 2))

    def edge_prior(self, relation, position):
        phase = position[:, None] * self.frequencies
        pe = torch.stack((phase.sin(), phase.cos()), dim=-1).flatten(1)
        return self.relations(relation) + pe.masked_fill((position < 0)[:, None], 0.)

    def _read_depth(self, history):
        # Each node attends only to its own 16 layer outputs (Eq. 5).
        attended, _ = self.attention(history, history, history, need_weights=False)
        return self.merge(attended.flatten(1))

    def _functions(self, block):
        src, dst, relation, position = block.edges.unbind()
        log_edge = self.edge_prior(relation, position)
        x = F.relu(self.nodes(block.nodes))
        states = []
        for layer in self.convs:
            x, log_edge = layer(x, log_edge, src, dst)
            states.append(x)
        # Cap the SDPA batch dimension even for a single very large function.
        history = torch.stack(states, dim=1)
        x = torch.cat([self._read_depth(h) for h in history.split(32768)])
        return sort_pool(x, block.function, block.sizes)

    def forward(self, batch):
        vectors = []
        for block in batch.blocks:
            # No stochastic layer precedes the classifier. Recompute whole
            # functions on backward, retaining only their pooled vectors.
            if torch.is_grad_enabled() and len(batch.blocks) > 1:
                v = checkpoint(self._functions, block, use_reentrant=False, preserve_rng_state=False)
            else:
                v = self._functions(block)
            vectors.append(v)
        x = torch.cat(vectors)
        for layer in self.outer:
            x = F.relu(call_mean(layer(x), batch.calls, batch.degree))
        return contract_logits(self.head(x), batch.contract, batch.n_contracts)
