"""Static, per-fit batches for the two ordinary HGT layers of the Stage 2 pilot.

A relation is a canonical (source type, edge name, destination type) triple. Each
keeps its own weights, softmax and contribution to the cross-relation mean.
Only topology, fixed features and indexing plans may survive between epochs.
"""
from collections import Counter, defaultdict

import numpy as np
import torch


class Plan:
    """Compile a DGL induced subgraph once. No dense [relations, nodes] table."""

    def __init__(self, g, attr):
        self.types = tuple(g.ntypes)
        self.sizes = tuple(g.num_nodes(nt) for nt in self.types)
        self.n = sum(self.sizes)
        offsets = dict(zip(self.types, np.cumsum((0,) + self.sizes[:-1])))
        keys = g.canonical_etypes
        counts = Counter(key[2] for key in keys)
        self.den = torch.cat([torch.full((size, 1), max(1, counts[nt]), dtype=torch.float32,
                                         device=g.device) for nt, size in zip(self.types, self.sizes)])
        # Concatenate on the device before copying endpoints to the CPU for sorting.
        # All DGL edge features are read in the same EID order.
        active = [(i, key, g.num_edges(key)) for i, key in enumerate(keys) if g.num_edges(key)]
        self.buckets = []
        self.source_types = {key[0] for _, key, _ in active}
        self.dest_types = {key[2] for _, key, _ in active}
        if not active:
            return
        ends = [g.edges(etype=key, order="eid") for _, key, _ in active]
        self.u = torch.cat([g.edges[key].data["u"] for _, key, _ in active]) if attr else None
        lengths = [m for _, _, m in active]
        rel = np.repeat([i for i, _, _ in active], lengths)
        src, dst = (torch.cat(side).cpu().numpy() for side in zip(*ends))
        src = src + np.repeat([offsets[k[0]] for _, k, _ in active], lengths)
        dst = dst + np.repeat([offsets[k[2]] for _, k, _ in active], lengths)

        def ids(a):
            return torch.as_tensor(a, dtype=torch.long, device=g.device)

        self.rel, self.dst = ids(rel), ids(dst)
        groups, inverse = np.unique(rel * self.n + dst, return_inverse=True)
        self.group, self.groups = ids(inverse), len(groups)
        # A source may have many outgoing edges of one relation. Transform it
        # just once for that relation. Bucket by power of two so the padding
        # stays below one extra row per live row across the batch.
        pairs, inverse = np.unique(rel * self.n + src, return_inverse=True)
        rid, starts, sizes = np.unique(pairs // self.n, return_index=True, return_counts=True)
        by_width = defaultdict(list)
        for r, start, size in zip(rid, starts, sizes):
            by_width[1 << (int(size) - 1).bit_length()].append((r, start, size))
        slot = np.empty(len(pairs), dtype=np.int64)
        offset = 0
        for width, rows in sorted(by_width.items()):
            table = np.zeros((len(rows), width), dtype=np.int64)
            for j, (r, start, size) in enumerate(rows):
                table[j, :size] = pairs[start:start + size] % self.n
                slot[start:start + size] = offset + j * width + np.arange(size)
            self.buckets.append((ids([r for r, _, _ in rows]), ids(table.ravel()), width))
            offset += table.size
        self.edge_slot = ids(slot[inverse])

    def aggregate(self, layer, h):
        """One type projection per active type, batched relation matrices, grouped edge softmax."""
        if not self.buckets:
            return {nt: torch.zeros_like(h[nt]) for nt in self.types}
        heads, dim, d = layer.heads, layer.dim, layer.d_k
        keys, values, queries = [], [], []
        for nt in self.types:
            i, x = layer.ntypes[nt], h[nt]
            keys.append(layer.k_linears[i](x) if nt in self.source_types else torch.zeros_like(x))
            values.append(layer.v_linears[i](x) if nt in self.source_types else torch.zeros_like(x))
            queries.append(layer.q_linears[i](x) if nt in self.dest_types else torch.zeros_like(x))
        kv = torch.cat((torch.cat(keys), torch.cat(values)), dim=1)
        q = torch.cat(queries).index_select(0, self.dst).view(-1, heads, d)
        matrices = torch.cat((layer.relation_att, layer.relation_msg), dim=1)
        transformed = []
        for relations, source, width in self.buckets:
            x = kv.index_select(0, source).view(-1, width, 2 * heads, d)
            weights = matrices.index_select(0, relations)
            result = torch.matmul(x.transpose(1, 2), weights)
            transformed.append(result.transpose(1, 2).reshape(-1, 2 * dim))
        edges = torch.cat(transformed).index_select(0, self.edge_slot)
        k, v = edges.view(-1, 2, heads, d).unbind(1)
        scores = (k * q).sum(-1) * layer.relation_pri.index_select(0, self.rel) / layer.sqrt_dk
        if self.u is not None:
            scores = scores + layer.attr_bias(self.u)
            v = v + layer.attr_value(self.u).view(-1, heads, d)
        # The maximum only translates the logits within each softmax group.
        maxima = scores.new_full((self.groups, heads), -torch.inf)
        maxima.scatter_reduce_(0, self.group[:, None].expand_as(scores), scores.detach(), "amax")
        exp = (scores - maxima.index_select(0, self.group)).exp()
        sums = scores.new_zeros(self.groups, heads).index_add_(0, self.group, exp)
        att = exp / sums.index_select(0, self.group)
        message = (att.unsqueeze(-1) * v).reshape(-1, dim)
        total = message.new_zeros(self.n, dim).index_add_(0, self.dst, message)
        # Include empty canonical relations in the denominator, exactly as in
        # the reference HGT. No normalization over the union of all relations.
        return dict(zip(self.types, (total / self.den).split(self.sizes)))
