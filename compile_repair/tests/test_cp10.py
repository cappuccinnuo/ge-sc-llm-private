"""CP10: evaluation tables, the evaluation runner and the ablation switches (PROMPTS 3.9)."""
import hashlib
import http.server
import io
import json
import threading

import pytest

from compile_repair.agents.llm import Budget, EmbeddingClient, Pricing, ScriptedClient
from compile_repair.agents.prompt import analysis_prompt, build_view
from compile_repair.agents.stage1 import Stage1
from compile_repair.agents.stage2 import AgentChain, Reviewer, Stage2, agents_from_config, normalized_key
from compile_repair.cli import main
from compile_repair.core.model import CompilationUnit, SourceFile
from compile_repair.core.store import ArtifactStore
from compile_repair.evaluation.report import (ablation_table, contribution, contribution_table, corpus_table,
    evaluation_row)
from compile_repair.pipeline import repair_unit
from compile_repair.rag.knowledge import Entry, KnowledgeBase
from compile_repair.rag.retrieve import Query, retrieve
from compile_repair.tests.test_cp8 import BOOL, GOOD, STALE
from compile_repair.tests.test_cp9 import _chain, _fixed, _run
from compile_repair.tests.test_production import production_required, trusted_compilers


# ---- CP9 fixes found by the CP10 check ----------------------------------------------------

def test_votes_ignore_layout_and_comments():
    a = {"A.sol": b"contract A { function f() public { x = 1; } }\n"}
    b = {"A.sol": b"contract A {\n  function f() public {   x = 1; // set\n  }\n}\n"}
    c = {"A.sol": b'contract A { function f() public { x = 2; } }\n'}
    assert normalized_key(a) == normalized_key(b) != normalized_key(c)
    assert normalized_key({"A.sol": b'string s = "a  b";'}) != normalized_key({"A.sol": b'string s = "a b";'})


def test_layout_variants_of_one_patch_vote_together(tmp_path):
    spaced = GOOD.replace("if (x != 0) { return 1; }", "if (x != 0)   {  return 1;  }")
    short = GOOD.replace("x != 0", "x > 0")
    chain, _, _ = _chain(_fixed(STALE), [("A", _fixed(GOOD)), ("B", _fixed(short)), ("C", _fixed(spaced))])
    record, steps, _ = _run(tmp_path, chain)
    assert [s["votes"] for s in steps if s.get("operation") == "agent_round" and s["stage"] == 2][0] == [2, 1]
    assert b"x != 0" in b"".join(c.new for p in record.provenance.values() for c in p.changes)


def test_analysis_reads_every_rejected_attempt():
    view = build_view({"A.sol": BOOL}, "A.sol")
    attempts = [dict(reason="r%d" % i, patch="p%d" % i, errors=["e"]) for i in range(12)]
    prompt = analysis_prompt(view, {}, "0.5.17", 5, attempts)
    assert all("Attempt %d (r%d)" % (i + 1, i) in prompt for i in range(12))
    long = [dict(reason="r", patch="x" * 1200, errors=[]) for _ in range(40)]
    assert "earlier attempts omitted for length" in analysis_prompt(view, {}, "0.5.17", 5, long)


# ---- ablation switches ---------------------------------------------------------------------

def _single(tmp_path, agent, raw=BOOL):
    production_required()
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "A.sol"
    path.write_bytes(raw)
    unit = CompilationUnit("u", (SourceFile(str(path), hashlib.sha256(raw).hexdigest(), raw),))
    store = ArtifactStore(tmp_path / "run")
    record = repair_unit(unit, {"0.5.17": trusted_compilers()["0.5.17"]}, store, io.StringIO(), agent=agent)
    return record, json.loads((store.path / "units/u/repair_steps.json").read_text())


KB = KnowledgeBase([Entry("K1", "K1:conv", "Types > Implicit Conversions", "uint256 is not implicitly convertible to bool",
                          ("term:bool",), ("0.5.17",), payload=dict(path="types.rst", titles=["Types"])),
                    Entry("K3", "K3:x", "stage1 repair", "TypeError: Type uint256 is not implicitly convertible",
                          ("category:type_error_other",), group="other",
                          payload=dict(unit_id="y", version="0.5.17", errors=[["t", "e"]],
                                       changes=[dict(step="stage1", old="if (a)", new="if (a != 0)")]))], vocabulary=())


@pytest.mark.parametrize("sources,shown,hidden", [
    (("K1", "K2", "K3"), ["Implicit Conversions", "if (a != 0)"], []),
    (("K1",), ["Implicit Conversions"], ["if (a != 0)"]),
    ((), [], ["Reference knowledge", "Implicit Conversions"]),
])
def test_knowledge_sources_can_be_dropped(tmp_path, sources, shown, hidden):
    client = ScriptedClient(_fixed(GOOD))
    record, _ = _single(tmp_path, Stage1(client, KB, sources=sources))
    assert record.status == "success"
    assert all(s in client.prompts[0] for s in shown) and not any(h in client.prompts[0] for h in hidden)


def test_comments_visible_ablation(tmp_path):
    hidden, visible = ScriptedClient(_fixed(GOOD)), ScriptedClient(_fixed(GOOD))
    _single(tmp_path / "a", Stage1(hidden))
    _single(tmp_path / "b", Stage1(visible, show_comments=True))
    assert "owner check" not in hidden.prompts[0] and "owner check" in visible.prompts[0]
    assert "A.sol" not in visible.prompts[0]  # file names stay anonymized


@pytest.mark.parametrize("verdict,success", [("KEEP", True), ("REJECT: changes logic", False)])
def test_review_agent_can_veto_a_compiling_candidate(tmp_path, verdict, success):
    budget, records = Budget(100, 10 ** 9, 1.0), []
    stage1 = Stage1(ScriptedClient(_fixed(GOOD), budget=budget, records=records), candidates=1, rounds=1)
    reviewer = Reviewer(ScriptedClient(_fixed(verdict), budget=budget, records=records, model="reviewer"))
    record, steps = _single(tmp_path, AgentChain(stage1, None, reviewer=reviewer))
    assert (record.status == "success") is success
    trial = [s for s in steps if "agent" in s][0]
    assert trial["review"] == verdict.upper()[:20] and trial["accepted"] is success
    assert [r["purpose"] for r in records] == ["stage1_repair", "review"]


def test_embedding_retrieval_ranks_by_similarity_and_is_metered(tmp_path):
    entries = [Entry("K1", "K1:%s" % name, name, text, (), ("0.5.17",), payload=dict(path="x.rst", titles=[name]))
               for name, text in (("alpha", "apples"), ("beta", "bananas"), ("gamma", "cherries"))]
    kb = KnowledgeBase(entries, vocabulary=())
    vectors = {"apples": [1, 0, 0], "bananas": [0, 1, 0], "cherries": [0, 0, 1]}
    def vector(text):
        return next((v for word, v in vectors.items() if word in text), [0.3, 0.9, 0.1])
    budget = Budget(100, 10 ** 6, 1.0)
    embed = EmbeddingClient("emb", "scripted", budget, Pricing(10.0, 0.0), vectors=vector, cache_dir=tmp_path)
    hits = retrieve(kb, Query(errors=("a query naming no fruit",), version="0.5.17"), 2, ("K1",), embed=embed)["K1"]
    assert [h.entry_id for h in hits] == ["K1:beta", "K1:alpha"] and {h.match for h in hits} == {"embedding"}
    assert budget.calls == 2 and budget.cost_usd > 0  # entries once, then the query
    plain = retrieve(kb, Query(errors=("bananas",), version="0.5.17"), 2, ("K1",))["K1"]
    assert {h.match for h in plain} == {"bm25"}


def test_config_accepts_every_ablation_switch(tmp_path):
    config = dict(budget=dict(max_calls=1, max_tokens=1, max_cost_usd=0.0),
                  models=dict(m=dict(model="m", api="openai", key_env="K", pricing=dict(input_per_million=0, output_per_million=0))),
                  stage1=dict(model="m", sources=["K1"]), stage2=dict(analyst="m", proposers=["m"], sources=[], exchange=False),
                  reviewer="m", view=dict(comments=True),
                  embedding=dict(model="e", api="openai", key_env="K", pricing=dict(input_per_million=0.02)))
    path = tmp_path / "c.json"
    path.write_text(json.dumps(config))
    chain = agents_from_config(path)
    assert chain.stage1.sources == ("K1",) and chain.stage2.sources == () and chain.stage1.show_comments
    assert chain.reviewer is not None and chain.stage1.embed is chain.stage2.embed is not None
    assert chain.stage2.exchange is False and chain.description["reviewer"] == "m"
    path.write_text(json.dumps(dict(config, stage1=dict(model="m", sources=["K9"]))))
    with pytest.raises(ValueError):
        agents_from_config(path)


# ---- tables --------------------------------------------------------------------------------

def _record(status, steps=(), flags=(), level="none"):
    return dict(status=status, flags=list(flags), provenance={"A.sol": dict(level=level, changes=[
        dict(step=s) for s in steps])})


@pytest.mark.parametrize("record,kind", [
    (_record("success"), "environment"), (_record("success", ["stub", "structure"]), "deterministic"),
    (_record("success", ["stub", "stage1"]), "stage1"), (_record("success", ["stage1", "stage2"]), "stage2"),
    (_record("unrepaired", ["stub"]), None)])
def test_contribution_is_the_latest_stage(record, kind):
    assert contribution(record)[0] == kind
    assert contribution(_record("success", flags=["ast_only_compilation"]))[1] == ["9 AST-only"]


def test_tables_count_units_successes_levels_and_cost():
    calls = dict(calls=[dict(cached=False, input_tokens=10, output_tokens=5, cost_usd=0.01),
                        dict(cached=True, input_tokens=10, output_tokens=5, cost_usd=0.0)], stopped="stage1:stalled")
    rows = [evaluation_row("u1", "DAppSCAN", ["syntax_error"], _record("success", ["stage1"], level="rewrite"), calls),
            evaluation_row("u2", "DAppSCAN", ["syntax_error"], _record("unrepaired")),
            evaluation_row("u3", "SOChecker", ["other"], _record("success", ["stub"], level="additive"))]
    assert rows[0]["llm_calls"] == 1 and rows[0]["cached_calls"] == 1 and rows[0]["tokens"] == 30
    by_corpus = contribution_table(rows, lambda r: [r["corpus"]])
    assert by_corpus["DAppSCAN"]["units"] == 2 and by_corpus["DAppSCAN"]["stage1"] == 1 and by_corpus["DAppSCAN"]["rate"] == 0.5
    corpora = corpus_table(rows)
    assert corpora["DAppSCAN"]["levels"] == {"rewrite": 1} and corpora["DAppSCAN"]["cost_per_success"] == 0.01
    other = [dict(r, status="success") if r["unit_id"] == "u2" else dict(r, status="unrepaired") if r["unit_id"] == "u3"
             else r for r in rows]
    table = ablation_table(dict(base=rows, variant=other), "base")
    assert table["variant"]["gained"] == 1 and table["variant"]["lost"] == 1 and table["base"]["gained"] == 0


# ---- the runner, end to end through the real HTTP client ------------------------------------

class _FakeOpenAI(http.server.BaseHTTPRequestHandler):
    """An OpenAI-compatible chat endpoint answering every repair prompt with GOOD."""
    requests = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        type(self).requests.append(dict(body=body, auth=self.headers.get("authorization")))
        text = GOOD if "Patch format" in body["messages"][-1]["content"] else "SOLIDITY"
        answer = dict(choices=[dict(message=dict(content=text)) for _ in range(body.get("n", 1))],
                      usage=dict(prompt_tokens=100, completion_tokens=20))
        data = json.dumps(answer).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def fake_api(monkeypatch):
    server = http.server.HTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    monkeypatch.setenv("CR_FAKE_KEY", "sk-test-not-a-real-key")
    _FakeOpenAI.requests = []
    yield "http://127.0.0.1:%d/v1/chat/completions" % server.server_port
    server.shutdown()


def test_evaluate_runs_every_variant_and_writes_a_reproducible_report(tmp_path, fake_api):
    production_required()
    files = {"bool": BOOL, "semicolon": b"pragma solidity ^0.5.0\ncontract C {}\n", "clean": b"pragma solidity ^0.5.0;\ncontract D {}\n"}
    targets = []
    for name, raw in files.items():
        path = tmp_path / "corpus" / (name + ".sol")
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(raw)
        targets.append(dict(unit_id=name, corpus="toy", primary=["cat_" + name], path=str(path),
                            sha=hashlib.sha256(raw).hexdigest(), project_root=None))
    (tmp_path / "targets.json").write_text(json.dumps(targets))
    agent = dict(budget=dict(max_calls=20, max_tokens=10 ** 6, max_cost_usd=1.0),
                 models=dict(fake=dict(model="fake-model", api="openai", key_env="CR_FAKE_KEY", base_url=fake_api,
                                       pricing=dict(input_per_million=1.0, output_per_million=2.0))),
                 stage1=dict(model="fake", candidates=2))
    (tmp_path / "agent.json").write_text(json.dumps(agent))
    plan = dict(seed=7, baseline="rules", real=[dict(name="toy", targets=str(tmp_path / "targets.json"))],
                variants=dict(rules=None, agent=str(tmp_path / "agent.json")))
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    assert main(["evaluate", "--plan", str(tmp_path / "plan.json"), "--output", str(tmp_path / "out")]) == 0
    report = json.loads((tmp_path / "out/report.json").read_text())
    ablation = report["tables"]["ablation"]
    assert ablation["rules"]["success"] == 2 and ablation["agent"]["success"] == 3
    assert ablation["agent"]["gained"] == 1 and ablation["agent"]["lost"] == 0 and ablation["agent"]["llm_calls"] == 1
    assert ablation["agent"]["cost_usd"] == pytest.approx((100 * 1.0 + 20 * 2.0) / 1e6)
    toy = report["tables"]["contribution_by_corpus"]["agent"]["toy"]
    assert (toy["environment"], toy["deterministic"], toy["stage1"]) == (1, 1, 1)
    assert report["configs"]["agent"]["sha256"] == hashlib.sha256((tmp_path / "agent.json").read_bytes()).hexdigest()
    assert report["units_sha256"] and "| agent | 3 | 3 |" in (tmp_path / "out/report.md").read_text()
    assert report["code_commit"] and report["code_dirty"] in (True, False)
    sent = _FakeOpenAI.requests[0]
    assert sent["auth"] == "Bearer sk-test-not-a-real-key" and sent["body"]["model"] == "fake-model"
    assert "bool.sol" not in json.dumps(sent["body"]) and "sk-test" not in (tmp_path / "out/report.json").read_text()
    with pytest.raises(SystemExit):
        main(["evaluate", "--plan", str(tmp_path / "plan.json"), "--output", str(tmp_path / "out")])  # no overwrite
