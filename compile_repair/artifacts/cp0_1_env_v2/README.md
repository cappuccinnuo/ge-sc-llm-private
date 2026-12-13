# cp0_1_env_v2 | CP0.1 C follow-up on production determinism and regression testing (modified by Codex)

The procedure followed PROMPTS r2.5 §4.2c on 2026-11-13, starting at 3742fb75e535b5517ded58659e78737a01b51000. No new environment was created, nothing was downloaded or installed, and no existing batch was overwritten. The production tool versions from B were retained at 0.11.6/0.4.2 (Python 3.10.21). Regression testing used mando 0.8.0/0.2.4 (Python 3.7.12).

## Results and evidence

| Acceptance check | Expected and observed results | Evidence under artifacts |
|---|---|---|
| Two production compilation and D3 runs | Each run yielded 846 solc exits with code 0 and 843 D3 passes on the same files. The other 3 cases produced the same 0.4.24 AssertionError as in B. | `cp0_1_env_v2/production_run1.json`, `production_run2.json` |
| Fingerprints across runs | File-level node_facts_v2_sha256 values matched for 843/843 files. Each run produced 110,996 nodes in successful cases. | `production_run2.json` counts |
| Comparison with the B archive | 839 successful files matched case by case. Each of the 4 files identified in review differed in only 1 IR line. Type, offset, ordinal, length and declaration kind remained unchanged. | The changed field in both `production_run*.json` files and `cp0_1bc_review_v1/ir_object_repr.json` |
| Residual addresses and archive hashes | Across 2,208 groups in four new archives, 0 occurrences of `object at 0x` remained and 0 recomputed fingerprints differed from archived values. | `cp0_1_env_v2/archive_audit.json` |
| Sampled mando regression | `Random(0).sample(...,20)` after sorting by SHA-256. All 20/20 passed D3 and matched the A fingerprints, with 3,267 nodes and 0 normalization substitutions. | `regression_sample_plan.json`, `regression_sample.json` |
| Compatibility plan and execution | 496 original combinations + 5 positive controls with explicit settings = 501. All 501/501 met expectations, with 0 unexecuted. Versions ran in ascending order without automatic retries. | `cp0_1_compilers_v2/compatibility_plan.json`, `compatibility.json` |
| Positive cases under default settings | 491/491 returned solc exit code 0 and passed production D3. | `compatibility.json` counts |
| Negative controls under default settings | Four 0.8.24 Cancun probes returned 1 and one 0.8.26 custom-error `require` probe returned 2. Diagnostics matched r2.5. None invoked Slither. | `compatibility_invocations.jsonl`, `archive_audit.json` |
| Positive controls with explicit settings | Four cases used 0.8.24 with `--evm-version cancun` and one used 0.8.26 with `--via-ir`. All 5/5 returned 0 and passed D3. Slither recorded the same settings. | `compatibility.json` results |
| Previous successes | All 224/224 results, input and compiler identities, node contents and fingerprints matched the original C run. | `compatibility.json` previous_224_equal |
| Scope of coverage | 92/92 trusted versions in the supported 0.4.12–0.8.38 snapshot were installed. The matrix covered the 59 newly installed versions, completing 59/59 per-version plans. | `cp0_1_compilers_v2/coverage.json`, `compatibility.json` per_version |

## Files

- `baseline.json`, `implementation_audit.json` and `frozen_audit.json` record initial identifiers, checks of the CP0 projection, syntax and fixtures, and the final frozen-file audit.
- `production_command.txt`, `production_run1/2.json` and their associated `invocations.jsonl` and `node_facts_v2.jsonl.gz` files record two runs in independent processes. Each file was checked immediately, with a stop at the first anomaly.
- `regression_sample_plan.json`, `regression_sample.json` and the associated invocation and node archives document sampling with Random(0) after SHA sorting and the comparison of each group.
- `archive_audit.json` records independent recomputation of all node archive hashes and checks for residual object addresses.
- `run_checks.txt`, `test_summary.json` and `unit_*/pytest_*.json/log` record complete test commands, exit codes, elapsed times and reasons for skips.
- `*.stderr.log.gz` and `log_compression.json` document lossless compression of raw diagnostics, SHA digests before and after compression and verification by decompression. Original `.stderr.log` files remain local to avoid duplicate commits.
- `doc_check_*.jsonl`, the corresponding invocation records, `file_inventory.json`, `seal.json` and `seal_hashes.json` document the checks, complete commit inventory and sealing hashes. The pytest temporary tree is excluded.

## Tests and reproduction

| Check | Observed result | Original log |
|---|---|---|
| New logic and layering (production / mando) | 27 passed in each environment | `unit_production.log`, `unit_mando.log` |
| Full module (production) | 506 passed, 6 skipped, 28.69 seconds | `pytest_production.log` |
| Full module (mando) | 83 passed, 429 skipped, 6.60 seconds | `pytest_mando.log` |
| Frozen DFG v2 (mando) | 2653 passed, 9 warnings, 181.50 seconds | `pytest_dfg.log` |

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
# Equivalent commands follow. All outputs use exclusive creation (x/xb) and reject overwrites.
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/production_command.txt").read(), "production_command.txt", "exec"))' production_run1
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/production_command.txt").read(), "production_command.txt", "exec"))' production_run2
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/production_command.txt").read(), "production_command.txt", "exec"))' regression_sample
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_compilers_v2/compatibility_command.txt").read(), "compatibility_command.txt", "exec"))'
# run_checks uses the corresponding installed interpreter, -x and a separate --basetemp. The corresponding JSON file records the complete argv.
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/run_checks.txt").read(), "run_checks.txt", "exec"))' pytest_production
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/run_checks.txt").read(), "run_checks.txt", "exec"))' pytest_mando
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/run_checks.txt").read(), "run_checks.txt", "exec"))' pytest_dfg
```

Reproduction requires a new empty batch directory and corresponding changes to the script's out/envout paths. Do not rerun sealed batches in place. The actual Windows invocation used a UTF-8 PowerShell here-string and `wsl.exe --cd` to enter this working tree and execute the same script text. No shell string concatenation was used for solc arguments.

## Stopping criteria and scope

The user explicitly requested r2.5 §4.2c and required an immediate stop if installation or downloads became necessary or a result departed from the acceptance criteria. Neither condition arose. There were no new authorization requests, installations, downloads of compilers, corpora or documentation, LLM calls, global solc changes or HGT training. The cost was USD 0. The conclusions of A and B, prior artifacts and the original C failure record are preserved. This step covered only the toolchain interfaces and validation. Automatically selecting settings based on errors, ascending version selection and the two-row settings table belong to CP1. Source rewriting in row 10 belongs to CP6. None of those features were implemented. The CP0.1 C follow-up passed local acceptance checks and still requires review before CP1 can begin.
