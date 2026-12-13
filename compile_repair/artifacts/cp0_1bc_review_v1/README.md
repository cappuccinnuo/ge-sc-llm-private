# cp0_1bc_review_v1 | CP0.1 B and C review evidence (Claude, 2026-11-13)

The review covered `compile-repair@33c23a3b`, Codex's CP0.1 B and C work on the production profile in `toolchain/slither.py`, `tests/test_production.py`, 19 feature fixtures, `artifacts/cp0_1_env_v1/` and `artifacts/cp0_1_compilers_v1/`. This directory contains independent review evidence only. The files are outside the production code.

## Environment

The review reused the Slither 0.11.6 environment from `cp0_1_review_v1` (Python 3.12.13 and crytic-compile 0.4.2). Versions 0.8.24–0.8.27 of solc came from GitHub `solc-static-linux` releases. Their SHA-256 hashes (`solc_0824_0827_SHA256SUMS`) match the official solc-bin `linux-amd64/list.json`. The 0.8.24 digest fb03a29a… matches the compiler in Codex's failure record.

## Files

| File | Contents |
|---|---|
| `floor_matrix.jsonl` | Compilation of 19 feature fixtures with the toolchain's `--combined-json` command under solc 0.8.24–0.8.27, filtered by each pragma's lower bound. Tests used default settings, with additional runs using `--evm-version cancun` on 0.8.24 and `--via-ir` on 0.8.26. |
| `settings_probe.py`, `slither_settings_0116.jsonl` | D3 evaluation of the same combinations with Codex's `node_facts` and `contract_coverage` on Slither 0.11.6, passing settings via `solc_args` |
| `ir_object_repr.py`, `ir_object_repr.json` | Counts of IR text containing Python object memory addresses in the node_facts_v2 archives |

Two additional checks on committed artifacts are reported below. The production archive was compared group by group against Claude's independent 0.11.6 run in `cp0_1_review_v1` (uncommitted output from `codex_d3_batch.py`). The trusted manifest for the 59 new compilers was checked against the official index using the method in `cp0_1_review_v1/check_install_request.py`.

## Findings

1. **The B figures were reproducible.** The production_invocations records contain 846 solc and 846 Slither calls, all with the production profile (0.11.6 / 0.4.2) and solc platform. D3 passed for 843 files. Exactly 3 files using 0.4.24 failed with AssertionError. There were 110,996 nodes. All 74 file hashes in seal_v2 matched, and the 846 intervals were identical across environments. Of the 843 successful files, 839 had identical key5 and ordered IR in the production archive and Claude's independent 0.11.6 run. Each of the remaining 4 had identical key5 values and a single differing IR text line (see finding 3).
2. **Codex switched production construction to `CryticCompile` + `Slither(crytic)`.** The results agreed with `Slither(path)` apart from the four textual differences described above, with 839/843 exact matches. This supports the change.
3. **Slither 0.11.6 IR text is nondeterministic.** Four files (expressions such as `this.balance - …` in 0.4.12 / 0.4.18) each contained one IR line with `<slither.core.solidity_types.elementary_type.ElementaryType object at 0x…>`. The address changes on every run, preventing reproduction of node_facts_v2 fingerprints for those files (`ir_object_repr.json`, with 0 occurrences in the 0.8.0 archive). The B acceptance checks only count IR differences and are unaffected. CP2 storage and regression checks require deterministic fingerprints, so this text must first be normalized.
4. **Halting C was correct. The cause was a design error by Claude.** The starting versions for probes in r2.4 indicated when the syntax was introduced without accounting for default compiler settings. The previous review tested only 0.8.38. Measurements in `floor_matrix.jsonl` established the following.
   - Four Cancun probes failed in solc 0.8.24 with defaults, namely h0824_blob (exit 1, `Undeclared identifier. Did you mean "blockhash"?`), y0824_blob_asm (`Function "blobbasefee" not found.`), y0824_mcopy (`Function "mcopy" not found.`) and y0824_tstore_asm (`Function "tload" not found.`). With `--evm-version cancun`, all returned 0 and passed Slither 0.11.6 D3. Cancun became the default EVM in 0.8.25 according to its official release notes.
   - With defaults on 0.8.26, h0826_require_error returned solc exit code 2 (`UnimplementedFeatureError`). With `--via-ir`, it returned 0 and passed D3. Custom errors in require were supported only by the IR pipeline in 0.8.26, with legacy pipeline support from 0.8.27 (official 0.8.26 and 0.8.27 release notes).
   - All applicable probes under default settings on 0.8.25 and 0.8.27 returned solc exit code 0 and passed D3 (16 + 17 combinations).
   - Codex left the compiler options and probes unchanged and stopped to report the issue, as required by Section 4.1.
5. **Design gap.** Some real contracts encountered during detection may compile only with nondefault settings. Examples include exact `pragma solidity 0.8.24;` with blobhash, or exact 0.8.26 with `require(condition, custom error)`. Changing compiler candidates cannot resolve such cases. Compiler settings must change while the source remains unchanged. The r2.4 version policy omits this dimension, which the CP1 environment strategy must address.
6. **Installation in C was correct.** The SHA-256 and Keccak-256 hashes of all 59 new compilers showed 0 differences from the official index. Coverage was 92/92 supported versions.

## Reproduction

```bash
python -I settings_probe.py <repo> <fixture.sol> <solc> "<solc_arguments>"
python3 -I ir_object_repr.py <node_facts_v2.jsonl.gz> ...
```
