"""Paired comparison statistics and the run lookup they rely on."""
import json

import pytest

from mandohgt import training
from semgraph import analysis

OPTIONS = dict(labels="category", epochs=None, seed=1, pooling="authors", dataset="A",
               split="fixed", batch_files=0, reflect="upstream")


GPU = {"python": "3.12", "torch": "2.7.0", "dgl": "2.5", "device": "NVIDIA GeForce RTX 5080"}


def _write(work, variant, category, f1s, digests, first=0, stack=None, level="node"):
    cfg = training.run_config(level, "category", None, 1, "authors", "A", variant, "fixed", 0, "upstream")
    path = training.run_root(cfg, work) / str(training.REPORTS[level]).format(category=category)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([{"1": {"f1-score": f}, "repeat": first + r, "split_sha256": d,
                                 **({"stack": stack} if stack else {})}
                                for r, (f, d) in enumerate(zip(f1s, digests))]))


def test_holm_matches_the_step_down_definition():
    assert analysis.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert analysis.holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])


def test_sign_flip_is_small_for_a_consistent_shift_and_large_for_noise():
    assert analysis.sign_flip([1.0] * 12, draws=20000) < 0.001
    assert analysis.sign_flip([1.0, -1.0] * 6, draws=20000) > 0.5


def test_compare_pairs_repeats_and_refuses_different_splits(tmp_path):
    _write(tmp_path, None, "reentrancy", [0.5, 0.6, 0.7], ["a", "b", "c"])
    _write(tmp_path, "V3", "reentrancy", [0.6, 0.7, 0.7], ["a", "b", "c"])
    rows = analysis.compare(None, "V3", ["node"], ["reentrancy"], tmp_path, OPTIONS)
    per, pooled = rows
    assert per["mean_difference"] == pytest.approx(20 / 3)
    assert (per["wins"], per["losses"], per["repeats"]) == (2, 0, 3)
    assert pooled["category"] == "pooled" and pooled["categories_improved"] == 1
    _write(tmp_path, "P", "reentrancy", [0.6, 0.7, 0.7], ["a", "x", "c"])
    with pytest.raises(RuntimeError):
        analysis.compare(None, "P", ["node"], ["reentrancy"], tmp_path, OPTIONS)


def test_compare_reads_the_baseline_from_another_work_directory(tmp_path):
    here, there = tmp_path / "here", tmp_path / "there"
    _write(here, None, "reentrancy", [0.6, 0.7, 0.7], ["a", "b", "c"])
    _write(there, None, "reentrancy", [0.5, 0.7, 0.6], ["a", "b", "c"])
    per, _ = analysis.compare(None, None, ["node"], ["reentrancy"], here, OPTIONS, baseline_work=there)
    assert per["mean_difference"] == pytest.approx(20 / 3)
    assert per["baseline_buggy_f1"] == pytest.approx(60.0)


def test_compare_refuses_incomplete_results_unless_asked(tmp_path):
    _write(tmp_path, None, "reentrancy", [0.5, 0.6, 0.7], ["a", "b", "c"])
    _write(tmp_path, "V3", "reentrancy", [0.6, 0.7], ["a", "b"])                 # interrupted
    with pytest.raises(analysis.IncompleteComparison):
        analysis.compare(None, "V3", ["node"], ["reentrancy"], tmp_path, OPTIONS)
    with pytest.raises(analysis.IncompleteComparison):                            # a category missing
        analysis.compare(None, "V3", ["node"], ["reentrancy", "arithmetic"], tmp_path, OPTIONS)
    per, _ = analysis.compare(None, "V3", ["node"], ["reentrancy", "arithmetic"], tmp_path, OPTIONS,
                              allow_partial=True)
    assert per["repeats"] == 2


def test_buggy_f1_is_zero_when_the_report_has_no_buggy_class():
    assert analysis.buggy_f1({"0": {"f1-score": 1.0}}) == 0.0
    assert analysis.buggy_f1({"1": {"f1-score": 0.25}}) == 0.25


def test_compare_refuses_misnumbered_repeats_and_missing_digests(tmp_path):
    here, there = tmp_path / "here", tmp_path / "there"
    _write(there, None, "reentrancy", [1.0], [None])
    _write(here, None, "reentrancy", [0.0], [None], first=17)                      # the issue's case
    with pytest.raises(RuntimeError, match="repeat 17"):
        analysis.compare(None, None, ["node"], ["reentrancy"], here, OPTIONS, baseline_work=there)
    _write(here, None, "reentrancy", [0.0], [None])
    with pytest.raises(RuntimeError, match="no split digest"):
        analysis.compare(None, None, ["node"], ["reentrancy"], here, OPTIONS, baseline_work=there)


def test_interval_is_the_t_interval_of_the_mean():
    low, high = analysis.interval([1.0, 2.0, 3.0])
    assert (low + high) / 2 == pytest.approx(2.0)
    assert high - 2.0 == pytest.approx(2.919986 * 1.0 / 3 ** 0.5, rel=1e-5)        # t(0.95, 2)
    assert analysis.interval([4.0]) is None and analysis.interval([2.0, 2.0]) == [2.0, 2.0]


def _equivalence_rows(tmp_path, here_f1, categories, stack=GPU, repeats=5):
    here, there = tmp_path / "here", tmp_path / "there"
    for c, f1 in zip(categories, here_f1):
        digests = [f"{c}{r}" for r in range(repeats)]
        _write(there, None, c, [0.5] * repeats, digests)
        _write(here, None, c, f1, digests, stack=stack)
    return analysis.compare(None, None, ["node"], categories, here, OPTIONS, baseline_work=there)


def test_equivalence_needs_the_intervals_inside_the_margin(tmp_path):
    cats = ["reentrancy", "arithmetic", "access_control"]
    close = [[0.50, 0.51, 0.49, 0.50, 0.50]] * 3
    rows = _equivalence_rows(tmp_path / "a", close, cats)
    lines, failures = analysis.equivalence(rows, 2.0, ["node"], cats, 5, require_gpu=True)
    assert failures == [] and any("within +-2" in line for line in lines)
    # opposite shifts per category cancel in the mean, but not in the category-means interval
    shifted = [[0.55] * 5, [0.45] * 5, [0.50] * 5]
    rows = _equivalence_rows(tmp_path / "b", shifted, cats)
    pooled = rows[-1]
    assert pooled["mean_difference"] == pytest.approx(0.0)
    _, failures = analysis.equivalence(rows, 2.0, ["node"], cats, 5)
    assert any("category means" in f for f in failures)


def test_equivalence_refuses_few_pairs_and_unrecorded_or_cpu_stacks(tmp_path):
    cats = ["reentrancy"]
    one = _equivalence_rows(tmp_path / "a", [[0.0]], cats, repeats=1)               # p = 1, no interval
    assert one[-1]["p_sign_flip"] == 1.0
    _, failures = analysis.equivalence(one, 2.0, ["node"], cats, 5)
    assert failures and "needs 5 pairs" in failures[0]
    _, failures = analysis.equivalence(one, 2.0, ["node"], ["reentrancy", "arithmetic"], 1)
    assert failures and "missing ['arithmetic']" in failures[0]
    flat = [[0.5] * 5]
    for stack, reason in ((None, "do not record"), ({**GPU, "device": "cpu"}, "GPU stack")):
        rows = _equivalence_rows(tmp_path / reason.replace(" ", "_"), flat, cats, stack=stack)
        _, failures = analysis.equivalence(rows, 2.0, ["node"], cats, 5, require_gpu=True)
        assert any(reason in f for f in failures)


def test_compare_restricted_to_the_first_repeats(tmp_path):
    here = tmp_path / "w"
    _write(here, "V2", "reentrancy", [0.5] * 6, [f"d{r}" for r in range(6)])
    _write(here, "V3", "reentrancy", [0.6] * 10, [f"d{r}" for r in range(10)])
    with pytest.raises(analysis.IncompleteComparison):
        analysis.compare("V2", "V3", ["node"], ["reentrancy"], here, OPTIONS)
    rows = analysis.compare("V2", "V3", ["node"], ["reentrancy"], here, OPTIONS, repeats=6)
    assert rows[0]["repeats"] == 6 and rows[0]["mean_difference"] == pytest.approx(10.0)
    with pytest.raises(analysis.IncompleteComparison, match="--repeats 8"):
        analysis.compare("V2", "V3", ["node"], ["reentrancy"], here, OPTIONS, repeats=8)
