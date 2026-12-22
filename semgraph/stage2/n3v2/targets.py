"""N3 v2 auxiliary targets for ``train.train_model`` (docs/stage2_n3v2.md section 5).

Interface as v1's ``teacher.targets``: ``fields`` ({head: 1}), ``loss(model, pos, rep)``,
``audit`` and ``by_field``. Statement targets read the correction representation d_i of their
node; function targets read the mean of d over the function's scored nodes (all in one file,
so always in one batch). Static and teacher terms are normalised within their own target set
(per object, per file, over files) and weighted separately, so the static term is identical in
every arm that carries it; ``audit["static_sha256"]`` fingerprints it.
"""
import hashlib
import json
from collections import Counter, defaultdict

import numpy as np

LAMBDA_STATIC = 0.5
LAMBDA_LLM = 0.5
SETS = ("static", "llm")


def fingerprint(entries):
    rows = sorted((e["prop"], e["kind"], e.get("node", -1), tuple(e.get("nodes", ())), e["file"], e["value"])
                  for e in entries)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def shuffle(entries, rows, seed=1):
    """Permute teacher values within (property, sampling family); returns (entries, moved fraction)."""
    rng = np.random.default_rng(seed)
    strata = defaultdict(list)
    for k, e in enumerate(entries):
        strata[(e["prop"], rows[e["file"]]["family"])].append(k)
    out = [dict(e) for e in entries]
    moved = 0
    for idx in strata.values():
        values = np.array([entries[k]["value"] for k in idx])
        perm = rng.permutation(values)
        for k, v in zip(idx, perm):
            out[k]["value"] = int(v)
        moved += int((perm != values).sum())
    return out, (moved / len(entries) if entries else 0.0)


class AuxTargets:
    def __init__(self, store, entries, files, device="cpu", lambdas=None):
        import torch
        lambdas = lambdas or {"static": LAMBDA_STATIC, "llm": LAMBDA_LLM}
        allowed = set(files)
        self.entries = [e for e in entries if e["file"] in allowed and e["value"] is not None]
        self.fields = {e["prop"]: 1 for e in self.entries}
        self.groups = []
        audit = {"lambda": lambdas, "sets": {}}
        for name in SETS:
            sel_idx = [k for k, e in enumerate(self.entries) if e["set"] == name]
            sel = [self.entries[k] for k in sel_idx]
            if not sel:
                continue
            key = [(e["prop"], e.get("node", tuple(e.get("nodes", ())))) for e in sel]
            obj_of = [(e.get("node"), tuple(e.get("nodes", ()))) for e in sel]
            per_obj = Counter(obj_of)
            per_file = defaultdict(set)
            for e, o in zip(sel, obj_of):
                per_file[e["file"]].add(o)
            n_files = len(per_file)
            weights = [1.0 / per_obj[o] / len(per_file[e["file"]]) / n_files for e, o in zip(sel, obj_of)]
            for (prop, kind) in sorted({(e["prop"], e["kind"]) for e in sel}):
                idx = [k for k, e in enumerate(sel) if e["prop"] == prop and e["kind"] == kind]
                y = torch.tensor([float(sel[k]["value"]) for k in idx], device=device)
                w = torch.tensor([weights[k] for k in idx], device=device)
                group = {"set": name, "prop": prop, "kind": kind, "y": y, "w": w, "lam": float(lambdas[name]),
                         "index": [sel_idx[k] for k in idx]}
                if kind == "stmt":
                    group["node"] = torch.tensor([sel[k]["node"] for k in idx], dtype=torch.long, device=device)
                else:
                    flat, seg = [], []
                    for j, k in enumerate(idx):
                        flat += list(sel[k]["nodes"])
                        seg += [j] * len(sel[k]["nodes"])
                    group["flat"] = torch.tensor(flat, dtype=torch.long, device=device)
                    group["seg"] = torch.tensor(seg, dtype=torch.long, device=device)
                    group["n"] = len(idx)
                self.groups.append(group)
            audit["sets"][name] = {"entries": len(sel), "objects": len(set(key)), "files": n_files,
                                   "props": dict(Counter(e["prop"] for e in sel)),
                                   "positive": sum(e["value"] for e in sel)}
        static = [e for e in self.entries if e["set"] == "static"]
        audit["static_sha256"] = fingerprint(static) if static else None
        llm = [e for e in self.entries if e["set"] == "llm"]
        audit["llm_sha256"] = fingerprint(llm) if llm else None
        audit["entries"] = len(self.entries)
        self.audit = audit
        self.by_field = {g["prop"]: g for g in self.groups}
        self.lookup = torch.full((len(store.nodes),), -1, dtype=torch.long, device=device)

    def outputs(self, model, pos, rep, group):
        """(aux logits, target index) of a group's targets present in this batch."""
        import torch
        rows_of = self.lookup
        if group["kind"] == "stmt":
            rows = rows_of[group["node"]]
            keep = torch.nonzero(rows >= 0).squeeze(-1)
            if keep.numel() == 0:
                return None, None
            return model.aux[group["prop"]](rep[rows[keep]]).squeeze(-1), keep
        rows = rows_of[group["flat"]]
        mask = rows >= 0
        if not bool(mask.any()):
            return None, None
        seg = group["seg"][mask]
        sums = rep.new_zeros((group["n"], rep.shape[1])).index_add_(0, seg, rep[rows[mask]])
        cnt = torch.bincount(seg, minlength=group["n"])
        keep = torch.nonzero(cnt > 0).squeeze(-1)
        pooled = sums[keep] / cnt[keep].unsqueeze(-1).to(rep.dtype)
        return model.aux[group["prop"]](pooled).squeeze(-1), keep

    def loss(self, model, pos, rep):
        import torch
        import torch.nn.functional as F
        total = rep.new_zeros(())
        self.lookup[pos] = torch.arange(len(pos), device=pos.device)
        try:
            for g in self.groups:
                out, keep = self.outputs(model, pos, rep, g)
                if out is None:
                    continue
                part = F.binary_cross_entropy_with_logits(out, g["y"][keep], reduction="none")
                total = total + g["lam"] * (g["w"][keep] * part).sum()
        finally:
            self.lookup[pos] = -1
        return total
