"""Guards for the B2R contract launcher, its real corpus splits and paired GPU probes."""
import csv

import pytest

from mandohgt import b2r_folds as folds, config, training
from semgraph import b2r_contract as contract
from semgraph import b2r_line as line


def test_contract_projection_includes_both_classes_and_shares_the_line_assignment(tmp_path):
    contract.freeze(tmp_path, tmp_path, "contract")
    global_map = line.read(tmp_path / "splits/B2R/file_kfold5/global.json")
    assert folds.digest(global_map) == line.read(line.STRICT_REFERENCE)["global_sha256"]
    origins = {origin: i for i, fold in enumerate(global_map["folds"]) for origin in fold}
    counts = [0, 0]
    for c in config.CATEGORIES:
        doc = folds.category_split(c, "contract")
        rows = {r["name"]: r for r in folds.eligible(c, "contract")}
        for f, split in enumerate(doc["repeats"]):
            assert set(split["test"]).isdisjoint(split["train"])
            assert set(split["test"] + split["train"]) == set(rows)
            assert {origins[rows[n]["origin"]] for n in split["test"]} == {f}
            assert {rows[n]["target"] for n in split["test"]} == {0, 1}
            for n in split["test"]:
                counts[rows[n]["target"]] += 1
        assert set(doc["files"]) > set(folds.category_split(c)["files"])
    assert counts == [1909, 1909]
    assert contract.TOTAL == 70


def test_gpu_selection_timing_oom_and_manual_override(tmp_path, monkeypatch):
    from collections import deque
    stack = {"device": "test", "cuda": "test"}
    for category in config.CATEGORIES:
        line.write(tmp_path / "graphs" / f"{category}.json", {"v3_training_pressure": [[i, 1, 2] for i in range(5)]})
    targets = contract.probe_folds(tmp_path, 1)
    assert targets == contract.probe_folds(tmp_path, 2) and len(set(targets)) == 2
    assert all(f == 4 for _, f in targets)
    monkeypatch.setattr(contract, "current_stack", lambda: stack)
    calls = []
    times = deque([None, 35, 22, 40, None])
    def measure(work, out, w, b):
        calls.append((w, b))
        t = times.popleft()
        if t is None:
            return {"workers": w, "batch_files": b, "status": "oom"}
        return {"workers": w, "batch_files": b, "status": "passed", "wall_seconds": t, "folds": [{"stack": stack}]}
    monkeypatch.setattr(contract, "measure", measure)
    contract.benchmark(tmp_path, tmp_path, "commit")
    assert calls == [(2, 16), (1, 16), (1, 32)]
    selected = line.read(tmp_path / "selection.json")
    assert (selected["workers"], selected["batch_files"]) == (1, 32)
    contract.benchmark(tmp_path, tmp_path, "commit", 1, 0)
    assert calls[-1] == (1, 0)
    prior = (tmp_path / "selection.json").read_bytes()
    with pytest.raises(RuntimeError, match="no measured"):
        contract.benchmark(tmp_path, tmp_path, "commit", 2, 64)
    assert (tmp_path / "selection.json").read_bytes() == prior
    with pytest.raises(ValueError):
        contract.candidates(0, 16)


def make_record(doc, fold, counts, stack):
    return {"repeat": fold, "fold": fold, "training_seed": 1, "split_protocol": folds.PROTOCOL,
            "split_sha256": folds.digest(doc), "global_sha256": doc["global_sha256"],
            "test_files": sum(counts), "stack": stack, "0": {"support": counts[0]},
            "1": {"support": counts[1], "f1-score": 0.75}, "macro avg": {"f1-score": 0.8}}


def test_report_resume_and_portable_bundle_require_the_same_70_contract_fits(tmp_path, monkeypatch):
    work, out = tmp_path / "data/contract", tmp_path / "runs/contract"
    monkeypatch.setattr(config, "REPO", tmp_path)
    stack = {"device": "test"}
    contract.freeze(work, out, "contract")
    selection = {"stack": stack, "batch_files": 16}
    line.write(out / "selection.json", selection)
    (out / "accepted_commit").write_text("commit\n")
    for c in config.CATEGORIES:
        doc = folds.category_split(c, "contract")
        targets = contract.labels_for(c)
        counts = [[sum(targets[n] == k for n in r["test"]) for k in (0, 1)] for r in doc["repeats"]]
        line.write(out / "graphs" / f"{c}.json", {"global_sha256": doc["global_sha256"], "test_support": counts,
                   "variants": {v: {"content_sha256": v + c} for v in contract.VARIANTS}})
        for v in contract.VARIANTS:
            cfg = line.formal_config(v, 1, 16, "contract")
            assert cfg["pooling"] == "differentiable" and cfg["epochs"] == 50 and cfg["max_lr"] == .01
            root = training.run_root(cfg, work)
            record = root / "run.json"
            meta = line.read(record) if record.exists() else {"config": cfg, "graphs": {}}
            meta["graphs"][c] = v + c
            line.write(record, meta)
            path = root / str(training.REPORTS["contract"]).format(category=c)
            records = [make_record(doc, f, counts[f], stack) for f in range(5)]
            line.write(path, records[1:])
            assert training.missing_repeats(root, cfg, c, 5) == [0]
            line.write(path, records)
    dst = tmp_path / "bundle"
    contract.bundle(work, out, dst, selection)
    assert len(list(csv.DictReader((dst / "runs/contract/fold_metrics.csv").open()))) == 70
    summaries = list(csv.DictReader((dst / "runs/contract/summary.csv").open()))
    assert len(summaries) == 14 and {r["variant"] for r in summaries} == {"V0", "V3"}
    assert len(list(dst.rglob("test_report.json"))) == 14
    assert not list(dst.rglob("*.gpickle"))
    line.write(path, records[:-1])
    with pytest.raises(ValueError, match="incomplete"):
        contract.bundle(work, out, tmp_path / "incomplete", selection)
    records[0]["1"]["support"] += 1
    line.write(path, records)
    with pytest.raises(ValueError, match="support"):
        contract.bundle(work, out, tmp_path / "bad", selection)


def test_single_worker_runs_the_two_selected_contract_folds_through_hgt(tmp_path):
    """Use small graphs with the real file assignment, including held-out negatives."""
    torch = pytest.importorskip("torch")
    pytest.importorskip("dgl")
    pytest.importorskip("torch_geometric")
    pytest.importorskip("pandas")
    import networkx as nx
    import pickle

    work, out = tmp_path / "work", tmp_path / "out"
    category = "front_running"
    for c in config.CATEGORIES:
        line.write(out / "graphs" / f"{c}.json", {"variants": {"V3": {"content_sha256": "small"}},
                   "v3_training_pressure": [[int(c == category), fold, 1] for fold in range(5)]})
    root = line.graph_dir(work, category, "V3", "contract")
    targets = contract.labels_for(category)
    root.mkdir(parents=True)
    g = nx.MultiDiGraph()
    for i, name in enumerate(sorted(targets)):
        for j, kind in enumerate(("FUNCTION_NAME", "EXPRESSION", "REVERT")):
            g.add_node(i*3+j, node_type=kind, source_file=name, node_info_vulnerabilities=None)
        g.add_edge(i*3, i*3+1, edge_type="next")
        g.add_edge(i*3+1, i*3+2, edge_type="abort")
    with (root / "cfg_cg_compressed_graphs.gpickle").open("wb") as handle:
        pickle.dump(g, handle, protocol=4)
    line.write(root / "manifest.json", {"graphs": {"cfg_cg": {"content_sha256": "small"}}})
    line.write(root / "graph_labels.json", [{"contract_name": n, "targets": y} for n, y in targets.items()])
    result = work / "probe.json"
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        contract.probe(work, out, 1, 32, result, device="cpu")
    finally:
        torch.set_num_threads(threads)
    rows = line.read(result)["folds"]
    assert [r["repeat"] for r in rows] == [3, 4]
    assert [r["inference_files"] for r in rows] == [55, 32]
    assert all(r["capacity_only"] and "1" not in r for r in rows)
    assert not training.run_root(line.formal_config("V3", 1, 32, "contract"), work).exists()


def test_only_allocation_failures_allow_the_next_candidate(tmp_path, monkeypatch):
    work, out = tmp_path / "work", tmp_path / "out"
    work.mkdir()
    child = tmp_path / "probe-child"
    child.write_text("#!/bin/sh\necho 'torch.OutOfMemoryError: CUDA out of memory'\nexit 1\n")
    child.chmod(0o755)
    monkeypatch.setattr(contract.sys, "executable", str(child))
    assert contract.measure(work, out, 2, 16)["status"] == "oom"
    child.write_text("#!/bin/sh\necho 'invalid contract target'\nexit 1\n")
    with pytest.raises(RuntimeError, match="probe failed"):
        contract.measure(work, out, 1, 32)
    assert not list(work.glob("probe-*"))
