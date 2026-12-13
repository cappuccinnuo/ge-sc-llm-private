# cp2_review_v1 — independent review of CP2 (Claude, 2026-11-14)

The review covered `compile-repair@3dfb347d`, the CP2 implementation by Codex. The scope included `graph_facts` in `toolchain/slither.py`, `pipeline.py`, `cli.py`, `tests/test_graph.py` and the artifacts in `cr_store_mando_v1/`, `cr_store_mando_v2/`, `cp2_6c_v1/` and `cp2_development_v1/`. This directory contains independent review evidence separate from the production code.

## Environment

Claude used Slither 0.8.0 (Python 3.8.20, crytic-compile 0.2.4) and 0.11.6 (Python 3.12.13, crytic-compile 0.4.2). The static GitHub build of solc 0.5.0, SHA256 `c1bb15b5…`, was the same compiler used by 6c and the Codex replay.

## Files

| File | Contents |
|---|---|
| `verify_cp2.py` / `verify_cp2.json` | Independent checks after unpacking both production stores. The checks cover seals, statuses and versions, graph bytes, counts of nodes, edges and calls, misclassification of `LibraryCall`, dangling references and comparison of nodes against same-version archives in `cp0_1_env_v2`. |
| `if_edge_kinds.json` | Counts of outgoing edge types at every IF/IFLOOP node and a list of 86 anomalous nodes |
| `cp2rev_probe.py`, `legacy_fresh_process.jsonl`, `legacy_hashseed.jsonl` | Single extractions of `buggy_43.sol` with the frozen 6c extractor in fresh processes, comprising 5 default runs and 1 run for each `PYTHONHASHSEED` from 0 through 7 |
| `cp2rev_repeat.py`, `legacy_repeat_in_process.jsonl` | 10 consecutive extractions of `buggy_43.sol` in one process |
| `cp2rev_seq.py`, `legacy_sequence_87.json` | Extraction of the first 86 files followed by `buggy_43.sol` in one process in the order prescribed by the 6c replay plan |
| `cp2rev_prod_repeat.py`, `production_repeat_in_process.jsonl` | 10 consecutive extractions of `buggy_43.sol` in one process with the production toolchain (Slither 0.11.6), recording node and graph hashes and local writes at the disputed loop-condition node |

## Findings

1. **Production results were reproducible** (`verify_cp2.json`). The 4,228 file hashes in each store’s seal matched. There were 843 successes and 3 known Slither-side failures. Statuses and versions agreed for 846/846 inputs, and 843/843 `graph.json` files were byte-identical. All 110,996 nodes were `original`. The counts of 87,645 edges and 45,565 calls agreed with the Codex report. There were 0 misclassified `LibraryCall` instances and 0 dangling references in edges or calls. Results matched the same-version production archives in 842/842 cases. The remaining 1 case selected 0.5.5.
2. **Graph defect in the edge types of empty `if` bodies** (`if_edge_kinds.json`). In an empty conditional such as `if (!x.send(…)) {}`, Slither’s `son_true` and `son_false` refer to the same ENDIF node, which appears twice in `node.sons`. The implementation of `graph_facts` checks whether each target is `son_true` and labels both edges true. This affected 86 IF nodes in 40 files. The remaining 5,145 IF and 276 IFLOOP nodes were correct. The difference of 172 between 5,593 true and 5,421 false edges corresponds exactly to one extra true edge and one missing false edge at each of these 86 nodes.
3. **The 6c replay discrepancy arose from nondeterministic local write sets in Slither 0.8.0.**
   - The first extraction in each fresh process yielded 254 records in 5/5 trials. The disputed fact was an L1 DEF of `out` at the loop condition `i < 32` on line 162 in `MultiHashWrapper._combineMultiHash`. It appeared in all three contexts, `MultiHashWrapper`, `ProofHash` and `Post`.
   - In 10 consecutive extractions within one process, totals were 254, 254, 252, 252, 253, 254, 253, 253, 252 and 253. The combination of contexts in which the disputed fact appeared varied across runs.
   - After the first 86 files were processed in 6c order, the count was 252, with the disputed fact present only in `Post`, matching the 6c report. The Codex replay yielded 251, with the fact present in 0 contexts.

   The 6c report represents one sample from a nondeterministic process. The CP2 replay discrepancy does not indicate an error in this module or the replay procedure. The review observed dependence on process state but did not locate the internal root cause. Fresh processes with `PYTHONHASHSEED` values 0–7 gave unchanged results, indicating that string hash randomization was not responsible.
4. **The production toolchain was deterministic in these trials.** In 10 consecutive extractions of the same file in one process, Slither 0.11.6 produced identical `node_facts` and `graph_facts` hashes. The loop-condition node had an empty local write set in all three contexts. The condition `i < 32` itself does not write to `out`. Production storage does not use SSA local write sets.
5. **Implications for 6c (DFG v2).** The L1 reference facts in 6c derive from local write sets in Slither 0.8.0, which are nondeterministic for at least this file. This affects the use of the 6c report as a fixed reference. CP2.1 replay will quantify the extent of unstable facts across 239 files. The implications for existing DFG v2 conclusions are left to the user. This module leaves 6c unchanged.
6. **Additional checks.** Call resolution records free functions as `<top-level>` and retains normalized text for built-in and dynamic calls, as required by r2.8. The user-approved separate reporting of the 0.4.11 → 0.4.12 difference is justified. The original 6c working directory allowed complete mapping with 0.4.11, whereas the current lower bound is 0.4.12.

## Reproduction

```bash
python3 -I verify_cp2.py <repo> <unpacked-v1-store> <unpacked-v2-store> <out.json>
python -I cp2rev_repeat.py <repo> <buggy_43.sol> <solc-0.5.0> 10         # Slither 0.8.0 environment
python -I cp2rev_seq.py <repo> <cp2_6c_v1/plan.json> <solc-dir> 87      # Same environment
python -I cp2rev_prod_repeat.py <repo> <buggy_43.sol> <solc-0.5.0> 10   # Slither 0.11.6 environment
```
