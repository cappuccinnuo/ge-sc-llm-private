# CP0 continuation evidence

Modified by Codex on 2026-11-12 (America/New_York). This directory records development and acceptance checks for the continuation of CP0 under PROMPTS r2.2 after the user approved installation. The formal survey results are in `../cp0_v2/`. The original stopping state in `../cp0_v1/` remains unchanged.

- `baseline.json`, `pull.json`, `merge_start.json` and `merge_resolution.json` record the initial local commit, documentation byte counts and evidence of the upstream merge. Upstream r2.2 and the local CP0 checkpoint had diverged. No history was forcibly overwritten.
- `compatibility_installation_request.json` details the request for ten boundary-probe versions. The user's verbatim approval, versions, cost limit and binary verification results are in `../cp0_compatibility_install_v1/`. The separately approved 0.4.17 is recorded in `../cp0_compiler_install_v1/`. The `trusted_compilers_addition.json` files in these directories are independent supplemental trust manifests. The 6c manifest is unchanged.
- `development_issues.json` documents development issues and resolutions. The small-sample directories `../cp0_matrix_smoke_v1/` and `../cp0_matrix_smoke_v2/` preserve the failure and the corrected results without overwriting the first run.
- `tests_*.json` and the corresponding `.log` files record test commands, exit codes and elapsed times. The `survey_cp0_v2.*` files record formal commands and logs. The `freeze_audit_*.json` files record checks of source, frozen code and environment invariants.
- The pytest temporary directories remained local. Git received only the explicitly listed JSON files, logs and records from actual dual-compiler D3 probes. Binaries were installed in the existing solc-select directory and excluded from the commit.

All network retrieval used the existing proxy with no direct fallback. No Python packages were installed or upgraded. The global solc selection remained unchanged. The download cost limit was USD 0. No LLM was called and no HGT training was started.
