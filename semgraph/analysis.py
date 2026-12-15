"""Paired comparison of two graph variants trained on the same recorded splits.

For each category and level, repeat r of both variants used the same train/test files
(checked through the split digest every result records), so the per-repeat differences
in buggy-class F1 are paired observations.

* per category: two-sided Wilcoxon signed-rank test on the repeat differences, with
  Holm's correction across the categories of a level (with 5 repeats the smallest
  attainable two-sided p is 0.0625: development runs show direction, final runs use 20);
* pooled, per level: two-sided sign-flip permutation test of the mean difference over
  all category-repeat pairs (signs flipped independently per pair; 100,000 seeded draws),
  and the Wilcoxon test over the seven per-category mean differences as a coarser check.

A comparison is complete or refused: every requested category must have results on both
sides, in the same number of repeats, and result r of each side must be repeat r with a
recorded split digest equal to the other side's. Pairing only what both sides happen to
have would let an interrupted run or an incomplete copy pass as a full comparison;
``allow_partial`` (``semgraph compare --allow-partial``) is for looking at runs still in
progress. Every row also gives the 90% t interval of its mean difference and the software
stacks each side's results record.

The tests above look for a difference; not finding one is no evidence that there is none
(one pair always gives p = 1). ``equivalence`` decides the opposite question, whether two
sides agree within a margin: two one-sided tests at the 5% level (Schuirmann), i.e. the
90% interval of the mean difference inside [-margin, margin], over all pairs and over the
per-category means (the categories are the clusters: a category-level shift widens this
interval even where shifts of opposite sign cancel in the mean).
"""
import json
import random
import statistics

from mandohgt import training

PERMUTATIONS = 100_000


def _results(level, category, work, options):
    cfg = training.run_config(level, options["labels"], options["epochs"], options["seed"],
                              options["pooling"], options["dataset"], options["variant"],
                              options["split"], options["batch_files"], options["reflect"],
                              readout=options.get("readout", "all"))
    path = training.run_root(cfg, work) / str(training.REPORTS[level]).format(category=category)
    return json.loads(path.read_text()) if path.exists() else []


def holm(pvalues):
    """Holm-adjusted p-values, in the input order."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [None] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def sign_flip(differences, draws=PERMUTATIONS, seed=0):
    rng = random.Random(seed)
    observed = abs(statistics.mean(differences))
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in differences)) / len(differences)
               >= observed - 1e-12 for _ in range(draws))
    return (hits + 1) / (draws + 1)


def _wilcoxon(differences):
    from scipy.stats import wilcoxon
    if not any(differences):
        return 1.0
    return float(wilcoxon(differences, zero_method="wilcox", alternative="two-sided").pvalue)


def interval(values, confidence=0.90):
    """Two-sided t interval of the mean ([low, high]); None for fewer than two values."""
    from scipy.stats import t
    if len(values) < 2:
        return None
    mean = statistics.mean(values)
    half = float(t.ppf(0.5 + confidence / 2, len(values) - 1)) * statistics.stdev(values) / len(values) ** 0.5
    return [mean - half, mean + half]


def stacks(results):
    """The software stacks results record: [{"stack", "results", "adopted"}], first-seen
    order; "stack" None for results that record none (trained before results recorded it)."""
    out = []
    for r in results:
        entry = next((e for e in out if e["stack"] == r.get("stack")), None)
        if entry is None:
            entry = {"stack": r.get("stack"), "results": 0, "adopted": 0}
            out.append(entry)
        entry["results"] += 1
        entry["adopted"] += bool(r.get("stack_adopted"))
    return out


class IncompleteComparison(RuntimeError):
    pass


def _check_pairs(where, a, b):
    """Result r of each side is repeat r, trained on the same recorded split as the other's."""
    for r, (x, y) in enumerate(zip(a, b)):
        sides = (("baseline", x), ("variant", y))
        for side, result in sides:
            if result.get("repeat") != r:
                raise RuntimeError(f"{where}: the {side}'s result {r} is repeat {result.get('repeat')}; "
                                   "results must be repeats 0, 1, ... in order")
        for side, result in sides:
            if not result.get("split_sha256"):
                raise RuntimeError(f"{where}: the {side}'s repeat {r} records no split digest (not "
                                   "trained on a recorded split)")
        if x["split_sha256"] != y["split_sha256"]:
            raise RuntimeError(f"{where} repeat {r}: the two runs did not use the same recorded split")


def buggy_f1(result):
    """Buggy-class F1 of one result (0 when the buggy class is absent from the test set and
    the predictions, where sklearn's report has no entry for it)."""
    return result.get("1", {}).get("f1-score", 0.0)


def compare(baseline, variant, levels, categories, work, options, baseline_work=None,
            allow_partial=False, repeats=None):
    """Rows per (level, category) and one pooled row per level. ``options``: the run
    settings shared by both variants (labels, epochs, seed, pooling, dataset, split,
    batch_files, reflect); ``baseline`` / ``variant``: mandohgt variant tags (None = V0).
    ``baseline_work``: read the baseline from another work directory, e.g. the same
    configuration trained on another machine (acceptance of a new software stack).
    ``repeats``: compare repeats 0..repeats-1 only, which both sides must have (variants
    trained with different repeat counts are still paired by repeat: same split and seed)."""
    rows = []
    for level in levels:
        per_level, pairs = [], []
        for category in categories:
            a = _results(level, category, baseline_work or work, {**options, "variant": baseline})
            b = _results(level, category, work, {**options, "variant": variant})
            if repeats is not None:
                if not allow_partial and min(len(a), len(b)) < repeats:
                    raise IncompleteComparison(
                        f"{level} {category}: {len(a)} baseline and {len(b)} variant results; "
                        f"--repeats {repeats} needs that many on both sides")
                a, b = a[:repeats], b[:repeats]
            if not allow_partial and (not a or len(a) != len(b)):
                raise IncompleteComparison(
                    f"{level} {category}: {len(a)} baseline and {len(b)} variant results; a "
                    "comparison needs both complete (--allow-partial to look at runs in progress)")
            n = min(len(a), len(b))
            if n == 0:
                continue
            _check_pairs(f"{level} {category}", a[:n], b[:n])
            diffs = [100 * (buggy_f1(b[r]) - buggy_f1(a[r])) for r in range(n)]
            pairs += diffs
            per_level.append({"level": level, "category": category, "repeats": n,
                              "baseline_buggy_f1": statistics.mean(100 * buggy_f1(x) for x in a[:n]),
                              "variant_buggy_f1": statistics.mean(100 * buggy_f1(x) for x in b[:n]),
                              "mean_difference": statistics.mean(diffs),
                              "ci90": interval(diffs),
                              "wins": sum(d > 0 for d in diffs), "losses": sum(d < 0 for d in diffs),
                              "p_wilcoxon": _wilcoxon(diffs),
                              "baseline_stacks": stacks(a[:n]), "variant_stacks": stacks(b[:n])})
        for row, p in zip(per_level, holm([r["p_wilcoxon"] for r in per_level])):
            row["p_holm"] = p
        rows += per_level
        if per_level:
            means = [r["mean_difference"] for r in per_level]
            rows.append({"level": level, "category": "pooled", "repeats": len(pairs),
                         "mean_difference": statistics.mean(pairs), "ci90": interval(pairs),
                         "ci90_category_means": interval(means),
                         "categories_improved": sum(m > 0 for m in means),
                         "p_sign_flip": sign_flip(pairs),
                         "p_wilcoxon_category_means": _wilcoxon(means) if len(means) > 1 else None})
    return rows


def equivalence(rows, margin, levels, categories, repeats, require_gpu=False):
    """Whether ``compare`` rows show the two sides equal within ``margin`` buggy-F1 points,
    per level: (summary lines, failures); empty failures = equivalent.

    Requires every category with exactly ``repeats`` pairs, and both 90% intervals of the
    pooled row (pairs; category means, with more than one category) inside [-margin, margin]. ``require_gpu``: every
    variant result records one and the same stack, trained on a GPU and not adopted."""
    lines, failures = [], []
    for level in levels:
        own = {r["category"]: r for r in rows if r["level"] == level}
        pooled = own.pop("pooled", None)
        missing = [c for c in categories if c not in own]
        short = [f"{c} ({own[c]['repeats']})" for c in categories if c in own and own[c]["repeats"] != repeats]
        if missing or short or pooled is None:
            failures.append(f"{level}: needs {repeats} pairs in every category; missing {missing or '-'}, "
                            f"other counts {short or '-'}")
            continue
        if require_gpu:
            found = []
            for c in categories:
                for entry in own[c]["variant_stacks"]:
                    if entry["stack"] not in found:
                        found.append(entry["stack"])
                    if entry["stack"] is None or entry["adopted"]:
                        failures.append(f"{level} {c}: {entry['results']} variant results do not record "
                                        "the stack they were trained on")
            if len(found) != 1 or found[0] is None or found[0].get("device", "cpu") == "cpu":
                failures.append(f"{level}: the variant results are not from one recorded GPU stack: {found}")
        checks = [("ci90", f"{pooled['repeats']} pairs")]
        if len(categories) > 1:                 # one category: the pairs are its only cluster
            checks.append(("ci90_category_means", "category means"))
        for key, what in checks:
            ci = pooled[key]
            ok = ci is not None and -margin <= ci[0] and ci[1] <= margin
            lines.append(f"{level}: mean difference {pooled['mean_difference']:+.2f} buggy F1; 90% interval "
                         f"over {what} " + (f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "undefined")
                         + f" {'within' if ok else 'NOT within'} +-{margin:g}")
            if not ok:
                failures.append(f"{level}: the 90% interval over {what} is not within +-{margin:g}")
        lines.append(f"{level}: sign-flip p = {pooled['p_sign_flip']:.3f} (a test for a difference, "
                     "shown for information)")
    return lines, failures
