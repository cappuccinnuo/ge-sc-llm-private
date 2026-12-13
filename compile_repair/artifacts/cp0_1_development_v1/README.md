# CP0.1 A | Development, tests and requests awaiting approval (modified by Codex)

This directory records development evidence for Part A of PROMPTS r2.3 §4.2b. The adjacent `cp0_1_v1/` directory contains the formal revalidation results. See `../../CP0_1_REPORT.md` for the complete account. Earlier CP0 artifacts and reports remain read-only.

| File | Purpose |
|---|---|
| `baseline.json` | Starting HEAD, 354 frozen code references, SHA-256 hashes of previous module files, documentation append offsets, environment and global solc state |
| `api_probe_solc_*.json`, `api_probe_slither_*.json` | Pre-implementation checks of the actual 0.4.12/0.8.0 APIs, including legacy and compact ASTs and the compilation_units attribute |
| `fixture_results.json` | Six actual compilation and Slither results collected from the final module test temporary directory, including the 0.4.11 negative control |
| `pytest_toolchain_v1.log/json` | First-run results for 37 targeted tests |
| `pytest_compile_repair_v1.log/json` | Commands, exit codes and elapsed times for all 55 module tests |
| `pytest_dfg_v2_v1.log/json` | Frozen DFG v2 regression suite with 2653 passed and 9 warnings. Execution partly overlapped with A3. |
| `a3_run.log/json` | Full command, progress and process exit code for `revalidate-cp0` |
| `environment_installation_request.json` | Detailed D16/B request awaiting approval. No new environment, download or installation. |
| `compiler_installation_request.json` | The 59 exact D18/C versions, official SHA-256 and Keccak-256 hashes and URLs. No downloads or installations. |
| `development_notes.json` | WSL file editing issue and resolution, with an outstanding check on the transient probe's version boundary |
| `final_audit.json` | Final checks of code, inputs, earlier evidence, run artifacts and environment invariants |
| `doc_check_v*.log/json` | Per-file UTF-8 and Chinese text checks. The tool's process exit code alone is insufficient. |
| `artifact_index.json` | Files explicitly archived here and their SHA-256 hashes. The pytest temporary tree was retained locally and excluded from wholesale submission. |

`cp0_1_v1/revalidation.json` contains the A3 report by file. The `invocations.jsonl` file records every direct solc and Slither call. The `cross_version.jsonl` file contains all cross-version differences, including length for diagnostics only. Complete node records are stored in `node_facts_v2.jsonl.gz` for comparison in B after approval. The `seal.json` record binds these files. The node records serve only as verification evidence. No data were written to the CP2 graph store in this phase.

All tests and compilations used the existing mando environment with Python 3.7.12, Slither 0.8.0, crytic-compile 0.2.4, OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. Both requests awaiting approval have a cost limit of USD 0. The pending status must remain unchanged until approval. PROMPTS explicitly requires pausing B and C. Once the code and documentation checks for A are complete, commit locally without pushing.
