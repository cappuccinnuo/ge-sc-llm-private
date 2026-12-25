"""Closed B2R representation test using the released Stage 2 inner and outer predictions.

The archived inner scores for outer k are on h=(k+1)%5 and were fitted without
either fold. Probe fits and PCA see those same other three folds. Only h supplies
labels for the second regression. The held-out scores are never standardized
against test examples. Nothing fits a graph, fine tunes a reader or exports a
classifier. All results are retrospective, aggregate benchmark measurements.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2 import features
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import scoring as S

RIDGE = .01
GRID = (.01, .1, 1.0, 10.0, 100.0)          # searched inside the probe folds by the -cv arms only
WORD = r"[A-Za-z_]\w*"
# Contract evidence as the worst function (``<arm>-max``), beside the soft average.
WORST = ("words", "gcb", "llm-answer", "llm-question", "llm-shuffled")
KEYWORDS = frozenset("""
contract library interface is using import pragma solidity function returns return if else for while do memory
storage calldata public private internal external view pure payable constant immutable virtual override uint uint256
uint128 uint64 uint32 uint8 uint16 int int256 address bool string bytes bytes32 bytes4 mapping struct enum event
modifier constructor require assert revert emit indexed msg sender value data true false this super now block
timestamp number transfer send call delegatecall staticcall balance gas length push pop new delete assembly
unchecked abi encode encodePacked keccak256 tx origin selfdestruct try catch _""".split())


# --------------------------------------------------------------------------- solvers

def logistic(X, y, penalties, device="cpu", weight=None, steps=25):
    """Ridge logistic fits by Newton's method, one per penalty: [(w, b)]. The bias is free."""
    import torch
    dtype = torch.float32 if str(device).startswith("cuda") else torch.float64
    X = torch.as_tensor(X, dtype=dtype, device=device)
    y = torch.as_tensor(np.asarray(y), dtype=dtype, device=device)
    c = torch.ones_like(y) if weight is None else torch.as_tensor(np.asarray(weight), dtype=dtype, device=device)
    c = c / c.sum()
    A = torch.cat([X, torch.ones(len(X), 1, dtype=dtype, device=device)], 1)
    prior = (c * y).sum().clamp(1e-4, 1 - 1e-4)
    out, start = [], torch.zeros(A.shape[1], dtype=dtype, device=device)
    start[-1] = torch.log(prior / (1 - prior))

    def objective(t, ridge):
        z = A @ t
        return (c * (torch.nn.functional.softplus(z) - y * z)).sum() + .5 * (ridge * t * t).sum()
    for penalty in sorted(penalties, reverse=True):                 # strong to weak, warm started
        ridge = torch.full((A.shape[1],), float(penalty), dtype=dtype, device=device)
        ridge[-1] = 0
        t, value = start.clone(), objective(start, ridge)
        for _ in range(steps):
            p = torch.sigmoid(A @ t)
            g = A.T @ (c * (p - y)) + ridge * t
            H = (A * (c * p * (1 - p))[:, None]).T @ A + torch.diag(ridge + 1e-7)
            step, size = torch.linalg.solve(H, g), 1.0
            while size > 1e-4:
                new = objective(t - size * step, ridge)
                if new <= value:
                    break
                size /= 2
            else:
                break
            done = float(value - new) < 1e-9
            t, value = t - size * step, new
            if done:
                break
        start = t
        out.append((float(penalty), t))
    return {p: (t[:-1].cpu().numpy().astype(np.float64), float(t[-1])) for p, t in out}


def words(text):
    """Same identifier policy as the reader, with adjacent keyword pairs."""
    keywords = [w for w in re.findall(WORD, text) if w in KEYWORDS]
    pairs = " ".join(f"{a}_{b}" for a, b in zip(keywords, keywords[1:]))
    return f"{text} {pairs}"


def partitions(fold, k):
    return ~np.isin(fold, (k, (k + 1) % 5)), fold == (k + 1) % 5, fold == k


def store_data(folder, c, names):
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    norm = "normalize-v1" if names == "aliased" else "original-identifiers-v1"
    S.require((manifest["category"], manifest["variant"], manifest["level"], manifest["normalize"])
              == (c, "V2s", "contract", norm), f"{folder}: wrong V2s store or naming condition")
    rows, _ = S.population(c, "contract")
    digest = {f: S.compiled()[b["origin"]]["sha256"] for f, b in rows.items()}
    nodes = json.loads((folder / "nodes.json").read_text())
    units = features.read_units(folder)
    S.require({r["file"] for r in nodes} == set(rows), f"{c}: changed store files")
    for u, row in enumerate(units):
        S.require(row["unit"] == u and row["source_sha256"] == digest[row["file"]], f"{c}: changed unit source")
    for r in nodes:
        S.require(r["key"].split("|")[0] == digest[r["file"]][:16], f"{c}: changed compiled source")
        if r["unit"] is not None:
            S.require(units[r["unit"]]["file"] == r["file"], f"{c}: cross-file unit")
    return nodes, units


def aligned_rows(root, base, task, c):
    """The inner table attached to k must match the rows of outer h exactly."""
    result = []
    for h in S.KF:
        outer = S.archive_rows(root, base, task, c, h)
        inner = S.archive_rows(root, base, task, c, (h - 1) % 5, True)
        S.require(S.identity(outer, task) == S.identity(inner, task), f"{c}/{task}/{h}: different inner rows")
        lookup = {key: float(r["logit"]) for key, r in zip(S.ids(inner, task), inner)}
        for key, r in zip(S.ids(outer, task), outer):
            r["inner"] = lookup[key]
        result.extend(outer)
    return result


class Source:
    """Join each benchmark row by (file, stable key), independently of CSV order."""

    def __init__(self, c, folder, predictions, base, names):
        nodes, units = store_data(folder, c, names)
        graph = json.loads((Path(folder) / "manifest.json").read_text())["graph_sha256"]
        for arm, _, _, _ in S.TASKS.values():
            for k in S.KF:
                manifest = Path(predictions) / arm / c / f"fold-{k}" / "result.json"
                cfg = json.loads(manifest.read_text())["config"]
                S.require(cfg["store"]["graph_sha256"] == graph, f"{c}: archive and store graph hashes differ")
        files = aligned_rows(predictions, base, "contract", c)
        nodes_csv = aligned_rows(predictions, base, "line", c)
        line_files = S.population(c, "line")[0]
        wanted = {(r["file"], r["key"]): (int(r["label"]), r["type"]) for r in nodes
                  if r["scored"] and r["file"] in line_files}
        observed = {key: (int(r["label"]), r["type"]) for key, r in zip(S.ids(nodes_csv, "line"), nodes_csv)}
        S.require(wanted == observed, f"{c}: archive and store disagree on scored nodes, labels or node types")
        self.init(c, nodes, units, files, nodes_csv)

    def init(self, c, nodes, units, files, lines):
        self.category = c
        self.rows = {"line": lines, "contract": files}
        self.fold, self.y, self.outer, self.inner = {}, {}, {}, {}
        for task, rows in self.rows.items():
            self.fold[task] = np.array([int(r["fold"]) for r in rows])
            self.y[task] = np.array([int(r[S.TASKS[task][2]]) for r in rows])
            self.outer[task] = np.array([float(r["logit"]) for r in rows])
            self.inner[task] = np.array([float(r["inner"]) for r in rows])
        self.own = I.Own()
        _, unit_key = I.store_jobs(nodes, units, self.own)
        where = {r["file"]: j for j, r in enumerate(files)}
        self.keys, self.text, file_of = [], [], []
        node_fn, spans = {}, {}
        for i, members in I.members(nodes).items():
            r = nodes[i]
            if r["unit"] not in unit_key or not self.own(r["file"], r["lines"]):
                continue
            # Stable keys carry original names even under normalize-v1. Use only the chosen text.
            key = unit_key[r["unit"]]
            ix = len(self.keys)
            self.keys.append(key)
            file_of.append(where[r["file"]])
            self.text.append(words(units[r["unit"]]["text"]))
            for j in [i] + members:
                n = nodes[j]
                index = n["file"], n["key"]
                node_fn[index] = ix
                if j != i and n["span"] and n["unit"] == r["unit"]:
                    spans[index] = key, tuple(n["span"])
        self.at = np.asarray(file_of, dtype=int)
        self.fn_fold = self.fold["contract"][self.at]
        line_ids = S.ids(lines, "line")
        self.fn = np.array([node_fn.get(i, -1) for i in line_ids])
        self.wanted = [spans.get(i, ("", (0, 0))) for i in line_ids]
        self.line_at = np.array([where[f] for f, _ in line_ids])
        S.require(np.array_equal(self.fold["contract"][self.line_at], self.fold["line"]), f"{c}: task fold drift")
        # Negative files supply weak function zeros, positives without line labels supply no function labels.
        self.labels = np.where(self.y["contract"][self.at] == 0, 0, -1)
        use = self.fn >= 0
        np.maximum.at(self.labels, self.fn[use], self.y["line"][use])
        self.coverage = {"files": len(files), "nodes": len(lines), "functions": len(self.keys),
                         "nodes_without_function": int((~use).sum()),
                         "files_without_function": len(files) - len(set(file_of))}
        S.require(self.keys and use.any(), f"{c}: no readable functions")
        self.members = defaultdict(list)
        for i, j in enumerate(self.at):
            self.members[j].append(i)

    def pool(self, value):
        """LogAvgExp by file. Missing evidence has the training-mean value zero."""
        out = np.zeros(len(self.rows["contract"]))
        for i, idx in self.members.items():
            out[i] = np.logaddexp.reduce(value[idx]) - np.log(len(idx))
        return out

    def worst(self, value):
        """Highest function score by file. One vulnerable function makes a contract vulnerable, and
        the soft average divides its evidence by the number of functions."""
        out = np.zeros(len(self.rows["contract"]))
        for i, idx in self.members.items():
            out[i] = value[idx].max()
        return out

    def spread(self, value):
        return np.append(value, 0.)[self.fn]

    def positions(self, z, held):
        highest = np.full(len(self.keys), -np.inf)
        ok = self.fn >= 0
        np.maximum.at(highest, self.fn[ok], z[ok])
        relative = np.where(ok, z - self.spread(highest), 0.0)
        kinds = np.array([r["type"] for r in self.rows["line"]])
        return [relative] + [(kinds == t).astype(float) for t in np.unique(kinds[held])]


def scale(z, fit):
    return (z - z[fit].mean(axis=0)) / np.maximum(z[fit].std(axis=0), 1e-8)


def probe(X, labels, fit, dim, device):
    """All data transformations are fitted on the three probe folds only."""
    S.require(len(np.unique(labels[fit])) == 2, "Single-class probe partition")
    Z = I.Reduce(X[fit], dim, device)(X) if X.shape[1] > 1 else scale(X, fit)
    w, b = logistic(Z[fit], labels[fit], [RIDGE], device)[RIDGE]
    return scale(Z @ w + b, fit)


def probe_cv(X, labels, fit, dim, device, groups):
    """``probe`` with its penalty chosen by log loss across split groups of the probe folds. Word
    counts use a penalty suited to them; a fixed one can leave 512 vector components overfitted."""
    idx = np.flatnonzero(fit)
    u, inv = np.unique(groups[idx], return_inverse=True)
    part = (np.random.default_rng(0).permutation(len(u)) % 3)[inv]
    loss = dict.fromkeys(GRID, 0.)
    for j in range(3):
        a, b = idx[part != j], idx[part == j]
        if not len(b) or len(np.unique(labels[a])) < 2:
            continue
        # The inner validation groups must not influence scaling or the PCA basis either.
        train = X[a]
        reduce = I.Reduce(train, dim, device)
        train, valid = reduce(train), reduce(X[b])
        for p, (w, c) in logistic(train, labels[a], GRID, device).items():
            z = valid @ w + c
            loss[p] += float((np.logaddexp(0, z) - labels[b] * z).sum())
    p = min(loss, key=loss.get)
    Z = I.Reduce(X[fit], dim, device)(X)
    w, c = logistic(Z[idx], labels[idx], [p], device)[p]
    return scale(Z @ w + c, fit), p


def word_probe(text, labels, fit):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    v = TfidfVectorizer(token_pattern=WORD, sublinear_tf=True, min_df=2, max_features=20000)
    Z = v.fit_transform([text[i] for i in np.flatnonzero(fit)])
    m = LogisticRegression(C=3, max_iter=1000).fit(Z, labels[fit])
    return scale(m.decision_function(v.transform(text)), fit)


def combine(columns, y, held, test):
    from sklearn.linear_model import LogisticRegression
    X = scale(np.column_stack(columns), held)
    S.require(len(np.unique(y[held])) == 2, "Single-class calibration fold")
    m = LogisticRegression(C=1, max_iter=1000).fit(X[held], y[held])
    return m.decision_function(X[test])


def variants(primary):
    """Record layer controls separately. No best-layer selection on the table."""
    specs = {"gcb": "mean@1.0", "llm-answer": "yes", "llm-question": primary}
    for name, kind in (("llm-question", "question"), ("llm-plain", "mean"), ("llm-end", "end")):
        for layer in ("0.5", "0.75", "1.0"):
            spec = f"{kind}@{layer}"
            if spec != primary:
                specs[name if layer == primary.split("@")[1] else f"{name}@{layer}"] = spec
    return specs


def evaluate(source, llm, gcb, dim, device, feature, log=print):
    """Read one category at a time. Keep scalar probe scores between folds. Returns the MANDO-HGT
    cells and, per task and fold, the held-out rows with every arm's score."""
    groups = np.array([r["split_group"] for r in source.rows["contract"]])[source.at]
    c, y = source.category, source.labels
    fits = [partitions(source.fn_fold, k)[0] & (y >= 0) for k in S.KF]
    by_fold = [{"words": word_probe(source.text, y, fit)} for fit in fits]
    order = np.arange(len(y))
    rng = np.random.default_rng(1)
    for idx in source.members.values():
        order[idx] = rng.permutation(idx)
    for arm, kind in variants(feature).items():
        cache = gcb if arm == "gcb" else llm
        X, have = cache.functions(kind, source.keys, c)
        S.require(have.all() and np.isfinite(X).all(), f"{c}: missing or invalid {kind} vectors")
        chosen = []
        for fit, scores in zip(fits, by_fold):
            scores[arm] = probe(X, y, fit, dim, device)
            if arm in ("gcb", "llm-question"):
                scores[arm + "-cv"], penalty = probe_cv(X, y, fit, dim, device, groups)
                chosen.append(penalty)
            if arm == "llm-question":
                scores["llm-shuffled"] = probe(X[order], y, fit, dim, device)
        del X
        log(f"N3F_PROBE {c} {arm} folds=5" + (f" cv_penalties={chosen}" if chosen else ""))
    lines, have = llm.statements(source.wanted)
    source.coverage["statement_vectors"] = int(have.sum())
    results, kept = {t: [] for t in S.TASKS}, {t: [] for t in S.TASKS}
    for k, scores in enumerate(by_fold):
        for task in S.TASKS:
            fit, held, test = partitions(source.fold[task], k)
            y_task = source.y[task]
            z = np.where(held, source.inner[task], source.outer[task])
            rows = [source.rows[task][i] for i in np.flatnonzero(test)]
            raw = {"archived": z[test]}
            position = source.positions(z, held) if task == "line" else []
            def mix(extra, columns=[z] + position, labels=y_task, calibration=held, outer=test):
                return combine(columns + extra, labels, calibration, outer)
            raw["position" if position else "calibrated"] = mix([])
            head = {a: (source.spread(v) if position else source.pool(v)) for a, v in scores.items()}
            for a, v in head.items():
                raw[a] = mix([v])
            q = head["llm-question"]
            raw["llm+words"] = mix([q, head["words"]])
            if task == "line":
                raw["summation"] = combine([z, q], y_task, held, test)
                # A statement control never drops nodes with no statement span.
                S.require(np.unique(y_task[fit & have]).size == 2, f"{c}: missing statement control labels")
                s = probe(lines, y_task, fit & have, dim, device)
                raw["llm+lines"] = mix([q, np.where(have, s, 0.)])
            else:
                raw["summation"] = (scale(z, held) + .5 * scale(q, held))[test]
                top = {a: source.worst(scores[a]) for a in WORST}
                for a, v in top.items():
                    raw[a + "-max"] = mix([v])
                raw["llm+words-max"] = mix([top["llm-question"], top["words"]])
            results[task].append(S.cell(rows, task, raw))
            kept[task].append((rows, raw))
    return results, kept
