"""Checks independent of DGL. No network, model or real contract input."""
import ast
import json
from pathlib import Path
from statistics import mean

import numpy as np
import pytest

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import report as P
from semgraph.stage2.n3f import scoring as S
from semgraph.stage2.n3f import vector_test as V


def released(task, reports, tmp_path):
    # Extract only the authors' pure reporting function, avoiding their training imports.
    name = "node" if task == "line" else "graph"
    module = Path(__file__).resolve().parents[2] / f"mandohgt/upstream/experiments/{name}_classification.py"
    tree = ast.parse(module.read_text())
    tree.body = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "get_avg_results"]
    scope = {"json": json, "mean": mean}
    exec(compile(tree, str(module), "exec"), scope)
    path = tmp_path / "test_report.json"
    path.write_text(json.dumps(reports))
    return scope["get_avg_results"](path)


@pytest.mark.parametrize("task", ["line", "contract"])
def test_independent_top_half_matches_upstream(task, tmp_path):
    values = [{"1": {"f1-score": b}, "macro avg": {"f1-score": m}}
              for b, m in ((.1, .9), (.4, .6), (.98, .4), (.2, .93), (.95, .45))]
    got = S.summarize(values)
    assert (got["buggy_upstream"], got["macro_upstream"]) == released(task, values, tmp_path)
    assert got["buggy_mean"] == pytest.approx(52.6)
    assert got["macro_mean"] == pytest.approx(65.6)


def test_native_classification_ties_duplicates_and_missing_classes():
    pytest.importorskip("torch")
    y = [1, 1, 0, 0, 1]
    z = [0, .2, -.2, 0, -.2]
    got = S.reports(y, {"a": z}, ["f", "f", "h", "h", "h"])["a"]
    assert got["confusion"] == [2, 0, 2, 1]
    assert got["classification"]["1"]["f1-score"] == pytest.approx(.5)
    assert got["classification"]["macro avg"]["f1-score"] == pytest.approx(7 / 12)
    assert sum(sum(x) for x in got["groups"].values()) == 5
    with pytest.raises(ValueError, match="Bad scores"):
        S.reports(y, {"a": [np.nan] * len(y)}, ["f"] * len(y))
    assert S.summarize([{"macro avg": {"f1-score": 1}}] * 5)["buggy_upstream"] == 0


def test_paired_seed_vs_fixed_reference_and_changed_rows():
    def cell(v):
        return {"identity": "rows", "arms": {a: {"classification": {"1": {"f1-score": x / 10},
                                                "macro avg": {"f1-score": x / 10}},
                                                "groups": {str(i): [x, 10-x, 10-x, x] for i in range(30)}}
                                             for a, x in [("llm", v)] + [(b, 6) for b in P.MUST_BEAT]}}
    runs = {i: {c: [cell(v) for k in S.KF] for c in I.CATEGORIES} for i, v in enumerate((8, 9, 7))}
    doc = P.paired(runs, graph=True, draws=50)
    assert doc["decision"]["pass"] and doc["pairs"]["summation"]["by_seed"] == [20, 30, 10]
    assert doc["pairs"]["edge"]["low"] == pytest.approx(20)
    runs[1][I.CATEGORIES[0]][2]["identity"] = "new"
    with pytest.raises(ValueError, match="Unpaired"):
        P.paired(runs, graph=True, draws=50)


def test_inner_alignment_uses_matching_outer_fold(monkeypatch):
    def sample(root, base, task, c, k, inner=False):
        v = (k + int(inner)) % 5
        rows = [dict(file=f"f{v}-{i}", target=i, split_group=str(i), logit=100 * inner + k + i)
                for i in range(2)]
        return rows[::-1] if inner else rows
    monkeypatch.setattr(S, "archive_rows", sample)
    data = V.aligned_rows(None, None, "contract", "c")
    assert [r["inner"] for r in data[::2]] == [104, 100, 101, 102, 103]
    assert [r["inner"] for r in data[1::2]] == [105, 101, 102, 103, 104]


def test_no_held_out_normalization_or_training():
    rng = np.random.default_rng(5)
    z = rng.normal(size=100)
    y = (z > 0).astype(int)
    fit, held, test = V.partitions(np.arange(100) % 5, 4)
    assert set(np.flatnonzero(held) % 5) == {0} and fit.sum() == 60
    a = V.combine([z], y, held, test)
    y[test] = 1 - y[test]
    z[-1] += 1e5
    b = V.combine([z], y, held, test)
    np.testing.assert_array_equal(a[:-1], b[:-1])
    assert b[-1] != a[-1]


def test_fixed_population_and_compiled_keys():
    c = "access_control"
    rows, held = S.population(c, "contract")
    assert len(rows) == 304 and [len(f) for f in held] == [56, 60, 53, 70, 65]
    sample = [dict(file=f, target=rows[f]["target"], fold=0, source=rows[f]["source"],
                   split_group=rows[f]["split_group"], logit=0) for f in held[0]]
    S.validate(sample, "contract", c, 0)
    with pytest.raises(ValueError, match="duplicate"):
        S.validate(sample + sample[:1], "contract", c, 0)
    with pytest.raises(ValueError, match="membership"):
        S.validate(sample[1:], "contract", c, 0)
    with pytest.raises(ValueError, match="membership"):
        S.validate(sample, "contract", c, 0, True)
    line, held = S.population(c, "line")
    sample = [dict(file=f, key=S.compiled()[line[f]["origin"]]["sha256"][:16]+"|x", label="0",
                   type="ENTRY_POINT", fold=0, source=line[f]["source"], split_group=line[f]["split_group"],
                   logit=0) for f in held[0]]
    S.validate(sample, "line", c, 0)
    sample[0]["key"] = "stale"
    with pytest.raises(ValueError, match="incompatible"):
        S.validate(sample, "line", c, 0)


def test_probe_fit_ignores_held_out_values():
    pytest.importorskip("torch")
    X = np.random.default_rng(42).normal(size=(100, 8))
    y = (X[:, 0] > 0).astype(int)
    fit, held, test = V.partitions(np.arange(100) % 5, 0)
    a = V.probe(X, y, fit, 6, "cpu")
    y[~fit] = 1 - y[~fit]
    X[test] *= 1000
    b = V.probe(X, y, fit, 6, "cpu")
    np.testing.assert_allclose(a[held], b[held], atol=1e-6)
