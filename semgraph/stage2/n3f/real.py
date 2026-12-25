"""Real contracts only: does an arm rank the vulnerable lines of DAppSCAN and LLMAV files higher?

The MANDO-HGT report stays the main table. It counts all sources, and SolidiFI supplies most
positive lines there. This analysis averages within-file AP across categories, ranking
imported code last in every arm. ``llm-question`` must beat ``words`` and ``gcb``, each with
a 95% interval above zero and at least five categories up.

Secondary: F1 when every arm flags as many real nodes per fold as the archived model does, which
removes the threshold; and file AP, AUC and Buggy-F1 of the contract task over real files and their
clean counterparts, with paired AUC differences. Intervals resample split groups within each category.
"""
import json

import numpy as np

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import scoring as S

FAMILIES = ("DAppSCAN", "LLMAV")
CONTROLS = ("words", "gcb")
VERSION = "n3f-real-v2"
MIN_CLASS = 10                 # contracts of each class a category needs to enter a source average
CONTRACT_PAIRS = tuple(("llm-question-max", b) for b in
                       ("archived", "llm-question", "words-max", "gcb-max", "llm-shuffled-max")) + (
    ("words-max", "words"), ("gcb-max", "gcb"), ("words-max", "archived"))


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
                out.append({"family": family(r["source"]), "y": int(r["target"]), "group": r["split_group"],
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


def f1(y, z):
    y, hit = np.asarray(y), np.asarray(z) > 0
    return float(2 * (y * hit).sum() / (y.sum() + hit.sum()))


def compare_auc(part, a, b, draws=2000):
    """Paired macro AUC difference in points. ``part``: {category: (groups, labels, {arm: scores})}.

    A draw resamples split groups in each category. Weighted AUC is the weighted share of
    vulnerable and clean pairs in the right order, ties counting one half.
    """
    rng, total, used, each = np.random.default_rng(0), np.zeros(draws), np.zeros(draws), {}
    for c, (groups, y, v) in part.items():
        def order(z):
            d = z[y == 1][:, None] - z[y == 0][None]
            return (d > 0) + .5 * (d == 0)
        k = order(v[a]) - order(v[b])
        _, inv = np.unique(groups, return_inverse=True)
        n = inv.max() + 1
        w = rng.multinomial(n, np.full(n, 1 / n), size=draws)[:, inv].astype(float)
        p, q = w[:, y == 1], w[:, y == 0]
        size = p.sum(1) * q.sum(1)
        ok = size > 0                               # a draw can miss one class in a small category
        total[ok] += ((p @ k) * q).sum(1)[ok] / size[ok]
        used += ok
        each[c] = 100 * float(k.mean())
    values = 100 * total[used > 0] / used[used > 0]
    return {"mean": float(np.mean(list(each.values()))), "low": float(np.percentile(values, 2.5)),
            "high": float(np.percentile(values, 97.5)), "up": sum(x > 0 for x in each.values()),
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
    names = next((list(r["z"]) for c in I.CATEGORIES for r in cells[c]["contract"]), [])
    doc["contract_categories"] = {}
    doc["contract_flag_all_f1"], doc["contract_pairs"] = {}, {}
    for f in FAMILIES:
        part = {}
        for c in I.CATEGORIES:
            rows = [r for r in cells[c]["contract"] if r["family"] == f]
            y = np.array([r["y"] for r in rows])
            if min(y.sum(), len(y) - y.sum()) >= MIN_CLASS:
                part[c] = [r["group"] for r in rows], y, {a: np.array([r["z"][a] for r in rows]) for a in names}
        if part:
            doc["contract_categories"][f] = list(part)
            doc["contract"][f] = {a: [100 * float(np.mean([m(y, v[a]) for _, y, v in part.values()]))
                                      for m in (ap, auc, f1)] for a in names}
            doc["contract_flag_all_f1"][f] = 100 * float(np.mean([f1(y, np.ones(len(y))) for _, y, _ in part.values()]))
            doc["contract_pairs"][f] = [dict(compare_auc(part, a, b), arm=a, control=b)
                                        for a, b in CONTRACT_PAIRS if a in names and b in names]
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
    if not doc["contract"]:                         # no source has enough contracts of both classes
        return "\n".join(out) + "\n"
    out += ["", "## Contract task, real files and their clean counterparts", "",
            "For the `-max` arms, the calibration model combines the highest function score with the archived "
            "graph score. Buggy-F1 cuts at zero. Flagging every contract gives "
            + ", ".join(f"{v:.2f} on {f}" for f, v in doc["contract_flag_all_f1"].items())
            + f", so read F1 beside AUC. Only these source panels require {MIN_CLASS} contracts of each class.", "",
            *[f"- {f} includes {len(cats)} categories ({', '.join(cats)})." for f, cats in doc["contract_categories"].items()],
            "",
            "| Arm | " + " | ".join(f"{f} AP | {f} AUC | {f} Buggy-F1" for f in doc["contract"]) + " |",
            "|---|" + "---:|" * (3 * len(doc["contract"]))]
    for a in next(iter(doc["contract"].values())):
        out.append(f"| {a} | " + " | ".join(f"{x:.2f}" for v in doc["contract"].values() for x in v[a]) + " |")
    if any(doc["contract_pairs"].values()):
        out += ["", "## Contract AUC differences", "",
                "| Source | Arm | Control | Difference (pp) | 95% interval | Categories up |", "|---|---|---|---:|---:|---:|"]
        out += [f"| {f} | {d['arm']} | {d['control']} | {d['mean']:+.2f} | {d['low']:+.2f} to {d['high']:+.2f} | "
                f"{d['up']}/{d['categories']} |" for f, pairs in doc["contract_pairs"].items() for d in pairs]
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
