# Local CP2.3 evidence (Codex, 2026-11-17)

This batch implemented PROMPTS r2.11 §4.4d, starting at HEAD `361772f74b28b4dce0ad094907dc3dbf27a17794`. Only `rules/environment.py` and `pipeline.py` changed among the 14 production files. New tests and fixtures cover syntax and encoding defects in version extraction. See CP2.3 in `../../CP2_REPORT.md` and §25 in `../../docs/CHANGE_LOG.md`. This directory leaves earlier evidence intact and imports no review scripts.

| Evidence | Contents |
|---|---|
| `baseline.json` | Initial tracked files, previous result members, source files, environments, solc, DFG references and document byte counts |
| `reproduction*` | Pre-change comparisons of 6 CLI rejections and 9 successful solc/production D3 cases, including invocation records |
| `code_change_summary.json`, `reuse_sources.json` | Changed functions and line counts, plus source SHA digests for frozen algorithms and drivers |
| `development_issues.json` | Documentation and handling of the earlier replacement of the initial seal by the final seal_v2 |
| `pytest_*.json` / `.log.gz` | Production 607/6, mando 167/446, DFG 2653 passed with 9 existing warnings |
| `test_evidence_*.json.gz`, `equivalence.json` | Equivalence on 846 inputs plus 28 fixtures in each environment. The 8 fixtures unparseable by the previous procedure are explicitly listed. |
| `probes.json`, `cli_probe_stores.tar.gz` | Actual CLI results for 9 successes and 1 expected rejection. The lossless archive contains 58 members. The audit required no recompilation. |
| `regression_plan/acceptance/regression` | Same arguments as v3, 846 individual checks, 843 byte-identical graphs and 3 known failures |
| `cr_store_mando_v5_archive_audit.json` | Readback of all 4,229 v5 member hashes, with tar SHA `de29da390672b53d185c920bb994cbcee62b6dd53fd76510d952c92880d2c622` |
| `runtime.json`, `frozen_audit_v2.json` | Actual versions and final integrity audit |
| `doc_check_v*`, `delivery_inventory/seal` | Mandatory documentation checks and exact delivery identities for this batch |

The execution drivers restrict writes to this directory and reject overwrites. The `reproduction`, `probes` and `regression` stages of `launch_phase` respectively reproduce the previous defect, audit passing tests in read-only mode and perform one new full regression. The script `reproduce.py` explicitly requires the previous production file hashes and was no longer run after implementation. The `run_checks` driver uses isolated temporary directories. The complete sealed probe store is distributed in the tar archive, eliminating any long-term dependency on temporary directories.

Full commands appear in CP2_REPORT and the invocation and pytest JSON records. The original logs and unpacked v5 files remain local. Delivery adds only listed files and leaves earlier untracked files intact. Local acceptance was complete, pending independent review. CP3 was not executed, and 6c was not replayed. There were no installations, downloads, LLM calls, training or global solc operations. Cost was 0.

The initial `frozen_audit.json` records a single failure caused by counting 6 manually created test seals with empty fingerprints as actual CLI seals. See `test_seal_diagnosis.json` and the retained `audit_frozen_initial.py` for provenance. The final `frozen_audit_v2.json` explicitly verifies the manual seals’ identity and checks 3 actual CLI seals. All checks passed without changing production code or acceptance criteria. See the final note in CHANGE_LOG §25.

The original `evidence_seal.json` preserves the documentation snapshot before initial staging. After the extra blank line at the end of the new v5 README was removed and the correction documented, `evidence_seal_v2.json` and `delivery_seal.json` bound the final file list. The initial staging whitespace check is in `staging_attempt1.json`, and the final documentation check is in `doc_check_v3`.
