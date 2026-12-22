"""N3 v2 teacher interface after select25 round 1: code view, closed answers, formats, probe (CPU)."""
import json
from contextlib import contextmanager

import pytest

from semgraph.stage2.n3v2 import inventory, probe, properties as P, teacher
from tests.stage2.test_n3v2 import FakeLLM, make_request, make_store, q, world


CODE = ("function f(uint a) public\n{\n    if (a > 0) {\n        b = a + 1;\n    }\n    for (;i < n;) {\n"
        "        c = 2;\n    }\n}\n")


def nested():
    def span(piece, start=0):
        s = CODE.index(piece, start)
        return [s, s + len(piece)]
    body = [CODE.index("{\n    if"), len(CODE) - 1]
    rows = [("BLOCK", body), ("IF", span("if (a > 0) {\n        b = a + 1;\n    }")), ("IF", span("a > 0")),
            ("EXPRESSION", span("b = a + 1;")), ("BEGIN_LOOP", span("for (;i < n;) {\n        c = 2;\n    }")),
            ("IF_LOOP", span("i < n")), ("EXPRESSION", span("c = 2;"))]
    nodes = [{"type": t, "unit": 0, "span": sp, "ref": ["stmt", 0, k]} for k, (t, sp) in enumerate(rows)]
    return nodes, [{"text": CODE}]


class Bits:
    def __init__(self, on):
        self.on = on

    def any(self, i, names):
        return any(n in self.on.get(i, ()) for n in names)


def test_code_is_shown_once_with_markers_on_single_statements():
    nodes, units = nested()
    stmts = list(range(len(nodes)))
    boxes = inventory.containers(nodes, stmts)
    assert boxes == {0, 1, 4}
    ids = {i: f"L{k}" for k, i in enumerate([i for i in stmts if i not in boxes], 1)}
    text = inventory.render(nodes, units, stmts, ids, boxes)
    assert text.count("b = a + 1;") == 1 and text.count("c = 2;") == 1
    assert "if (/*L1*/ a > 0) {" in text and "/*L2*/ b = a + 1;" in text
    assert "for (;/*L3*/ i < n;) {" in text and "/*L4*/ c = 2;" in text
    assert text.startswith("{") and text.endswith("}")
    # An anchored loop statement keeps its marker before the loop.
    ids2 = {**ids, 4: "L9"}
    assert "/*L9*/ for (" in inventory.render(nodes, units, stmts, ids2, boxes)
    # Without an enclosing statement every identified statement is a line of its own.
    flat = inventory.render(nodes, units, [3, 6], {3: "L1", 6: "L2"}, set())
    assert flat == "/*L1*/ b = a + 1;\n/*L2*/ c = 2;"


def test_enclosing_statements_are_not_objects_except_loops():
    nodes, _ = nested()
    stmts = list(range(len(nodes)))
    boxes = inventory.containers(nodes, stmts)
    bits = Bits({0: ("arith_add", "transfer"), 1: ("arith_add",), 3: ("arith_add",), 4: ("transfer",),
                 6: ("transfer",)})
    ar = P.statement_objects("arithmetic", nodes, bits, stmts, boxes)
    assert {i for _, i in ar} == {3}
    ds = P.statement_objects("denial_of_service", nodes, bits, stmts, boxes)
    assert ("ds_growth", 5) in ds and ("ds_revert", 6) in ds
    assert not any(i in (0, 1) for _, i in ds) and ("ds_revert", 4) not in ds


def test_inventory_canaries_sit_on_single_statements_and_include_positives(tmp_path):
    rows = {f"t{k}.sol": {"target": k % 2} for k in range(12)}
    records = make_store(tmp_path, sorted(rows), rows, seed=0)
    reqs, _, counts = inventory.build(tmp_path, records, "arithmetic")
    assert reqs and all(r["canary"] for r in reqs)
    assert 0 < counts["canary_positive"] < len(reqs)
    for r in reqs:
        ids = {s["id"] for s in r["statements"]}
        assert r["canary"]["anchor"] in ids and all(x["anchor"] in ids for x in r["questions"] if x["anchor"])
        assert r["source"].count("/*L") == len(r["statements"])
        assert all(x.get("signature") for x in r["related"])
        block = teacher.code_block(r)
        assert block.startswith("Code:\n/*H*/ function")


def test_formats_change_schema_parse_demo_and_cache_key():
    r = make_request([q(1, "ar_caller"), q(2, "ar_guard"), q(3, "ar_value", kind="func")])
    keys = {}
    for fmt in teacher.FORMATS:
        with teacher.using(fmt):
            s = teacher.schema(r)["properties"]["answers"]["items"]
            order = s["required"]
            assert order == (["q", "why", "a", "ids"] if fmt == "reason" else ["q", "a", "ids"])
            assert list(s["properties"]) == order
            assert s["properties"]["a"]["enum"] == (["yes", "no", "unknown"] if fmt == "abstain" else ["yes", "no"])
            messages = teacher.prompt(r)
            assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
            demo = json.loads(messages[2]["content"])["answers"]
            assert all(list(a) == order for a in demo)
            assert [a["a"] for a in demo] == ["yes", "no", "yes", "no"] and demo[2]["ids"] == ["H"]
            assert teacher.MAX_TOKENS == teacher.ANSWER_TOKENS[fmt] * 10
            keys[fmt] = teacher.cache_key(r, "m", {"max_tokens": 1})
    assert len(set(keys.values())) == 3 and teacher.FORMAT == "binary"
    text = json.dumps(teacher.prompt(r))
    for word in ("a.sol", "arithmetic", "vulnerab", "overflow", "DAppSCAN", "label", "unknown"):
        assert word not in text.lower()
    content = {"answers": [{"q": "Q1", "a": "yes", "ids": ["H"]},           # parameter source: accepted
                           {"q": "Q2", "a": "yes", "ids": ["L1"]},          # only its anchor: rejected
                           {"q": "Q3", "a": "no", "ids": []},               # no needs no citation
                           {"q": "Q4", "a": "yes", "ids": []}]}             # canary yes without citation
    stats = {}
    out = teacher.parse(r, {"content": json.dumps(content), "finish_reason": "stop"}, stats)
    assert [a["value"] for a in out["answers"]] == [1, None, 0]
    assert out["canary"]["value"] is None and stats["evidence"] == 2
    with pytest.raises(ValueError):
        teacher.configure("free")


def test_probe_sample_covers_every_property():
    reqs = []
    for k in range(60):
        props = ["ar_value"] if k % 10 else ["ar_guard", "ar_caller"]
        reqs.append({"request": f"r{k:02d}", "file": f"f{k % 6}", "chars": 100 + k,
                     "questions": [{"prop": p} for p in props]})
    rows = {f"f{k}": {"family": f"fam{k % 2}"} for k in range(6)}
    picked = probe.sample(reqs, rows, 20)
    assert len(picked) == 20 and len({r["request"] for r in picked}) == 20
    have = {p: sum(any(x["prop"] == p for x in r["questions"]) for r in picked) for p in ("ar_guard", "ar_value")}
    assert have["ar_guard"] == 6 and have["ar_value"] >= probe.PER_PROPERTY      # all 6 available guards
    assert probe.sample(reqs, rows, 20) == picked


def variant(bal, seconds, usable=0.9, share=0.4, failures=0):
    props = {p: {"asked": 20, "yes": 0, "no": 0, "unknown": 0, "evidence": 0, "other": 0, "usable_rate": usable,
                 "yes_share": share} for p in ("a", "b", "c", "d")}
    doc = {"requests": 100, "failures": failures, "canary": {"balanced_accuracy": bal, "positive": 50, "negative": 50,
                                                           "unknown_rate": 0.0},
           "properties": props, "seconds_per_request": seconds}
    doc["eligible"], doc["why_not"] = probe.eligible(doc)
    return doc


def test_probe_decision_rule():
    assert not variant(0.84, 1)["eligible"]
    assert not variant(0.95, 1, usable=0.5)["eligible"]
    assert not variant(0.95, 1, share=0.99)["eligible"]
    assert not variant(0.95, 1, failures=3)["eligible"]
    v = {"m/binary": variant(0.90, 3.0), "m/reason": variant(0.91, 6.0), "m/abstain": variant(0.70, 2.0)}
    assert probe.recommend(v) == "m/binary"                  # within the tie margin: the cheaper one
    v["m/reason"] = variant(0.97, 6.0)
    assert probe.recommend(v) == "m/reason"
    assert probe.recommend({"m/abstain": variant(0.5, 1)}) is None


def test_probe_end_to_end_with_a_fake_teacher(tmp_path):
    files = [f"p{k}.sol" for k in range(10)]
    rows = {f: {"target": k % 2, "family": f"fam{k % 3}"} for k, f in enumerate(files)}
    records = make_store(tmp_path / "store", files, rows, seed=0)
    reqs, _, _ = inventory.build(tmp_path / "store", records, "arithmetic")

    @contextmanager
    def opener(path, sha, picked):
        yield FakeLLM(), 1, teacher.parameters()

    doc = probe.run(tmp_path / "probe", {"arithmetic": (reqs, rows)}, [("x", "a" * 64)], ["binary", "reason"],
                    opener, lambda m: None, per_category=6)
    assert set(doc["variants"]) == {"a" * 16 + "/binary", "a" * 16 + "/reason"}
    assert doc["agreement"] and (tmp_path / "probe" / "report.md").exists()
    assert (tmp_path / "probe" / "examples.md").exists() and teacher.FORMAT == "binary"
    calls = FakeLLM.calls
    again = probe.run(tmp_path / "probe", {"arithmetic": (reqs, rows)}, [("x", "a" * 64)], ["binary", "reason"],
                      opener, lambda m: None, per_category=6)
    assert FakeLLM.calls == calls and again["variants"].keys() == doc["variants"].keys()   # cached


def test_step_probe_and_planned_format(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from semgraph.stage2.teacher import llm
    run, args = world(tmp_path, monkeypatch)

    class Fake(FakeLLM):
        def __init__(self, path, params, device=None):
            self.parameters, self.model = dict(params), SimpleNamespace(close=lambda: None, reset=lambda: None)

    monkeypatch.setattr(llm, "LlamaBackend", Fake)
    monkeypatch.setattr(run, "teacher_model", lambda a: ("model.gguf", "b" * 64))
    args.probe_formats, args.probe_gguf, args.probe_sha256, args.probe_per_category = "binary,abstain", None, None, 5
    run.step_probe(args)
    doc = json.loads((args.root / "probe" / "report.json").read_text())
    assert set(doc["variants"]) == {"b" * 16 + "/binary", "b" * 16 + "/abstain"}
    assert doc["requests"] == 5 * len(P.CATEGORIES) and not (args.root / "plan.json").exists()
    # The study records its format; a different format is refused on the next step.
    run.step_inventory(args)
    assert json.loads((args.root / "plan.json").read_text())["teacher_format"] == "binary"
    with teacher.using("reason"):
        with pytest.raises(ValueError, match="TEACHER_FORMAT"):
            run.check_plan(args)
    run.check_plan(args)


def _answer(r, answers, **updates):
    items = [dict(q=q0["q"], a=a, ids=ids) for q0, (a, ids) in zip(teacher.questions(r), answers, strict=True)]
    return dict({"finish_reason": "stop", "content": json.dumps({"answers": items})}, **updates)


@pytest.mark.parametrize("prop", ["ds_growth", "fr_order"])
def test_writer_question_needs_visible_writer_for_either_label(prop):
    r = make_request([q(1, prop)], related=False)
    assert inventory.supported_questions([(prop, 0), ("ds_revert", 1)], []) == [("ds_revert", 1)]
    for a, ids in [("yes", ["L2"]), ("no", [])]:
        v = teacher.parse(r, _answer(r, [(a, ids), ("no", [])]))["answers"][0]
        assert v["value"] is None and v["reason"] == "context"
    r = make_request([q(1, prop)])
    for ids, expected in [(["L2"], None), (["H"], None), (["X1"], 1)]:
        v = teacher.parse(r, _answer(r, [("yes", ids), ("no", [])]))["answers"][0]
        assert v["value"] == expected


def test_inventory_keeps_only_complete_views_and_counts_omissions(tmp_path, monkeypatch):
    records = make_store(tmp_path, ["toy.sol"], {"toy.sol": {"target": 0}}, seed=1)
    for f in records["toy.sol"]["facts"]["functions"]:
        f["swrites"] = {}
    reqs, static, counts = inventory.build(tmp_path, records, "denial_of_service")
    assert reqs and counts["missing_writer_questions"] == 2
    assert {x["prop"] for r in reqs for x in r["questions"]} == {"ds_block", "ds_revert"}
    limit = max(len(teacher.code_block(r)) for r in reqs)
    monkeypatch.setattr(inventory, "MAX_CHARS", limit)
    records["toy.sol"]["facts"]["functions"][1]["swrites"] = {"0": [["K.bal", True]]}
    reqs, _, _ = inventory.build(tmp_path, records, "denial_of_service")
    assert len(reqs) == 2 and all(len(teacher.code_block(r)) <= limit and not r["related"] for r in reqs)
    monkeypatch.setattr(inventory, "MAX_CHARS", 1)
    reqs, again, counts = inventory.build(tmp_path, records, "denial_of_service")
    assert not reqs and counts["oversize_functions"] == 2 and again == static and static


def test_contract_header_does_not_become_a_function(tmp_path):
    records = make_store(tmp_path, ["toy.sol"], {"toy.sol": {"target": 0}}, seed=1)
    path = tmp_path / "units.jsonl"
    path.write_text(path.read_text().replace("function f()", "contract C  "))
    reqs, static, counts = inventory.build(tmp_path, records, "arithmetic")
    assert counts["non_function_headers"] == 1 and static
    assert [r["fi"] for r in reqs] == [1] and not reqs[0]["related"]


def test_inline_evidence_is_specific_to_the_question():
    r = make_request([q(1, "ar_guard"), q(2, "ar_caller")])
    response = _answer(r, [("yes", ["L1"]), ("yes", ["L1"]), ("yes", ["L2"])])
    for text, expected in [("a = b + c", [None, None]), ("require(a + b > b)", [1, None]),
                           ("x = a + msg.value", [None, 1])]:
        r["statements"][0]["text"] = text
        out = teacher.parse(r, response)
        assert [x["value"] for x in out["answers"]] == expected
        assert out["canary"]["value"] is None
    out = teacher.parse(r, _answer(r, [("yes", ["H"]), ("yes", ["H"]), ("yes", ["L1"])]))
    assert [x["value"] for x in out["answers"]] == [None, 1] and out["canary"]["value"] == 1


def test_probe_rejects_duplicate_ids_invalid_fields_and_one_sided_canaries():
    r = make_request([q(1, "ar_caller")])
    v = _answer(r, [("yes", ["H"]), ("yes", ["L1"])])
    w = _answer(r, [("no", []), ("yes", ["L1"])])
    bad = dict(v, content=v["content"].replace("Q2", "Q1"))
    assert teacher.parse(r, bad)["answers"][0]["value"] is None
    invalid = dict(v, content=v["content"].replace('"H"', '"X99"'))
    assert teacher.parse(r, invalid)["answers"][0]["reason"] == "invalid"
    res = [v, w] * 6
    doc = probe.evaluate([r]*12, [teacher.parse(r, x) for x in res], res)
    assert doc["canary"]["balanced_accuracy"] is None and not doc["eligible"]
    doc = probe.evaluate([r, r], [teacher.parse(r, x) for x in (bad, invalid)], [bad, invalid])
    assert doc["failures"] == 2
    with teacher.using("reason"):
        assert teacher.parse(r, v)["answers"][0]["reason"] == "invalid"
    with teacher.using("abstain"):
        unknown = _answer(r, [("unknown", ["L1"]), ("no", [])])
        assert teacher.parse(r, unknown)["answers"][0]["reason"] == "unknown"


def test_category_with_only_one_answer_class_cannot_hide_behind_pooled_success():
    v = variant(0.91, 1.5)
    v["properties"]["fr_order"] = dict(v["properties"]["a"], yes=0, no=20, yes_share=0.0)
    ok, reasons = probe.eligible(v)
    assert not ok and any("front_running" in why for why in reasons)


def test_prepare_and_bench_block_ineligible_mismatched_or_stale_probe(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch, approved=True)
    path = args.root / "probe" / "report.json"
    doc = run.read(path)
    calls = FakeLLM.calls
    path.unlink()
    with pytest.raises(ValueError, match="run probe"):
        run.step_inventory(args, preparing=True)
    run.write(path, dict(doc, recommendation=None))
    with pytest.raises(ValueError, match="no eligible"):
        run.main(["prepare", "--work-contract", str(args.work_contract), "--root", str(args.root), "--device", "cpu"])
    assert not (args.root / "plan.json").exists()
    run.step_inventory(args)
    with pytest.raises(ValueError, match="no eligible"):
        run.step_bench(args)
    run.write(path, dict(doc, identity="stale"))
    with pytest.raises(ValueError, match="inputs or code"):
        run.step_bench(args)
    run.write(path, doc)
    with teacher.using("reason"), pytest.raises(ValueError, match="TEACHER_FORMAT"):
        run.verified_probe(args, run.inputs(args))
    monkeypatch.setattr(run, "teacher_model", lambda a: ("another.gguf", "e" * 64))
    with pytest.raises(ValueError, match="TEACHER_GGUF"):
        run.step_bench(args)
    assert FakeLLM.calls == calls and not (args.root / "bench.json").exists()
    monkeypatch.setattr(run, "teacher_model", lambda a: ("synthetic.gguf", "f" * 64))
    run.step_bench(args)
    calls = FakeLLM.calls
    run.write(path, dict(doc, recommendation=None))
    with pytest.raises(ValueError, match="probe report changed"):
        run.step_round1(args)
    assert FakeLLM.calls == calls


def test_probe_uses_tuned_replicas_on_fit_folds_and_keeps_formats_separate(tmp_path, monkeypatch):
    from semgraph.stage2 import device
    run, args = world(tmp_path, monkeypatch)
    args.teacher_width, args.probe_formats, args.probe_per_category = "auto", "binary,reason,abstain", 6
    args.probe_gguf, args.probe_sha256 = None, None
    monkeypatch.setattr(device, "resolve", lambda dev: "cuda:0")
    seen = []

    def plan(path, sha, dev, folder, width, picked):
        assert folder == args.root / "probe" and width == "auto"
        assert len(picked) == 18
        for r in picked:
            assert r["file"] in run.partition(r["category"])[0]
        return dict(teacher.parameters(), n_threads=2, n_batch=256), 6

    class Replicas:
        def __init__(self, path, dev, params, width):
            assert width == 6
            self.width, self.parameters = width, params

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def run(self, jobs, tokens):
            seen.append(tokens)
            for key, (messages, schema) in jobs.items():
                yield key, FakeLLM().generate(messages, schema)

    monkeypatch.setattr(run.teacher_tune, "plan", plan)
    monkeypatch.setattr(run.teacher_tune, "Replicas", Replicas)
    run.step_probe(args)
    assert seen == [240, 560, 240]
    doc = run.read(args.root / "probe" / "report.json")
    for name, v in doc["variants"].items():
        assert v["width"] == 6 and v["parameters"]["n_threads"] == 2
        assert v["parameters"]["max_tokens"] == (560 if name.endswith("/reason") else 240)
    assert not any((args.root / p).exists() for p in ("cache", "profiles", "ledger.jsonl", "plan.json"))


def test_real_probe_report_can_unlock_synthetic_study(tmp_path, monkeypatch):
    """Exercise the persisted decision with a deterministic test double for generation."""
    run, args = world(tmp_path, monkeypatch)
    args.probe_formats, args.probe_per_category = "binary", 36
    args.probe_gguf, args.probe_sha256 = None, None
    responses = {}

    def plan(path, sha, dev, folder, width, picked):
        for r in picked:
            c = r["canary"]
            ids = {"ar_caller": "H", "ar_guard": "L2", "ds_growth": "X1", "fr_order": "X1"}
            answers = [("yes", [ids.get(x["prop"], "L1")]) if c["value"] else ("no", [])
                       for x in r["questions"]]
            answers.append(("yes", [c["anchor"]]) if c["value"] else ("no", []))
            responses[teacher.prompt(r)[-1]["content"]] = _answer(r, answers, seconds=1.0)
        return teacher.parameters(), 1

    class Synthetic:
        def __init__(self, path, params, device=None):
            self.parameters = dict(params)
            self.model = self

        def reset(self):
            pass

        def close(self):
            pass

        def generate(self, messages, schema):
            return responses[messages[-1]["content"]]

    from semgraph.stage2.teacher import llm
    monkeypatch.setattr(run.teacher_tune, "plan", plan)
    monkeypatch.setattr(llm, "LlamaBackend", Synthetic)
    run.step_probe(args)
    path = args.root / "probe" / "report.json"
    assert run.read(path)["recommendation"] == "f" * 16 + "/binary"
    run.step_inventory(args, preparing=True)
    run.step_bench(args)
    assert run.selection_bench(args)["probe_sha256"] == run.sha_file(path)
    with pytest.raises(ValueError, match="already has a benchmark"):
        run.step_probe(args)
