"""The Stage-2 student: modality projections, an attribute-aware HGT and a gated correction.

Graph. ``hetero_graph`` builds a DGL heterograph from a feature store: node types and edge
types as upstream's (``node_type``, ``edge_type``), every edge plus its reverse under
``rev_<type>`` (directional reflection, as Stage 1), hetero ids in store order. Each edge
copy carries its store edge index, so R attributes (``u``) follow the edge into any file
batch (``dgl.node_subgraph`` keeps edge data).

Inputs. Node type (one-hot), N1 (bits and group mask) and N2 (vector and its mask) are
projected separately into the hidden space and summed (a missing N2 contributes zero), then
GELU, as upstream's per-type ``adapt_ws`` on its one-hot input.

``HGTLayer`` restates upstream's HGT layer (sco_models.model_hgt.HGTLayer): per-type K, Q,
V, A, per-relation attention, message and prior, softmax per destination within a relation,
mean across relations, sigmoid skip, LayerNorm. With ``attr_dim`` it adds R on both paths:
an attention bias b(u) per head and a value term U u per edge; a missing attribute is zero
on both. Without R and with the same weights it computes upstream's layer exactly
(``tests/stage2/test_model.py``).

``CorrectionLayer`` (the proposal's second layer): per present relation r of node i the
message m_ir (same attention as HGT), a gate g_ir = sigmoid(MLP([P x_i, m_ir, e_r])),
d_i = sum_r g_ir m_ir / (1 + sum_r g_ir), and the node logit s_i = a_i + v.d_i with a_i the
frozen local score. No incoming message: d_i = 0, s_i = a_i.

Readouts of the file score from node logits s over the file's scored nodes: ``lae``
(T log mean exp(s/T)), ``mean``, ``max``; then p_f = sigmoid(b0 + gamma A_f), gamma > 0.
``hmean`` (arm A's separate file model) is the mean of the last hidden states and a linear
layer, as Stage 1's aligned differentiable contract readout.
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

READOUTS = ("lae", "mean", "max", "hmean")


# --------------------------------------------------------------------------- graph

def hetero_graph(nodes, edges, device="cpu"):
    """(DGL heterograph, {node type: [store positions]}, hetero id per position).

    ``nodes``: store rows (``type``); ``edges``: store arrays src, dst, type with
    ``edge_types`` names. Every canonical edge type gets its ``rev_`` reverse."""
    import dgl
    by_type, hetero = {}, []
    for i, row in enumerate(nodes):
        ids = by_type.setdefault(row["type"], [])
        hetero.append(len(ids))
        ids.append(i)
    data, eids = {}, {}
    names = edges["edge_types"]
    for k in range(len(edges["src"])):
        s, d, t = int(edges["src"][k]), int(edges["dst"][k]), names[int(edges["type"][k])]
        st, dt = nodes[s]["type"], nodes[d]["type"]
        for key, a, b in (((st, t, dt), s, d), ((dt, "rev_" + t, st), d, s)):
            u, v = data.setdefault(key, ([], []))
            u.append(hetero[a])
            v.append(hetero[b])
            eids.setdefault(key, []).append(k)
    graph = dgl.heterograph({k: (torch.tensor(u), torch.tensor(v)) for k, (u, v) in data.items()},
                            num_nodes_dict={t: len(ids) for t, ids in by_type.items()}).to(device)
    for key, ids in eids.items():
        graph.edges[key].data["eid"] = torch.tensor(ids, device=device)
    for t, ids in by_type.items():
        graph.nodes[t].data["pos"] = torch.tensor(ids, device=device)
    return graph, by_type, hetero


# --------------------------------------------------------------------------- layers

class HGTLayer(nn.Module):
    def __init__(self, dim, ntypes, etypes, heads=8, dropout=0.2, use_norm=True, attr_dim=0):
        super().__init__()
        self.dim, self.heads, self.d_k = dim, heads, dim // heads
        self.sqrt_dk = math.sqrt(self.d_k)
        self.ntypes = {t: i for i, t in enumerate(ntypes)}
        self.etypes = {e: i for i, e in enumerate(etypes)}
        n = len(ntypes)
        self.k_linears = nn.ModuleList(nn.Linear(dim, dim) for _ in range(n))
        self.q_linears = nn.ModuleList(nn.Linear(dim, dim) for _ in range(n))
        self.v_linears = nn.ModuleList(nn.Linear(dim, dim) for _ in range(n))
        self.a_linears = nn.ModuleList(nn.Linear(dim, dim) for _ in range(n))
        self.norms = nn.ModuleList(nn.LayerNorm(dim) for _ in range(n)) if use_norm else None
        r = len(etypes)
        self.relation_pri = nn.Parameter(torch.ones(r, heads))
        self.relation_att = nn.Parameter(torch.empty(r, heads, self.d_k, self.d_k))
        self.relation_msg = nn.Parameter(torch.empty(r, heads, self.d_k, self.d_k))
        self.skip = nn.Parameter(torch.ones(n))
        self.drop = nn.Dropout(dropout)
        nn.init.xavier_uniform_(self.relation_att)
        nn.init.xavier_uniform_(self.relation_msg)
        self.attr_dim = attr_dim
        if attr_dim:
            self.attr_bias = nn.Linear(attr_dim, heads)
            self.attr_value = nn.Linear(attr_dim, dim, bias=False)
            nn.init.zeros_(self.attr_bias.weight)
            nn.init.zeros_(self.attr_bias.bias)
            nn.init.zeros_(self.attr_value.weight)

    def relation_messages(self, g, h):
        """{canonical etype: (per-destination summed messages [n_dst, dim], has-message mask)}."""
        import dgl.function as fn
        from dgl.nn.functional import edge_softmax
        out = {}
        for key in g.canonical_etypes:
            st, et, dt = key
            if g.num_edges(key) == 0:                # in a file batch: zero messages, as upstream's
                n = g.num_nodes(dt)                  # multi_update_all gives such a relation
                out[key] = (h[dt].new_zeros(n, self.dim), torch.zeros(n, dtype=torch.bool, device=h[dt].device))
                continue
            sub = g[key]
            e_id = self.etypes[key]
            k = self.k_linears[self.ntypes[st]](h[st]).view(-1, self.heads, self.d_k)
            v = self.v_linears[self.ntypes[st]](h[st]).view(-1, self.heads, self.d_k)
            q = self.q_linears[self.ntypes[dt]](h[dt]).view(-1, self.heads, self.d_k)
            k = torch.einsum("bij,ijk->bik", k, self.relation_att[e_id])
            v = torch.einsum("bij,ijk->bik", v, self.relation_msg[e_id])
            sub.srcdata["k"], sub.dstdata["q"], sub.srcdata["v"] = k, q, v
            sub.apply_edges(fn.v_dot_u("q", "k", "t"))
            score = sub.edata.pop("t").sum(-1) * self.relation_pri[e_id] / self.sqrt_dk
            if self.attr_dim and "u" in sub.edata:
                score = score + self.attr_bias(sub.edata["u"])
            att = edge_softmax(sub, score, norm_by="dst")
            sub.edata["a"] = att.unsqueeze(-1)
            if self.attr_dim and "u" in sub.edata:
                sub.edata["uv"] = self.attr_value(sub.edata["u"]).view(-1, self.heads, self.d_k)
                sub.apply_edges(lambda e: {"m": (e.src["v"] + e.data["uv"]) * e.data["a"]})
                sub.update_all(fn.copy_e("m", "m"), fn.sum("m", "t"))
            else:
                sub.update_all(fn.u_mul_e("v", "a", "m"), fn.sum("m", "t"))
            msg = sub.dstdata.pop("t").view(-1, self.dim)
            out[key] = (msg, sub.in_degrees() > 0)
        return out

    def forward(self, g, h):
        plan = getattr(g, "_stage2_plan", None)
        if plan is not None:
            inputs = plan.aggregate(self, h)
        else:
            with g.local_scope():
                messages = self.relation_messages(g, h)
            inputs = {}
            for nt in g.ntypes:
                parts = [m for (st, et, dt), (m, _) in messages.items() if dt == nt]
                inputs[nt] = torch.stack(parts).mean(0) if parts else torch.zeros_like(h[nt])
        new = {}
        for nt in g.ntypes:
            i = self.ntypes[nt]
            alpha = torch.sigmoid(self.skip[i])
            out = self.drop(self.a_linears[i](inputs[nt])) * alpha + h[nt] * (1 - alpha)
            new[nt] = self.norms[i](out) if self.norms is not None else out
        return new


class CorrectionLayer(nn.Module):
    """Relation-gated dependency correction d_i (see the module docstring)."""

    def __init__(self, dim, x_dim, ntypes, etypes, heads=8, attr_dim=0, rel_dim=16):
        super().__init__()
        self.messages = HGTLayer(dim, ntypes, etypes, heads, attr_dim=attr_dim)
        self.etypes = {e: i for i, e in enumerate(etypes)}
        self.project_x = nn.Linear(x_dim, dim)
        self.relation = nn.Embedding(len(etypes), rel_dim)
        self.gate = nn.Sequential(nn.Linear(2 * dim + rel_dim, dim), nn.GELU(), nn.Linear(dim, 1))

    def forward(self, g, h, x):
        """{node type: d [n, dim]} and {node type: bool, any message}."""
        plan = getattr(g, "_stage2_plan", None)
        if plan is not None:
            return plan.correction(self, h, x)
        with g.local_scope():
            messages = self.messages.relation_messages(g, h)
        d, received = {}, {}
        for nt in g.ntypes:
            px = self.project_x(x[nt])
            num = torch.zeros_like(px)
            den = torch.ones(px.shape[0], 1, device=px.device)
            got = torch.zeros(px.shape[0], dtype=torch.bool, device=px.device)
            for key, (m, present) in messages.items():
                if key[2] != nt:
                    continue
                e = self.relation(torch.full((px.shape[0],), self.etypes[key], device=px.device, dtype=torch.long))
                gate = torch.sigmoid(self.gate(torch.cat([px, m, e], -1))) * present.unsqueeze(-1).float()
                num = num + gate * m
                den = den + gate
                got = got | present
            d[nt] = num / den
            received[nt] = got
        return d, received


# --------------------------------------------------------------------------- student

class Student(nn.Module):
    """Arms select the parts: ``inputs`` (subset of type, n1, n2), ``attr`` (R on the HGT
    paths), ``correction`` ("graph", "local" or None), ``readout`` (READOUTS or None)."""

    def __init__(self, ntypes, etypes, dims, inputs=("type",), attr=False, correction=None, readout=None,
                 hidden=128, heads=8, layers=2, temperature=1.0, aux_fields=None, split=False):
        super().__init__()
        self.inputs, self.correction, self.readout_kind = tuple(inputs), correction, readout
        self.ntypes, self.etypes = list(ntypes), list(etypes)
        self.temperature = temperature
        self.proj = nn.ModuleDict({"in_" + m: nn.Linear(dims[m], hidden) for m in self.inputs})
        attr_dim = dims["attr"] if attr else 0
        n_hgt = layers - 1 if correction == "graph" else layers
        self.layers = nn.ModuleList(HGTLayer(hidden, ntypes, etypes, heads, attr_dim=attr_dim) for _ in range(n_hgt))
        x_dim = sum(dims[m] for m in self.inputs)
        if correction == "graph":
            self.correct = CorrectionLayer(hidden, x_dim, ntypes, etypes, heads, attr_dim=attr_dim)
            self.out = nn.Linear(hidden, 1, bias=False)
        elif correction == "local":                       # capacity-matched head without the graph
            self.correct = nn.Sequential(nn.Linear(x_dim, hidden), nn.GELU(), nn.Linear(hidden, hidden), nn.GELU(),
                                         nn.Linear(hidden, hidden))
            self.out = nn.Linear(hidden, 1, bias=False)
        else:
            self.out = nn.Linear(hidden, 1)
        if readout in ("lae", "mean", "max"):
            self.file_bias = nn.Parameter(torch.zeros(1))
            self.file_scale = nn.Parameter(torch.zeros(1))          # gamma = softplus(.) > 0
        elif readout == "hmean":
            self.file_out = nn.Linear(hidden, 1)
        # Teacher heads draw from an isolated random stream: the shared layers, and every later
        # draw (dropout masks), match the same arm without teacher targets.
        with torch.random.fork_rng(devices=[]):
            self.aux = nn.ModuleDict({name: nn.Linear(hidden, size) for name, size in (aux_fields or {}).items()})
        self.evidence = None
        if split:
            # Split file head (docs/stage2_split.md): u_i = w^T h_i + b on the hidden state before
            # the graph correction, pooled per file by the session. Built without touching the
            # global RNG, so the node path initialises exactly as the same arm without the head.
            with torch.random.fork_rng(devices=[]):
                self.evidence = nn.Linear(hidden, 1)
            if correction is None:  # A-file-full never optimises the unused node readout
                self.out.requires_grad_(False)

    def file_evidence(self, h):
        """Per-node file evidence u = w^T h + b of the split head (h: [nodes, hidden])."""
        return self.evidence(h).squeeze(-1)

    def embed(self, g):
        h, x = {}, {}
        for nt in g.ntypes:
            parts, xs = [], []
            for m in self.inputs:
                value = g.nodes[nt].data[m]
                parts.append(self.proj["in_" + m](value))
                xs.append(value)
            h[nt] = F.gelu(torch.stack(parts).sum(0))
            x[nt] = torch.cat(xs, -1)
        return h, x

    def forward(self, g):
        """{node type: dict(s=node logit, d=dependency representation or None, h=last hidden)}."""
        h, x = self.embed(g)
        for layer in self.layers:
            h = layer(g, h)
        out = {}
        if self.correction == "graph":
            d, _ = self.correct(g, h, x)
        elif self.correction == "local":
            d = {nt: self.correct(x[nt]) for nt in g.ntypes}
        else:
            d = None
        for nt in g.ntypes:
            if d is not None:
                s = g.nodes[nt].data["local"] + self.out(d[nt]).squeeze(-1)
            else:
                s = self.out(h[nt]).squeeze(-1)
            out[nt] = {"s": s, "d": None if d is None else d[nt], "h": h[nt]}
        return out

    def file_logits(self, s_by_file, h_by_file=None):
        """File logits from lists of node logits (or last hidden states for ``hmean``)."""
        if self.readout_kind == "hmean":
            return torch.stack([self.file_out(h.mean(0)).squeeze(-1) for h in h_by_file])
        pooled = []
        for s in s_by_file:
            if self.readout_kind == "lae":
                t = self.temperature
                pooled.append(t * (torch.logsumexp(s / t, 0) - math.log(len(s))))
            elif self.readout_kind == "mean":
                pooled.append(s.mean())
            else:
                pooled.append(s.max())
        return self.file_bias + F.softplus(self.file_scale) * torch.stack(pooled)
