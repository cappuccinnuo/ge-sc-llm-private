"""Real contracts only: does an arm rank the vulnerable lines of DAppSCAN and LLMAV files higher?

The MANDO-HGT report stays the main table. It counts all sources, and SolidiFI supplies most
positive lines there. This analysis averages within-file AP across categories, ranking
imported code last in every arm. ``llm-question`` must beat ``words`` and ``gcb``, each with
a 95% interval above zero and at least five categories up.

Secondary: F1 when every arm flags as many real nodes per fold as the archived model does, which
removes the threshold; and file AP and AUC of the contract task over real files and their clean
counterparts. Intervals resample split groups within each category.
"""
import json

import numpy as np

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import scoring as S

FAMILIES = ("DAppSCAN", "LLMAV")
CONTROLS = ("words", "gcb")
VERSION = "n3f-real-v1"


def family(source):
    return next((f for f in FAMILIES if source.startswith(f)), None)


def ap(y, z):
    """Average precision with tied scores in one block."""
    order = np.argsort(-np.asarray(z, dtype=float), kind="stable")
    y, z = np.asarray(y)[order], np.asarray(z, dtype=float)[order]
    last = np.append(np.flatnonzero(np.diff(z)), len(z) - 1)
    hit = np.cumsum(y)[last]
    return float((np.diff(np.append(0, hit)) * hit / (last + 1)).sum() / y.sum())


def auc(y, z):
    from scipy.stats import rankdata
    y = np.asarray(y)
    n = y.sum()
    return float((rankdata(z)[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n)))


def lines(folds, own):
    """One record per rankable real file, and per fold the matched-budget counts.

    ``folds``: [(rows, {arm: scores})] for the five held-out folds of one category.
    """
    files, counts = [], {}
    for rows, raw in folds:
        real = np.array([family(r["source"]) is not None for r in rows])
        if not real.any():
            continue
        rows = [r for r, k in zip(rows, real) if k]
        y = np.array([int(r["label"]) for r in rows])
        mine = np.array([own(r["file"], [x for x in r["group"].split("|")[2].split(",") if x]) for r in rows])
        raw = {a: np.asarray(z, dtype=float)[real] for a, z in raw.items()}
        last = {a: np.where(mine, z, z.min() - 1 - np.ptp(z)) for a, z in raw.items()}
        budget = int((last["archived"] > 0).sum())
        for a, z in last.items():
            top = np.argsort(-z, kind="stable")[:budget]
            c = counts.setdefault(a, np.zeros(3))
            c += y[top].sum(), budget, y.sum()
        where = {}
        for i, r in enumerate(rows):
            where.setdefault(r["file"], []).append(i)
        for f, i in where.items():
            if 0 < y[i].sum() < len(i):
                files.append({"file": f, "family": family(rows[i[0]]["source"]), "group": rows[i[0]]["split_group"],
                              "ap": {a: ap(y[i], z[i]) for a, z in last.items()},
                              "ap_imports": {a: ap(y[i], z[i]) for a, z in raw.items()}})
    return {"files": files, "budget": {a: c.tolist() for a, c in counts.items()}}


def contracts(folds):
    out = []
    for rows, raw in folds:
        for i, r in enumerate(rows):
            if family(r["source"]):
                out.append({"family": family(r["source"]), "y": int(r["target"]),
                            "z": {a: float(z[i]) for a, z in raw.items()}})
    return out


def compare(part, a, b, draws=4000):
    """Paired macro difference in points. ``part``: {category: (group ids, {arm: values})}."""
    rng, total, each = np.random.default_rng(0), np.zeros(draws), {}
    for c, (groups, v) in part.items():
        d = v[a] - v[b]
        _, inv = np.unique(groups, return_inverse=True)
        num, den = np.bincount(inv, d), np.bincount(inv).astype(float)
        w = rng.multinomial(len(num), np.full(len(num), 1 / len(num)), size=draws)
        total += (w @ num) / (w @ den) / len(part)
        each[c] = 100 * float(d.mean())
    return {"mean": float(np.mean(list(each.values()))), "low": 100 * float(np.percentile(total, 2.5)),
            "high": 100 * float(np.percentile(total, 97.5)), "up": sum(x > 0 for x in each.values()),
            "categories": len(each), "by_category": each}


def decide(pairs):
    reasons = []
    for b in CONTROLS:
        d = pairs[b]
        S.require(d["categories"] == len(I.CATEGORIES), f"Incomplete real-file comparison against {b}")
        if not d["low"] > 0:
            reasons.append(f"interval against {b} reaches zero")
        if d["up"] < 5:
            reasons.append(f"{d['up']} of {d['categories']} categories up against {b}")
    return {"pass": not reasons, "reasons": reasons}


def report(cells):
    """``cells``: {category: {"line": lines(...), "contract": contracts(...)}}."""
    S.require(set(cells) == set(I.CATEGORIES), "Seven complete categories required")
    S.require(all(cells[c]["line"]["files"] for c in I.CATEGORIES), "No rankable real files in a category")
    arms = list(next(iter(cells.values()))["line"]["files"][0]["ap"])
    panels = {"Real": ("ap", FAMILIES), "DAppSCAN": ("ap", FAMILIES[:1]), "LLMAV": ("ap", FAMILIES[1:]),
              "Real, imports not moved": ("ap_imports", FAMILIES)}
    doc = {"version": VERSION, "arms": arms, "line": {}, "contract": {}}
    for name, (field, keep) in panels.items():
        part = {}
        for c in I.CATEGORIES:
            rows = [r for r in cells[c]["line"]["files"] if r["family"] in keep]
            if rows:
                part[c] = [r["group"] for r in rows], {a: np.array([r[field][a] for r in rows]) for a in arms}
        doc["line"][name] = {
            "files": {c: len(g) for c, (g, _) in part.items()},
            "ap": {a: 100 * float(np.mean([v[a].mean() for _, v in part.values()])) for a in arms},
            "pairs": {b: compare(part, "llm-question", b) for b in arms if b != "llm-question"}}
    doc["matched_f1"] = {a: 100 * float(np.mean([2 * cells[c]["line"]["budget"][a][0]
                                               / sum(cells[c]["line"]["budget"][a][1:]) for c in I.CATEGORIES]))
                         for a in arms}
    names = list(cells[I.CATEGORIES[0]]["contract"][0]["z"])
    for f in FAMILIES:
        scores = {a: [] for a in names}
        for c in I.CATEGORIES:
            rows = [r for r in cells[c]["contract"] if r["family"] == f]
            y = np.array([r["y"] for r in rows])
            if 0 < y.sum() < len(y):
                for a in names:
                    z = np.array([r["z"][a] for r in rows])
                    scores[a].append((ap(y, z), auc(y, z)))
        doc["contract"][f] = {a: [100 * float(x) for x in np.mean(v, 0)] for a, v in scores.items() if v}
    doc["decision"] = decide(doc["line"]["Real"]["pairs"])
    return doc


def markdown(doc):
    d, panels = doc["decision"], doc["line"]
    out = ["# N3 on real contracts", "",
           "**PASS**" if d["pass"] else "**HOLD**: " + ", ".join(d["reasons"]), "",
           "Line ranking: within-file AP, macro over categories, imported code last unless stated. Matched F1 lets "
           "every arm flag as many real nodes as the archived model.", "",
           "| Arm | " + " | ".join(panels) + " | Matched F1 |", "|---|" + "---:|" * (len(panels) + 1)]
    out += [f"| {a} | " + " | ".join(f"{p['ap'][a]:.2f}" for p in panels.values()) + f" | {doc['matched_f1'][a]:.2f} |"
            for a in doc["arms"]]
    for name in ("Real", "DAppSCAN", "LLMAV"):
        out += ["", f"## llm-question against each arm, {name}", "",
                "| Arm | Difference (pp) | 95% interval | Categories up |", "|---|---:|---:|---:|"]
        out += [f"| {b} | {v['mean']:+.2f} | {v['low']:+.2f} to {v['high']:+.2f} | {v['up']}/{v['categories']} |"
                for b, v in panels[name]["pairs"].items()]
    out += ["", "## Contract task, real files and their clean counterparts", "",
            "| Arm | " + " | ".join(f"{f} AP | {f} AUC" for f in doc["contract"]) + " |",
            "|---|" + "---:|" * (2 * len(doc["contract"]))]
    for a in next(iter(doc["contract"].values())):
        out.append(f"| {a} | " + " | ".join(f"{v[a][0]:.2f} | {v[a][1]:.2f}" for v in doc["contract"].values()) + " |")
    return "\n".join(out) + "\n"


def save_scores(path, folds):
    """Every held-out row's score, so later questions need no rerun."""
    out = {}
    for task, values in folds.items():
        rows = [r for part, _ in values for r in part]
        arms = list(values[0][1])
        names = ("file", "fold", "source", "split_group", S.TASKS[task][2])
        if task == "line":
            names += ("key", "type")
            # A single expanded source range can be over 11,000 characters long.
            # Fixed-width Unicode would pad every row in the category to that width.
            groups = [r["group"].encode("utf-8") for r in rows]
            out["line_group_utf8"] = np.frombuffer(b"".join(groups), dtype=np.uint8)
            out["line_group_offsets"] = np.cumsum([0] + [len(g) for g in groups], dtype=np.int64)
            del groups
        for n in names:
            out[f"{task}_{n}"] = np.array([str(r[n]) for r in rows])
        out[task + "_arms"] = np.array(arms)
        out[task + "_scores"] = np.stack([np.concatenate([raw[a] for _, raw in values]) for a in arms], 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **out)
    tmp.replace(path)


def line_groups(scores):
    """Decode the group field in score-row order from a loaded NPZ without pickle."""
    data = scores["line_group_utf8"].tobytes()
    offsets = scores["line_group_offsets"]
    return [data[i:j].decode("utf-8") for i, j in zip(offsets, offsets[1:])]


def dumps(doc):
    return json.dumps(doc, indent=1, allow_nan=False)
