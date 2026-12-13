# CP2.1 development, acceptance checks and stopping record

14 November 2026. Modified by Codex.

The procedure followed PROMPTS r2.9 §4.4b, starting at `compile-repair@1ed79a6708f505ecb9aa80b157a43f9e07608c9f`. The user’s authorization (“I agree to D20”, translated) was stored in `authorization.json` before implementation and execution. The file `baseline.json` identifies the source inputs, code and environment before modification. The only production change affected `graph_facts` in `toolchain/slither.py`. The number of non-test files remained 14. The revision added 18 tests for conditional edges.

Each production run yielded 843 successes and 3 known failures. All 843 graphs were byte-identical across runs. Only the 86 IF edge labels identified in 40 files by the review were corrected. Replay of 6c stopped at file 227, `reentrancy/buggy_44.sol`. There were 223 exact matches, 3 files with differences that satisfied D20 and 1 failing `reference_only` key. The remaining 12 files and the descending run were not executed. For each of the four files with differences, a fresh process performed 10 consecutive extractions. Including the main run yielded 11 samples per file. No further sampling took place. See CP2.1 in `../../CP2_REPORT.md` for the complete facts, all variable keys and the sole failing key.

| File | Purpose |
|---|---|
| `authorization`, `baseline`, `evidence_seal` | Authorization, pre-change identities and fingerprints of the 14 actual production files |
| `run_corpus`, `ascending1/2_plan/acceptance/receipt/invocation` | Complete arguments to the existing CLI and strict acceptance checks for each input. The descending branch was not executed. |
| `run_replay`, `replay_invocation`, `d20_rule_checks` | Main run in the original order, 10 samples in a fresh process and boundary checks on the rule |
| `run_checks`, `pytest_*`, `test_evidence_*` | Full module and DFG tests, logs and test-generated artifacts |
| `audit_replay`, `captured_replay_audit` | Read-only recalculation from existing raw extractions without compilation or Slither. The audit passed with `criterion_passed=false`. |
| `summarize`, `cp2_1_summary` | Observed statuses, categories, versions selected for successful inputs and graph counts, with unexecuted work explicitly marked |
| `package_store`, `*_archive_audit` | Lossless archives of three new formal batches and readback of each member |
| `audit_frozen`, `frozen_audit` | Integrity checks for earlier artifacts, environment, code, historical documentation and occurrence keys |
| `check_docs`, `doc_check_v*` | Checks on 9 documents using original byte offsets for append-only documents |
| `delivery_inventory`, `delivery_seal` | Exact final delivery paths and byte-level identities |

There were 227 main extractions and 40 additional extractions. The 9 variable keys were all L1 DEF records, 5 inherited and 4 non-inherited. The sole failure was the DEF of `out` in the declaration context `MultiHashWrapper`. The reference multiplicity was 1, but all 11 samples had multiplicity 0. The observations cannot identify the internal root cause. Keys, order, settings, seed and garbage collection were left intact. No additional samples were taken to obtain a passing result.

Test results were 585 passed/6 skipped in production, 147/444 in mando and 2653 passed with 9 existing warnings in the frozen DFG suite. All 12 D20 boundary checks passed. Corresponding receipts record the tests, actual commands, environments, elapsed times and return codes. The distributed gzip logs preserve the original bytes. The original logs remain available locally. The formal `store.tar.gz` archives are in `../cr_store_mando_v3`, `../cr_store_mando_v4` and `../cp2_6c_v2`. Earlier batches remain intact.

CP2.1 did not pass overall. The production correction was completed, and evidence was sealed at the prescribed stopping point pending independent review. CP3, the remaining replay cases and the descending run were not executed. No installation, download, LLM use, training or push took place. The scripts refuse to overwrite existing output directories. Define the scope of any continuation first and use a new batch. See `../../docs/HANDOVER.md`, §21 of `CHANGE_LOG.md` and `DECISIONS.md` for handover and training change records.
