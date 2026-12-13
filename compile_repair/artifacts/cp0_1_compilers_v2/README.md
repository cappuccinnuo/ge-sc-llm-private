# cp0_1_compilers_v2 | CP0.1 C follow-up compatibility checks for 501 combinations (modified by Codex)

On 2026-11-13, starting at 3742fb75e535b5517ded58659e78737a01b51000, a new plan was derived from the 496 combinations in the original `compatibility_plan.json` under PROMPTS r2.5 §4.2c. No installation or download occurred. The compilers, fixtures, original plan and failure record remained unchanged.

## Plan and results

- The 501 combinations comprised 491 positive cases under default settings, 5 negative controls under default settings and 5 positive controls with explicit settings. Checks for uniqueness, ascending version order and counts passed (`compatibility_plan.json`).
- All 501/501 outcomes matched expectations. In 496 positive cases, solc returned 0 and D3 passed. The 5 negative controls failed as expected without invoking Slither. Results and fingerprints matched individually for all 224 previous successes (`compatibility.json`).
- Under default settings, four 0.8.24 Cancun probes returned 1 and one 0.8.26 probe using a custom error in `require` returned 2. The invocation records contain the error messages. The corresponding positive controls used `--evm-version cancun` (4 cases) and `--via-ir` (1 case). Slither received the identical settings.
- Wall time was 28.131 seconds. Cumulative time was 3.007 seconds for solc and 7.225 seconds for Slither. There were no automatic retries or unexpected failures (`compatibility.json`).
- The 501 combinations cover the 59 newly installed versions. Every per-version plan was completed. All 92/92 trusted versions in the official 0.4.12–0.8.38 snapshot are installed. The remaining 33 versions retain their previous evidence. This batch does not establish exhaustive validation of all versions and syntax (`coverage.json`).

## Files and reproduction

`compatibility_plan.json` records the pre-execution plan and source hashes. The executed script is in `compatibility_command.txt`. All actual commands, input and binary SHA digests, options, exit codes, diagnostics and timings are in `compatibility_invocations.jsonl`. The nodes and fingerprints of 496 combinations are in `compatibility_node_facts_v2.jsonl.gz`. Results by combination and version are in `compatibility.json`, and `coverage.json` defines the scope of coverage. The lossless archive `compatibility.stderr.log.gz` preserves the raw diagnostics. See `../cp0_1_env_v2/log_compression.json` for SHA and decompression checks. The original logs were retained locally.

See `../cp0_1_env_v2/README.md` and subsection 4 of the CP0_1_REPORT follow-up to C for the complete commands and order. Both production runs and the 20-file regression check must pass before executing all 501 combinations from the beginning. The exclusive output creation modes x/xb prevent overwriting an existing batch. The trusted compilers come from the previous cp0_v2 list and the cp0_1_compilers_v1 supplement. The original authorization, official index and dual-hash chain were reverified. No new trust file was created.

## Acceptance and scope

No residual object addresses or recomputed hash discrepancies were found in the node archives (`../cp0_1_env_v2/archive_audit.json`). All module test runs in both environments and the mando DFG test run were completed. See `../cp0_1_env_v2/test_summary.json`. The report and required records were updated together. Local commit followed successful doc_check and frozen-file audits. The work awaited review before CP1. Neither automatic selection of compiler settings nor source repair rules were implemented. The cost was USD 0.
