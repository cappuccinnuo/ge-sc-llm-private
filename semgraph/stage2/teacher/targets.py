"""Auxiliary targets of the teacher arms, and their training-time loss.

From the validated records of each producer (``records-rule.jsonl``, ``records-llm.jsonl``):

1. **Visibility** (gate G3) per record field: ``graph`` when every cited statement is within
   two message-passing steps of the anchor (edges in either direction, as the reflected graph
   passes them); ``n2`` when the rest lie in the anchor's own text unit and that unit was
   encoded in a single window (N2 already saw them); otherwise ``unavailable``: masked, its
   reason kept. Counts use every candidate before filtering.
2. **One answer per node and field.** Two uses at one anchor node with different values of a
   field leave that field masked at that node (attrition counted); equal values merge.
3. **Arm target sets** (``ARM_SETS``): the LLM's targets (E-LLM), the same positions with
   values permuted within (source, field, anchor node type) strata (E-shuf), the same anchors
   with equal-context encoder targets (E-ctx), the full rule targets (E-rule), full rules plus
   the LLM's values where the rules abstain (E-cov) or those values permuted (E-cov-shuf), and
   the rule/LLM intersection with each producer's values (E-rule-x, E-LLM-x; diagnostics).
   The permutations of E-shuf and E-cov-shuf are drawn per outer fold among the training
   files' targets only (``Loader.for_files``), so no held-out file's teacher output reaches
   training; ``targets.json`` keeps a whole-category permutation for the audit of its strata.
   E-ctx's PCA basis is fitted on the training anchors only; its retained variance is audited.

Loss (``Targets.loss``): per target, cross-entropy (one value), mean binary cross-entropy (the
effect values) or 1 - cosine (E-ctx), weighted so that targets average within a node, nodes
within a file and files over the training partition; times ``lambda_s``. The heads read the
dependency representation d_i (the student's correction). They are discarded at deployment.
"""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2.teacher import candidates as C
from semgraph.stage2.teacher import schema

VERSION = "teacher-targets-v3"
LAMBDA_S = 0.5
CTX_DIM = 32
ARM_SETS = {"E-LLM": "llm", "E-shuf": "llm_shuffled", "E-ctx": "llm_ctx", "E-rule": "rule",
            "E-cov": "coverage", "E-cov-shuf": "coverage_shuffled", "E-rule-x": "rule_intersection",
            "E-LLM-x": "llm_intersection"}


def read_records(folder, producer):
    path = Path(folder) / f"records-{producer}.jsonl"
    if not path.exists():
        return []
    with open(path) as stream:
        return [json.loads(line) for line in stream]


def write_records(folder, producer, rows):
    path = Path(folder) / f"records-{producer}.jsonl"
    with open(path, "w") as stream:
        for r in rows:
            stream.write(json.dumps(r) + "\n")


def _neighbours(edges, n):
    adj = [set() for _ in range(n)]
    for a, b in zip(edges["src"], edges["dst"]):
        adj[int(a)].add(int(b))
        adj[int(b)].add(int(a))
    return adj


def visibility(anchor, evidence, adj, nodes, single_window_units):
    far = []
    for e in evidence:
        if e == anchor:
            continue
        one = adj[anchor]
        if e in one or any(e in adj[m] for m in one):
            continue
        far.append(e)
    if not far:
        return "graph"
    unit = nodes[anchor]["unit"]
    if unit is not None and unit in single_window_units and all(nodes[e]["unit"] == unit for e in far):
        return "n2"
    return "unavailable"


def field_targets(records, requests, nodes, adj, single_window_units, *, uses=None):
    """{(node, field): value} after visibility and ambiguity, with an audit."""
    by_request = {r["request"]: r for r in requests}
    values = defaultdict(set)
    audit = Counter()
    for row in records:
        audit["uses"] += 1
        if row["record"] is None:
            audit["abstained_or_rejected"] += 1
            continue
        req = by_request[row["request"]]
        ids = C.evidence_nodes(req)
        anchor = ids[row["record"]["anchor"]]
        for field, f in row["record"]["fields"].items():
            if f["value"] == schema.UNKNOWN:
                audit[f"{field}:unknown"] += 1
                continue
            vis = visibility(anchor, [ids[e] for e in f["evidence"]], adj, nodes, single_window_units)
            audit[f"{field}:{vis}"] += 1
            if vis == "unavailable":
                continue
            value = tuple(f["value"]) if field in schema.MULTI else f["value"]
            values[(anchor, field)].add(value)
            if uses is not None:
                uses[(anchor, field)].add((row["request"], row["record"]["operand"]))
    out = {}
    for key, vs in values.items():
        if len(vs) > 1:
            audit[f"{key[1]}:ambiguous_masked"] += 1
            continue
        out[key] = next(iter(vs))
    audit["targets"] = len(out)
    return out, dict(sorted(audit.items()))


def _encode(field, value):
    if field in schema.MULTI:
        return [1 if v in value else 0 for v in schema.FIELDS[field]]
    return schema.FIELDS[field].index(value)


def _shuffle(entries, nodes, rows, seed):
    """Permute values within (source, field, anchor node type) strata; share actually changed."""
    rng = np.random.default_rng(seed)
    strata = defaultdict(list)
    for k, e in enumerate(entries):
        strata[(rows[nodes[e["node"]]["file"]]["source"], e["field"], nodes[e["node"]]["type"])].append(k)
    out = [dict(e) for e in entries]
    changed = 0
    for ks in strata.values():
        perm = rng.permutation(len(ks))
        for k, p in zip(ks, perm):
            out[k]["target"] = entries[ks[p]]["target"]
            changed += out[k]["target"] != entries[k]["target"]
    return out, {"entries": len(entries), "changed": int(changed), "strata": len(strata)}


def build(work, variant, category, rows, seed=0):
    """Write ``targets.json`` (all arm sets) for one category; returns its audit."""
    from semgraph.stage2 import features
    folder = C.teacher_dir(work, variant, category)
    store = features.store_dir(work, variant, category, "contract")
    manifest, nodes, arrays = features.load_store(store)
    requests = C.read(folder)
    adj = _neighbours(arrays["edges"], len(nodes))
    windows_path = store / "n2_units.json"
    single = set(json.loads(windows_path.read_text())["single_window_units"]) if windows_path.exists() else set()
    rule_uses, llm_uses = defaultdict(set), defaultdict(set)
    rule, rule_audit = field_targets(read_records(folder, "rule"), requests, nodes, adj, single, uses=rule_uses)
    llm, llm_audit = field_targets(read_records(folder, "llm"), requests, nodes, adj, single, uses=llm_uses)

    def entries(mapping):
        return [{"node": n, "field": f, "target": _encode(f, v)} for (n, f), v in sorted(mapping.items())]
    # Both producers must support the same operand in the same request. Ambiguous
    # fields were already excluded for each producer before comparing the two.
    overlap = set(rule) & set(llm)
    shared = sorted(k for k in overlap if rule_uses[k] & llm_uses[k])
    agree = sum(rule[k] == llm[k] for k in shared)
    supplement = {k: v for k, v in llm.items() if k not in rule}
    sets = {"llm": entries(llm), "rule": entries(rule),
            "rule_intersection": entries({k: rule[k] for k in shared}),
            "llm_intersection": entries({k: llm[k] for k in shared})}
    sets["llm_shuffled"], shuffle_llm = _shuffle(sets["llm"], nodes, rows, seed)
    sets["llm_ctx"] = [{"node": n, "field": "ctx"} for n in sorted({e["node"] for e in sets["llm"]})]
    sets["coverage"] = sets["rule"] + entries(supplement)
    sets["llm_supplement"] = entries(supplement)
    shuffled_supplement, shuffle_cov = _shuffle(entries(supplement), nodes, rows, seed + 1)
    sets["coverage_shuffled"] = sets["rule"] + shuffled_supplement
    audit = {"version": VERSION, "schema": schema.VERSION, "store_graph_sha256": manifest["graph_sha256"],
             "rule": rule_audit, "llm": llm_audit,
             "intersection": {"fields": len(shared), "different_use": len(overlap) - len(shared),
                              "agreement": agree / len(shared) if shared else None},
             "llm_only_fields": len(supplement), "shuffle": {"llm": shuffle_llm, "coverage": shuffle_cov},
             "sizes": {k: len(v) for k, v in sets.items()}}
    doc = {"audit": audit, "sets": sets}
    (folder / "targets.json").write_text(json.dumps(doc))
    (folder / "targets.audit.json").write_text(json.dumps(audit, indent=1))
    return audit


# --------------------------------------------------------------------------- training

# sets permuted per fold within the training partition: (base set, unpermuted prefix set)
SHUFFLED = {"llm_shuffled": ("llm", None), "coverage_shuffled": ("llm_supplement", "rule")}


class Targets:
    """The auxiliary targets of one arm restricted to a training partition (``Loader.for_files``)."""

    def __init__(self, entries, data, files, device, lambda_s, ctx=None, extra_audit=None):
        import torch
        files = set(files)
        self.entries = [e for e in entries if data.nodes[e["node"]]["file"] in files]
        self.lambda_s = lambda_s
        self.fields = {"ctx": len(next(iter(ctx.values())))} if ctx is not None else schema.sizes()
        per_node = Counter(e["node"] for e in self.entries)
        per_file = defaultdict(set)
        for e in self.entries:
            per_file[data.nodes[e["node"]]["file"]].add(e["node"])
        n_files = len(per_file)
        self.by_field = {}
        for field in self.fields:
            sel = [e for e in self.entries if e["field"] == field]
            if not sel:
                continue
            nodes = torch.tensor([e["node"] for e in sel], dtype=torch.long, device=device)
            w = [1 / per_node[e["node"]] / len(per_file[data.nodes[e["node"]]["file"]]) / n_files for e in sel]
            if field == "ctx":
                target = torch.tensor(np.stack([ctx[e["node"]] for e in sel]), dtype=torch.float32, device=device)
            elif field in schema.MULTI:
                target = torch.tensor([e["target"] for e in sel], dtype=torch.float32, device=device)
            else:
                target = torch.tensor([e["target"] for e in sel], dtype=torch.long, device=device)
            self.by_field[field] = (nodes, target, torch.tensor(w, dtype=torch.float32, device=device))
        self.audit = {"entries": len(self.entries), "nodes": len(per_node), "files": n_files,
                      "fields": {f: int(v[0].numel()) for f, v in self.by_field.items()}, "lambda_s": lambda_s,
                      **(extra_audit or {})}
        self.lookup = torch.full((len(data.nodes),), -1, dtype=torch.long, device=device)

    def loss(self, model, pos, rep):
        """The weighted auxiliary loss of the targets whose nodes are in this batch."""
        import torch
        import torch.nn.functional as F
        total = rep.new_zeros(())
        self.lookup[pos] = torch.arange(len(pos), device=pos.device)
        for field, (nodes, target, w) in self.by_field.items():
            rows = self.lookup[nodes]
            ks = torch.nonzero(rows >= 0).squeeze(-1)
            if ks.numel() == 0:
                continue
            rows = rows[ks]
            out = model.aux[field](rep[rows])
            if field == "ctx":
                part = 1 - F.cosine_similarity(out, target[ks], dim=-1)
            elif field in schema.MULTI:
                part = F.binary_cross_entropy_with_logits(out, target[ks], reduction="none").mean(-1)
            else:
                part = F.cross_entropy(out, target[ks], reduction="none")
            total = total + (w[ks] * part).sum()
        self.lookup[pos] = -1
        return self.lambda_s * total


class Loader:
    def __init__(self, spec, data, work, lambda_s=LAMBDA_S, variant=None, device="cpu"):
        variant = variant or data.manifest.get("variant") or "V2s"
        folder = C.teacher_dir(work, variant, data.category)
        doc = json.loads((folder / "targets.json").read_text())
        if doc["audit"].get("version") != VERSION:
            raise ValueError(f"Expected {VERSION}. Rebuild with teacher-data targets.")
        if doc["audit"]["store_graph_sha256"] != data.manifest["graph_sha256"]:
            raise ValueError(f"{folder}/targets.json was built for another graph")
        self.spec, self.data, self.lambda_s, self.device = spec, data, lambda_s, device
        # The arm names its own target set (Step D adds arm names); a bare name keeps the old table.
        self.set_name = spec.get("aux") or ARM_SETS.get(spec.get("name"))
        if self.set_name not in set(ARM_SETS.values()):
            raise ValueError(f"Arm {spec.get('name')!r} names no known teacher target set ({self.set_name!r})")
        self.entries = doc["sets"][self.set_name]
        if self.set_name in SHUFFLED:
            base, prefix = SHUFFLED[self.set_name]
            if base not in doc["sets"]:
                raise ValueError(f"{folder}/targets.json predates {VERSION}; rebuild it (teacher-data targets)")
            self.base = doc["sets"][base]
            self.prefix = doc["sets"][prefix] if prefix else []
        inputs = [self.base, self.prefix] if self.set_name in SHUFFLED else self.entries
        digest = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode())
        if self.set_name == "llm_ctx":
            index = json.loads((folder / "ctx_index.json").read_text())
            vectors = np.load(folder / "ctx.npy").astype(np.float32)
            if len(index["nodes"]) != len(vectors) or len(set(index["nodes"])) != len(vectors):
                raise ValueError("E-ctx requires one index entry per context vector")
            digest.update(json.dumps([index["nodes"], vectors.shape]).encode())
            digest.update(np.ascontiguousarray(vectors))
            self.ctx_raw = {int(n): vectors[k] for k, n in enumerate(index["nodes"])}
            self.entries = [e for e in self.entries if e["node"] in self.ctx_raw]
            if spec.get("name") == "C-nofile-N3-ctx":
                # Fit the PCA on the same eligible anchors as the teacher arm.
                self.ctx_raw = {e["node"]: self.ctx_raw[e["node"]] for e in self.entries}
        self.digest = digest.hexdigest()

    def describe(self):
        return {"set": self.set_name, "version": VERSION, "targets_sha256": self.digest, "lambda_s": self.lambda_s,
                "schema": schema.VERSION, "ctx_dim": CTX_DIM if self.set_name == "llm_ctx" else None}

    def for_files(self, files):
        device = self.device
        ctx, extra, entries = None, {}, self.entries
        files = set(files)
        if self.set_name == "llm_ctx":
            train = np.stack([v for n, v in self.ctx_raw.items() if self.data.nodes[n]["file"] in files])
            mean = train.mean(0)
            _, sv, vt = np.linalg.svd(train - mean, full_matrices=False)     # PCA on training anchors only
            basis = vt[:CTX_DIM]                 # fewer components when the data has fewer dimensions
            ctx = {n: (v - mean) @ basis.T for n, v in self.ctx_raw.items()}
            variance = sv ** 2
            projected = np.stack([ctx[n] for n, v in self.ctx_raw.items() if self.data.nodes[n]["file"] in files])
            extra["ctx"] = {"anchors": int(len(train)), "components": int(len(basis)),
                            "retained_variance": float(variance[:len(basis)].sum() / variance.sum())
                            if variance.sum() > 0 else None,
                            "target_norm_mean": float(np.linalg.norm(projected, axis=1).mean()),
                            "target_norm_std": float(np.linalg.norm(projected, axis=1).std())}
        elif self.set_name in SHUFFLED:
            inside = lambda rows: [e for e in rows if self.data.nodes[e["node"]]["file"] in files]
            permuted, stats = _shuffle(inside(self.base), self.data.nodes, self.data.rows, seed=0)
            entries = inside(self.prefix) + permuted
            extra["shuffle"] = stats
        return Targets(entries, self.data, files, device, self.lambda_s, ctx, extra)


def loader(spec, data, work, lambda_s=LAMBDA_S, device="cpu"):
    return Loader(spec, data, work, lambda_s, device=device)
