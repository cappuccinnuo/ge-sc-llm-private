"""Prompt regressions for the three N3F context versions."""
from semgraph.stage2 import n3f_context as X
from tests.stage2.test_n3f_context import Toy, toy  # noqa: F401


def test_assembly_summary_stays_within_blocks():
    assert X._assembly_ops('string x = "assembly { sstore() }"; /* assembly { create() } */') is None
    snippet = ('assembly ("memory-safe") { if n { sstore(1, n) } } other.call(); '
               'assembly { /* create() */ let x := staticcall() }')
    assert X._assembly_ops(snippet) == ["sstore", "staticcall"]


def test_source_order_beats_cfg_order(toy):
    a = toy.around()
    a.members[toy.at["send"]].reverse()
    summary, raw = a.brief(toy.at["send"])
    assert not raw and summary.index("checks:") < summary.index("calls out:") < summary.index("changes state:")


def test_identical_callee_selection_and_shared_short_code(monkeypatch):
    t = Toy()
    t.add("main", "function F0()", [(f"F{i}()", (), "EXPRESSION") for i in (1, 2, 3)])
    for i in (1, 2, 3):
        t.add(str(i), f"function F{i}()", [("return 0", ("return",), "RETURN")])
        t.link("main", i, str(i))
    # The graph's node IDs can disagree with the source positions.
    t.nodes[2]["ref"][2], t.nodes[4]["ref"][2] = 3, 1
    monkeypatch.setattr(X, "CALLEES", 2)
    a = t.around()
    v2 = a.context(t.at["main"], "summary")
    assert v2 == a.context(t.at["main"], "code")
    assert v2.index("function F1") < v2.index("function F2") and "function F3" not in v2
    assert a.cut["called functions"] == 2


def test_cut_counts_and_header_limit(toy, monkeypatch):
    a = toy.around()
    monkeypatch.setattr(X, "LINE_CHARS", 12)
    text, raw = a.brief(toy.at["send"])
    assert not raw and " ..." in text and a.cut["shortened statements"] == 3
    monkeypatch.setattr(X, "CODE_CHARS", 3)
    text = a.context(toy.at["pay"], "code")
    assert a.cut["omitted headers"] == 2 and "function F2" not in text
    assert "modifier M1()" in text and "2 more called functions omitted" in text
