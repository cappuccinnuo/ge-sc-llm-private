"""The teacher layer: schema validation, LLM parsing and caching (fake backend), targets
(visibility, one answer per node and field, shuffles), teacher arms end to end with the
deployment check, the audits, and candidates and rules on a real V2s graph."""
import csv
import json

import pytest

from semgraph.stage2.teacher import audit, llm, schema
from semgraph.stage2.teacher import targets as T

np = pytest.importorskip("numpy")


def request(file="p1.sol", nodes=(0, 1, 2, 3)):
    return {"request": "r1", "file": file, "fi": 0, "contract": "C1", "function": "f()", "header": "function F1()",
            "header_original": "function pay()",
            "statements": [{"id": f"L{k + 1}", "node": n, "text": f"stmt {k}", "original": f"orig {k}"}
                           for k, n in enumerate(nodes)],
            "related": [], "declarations": [],
            "uses": [{"anchor": "L2", "anchor_node": nodes[1], "kind": "state", "operand": "S1",
                      "operand_original": "rate", "variable": "C.rate", "definitions": []},
                     {"anchor": "L3", "anchor_node": nodes[2], "kind": "param", "operand": "V1",
                      "operand_original": "amount", "variable": "amount#0", "definitions": []}]}


def answer(anchor="L2", operand="S1", role="scale_factor", evidence=("L2", "L3")):
    return {"anchor": anchor, "operand": operand,
            "fields": {"role": {"value": role, "evidence": list(evidence)},
                       "purpose": {"value": "proportional_adjustment", "evidence": ["L2"]},
                       "effect": {"value": ["changes_stored_value"], "evidence": ["L2"]}}}


def test_schema_vocabulary_and_validation():
    assert schema.check_vocabulary()
    cands, ids = {("L2", "S1")}, {"L1", "L2", "L3"}
    clean, reasons = schema.validate(answer(), cands, ids)
    assert clean["fields"]["role"]["value"] == "scale_factor" and not reasons
    bad = answer(evidence=("L9",))
    clean, reasons = schema.validate(bad, cands, ids)
    assert "role:invalid_evidence" in reasons and "role" not in clean["fields"]
    assert schema.validate(answer(anchor="L3"), cands, ids)[0] is None
    wrong = answer(role="overflowing")
    assert "role:invalid_value" in schema.validate(wrong, cands, ids)[1]
    rs = schema.response_schema(["L2"], ["S1"], ["L1", "L2"])
    assert rs["properties"]["records"]["items"]["properties"]["anchor"]["enum"] == ["L2"]


class FakeBackend:
    parameters = llm.PARAMETERS

    def __init__(self, content):
        self.content, self.calls = content, 0

    def generate(self, messages, response_schema):
        self.calls += 1
        assert "Do not judge" in messages[0]["content"]
        return {"content": json.dumps(self.content), "finish_reason": "stop",
                "usage": {"completion_tokens": 10, "prompt_tokens": 100}, "seconds": 1.5}


def test_generate_parses_validates_and_caches(tmp_path):
    req = request()
    backend = FakeBackend({"records": [answer(), answer(anchor="L3", operand="V1", role="amount",
                                                         evidence=("L3", "Q1"))]})
    out, stats = llm.generate([req], backend, "sha", tmp_path, log=lambda *a: None)
    assert [r["abstained"] for r in out] == [False, False]
    second = out[1]["record"]["fields"]
    assert "role" not in second and "role:invalid_evidence" in out[1]["reasons"]
    again, stats2 = llm.generate([req], backend, "sha", tmp_path, log=lambda *a: None)
    assert backend.calls == 1 and stats2["cached"] == 1 and again == out
    original = llm.prompt(req, "original")[1]["content"]
    assert "reads rate" in original and "pay" in original and "S1" not in original


def test_parse_marks_missing_uses_as_abstained():
    out = llm.parse(request(), {"content": json.dumps({"records": [answer()]}), "finish_reason": "stop"},
                    "normalized", {"context_overflow": 0, "truncated": 0, "unparsable": 0})
    assert [r["abstained"] for r in out] == [False, True]
    out = llm.parse(request(), {"content": "not json", "finish_reason": "length"}, "normalized",
                    {"context_overflow": 0, "truncated": 0, "unparsable": 0})
    assert all(r["abstained"] for r in out)


def test_visibility_classes():
    adj = [{1}, {0, 2}, {1, 3}, {2}, set()]
    nodes = [{"unit": 0}, {"unit": 0}, {"unit": 0}, {"unit": 0}, {"unit": 1}]
    assert T.visibility(0, [1, 2], adj, nodes, set()) == "graph"
    assert T.visibility(0, [3], adj, nodes, {0}) == "n2"
    assert T.visibility(0, [3], adj, nodes, set()) == "unavailable"
    assert T.visibility(0, [4], adj, nodes, {0, 1}) == "unavailable"


def test_wilson_interval():
    low, high = audit.wilson(70, 100)
    assert low == pytest.approx(0.604, abs=1e-3) and high == pytest.approx(0.781, abs=1e-3)
    low, high = audit.wilson(9, 100)
    assert low == pytest.approx(0.048, abs=1e-3) and high == pytest.approx(0.162, abs=1e-3)


# --------------------------------------------------------------------------- synthetic end to end

@pytest.fixture(scope="module")
def teacher_work(tmp_path_factory):
    pytest.importorskip("torch")
    pytest.importorskip("dgl")
    from semgraph.stage2 import data as D
    from semgraph.stage2 import features
    from semgraph.stage2.teacher import candidates as C
    from tests.stage2 import synthetic
    work = tmp_path_factory.mktemp("teacher")
    rows = synthetic.rows()
    store = synthetic.store(features.store_dir(work, "V2s", "synthetic", "contract"), sorted(rows), rows, seed=2)
    data = D.CategoryData(store, "synthetic", "contract", rows)
    folder = C.teacher_dir(work, "V2s", "synthetic")
    folder.mkdir(parents=True)
    requests, rule, llm_rows = [], [], []
    for k, f in enumerate(data.files):
        idx = data.by_file[f][:4]                       # a chain: next edges link consecutive nodes
        req = request(f, idx)
        req["request"] = f
        requests.append(req)
        positive = rows[f]["target"]
        llm_rows.append({"request": f, "producer": "llm", "use": ["L2", "S1"], "reasons": [], "abstained": False,
                         "record": schema.validate(answer(role=("running_total", "amount")[k % 2] if positive
                                                          else "bound"),
                                                   {("L2", "S1")}, {"L1", "L2", "L3"})[0]})
        rule_answer = answer(role="bound")
        rule_answer["fields"]["purpose"] = {"value": "unknown", "evidence": []}
        rule.append({"request": f, "producer": "rule", "use": ["L2", "S1"], "reasons": [], "abstained": False,
                     "record": schema.validate(rule_answer, {("L2", "S1")}, {"L1", "L2", "L3"})[0]})
        far = answer(anchor="L3", operand="V1", role="amount", evidence=("L3", "L1"))
        llm_rows.append({"request": f, "producer": "llm", "use": ["L3", "V1"], "reasons": [], "abstained": False,
                         "record": schema.validate(far, {("L3", "V1")}, {"L1", "L2", "L3"})[0]})
    with open(folder / "requests.jsonl", "w") as stream:
        for r in requests:
            stream.write(json.dumps(r) + "\n")
    T.write_records(folder, "rule", rule)
    T.write_records(folder, "llm", llm_rows)
    vectors = np.random.default_rng(0).normal(size=(len(requests), 8)).astype(np.float16)
    np.save(folder / "ctx.npy", vectors)
    (folder / "ctx_index.json").write_text(json.dumps({"nodes": [r["statements"][1]["node"] for r in requests]}))
    return work, rows, data, folder


def test_targets_sets_and_audit(teacher_work):
    work, rows, data, folder = teacher_work
    a = T.build(work, "V2s", "synthetic", rows)
    assert a["llm"]["role:graph"] > 0 and a["llm_only_fields"] > 0
    doc = json.loads((folder / "targets.json").read_text())
    sets = doc["sets"]
    llm_nodes = {(e["node"], e["field"]) for e in sets["llm"]}
    assert {(e["node"], e["field"]) for e in sets["llm_shuffled"]} == llm_nodes
    assert a["shuffle"]["llm"]["changed"] > 0
    rule_keys = {(e["node"], e["field"]) for e in sets["rule"]}
    assert all((e["node"], e["field"]) not in rule_keys for e in sets["coverage"][len(sets["rule"]):])
    assert a["intersection"]["fields"] == len(sets["rule_intersection"]) == len(sets["llm_intersection"])


@pytest.mark.parametrize("arm", ["E-LLM", "E-ctx", "E-cov"])
def test_teacher_arm_trains_and_passes_the_deployment_check(teacher_work, arm, monkeypatch):
    from semgraph.stage2 import train
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    monkeypatch.setattr(train, "EPOCHS", 2)
    spec = train.arm_spec(arm)
    loader = T.loader(spec, data, work, 0.5, "cpu")
    folds = synthetic.folds(data.files)
    targets = loader.for_files(folds[0][0])
    assert targets.audit["entries"] > 0
    logits, file_logit, audit_ = train.fit_and_predict(data, spec, folds[0][0], folds[0][1], 1, 8, "cpu", targets)
    assert audit_["deployment_check"]["node_max_abs_change"] == 0.0 and audit_["aux"]["entries"] > 0
    assert loader.describe()["set"] == T.ARM_SETS[arm]


def test_audit_sample_score_and_probes(teacher_work):
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    files = set(data.files)
    info = audit.sample(folder, rows, files, n=12)
    assert info["items"] == 12
    with open(folder / "audit-sample.csv", newline="") as stream:
        items = list(csv.DictReader(stream))
    for item in items:
        item["verdict"] = "supported" if int(item["item"]) % 3 else "contradicted"
    with open(folder / "audit-sample.csv", "w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)
    scored = audit.score(folder)
    assert sum(v["reviewed_fields"] for v in scored.values()) > 0
    pr = audit.probes(folder, rows, synthetic.folds(sorted(rows)))
    assert pr["tag_only_file_auc"] > 0.9            # the synthetic teacher leaks the label: the probe sees it


# --------------------------------------------------------------------------- real graph

def test_candidates_and_rules_on_a_v2s_graph(tmp_path):
    from tests.stage2.test_features import FIXTURES, SEMGRAPH_FIXTURES, _graph_and_record

    from semgraph.stage2 import features
    from semgraph.stage2.teacher import candidates as C
    from semgraph.stage2.teacher import rules
    graph, records = _graph_and_record(tmp_path)
    store = tmp_path / "store"
    features.build_store(graph, records, SEMGRAPH_FIXTURES, store, "reentrancy", "contract", "V2s")
    doc = C.build(store, records, SEMGRAPH_FIXTURES, tmp_path / "teacher")
    assert doc["requests"] > 0 and doc["uses"] > 0
    requests = C.read(tmp_path / "teacher")
    manifest, nodes, arrays = features.load_store(store)
    out = rules.produce(requests, nodes, arrays["n1"], manifest["n1_bits"], records)
    assert len(out) == doc["uses"]
    valid = [r for r in out if r["record"] is not None]
    assert valid and all(not r["reasons"] for r in valid)
    roles = {r["record"]["fields"]["role"]["value"] for r in valid}
    assert roles - {schema.UNKNOWN}
    # every request's IDs resolve to store nodes
    for req in requests:
        assert all(n is not None for n in C.evidence_nodes(req).values())
    assert FIXTURES.exists()


@pytest.mark.parametrize("arm", ["E-shuf", "E-cov-shuf"])
def test_shuffled_targets_stay_inside_the_training_partition(teacher_work, arm):
    """E-shuf and E-cov-shuf permute per fold among training files' targets only."""
    from semgraph.stage2 import train
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    sets = json.loads((folder / "targets.json").read_text())["sets"]
    folds = synthetic.folds(data.files)
    train_files = set(folds[0][0])
    loader = T.loader(train.arm_spec(arm), data, work, 0.5, "cpu")
    targets = loader.for_files(folds[0][0])
    base = sets["llm"] if arm == "E-shuf" else sets["rule"] + sets["llm_supplement"]
    inside = [e for e in base if data.nodes[e["node"]]["file"] in train_files]
    assert sorted((e["node"], e["field"]) for e in targets.entries) == sorted((e["node"], e["field"]) for e in inside)
    # the multiset of values per field is the training partition's own
    for field in ("role", "purpose"):
        got = sorted(json.dumps(e["target"]) for e in targets.entries if e["field"] == field)
        want = sorted(json.dumps(e["target"]) for e in inside if e["field"] == field)
        assert got == want, field
    assert targets.audit["shuffle"]["entries"] > 0


def test_ctx_targets_report_retained_variance(teacher_work):
    from semgraph.stage2 import train
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    loader = T.loader(train.arm_spec("E-ctx"), data, work, 0.5, "cpu")
    audit = loader.for_files(synthetic.folds(data.files)[0][0]).audit["ctx"]
    assert 0 < audit["retained_variance"] <= 1 + 1e-9 and audit["components"] <= T.CTX_DIM
