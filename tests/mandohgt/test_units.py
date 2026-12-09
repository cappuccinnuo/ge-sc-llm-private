"""Unit tests for mandohgt that need neither the faithful environment nor the data.

The end-to-end checks (graphs equal to the authors' evidence) run with
`python -m mandohgt verify` in the faithful environment; see mandohgt/README.md.
"""
import hashlib
import io
import json
import pickle

import pytest

from mandohgt import config, graphs, sources


def test_vendored_upstream_code_is_unmodified():
    assert sources.vendored_code_matches() == []
    assert len(sources.pinned_blobs()) == 21


def test_authors_compiler_set():
    assert set(config.NOT_INSTALLED_BY_AUTHORS) & set(config.AUTHORS_COMPILERS) == set()
    assert config.FALLBACK_SOLC in config.AUTHORS_COMPILERS
    assert set(config.AUTHORS_COMPILERS) <= set(config.SOLC_BUILDS)
    keys = [tuple(map(int, v.split("."))) for v in config.AUTHORS_COMPILERS]
    assert keys == sorted(keys)
    assert all(len(digest) == 64 for _, digest in config.SOLC_BUILDS.values())


def test_label_files_follow_the_category():
    for category in config.CATEGORIES:
        solidifi, smartbugs = config.label_files(category)
        assert f"/{category}/" in solidifi
        assert smartbugs.endswith("smartbug-dataset/vulnerabilities.json")


def test_allowlist_unpickler_refuses_code():
    class Evil:
        def __reduce__(self):
            import os
            return (os.system, ("true",))

    with pytest.raises(pickle.UnpicklingError):
        graphs._AllowlistUnpickler(io.BytesIO(pickle.dumps(Evil()))).load()
    assert graphs._AllowlistUnpickler(io.BytesIO(pickle.dumps({"a": [1]}))).load() == {"a": [1]}


def test_contract_labels(tmp_path):
    root = tmp_path / graphs.SOURCE_CODE / "reentrancy"
    (root / "buggy_curated").mkdir(parents=True)
    (root / "clean_71_buggy_curated_0").mkdir(parents=True)
    for name in ("b1.sol", "b2.sol"):
        (root / "buggy_curated" / name).write_text("")
        (root / "clean_71_buggy_curated_0" / name).write_text("")
    (root / "clean_71_buggy_curated_0" / "c1.sol").write_text("")
    labels = graphs.contract_labels("reentrancy", tmp_path)
    assert labels == [{"contract_name": "b1.sol", "targets": 1},
                      {"contract_name": "b2.sol", "targets": 1},
                      {"contract_name": "c1.sol", "targets": 0}]
    (root / "buggy_curated" / "b3.sol").write_text("")
    with pytest.raises(RuntimeError):
        graphs.contract_labels("reentrancy", tmp_path)


def test_canonical_form_ignores_node_numbering():
    nx = pytest.importorskip("networkx")
    a = nx.MultiDiGraph()
    a.add_node(0, node_type="ENTRY_POINT", source_file="x.sol")
    a.add_node(1, node_type="EXPRESSION", source_file="x.sol")
    a.add_edge(0, 1, edge_type="next")
    b = nx.relabel_nodes(a, {0: 7, 1: 3})
    assert graphs._canonical(a) == graphs._canonical(b)
    b.add_edge(3, 7, edge_type="next")
    assert graphs._canonical(a) != graphs._canonical(b)


def test_report_statistics(tmp_path):
    from mandohgt import training
    cfg = training.run_config("node")
    path = training.run_root(cfg, tmp_path) / str(training.REPORTS["node"]).format(category="reentrancy")
    path.parent.mkdir(parents=True)
    runs = [{"1": {"f1-score": f}, "macro avg": {"f1-score": f}} for f in (0.9, 0.8, 0.7, 0.6)]
    path.write_text(json.dumps(runs))
    (row,) = training.report("node", ["reentrancy"], work=tmp_path)
    assert row["runs"] == 4
    assert row["buggy_f1_mean"] == pytest.approx(75.0)
    assert row["buggy_f1_upstream"] == pytest.approx(85.0)   # best half, as upstream reports
    assert row["paper_buggy_f1"] == config.PAPER_BUGGY_F1["node"]["reentrancy"]


def _label_files(tmp_path, solidifi, smartbugs):
    for name, entries in ((config.label_files("reentrancy")[0], solidifi),
                          (config.label_files("reentrancy")[1], smartbugs)):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entries))


def test_label_policies(tmp_path):
    dup = "0x627f.sol"
    solidifi = [{"name": "buggy_1.sol", "vulnerabilities": [{"lines": [5], "category": "reentrancy"}]}]
    smartbugs = [{"name": dup, "vulnerabilities": [{"lines": [94], "category": "reentrancy"}]},
                 {"name": dup, "vulnerabilities": [{"lines": [44], "category": "unchecked_low_level_calls"}]},
                 {"name": "other.sol", "vulnerabilities": [{"lines": [7], "category": "arithmetic"}]}]
    _label_files(tmp_path, solidifi, smartbugs)
    authors = graphs.vulnerability_entries("reentrancy", "authors", tmp_path)
    assert authors == solidifi + smartbugs            # upstream then keeps the *last* match
    last = [e for e in authors if e["name"] == dup][-1]
    assert last["vulnerabilities"][0]["category"] == "unchecked_low_level_calls"
    category = graphs.vulnerability_entries("reentrancy", "category", tmp_path)
    assert category == [
        {"name": "buggy_1.sol", "vulnerabilities": [{"lines": [5], "category": "reentrancy"}]},
        {"name": dup, "vulnerabilities": [{"lines": [94], "category": "reentrancy"}]}]


def test_run_ids_separate_every_configuration():
    from mandohgt import training
    base = training.run_config("node")
    assert base["epochs"] == 100 and base["lr"] == 0.0002
    assert training.run_id(training.run_config("node")) == training.run_id(base)
    others = [training.run_config("node", epochs=50), training.run_config("node", epochs=2),
              training.run_config("node", labels="category"), training.run_config("node", seed=2),
              training.run_config("contract")]
    ids = {training.run_id(c) for c in others}
    assert len(ids) == len(others) and training.run_id(base) not in ids


def test_runs_of_other_configurations_are_not_counted(tmp_path):
    from mandohgt import training
    smoke, paper = training.run_config("node", epochs=2), training.run_config("node")
    for cfg, n in ((smoke, 3), (paper, 1)):
        path = training.run_root(cfg, tmp_path) / str(training.REPORTS["node"]).format(category="reentrancy")
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps([{}] * n))
    assert training.completed(training.run_root(paper, tmp_path), paper, "reentrancy") == 1
    assert training.completed(training.run_root(smoke, tmp_path), smoke, "reentrancy") == 3


def test_changed_graph_is_refused_once_runs_exist(tmp_path):
    from mandohgt import training
    cfg = training.run_config("node")
    graph_dir = graphs.graph_root("authors", tmp_path) / graphs.SOURCE_CODE / "reentrancy" / "buggy_curated"
    graph_dir.mkdir(parents=True)
    (graph_dir / "cfg_cg_compressed_graphs.gpickle").write_bytes(b"graph")

    def built(content):
        (graph_dir / "manifest.json").write_text(
            json.dumps({"graphs": {"cfg_cg": {"content_sha256": content}}}))

    built("v1")
    root = training.prepare_run(cfg, tmp_path)
    training.bind_graph(root, cfg, "reentrancy")
    built("v2")                                       # rebuilt before any run: accepted
    training.bind_graph(root, cfg, "reentrancy")
    report = root / str(training.REPORTS["node"]).format(category="reentrancy")
    report.parent.mkdir(parents=True)
    report.write_text(json.dumps([{}]))
    training.bind_graph(root, cfg, "reentrancy")      # same content again: accepted
    built("v3")                                       # content changed after a run: refused
    with pytest.raises(RuntimeError, match="graph content changed"):
        training.bind_graph(root, cfg, "reentrancy")


def test_content_digest_ignores_numbering_but_not_labels():
    nx = pytest.importorskip("networkx")
    a = nx.MultiDiGraph()
    a.add_node(0, node_type="ENTRY_POINT", node_info_vulnerabilities=None)
    a.add_node(1, node_type="EXPRESSION", node_info_vulnerabilities=[{"lines": [3], "category": "reentrancy"}])
    a.add_edge(0, 1, edge_type="next")
    b = nx.relabel_nodes(a, {0: 1, 1: 0})
    for graph in (a, nx.MultiDiGraph()):
        nodes, edges = graphs._canonical(graph)
        archived_json = json.dumps([sorted(nodes.items()), sorted(edges.items())]).encode()
        assert graphs.content_digest(graph) == hashlib.sha256(archived_json).hexdigest()
    assert graphs.content_digest(a) == graphs.content_digest(b)
    b.nodes[0]["node_info_vulnerabilities"] = None
    assert graphs.content_digest(a) != graphs.content_digest(b)


def test_paper_protocol_and_reference_values():
    assert config.PROTOCOL["node"] == {"epochs": 100, "lr": 0.0002, "max_lr": 0.005}
    assert config.PROTOCOL["contract"] == {"epochs": 50, "lr": 0.0005, "max_lr": 0.01}
    for level in ("node", "contract"):
        assert set(config.PAPER_BUGGY_F1[level]) == set(config.CATEGORIES)


def test_contract_train_uses_the_paper_learning_rate(monkeypatch):
    torch = pytest.importorskip("torch")
    from types import SimpleNamespace
    from mandohgt import training
    seen = {}
    adam_class = torch.optim.Adam

    def make_adam(params, lr):            # patched in torch.optim only, so the real class's
        seen["lr"] = lr                   # own super() calls still resolve
        seen["optimizer"] = adam_class(params, lr=lr)
        return seen["optimizer"]

    monkeypatch.setattr(torch.optim, "Adam", make_adam)

    class Model(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.w = torch.nn.Parameter(torch.zeros(2, 2))

        def forward(self, files):
            return self.w.expand(len(files), 2), None

    train = training._contract_train(SimpleNamespace(EPOCHS=3), lr=0.0005, max_lr=0.01)
    train(Model(), ["a.sol", "b.sol"], torch.tensor([0, 1]), "cpu")
    group = seen["optimizer"].param_groups[0]
    assert seen["lr"] == 0.0005
    assert group["max_lr"] == 0.01                      # set by OneCycleLR
    (state,) = seen["optimizer"].state.values()
    assert int(state["step"]) == 3                      # one optimizer step per epoch


def test_existing_run_ids_are_unchanged_by_the_pooling_option():
    from mandohgt import training
    # ids of the uploaded five-repeat results (results/mandohgt-faithful-20261129-repeat5)
    assert training.run_id(training.run_config("contract")) == "contract-authors-e50-lr0.0005-0.01-s1-fd487190"
    assert training.run_id(training.run_config("node")) == "node-authors-e100-lr0.0002-0.005-s1-6191783f"
    corrected = training.run_config("contract", pooling="differentiable")
    assert corrected["pooling"] == "differentiable"
    assert training.run_id(corrected).startswith("contract-authors-differentiable-e50-")
    assert training.run_config("node", pooling="differentiable") == training.run_config("node")
    with pytest.raises(ValueError):
        training.run_config("contract", pooling="max")


def test_effective_one_cycle_schedule():
    assert config.effective_schedule("contract") == pytest.approx((0.0004, 0.01, 4e-8))
    assert config.effective_schedule("node") == pytest.approx((0.0002, 0.005, 2e-8))
    torch = pytest.importorskip("torch")
    for level in ("node", "contract"):
        p = config.PROTOCOL[level]
        opt = torch.optim.Adam([torch.nn.Parameter(torch.zeros(1))], lr=p["lr"])
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=p["max_lr"], total_steps=p["epochs"])
        seen = []
        for _ in range(p["epochs"]):
            seen.append(opt.param_groups[0]["lr"])
            opt.step()
            sched.step()
        first, peak, last = config.effective_schedule(level)
        assert seen[0] == pytest.approx(first) and max(seen) == pytest.approx(peak)
        assert seen[-1] == pytest.approx(last, rel=1e-3)


def test_mean_pool_keeps_the_gradient():
    torch = pytest.importorskip("torch")
    from mandohgt import models
    hiddens = torch.arange(12.0).reshape(4, 3).requires_grad_()
    pooled = models.mean_pool(hiddens, [[0, 1], [2, 3]])
    assert torch.equal(pooled.detach(), torch.tensor([[1.5, 2.5, 3.5], [7.5, 8.5, 9.5]]))
    pooled.sum().backward()
    assert torch.equal(hiddens.grad, torch.full((4, 3), 0.5))
    # upstream's pooling (.tolist() -> torch.tensor) cuts the graph
    cut = torch.tensor([hiddens[[0, 1]].mean(0).tolist()])
    assert not cut.requires_grad


def test_paired_options_enter_the_run_id_only_when_set():
    from mandohgt import training
    base = training.run_config("node")
    assert not training.paired(base)
    fixed = training.run_config("node", split="fixed")
    assert training.paired(fixed) and training.run_id(fixed) != training.run_id(base)
    assert "-fixed-" in training.run_id(fixed)
    variant = training.run_config("node", variant="V3", split="fixed")
    assert "-V3-fixed-" in training.run_id(variant)
    batched = training.run_config("node", split="fixed", batch_files=64)
    assert training.run_id(batched) != training.run_id(fixed)
    assert training.run_config("node")["graph"] == "cfg_cg"       # protocol constant untouched
    with pytest.raises(ValueError):
        training.run_config("node", batch_files=64)               # needs a recorded split
    with pytest.raises(ValueError):
        training.run_config("node", variant="V3")
    with pytest.raises(ValueError):
        training.run_config("node", split="random")


def test_variant_runs_need_their_graph_root(tmp_path):
    from mandohgt import training
    with pytest.raises(ValueError):
        training.prepare_run(training.run_config("node", variant="V3", split="fixed"), tmp_path)


def test_fixed_splits_are_recorded_stratified_and_shared(tmp_path, monkeypatch):
    from mandohgt import splits
    monkeypatch.setattr(splits, "_curated_names", lambda category: {f"c{i}.sol" for i in range(10)})
    files = [f"c{i}.sol" for i in range(10)] + [f"o{i}.sol" for i in range(20)]
    doc, digest = splits.load_or_draw(files, "A", "fixed", "node", "reentrancy", tmp_path)
    again, digest2 = splits.load_or_draw(list(reversed(files)), "A", "fixed", "node", "reentrancy", tmp_path)
    assert doc == again and digest == digest2 and len(doc["repeats"]) == splits.REPEATS
    for rep in doc["repeats"]:
        assert sorted(rep["train"] + rep["test"]) == sorted(files)
        assert sum(f.startswith("c") for f in rep["train"]) == 7      # int(0.7 * 10)
        assert sum(f.startswith("o") for f in rep["train"]) == 14     # int(0.7 * 20)
    assert len({tuple(r["test"]) for r in doc["repeats"]}) > 1
    with pytest.raises(RuntimeError):
        splits.load_or_draw(files[:-1], "A", "fixed", "node", "reentrancy", tmp_path)


def test_grouped_splits_keep_projects_and_duplicates_together(monkeypatch):
    from mandohgt import dataset_b, splits
    rows = ([{"name": f"p{i}.sol", "source": "DAppSCAN", "project": f"proj{i // 3}", "sha256": f"h{i}"}
             for i in range(12)]
            + [{"name": f"s{i}.sol", "source": "SolidiFI", "project": None, "sha256": f"x{i % 5}"}
               for i in range(10)])
    monkeypatch.setattr(dataset_b, "rows", lambda category, dataset="B": (rows, None))
    doc = splits.draw([r["name"] for r in rows], "B", "grouped", "node", "reentrancy")
    for rep in doc["repeats"]:
        test = set(rep["test"])
        for g in range(4):
            members = {f"p{i}.sol" for i in range(3 * g, 3 * g + 3)}
            assert members <= test or not members & test
        for h in range(5):
            members = {f"s{i}.sol" for i in range(10) if i % 5 == h}
            assert members <= test or not members & test
    with pytest.raises(ValueError):
        splits.draw(["a.sol"], "A", "grouped", "node", "reentrancy")


# --------------------------------------------------------------------------- parallel schedule

def _record_many(root, cfg, repeats):
    from mandohgt import training
    for r in repeats:
        training.record_result(root, cfg, "reentrancy", {"repeat": r, "split_sha256": "d"})


def test_results_recorded_out_of_order_are_kept_in_repeat_order(tmp_path):
    from mandohgt import training
    cfg = training.run_config("node", split="fixed")
    root = training.run_root(cfg, tmp_path)
    _record_many(root, cfg, [3, 0, 2])
    assert training.done_repeats(root, cfg, "reentrancy") == {0, 2, 3}
    assert training.missing_repeats(root, cfg, "reentrancy", 5) == [1, 4]   # gaps are trained again
    path = root / str(training.REPORTS["node"]).format(category="reentrancy")
    assert [r["repeat"] for r in json.loads(path.read_text())] == [0, 2, 3]
    with pytest.raises(RuntimeError, match="repeat 2 is already recorded"):
        _record_many(root, cfg, [2])


def test_concurrent_workers_each_add_their_repeat(tmp_path):
    import multiprocessing
    from mandohgt import training
    cfg = training.run_config("node", split="fixed")
    root = training.run_root(cfg, tmp_path)
    context = multiprocessing.get_context("spawn")
    workers = [context.Process(target=_record_many, args=(root, cfg, range(w, 40, 4))) for w in range(4)]
    for p in workers:
        p.start()
    for p in workers:
        p.join()
    assert all(p.exitcode == 0 for p in workers)
    path = root / str(training.REPORTS["node"]).format(category="reentrancy")
    assert [r["repeat"] for r in json.loads(path.read_text())] == list(range(40))


def test_one_training_per_work_folder(tmp_path):
    from mandohgt import training
    with training.exclusive([tmp_path]):
        with pytest.raises(RuntimeError, match="another training is running"):
            with training.exclusive([tmp_path]):
                pass
    with training.exclusive([tmp_path]):                    # released again
        pass


def test_result_difference_ignores_times_and_stack():
    from mandohgt import schedule
    a = {"1": {"f1-score": 0.5, "support": 10}, "repeat": 0, "split_sha256": "d", "train_time": "3"}
    assert schedule._difference(a, {**a, "train_time": "9", "stack": {"device": "x"}}) == 0.0
    assert schedule._difference(a, {**a, "1": {"f1-score": 0.75, "support": 10}}) == 0.25
    assert schedule._difference(a, {**a, "split_sha256": "e"}) == float("inf")
