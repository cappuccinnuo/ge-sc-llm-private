"""Unit tests for the LLMAV vetting (hcg.datasets.llmav, hcg.datasets.dedup). No network,
no compiler: the rules that decide whether a contract or a label is usable."""
import re

import pytest

from hcg.datasets import dedup, llmav
from hcg.sources import repos
from hcg.sources.annotations import llmav_tags


# --------------------------------------------------------------------- labels --
def test_tags_map_the_seven_classes_and_keep_the_others_apart():
    records, other = llmav_tags("26: unchecked_low_calls; 26: reentrancy; 9: denial_service; 12: bad_randomness;")
    assert records == [{"category": "denial_of_service", "lines": [9]},
                       {"category": "reentrancy", "lines": [26]},
                       {"category": "unchecked_low_level_calls", "lines": [26]}]
    assert other == {"bad_randomness": [12]}


@pytest.mark.parametrize("tag", ["no", "no;", "", " no ; "])
def test_no_label_means_a_reviewed_negative(tag):
    assert llmav_tags(tag) == ([], {})


@pytest.mark.parametrize("tag", ["12 arithmetic;", "x: arithmetic;", "3: overflow;"])
def test_malformed_or_unknown_items_raise(tag):
    with pytest.raises(ValueError):
        llmav_tags(tag)


def _item(text, tag, name="llmav_sbr_0xabc.sol"):
    records, other = llmav_tags(tag)
    return dict(name=name, subset="smartbugs_results", text=text, records=records, other=other,
                findings=[], reasons=[])


SOURCE = """pragma solidity ^0.4.24;
contract C {
    uint start;
    function blockTime() internal view returns (uint) { return now; }
    function buy(uint _end, uint _start) public payable {
        uint current = blockTime();
        require(_end >= _start);
        if (current > start) {
            msg.sender.send(msg.value);
        }
        // a comment
        balance += msg.value;
    }
    uint balance;
}
"""


def test_time_follows_variables_and_helpers_that_carry_the_timestamp():
    lines = llmav.code_lines(SOURCE)
    names = llmav.time_names(lines)
    assert {"blockTime", "current"} <= names
    assert llmav.cue("time_manipulation", lines, 8, names)          # current > start
    assert not llmav.cue("time_manipulation", lines, 7, names)      # require(_end >= _start)


def test_block_number_is_time_under_swc_116():
    lines = ["if (block.number > deadline) {"]
    assert llmav.cue("time_manipulation", lines, 1, llmav.time_names(lines))


def test_assembly_calls_are_low_level_calls():
    lines = ["success := delegatecall(gas, to, add(data, 0x20), mload(data), 0, 0)"]
    assert llmav.cue("unchecked_low_level_calls", lines, 1, set())


def test_label_positions():
    item = _item(SOURCE, "40: arithmetic; 11: arithmetic; 10: arithmetic; 12: arithmetic; 7: time_manipulation;")
    llmav.check_labels(item)
    joined = " ".join(item["reasons"])
    assert "line 40 outside" in joined
    assert "line 11 has no code" in joined
    assert "line 10 is a brace" in joined
    assert item["findings"] == ["label-without-cue:time_manipulation:7"]   # read by hand, not decided here


def test_a_wrong_hand_verdict_leaves_the_contract_out_and_a_missing_one_waits():
    item = _item(SOURCE, "7: time_manipulation;")
    llmav.check_labels(item)
    key = (item["name"], "time_manipulation", 7)
    used = set()
    llmav.apply_review(item, {key: ("wrong", "param-check")}, used)
    assert item["reasons"] and "param-check" in item["reasons"][0] and used == {key}
    waiting = _item(SOURCE, "7: time_manipulation;")
    llmav.check_labels(waiting)
    llmav.apply_review(waiting, {}, set())
    assert waiting["status"] == "review" and not waiting["reasons"]
    kept = _item(SOURCE, "7: time_manipulation;")
    llmav.check_labels(kept)
    llmav.apply_review(kept, {key: ("ok", "dataflow")}, set())
    assert not kept["reasons"] and kept["review"][0]["verdict"] == "ok"


def test_copies_compare_labels_by_the_labelled_code_not_the_line_number():
    shifted = "// header comment\n" + SOURCE
    first = _item(SOURCE, "12: arithmetic;")
    second = _item(shifted, "13: arithmetic;", name="llmav_zv_0xabc.sol")
    assert llmav.signature(first) == llmav.signature(second)
    assert llmav.signature(first) != llmav.signature(_item(shifted, "12: arithmetic;"))


# ---------------------------------------------------------------------- dedup --
def test_code_key_ignores_comments_layout_and_pragmas():
    a = "pragma solidity ^0.4.24;\ncontract A { uint x; } // c"
    b = "pragma solidity >=0.4.0 <0.9.0;//\n/* doc */\ncontract A {\n  uint x;\n}\n"
    assert dedup.code_key(a) == dedup.code_key(b)
    assert dedup.code_key(a) != dedup.code_key(a.replace("uint x", "uint y"))


def _token(name, extra=""):
    body = "\n".join("    function f%d(uint a) public returns (uint) { return a + %d; }" % (i, i) for i in range(60))
    return "pragma solidity ^0.4.24;\ncontract %s {\n%s\n%s}\n" % (name, body, extra)


def test_near_duplicates_are_confirmed_by_exact_jaccard():
    index = dedup.Index()
    index.add("a", _token("TokenA"))
    index.add("b", _token("TokenB"))                      # one name differs
    index.add("c", "contract Other { function g() { selfdestruct(msg.sender); } }")
    pairs = index.pairs()
    assert list(pairs) == [("a", "b")] and pairs[("a", "b")] >= dedup.THRESHOLD
    assert index.pairs({"a"}, {"c"}) == {}
    assert dedup.groups(["a", "b", "c"], pairs) == {"a": "a", "b": "a", "c": "c"}


# --------------------------------------------------------------- data integrity --
OK = {"dataflow", "block-number", "privileged-transfer", "loop-body", "external-call", "race"}
WRONG = {"param-check", "adjacent", "context", "division", "safe-math", "class-mismatch", "unrelated", "unconfirmed"}


def test_label_verdicts_are_well_formed():
    keys = [(n, c, l) for n, c, l, _, _ in llmav.LABEL_VERDICTS]
    assert len(keys) == len(set(keys))
    for name, category, line, verdict, code in llmav.LABEL_VERDICTS:
        assert re.fullmatch(r"llmav_(sbr|zv|zs|sbc)_0x[0-9a-f]{40}\.sol", name)
        assert category in llmav.CATEGORIES and line > 0
        assert (verdict, code in OK) in (("ok", True), ("wrong", False)) and code in OK | WRONG


def test_adjudications_are_well_formed():
    assert len(llmav.ADJUDICATED) == 26
    for entry in llmav.ADJUDICATED:
        assert re.fullmatch(r"0x[0-9a-f]{40}", entry["address"])
        assert entry["category"] in llmav.CATEGORIES
        assert entry["direction"] in ("zeus_only", "llmav_only")
        assert entry["verdict"] in ("llmav", "zeus", "definition") and entry["note"]


def test_new_sources_are_pinned():
    for name in ("LLMAV", "smartbugs-wild", "cgt"):
        url, commit, paths = repos.REPOSITORIES[name]
        assert url.startswith("https://github.com/") and re.fullmatch(r"[0-9a-f]{40}", commit)
    assert repos.REPOSITORIES["smartbugs-wild"][2] == () and repos.REPOSITORIES["cgt"][2] == ()


HEADERS = """pragma solidity ^0.4.24;
contract H {
    uint total; uint deadline;
    modifier afterDeadline() { if (now >= deadline) _; }
    function kill() public {
        selfdestruct(msg.sender);
    }
    function add(uint a) public {
        total += a;
    }
    function name() public view returns (uint) {
        return 1;
    }
    function f() public {}
}
"""


def test_function_headers_mark_their_function():
    # a one-line modifier is a statement; access control on a header is the declaration
    # itself; another class on a header needs its body to show the class
    item = _item(HEADERS, "4: time_manipulation; 5: access_control; 8: arithmetic; 11: arithmetic;")
    llmav.check_labels(item)
    assert item["reasons"] == []
    assert item["findings"] == ["label-without-cue:arithmetic:11"]
    assert llmav.declaration_only("function f() public {}") and not llmav.declaration_only(HEADERS.split("\n")[3])


def test_a_verdict_applies_to_a_label_that_passed_the_cue_check():
    item = _item(SOURCE, "9: unchecked_low_calls;")
    llmav.check_labels(item)
    assert item["findings"] == []
    used = set()
    llmav.apply_review(item, {(item["name"], "unchecked_low_level_calls", 9): ("wrong", "adjacent")}, used)
    assert item["reasons"] and "adjacent" in item["reasons"][0] and used
