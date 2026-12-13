# cp0_1c2_review_v1 | CP0.1 C follow-up review evidence (Claude, 2026-11-14)

The review covered `compile-repair@08337158`, Codex's CP0.1 C follow-up in `core/model.py`, `toolchain/solc.py`, `toolchain/slither.py`, `tests/test_settings.py` and `tests/test_production.py`, with artifacts in `artifacts/cp0_1_env_v2/` and `cp0_1_compilers_v2/`. This directory contains independent review evidence only. The files are outside the production code.

## Environment

The review reused the earlier Slither 0.8.0 (Python 3.8.20 and crytic-compile 0.2.4) and 0.11.6 (Python 3.12.13 and crytic-compile 0.4.2) environments. Versions 0.4.11–0.8.38 of solc came from GitHub `solc-static-linux` releases. The SHA-256 hashes for 0.8.24–0.8.27 match the official solc-bin index (`cp0_1bc_review_v1/solc_0824_0827_SHA256SUMS`). Local paths in the output were replaced with `<repo>` and `<scratch>`.

## Files

| File | Contents |
|---|---|
| `verify_c2.py` / `verify_c2.json` | Independent recomputation of acceptance figures from both production runs, the B and A archives, the regression sample and compatibility artifacts. Each production archive group was compared with Claude's independent 0.11.6 run in `cp0_1_review_v1` after applying the same normalization to object addresses. Separate verification of the seal during review confirmed matching SHA-256 hashes for 41 + 8 artifacts, 9 implementation files and 7 documents. |
| `settings_e2e.py` / `settings_e2e.jsonl` | Direct calls to Codex's `compile_file(settings=…)` and `run_slither(profile="production")` in Claude's 0.11.6 environment, covering default failures, successes with explicit settings, successful lower-bound versions under defaults and rejection of options outside the allowlist |
| `c0411.sol`, `github_0411_cwd.jsonl`, `old_mapping.py` | Filename mapping for solc 0.4.11 (GitHub static build) under four working directories on Slither 0.8.0 and 0.11.6 |

## Findings

1. **All figures for the follow-up to C were reproducible** (`verify_c2.json`).
   - Each production run contained 743 distinct source records after SHA-256 deduplication of 846 files. Node contents and fingerprints matched for 743/743 records. All 1,486/1,486 archived fingerprints matched recomputation. The archives contained 0 residual object addresses. Successful cases had 99,716 nodes (110,996 counting all 846 files).
   - Comparison with B yielded 739 exact group matches. Four files matched only after the same normalization of object addresses in B. They were exactly the four listed in `cp0_1bc_review_v1/ir_object_repr.json`. No other differences were found.
   - After normalization, key5 and ordered IR matched Claude's independent 0.11.6 run exactly for 740/740 successful files.
   - The mando regression sample matched the A archive for 20/20 files.
   - The 501 compatibility combinations included all 496 original combinations preserved individually plus 5 positive controls with explicit settings. Of 501 solc calls, precisely the 5 negative controls exited with nonzero status. Their error text matched r2.5 Section 1.8 (the 0.8.26 diagnostic line included the `std::exception::what:` message). All 496 Slither calls passed D3, including 5 with explicit settings. All 224 earlier combinations matched.
2. **The settings path worked end to end** (`settings_e2e.jsonl`). Codex's code in Claude's environment failed under default settings on 0.8.24 (`Function "tload" not found.`). With `--evm-version cancun`, the exit code was 0, D3 passed and Slither recorded identical settings on the solc platform. The same held for 0.8.26 with `--via-ir`. Versions 0.8.25 and 0.8.27 passed by default. The option `--optimize` was rejected. When `solc_args` is supplied, crytic-compile 0.4.2 still appends `--allow-paths` (source lines 582–598), preserving import resolution beyond single-file inputs.
3. **Code review.** The settings allowlist, preservation of order, rejection of settings by regression_6c, inclusion of the what line in crash diagnostics, object address normalization and D3(a) failure on residual addresses all conform to r2.5 Section 4.2c. The CP0 projection is unchanged.
4. **The evidence supporting the 0.4.12 lower bound depends on the working directory, an effect observed only on Slither 0.8.0** (`github_0411_cwd.jsonl`). For the same 0.4.11 contract, Slither 0.8.0 lacked filenames for 5/5 nodes when run from the repository root or the file's directory and for 0 nodes when run from `/` or an unrelated directory. Slither 0.11.6 had 0 missing filenames and passed D3 in all four directories. The 0.4.11 negative control in the user's CP0 records (0.8.0) lacked filenames, consistent with the first case. Existing evidence cannot determine whether the production toolchain (0.11.6) still needs the 0.4.12 lower bound. This requires measurement in the user's environment using official solc-bin builds. The lower bound remains unchanged pending those measurements.
5. **Required revision to the CP1 plan.** The r2.5 small-sample acceptance criteria for CP1 require the same versions as predicted in CP0 Section 4 and zero D3 failures. Those expectations were derived with Slither 0.8.0 and 37 compilers. CP1 uses production 0.11.6 and 92 compilers. Newly installed lower versions may change the selection. Three reentrancy contracts with pragma `^0.4.0` failed under production Slither on 0.4.24. Whether this occurs for other 0.4 candidates remains unmeasured. The same outcome is expected because `.call` returns only a bool throughout 0.4, but CP1 must record the evidence. Acceptance must use a comparison that accounts for the causes of differences.

## Reproduction

```bash
python3 -I verify_c2.py <repo> <cp0_1_review_0.11.6_batch_output_jsonl>
python -I settings_e2e.py <repo> <directory_with_solc-0.8.24..0.8.27>      # Slither 0.11.6 environment
(cd <working_directory> && python -I ../cp0_1_review_v1/port_probe.py <repo> c0411.sol <solc-0.4.11>)
```
