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
sides, in the same number of repeats. Pairing only what both sides happen to have would
let an interrupted run or an incomplete copy pass as a full comparison; ``allow_partial``
(``semgraph compare --allow-partial``) is for looking at runs still in progress.
"""
import json
import random
import statistics

from mandohgt import training

PERMUTATIONS = 100_000


def _results(level, category, work, options):
    cfg = training.run_config(level, options["labels"], options["epochs"], options["seed"],
                              options["pooling"], options["dataset"], options["variant"],
                              options["split"], options["batch_files"], options["reflect"])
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


class IncompleteComparison(RuntimeError):
    pass


def buggy_f1(result):
    """Buggy-class F1 of one result (0 when the buggy class is absent from the test set and
    the predictions, where sklearn's report has no entry for it)."""
    return result.get("1", {}).get("f1-score", 0.0)


def compare(baseline, variant, levels, categories, work, options, baseline_work=None,
            allow_partial=False):
    """Rows per (level, category) and one pooled row per level. ``options``: the run
    settings shared by both variants (labels, epochs, seed, pooling, dataset, split,
    batch_files, reflect); ``baseline`` / ``variant``: mandohgt variant tags (None = V0).
    ``baseline_work``: read the baseline from another work directory, e.g. the same
    configuration trained on another machine (acceptance of a new software stack)."""
    rows = []
    for level in levels:
        per_level, pairs = [], []
        for category in categories:
            a = _results(level, category, baseline_work or work, {**options, "variant": baseline})
            b = _results(level, category, work, {**options, "variant": variant})
            if not allow_partial and (not a or len(a) != len(b)):
                raise IncompleteComparison(
                    f"{level} {category}: {len(a)} baseline and {len(b)} variant results; a "
                    "comparison needs both complete (--allow-partial to look at runs in progress)")
            n = min(len(a), len(b))
            if n == 0:
                continue
            for r in range(n):
                if a[r].get("split_sha256") != b[r].get("split_sha256") or a[r].get("repeat") != r:
                    raise RuntimeError(f"{level} {category} repeat {r}: the two runs did not use "
                                       "the same recorded split")
            diffs = [100 * (buggy_f1(b[r]) - buggy_f1(a[r])) for r in range(n)]
            pairs += diffs
            per_level.append({"level": level, "category": category, "repeats": n,
                              "baseline_buggy_f1": statistics.mean(100 * buggy_f1(x) for x in a[:n]),
                              "variant_buggy_f1": statistics.mean(100 * buggy_f1(x) for x in b[:n]),
                              "mean_difference": statistics.mean(diffs),
                              "wins": sum(d > 0 for d in diffs), "losses": sum(d < 0 for d in diffs),
                              "p_wilcoxon": _wilcoxon(diffs)})
        for row, p in zip(per_level, holm([r["p_wilcoxon"] for r in per_level])):
            row["p_holm"] = p
        rows += per_level
        if per_level:
            means = [r["mean_difference"] for r in per_level]
            rows.append({"level": level, "category": "pooled", "repeats": len(pairs),
                         "mean_difference": statistics.mean(pairs),
                         "categories_improved": sum(m > 0 for m in means),
                         "p_sign_flip": sign_flip(pairs),
                         "p_wilcoxon_category_means": _wilcoxon(means) if len(means) > 1 else None})
    return rows
