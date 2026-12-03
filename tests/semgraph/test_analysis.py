"""Paired comparison statistics and the run lookup they rely on."""
import json

import pytest

from mandohgt import training
from semgraph import analysis

OPTIONS = dict(labels="category", epochs=None, seed=1, pooling="authors", dataset="A",
               split="fixed", batch_files=0, reflect="upstream")


def _write(work, variant, category, f1s, digests):
    cfg = training.run_config("node", "category", None, 1, "authors", "A", variant, "fixed", 0, "upstream")
    path = training.run_root(cfg, work) / str(training.REPORTS["node"]).format(category=category)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([{"1": {"f1-score": f}, "repeat": r, "split_sha256": d}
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
