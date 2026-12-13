# cp1_1_v1 | CP1.1 local acceptance evidence (modified by Codex, 2026-11-14)

Work began at compile-repair@d4f4b48a2484591dc185b90475f775f6c9f5498d under PROMPTS r2.7 §4.3b. The changes addressed only path boundaries in command, safeguards for unsafe regression_6c working directories, per-input solc timeouts and sealing without Git. The previous CP0–CP1 formal runs were not repeated and their artifacts and conclusions remain unchanged. This directory rejects overwrites.

## Results and environment

Production used Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. The mando environment used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. Both used OMP/MKL=2. Production disabled user site-packages. All 96 trusted solc binaries were retained, including 92 within the supported range. Verification used the CPU. There was no training, GPU locking, LLM use, installation or download. Cost was 0.

| Acceptance check | Result |
|---|---|
| Module tests in both environments | Production 562 passed / 6 skipped, mando 128 passed / 440 skipped |
| Frozen DFG v2 | In mando, 2653 passed with 9 preexisting deprecation warnings. |
| Equivalence to prior argv | In each environment, all 846 MANDO items and 501 items from the C follow-up plan matched. Only commands were generated. The corpus was not recompiled. |
| Five path categories | Actual solc 0.5.17 passed 5/5 in each environment. |
| Timeouts | All 3/3 scenarios passed in each environment. The production batch continued, while trust errors still halted execution. |
| Without Git | Both actual subprocess scenarios recorded complete, code_commit=null and 14 valid implementation SHA digests. |
| CLI | 3 fixtures × 3 working directories = 9/9. Status, version, settings, key5, IR and flags were identical for each fixture across directories. |

The CLI made 12 preliminary solc calls and 9 Slither calls. Each case produced 10 nodes, totaling 90 marked original. The compat_05 fixture selected 0.5.0, the exact Cancun fixture selected 0.8.24 with `--evm-version cancun`, and the exact 0.4.10 fixture selected 0.4.12 after override. Input copy and original fixture hashes were preserved. File-by-file seal verification passed for all nine cases. This batch cannot establish that graph semantics are correct for every contract.

## Files and identities

| File | Contents |
|---|---|
| `baseline.json` | Starting HEAD, SHA digests of 28,331 tracked files, append boundaries in documentation bytes, 354 code_refs, 96 solc binaries and package metadata |
| `run_checks.py`, `pytest_*.json`, `pytest_*.log.gz` | Complete commands, environment, elapsed times, exit codes and log hashes for one test run, with losslessly compressed logs |
| `test_evidence_production.json.gz` / `test_evidence_mando.json.gz` | Dictionaries of raw JSON/JSONL text from the new tests, keyed by paths relative to the pytest temporary directory, with 43/9 entries respectively |
| `module_acceptance.json` | Readable summary of tests covering argv, paths, timeouts, batch boundaries and operation without Git |
| `run_cli_acceptance.py`, `cli_plan.json` | Provenance, SHA digests and expected outcomes for three source copies plus nine planned runs, stopping at the first unexpected result |
| `cli_invocations.jsonl` | Full argv, cwd, exit code, stdout/stderr and elapsed time for each CLI call |
| `cli_acceptance.json` | Individual acceptance checks, node projection hashes and case seal identities for nine combinations |
| `inputs/*.sol` | Three test copies created only for this batch. Exact pragma edits leave original fixtures unchanged. |
| `cwd/out2/*` | Nine independent production outputs including input copies, complete manifests, tool calls, nodes and original seals |
| `audit_frozen.py`, `frozen_audit.json` | Verification of frozen files, environment, history, implementation identities, file counts and permitted scope |
| `check_docs.py`, `doc_check_v*` | Mandatory UTF-8/CJK checks for six documents and command receipts |
| `seal.json`, `file_inventory.json` | SHA-256 hashes of artifacts and exact commit inventory, excluding self-reference to prevent cycles |

The original pytest logs remain local. The commit includes compressed logs and receipts, excluding duplicate plaintext and the temporary tree under `/tmp`. No earlier temporary directory was deleted and no existing case seal was changed. Verification scripts in this directory serve only as evidence. Production modules do not import them. See the CP1.1 section of CP1_REPORT and CHANGE_LOG §17 for the complete list of module changes.

## Reproduction

The exact test commands are in `pytest_*.json`. The three complete pytest commands from CP1_REPORT can also be used directly. Existing evidence must be preserved. To replay the CLI, create a new evidence directory at the same level. The following directory name must be unused.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
mkdir compile_repair/artifacts/cp1_1_replay_v1
cp compile_repair/artifacts/cp1_1_v1/run_cli_acceptance.py compile_repair/artifacts/cp1_1_v1/baseline.json compile_repair/artifacts/cp1_1_replay_v1/
env PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp1_1_replay_v1/run_cli_acceptance.py
```

The script creates out/out2 in the new directory to establish a genuine pair of sibling directories sharing a character prefix. It uses the repository root, / and out as working directories. Each new case seal records the code commit and per-file SHA digests. Earlier report figures cannot substitute for new runs. The command is provided only for reproduction. No additional replay occurred in this phase.

## Stopping criteria and scope

After CP1.1 acceptance, the changes were committed locally under the recording rules pending independent review. CP2 was not run and no automatic push occurred. The `||` pragma and lack of a timeout for in-process Slither remain for CP3. D19 is unchanged. See CHANGE_LOG §17.5 for the final receipts and conclusions from the precommit frozen-file, doc_check and staging checks.


**Lossless delivery archive addendum (modified by Codex).** The initial staging inventory comprised 123 files. Content SHA verification passed, but `git diff --cached --check` returned 2. In three exact 0.4.10 cases, line 3 of `pragma_overridden.sol` consisted of equal-length padding spaces required by the design, triggering the trailing whitespace check. Removing these spaces would alter byte offsets and existing case seals. Following the CP1 delivery procedure, the 84 files from nine CLI outputs were packaged losslessly in `cli_cases.tar.gz`. All 84/84 members matched the original SHA-256 digests and lengths on readback. The original files and nine case seals remain unchanged locally. Git checks were not relaxed. The CLI was not rerun. The production storage format is unchanged.

The CLI archive has SHA-256 digest bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b and size 95,681 bytes. The `archive_audit.json` file lists its members. The `cwd/out2/*` paths above now denote archive members, superseding the earlier delivery description of committing the original directory tree. Initial versions of `seal.json`, `file_inventory.json` and `final_validation.json` retain their original bytes as snapshots of the prepackaging stage. The six documents at that stage are in `prepackaging_documents.tar.gz`, with hashes matching the initial documents exactly. The authoritative delivery records are `delivery_seal.json` and `delivery_inventory.json`, which bind the final documents and both archives. The initial snapshots must not be treated as the final commit inventory. The failure record is `staging_failure.json`. The raw directory remains local without deletion or a duplicate commit.

The archive description was added to CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER and this batch README. Appended records respect the historical byte boundaries. Both doc_check_v1 and doc_check_v2 passed 6/6. After adding the archive note, the same six targets were checked again and new receipts saved. The exact staging scope and formatting were then rechecked before local commit. The successful compilation, test and CLI results remain valid.
