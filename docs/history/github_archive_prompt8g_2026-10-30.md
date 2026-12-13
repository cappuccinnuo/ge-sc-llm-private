# Prompt 8G on GitHub. Results and supporting records

Archived by Codex on 30 October 2026 in `cappuccinnuo/ge-sc-llm-private`, branch `dfg-v2`.

Commit `68e6ce122a06bb4b6003b875a9a8817583852de7` contained the implementation, 83 new tests, the report, README and three records. At the user's request, all 349 text artifacts were archived, totaling 118,831,490 bytes (approximately 113.33 MiB). The [file manifest](github_archive_prompt8g_2026-10-30.json) records file sizes and digests.

The archive contains spelling mappings for 256 source identities, dependence and projection checks for 384 task–file pairs, recovery of 36 synthetic nodes, the frozen probe plan, out-of-fold predictions, role-specific AUC values and keyword baselines. It also includes all feature manifests, receipts for complete and interrupted model assembly, the unauthorized 170-fit plan with its seal and templates, test logs, independent audit scripts and results, cleanup records and the local commit receipt. All files retained their original bytes. The largest occupied approximately 11.47 MiB, so no compressed substitute was needed.

Eight feature NPZ files totaling 2,977,008 bytes (approximately 2.84 MiB) remained local. The manifest lists their hashes and paths under `excluded_local_feature_files`. Original graphs, tokenizer assets and earlier step-zero initializations were outside this new archive. The source code can generate features, but a clone still requires those inputs. Untracked data from other stages were excluded. No model or input was removed or modified.

Read-only verification covered the plan and seal, all 384 semantic records, 256 sources, six module hashes, feature and model references, and 322 earlier 8F artifacts. UTF-8, JSON and common credential-pattern checks passed. The implementation had passed 2,796 tests. No probes, forward passes or training were repeated. Formal HGT fits remained at zero and P3 diagnostic logistic regression fits on CPU remained at five. All 170 entries retained `execution_authorized=false`. Labels, seeds, execution location and executor integration remained open.

The historical `pushed=false` value in `local_commit_receipt` refers to the time of issue. Confirm the current push by matching local and remote HEAD. The code and archive were consecutive commits. Existing seals were preserved. Three records received append-only updates. Staged blobs were checked individually against the manifest without staging the entire repository.

Direct DNS resolution in WSL failed. The Windows proxy listened only on `127.0.0.1:7897` and was inaccessible directly from WSL. The transfer used Windows Git, the existing Windows proxy and WSL `gh auth git-credential` with command-local settings. No global configuration or exposed credentials were involved. Git Bash initially converted `/usr/bin/gh` into a Windows path. Invoking the existing `gh` command resolved authentication. Remote revision `62b73866` was an ancestor of local HEAD. No branch protection rejection occurred. A normal push targeted only the user's `origin/dfg-v2` and left the original authors’ upstream repository untouched. Verify completion against the actual remote hash.

The user planned to run the entire final batch on a server with sufficient GPU memory. Local development was limited to 4 GiB. The server was untested and the two sets of scores must remain separate. Successful archiving grants no authorization to train and establishes no new HGT results.

## Reports and data

- [Prompt 8G report](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/dfg_v2/PROMPT8G_REPORT.md)
- [Execution instructions](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/dfg_v2/benchmark_v2/PROMPT8G_README.md)
- [Plan without execution authorization](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/plan/plan.json)
