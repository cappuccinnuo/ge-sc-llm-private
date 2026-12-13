# CP2.2 — D20a, continuation of 6c and acceptance in descending order

14 November 2026. Modified by Codex.

The procedure followed PROMPTS r2.10 §4.4c, starting at `compile-repair@36c6109fa9271608feb8f4634eca6ab7ff6a192a` after synchronization with `pull --ff-only`. The user’s authorization (“I agree to D20a”, translated) was first recorded in `authorization.json`, and DECISIONS was updated to mark the decision as settled. The production code and tests remained unchanged. No CP0–CP2.1 artifacts were modified or overwritten.

All 239/239 cases of 6c were completed. Of these, 234 main runs matched exactly, 4 passed under D20 and 1 passed under D20a. The 227 main samples from the earlier batch were reused. The first 226 decisions were unchanged, and only file 227 required additional sampling under D20a. The first additional extraction reproduced the reference multiplicity, ending sampling for file 227. The remaining 12 main runs proceeded in the original order in a separate fresh process. File 239 exhibited a discrepancy and passed D20 after 10 consecutive extractions in another new process. This revision added 23 extractions in total. The file `captured_replay_audit.json` documents all 12 unstable keys, counts for the original 11 samples and additional extractions, variables, source lines and inheritance contexts. All were L1 DEF records, 5 inherited and 7 non-inherited.

The descending run used the same CLI for 846 inputs, yielding 843 successes and 3 known Slither-side failures. Compared with `cr_store_mando_v3`, 229 successful cases used the same version and 614 used different versions. Both `key5` and the normalized ordered IR agreed in 843/843 cases. All difference lists were empty. Source length agreed in 815 cases and differed in 28. This measurement was diagnostic only. The full per-file comparison, version pairs and distribution by category appear in `descending_comparison.json`.

| File | Purpose |
|---|---|
| `authorization`, `baseline`, `evidence_seal` | Authorization, pre-change identities and SHA digests of 14 production files |
| `run_replay`, `d20a_rule_checks`, `replay_invocation` | Continuation of the frozen extraction, 11 synthetic boundary checks and actual commands |
| `audit_replay`, `captured_replay_audit` | Independent recalculation of all criteria, early stopping and unstable keys without further extraction |
| `run_corpus`, `descending_plan/acceptance/receipt/invocation` | Full descending CLI run on 846 files and acceptance checks for each input |
| `summarize`, `descending_comparison`, `cp2_2_summary` | Independent node and IR comparisons, distributions and aggregate results |
| `run_checks`, `pytest_*`, `test_evidence_*` | Module tests in both environments, frozen DFG tests and original logs distributed in gzip format |
| `package_store`, `*_archive_audit` | Packaging and member-by-member readback of new batches, with unpacked files retained |
| `audit_frozen`, `frozen_audit` | Integrity checks for production files, previous artifacts, corpus, environment, compilers and historical records |
| `check_docs`, `doc_check_v*` | Checks on 8 documents using original byte offsets for append-only documents |
| `delivery_inventory`, `delivery_seal` | Exact final delivery paths and byte-level identities |

Test results were 585 passed/6 skipped in production, 147/444 in mando and 2653 passed with 9 existing warnings in the DFG suite. The invocation and pytest receipts record commands, elapsed times and resources. The new formal artifacts are `../cp2_6c_v3/store.tar.gz` and `../cp2_desc_v1/store.tar.gz`. The original extractions for the first 227 cases remain in the earlier `cp2_6c_v2` batch and were not duplicated.

Local acceptance was complete. CP3 awaited independent review. There was no installation, download of dependencies, corpora or documents, LLM use, HGT training, GPU locking or global solc operation. Cost was 0. Local commit was conditional on completing the required records and passing final checks. There was no automatic push. Existing directories and results cannot be overwritten. The actual commands appear under CP2.2 in CP2_REPORT and must not be rerun against an existing batch.
