"""Train and test one arm on one category's official folds; save continuous predictions.

An arm (``ARMS``) fixes the store (line-level ``node`` or file-level ``contract``), the
inputs, whether R enters the HGT, the correction (none, the gated graph correction, or the
capacity-matched local head), the file readout, and which losses train it. The schedule is
Stage 1's line-level schedule for every arm: 50 epochs, Adam 2e-4 with a one-cycle peak of
5e-3, one optimiser step per epoch with gradients summed over file batches, 2 HGT layers,
128 hidden units, 8 heads, training seed 1 unless given.

Per fold, under ``<out>/<arm>/<category>/fold-<r>/``:

    nodes.csv.gz   the held-out line-task nodes: file, source, split_group, key, node type,
                   repeated-position group, label, logit, exposed (a training file of this
                   store shares the split_group), local (the frozen local score, arms with one)
    files.csv.gz   the held-out files (file-level arms): file, source, family, split_group,
                   target, logit, node count, node-type histogram, exposed
    inner_*.csv.gz with ``--inner-threshold``: predictions of an inner model trained without
                   one training fold, on that fold (for training-only threshold selection)
    result.json    configuration and its digest, store digests, thresholds, audits (node-loss
                   weights, admitted R fields, parameter counts, the node, file and
                   auxiliary loss gradients at three epochs: norms and cosines), timing

A fold whose result.json holds the same configuration digest is skipped (resume); another
digest is refused.
"""
import csv
import gzip
import hashlib
import json
import math
import os
import time
from collections import Counter
from pathlib import Path

import numpy as np

from semgraph.stage2.metrics import best_threshold  # noqa: F401  (one threshold rule for training and evaluation)
from semgraph.stage2.losses import CLEAN_NEGATIVES
from semgraph.stage2.rewire import SPEC as REWIRE

EPOCHS, LR, MAX_LR = 50, 2e-4, 5e-3
HIDDEN, HEADS, LAYERS = 128, 8, 2
LAMBDA_F, ALPHA, TAU, TEMPERATURE = 1.0, 0.5, 5.0, 1.0
FULL = ("type", "n1", "n2")

_BASE = dict(store="node", inputs=("type",), attr=False, correction=None, readout=None, local=False,
             node_loss="orig", file_loss=None, aux=None, shuffle_r=False, n2_mode="context", graph=True,
             fixed_readout=False, post_readout=False)
ARMS = {
    # pilot: V2s line level, node loss only (proposal 7.1)
    "P0": dict(_BASE),
    "P1": dict(_BASE, inputs=FULL, attr=True),
    "P2": dict(_BASE, node_loss="bal"),
    "P3": dict(_BASE, inputs=FULL, attr=True, node_loss="bal"),
    "P1-local": dict(_BASE, inputs=FULL, local=True, graph=False),             # no-graph row
    # main experiment (proposal 7.2); node_loss "policy" is the prespecified --policy
    "A-node": dict(_BASE, inputs=("type", "n2"), node_loss="policy"),
    "A-file": dict(_BASE, store="contract", inputs=("type", "n2"), readout="hmean", node_loss=None, file_loss="all"),
    "B": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy", file_loss="all"),
    "C": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy", file_loss="all",
              local=True, correction="graph"),
    # isolated claims
    "B-noN1": dict(_BASE, store="contract", inputs=("type", "n2"), attr=True, readout="lae", node_loss="policy",
                   file_loss="all"),
    "B-Rshuf": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                    file_loss="all", shuffle_r=True),
    "C-node": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                   file_loss="all", local=True, correction="local"),
    "C-isolated": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                       file_loss="all", local=True, correction="graph", n2_mode="isolated"),
    # file-loss conditions (proposal 6.2): C without file loss (readout fitted afterwards on
    # training files), and with file loss on line-eligible positives only (calibration fixed)
    "C-nofile": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                     local=True, correction="graph", post_readout=True),
    # file loss on line-eligible positives with the calibration fixed during training; like
    # C-nofile, its file scores come from a readout fitted afterwards on all training files
    "C-filepos": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                      file_loss="line_positive", local=True, correction="graph", fixed_readout=True,
                      post_readout=True),
    # readouts on the same nodes (proposal 4.3): C with mean and with max pooling
    "C-mean": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="mean", node_loss="policy",
                   file_loss="all", local=True, correction="graph"),
    "C-max": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="max", node_loss="policy",
                  file_loss="all", local=True, correction="graph"),
    # follow-up (docs/stage2_followup.md). C-nofile with the test nodes' local score averaged over
    # the inner models, the same kind of score the training nodes get (out of fold), instead of
    # the full training fit
    "C-nofile-avg": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                         local=True, correction="graph", post_readout=True, local_test="average"),
    # the local score alone on the file store, with a file readout fitted on the training files'
    # out-of-fold local scores; L-full has P1-local's inputs, the others are feature ablations
    "L-full": dict(_BASE, store="contract", inputs=FULL, local=True, graph=False, readout="lae", post_readout=True),
    "L-type": dict(_BASE, store="contract", inputs=("type",), local=True, graph=False, readout="lae",
                   post_readout=True),
    "L-N1": dict(_BASE, store="contract", inputs=("type", "n1"), local=True, graph=False, readout="lae",
                 post_readout=True),
    "L-N2": dict(_BASE, store="contract", inputs=("type", "n2"), local=True, graph=False, readout="lae",
                 post_readout=True),
    # structure control (docs/stage2_control.md): C-nofile on a degree-preserving random rewiring of
    # its graph within each file and relation (semgraph.stage2.rewire); same model, parameters and
    # schedule, so C-nofile minus this arm measures the program's real edges at equal capacity
    "C-nofile-rewire": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                            local=True, correction="graph", post_readout=True, rewire=REWIRE),
}


# Step A (docs/stage2_split.md): a file head of its own on the hidden state before the graph
# correction, u_i = w^T h_i + b pooled per file (mean or LogAvgExp_1), with the gradient into the
# shared encoder scaled by lambda (zero during the warm-up); and clean files' scored nodes as weak
# negatives. The node path of every split arm is C-nofile's; A-file-full is a dedicated file model.
SPLIT_ENGINE = "joint-packed-split-v1"
SPLIT_WARMUP = 10


def _split(pool, lam, warmup):
    return {"version": "split-v1", "source": "pre_correction_h", "pool": pool, "lambda": lam,
            "warmup_epochs": warmup, "temperature": 1.0}


_C_SPLIT = dict(_BASE, store="contract", inputs=FULL, attr=True, node_loss="policy", file_loss="all", local=True,
                correction="graph")
ARMS.update({
    "C-split-detach": dict(_C_SPLIT, split=_split("mean", 0.0, 0)),
    "C-split-lambda": dict(_C_SPLIT, split=_split("mean", 0.1, SPLIT_WARMUP)),
    "C-split-LAE": dict(_C_SPLIT, split=_split("lae", 0.1, SPLIT_WARMUP)),
    "C-nofile-cleanneg": dict(ARMS["C-nofile"], clean_negatives=dict(CLEAN_NEGATIVES)),
    "C-split-lambda-cleanneg": dict(_C_SPLIT, split=_split("mean", 0.1, SPLIT_WARMUP),
                                    clean_negatives=dict(CLEAN_NEGATIVES)),
    # two standard HGT layers, the same inputs and admitted R, mean pooling, file loss alone
    "A-file-full": dict(_BASE, store="contract", inputs=FULL, attr=True, node_loss=None, file_loss="all",
                        split=_split("mean", 1.0, 0)),
})
SPLIT_ARMS = ("C-split-detach", "C-split-lambda", "C-split-LAE", "C-nofile-cleanneg", "C-split-lambda-cleanneg",
              "A-file-full")
# Arms the packed file-store engine accepts: graph arms get its engine tag, no-graph arms run unchanged.
# Step B (docs/stage2_confirm.md): two further degree-preserving rewirings, each its own arm with
# a fresh rewire-v2 specification; seed 0 stays the published C-nofile-rewire.
ARMS.update({f"C-nofile-rewire-s{s}": dict(ARMS["C-nofile-rewire"], rewire=dict(REWIRE, seed=s)) for s in (1, 2)})
JOINT_GRAPH_ARMS = ("B", "C", "C-node", "C-nofile", "C-filepos", "C-nofile-avg", "C-nofile-rewire",
                    "C-nofile-rewire-s1", "C-nofile-rewire-s2")
JOINT_LOCAL_ARMS = ("L-full", "L-type", "L-N1", "L-N2")
# Historical file benchmark only. Leave C and all prior experiment registries intact.
# No direct node loss still uses C's frozen, cross-fitted local scores. The file
# gradient flows through LogAvgExp and the graph correction in all three cases.
FILE_SPECS = {
    "C-b0": dict(ARMS["C"], node_loss=None),
    "C-dl": dict(ARMS["C"], file_loss="dl"),
    "C-b0-dl": dict(ARMS["C"], node_loss=None, file_loss="dl"),
}
FILE_ARMS = tuple(FILE_SPECS)
FILE_PROTOCOL = Path(__file__).with_name("protocol_file.json")
# Step D (docs/stage2_n3.md): N3, training-only teacher supervision. Each arm is its matched
# reference plus one auxiliary target set (teacher.targets.ARM_SETS values). The baselines C,
# C-b0 and C-nofile are refitted in the same study, on the same code, as the teacher arms.
N3_TEACHER_SPECS = {
    "C-b0-N3": dict(FILE_SPECS["C-b0"], aux="llm"),
    "C-N3": dict(ARMS["C"], aux="llm"),
    "C-nofile-N3": dict(ARMS["C-nofile"], aux="llm"),
    "C-nofile-N3-shuf": dict(ARMS["C-nofile"], aux="llm_shuffled"),
    "C-nofile-N3-ctx": dict(ARMS["C-nofile"], aux="llm_ctx"),
}
N3_FILE_ARMS = ("C", "C-b0", "C-b0-N3", "C-N3")          # file study: file predictions only
N3_LOCATOR_ARMS = ("C-nofile", "C-nofile-N3", "C-nofile-N3-shuf", "C-nofile-N3-ctx")
N3_ARMS = N3_FILE_ARMS + N3_LOCATOR_ARMS
N3_PROTOCOL = Path(__file__).with_name("protocol_n3.json")


def n3_study():
    """Set by the Step D runner for its own processes (and pool workers)."""
    return os.environ.get("STAGE2_N3") == "1"


# Inner-fit audit fields kept in Step D results (the outer fit keeps its whole audit).
N3_AUDIT = ("local", "local_train_sha256", "local_partition_sha256", "file_objective", "parameters", "weights",
            "gradients", "aux", "deployment_check", "post_readout", "train_seconds")
# Teacher arms (C plus an auxiliary field loss) are added by ``semgraph.stage2.teacher.arms``.


def arm_spec(name, policy="orig"):
    from semgraph.stage2.teacher import arms as teacher_arms
    table = dict(ARMS, **teacher_arms.ARMS, **FILE_SPECS, **N3_TEACHER_SPECS)
    if name not in table:
        raise ValueError(f"unknown arm {name!r} (one of {sorted(table)})")
    if name in SPLIT_ARMS and policy != "orig":
        raise ValueError("Step A requires the original node policy")
    spec = dict(table[name], name=name)
    if spec["node_loss"] == "policy":
        spec["node_loss"] = policy
    engine = os.environ.get("STAGE2_ENGINE", "dgl")
    if name in FILE_ARMS and (engine != "joint-packed" or policy != "orig"):
        raise ValueError("File-loss study requires joint-packed and the original node policy")
    if name in N3_TEACHER_SPECS and (engine != "joint-packed" or policy != "orig"):
        raise ValueError("Step D teacher arms require joint-packed and the original node policy")
    if engine not in ("dgl", "packed", "joint-packed"):
        raise ValueError(f"Unknown STAGE2_ENGINE={engine}")
    if engine == "joint-packed":
        accepted = JOINT_GRAPH_ARMS + JOINT_LOCAL_ARMS + SPLIT_ARMS + FILE_ARMS + tuple(N3_TEACHER_SPECS)
        if name not in accepted:
            raise ValueError(f"STAGE2_ENGINE=joint-packed accepts {', '.join(accepted)}")
        if name in SPLIT_ARMS:
            spec["engine"] = SPLIT_ENGINE
        elif spec["graph"]:
            spec["engine"] = "joint-packed-v1"
    if engine == "packed":
        if name not in ("P0", "P1", "P2", "P3", "P1-local"):
            raise ValueError("STAGE2_ENGINE=packed is for the pilot only")
        if spec["graph"]:
            spec["engine"] = "packed-v1"   # included in the fold digest
    return spec


def config(spec, category, fold, seed, batch_files, store_manifest, split_sha, inner_threshold):
    n2 = (store_manifest.get("n2") or {}).get(spec["n2_mode"]) if "n2" in spec["inputs"] else None
    return {"protocol": "stage2-fold-local-v1", "arm": spec, "category": category, "fold": fold,
            "seed": seed, "batch_files": batch_files,
            "schedule": {"epochs": EPOCHS, "lr": LR, "max_lr": MAX_LR, "hidden": HIDDEN, "heads": HEADS,
                         "layers": LAYERS, "lambda_f": LAMBDA_F, "alpha": ALPHA, "tau": TAU,
                         "temperature": TEMPERATURE},
            "store": {k: store_manifest.get(k) for k in ("version", "n1", "edges", "normalize", "graph_sha256",
                                                         "variant", "level")},
            "n2": None if n2 is None else {k: n2.get(k) for k in ("version", "mode", "encoder")},
            "split_sha256": split_sha, "inner_threshold": inner_threshold}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


# --------------------------------------------------------------------------- session

class Session:
    """One arm's data on a device: the graph, inputs, R attributes, file batches."""

    def __init__(self, data, spec, device="cpu", seed=1, *, train_files):
        import torch

        from semgraph.stage2 import model as M
        self.data, self.spec, self.device = data, spec, device
        self.joint = spec.get("engine") in ("joint-packed-v1", SPLIT_ENGINE)
        self.packed = self.joint or spec.get("engine") == "packed-v1"
        self._batches = {}
        self.inputs = data.inputs(spec["inputs"])
        self.dims = {m: x.shape[1] for m, x in self.inputs.items()}
        self.x = np.concatenate([self.inputs[m] for m in spec["inputs"]], 1)
        if not spec["graph"]:
            return
        edges, self.rewire_audit = data.edges(), None
        if spec.get("rewire"):                          # structure control: same nodes, rewired targets
            from semgraph.stage2 import rewire
            edges, self.rewire_audit = rewire.rewire(data, edges, spec["rewire"])
        self.graph, self.by_type, hetero = M.hetero_graph(data.nodes, edges, device)
        self.ntype_of = [r["type"] for r in data.nodes]
        self.hetero = np.array(hetero)
        for nt, positions in self.by_type.items():
            pos = np.array(positions)
            for m, x in self.inputs.items():
                self.graph.nodes[nt].data[m] = torch.tensor(x[pos], device=device)
            self.graph.nodes[nt].data["local"] = torch.zeros(len(pos), device=device)
        if spec["attr"]:
            attr = torch.tensor(data.edge_attributes(train_files, seed), device=device)
            self.dims["attr"] = attr.shape[1]
            for key in self.graph.canonical_etypes:
                self.graph.edges[key].data["u"] = attr[self.graph.edges[key].data["eid"]]
        self.etypes = list(self.graph.canonical_etypes)
        self.label = torch.tensor(data.label, device=device)
        self.scored = torch.tensor(data.scored, device=device)
        self.node_file = torch.tensor(data.node_file, device=device)

    def set_local(self, a):
        import torch
        self._batches.clear()
        for nt, positions in self.by_type.items():
            self.graph.nodes[nt].data["local"] = torch.tensor(a[np.array(positions)], device=self.device)

    def typed_ids(self, f):
        if not hasattr(self, "_typed"):
            self._typed = {}
        if f not in self._typed:
            ids = {}
            for i in self.data.by_file[f]:
                ids.setdefault(self.ntype_of[i], []).append(int(self.hetero[i]))
            self._typed[f] = ids
        return self._typed[f]

    def subgraph(self, files):
        import dgl
        import torch
        key = tuple(files)
        if self.packed and key in self._batches:
            return self._batches[key]
        ids = {nt: [] for nt in self.graph.ntypes}
        for f in files:
            for nt, v in self.typed_ids(f).items():
                ids[nt].extend(v)
        indices = {nt: torch.tensor(sorted(v), dtype=torch.long, device=self.device) for nt, v in ids.items()}
        sub = dgl.node_subgraph(self.graph, indices)
        if self.packed:
            from semgraph.stage2.packed import Plan
            sub._stage2_plan = Plan(sub, self.spec["attr"])
            self._batches[key] = sub
        return sub

    def file_logits(self, model, files, pos, s, h, chunk=None):
        """File logits of ``files`` from the outputs of the batch ``chunk`` (default: ``files``).
        C-filepos pools only the line-eligible positives of a batch, so ``files`` can be a
        subset; the packed plan is cached on the batch's subgraph per pooled file list."""
        if not self.joint:
            return model.file_logits(*file_pools(self, files, pos, s, h))
        return self._file_plan(files, pos, chunk).logits(model, s)

    def _file_plan(self, files, pos, chunk=None):
        from semgraph.stage2.packed import FilePlan
        sub = self.subgraph(chunk if chunk is not None else files)
        plans = getattr(sub, "_file_plans", None)
        if plans is None:
            plans = {}
            sub._file_plans = plans
        key = tuple(files)
        if key not in plans:
            plans[key] = FilePlan(self, files, pos)
        return plans[key]

    def split_file_logits(self, model, files, pos, h, chunk=None):
        """File logits of the split head: per-node evidence u = w^T h + b pooled over each file's
        scored nodes (mean, or LogAvgExp at the head's temperature). ``h`` may be gated."""
        import torch
        split = self.spec["split"]
        u = model.file_evidence(h)
        if self.joint:
            return self._file_plan(files, pos, chunk).pool(u, split["pool"], split["temperature"])
        t, pooled = split["temperature"], []
        for v in file_pools(self, files, pos, u, h)[0]:
            if not len(v):
                raise ValueError("A file in the batch has no scored nodes")
            pooled.append(v.mean() if split["pool"] == "mean"
                          else t * (torch.logsumexp(v / t, 0) - math.log(len(v))))
        return torch.stack(pooled)

    def batch_outputs(self, model, files):
        """(node positions, logits s, representation d or h, last hidden h) for a file batch."""
        import torch
        sub = self.subgraph(files)
        out = model(sub)
        pos, s, rep, h = [], [], [], []
        for nt in sub.ntypes:
            if sub.num_nodes(nt) == 0:
                continue
            pos.append(sub.nodes[nt].data["pos"])
            s.append(out[nt]["s"])
            rep.append(out[nt]["d"] if out[nt]["d"] is not None else out[nt]["h"])
            h.append(out[nt]["h"])
        return torch.cat(pos), torch.cat(s), torch.cat(rep), torch.cat(h)


def batches(files, size):
    files = sorted(files)
    return [files[i:i + size] for i in range(0, len(files), size)] if size else [files]


def file_pools(session, files, pos, s, h):
    """Per file of ``files`` (in order) its scored nodes' logits and hidden states."""
    nf = session.node_file[pos]
    keep = session.scored[pos]
    out_s, out_h = [], []
    for f in files:
        sel = (nf == session.data.file_index[f]) & keep
        out_s.append(s[sel])
        out_h.append(h[sel])
    return out_s, out_h


# --------------------------------------------------------------------------- training

def build_model(session, spec, aux_fields=None):
    from semgraph.stage2 import model as M
    return M.Student(session.graph.ntypes, session.etypes, session.dims, inputs=spec["inputs"], attr=spec["attr"],
                     correction=spec["correction"], readout=spec["readout"], hidden=HIDDEN, heads=HEADS,
                     layers=LAYERS, temperature=TEMPERATURE, aux_fields=aux_fields,
                     split=bool(spec.get("split"))).to(session.device)


def file_loss_files(data, spec, train_files):
    if spec["file_loss"] == "all":
        return list(train_files)
    if spec["file_loss"] == "dl":
        # Match both labels by their sampling family, including paired negatives.
        return [f for f in train_files if data.rows[f]["family"] in ("DAppSCAN", "LLMAV")]
    if spec["file_loss"] == "line_positive":
        return [f for f in train_files if data.rows[f]["line_eligible"] and data.rows[f]["target"]]
    return []


def file_objective(data, spec, train_files):
    """Audit one training partition. Only the file BCE sees the source mask."""
    included = file_loss_files(data, spec, train_files)
    if len(set(train_files)) != len(train_files) or {int(data.rows[f]["target"]) for f in included} != {0, 1}:
        raise ValueError("File-loss study requires unique training files and both included labels")

    def counts(files):
        return dict(Counter(data.rows[f]["family"] for f in files))

    return {"beta": int(spec["node_loss"] is not None), "families": counts(train_files),
            "included": counts(included), "n_files": len(included),
            "included_sha256": digest(sorted(included))}


GRADIENT_EPOCHS = ("first", "middle", "last")


def _flat_grad(term, params):
    import torch
    grads = torch.autograd.grad(term, params, retain_graph=True, allow_unused=True)
    return torch.cat([(g if g is not None else torch.zeros_like(p)).reshape(-1) for g, p in zip(grads, params)])


def split_lambda(split, epoch):
    """The encoder gate at a 0-based epoch: zero during the warm-up, then the arm's lambda."""
    return 0.0 if epoch < split["warmup_epochs"] else float(split["lambda"])


def gate(h, lam):
    """h_file = stopgrad(h) + lam (h - stopgrad(h)): forward value h, gradient into h scaled by lam."""
    if lam == 1.0:
        return h
    if lam == 0.0:
        return h.detach()
    d = h.detach()
    return d + lam * (h - d)


def split_probes(split, epochs=None):
    """1-based audit epochs, the same for every split arm: first, the last epoch of the standard
    warm-up, the first epoch after it, middle, last (1, 10, 11, 25, 50 at 50 epochs)."""
    epochs = epochs or EPOCHS
    w = split["warmup_epochs"] or SPLIT_WARMUP
    return sorted({e for e in (1, w, w + 1, epochs // 2, epochs) if 1 <= e <= epochs})


def _split_groups(model):
    """Parameter groups of the split audit: the shared encoder (input projections and the HGT
    layers before the correction), the node-only path (correction and output), the file head."""
    enc = [p for m in (model.proj, model.layers) for p in m.parameters() if p.requires_grad]
    node = [p for name in ("correct", "out") if getattr(model, name, None) is not None
            for p in getattr(model, name).parameters() if p.requires_grad]
    head = [p for p in model.evidence.parameters() if p.requires_grad]
    return enc, node, head


def _cosine(a, b):
    import torch.nn.functional as F
    if a is None or b is None or float(a.norm()) == 0.0 or float(b.norm()) == 0.0:
        return None                                        # undefined for a zero-norm gradient
    return float(F.cosine_similarity(a, b, dim=0))


def train_model(session, spec, train_files, seed, batch_files, aux=None, log=print, *, probe_epochs=None):
    """(model, audit). The audit holds the node-loss weights and, where more than one loss
    term trains the model, the gradient of each term (node, file, aux) over all parameters at
    the first, middle and last epoch: norms and pairwise cosines (proposal 6.2)."""
    import torch
    import torch.nn.functional as F

    from semgraph.stage2 import losses
    torch.manual_seed(seed)
    data = session.data
    split = spec.get("split")
    if spec.get("clean_negatives"):
        if spec["node_loss"] != "orig":
            raise ValueError("Clean-file negatives are defined for the original node loss only")
        weights, weight_audit = losses.clean_negative_weights(data, train_files)
    else:
        weights, weight_audit = (losses.node_weights(data, train_files, ALPHA if spec["node_loss"] == "bal" else 0.0,
                                                     TAU)
                                 if spec["node_loss"] else (np.zeros(len(data.nodes), np.float32), None))
    w = torch.tensor(weights, device=session.device)
    objective = (file_objective(data, spec, train_files)
                 if spec.get("name") in FILE_ARMS or (n3_study() and spec.get("name") in N3_FILE_ARMS) else None)
    file_targets = {f: float(data.rows[f]["target"]) for f in file_loss_files(data, spec, train_files)}
    model = build_model(session, spec, aux.fields if aux else None)
    if spec["fixed_readout"]:
        with torch.no_grad():
            model.file_bias.zero_()
            model.file_scale.fill_(math.log(math.e - 1))         # gamma = 1
        model.file_bias.requires_grad_(False)
        model.file_scale.requires_grad_(False)
    params = [p for p in model.parameters() if p.requires_grad]
    # Gradient probes compare terms on the parameters they share: the teacher heads (trained by
    # the auxiliary term alone) are left out when present. Unchanged for arms without them.
    probe_params = ([p for n, p in model.named_parameters() if p.requires_grad and not n.startswith("aux.")]
                    if aux is not None else params)
    opt = torch.optim.Adam(params, lr=LR)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=MAX_LR, total_steps=EPOCHS)
    probes = dict(zip((0, EPOCHS // 2, EPOCHS - 1), GRADIENT_EPOCHS))
    gradients = []
    split_audit = []
    if split:
        enc_params, node_params, head_params = _split_groups(model)
        audit_epochs = {e - 1 for e in split_probes(split)}
    model.train()
    n_files = max(len(file_targets), 1)
    chunks = batches(train_files, batch_files)
    targets = {}
    t0 = last = time.monotonic()
    last_epoch = 0
    # The benchmark executes a prefix of the real schedule, with no result files.
    steps = EPOCHS if probe_epochs is None else probe_epochs
    times = []
    for epoch in range(steps):
        opt.zero_grad()
        # Joint runs preserve the gradient audit on both training objectives.
        sums = {} if epoch in probes and (not session.packed or session.joint) and not split else None
        lam = split_lambda(split, epoch) if split else None
        ssum = {} if split and epoch in audit_epochs else None
        for batch_id, chunk in enumerate(chunks):
            pos, s, rep, h = session.batch_outputs(model, chunk)
            terms = {}
            if spec["node_loss"] and session.packed:
                # In the packed engine the subgraph has a fixed node order. Cache
                # target indices once and avoid a GPU -> host sync every batch.
                if batch_id not in targets:
                    wi = w[pos]
                    sel = torch.nonzero(wi > 0, as_tuple=True)[0]
                    targets[batch_id] = (sel, wi[sel], session.label[pos[sel]])
                sel, weight, y_node = targets[batch_id]
                if sel.numel():
                    terms["node"] = (weight * F.binary_cross_entropy_with_logits(
                        s.index_select(0, sel), y_node, reduction="none")).sum()
            elif spec["node_loss"]:
                wi = w[pos]
                sel = wi > 0
                if sel.any():
                    terms["node"] = (wi[sel] * F.binary_cross_entropy_with_logits(
                        s[sel], session.label[pos][sel], reduction="none")).sum()
            if file_targets:
                files = [f for f in chunk if f in file_targets]
                if files:
                    y = torch.tensor([file_targets[f] for f in files], device=session.device)
                    if split:
                        logits = session.split_file_logits(model, files, pos, gate(h, lam), chunk)
                    else:
                        logits = session.file_logits(model, files, pos, s, h, chunk)
                    terms["file"] = LAMBDA_F * F.binary_cross_entropy_with_logits(logits, y, reduction="sum") / n_files
                    if ssum is not None:
                        # Diagnostic only: the same file loss through an ungated head (identical
                        # forward values), differentiated without touching .grad or the optimiser.
                        raw = LAMBDA_F * F.binary_cross_entropy_with_logits(
                            session.split_file_logits(model, files, pos, h, chunk), y, reduction="sum") / n_files
                        for key, term, group in (("file_raw/encoder", raw, enc_params),
                                                 ("file_delivered/encoder", terms["file"], enc_params),
                                                 ("file/node_path", terms["file"], node_params),
                                                 ("file/head", terms["file"], head_params)):
                            if group:
                                g = _flat_grad(term, group)
                                ssum[key] = g if key not in ssum else ssum[key] + g
            if aux is not None:
                terms["aux"] = aux.loss(model, pos, rep)
            live = {k: v for k, v in terms.items() if v.requires_grad}
            if ssum is not None and "node" in live:
                for key, group in (("node/encoder", enc_params), ("node/node_path", node_params)):
                    if group:
                        g = _flat_grad(live["node"], group)
                        ssum[key] = g if key not in ssum else ssum[key] + g
            if sums is not None:
                for k, v in live.items():
                    g = _flat_grad(v, probe_params)
                    sums[k] = g if k not in sums else sums[k] + g
            if live:
                sum(live.values()).backward()
        if sums is not None and objective is not None:
            expected = ({"file", "node"} if objective["beta"] else {"file"}) | ({"aux"} if aux is not None else set())
            if set(sums) != expected or not all(torch.isfinite(g).all() for g in sums.values()):
                raise ValueError("Missing, unexpected or non-finite file-study gradients")
        if sums is not None and aux is not None and "aux" not in sums:
            raise ValueError("The teacher term reached no node of this partition at a probe epoch")
        if sums is not None and aux is not None and n3_study():
            if not all(torch.isfinite(g).all() for g in sums.values()):
                raise ValueError("Non-finite Step D gradients")
        if sums is not None and (len(sums) > 1 or objective is not None):
            names = sorted(sums)
            gradients.append({"epoch": probes[epoch], "norm": {k: float(sums[k].norm()) for k in names},
                              "cosine": {f"{a}/{b}": float(F.cosine_similarity(sums[a], sums[b], dim=0))
                                         for i, a in enumerate(names) for b in names[i + 1:]}})
        if ssum is not None:
            norm = {k: float(v.norm()) for k, v in sorted(ssum.items())}
            node_n = norm.get("node/encoder")
            split_audit.append({
                "epoch": epoch + 1, "lambda": lam, "norm": norm,
                "ratio_file_raw_to_node": (norm["file_raw/encoder"] / node_n
                                           if node_n and "file_raw/encoder" in norm else None),
                "ratio_file_delivered_to_node": (norm["file_delivered/encoder"] / node_n
                                                 if node_n and "file_delivered/encoder" in norm else None),
                "cosine_node_file_raw": _cosine(ssum.get("node/encoder"), ssum.get("file_raw/encoder")),
                "cosine_node_file_delivered": _cosine(ssum.get("node/encoder"), ssum.get("file_delivered/encoder"))})
        opt.step()
        sched.step()
        done = epoch + 1
        if probe_epochs is not None or done in (1, 2, steps) or done % 5 == 0:
            if torch.device(session.device).type == "cuda":
                torch.cuda.synchronize(session.device)
            now = time.monotonic()
            rate = (now - last) / (done - last_epoch)
            times.append(rate)
            log(f"  epoch {done}/{steps} batches={len(chunks)} elapsed={now - t0:.1f}s "
                f"seconds/epoch={rate:.3f} remaining_fit={(steps - done) * rate:.0f}s")
            last, last_epoch = now, done
    audit = {"weights": weight_audit, "gradients": gradients}
    if objective is not None:
        audit["file_objective"] = objective
    if split:
        audit["split_gradients"] = split_audit
    if probe_epochs is not None:
        audit["probe_seconds"] = times
    return model, audit


def predict(session, model, files, batch_files):
    """(node logits over all nodes (nan elsewhere), {file: file logit or None}, {file: pooled s})."""
    import torch
    model.eval()
    logits = np.full(len(session.data.nodes), np.nan, dtype=np.float32)
    file_logit = {}
    with torch.no_grad():
        for chunk in batches(files, batch_files):
            pos, s, _, h = session.batch_outputs(model, chunk)
            logits[pos.cpu().numpy()] = s.cpu().numpy()
            if session.spec.get("split"):
                fs = session.split_file_logits(model, chunk, pos, h)
            elif session.spec["readout"]:
                fs = session.file_logits(model, chunk, pos, s, h)
            else:
                continue
            for f, v in zip(chunk, fs.cpu().numpy()):
                file_logit[f] = float(v)
    return logits, file_logit


def fit_readout(scores, labels, device="cpu"):
    """b0 and gamma > 0 of p_f = sigmoid(b0 + gamma A_f) on fixed pooled scores (C-nofile, C-filepos)."""
    import torch
    a = torch.tensor(scores, dtype=torch.float32, device=device)
    y = torch.tensor(labels, dtype=torch.float32, device=device)
    b = torch.zeros(1, device=device, requires_grad=True)
    g = torch.zeros(1, device=device, requires_grad=True)
    opt = torch.optim.LBFGS([b, g], lr=1, max_iter=100, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(b + torch.nn.functional.softplus(g) * a, y)
        loss.backward()
        return loss
    opt.step(closure)
    return float(b), float(torch.nn.functional.softplus(g))


def lae(values, t=TEMPERATURE):
    values = np.asarray(values, dtype=np.float64)
    return float(t * (np.logaddexp.reduce(values / t) - math.log(len(values))))


# --------------------------------------------------------------------------- one fold

def fit_and_predict(data, spec, train_files, test_files, seed, batch_files, device, aux=None, log=print):
    """Train on ``train_files`` and score ``test_files``: (node logits, file logits, audit)."""
    from semgraph.stage2 import local, losses
    # A worker builds one store per process with default options: an arm whose R shuffle or N2
    # mode differs from the store's would otherwise run silently with the store's (pool bug).
    if bool(spec["shuffle_r"]) != bool(getattr(data, "shuffle_r", None)) or \
            spec["n2_mode"] != getattr(data, "n2_mode", "context"):
        raise ValueError(f"{spec['name']}: store built with shuffle_r={getattr(data, 'shuffle_r', None)} "
                         f"n2_mode={getattr(data, 'n2_mode', 'context')}, arm needs shuffle_r={spec['shuffle_r']} "
                         f"n2_mode={spec['n2_mode']}")
    audit = {}
    if spec.get("split") or spec.get("clean_negatives"):
        p, q, u = losses.populations(data, train_files)
        audit["populations"] = {"P_files": len(p), "Q_files": len(q), "U_files": len(u),
                                "P_task_nodes": int(len(data.nodes_of(train_files)))}
    session = Session(data, spec, device, seed, train_files=train_files)
    if spec.get("rewire"):
        audit["rewire"] = session.rewire_audit
    if spec["shuffle_r"]:
        audit["r_shuffle"] = data.shuffle_stats
    a = None
    if spec["local"]:
        a, audit["local"] = local.cross_fit(data, session.x, train_files, device,
                                            rest_mode=spec.get("local_test", "full"))
        if spec.get("rewire") or spec["name"] in SPLIT_ARMS + FILE_ARMS or expanded_export() or n3_study():
            # Historical folds saved held-out values and outer fit counts only.
            # Fingerprint every training node, including unscored context nodes.
            idx = np.sort(np.concatenate([np.asarray(data.by_file[f]) for f in train_files]))
            h = hashlib.sha256(idx.astype("<i8").tobytes())
            h.update(a[idx].astype("<f4").tobytes())
            audit["local_train_sha256"] = h.hexdigest()
            audit["local_partition_sha256"] = digest(sorted(
                (f, local.inner_fold(data.rows[f]["split_group"])) for f in train_files))
    if not spec["graph"]:                               # the no-graph row: the local score itself
        logits = np.full(len(data.nodes), np.nan, dtype=np.float32)
        idx = np.array([i for f in test_files for i in data.by_file[f]], dtype=np.int64)
        logits[idx] = a[idx]
        audit["_local"] = a
        file_logit = {}
        if spec["post_readout"]:
            # LogAvgExp of the local score over each file's scored nodes; b0 and gamma fitted on
            # the training files' out-of-fold scores (no file was scored by a model fitted on it)
            def pooled(f):
                return lae(a[[i for i in data.by_file[f] if data.scored[i]]])
            b0, gamma = fit_readout([pooled(f) for f in train_files], data.file_label(train_files), device)
            file_logit = {f: b0 + gamma * pooled(f) for f in test_files}
            audit["post_readout"] = {"b0": b0, "gamma": gamma, "training_scores": "out_of_fold"}
        return logits, file_logit, audit
    session.set_local(a if a is not None else np.zeros(len(data.nodes), np.float32))
    t0 = time.time()
    model, train_audit = train_model(session, spec, train_files, seed, batch_files, aux, log)
    audit.update(train_audit)
    audit["train_seconds"] = time.time() - t0
    audit["parameters"] = parameter_counts(model)
    if spec["attr"]:
        audit["r_admitted"] = data.admission
    audit["_local"] = a
    if session.joint:
        session._batches.clear()  # release training graphs before inference
    logits, file_logit = predict(session, model, test_files, batch_files)
    if aux is not None:
        # Compare raw model outputs on both sides, before any post-fit file readout (C-nofile).
        audit["aux"] = aux.audit
        audit["deployment_check"] = deployment_check(session, model, test_files, batch_files, logits, file_logit)
    if spec["post_readout"]:
        train_logits, _ = predict(session, model, train_files, batch_files)
        pooled = [lae(train_logits[[i for i in data.by_file[f] if data.scored[i]]]) for f in train_files]
        b0, gamma = fit_readout(pooled, data.file_label(train_files), device)
        file_logit = {f: b0 + gamma * lae(logits[[i for i in data.by_file[f] if data.scored[i]]]) for f in test_files}
        audit["post_readout"] = {"b0": b0, "gamma": gamma}
    return logits, file_logit, audit


def parameter_counts(model):
    """Trainable parameters in total and by part (the capacity of C against C-node)."""
    parts = {"total": sum(p.numel() for p in model.parameters() if p.requires_grad)}
    for name in ("proj", "layers", "correct", "out", "aux", "evidence"):
        module = getattr(model, name, None)
        if module is not None:
            parts[name] = sum(p.numel() for p in module.parameters() if p.requires_grad)
    if model.correction == "local":                  # C-node's HGT layers run but never reach the logit
        parts["unused_layers"] = parts.get("layers", 0)
    return parts


def deployment_check(session, model, files, batch_files, logits, file_logit):
    """Scores without the auxiliary heads must equal the scores with them (no inference
    dependency on the teacher); raises otherwise."""
    import torch.nn as nn
    heads, model.aux = model.aux, nn.ModuleDict()
    try:
        again, file_again = predict(session, model, files, batch_files)
    finally:
        model.aux = heads
    idx = ~np.isnan(logits)
    node_gap = float(np.abs(again[idx] - logits[idx]).max()) if idx.any() else 0.0
    file_gap = max((abs(file_again[f] - v) for f, v in file_logit.items()), default=0.0)
    if node_gap or file_gap:
        raise RuntimeError(f"removing the teacher heads changed scores (node {node_gap}, file {file_gap})")
    return {"node_max_abs_change": node_gap, "file_max_abs_change": file_gap, "heads_removed": sorted(heads.keys())}


def inner_split(category_folds, fold, train_files):
    """Inner held-out files: the training files of outer fold (fold + 1) % 5."""
    k = (fold + 1) % len(category_folds)
    held = set(category_folds[k][1]) & set(train_files)
    return [f for f in train_files if f not in held], sorted(held)


def write_csv(path, header, rows):
    with gzip.open(path, "wt", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(header)
        w.writerows(rows)


NODE_HEADER = ["fold", "file", "source", "split_group", "key", "type", "group", "label", "logit", "exposed", "local"]
# Step A: every scored node of every test file, with its population (P line task, Q weak zero,
# U no usable line label) and label provenance; the legacy nodes table keeps P alone.
ALL_NODE_HEADER = ["fold", "file", "source", "family", "split_group", "key", "type", "group", "population",
                   "target", "label", "label_source", "logit", "exposed"]


def all_node_rows(data, fold, files, logits, train_files=()):
    groups = exposed_groups(data, train_files)
    rows = []
    for i in data.nodes_of(files, task=False):
        r, f = data.nodes[i], data.nodes[i]["file"]
        row = data.rows[f]
        if data.task_node[i]:
            pop, label, provenance = "P", int(data.label[i]), "observed"
        elif not row["target"]:
            pop, label, provenance = "Q", 0, "weak_zero"
        else:
            pop, label, provenance = "U", "", "none"
        if not np.isfinite(logits[i]):
            raise ValueError(f"Non-finite node logit in {f}")
        rows.append([fold, f, row["source"], row["family"], row["split_group"], r["key"], r["type"], r["group"],
                     pop, int(row["target"]), label, provenance, float(logits[i]),
                     int(row["split_group"] in groups)])
    return rows


FILE_HEADER = ["fold", "file", "source", "family", "split_group", "target", "logit", "nodes", "types", "exposed"]


def exposed_groups(data, train_files):
    """The split groups of the training files (proposal 3.1: a held-out record is exposed
    when a training file of the same store shares its group)."""
    return {data.rows[f]["split_group"] for f in train_files}


def node_rows(data, fold, files, logits, train_files=(), local=None):
    groups = exposed_groups(data, train_files)
    rows = []
    for i in data.nodes_of(files):
        r, f = data.nodes[i], data.nodes[i]["file"]
        rows.append([fold, f, data.rows[f]["source"], data.rows[f]["split_group"], r["key"], r["type"],
                     r["group"], int(data.label[i]), float(logits[i]), int(data.rows[f]["split_group"] in groups),
                     "" if local is None else float(local[i])])
    return rows


def file_rows(data, fold, files, file_logit, train_files=()):
    groups = exposed_groups(data, train_files)
    rows = []
    for f in files:
        scored = [i for i in data.by_file[f] if data.scored[i]]
        types = Counter(data.nodes[i]["type"] for i in scored)
        d = data.describe_file(f)
        rows.append([fold, f, d["source"], d["family"], d["split_group"], d["target"], file_logit.get(f),
                     len(scored), json.dumps(dict(sorted(types.items()))), int(d["split_group"] in groups)])
    return rows


def prediction_hashes(folder, config):
    """Bind exports to the fold. File-study folds never export node predictions."""
    names = ["files"]
    if config.get("study") == "n3":
        # Step D: file arms export file tables only; locator arms add node tables.
        if config["arm"].get("name") in N3_LOCATOR_ARMS:
            names.append("nodes")
        names += ["inner_" + name for name in names]
        return {n: hashlib.sha256((folder / (n + ".csv.gz")).read_bytes()).hexdigest() for n in names}
    nodes = config["arm"]["node_loss"] and config["arm"].get("name") not in FILE_ARMS
    if nodes:
        names.append("nodes")
    if config["inner_threshold"]:
        names += ["inner_" + name for name in names]
    if nodes:
        names.append("all_nodes")
    return {n: hashlib.sha256((folder / (n + ".csv.gz")).read_bytes()).hexdigest() for n in names}


def expanded_export():
    """Step B: every node-scoring arm also writes the expanded all_nodes table (output only;
    configuration digests unchanged). Set by the Step B runner for its own processes."""
    return os.environ.get("STAGE2_EXPANDED_EXPORT") == "1"


def run_fold(data, spec, category, fold, category_folds, split_sha, out, seed=1, batch_files=16, device="cpu",
             inner_threshold=False, aux_loader=None, log=print):
    import platform

    from semgraph.stage2.data import composition, write_json
    if spec.get("aux") and aux_loader is None:
        # A teacher arm without its targets would train as its plain reference (silent bypass).
        raise ValueError(f"{spec['name']} has teacher targets ({spec['aux']}) but no target loader")
    if aux_loader is not None and aux_loader.set_name != spec.get("aux"):
        raise ValueError(f"{spec['name']}: loader set {aux_loader.set_name} differs from the arm's {spec.get('aux')}")
    n3 = n3_study() and spec["name"] in N3_ARMS
    if n3_study() and not n3:
        raise ValueError(f"Step D runs only {', '.join(N3_ARMS)}")
    file_study = not n3 and spec["name"] in FILE_ARMS  # C-b0 belongs to both protocols
    export_nodes = spec["node_loss"] and not file_study and not (n3 and spec["name"] in N3_FILE_ARMS)
    if n3:
        if (expanded_export() or spec != arm_spec(spec["name"]) or not inner_threshold or seed != 1
                or batch_files != 256 or len(category_folds) != 5 or not 0 <= fold < 5
                or data.manifest.get("variant") != "V2s" or data.manifest.get("level") != "contract"
                or os.environ.get("STAGE2_ENGINE") != "joint-packed"):
            raise ValueError("Step D requires the pinned joint-packed fit, inner thresholds and batch 256")
        if aux_loader is not None:
            from semgraph.stage2.teacher import targets as T
            if aux_loader.lambda_s != T.LAMBDA_S:
                raise ValueError(f"Step D fixes lambda_s = {T.LAMBDA_S}")
        protocol_sha = hashlib.sha256(N3_PROTOCOL.read_bytes()).hexdigest()
    if file_study:
        if (expanded_export() or spec != arm_spec(spec["name"]) or not inner_threshold or aux_loader is not None
                or seed != 1 or batch_files != 256 or len(category_folds) != 5 or not 0 <= fold < 5
                or data.manifest.get("variant") != "V2s" or data.manifest.get("level") != "contract"):
            raise ValueError("File-loss study requires the pinned C fit and file-only exports")
        protocol_sha = hashlib.sha256(FILE_PROTOCOL.read_bytes()).hexdigest()
    if expanded_export():
        from semgraph.stage2 import confirm_auto
        confirm_auto.protocol()
        if os.environ.get("STAGE2_PROTOCOL_SHA256") != confirm_auto.PROTOCOL_SHA256:
            raise ValueError("Missing or mismatching Step B export or protocol hash")
    folder = Path(out) / spec["name"] / category / f"fold-{fold}"
    if file_study and any(folder.glob("*nodes.csv.gz")):
        raise ValueError(f"Unexpected node exports in {folder}")
    cfg = config(spec, category, fold, seed, batch_files, data.manifest, split_sha, inner_threshold)
    if aux_loader is not None:
        cfg["aux"] = aux_loader.describe()
    if n3:
        cfg["study"] = "n3"
    key = digest(cfg)
    result_path = folder / "result.json"
    if result_path.exists():
        old = json.loads(result_path.read_text())
        if old.get("config_sha256") == key:
            if n3 and (old.get("protocol_sha256") != protocol_sha or digest(old["config"]) != key
                       or old.get("prediction_sha256") != prediction_hashes(folder, cfg)):
                raise ValueError(f"Changed Step D fold or protocol in {folder}. Move it aside and resume.")
            if file_study and (old.get("protocol_sha256") != protocol_sha or digest(old["config"]) != key
                               or old.get("prediction_sha256") != prediction_hashes(folder, cfg)):
                raise ValueError(f"Changed file-study fold or protocol in {folder}")
            if spec["name"] in SPLIT_ARMS and (digest(old["config"]) != key or
                    old.get("prediction_sha256") != prediction_hashes(folder, cfg)):
                raise ValueError(f"Changed Step A fold. Move {folder} aside and resume to refit just that fold.")
            if expanded_export() and (not old.get("expanded_export") or digest(old["config"]) != key or
                                      old.get("prediction_sha256") != prediction_hashes(folder, cfg) or
                                      old.get("protocol_sha256") != os.environ.get("STAGE2_PROTOCOL_SHA256")):
                raise ValueError(f"Fold without the matching Step B export or protocol. Move {folder} aside and "
                                 "resume to refit just that fold.")
            log(f"{spec['name']} {category} fold {fold}: present, skipped")
            return old
        raise RuntimeError(f"{result_path} holds another configuration ({old.get('config_sha256', '?')[:12]}); "
                           "use another --out")
    folder.mkdir(parents=True, exist_ok=True)
    train_files, test_files = category_folds[fold]
    result = {"config": cfg, "config_sha256": key, "started": time.time()}
    if inner_threshold:
        inner_train, held = inner_split(category_folds, fold, train_files)
        aux = aux_loader.for_files(inner_train) if aux_loader else None
        if aux is not None and not aux.by_field:
            raise ValueError(f"{spec['name']} {category} fold {fold}: no learnable teacher target in the inner fit")
        log(f"{spec['name']} {category} fold {fold} inner train={len(inner_train)} batch={batch_files}")
        logits, file_logit, audit = fit_and_predict(data, spec, inner_train, held, seed, batch_files, device, aux, log)
        local = audit.pop("_local", None)
        idx = data.nodes_of(held)
        thresholds = {}
        if export_nodes:
            thresholds["node"] = best_threshold(logits[idx], data.label[idx])[0]
            write_csv(folder / "inner_nodes.csv.gz", NODE_HEADER, node_rows(data, fold, held, logits, inner_train, local))
        if file_logit:
            files = [f for f in held if file_logit.get(f) is not None]
            thresholds["file"] = best_threshold(np.array([file_logit[f] for f in files]), data.file_label(files))[0]
            write_csv(folder / "inner_files.csv.gz", FILE_HEADER, file_rows(data, fold, held, file_logit, inner_train))
        result["inner"] = {"held_out_files": len(held), "thresholds": thresholds}
        if file_study:
            if os.environ.get("STAGE2_FILE_REFERENCE"):
                from semgraph.stage2.file_auto import check_local
                result["inner"]["local_check"] = check_local(data, category, fold, held, local, True)
            for field in ("local", "local_train_sha256", "local_partition_sha256", "file_objective",
                          "parameters", "weights", "gradients"):
                result["inner"][field] = audit[field]
        if spec.get("rewire") or expanded_export():
            for field in ("local", "local_train_sha256", "local_partition_sha256", "rewire"):
                if field in audit:
                    result["inner"][field] = audit[field]
        if n3:
            for field in N3_AUDIT:
                if field in audit:
                    result["inner"][field] = audit[field]
        if spec["name"] in SPLIT_ARMS:
            for field in ("weights", "populations", "split_gradients", "parameters", "local",
                          "local_train_sha256", "local_partition_sha256", "post_readout"):
                if field in audit:
                    result["inner"][field] = audit[field]
        if "train_seconds" in audit:
            result["inner"]["train_seconds"] = audit["train_seconds"]
        if spec["attr"]:
            result["inner"]["r_admitted"] = audit["r_admitted"]
    aux = aux_loader.for_files(train_files) if aux_loader else None
    if aux is not None and not aux.by_field:
        raise ValueError(f"{spec['name']} {category} fold {fold}: no learnable teacher target in the outer fit")
    log(f"{spec['name']} {category} fold {fold} outer train={len(train_files)} batch={batch_files}")
    logits, file_logit, audit = fit_and_predict(data, spec, train_files, test_files, seed, batch_files, device, aux, log)
    local = audit.pop("_local", None)
    if file_study and os.environ.get("STAGE2_FILE_REFERENCE"):
        from semgraph.stage2.file_auto import check_local
        audit["local_check"] = check_local(data, category, fold, test_files, local, False)
    if export_nodes:
        write_csv(folder / "nodes.csv.gz", NODE_HEADER, node_rows(data, fold, test_files, logits, train_files, local))
        if spec.get("split") or spec.get("clean_negatives") or expanded_export():
            write_csv(folder / "all_nodes.csv.gz", ALL_NODE_HEADER,
                      all_node_rows(data, fold, test_files, logits, train_files))
    if file_logit:
        write_csv(folder / "files.csv.gz", FILE_HEADER, file_rows(data, fold, test_files, file_logit, train_files))
    idx = data.nodes_of(test_files)
    if export_nodes:
        task, y, s = "node", data.label[idx], logits[idx]
    else:
        task, y = "file", data.file_label(test_files)
        s = np.array([file_logit[f] for f in test_files])
    tp, fp, fn = int(((s > 0) & (y == 1)).sum()), int(((s > 0) & (y == 0)).sum()), int(((s <= 0) & (y == 1)).sum())
    result.update(audit=audit, test_files=len(test_files), train_files=len(train_files),
                  test_composition=composition(data, idx), finished=time.time(),
                  quick={f"{task}_f1_all_sources": 2 * tp / max(2 * tp + fp + fn, 1), f"test_{task}s": len(y)},
                  stack=_stack(device), python=platform.python_version())
    if file_study or n3:
        result["protocol_sha256"] = protocol_sha
    if spec["name"] in SPLIT_ARMS or expanded_export() or file_study or n3:
        result["prediction_sha256"] = prediction_hashes(folder, cfg)
    if expanded_export():
        result["expanded_export"] = True
        result["protocol_sha256"] = os.environ.get("STAGE2_PROTOCOL_SHA256")
    write_json(result_path, result)
    score = result["quick"][f"{task}_f1_all_sources"]
    log(f"{spec['name']} {category} fold {fold}: {task} F1 (all sources, logit > 0) {100 * score:.2f}")
    return result


def _stack(device):
    import dgl
    import torch
    out = {"torch": torch.__version__, "dgl": dgl.__version__, "device": str(device)}
    if str(device).startswith("cuda"):
        out["gpu"] = torch.cuda.get_device_name(torch.device(device))
        out["tf32"] = torch.backends.cuda.matmul.allow_tf32
    return out


def run(arms, categories, work_line, work_contract, out, variant="V2s", folds_to_run=range(5), seed=1,
        batch_files=16, device="cpu", policy="orig", inner_threshold=False, lambda_s=None, log=print):
    from mandohgt import b2r_folds

    from semgraph.stage2 import data as D
    from semgraph.stage2 import features
    from semgraph.stage2.teacher import targets as T
    results = []
    for category in categories:
        rows = D.b2r_rows(category)
        for name in arms:
            spec = arm_spec(name, policy)
            level = "node" if spec["store"] == "node" else "contract"
            work = work_line if level == "node" else work_contract
            store = features.store_dir(work, variant, category, level)
            data = D.CategoryData(store, category, level, rows, spec["n2_mode"], spec["shuffle_r"])
            doc, category_folds = D.folds(category, level)
            missing = sorted(set(data.files) ^ set(doc["files"]))
            if missing:
                raise ValueError(f"{category} {level}: store and official fold files differ ({len(missing)}), "
                                 f"e.g. {missing[:3]}")
            split_sha = b2r_folds.digest(doc)
            aux_loader = (T.loader(spec, data, work, T.LAMBDA_S if lambda_s is None else lambda_s, device)
                          if spec.get("aux") else None)
            for fold in folds_to_run:
                results.append(run_fold(data, spec, category, fold, category_folds, split_sha, out, seed,
                                        batch_files, device, inner_threshold, aux_loader, log))
    return results
