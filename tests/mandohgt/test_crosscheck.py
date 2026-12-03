"""Cross-stack support: compat patches, graph and model checks, the stack record, and
comparison across work directories."""
import json
import pickle

import pytest

from mandohgt import compat, crosscheck, training


def test_compat_fills_in_gpickle_only_when_networkx_lacks_it(tmp_path, monkeypatch):
    nx = pytest.importorskip("networkx")
    monkeypatch.setattr(compat, "_APPLIED", [])
    if hasattr(nx, "read_gpickle"):                      # an old networkx: nothing to do
        original = nx.read_gpickle
        compat.install()
        assert nx.read_gpickle is original and compat.applied() == []
        return
    monkeypatch.delattr(nx, "write_gpickle", raising=False)
    compat.install()
    compat.install()                                     # idempotent
    assert compat.applied() == ["networkx.read_gpickle"]
    graph = nx.MultiDiGraph()
    graph.add_node(0, node_type="EXPRESSION", source_file="a.sol")
    graph.add_edge(0, 0, edge_type="next")
    nx.write_gpickle(graph, tmp_path / "g.gpickle")
    back = nx.read_gpickle(tmp_path / "g.gpickle")
    assert dict(back.nodes(data=True)) == dict(graph.nodes(data=True))
    assert list(back.edges(data=True)) == list(graph.edges(data=True))
    monkeypatch.delattr(nx, "read_gpickle")


def test_graph_check_needs_every_reference_graph_equal_to_its_file_and_manifest():
    reference = {"V0/a/node": "x", "V3/a/node": "y", "P/a/node": "z", "V0/b/node": "w"}
    digests = {"V0/a/node": {"manifest": "x", "file": "x"},
               "V3/a/node": {"manifest": "y", "file": "other"},     # damaged copy
               "P/a/node": {"manifest": "q", "file": "q"}}          # another build
    failures = crosscheck.check_graphs(reference, digests)
    assert len(failures) == 3
    assert any("damaged" in f for f in failures) and any("V0/b/node" in f for f in failures)
    assert crosscheck.check_graphs({"V0/a/node": "x"}, digests) == []


def _fingerprint(gradients, logits=((0.1, -0.2),), **extra):
    doc = {"level": "node", "graph": "g", "ntypes": ["A"], "etypes": [["A", "next", "A"]],
           "parameters": {"w": [2, 2], "u": [2]}, "files": 3, "train_files": 2, "node_order": "o",
           "logits": [list(r) for r in logits], "gradients": gradients}
    doc.update(extra)
    return doc


def test_fingerprint_comparison_counts_a_missing_gradient_as_zero():
    ref = _fingerprint({"w": [1.0, 2.0, 0.5]})
    same = _fingerprint({"w": [1.0, 2.0 + 1e-7, 0.5], "u": [0.0, 0.0, 0.0]})
    assert crosscheck.compare(ref, same, 1e-4)["passed"]
    off = _fingerprint({"w": [1.0, 2.0, 0.5], "u": [0.3, 0.3, 0.1]})       # u really moves
    assert not crosscheck.compare(ref, off, 1e-4)["passed"]
    assert not crosscheck.compare(ref, _fingerprint({"w": [1.0, 2.0, 0.5]}, logits=((0.1, -0.1),)),
                                  1e-4)["passed"]
    other_graph = _fingerprint({"w": [1.0, 2.0, 0.5]}, graph="h")
    assert "graphs differ" in crosscheck.compare(ref, other_graph, 1e-4)["structure"]
    other_types = _fingerprint({"w": [1.0, 2.0, 0.5]}, ntypes=["B"])
    assert not crosscheck.compare(ref, other_types, 1e-4)["passed"]


def test_fingerprint_files_are_byte_stable(tmp_path):
    doc = _fingerprint({"w": [1.0, 2.0, 0.5]})
    crosscheck.write(tmp_path / "a.json.gz", doc)
    crosscheck.write(tmp_path / "b.json.gz", doc)
    assert (tmp_path / "a.json.gz").read_bytes() == (tmp_path / "b.json.gz").read_bytes()
    assert crosscheck.read(tmp_path / "a.json.gz") == json.loads(json.dumps(doc))


def test_deterministic_parameters_depend_only_on_names():
    torch = pytest.importorskip("torch")
    first, second = torch.nn.Linear(4, 3), torch.nn.Linear(4, 3)
    torch.nn.init.normal_(second.weight)
    crosscheck.deterministic_parameters(first)
    crosscheck.deterministic_parameters(second)
    assert torch.equal(first.weight, second.weight) and torch.equal(first.bias, second.bias)


def _run_with_results(tmp_path, results):
    cfg = training.run_config("node", split="fixed")
    root = tmp_path / "run"
    path = root / str(training.REPORTS["node"]).format(category="reentrancy")
    path.parent.mkdir(parents=True)
    (root / "run.json").write_text(json.dumps({"id": "x", "config": cfg, "graphs": {}}))
    if results is not None:
        path.write_text(json.dumps(results))
    return cfg, root, path


def test_a_run_continues_only_on_the_stack_its_results_record(tmp_path, monkeypatch):
    stack = {"python": "3.12", "torch": "2.7.0", "dgl": "2.5", "device": "NVIDIA GeForce RTX 5080"}
    monkeypatch.setattr(training, "software_stack", lambda device: dict(stack))
    cfg, root, _ = _run_with_results(tmp_path, None)
    assert training.bind_stack(root, cfg, "reentrancy", "cuda:0") == stack     # no results yet
    cfg, root, _ = _run_with_results(tmp_path / "b", [{"repeat": 0, "stack": dict(stack)}])
    training.bind_stack(root, cfg, "reentrancy", "cuda:0")
    stack["dgl"] = "2.4"
    with pytest.raises(RuntimeError, match="separate work directory"):
        training.bind_stack(root, cfg, "reentrancy", "cuda:0")


def test_results_without_a_stack_are_refused_unless_adopted(tmp_path, monkeypatch):
    # a 3050 run from before results recorded their stack, copied to the 5080
    stack = {"python": "3.12", "torch": "2.7.0", "dgl": "2.5", "device": "NVIDIA GeForce RTX 5080"}
    monkeypatch.setattr(training, "software_stack", lambda device: dict(stack))
    legacy = [{"repeat": r, "split_sha256": "d"} for r in range(2)]
    cfg, root, path = _run_with_results(tmp_path, legacy)
    with pytest.raises(RuntimeError, match="record no software stack"):
        training.bind_stack(root, cfg, "reentrancy", "cuda:0")
    assert json.loads(path.read_text()) == legacy                               # left as it was
    training.bind_stack(root, cfg, "reentrancy", "cuda:0", adopt=True)          # on the machine that trained them
    assert all(r["stack"] == stack and r["stack_adopted"] for r in json.loads(path.read_text()))
    training.bind_stack(root, cfg, "reentrancy", "cuda:0")                      # now recorded


def test_pickled_graphs_keep_their_content(tmp_path):
    nx = pytest.importorskip("networkx")
    from mandohgt import graphs
    graph = nx.MultiDiGraph()
    graph.add_node(3, node_type="IF", source_file="a.sol", node_info_vulnerabilities=None)
    graph.add_node(7, node_type="EXPRESSION", source_file="a.sol", node_info_vulnerabilities=[{"lines": [2]}])
    graph.add_edge(3, 7, edge_type="if_true")
    path = tmp_path / "g.gpickle"
    path.write_bytes(pickle.dumps(graph, protocol=4))
    assert graphs.content_digest(pickle.loads(path.read_bytes())) == graphs.content_digest(graph)


def test_work_directory_links_survive_being_mounted_elsewhere(tmp_path):
    import shutil
    from mandohgt import graphs
    host = tmp_path / "host" / "repo"
    (host / "data" / "graphs").mkdir(parents=True)
    (host / "data" / "graphs" / "g.gpickle").write_text("graph")
    (host / "data" / "runs" / "r").mkdir(parents=True)
    graphs._relink(host / "data" / "runs" / "r" / "ge-sc-data", host / "data" / "graphs")
    graphs._relink(host / "data" / "runs" / "r" / "ge-sc-data", host / "data" / "graphs")   # unchanged
    mounted = tmp_path / "container" / "work" / "repo"
    shutil.copytree(host, mounted, symlinks=True)
    assert (mounted / "data" / "runs" / "r" / "ge-sc-data" / "g.gpickle").read_text() == "graph"


def test_a_missing_curated_set_stops_the_split_instead_of_flattening_it(tmp_path, monkeypatch):
    from mandohgt import sources, splits
    monkeypatch.setattr(sources, "checkout_dir", lambda *a, **k: tmp_path)
    monkeypatch.setattr(splits, "_CURATED", {})
    with pytest.raises(RuntimeError, match="mandohgt fetch"):
        splits.draw(["a.sol", "b.sol"], "A", "fixed", "node", "reentrancy")
