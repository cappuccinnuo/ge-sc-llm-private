"""N3 in the graph.

Two additions to the Stage 2 model, and nothing else:

* the function's LLM vector is a fourth input, ``n3``, on its ``CONTRACT_FUNCTION`` node;
* one relation, ``holds``, runs from a function to each of its statements (its reverse is added
  like every other relation's).

The vector reaches the statements through the ordinary first HGT layer and through the existing
gated correction, which treats ``holds`` like any other relation. There is no second gate, extra
loss or extra head. The frozen local score that the correction starts from is N1 and N2 only, so
all arms share it.

Arms, on C-nofile (``line``) or C (``contract``):

    base       today's model
    edge       the new relation without a vector: the control for the added structure
    llm        relation and LLM vector (primary)
    gcb        relation and GraphCodeBERT averaged over the function
    shuffled   relation and LLM vectors exchanged between functions of the same file
    plain      relation and the LLM's average over the function, not the question state
    lines      llm, plus each statement's own LLM state on its node
    noedge     the LLM vector without the new relation
"""
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np

from semgraph.stage2 import data as D
from semgraph.stage2 import features, train
from semgraph.stage2.n3f import inputs as I

RELATION = "holds"
VERSION = "n3f-graph-v2"
TASKS = {"line": "C-nofile", "contract": "C"}
ARMS = {"base": dict(relation=False), "edge": dict(), "llm": dict(vector="llm"), "gcb": dict(vector="gcb"),
        "shuffled": dict(vector="llm", shuffle=True), "plain": dict(vector="plain"),
        "lines": dict(vector="llm", lines=True), "noedge": dict(vector="llm", relation=False)}
DEFAULT = ("base", "edge", "llm", "gcb", "shuffled")
BATCH = 256


def arm(name):
    if name not in ARMS:
        raise ValueError(f"Unknown arm {name!r}. Choose from {', '.join(ARMS)}.")
    return dict(dict(relation=True, vector=None, shuffle=False, lines=False), **ARMS[name])


def spec_of(task, name):
    """The Stage 2 spec of an arm. ``base`` is C-nofile or C with only its name changed."""
    spec = dict(train.arm_spec(TASKS[task]), name=f"N3F-{task}-{name}")
    if arm(name)["vector"]:
        spec["inputs"] = tuple(spec["inputs"]) + ("n3",)
    return spec


class N3Data(D.CategoryData):
    """A contract store with the ``holds`` relation and, per arm, N3 vectors.

    ``vectors``: {"llm" | "plain" | "gcb": [functions with a vector, width]} aligned with ``slots``
    (their node indices), and optionally "lines" with ``line_slots``.
    """

    def __init__(self, folder, category, rows=None, vectors=None, slots=None, line_slots=None):
        super().__init__(folder, category, "contract", rows)
        self.members = I.members(self.nodes)
        self._plain = (self.arrays["edges"], list(self.edge_types))
        self._held = self._with_relation()
        self.vectors, self.slots, self.line_slots = vectors or {}, slots or {}, line_slots
        self.n3 = None

    def _with_relation(self):
        e, types = self._plain
        if RELATION in types:
            raise ValueError(f"The store already has a relation {RELATION!r}")
        pairs = [(f, s) for f, statements in self.members.items() for s in statements]
        src, dst = (np.array([p[i] for p in pairs], dtype=np.int64) for i in (0, 1))
        blank = {"attr": (len(pairs), e["attr"].shape[1]), "attr_mask": (len(pairs), e["attr_mask"].shape[1])}
        new = {"src": src, "dst": dst, "type": np.full(len(pairs), len(types), dtype=e["type"].dtype),
               **{k: np.zeros(shape, dtype=e[k].dtype) for k, shape in blank.items()}}
        return {k: np.concatenate([e[k], new[k]]) for k in e}, types + [RELATION]

    def configure(self, name, train_files, dim, device="cpu", seed=0):
        """Set relation and vectors for one arm and one training partition. Returns an audit."""
        a = arm(name)
        self.arrays["edges"], self.edge_types = self._held if a["relation"] else self._plain
        self.n3, audit = None, {"relation_edges": len(self._held[0]["src"]) - len(self._plain[0]["src"])
                                if a["relation"] else 0}
        if a["vector"]:
            inside = np.zeros(len(self.files), dtype=bool)
            inside[[self.file_index[f] for f in train_files]] = True
            slots, vectors = self.slots[a["vector"]], self.vectors[a["vector"]]
            audit["functions_with_vector"] = len(slots)
            audit["function_share"] = len(slots) / max(len(self.members), 1)
            block, audit["reduction"] = self._block(vectors, slots, inside, dim, device,
                                                    seed if a["shuffle"] else None)
            blocks = [block]
            if a["lines"]:
                block, audit["line_reduction"] = self._block(self.vectors["lines"], self.line_slots, inside, dim,
                                                             device)
                blocks.append(block)
            self.n3 = np.concatenate(blocks, 1)
        return audit

    def _block(self, vectors, slots, inside, dim, device, shuffle=None):
        """[nodes, dim + 1]: reduced vectors and a has-vector flag; zeros elsewhere."""
        fit = np.flatnonzero(inside[self.node_file[slots]])
        # Copies of one function would dominate the axes, so each distinct vector counts once.
        _, first = np.unique(np.asarray(vectors[fit]).view(np.uint8).reshape(len(fit), -1), axis=0,
                             return_index=True)
        reduce = I.Reduce(vectors[fit[np.sort(first)]], dim, device)
        order = np.arange(len(slots))
        if shuffle is not None:
            rng, files = np.random.default_rng(shuffle), self.node_file[slots]
            for f in np.unique(files):
                i = np.flatnonzero(files == f)
                order[i] = rng.permutation(i)
        out = np.zeros((len(self.nodes), reduce.width + 1), dtype=np.float32)
        out[slots, :-1] = reduce(vectors[order])
        out[slots, -1] = 1
        return out, {"fit_rows": len(first), "rank": reduce.rank, "variance_kept": reduce.kept,
                     "moved": int((order != np.arange(len(slots))).sum())}

    def inputs(self, which):
        out = super().inputs([m for m in which if m != "n3"])
        if "n3" in which:
            if self.n3 is None:
                raise RuntimeError("Call configure with a vector arm before building its session")
            out["n3"] = self.n3
        return out


def load(folder, text_folder, category, caches, feature, need, rows=None):
    """``N3Data`` with the vectors that the arms ``need`` ({"llm", "plain", "gcb", "lines"})."""
    data = N3Data(folder, category, rows)
    if not need:
        return data
    text_nodes = data.nodes if Path(text_folder) == Path(folder) else \
        json.loads((Path(text_folder) / "nodes.json").read_text())
    if [r["key"] for r in text_nodes] != [r["key"] for r in data.nodes]:
        raise ValueError(f"{category}: the two stores hold different nodes")
    own = I.Own()
    _, of_unit = I.store_jobs(text_nodes, features.read_units(text_folder), own)
    slots = np.array([f for f in data.members if text_nodes[f]["unit"] in of_unit
                      and own(text_nodes[f]["file"], text_nodes[f]["lines"])], dtype=np.int64)
    keys = [of_unit[text_nodes[f]["unit"]] for f in slots]
    plan = {"llm": ("llm", feature), "gcb": ("gcb", "mean@1.0"),
            "plain": ("llm", "mean@" + (feature.partition("@")[2] or "0.75"))}
    for name in sorted(set(need) & set(plan)):
        cache, kind = plan[name]
        vectors, found = caches[cache].functions(kind, keys, category)
        if not found.all():
            raise ValueError(f"{category}: {int((~found).sum())} of {len(found)} functions have no {name} vector. "
                             "Finish the vectors step with SCOPE=all.")
        data.vectors[name], data.slots[name] = vectors, slots
    if "lines" in need:
        rows_ = [(s, (of_unit[text_nodes[s]["unit"]], tuple(text_nodes[s]["span"])))
                 for f in slots for s in data.members[f] if text_nodes[s]["unit"] in of_unit and text_nodes[s]["span"]]
        vectors, found = caches["llm"].statements([w for _, w in rows_])
        data.vectors["lines"] = vectors[found]
        data.line_slots = np.array([s for s, _ in rows_], dtype=np.int64)[found]
    return data


def session(data, spec, device, seed, train_files):
    s = train.Session(data, spec, device, seed, train_files=train_files)
    s.x = np.concatenate([s.inputs[m] for m in spec["inputs"] if m != "n3"], 1)     # the local score's inputs
    return s


def fit(data, spec, train_files, test_files, seed, device, batch=BATCH, log=print):
    """(node logits, file logits, local scores, audit). ``train.fit_and_predict`` for these arms."""
    from semgraph.stage2 import local
    s = session(data, spec, device, seed, train_files)
    a, audit = local.cross_fit(data, s.x, train_files, device)
    audit = {"local": audit}
    idx = np.sort(np.concatenate([np.asarray(data.by_file[f]) for f in train_files]))
    audit["local_train_sha256"] = hashlib.sha256(idx.astype("<i8").tobytes() + a[idx].astype("<f4").tobytes()).hexdigest()
    s.set_local(a)
    start = time.time()
    model, more = train.train_model(s, spec, train_files, seed, batch, None, log)
    audit.update(more, train_seconds=time.time() - start, parameters=train.parameter_counts(model))
    s._batches.clear()
    logits, file_logit = train.predict(s, model, test_files, batch)
    if spec["post_readout"]:
        fitted, _ = train.predict(s, model, train_files, batch)

        def pooled(z, f):
            return train.lae(z[[i for i in data.by_file[f] if data.scored[i]]])
        b0, gamma = train.fit_readout([pooled(fitted, f) for f in train_files], data.file_label(train_files), device)
        file_logit = {f: b0 + gamma * pooled(logits, f) for f in test_files}
        audit["post_readout"] = {"b0": b0, "gamma": gamma}
    if device != "cpu":
        import torch
        audit["peak_gib"] = torch.cuda.max_memory_reserved(device) / 2**30
    return logits, file_logit, a, audit


def code_sha():
    """The modules that decide a fit. A change starts new results instead of mixing them."""
    here, h = Path(__file__).parent, hashlib.sha256()
    for p in [here / "graph.py", here / "inputs.py", here / "scoring.py"] + \
            [here.parent / f"{n}.py" for n in ("train", "model", "packed", "data", "local", "losses", "edges")]:
        h.update(p.read_bytes())
    return h.hexdigest()


def settings_for(name, settings):
    """The settings an arm depends on, so base and edge fits serve every choice of vector."""
    vector = arm(name)["vector"]
    keep = ["base"] + (["names", "dim"] if vector else []) + (["feature", "reader"] if vector in ("llm", "plain") else [])
    return {k: settings[k] for k in keep}


def run_fold(data, task, name, fold, category_folds, split_sha, out, seed, settings, device, batch=BATCH, log=print):
    """Fit one arm on one outer fold and save its predictions. A finished fold is skipped."""
    spec = spec_of(task, name)
    config = train.config(spec, data.category, fold, seed, batch, data.manifest, split_sha, False)
    used = settings_for(name, settings)
    config["n3f"] = dict(used, version=VERSION, arm=arm(name), code=code_sha())
    key = train.digest(config)
    folder = Path(out) / task / name / f"seed-{seed}" / data.category / f"fold-{fold}"
    path = folder / "result.json"
    if path.exists():
        old = json.loads(path.read_text())
        if old["config_sha256"] == key and train.digest(old["config"]) == key:
            from semgraph.stage2.n3f.scoring import digest_file
            for table in ("nodes", "files"):
                if digest_file(folder / (table + ".csv.gz")) != old["prediction_sha256"][table]:
                    raise ValueError(f"Changed predictions in {folder}")
            return old
        raise RuntimeError(f"{path} was made with other settings or code. Move it aside, or set RUN to a new name.")
    train_files, test_files = category_folds[fold]
    start = time.time()
    audit = {"n3": data.configure(name, train_files, settings["dim"], device, seed=0)}
    logits, file_logit, local, more = fit(data, spec, train_files, test_files, seed, device, batch, log)
    audit.update(more)
    folder.mkdir(parents=True, exist_ok=True)
    train.write_csv(folder / "nodes.csv.gz", train.NODE_HEADER,
                    train.node_rows(data, fold, test_files, logits, train_files, local))
    train.write_csv(folder / "files.csv.gz", train.FILE_HEADER,
                    train.file_rows(data, fold, test_files, file_logit, train_files))
    if not all(math.isfinite(v) for v in file_logit.values()):
        raise ValueError(f"Non-finite file scores in {folder}")
    from semgraph.stage2.n3f.scoring import digest_file
    result = {"prediction_sha256": {n: digest_file(folder / (n + ".csv.gz")) for n in ("nodes", "files")},
              "config": config, "config_sha256": key, "audit": audit, "seconds": time.time() - start,
              "test_files": len(test_files), "stack": train._stack(device)}
    D.write_json(path, result)
    return result
