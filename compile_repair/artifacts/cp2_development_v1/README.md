# CP2 development and acceptance evidence

Modified by Codex.

This batch used `d56c6e0874bd30a004d7a5c7b4ce9e361d28ed18` and PROMPTS r2.8 §4.4. Execution stopped pending review. Each of two complete production runs yielded 843 successes and 3 known failures. The 843 graphs were byte-identical across runs. During 6c replay, occurrence records disagreed for file 87, `buggy_43.sol`, after 86 matches and 1 difference. The remaining 152 cases and the descending run were not executed. See `../../CP2_REPORT.md` for the full report.

| File | Purpose |
|---|---|
| `baseline.json`, `audit_frozen.py`, `frozen_audit.json` | Initial identities and byte-level integrity of original files, environment, compilers and historical records |
| `attribution_review_request.json`, `attribution_authorization.json`, `attribution_existing_production.json` | Authorization to report only the historical 0.4.11 → 0.4.12 selection difference separately, without changing replay criteria |
| `compiler_count_clarification.json` | Original request and clarification of the counts of 96 trusted, 92 supported and 4 historical compilers |
| `pytest_*.json`, `pytest_*.log.gz`, `test_evidence_*.json.gz` | Production 567/6, mando 130/443, DFG 2653 with 9 existing warnings |
| `ascending1/2_plan`, `acceptance`, `receipt`, `invocation` | Actual argument vectors for 846 inputs, input-level checks, sealing and command results |
| `*.stdout.log.gz`, `*.stderr.log.gz` | Lossless original execution logs. Duplicate uncompressed files remain local. |
| `historical_source_path_audit.json` | Read-only binding of 239 historical target paths to source hashes |
| `replay_invocation.json`, `replay_discrepancy_analysis.json` | Sole replay command and independent comparison of raw rows after stopping |
| `cp2_summary.json` | Distributions, graph counts, all version differences and stopping status |
| `*_archive_audit.json`, `package_store.py` | Lossless tar archives of three run stores, verification of each member and retention of the originals |
| `run_checks.py`, `run_corpus.py`, `run_replay.py`, `launch_phase.py` | Scripts actually used in this run. They perform no retries and reject existing output paths. |
| `summarize.py`, `check_docs.py`, `doc_check_v*` | Offline aggregation and checks of all 9 documents |
| `delivery_inventory.json`, `delivery_seal.json` | Final delivery files and hashes. The seal excludes itself. |

The original snapshot `evidence_seal.json` was taken after development while authorization for attribution was pending. Its status remains `awaiting_attribution_review`. Subsequent authorization and formal outputs were added separately without overwriting the snapshot. The three `store.tar.gz` archives reside in `../cr_store_mando_v1`, `../cr_store_mando_v2` and `../cp2_6c_v1`. All 4,229, 4,229 and 93 members, respectively, were verified. The distribution retains compressed logs and formal archives. Local duplicate plain-text logs, unpacked files and test directories under `/tmp` were neither committed nor deleted.

For the 6c discrepancy, the raw extractions already differed by 252 versus 251 records before comparison keys were applied. Only the historical `[162, out, DEF]` in the inherited `Post` context was missing. The other 251 rows matched field by field. The underlying cause in SSA or inheritance construction remains unproven. Agreement between two production graph runs cannot establish that CP2 passed. Do not rerun the remaining files or the descending comparison to obscure the first mismatch. There were no downloads, installations, LLM calls or global solc changes. Cost was 0. Final check results appear in CHANGE_LOG §19.5. A local commit follows completion of the required records, with no automatic push.

The final `frozen_audit` passed, and `doc_check_v1` passed 9/9 checks. The v2 receipt and full SHA digests identify the final documents. The file `staging_check.json` records the first exact check of staged content. After adding the delivery inventory and seal, recheck all staged bytes and `diff --check` before committing. The authoritative package metadata counts from this batch’s baseline and frozen audit are 90 files for mando and 114 for production.
