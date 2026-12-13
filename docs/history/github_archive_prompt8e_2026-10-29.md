# Prompt 8E on GitHub. Results and supporting records

Archived by Codex on 29 October 2026 in `cappuccinnuo/ge-sc-llm-private`, branch `dfg-v2`.

Commit `96aa742060cb4e9aad760ab57d4bc0bb6ebd577f` contained the code, tests, main report and three records. At the user's request, all 64 JSON and log files for Prompt 8E were archived, totaling 101,824,681 bytes (approximately 97.11 MiB). The [file manifest](github_archive_prompt8e_2026-10-29.json) provides paths, sizes and SHA256 digests.

The archive includes the name pool, 4,807 name mappings, the sealed protocol, 160 task–file semantic checks, P1/P2/P3 and keyword diagnostics, independent recalculation, the acceptance decision, test logs and implementation checks. Each file was below 16 MiB and retained its original bytes without compression. No new weights or feature NPZ files were added. Prior large weights, input graphs and assets from other stages were not uploaded again.

**Acceptance remained blocked.** Both access-control P2 checks and the overall P3 AUC failed their prespecified thresholds. Status remained `blocked_by_preregistered_leakage_gate`. There were zero formal HGT fits and 15 P3 diagnostic logistic regression fits. No new 170-fit plan was launched. Mappings, thresholds and prior experiments remained unchanged. The `acceptance_decision.seal` records the decision to stop and confers no authority to train.

The failed check against the older run list in `protected_before_docs.json` remains available. The correction in `protected_current_runtime.json` verifies the actual runtime digest after revision 8B.0. The historical `pushed=false` in `local_commit_receipt.json` describes the state before the push. Verify delivery by comparing remote and local HEAD hashes.

Implementation passed 2,678 tests. Archiving checked UTF-8 and JSON syntax, credential patterns, three seals, file hashes and staging scope. Neither training nor probes were repeated. Three documents were updated by appending only. WSL Git used a normal push to `origin/dfg-v2` without changing the original authors’ upstream repository.

The user planned the final experiment on a server with sufficient GPU memory. The local 4 GiB limit applies only to development. The server had yet to undergo acceptance testing.

## Reports and data

- [Prompt 8E report](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/dfg_v2/PROMPT8E_REPORT.md)
- [Probe summary](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8e_v1/probes/summary.json)
- [Acceptance decision](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8e_v1/acceptance/acceptance_decision.json)
