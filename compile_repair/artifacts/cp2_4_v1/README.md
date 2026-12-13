# cp2_4_v1 — acceptance of pragma comments and unterminated directive handling

Modified by Codex.

This batch followed PROMPTS r2.12 §4.4e. Previous batches were read-only. Only `environment.py` changed in production. The existing production and mando environments and 92 supported versions were used without installations or downloads. See CP2.4 in CP2_REPORT and CHANGE_LOG §27 for details. Local acceptance passed, pending independent review.

| File | Purpose |
|---|---|
| `baseline.json`, `environment_cp23.py` | Initial tracked-file, seal and environment hashes and a test-only snapshot of the original CP2.3 implementation |
| `fixture_sources.json`, `reuse_sources.json` | Source SHA digests for the three unmodified fixtures and reused drivers |
| `reproduce.py`, `reproduction.json`, `reproduction_invocations.jsonl`, `reproduction_cli/` | Pre-change reproduction. The two comment cases succeeded with direct tool use but were rejected by the previous CLI. Missing semicolons and unions produced identical messages. |
| `run_checks.py`, `pytest_*.json` / `.log.gz`, `test_evidence_*.json.gz` | Module and DFG test commands, logs and details for the two environments |
| `equivalence.json` | For each environment, 846 MANDO inputs and 35 readable fixtures yielded 1,762 identical complete plans. All 4 previously rejected inputs are listed. |
| `cli_acceptance.json`, `cli_acceptance_store.tar.gz` | Two positive and two negative cases from the original CLI tests. All 21 members were read back separately without rerunning the tests. |
| `runtime.json`, `development_issues.json` | Actual versions, issues handled during development and existing open issues |
| `audit_results.py`, `audit_frozen.py`, `code_change_summary.json`, `frozen_audit.json` | Read-only acceptance and integrity checks, production file counts and function changes |
| `write_documents.py`, `check_docs.py`, `doc_check_v*` | UTF-8 documentation generation and verification, with byte-prefix checks for earlier records |
| `evidence_seal.json`, `delivery_inventory.json` | Evidence and exact delivery inventory for this revision, excluding circular self-hashes |

Production recorded 622 passed/6 skipped, mando 181 passed/447 skipped and DFG 2653 passed with 9 warnings. The two CLI comment cases selected 0.8.0 and 0.5.0, respectively. Both met D3 without source changes. Missing semicolons and unions retained identical flags but distinct `error_first_line` values, with no tool calls. See `pytest_*.json` for original temporary directories and arguments. Neither full production compilation of the 846 earlier inputs nor 6c was executed this time.

See CP2_REPORT for the test reproduction commands. From the repository root set `PYTHONDONTWRITEBYTECODE=1`, `PYTHONNOUSERSITE=1`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` and the existing `TREE_SITTER_LIB_DIR`. Drivers refuse to overwrite outputs. Further runs require a new batch. The script `reproduce.py` requires the unmodified CP2.3 implementation. The current implementation fails its old-code hash check. Original files, temporary results and historical untracked files were retained.

Cost was 0. There were no LLM calls, downloads, installations, training, GPU lock operations or global solc selections. CP2.4 explicitly authorized the two semantic deviations documented in DECISIONS. No adjustments were made outside the plan.
