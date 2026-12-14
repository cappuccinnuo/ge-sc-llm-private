# CP5.1 acceptance testing for compilation repair

The input commit was `5fe7671f`, and the protocol was PROMPTS r2.23. The original corpus, package releases and working copies used for execution are stored exclusively outside the repository. The production toolchain comprised Python 3.10, Slither 0.11.6, crytic-compile 0.4.2 and a fixed set of 92 supported solc versions. This batch was limited to CPU-based compilation and graph evaluation.

| Verification scope | Files |
|---|---|
| Scope of D24 and resumed downloads for 23 releases | `authorization.json`, `d24_tests.log` |
| TLS disconnection and offline verification of 167 releases | `download_remaining.jsonl`, `transport_stop.json`, `last_five_authorization.json` |
| Stopping points during WSL startup and one guarded run | `launcher_stop.json`, `launcher_health.json`, `launcher_authorization.json`, `guard_stop.json` |
| Explicit proxy configuration for 5 releases and final verification of 172 releases | `configured_five/authorization.json`, `configured_five/receipts.jsonl`, `download_summary.json`, `index_verification.json` |
| The 9,138 real-world units and data splits | `population.py`, `population.json`, `population.jsonl.gz` |
| Within-project candidates for two classes of real-world imports | `path_census.json`, `path_census.jsonl` |
| Sampling, trigger checks and inverse operations for the new file relocation operator | `moved_sampling.json`, `moved_plan.json`, `moved_triggers.jsonl`, `moved_inverse.jsonl`, `moved_summary.json` |
| Comparison of three rules on the development benchmark for missing packages | `package_dev_summary.json`, `package_dev.jsonl` |
| Procedures for verifying version selection, truncation and accepted bytes | `evaluate_units.py`, `evaluate_benchmark.py`, `evidence.py`, `driver_fixture_checks.json` |
| Three regression suites, original graphs and scope of production code | `suites/`, `final_suites/`, `mando_regression/summary.json`, `checkpoint_audit.json` |

Each line in `configured_five/receipts.jsonl` corresponds to one URL in the original manifest. The preregistration and empty receipts from the original run remain intact. The official index resides in `corpora/compile-repair-npm-cp5-v1/index/` alongside the working tree. Use `index_verification.json` to verify the 172 releases, 13,073 Solidity files and index digest. Release archives and extracted source files remain local.

The ground-truth graphs, compilation results for inverse operations and complete working copies of candidate library files are in `compile-repair-local/cp5_1_v1/`. Individual receipts record paths, SHA256 digests and observed status. The denominator for each operator includes failed cases. Version selection used only the development set. Data for the control with masked locked versions were collected after the rules were fixed.

See partial_ir_review.json for native SlithIR errors on the development set and their correspondence to three accepted graphs. The user's decision and the SHA256 digest of that review file appear in partial_ir_decision.json. All tables retain the established definition of D3.

The order, stopping point and original SHA256 digests of the initial segment of the development run are recorded in development_interrupt.json. The development_continuation/ directory contains the limited authorization, verification of the initial segment and a manifest of the eight subsequent items. The official development table comprises these two ordered segments.

The WSL startup failure, limited restart authorization, live network verification and dedicated worker process are documented in development_continuation/wsl_health_review.json, wsl_restart_authorization.json, recovery_summary.json and service_claim.json, respectively. Access to the complete list of Windows outbound exceptions requires administrator privileges. This round separately recorded the default blocking policy and empirical connectivity checks.

The stopping point of the first test run under the frozen policy is documented in evaluation_stop.json and frozen_suites/. Subsequent tests used the verified original grammar library. Separate stop flags and execution records are stored in test_environment_resume_v2/.

Use verify_moved_targets.py with existing receipts to verify import destinations for the file relocation operator. The file moved_path_outcomes.json records ground-truth paths, observed selections, graph metrics and outcome summaries for 400 units.

### Formal acceptance testing

The default rule was `oldest`, with K=21. In the real-world corpus, 5880/9,138 units passed D3. A total of 14 units reached the cap on compilation combinations. In the benchmark, 236/550 development units and 1004/2114 test units passed both compilation and D3.

| Contents | Files |
|---|---|
| Version selection, K and untruncated observations for individual units | `policy.json`, `policy_application.json`, `real_dev.jsonl` |
| Full benchmark and successful negative-control cases | `benchmark_summary.json`, `benchmark.jsonl`, `final_tables.md` |
| Real-world units, classifications and 73 reference cases with locked versions | `real_full.jsonl`, `real_masked.jsonl`, `external_summary.json` |
| Original bytes, import strings and receipts for each round | `*_provenance.json`, `invocation_seals.jsonl.gz` |
| Final code, tests and MANDO graph regression | `final_audit.json`, `test_environment_resume_v2/suites/`, `frozen_mando/summary.json` |
| Separate records of D3 and missing SlithIR | `partial_ir_review.json`, `partial_ir_decision.json`, `partial_ir_summary.json` |
| Timing of formal evaluation stages and batch sealing | `test_environment_resume_v2/stage_runs.jsonl`, `measurement_completion.json`, `seal.json` |

Git stores 5 large JSONL tables using lossless gzip compression. The SHA256 digests and byte counts before and after decompression appear in `record_archives.json`. To restore the original tables in a fresh checkout, run `python -B compile_repair/artifacts/cp5_1_v1/record_archives.py restore` from the repository root. This command restores only the local tables listed in the manifest and first verifies the bytes of existing files. Native compilation and analysis logs may contain expressions from third-party source code and are for local research only. The paths, lengths and SHA256 digests of individual local logs appear in `partial_ir_summary.json`.
