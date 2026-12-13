# Prompt 8F on GitHub. Results and supporting records

Archived by Codex on 29 October 2026 in `cappuccinnuo/ge-sc-llm-private`, branch `dfg-v2`.

Commit `9ab9080a886dfcb2cd604807d9572cf463d44989` contained the code, tests, main report and three record documents. The user requested publication of all 322 JSON files, logs and source snapshots for Prompt 8F. The [file manifest](github_archive_prompt8f_2026-10-29.json) identifies each path, size and SHA256 digest. The total was 18,097,340 bytes (approximately 17.26 MiB).

The archive covers naming decisions for 256 source identities, three rounds of semantic checks, evidence of blocked synthetic-node projections, the fixed policy, manifest and seal, final acceptance decision, test logs, source snapshots, integrity and cleanup records, and the local commit receipt. Each file was below 1 MiB. No compression was necessary. No weights, feature NPZ files or untracked files from other batches were added.

The status remained `blocked_by_binding_or_semantic_gate`.

| Unit | Total | Passed | Whole-file binding fallback | Projection blocked |
|---|---:|---:|---:|---:|
| Source identity | 256 | 87 | 159 | 10 |
| Task–file reference | 384 | 132 | 233 | 19 |

The N-anon benchmark was incomplete for training. There were zero formal HGT fits and zero diagnostic classifier fits. P2, P3, new feature encoding and the 170-fit plan were not executed. The acceptance seal records a decision and cannot serve as a training plan.

Implementation passed 2,713 tests. The archive checks covered formatting, common credential patterns, seals and provenance, final runtime code hashes, earlier 8E artifacts and staged blobs. Analysis, probes and training were not repeated. Corrections to the development checker and logs of the temporary-directory setup failure are preserved. Earlier module revisions referenced by receipts can be reconstructed from `implementation_snapshots`. The historical seals are unchanged. The `pushed=false` field in `local_commit_receipt` records the state at creation.

Three records received append-only updates. Formal results were preserved byte for byte. WSL Git used a normal push to `origin/dfg-v2` without writing to the authors’ upstream repository. Compare remote `refs/heads/dfg-v2` with local HEAD to confirm completion.

The user planned the final experiment on a server with sufficient GPU memory. The local 4 GiB limit applied only to development. The correctness issue was independent of GPU capacity. Server acceptance had yet to be tested.

The full `git diff --check` detected trailing spaces in the earlier pytest failure log `v2_tests.log`. Its bytes were preserved for hash integrity. Separate checks passed for documents and source snapshots. No formatting exceptions were applied to code or documentation.

## Reports and data

- [Prompt 8F report](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/dfg_v2/PROMPT8F_REPORT.md)
- [Final semantic checks](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/semantic_final/summary.json)
- [Acceptance decision](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/acceptance/acceptance_decision.json)
