"""Unit tests for hcg.compiled (Dataset B's compiled view). No network, no compiler."""
import hashlib
import json
from pathlib import Path

import pytest

from hcg.compiled import check, flatten, manual, pragma, repair, solidity, sources

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------- pragma --
@pytest.mark.parametrize("expression,yes,no", [
    ("^0.4.24", ["0.4.24", "0.4.26"], ["0.4.23", "0.5.0"]),
    (">=0.4.22 <0.6.0", ["0.4.22", "0.5.17"], ["0.4.21", "0.6.0"]),
    ("^0.8.0", ["0.8.0", "0.8.30"], ["0.7.6", "0.9.0"]),
    ("0.6.12", ["0.6.12"], ["0.6.11", "0.6.13"]),
    ("~0.5.2", ["0.5.2", "0.5.17"], ["0.5.1", "0.6.0"]),
    (">0.5 <=0.7", ["0.6.0", "0.7.6"], ["0.5.17", "0.8.0"]),
    ("^0.5.0 || ^0.6.0", ["0.5.3", "0.6.12"], ["0.7.0", "0.4.26"]),
    ("0.5.0 - 0.6.2", ["0.5.0", "0.6.2"], ["0.6.3"]),
    ("^0.0.3", ["0.0.3"], ["0.0.4"]),
])
def test_pragma_ranges(expression, yes, no):
    assert all(pragma.satisfies(v, expression) for v in yes)
    assert not any(pragma.satisfies(v, expression) for v in no)


def test_upstream_rule_takes_the_first_literal_or_falls_back():
    assert pragma.upstream_version("// x\npragma solidity >=0.4.22 <0.6.0;\n") == "0.4.22"
    assert pragma.upstream_version("pragma solidity ^0.8.0;") == "0.8.0"
    assert pragma.upstream_version("contract A {}") == pragma.FALLBACK


# ----------------------------------------------------------------- lexical --
def test_strip_comments_keeps_offsets_and_strings():
    text = 'a // c\n/* b\n */ s = "//x"; t = \'/*\';'
    stripped = solidity.strip_comments(text)
    assert len(stripped) == len(text) and stripped.count("\n") == text.count("\n")
    assert '"//x"' in stripped and "'/*'" in stripped and "c" not in stripped.split("\n")[0]


def test_imports_spans_specs_and_aliases():
    text = ('import "./A.sol";\n// import "./No.sol";\nimport {B, C} from "../B.sol";\n'
            'import * as D from "d/D.sol";\nimport "e.sol" as E;\n')
    found = solidity.imports(text)
    assert [f[2] for f in found] == ["./A.sol", "../B.sol", "d/D.sol", "e.sol"]
    assert [f[3] for f in found] == [False, False, True, True]
    assert text[found[0][0]:found[0][1]] == 'import "./A.sol";'


def test_one_line_drops_comments_pragmas_imports_and_keeps_strings():
    text = ('pragma solidity ^0.5.0;\npragma experimental ABIEncoderV2;\nimport "./X.sol";\n'
            'contract A {\n  // note\n  string s = "a  //  b";\n}\n')
    line = solidity.one_line(text)
    assert "\n" not in line and "pragma solidity" not in line and "import" not in line
    assert 'string s = "a  //  b";' in line and "pragma experimental ABIEncoderV2;" in line


def test_top_level_names_skip_bodies():
    text = "library L { struct Inner {uint a;} } contract C is L { function f() public {} } struct S {uint b;}"
    assert solidity.top_level_names(text) == ["L", "C", "S"]


# ---------------------------------------------------------------- rewrite --
TARGET = 'pragma solidity ^0.6.0;\nimport "./Base.sol";\nimport "./Lib.sol";\ncontract C is Base {\n}\n'


def test_rewrite_keeps_every_line_number():
    fixed, edits = flatten.rewrite(TARGET, "contract Base {} library Lib {}", version="0.6.12")
    before, after = TARGET.split("\n"), fixed.split("\n")
    assert len(before) == len(after)
    assert after[0] == "pragma solidity 0.6.12;"
    assert after[1] == "contract Base {} library Lib {}" and after[2] == ""
    assert after[3:] == before[3:]
    assert [(e["line"], e["kind"]) for e in edits] == [(1, "pragma"), (2, "imports"), (3, "imports")]


def test_rewrite_avoids_labelled_import_lines():
    fixed, edits = flatten.rewrite(TARGET, "contract Base {}", protected={2})
    assert fixed.split("\n")[1] == "" and fixed.split("\n")[2] == "contract Base {}"
    with pytest.raises(flatten.LabelConflict):
        flatten.rewrite(TARGET, "contract Base {}", protected={2, 3})


def test_rewrite_puts_a_pragma_in_front_of_a_pragma_less_file():
    fixed, edits = flatten.rewrite("contract A {}\n", "", version="0.4.25")
    assert fixed == "pragma solidity 0.4.25; contract A {}\n"
    assert edits[0]["kind"] == "pragma"


def test_label_safe_rules():
    fixed, edits = flatten.rewrite(TARGET, "contract Base {}", version="0.6.12")
    assert check.label_safe(TARGET, fixed, [1, 4], edits) == []      # pragma line may be labelled
    assert check.label_safe(TARGET, fixed, [2], edits) != []          # imported code on a label
    assert check.label_safe(TARGET, fixed + "x", [], edits) != []     # line count changed
    assert check.label_safe(TARGET, fixed.replace("contract C", "contract D"), [], edits) != []


def test_bundle_dedupes_texts_and_feature_pragmas_and_checks_pragmas():
    def src(ident, text):
        return sources.Source(ident, text.encode(), {"kind": "test"}, base=Path("."))
    a = src("a", "pragma solidity ^0.6.0;\npragma experimental ABIEncoderV2;\nlibrary A {}")
    copy = src("b", "pragma solidity ^0.6.0;\npragma experimental ABIEncoderV2;\nlibrary A {}")
    line, kept = flatten.bundle("pragma experimental ABIEncoderV2;\ncontract C {}", [a, copy], "0.6.12")
    assert [s.ident for s in kept] == ["a"] and "ABIEncoderV2" not in line
    with pytest.raises(flatten.Incompatible):
        flatten.bundle("contract C {}", [a], "0.7.0")
    assert flatten.bundle("contract C {}", [a], "0.7.0", strict=False)[0]
    with pytest.raises(flatten.Collision):
        flatten.bundle("contract C {}", [a, src("c", "library A { function f() internal {} }")], "0.6.12")
    # formatting-only differences: the same file / the same declaration, kept once
    spaced = src("d", "pragma solidity ^0.6.0;\nlibrary A {\n}\ncontract D {}")
    line, kept = flatten.bundle("contract C {}", [a, spaced], "0.6.12")
    assert line.count("library A") == 1 and "contract D" in line


def test_rename_is_package_local_and_skips_strings():
    assert solidity.rename('contract I {} contract J is I { string s = "I"; } x.I', "I", "I_u") == \
        'contract I_u {} contract J is I_u { string s = "I"; } x.I'
    def npm_src(ident, package, text):
        return sources.Source(ident, text.encode(), {"kind": "npm"}, base=Path("."),
                              package=(package, "1.0.0", Path(".")))
    plain = npm_src("p", "@oz/contracts", "abstract contract Init { bool done; }")
    upgradeable = npm_src("u", "@oz/contracts-upgradeable", "abstract contract Init { bool done2; } "
                          "contract Own is Init {}")
    with pytest.raises(flatten.Collision):
        flatten.bundle("contract C {}", [plain, upgradeable], "0.8.4")
    line, _ = flatten.bundle("contract C {}", [plain, upgradeable], "0.8.4",
                             renames={"@oz/contracts-upgradeable": {"Init": "Init_u"}})
    assert "contract Init {" in line and "contract Own is Init_u" in line


# ---------------------------------------------------------------- sources --
def test_split_package_and_aliases():
    assert sources.split_package("@openzeppelin/contracts/math/SafeMath.sol") == \
        ("@openzeppelin/contracts", "math/SafeMath.sol", None)
    assert sources.split_package("openzeppelin-solidity-2.3.0/contracts/ownership/Ownable.sol") == \
        ("openzeppelin-solidity", "contracts/ownership/Ownable.sol", "2.3.0")
    assert sources.split_package("@openzeppelin/contracts-v4.4/token/ERC20/IERC20.sol") == \
        ("@openzeppelin/contracts", "token/ERC20/IERC20.sol", "4.4")
    assert sources.split_package("@openzeppelinV3/contracts/token/ERC20/IERC20.sol") == \
        ("@openzeppelin/contracts", "token/ERC20/IERC20.sol", "3")
    assert sources.split_package("erc-20/X.sol")[0] == "erc-20"


def test_snapshot_names_the_audited_commit():
    root = Path("/d/DAppSCAN-source/contracts")
    path = root / "Audit-X" / ("repo-name-" + "a" * 40) / "contracts" / "A.sol"
    assert sources.snapshot(path, root) == ("repo-name", "a" * 40, "contracts/A.sol")
    assert sources.snapshot(root / "Audit-X" / "flat" / "A.sol", root) is None


def test_closest_prefers_the_importers_neighbourhood():
    paths = ["a/lib/SafeMath.sol", "b/lib/SafeMath.sol", "b/x/Other.sol"]
    assert sources._closest(paths, "lib/SafeMath.sol", "b/x") == "b/lib/SafeMath.sol"
    assert sources._closest(paths, "lib/safemath.sol", "a") == "a/lib/SafeMath.sol"
    assert sources._closest(paths, "Missing.sol", "a") is None


# ---------------------------------------------------------- repair, manual --
def test_outside_releases_nearest_newer_first():
    releases = ["0.4.10", "0.4.11", "0.4.26", "0.5.0", "0.5.1"]
    assert repair._outside("pragma solidity ^0.4.4;", releases, [])[:2] == ["0.4.10", "0.4.11"]
    assert repair._outside("pragma solidity ^0.4.26;", releases, ["0.4.26"])[:2] == ["0.5.0", "0.5.1"]


def test_manual_patch_refuses_labelled_lines_and_mismatches(monkeypatch):
    monkeypatch.setitem(manual.PATCHES, "o", [dict(line=2, old="internal", new="", reason="r")])
    text, edits = manual.apply("o", "a\nf() internal {}\n")
    assert text == "a\nf()  {}\n" and edits[0]["kind"] == "manual"
    with pytest.raises(ValueError):
        manual.apply("o", "a\nf() internal {}\n", labelled=[2])
    with pytest.raises(ValueError):
        manual.apply("o", "a\nf() public {}\n")


# ----------------------------------------------------- the committed view --
OVERLAY = REPO / "hcg" / "datasets" / "dataset_b_compiled.json"


@pytest.mark.skipif(not OVERLAY.exists(), reason="no compiled view committed")
def test_committed_view_is_consistent():
    overlay = json.loads(OVERLAY.read_text())
    files = REPO / "hcg" / "datasets" / "dataset_b_compiled"
    for origin, entry in overlay["files"].items():
        if "file" in entry:
            text = (files / entry["file"]).read_bytes().decode("utf8")
            assert hashlib.sha256(text.encode("utf8")).hexdigest() == entry["sha256"], origin
        flat = sorted({n for ls in entry.get("labels", {}).values() for n in ls})
        assert not ({e["line"] for e in entry["edits"] if e["kind"] in ("imports", "manual")} & set(flat)), origin


# ------------------------------------------------- rules added for the last 100 --
def test_aliases_and_namespace_imports():
    text = 'import {A as B, C} from "./x.sol";\nimport * as M from "./y.sol";\nimport "./z.sol" as N;\n'
    found = solidity.imports(text)
    assert solidity.aliases(text, found[0][0], found[0][1]) == [("A", "B")]
    assert solidity.aliases(text, found[1][0], found[1][1]) is None
    assert solidity.aliases(text, found[2][0], found[2][1]) is None


def test_coder_pragmas_count_as_one_feature():
    present = set(solidity.feature_pragmas("pragma experimental ABIEncoderV2;"))
    assert solidity.drop_feature_pragmas("pragma abicoder v2; contract A {}", present).strip() == "contract A {}"


def test_bases_are_flattened_before_derived():
    def src(ident, text):
        return sources.Source(ident, text.encode(), {"kind": "test"}, base=Path("."))
    derived = src("d", "contract Lighthouse is LighthouseAPI { }")
    base = src("b", "contract LighthouseAPI { }")
    line, kept = flatten.bundle("contract T {}", [derived, base], "0.4.24")
    assert line.index("contract LighthouseAPI") < line.index("contract Lighthouse is")


def test_tokens_ignore_formatting_only():
    assert solidity.tokens("f( a , b ) external") == solidity.tokens("f(a, b) external")
    assert solidity.tokens('x = "a , b"') != solidity.tokens('x = "a, b"')


def test_declaration_span():
    line = "library L { function f() internal {} } interface I { function g() external; }"
    start, end = solidity.declaration_span(line, "I")
    assert line[start:end] == "interface I { function g() external; }"


def test_exact_prerelease_pins_and_release_lines():
    assert sources._exact_prerelease("3.0.35-8") and not sources._exact_prerelease("^2.3.0-rc3")
    assert sources._admits("2.3.5", "not-a-range")       # unreadable ranges do not constrain


def test_every_hand_decision_has_a_reason():
    for origin, choices in manual.SOURCES.items():
        assert all(choice.get("reason") for choice in choices.values()), origin
    for origin, patches in manual.PATCHES.items():
        assert all(p.get("reason") for p in patches), origin
    assert all(manual.LEFT_OUT.values())
