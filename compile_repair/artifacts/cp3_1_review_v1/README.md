# cp3_1_review_v1 — CP3.1 review evidence (Claude, 2026-11-22)

This review covers `compile-repair@1ba841cbc` (Codex’s CP3.1). The scope includes primary-cause attribution in `evaluation/report.py`, `toolchain/project.py::standard_json_input`, D21 in `toolchain/slither.py`, `rules/environment.py::_expression_interval`, the input-format stage in `pipeline.py`, tests and `cp3_1_v1/` artifacts. This directory contains independent review evidence only. It includes neither production code nor external corpus text.

## Environment

Claude’s cloud environment used Slither 0.11.6 (Python 3.12.13) and static solc builds from GitHub with SHA256 digests matching the official `list.json`. It included all versions from 0.4.12 through 0.5.17 and versions 0.8.0, 0.8.4, 0.8.8 and 0.8.38. Versions 0.6.x and 0.7.x were unavailable. The external corpora resided on the user’s machine. Under the user’s authorization for local research only, the reviewer retrieved the 22 files listed in item 4 from pinned BugmakerCC/Trace commit `4260215b`. All SHA256 digests matched the CP3 manifest. These files were used only in the review workspace and excluded from commits.

## Files

| File | Contents |
|---|---|
| `oracle_pragma.py` / `oracle_pragma.json` | An independent oracle compared interval membership against actual solc acceptance for 20 handwritten pragmas distinct from Codex’s examples across 37 available versions. Examples included wildcards, omitted patch numbers, `^0` and `0.x`. |
| `probe_wrapper_detect.py` / `probe_wrapper_detect.json` | Results of `standard_json_input` on Trace examples and 12 handwritten positive and negative cases |
| `trace_parser_units.txt` | The 22 Trace on-chain units still classified as parser_error_other after CP3.1, with unit ID, SHA256 and filename from cp3_1_v1 results |
| `inspect_nonsolidity.py` / `trace_parser_units.json` | Structural evidence only for these 22 files, including manifest SHA agreement, presence and language of a `{{…}}` wrapper, Vyper version comments, Vyper decorator line count and presence of `pragma solidity` |

## Conclusions

1. **The primary-cause rule was confirmed.** Consistent with §4.5b, part 1, `primary_causes` considers input format, version planning and project assembly first. If any candidate compiles with solc, only the Slither-side causes for successful candidates count. If all fail, the rule takes the intersection across versions and assigns version_dependent when the intersection is empty. The three MANDO units have only slither_incomplete as their primary cause. Both tables use 9,848 as the denominator.
2. **Wrapper detection was confirmed.** Detection uses JSON parsing alone and rejects constants such as NaN. It recognizes double braces, standard JSON, Etherscan multifile mappings and surrounding whitespace. It excludes ABI, Yul, truncated JSON and ordinary source files (`probe_wrapper_detect.json`). The 410 matches in Trace on-chain account for the CP3 total of 432 parser_error_other cases together with the 22 in item 4. Two limitations remain. Wrappers with a leading UTF-8 BOM go undetected. Standard JSON with only `urls` and no `content` in `sources` also goes undetected and reaches solc as source code. Neither case was counted in the corpus.
3. **D21 and the pragma extension were confirmed.** D21 reads definition names only from the AST. Both alias_cast and cp3_alias were rejected without emitting graphs. The review confirmed 12 name collisions and 0 previous successes. For pragmas, 20 independently written expressions across 37 versions yielded 740 comparisons and 0 discrepancies between interval membership and solc acceptance (`oracle_pragma.json`). Repeating the checks at the current commit gave the same results. These 740 cases confirmed two empirical boundaries. The 0.4 series rejects alphabetic minor-version wildcards, and acceptance of `^0` begins at 0.5.14. Only Codex’s 92-version matrix covered the 0.6 and 0.7 series, which were absent from the review environment.
4. **Unresolved issue. Vyper inputs were classified as Solidity parser errors** (`trace_parser_units.json`). All 22 remaining Trace on-chain parser_error_other cases were Vyper. Five were `{{…}}` standard JSON wrappers with `language: Vyper`. Another 16 were Vyper source files with `# @version` or `#pragma version` comments. One (cp3_22065) lacked a version comment but contained `event X:`, `name: public(String[32])`, `@external` and `def __init__():`. None of the 22 contained `pragma solidity`. All SHA digests matched the manifest. CP3 used lexical evidence (`evaluation/survey.py::solidity_snippet_evidence`) to exclude 236 non-Solidity inputs from SOChecker statistics. Only the inventory script applied this rule. The production pipeline lacked language identification. Consequently, the 22 Vyper inputs counted as Solidity parser errors and would proceed to subsequent rule-based and LLM repair stages during detection.
5. **The primary cause behind version_dependent remains unexplained.** Of 221 units, 211 came from SOChecker. The most common combination (113 units) was parser_error_other throughout 0.4.12–0.7.0, followed by other and undeclared_identifier from 0.7.1 onward. This is consistent with snippets containing file-level functions, permitted from 0.7.1. Versions that parse these snippets reveal the underlying obstruction, namely undeclared context. The intersection rule groups these cases under version_dependent, hiding the underlying cause from D6 prioritization.
6. **The MANDO regression was confirmed.** Of 846 records in `mando_regression_final.json`, 843 matched exactly in status, cause, version selection, settings, flags, inputs and graph bytes. The three expected failures matched on all remaining fields.
7. **Issues during execution were handled appropriately.** Insufficient AST evidence under D21 was reported separately as a lower bound. The earlier test asserting rejection of `0.5` was revised to assert both old and new behavior while preserving both results. Syntax rejections were reported separately. Each change received prior user approval without relaxing the criteria.

## Reproduction

```bash
python -I oracle_pragma.py <repo> <solc_directory> oracle_pragma.json                         # Slither 0.11.6 environment, repository root
python3 -I probe_wrapper_detect.py <repo> <Trace_cp3_23864_file_or_-> probe_wrapper_detect.json
python3 -I inspect_nonsolidity.py <directory_with_22_unit_id.sol_files> trace_parser_units.txt trace_parser_units.json
```
