"""B2R file folds, the seven projections, restart checks and seed-level reports."""
import csv

import pytest

from mandohgt import b2r_folds as folds
from mandohgt import config, splits, training
from semgraph import b2r_line as line


def test_real_corpus_one_fold_per_origin(tmp_path):
    directory = tmp_path / "splits"
    line.freeze(directory, tmp_path)
    _, global_map = folds.inputs()
    origin_to_fold = {origin: i for i, entries in enumerate(global_map["folds"]) for origin in entries}
    assert len(origin_to_fold) == sum(map(len, global_map["folds"])) == 2563
    assert folds.digest(global_map) == "3098e886bacd02a25c8741e729327b4a19df26d75a4d309a254162cabe60685a"
    eligible = 0
    for category in config.CATEGORIES:
        doc = folds.category_split(category)
        origins = {r["name"]: r["origin"] for r in folds.eligible(category)}
        eligible += len(origins)
        for i, row in enumerate(doc["repeats"]):
            expected = {n for n, o in origins.items() if origin_to_fold[o] == i}
            assert set(row["test"]) == expected and set(row["train"]) == set(origins) - expected
    assert eligible == 1891
    counts = [len(r["test"]) for r in folds.category_split("time_manipulation")["repeats"]]
    assert counts == [54, 42, 52, 44, 58]
    # All records of a category were supplied. Neither source order nor baseline choice draws again.
    category = "arithmetic"
    doc = folds.category_split(category)
    _, digest = splits.load_or_draw(reversed(doc["files"]), "B2R", folds.PROTOCOL, "node", category, directory)
    assert digest == folds.digest(doc)
    # Different graph membership and tampering with an already frozen fold are both rejected.
    with pytest.raises(ValueError):
        splits.load_or_draw(doc["files"][1:], "B2R", folds.PROTOCOL, "node", category, directory)
    path = splits.path("B2R", folds.PROTOCOL, "node", category, directory)
    path.write_text("{}")
    with pytest.raises(ValueError, match="frozen"):
        splits.load_or_draw(doc["files"], "B2R", folds.PROTOCOL, "node", category, directory)


def test_file_folds_are_opt_in_and_have_distinct_run_ids():
    for dataset, level, split in (("A", "node", folds.PROTOCOL), ("B2", "node", folds.PROTOCOL),
                                  ("B2R", "contract", folds.PROTOCOL), ("B2R", "node", "fixed")):
        with pytest.raises(ValueError):
            training.run_config(level, "category", dataset=dataset, split=split)
    ids = {training.run_id(line.formal_config(v, s, 16)) for v in line.VARIANTS for s in line.SEEDS}
    assert len(ids) == 6
    assert line.formal_config("V0", 1, 16)["train_rate"] == 0.8
    assert training.run_config("node", "category", dataset="B2R", split="grouped")["train_rate"] == 0.7


def make_result(doc, seed, fold):
    score = .1 * seed + .01 * fold
    return {"repeat": fold, "fold": fold, "training_seed": seed, "split_protocol": folds.PROTOCOL,
            "split_sha256": folds.digest(doc), "global_sha256": doc["global_sha256"],
            "test_files": len(doc["repeats"][fold]["test"]),
            "stack": {"device": "test"}, "0": {"support": 50}, "1": {"support": 5, "f1-score": score}, "macro avg": {"f1-score": score}}


@pytest.mark.parametrize("count", [1, 2])
def test_complete_results_and_partial_resume(tmp_path, count):
    work, out = tmp_path / "work", tmp_path / "out"
    if count == 1:
        line.write(out / "training_repeats", count)
    for category in config.CATEGORIES:
        doc = folds.category_split(category)
        evidence = {"variants": {v: {"content_sha256": v} for v in line.VARIANTS},
                    "test_support": [[50, 5]] * 5, "global_sha256": doc["global_sha256"]}
        line.write(out / "graphs" / f"{category}.json", evidence)
        for v in line.VARIANTS:
            for seed in line.SEEDS[:count]:
                cfg = line.formal_config(v, seed, 0)
                root = training.run_root(cfg, work)
                line.write(root / "run.json", {"config": cfg, "graphs": dict.fromkeys(config.CATEGORIES, v)})
                report = root / str(training.REPORTS["node"]).format(category=category)
                records = [make_result(doc, seed, f) for f in range(5)]
                line.write(report, list(reversed(records)))
    assert len(line.summarize(work, out, 0)) == (3 + 21) * count
    def rows(name):
        with (out / name).open() as fd:
            return list(csv.DictReader(fd))
    assert [len(rows(n)) for n in ("fold_metrics.csv", "seed_means.csv", "summary.csv")] == [105 * count, 21 * count, 21]
    assert {int(row["seed_count"]) for row in rows("summary.csv")} == {count}
    summary = rows("summary.csv")[0]
    if count == 1:
        assert float(summary["buggy_f1_mean"]) == pytest.approx(12.0)
        assert summary["buggy_f1_seed_sd"] == summary["macro_f1_seed_sd"] == ""
    else:
        assert float(summary["buggy_f1_mean"]) == pytest.approx(17.0)
        assert float(summary["buggy_f1_seed_sd"]) == pytest.approx(2 ** -.5 * 10)
    line.write(report, records[:1] + records[2:])
    assert training.missing_repeats(root, cfg, category, 5) == [1]
    with pytest.raises(ValueError, match="incomplete"):
        line.summarize(work, out, 0)
    records[0]["training_seed"] = 999
    line.write(report, records)
    with pytest.raises(ValueError, match="incompatible"):
        training.missing_repeats(root, cfg, category, 5)
    with pytest.raises(ValueError, match="fold indices"):
        training.missing_repeats(root, cfg, category, 6)
    if count == 2:
        # Switching a partial two-seed run to one excludes every seed-2 record.
        line.write(out / "training_repeats", 1)
        selected = line.summarize(work, out, 0)
        assert len(selected) == 3 + 21 and report not in selected
        assert {r["seed"] for r in rows("fold_metrics.csv")} == {"1"}


def test_graph_evidence_detects_changed_bytes(tmp_path):
    category = "front_running"
    out = tmp_path / "out"
    reference = line.read(line.STRICT_REFERENCE)
    evidence = {"global_sha256": folds.category_split(category)["global_sha256"], "variants": {},
                "projection": reference["categories"][category], "parser_revision": reference["parser_revision"]}
    for v in line.VARIANTS:
        directory = line.graph_dir(tmp_path, category, v)
        directory.mkdir(parents=True)
        graph = directory / "cfg_cg_compressed_graphs.gpickle"
        graph.write_bytes(v.encode())
        line.write(directory / "manifest.json", {"graphs": {"cfg_cg": {"content_sha256": v}}})
        evidence["variants"][v] = {"content_sha256": v, "file_sha256": line.file_hash(graph)}
    line.write(out / "graphs" / f"{category}.json", evidence)
    line.frozen_graphs(tmp_path, out, category)
    graph.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        line.frozen_graphs(tmp_path, out, category)


def test_score_identity_tracks_lines_and_excludes_revert():
    import networkx as nx

    category = "front_running"
    graph = nx.MultiDiGraph()
    for node in (0, 1):
        graph.add_node(node, source_file="a.sol", node_type="EXPRESSION", node_source_code_lines=[node+1],
                       node_info_vulnerabilities=None, label="Node Type: Expression", node_expression="x")
    graph.nodes[0]["node_info_vulnerabilities"] = [{"category": category, "lines": [1]}]
    base_counts, direct, base_hash = line.scored_support(graph, category, projection=True)
    assert direct["a.sol"] == {1}
    graph.add_node(2, source_file="a.sol", node_type="REVERT", node_info_vulnerabilities=None)
    assert line.scored_support(graph, category)[2] == base_hash
    graph.nodes[0]["node_info_vulnerabilities"] = None
    graph.nodes[1]["node_info_vulnerabilities"] = [{"category": category, "lines": [2]}]
    counts, _, new_hash = line.scored_support(graph, category)
    assert counts == base_counts and new_hash != base_hash


def test_capacity_runs_cannot_be_formal_runs():
    options = dict(dataset="B2R", split=folds.PROTOCOL, capacity_only=True)
    cfg = training.run_config("node", "category", epochs=2, **options)
    assert cfg["capacity_only"]
    assert training.run_id(cfg) != training.run_id(line.formal_config("V0", 1, 0))
    with pytest.raises(ValueError, match="two epochs"):
        training.run_config("node", "category", epochs=50, **options)


def test_only_new_user_array_bases_get_a_compact_ast_name():
    from mandohgt.b2r_parser import normalize_new_arrays

    def named():
        return {"nodeType": "UserDefinedTypeName", "pathNode": {"nodeType": "IdentifierPath", "name": "X.Y"}}

    base, ordinary, non_array = named(), named(), named()
    written = dict(named(), name="Original")
    ast = [ordinary, {"nodeType": "NewExpression", "typeName": non_array}]
    for item in (base, written):
        array = {"nodeType": "ArrayTypeName", "baseType": item}
        ast.append({"nodeType": "NewExpression", "typeName": {"nodeType": "ArrayTypeName", "baseType": array}})
    assert normalize_new_arrays(ast) == 1
    assert base["name"] == "X.Y" and written["name"] == "Original"
    assert "name" not in ordinary and "name" not in non_array
    assert normalize_new_arrays(ast) == 0


@pytest.mark.parametrize("workers,batch", [(1, 0), (2, 16), (4, 8)])
def test_one_capacity_fit_is_bound_to_the_setting_and_all_graphs(tmp_path, monkeypatch, workers, batch):
    import subprocess

    out = tmp_path / "out"
    for c in config.CATEGORIES:
        n = len(folds.category_split(c)["files"])
        line.write(out / "graphs" / (c + ".json"),
                   {"test_support": [[5, 2]] * 5,
                    "variants": {v: {"nodes": n, "content_sha256": c + v} for v in line.VARIANTS}})
    category = "arithmetic"
    doc = folds.category_split(category)
    cfg = training.run_config("node", "category", 2, 1, dataset="B2R", split=folds.PROTOCOL,
                              variant="V3", batch_files=batch, capacity_only=True)
    root = training.run_root(cfg, tmp_path)
    line.write(root / "run.json", {"config": cfg, "graphs": {category: category + "V3"}})
    row = {"repeat": 0, "capacity_only": True, "training_seed": 1, "split_sha256": folds.digest(doc),
           "inference_files": len(doc["repeats"][0]["test"]), "inference_nodes": 7,
           "train_time": "1.0", "stack": {"device": "test GPU", "cuda": "test"}}
    path = root / str(training.REPORTS["node"]).format(category=category)
    line.write(path, [row])
    proof = line.verify_probes(tmp_path, out, batch, workers)
    assert proof["completed"] == 1 and len(proof["graphs"]) == 7
    assert proof["sample"] == {"category": category, "variant": "V3", "fold": 0, "epochs": 2,
                               "split_sha256": folds.digest(doc), "inference_files": 145, "inference_nodes": 7}
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda args, check: calls.append((args, check)))
    line.run_probe(tmp_path, out, batch, workers, "test-commit")
    assert len(calls) == 1 and calls[0][1]
    argv = calls[0][0]
    for option, value in (("--categories", category), ("--variants", "V3"), ("--repeat", "1"),
                          ("--epochs", "2"), ("--workers", str(workers)), ("--batch-files", str(batch)),
                          ("--device", "cuda:0")):
        assert argv[argv.index(option) + 1] == value
    assert "--capacity-only" in argv
    selection = line.verify_selection(out)
    assert selection["preflight_sha256"] == folds.digest(proof) and selection["commit"] == "test-commit"

    line.write(path, [dict(row, stack={"device": "cpu"})])
    with pytest.raises(ValueError, match="target GPU"):
        line.run_probe(tmp_path, out, batch, workers, "other-commit")
    assert line.verify_selection(out) == selection

    for change in ({"workers": workers + 1}, {"batch_files": batch + 1}):
        line.write(out / "selection.json", dict(selection, **change))
        with pytest.raises(ValueError, match="differs"):
            line.verify_selection(out)
    line.write(out / "selection.json", selection)
    for change in ({"inference_nodes": 6}, {"repeat": 1}, {"1": {}}, {"capacity_only": False}):
        line.write(path, [dict(row, **change)])
        with pytest.raises(ValueError, match="invalid capacity"):
            line.verify_probes(tmp_path, out, batch, workers)
    for rows in ([], [row, row]):
        line.write(path, rows)
        with pytest.raises(ValueError, match="exactly one fold"):
            line.verify_probes(tmp_path, out, batch, workers)

    other = out / "graphs/front_running.json"
    evidence = line.read(other)
    evidence["variants"]["P"]["content_sha256"] = "changed"
    line.write(other, evidence)
    with pytest.raises(ValueError, match="differs"):
        line.verify_selection(out)
