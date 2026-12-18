"""One category's training data: a feature store, its B2R rows and folds, as tensors.

``CategoryData`` joins a store (``features``) with the B2R composition
(``mandohgt.b2r_folds``): per file its source, source family (a negative file belongs to
the family of the positives it was drawn for, ``pairs_with``), ``split_group``, file label
and line eligibility; per node its label, scored flag, repeated-position group and inputs.
Folds are the official ``file_kfold5`` folds of the store's level.

Node population of the line task: scored nodes of line-eligible positive files. A joint
model trains on the contract-level store (positive and negative files) and takes node labels
from it; ``align`` checks, for the files both levels share, that the two stores hold the same
scored nodes with the same labels (gate G0).
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

AUX = ("REVERT", "EXC_EXIT", "STATE_VAR")
POSITIVE_SOURCES = ("SolidiFI", "DAppSCAN", "LLMAV")


def b2r_rows(category):
    """{file name: row} with ``family`` added (a negative's paired source)."""
    from mandohgt import b2r_folds
    line = {r["name"] for r in b2r_folds.eligible(category, "node")}
    rows = {}
    for r in b2r_folds.eligible(category, "contract"):
        row = dict(r)
        row["family"] = r["source"] if r["target"] else r.get("pairs_with", r["source"])
        row["line_eligible"] = r["name"] in line
        rows[r["name"]] = row
    return rows


def folds(category, level):
    from mandohgt import b2r_folds
    doc = b2r_folds.category_split(category, level)
    return doc, [(f["train"], f["test"]) for f in doc["repeats"]]


class CategoryData:
    def __init__(self, store_dir, category, level, rows=None, n2_mode="context", shuffle_r=None):
        from semgraph.stage2 import features
        self.store_dir, self.category, self.level = Path(store_dir), category, level
        self.manifest, self.nodes, arrays = features.load_store(store_dir)
        if n2_mode not in (None, "context"):
            suffix = "_" + n2_mode
            arrays["n2"] = np.load(self.store_dir / f"n2{suffix}.npy")
            arrays["n2_mask"] = np.load(self.store_dir / f"n2{suffix}_mask.npy")
        self.arrays = arrays
        self.rows = rows if rows is not None else b2r_rows(category)
        self.files = sorted({r["file"] for r in self.nodes})
        missing = [f for f in self.files if f not in self.rows]
        if missing:
            raise ValueError(f"{category}: {len(missing)} store files are not B2R rows, e.g. {missing[:3]}")
        self.file_index = {f: i for i, f in enumerate(self.files)}
        self.node_file = np.array([self.file_index[r["file"]] for r in self.nodes])
        self.scored = np.array([bool(r["scored"]) for r in self.nodes])
        self.label = np.array([r["label"] for r in self.nodes], dtype=np.float32)
        self.types = sorted({r["type"] for r in self.nodes})
        self.edge_types = self.manifest["edge_types"]
        self.by_file = defaultdict(list)
        for i, r in enumerate(self.nodes):
            self.by_file[r["file"]].append(i)
        empty = [f for f, idx in self.by_file.items() if not any(self.scored[i] for i in idx)]
        if empty:
            raise ValueError(f"{category} {level}: {len(empty)} files without scored nodes (alignment failure), "
                             f"e.g. {empty[:3]}")
        self.line_eligible = np.array([self.rows[r["file"]]["line_eligible"] for r in self.nodes])
        self.task_node = self.scored & self.line_eligible          # line-task population
        self.shuffle_r = shuffle_r
        self.n2_mode = n2_mode or "context"   # checked against each arm (a shared worker store)
        self.shuffle_stats = None
        self.admission = None

    # ------------------------------------------------------------------ inputs

    def inputs(self, which):
        """{modality: float32 array [nodes, dim]} for ``which`` (type, n1, n2)."""
        out = {}
        if "type" in which:
            vocab = {t: i for i, t in enumerate(self.types)}
            onehot = np.zeros((len(self.nodes), len(vocab)), dtype=np.float32)
            onehot[np.arange(len(self.nodes)), [vocab[r["type"]] for r in self.nodes]] = 1
            out["type"] = onehot
        if "n1" in which:
            out["n1"] = np.concatenate([self.arrays["n1"], self.arrays["n1_mask"]], 1).astype(np.float32)
        if "n2" in which:
            if "n2" not in self.arrays:
                raise RuntimeError(f"{self.store_dir}: no N2 vectors; run `python -m semgraph.stage2 encode` first")
            out["n2"] = np.concatenate([self.arrays["n2"].astype(np.float32),
                                        self.arrays["n2_mask"].reshape(-1, 1).astype(np.float32)], 1)
        return out

    def edge_attributes(self, train_files, seed=0):
        """Use fields whose values or availability vary in the training files.

        Apply the same admission mask to all files. For the shuffle control, permute
        the values and masks together within each file and relation.
        """
        from semgraph.stage2 import edges as R
        e = self.arrays["edges"]
        values, masks = e["attr"], e["attr_mask"]
        if (self.manifest.get("edges") != R.VERSION or values.shape[1] != R.WIDTH
                or masks.shape[1] != len(R.FIELDS)):
            raise ValueError(f"R schema mismatch. Rebuild Stage 2 features with {R.VERSION}.")
        # The store-wide variation in the manifest is descriptive only. Fit a fresh
        # mask on both endpoints of this partition, then apply it to every file.
        inside = np.zeros(len(self.files), dtype=bool)
        inside[[self.file_index[f] for f in train_files]] = True
        if not inside.any():
            raise ValueError("R admission requires training files")
        train = inside[self.node_file[e["src"]]] & inside[self.node_file[e["dst"]]]
        self.admission = {}
        attr = np.zeros((len(values), R.WIDTH + len(R.FIELDS)), dtype=np.float32)
        for t, name in enumerate(self.edge_types):
            if name not in R.APPLIES:
                continue
            indices = np.flatnonzero(e["type"] == t)
            sample = indices[train[indices]]
            self.admission[name] = []
            for field in sorted(R.APPLIES[name]):
                i = R.FIELD_INDEX[field]
                observed = sample[masks[sample, i] != 0]
                if not len(observed):
                    continue
                start = R.OFFSET[field]
                cols = slice(start, start + len(R.FIELDS[i][1]))
                if len(observed) == len(sample) and np.all(values[observed, cols] == values[observed[0], cols]):
                    continue
                self.admission[name].append(field)
                attr[indices, cols] = values[indices, cols]
                attr[indices, R.WIDTH + i] = masks[indices, i]
        if not self.shuffle_r:
            return attr
        # Held-out groups must not advance the training permutation stream.
        train_rng, other_rng = np.random.default_rng(seed), np.random.default_rng(seed + 1)
        groups = defaultdict(list)
        for k in range(len(e["src"])):
            groups[(self.node_file[e["src"][k]], int(e["type"][k]))].append(k)
        shuffled, changed, eligible = attr.copy(), 0, 0
        for ids in groups.values():
            ids = np.array(ids)
            if not attr[ids, :].any():
                continue
            rng = train_rng if train[ids[0]] else other_rng
            perm = rng.permutation(len(ids))
            shuffled[ids] = attr[ids[perm]]
            changed += int((attr[ids] != shuffled[ids]).any(1).sum())
            eligible += len(ids)
        self.shuffle_stats = {"edges_with_attributes": int(eligible), "edges_changed": int(changed)}
        return shuffled

    def edges(self):
        e = self.arrays["edges"]
        return {"src": e["src"], "dst": e["dst"], "type": e["type"], "edge_types": self.edge_types}

    # ------------------------------------------------------------------ populations

    def nodes_of(self, files, task=True):
        idx = [i for f in files for i in self.by_file.get(f, ())]
        idx = np.array(sorted(idx), dtype=np.int64)
        return idx[self.task_node[idx]] if task else idx[self.scored[idx]]

    def file_label(self, files):
        return np.array([self.rows[f]["target"] for f in files], dtype=np.float32)

    def describe_file(self, f):
        r = self.rows[f]
        return {"file": f, "source": r["source"], "family": r["family"], "split_group": r["split_group"],
                "target": r["target"], "line_eligible": r["line_eligible"]}


def align(line, contract):
    """Gate G0: for files in both stores, the scored nodes (stable keys, in order) and labels."""
    shared = sorted(set(line.files) & set(contract.files))
    missing = sorted(set(line.files) - set(contract.files))
    exact, differing = 0, []
    for f in shared:
        a = [(line.nodes[i]["key"], line.nodes[i]["label"]) for i in line.by_file[f] if line.scored[i]]
        b = [(contract.nodes[i]["key"], contract.nodes[i]["label"]) for i in contract.by_file[f] if contract.scored[i]]
        if a == b:
            exact += 1
        else:
            differing.append({"file": f, "line_nodes": len(a), "contract_nodes": len(b),
                              "label_differences": sum(x[1] != y[1] for x, y in zip(a, b)),
                              "key_differences": sum(x[0] != y[0] for x, y in zip(a, b))})
    return {"shared_files": len(shared), "exact": exact, "differing": differing[:50],
            "differing_files": len(differing), "missing_files": len(missing), "missing": missing[:50],
            "pass": bool(shared) and not missing and not differing}


def repeated_groups(data, idx):
    """{group: [node index]} of the given nodes (repeated positions: same file, node type, lines)."""
    groups = defaultdict(list)
    for i in idx:
        groups[data.nodes[i]["group"]].append(int(i))
    return groups


def composition(data, idx):
    """Counts of nodes and positives by source for a population (audit lines in results)."""
    c = Counter()
    for i in idx:
        src = data.rows[data.nodes[i]["file"]]["source"]
        c[(src, "nodes")] += 1
        c[(src, "positives")] += int(data.label[i])
    return {f"{s}/{k}": v for (s, k), v in sorted(c.items())}


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=1, sort_keys=True, default=float))
    tmp.replace(path)
