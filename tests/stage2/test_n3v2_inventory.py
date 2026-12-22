"""Regression checks for the inputs to N3 v2's offline teacher."""
import json

from semgraph.stage2.n3v2 import inventory, select, teacher
from tests.stage2.test_n3v2 import make_store


def _reader(store, records):
    requests, _, _ = inventory.build(store, records, "arithmetic")
    return next(r for r in requests if r["fi"] == 0)


def test_writer_names_do_not_reenter_normalized_prompts(tmp_path):
    records = make_store(tmp_path, ["toy.sol"], {"toy.sol": {"target": 0}}, seed=1)
    # The fixture uses source [start, length] spans. Stores use normalized [start, end].
    path = tmp_path / "nodes.json"
    nodes = json.loads(path.read_text())
    for node in nodes:
        node["span"][1] += node["span"][0]
    path.write_text(json.dumps(nodes))
    writer = records["toy.sol"]["facts"]["functions"][1]
    writer["full_name"] = "PrivateWriterName()"
    writer["swrites"]["2"] = [["K.bal", True]]
    first = _reader(tmp_path, records)
    assert len(first["related"]) == 2
    assert all(x["text"].strip() for x in first["related"])
    assert first["related"][0]["function"] == first["related"][1]["function"]
    assert "PrivateWriterName" not in teacher.prompt(first)[1]["content"]
    writer["full_name"] = "RenamedWriter()"
    second = _reader(tmp_path, records)
    assert teacher.prompt(first) == teacher.prompt(second)
    assert teacher.cache_key(first, "model", {}) == teacher.cache_key(second, "model", {})


def test_missing_optional_references_are_skipped(tmp_path):
    records = make_store(tmp_path, ["toy.sol"], {"toy.sol": {"target": 0}}, seed=1)
    path = tmp_path / "nodes.json"
    nodes = json.loads(path.read_text())
    for node in nodes:
        if node["ref"] in (["fn", 0], ["stmt", 1, 0], ["state", "K", "K.bal"]):
            node["ref"] = None
    path.write_text(json.dumps(nodes))
    reader = _reader(tmp_path, records)
    assert reader["header"] is None
    assert reader["related"] == reader["declarations"] == []


def test_stratified_random_preserves_seeded_allocation_with_leftover_budget():
    requests = [{"request": str(i), "file": i % 2, "chars": i + 10} for i in range(30)]
    rows = {i: {"family": str(i)} for i in range(2)}
    costs = {str(i): 1 + i % 4 for i in range(30)}
    chosen, spent = select.stratified_random(requests, costs, 23, rows, seed=123, exclude=["9"])
    assert chosen == ["0", "1", "11", "12", "16", "20", "21", "25", "28", "3", "4", "5", "8"]
    assert spent == 23
