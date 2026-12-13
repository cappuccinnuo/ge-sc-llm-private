# CP0.1 C | Installation of 59 versions verified, compatibility checks halted at the first mismatch (modified by Codex, 2026-11-13)

Installation for this batch began only after all checks in `B_acceptance.json` passed. All 59 official solc binaries passed SHA-256, Keccak-256 and `--version` verification. The installation covers 92/92 supported versions in the 0.4.12–0.8.38 snapshot. The total of 96 includes four previously installed older versions retained as negative controls. The original trusted compiler manifest, existing files under `~/.solc-select` and global selection remained unchanged. Neither `solc-select install` nor `solc-select use` was run.

| Evidence | Contents |
|---|---|
| `authorization.json` | The 59 versions approved by the user, official URLs, both hashes, the USD 0 cost limit and the B acceptance prerequisite |
| `installation_invocations.jsonl`, `installation_summary.json` | 59/59 verified, 722168656 bytes, 335.193 seconds |
| `trusted_compilers_addition.json` | Supplemental trust manifest bound to the authorization, the B acceptance check and the original official index |
| `coverage.json` | Coverage of the official snapshot at installation time. The pending status reflects that point in time. The subsequent compatibility and final status records take precedence. |
| `compatibility_plan.json` | 496 applicable combinations in a fixed order with default options and a stop at the first unexpected result |
| `compatibility_invocations.jsonl`, `compatibility_node_facts_v2.jsonl.gz` | Evidence from direct solc and Slither invocations and the corresponding nodes |
| `compatibility.json`, `final_status.json` | 224 passed, 1 failed, 271 unexecuted, with the full remaining list and status by version |
| `installation_command.txt`, `compatibility_command.txt` | Exact source of the one-time commands. Existing directories must not be reused or overwritten. |
| `seal.json` | SHA-256 digests of the evidence for this batch |

The first failure involved 0.8.24 and `tests/fixtures/features/h0824_blob.sol`. The solc exit code was 1, with an undeclared identifier error at `blobhash(0)`. Slither was never invoked. All applicable combinations passed for 45 new versions. For 0.8.24, 12/18 ran (11 passed and 1 failed). The 13 new versions from 0.8.25 through 0.8.37 remained untested. See Section C of CP0_1_REPORT and Section 11 of CHANGE_LOG. Stage C did not pass, so CP1 could not begin.

Under the stopping rules in the user instructions and PROMPTS, the probes, lower version bounds, EVM parameters and acceptance criteria remained unchanged. No automatic retry occurred. The sole recommendation for the next step was to review the versions introducing the syntax and the EVM settings. Any change requires prior consultation with the user and confirmation before proceeding in a new batch. Preserve this directory as the original failure record. Successful installation alone does not establish validation of all features or graph semantics.

The following equivalent command documents the compatibility run for review. It does not authorize rerunning the existing batch.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
env PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B - < compile_repair/artifacts/cp0_1_compilers_v1/compatibility_command.txt
~~~

The cost was USD 0. There was no LLM use, training or out-of-scope download or installation. See `cp0_1_env_v1/frozen_audit.json` for evidence that prior inputs and existing compilers were unchanged.

**Final archival note.** The initial sealing snapshot remains in `seal.json`. After the final staging check was added, `seal_v2.json` became the authoritative file list and checksum record. Three whitespace warnings in the raw Slither stderr were retained without trimming. See `cp0_1_env_v1/final_staging_audit.json` for the scope of the checks and the original diagnostics. The complete list of committed files is in `file_inventory_v2.json`.
