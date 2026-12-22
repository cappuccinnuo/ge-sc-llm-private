"""Regression tests for paired development reporting, independent of model fitting."""
import gzip
import json
from types import SimpleNamespace

import pytest

from mandohgt import b2r_folds
from semgraph.stage2.n3v2 import report


@pytest.fixture
def study(tmp_path, monkeypatch):
    monkeypatch.setattr(b2r_folds, "DATA", tmp_path)
    monkeypatch.setattr(report, "DRAWS", 4)
    (tmp_path / "dataset_b2r_compiled.json").write_text(json.dumps({"files": {"p": {"labels": {"c": [1]}}}}))
    store = SimpleNamespace(rows={"p": dict(origin="p", line_eligible=True, split_group="g"),
                                  "n": dict(line_eligible=False, split_group="g")},
                            nodes=[dict(key="x", lines=[1]), dict(key="y", lines=[2])],
                            by_file={"p": [0, 1]}, task_node=[True, True])
    letters = "BRGSL"
    for L in letters:
        for task, text in [
            ("file", "file,fold,source,family,split_group,target,exposed,logit\n"
                     "p,1,DAppSCAN,DAppSCAN,g,1,0,1\nn,1,DAppSCAN,DAppSCAN,g,0,0,-1\n"),
            ("line", "file,fold,source,split_group,key,label,exposed,local,logit\n"
                     "p,1,DAppSCAN,g,x,1,0,0,1\np,1,DAppSCAN,g,y,0,0,0,-1\n"),
        ]:
            folder = tmp_path / "c" / report.arm(task, L)
            folder.mkdir(parents=True)
            name = "files.csv.gz" if task == "file" else "nodes.csv.gz"
            (folder / name).write_bytes(gzip.compress(text.encode()))
    return tmp_path, ["c"], {"c": store}, {"c": ["p", "n"]}, letters


def test_counts_and_full_coverage(study):
    summary = report.build(*study, full_coverage=["c"])
    scores = summary["categories"]["c"]["dl"]["B"]
    assert (scores["files"], scores["locator_files"]) == (2, 1)
    assert summary["decisions"]["file"]["baseline"] == "R"
    assert summary["decisions"]["line"]["selection_value"] is None
    for item in summary["comparisons"]:
        if (item["a"], item["b"]) == ("G", "L"):
            assert item["delta_pp"]["c"] is item["macro_pp"] is item["ci95_pp"] is None
        else:
            assert item["ci95_pp"] == [0, 0]
    assert report.build(*study)["decisions"]["line"]["selection_value"] is False


@pytest.mark.parametrize("name", ["C-V2G/files.csv.gz", "C-nofile-V2G/nodes.csv.gz"])
def test_mismatched_labels_rejected(study, name):
    path = study[0] / "c" / name
    raw = gzip.decompress(path.read_bytes()).replace(b",1,0,", b",0,0,")
    path.write_bytes(gzip.compress(raw))
    with pytest.raises(ValueError, match="not paired"):
        report.build(*study)


def test_missing_held_file_or_node_rejected(study):
    study[3]["c"].append("extra")
    with pytest.raises(ValueError, match="development file set"):
        report.build(*study)
    study[3]["c"].pop()
    study[2]["c"].nodes[0]["key"] = "extra"
    with pytest.raises(ValueError, match="locator file or node set"):
        report.build(*study)


def test_bootstrap_never_drops_a_category(monkeypatch):
    monkeypatch.setattr(report, "DRAWS", 10)
    valid = dict(groups=["g"], node_files={"g": ["x"]}, node_ap={"B": {"x": .5}, "G": {"x": 1}})
    invalid = dict(valid, node_files={"g": []})
    assert report.bootstrap({"a": valid, "b": invalid}, "B", "G", "line") is None


def test_screen_needs_same_categories_and_stop_uses_macro_gain():
    comparisons = []
    for task in report.TASKS:
        for a, b, deltas in [("S", "G", [2, 2, -0.5]), ("R", "G", [-0.5, 2, 2]), ("G", "L", [0, 0, 0])]:
            comparisons.append(dict(task=task, a=a, b=b, macro_pp=sum(deltas) / 3,
                                    delta_pp=dict(enumerate(deltas))))
    decisions = report.decisions(comparisons, "BRGSL")
    assert decisions["file"]["label_value"] is False  # only one category beats both
    assert decisions["stop_llm"] is False  # positive macro gain over both controls
    for item in comparisons:
        item.update(macro_pp=0, delta_pp={0: 0, 1: 0, 2: 0})
    assert report.decisions(comparisons, "BRGSL")["stop_llm"] is True
