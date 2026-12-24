"""Paired B2R classification reports. No AP gates, source filters or seed ensembling."""
import json
from pathlib import Path
from statistics import mean

import numpy as np

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import scoring as S

VECTOR_CONTROLS = ("words", "gcb")
MUST_BEAT = ("edge", "gcb", "shuffled", "summation")


def _draws(bundles, arms, draws):
    """Recompute the released top-half statistic per draw and seed.

    Resample each B2R split group once across categories, folds, arms and seeds.
    The same group always carries the same multiplicity. The interval captures
    sampling variation conditional on these fits, not optimizer uncertainty.
    """
    from scipy.sparse import csr_matrix
    index, rows, cols, weights = {}, [], [], []
    for i, a in enumerate(arms):
        for j, cells in enumerate(bundles):
            for h, c in enumerate(I.CATEGORIES):
                for k, d in enumerate(cells[c]):
                    cell = ((i * len(bundles) + j) * len(I.CATEGORIES) + h) * 5 + k
                    for group, (tn, fp, fn, tp) in d["arms"][a]["groups"].items():
                        g = index.setdefault(group, len(index))
                        for slot, n in enumerate((2 * tp, 2 * tp + fp + fn, tn + fp + fn + tp)):
                            if n:
                                rows.append(3 * cell + slot)
                                cols.append(g)
                                weights.append(n)
    size = len(arms) * len(bundles) * len(I.CATEGORIES) * 5
    mat = csr_matrix((weights, (rows, cols)), shape=(size * 3, len(index)), dtype=np.float64)
    rng = np.random.default_rng(0)
    parts = []
    for b in range(0, draws, 128):
        w = rng.multinomial(len(index), np.full(len(index), 1 / len(index)), size=min(draws - b, 128))
        counts = (mat @ w.T).reshape(len(arms), len(bundles), len(I.CATEGORIES), 5, 3, -1)
        num, den, n = (counts[..., j, :] for j in range(3))
        ok = (n > 0).all(axis=(0, 1, 2, 3))
        f1 = np.divide(num, den, out=np.zeros_like(num), where=den > 0)
        parts.append(100 * np.sort(f1, axis=3)[:, :, :, -2:, ok].mean(axis=(1, 2, 3)))
    values = np.concatenate(parts, axis=-1)
    S.require(values.shape[1] >= .9 * draws, "Too many bootstrap draws lack a complete fold")
    return dict(zip(arms, values))


def decide(pairs, needed, seeds, graph=False):
    reasons = []
    if graph and len(set(seeds)) < 3:
        reasons.append("fewer than three distinct graph seeds")
    for name in needed:
        d = pairs.get(name)
        if d is None:
            reasons.append(f"missing comparison with {name}")
            continue
        if not d["low"] > 0:
            reasons.append(f"interval against {name} includes or falls below zero")
        if d["up"] < 5:
            reasons.append(f"fewer than five categories improve against {name}")
        if len(d.get("by_seed", [])) != len(seeds) or any(not x > 0 for x in d["by_seed"]):
            reasons.append(f"missing or nonpositive seed difference against {name}")
    return {"pass": not reasons, "reasons": reasons}


def paired(runs, graph=False, draws=2000):
    """runs maps each seed to all seven sets of five evaluated folds."""
    seeds, bundles = list(runs), list(runs.values())
    summaries = [S.summary(d) for d in bundles]
    arms = list(summaries[0]["mean"])
    for d in bundles:
        for c in I.CATEGORIES:
            for k, cell in enumerate(d[c]):
                S.require(cell["identity"] == bundles[0][c][k]["identity"] and set(cell["arms"]) == set(arms),
                          f"Unpaired population or arms in {c}/{k}")
    primary = "llm" if graph else "llm-question"
    controls = MUST_BEAT if graph else VECTOR_CONTROLS
    table = {c: {a: {m: mean(d[c][a][m] for d in summaries) for m in summaries[0][c][a]} for a in arms}
             for c in summaries[0]}
    pairs = {}
    if primary in arms:
        samples = _draws(bundles, arms, draws)
        for a in arms:
            if a == primary:
                continue
            def diff(d, c="mean", control=a):
                return d[c][primary]["buggy_upstream"] - d[c][control]["buggy_upstream"]
            values = samples[primary] - samples[a]
            each = {c: diff(table, c) for c in I.CATEGORIES}
            pairs[a] = {"by_seed": [diff(d) for d in summaries], "by_category": each, "mean": diff(table),
                        "up": sum(x > 0 for x in each.values()), "valid": len(values),
                        "low": float(np.percentile(values, 2.5)), "high": float(np.percentile(values, 97.5))}
    return {"summary": table, "seeds": seeds, "primary": primary, "pairs": pairs,
            "decision": decide(pairs, controls, seeds, graph), "per_seed": dict(zip(seeds, summaries))}


def fold_dir(out, task, arm, seed, c, k):
    return Path(out) / task / arm / f"seed-{seed}" / c / f"fold-{k}"


def complete(out, task, arms, seeds, categories=None):
    return [s for s in seeds if all((fold_dir(out, task, a, s, c, k) / "result.json").is_file()
                                    for c in categories or I.CATEGORIES for k in S.KF for a in arms)]


def graph_cells(out, task, arms, seeds, reference, settings, batch):
    """A fixed seed-1 summation reference must be compared with every graph seed."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    code = G.code_sha()
    _, filename, _, _ = S.TASKS[task]
    runs, local = {}, {}
    for s in seeds:
        runs[s] = {}
        for c in I.CATEGORIES:
            runs[s][c] = []
            for k in S.KF:
                ref = reference[c][k]
                cell = dict(ref, arms={"summation": ref["arms"]["summation"]})
                for a in arms:
                    folder = fold_dir(out, task, a, s, c, k)
                    result = json.loads((folder / "result.json").read_text())
                    cfg = result["config"]
                    config = dict(G.settings_for(a, settings), version=G.VERSION, arm=G.arm(a), code=code)
                    S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == config
                              and cfg["arm"]["name"] == G.spec_of(task, a)["name"]
                              and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, batch)
                              and cfg["split_sha256"] == S.folds.digest(S.folds.category_split(c, "contract")),
                              f"Incompatible graph fit in {folder}")
                    stamp = result["audit"]["local_train_sha256"]
                    S.require(local.setdefault((c, k), stamp) == stamp, f"Different local scores in {folder}")
                    path = folder / (filename + ".csv.gz")
                    S.require(S.digest_file(path) == result["prediction_sha256"][filename], f"Changed {path}")
                    rows = S.read_rows(path)
                    S.validate(rows, task, c, k)
                    S.require(S.identity(rows, task) == ref["identity"], f"Unpaired labels or rows in {folder}")
                    cell["arms"].update(S.cell(rows, task, {a: [float(r["logit"]) for r in rows]})["arms"])
                runs[s][c].append(cell)
    return runs


def markdown(doc):
    out = ["# " + doc["title"], "", "MANDO-HGT classification on B2R file_kfold5. Percentages use the "
           "upstream best two of five for each F1 separately. All-five means are also shown. "
           "Scores are evaluated before averaging across seeds.", ""]
    for task in S.TASKS:
        d = doc.get(task)
        if not d:
            continue
        out += ["## " + task.title(), ""]
        if "decision" in d:
            dec = d["decision"]
            out += ["**PASS**" if dec["pass"] else "**HOLD** — " + ", ".join(dec["reasons"]), "",
                    f"Paired Buggy-F1 difference in percentage points for {d['primary']}. "
                    f"Seeds {', '.join(map(str, d['seeds']))}.", "",
                    "| Control | Difference | 95% interval | Categories up | Difference per seed |",
                    "|---|---:|---:|---:|---|"]
            for a, v in d["pairs"].items():
                by = ", ".join(f"{x:+.2f}" for x in v["by_seed"])
                out.append(f"| {a} | {v['mean']:+.2f} | {v['low']:+.2f} to {v['high']:+.2f} | {v['up']}/7 | {by} |")
            out.append("")
        out += S.table_text(d["summary"]) + [""]
    return "\n".join(out) + "\n"
