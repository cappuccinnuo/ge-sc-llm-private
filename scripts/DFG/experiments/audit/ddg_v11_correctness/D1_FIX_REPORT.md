# D1 — DDG v1.1 correctness fixes and verification of restored coverage

Modified by Codex on 2026-10-13.

## 1. Version and scope

The original working directory was `/home/zhao/SmartContract/ge-sc-llm`. Its actual HEAD was `359a7f13d94fb2c7d8d5d4656d76a94a967e10e4`, whereas the previous run used 3fb3fbc. We created a detached worktree at `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` without checking out or resetting the original directory. No commit was made. Original graphs, labels, tokens, training splits, checkpoints, plans, seals and previous diagnostics remained intact.

The revision is `ddg-v1.1-correctness-fix`. The DDG package version changed from 0.1.0 to 0.1.1. Changes were limited to two core implementations and the version number. E2 denotes the corrected scalar DDG. No E2 training took place in this phase.

## 2. Exact DOT projection

The original `projection.code_equal` decoded source attributes with `ast.literal_eval`, conflating Python escaping with the original pydot serialization. The revised implementation requires exact equality with the raw text or the actual output of `pydot.quote_if_necessary(expected)`. It preserves whitespace and the original node code, and uses neither fuzzy matching nor nearest-line mapping.

Checks still cover AST ID, node type, endpoints, anchor uniqueness and raw/compat correspondence. The pipeline retains its whole-file projection fallback policy. The fix also prevents erroneous matches to different source text resulting from Python hexadecimal, Unicode or tab escapes.

Independent review established that pydot encoding is not entirely injective. A physical newline and a literal backslash followed by n can collide in certain strings. The revised projector conservatively rejects string literals spanning physical lines in serialized nodes. It still accepts exact raw text and ordinary functions spanning lines outside string literals. This safeguard preserved all existing edges and facts across the four datasets. Even strict serialization agreement cannot establish the SHA digest of the author's historical source.

The same new test file produced **7 failed / 14 passed** before the fix. After the fix, the combined suite including the original projection tests yielded **30 passed**. Test SHA digests matched across runs. All 8 real cohort/file failures were resolved, and 1,683 original ordinary nodes were verified. See `projection/` for evidence.

## 3. Comments in if/else statements

Tree-sitter marked a comment between the then and else branches as a body. Selecting the second body therefore returned the comment and triggered fallback for the entire function.

The new `_if_bodies` helper filters comments only among immediate children and checks the count and order of the condition, then branch, else token and else body. It still rejects extra bodies, unknown named nodes and ambiguous structures. GEN/KILL, RD, loop and termination semantics remain unchanged.

The initial 25 new tests yielded **18 failed / 7 passed** before the fix. All passed afterward. We also added 6 tests for comments in conditions. Coverage includes union at branch joins, KILL on redefinition, nested branches and branches without braces, actual reads of `selfdestruct` arguments and unreachable successors, as well as original HCG nodes, attributes, edges and `use_ddg=false`.

We did not compile with solc. We distinguished parsing and semantic examples drawn from real source code from robustness tests with deliberately corrupted ASTs.

## 4. Measured recovery across four inputs

We replayed the original and corrected implementations on the same frozen E0 input and source manifest. Every semantic DDG edge and fact in the pre-fix replay matched the archived E1 graph. We then compared each edge and fact individually after the fix.

| Task | Supported functions before → after | Extracted facts before → after | Projected facts before → after | DDG edges before → after | New edges | New canonical tuples |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy, contract level | 2034→2035 | 5400→5415 | 4510→4822 | 3363→3561 | 198 | 0 |
| Reentrancy, node level | 1210→1210 | 2636→2636 | 2083→2380 | 1711→1894 | 183 | 2 |
| Access control, contract level | 2127→2128 | 6139→6145 | 5197→5624 | 3765→4032 | 267 | 0 |
| Access control, node level | 1550→1550 | 4101→4101 | 3529→3858 | 2632→2836 | 204 | 1 |

Whole-file projection failures fell from **3, 3, 5 and 2, respectively, to 0** in each task. File-level semantic front-end fallbacks remained at **6, 2, 12 and 2**. These reflect existing limitations such as unsupported semantics. We retained the original criteria even where they restricted coverage.

The comment fix restored analysis of two functions.
- Reentrancy contract set, `0x173566176a1deebb47569c8366e84ba7b10b3b8b.sol::calculateTokens`, original lines 224–251, with 15 additional facts.
- Access control contract set, `0x0da9326d7da81f8b19a8ec2d3255ab7076768c2d.sol::getCurrentTokenPrice`, original lines 147–164, with 6 additional facts.

Both functions fall outside the buggy-file subsets of the node-level tasks. Consequently, the counts of extracted facts and supported functions for those tasks remained unchanged. Their gains reflect restored projection of existing facts. The scope of data-flow analysis remained the same.

The reentrancy node graph gained `(expression_statement, DATA_DEF_USE, if)` and `(expression_statement, DATA_DEF_USE, return)`. The access control node graph gained the latter. The only relation name remains DATA_DEF_USE, but the additional canonical tuples will affect the number of relation parameters in future models.

## 5. Invariants and attribution

- All four E0 inputs retained their original node order, IDs, types, code, tokens, labels, source maps, graph attributes, CFG/CG parallel edges and keys.
- Every existing DDG edge retained its endpoints, canonical tuple and semantic facts. The number of deleted edges was 0.
- The counts of files with unchanged DDG semantics were **138/142, 68/71, 108/114 and 55/57**, respectively.
- Unchanged semantics need not imply byte-for-byte identity with E1. Documented metadata changes include the version number and shifts in the global evidence index due to additional facts.
- Each new edge can be traced to its original AST span, declaration symbol, definition and use events, and exact original HCG IDs.
- The cause field in `after/added_edges_with_evidence.json` provides file-level context. For attribution at the fact level, see `D1_RECOVERY_ATTRIBUTION.json`. A fallback in another function in the same file does not explain every edge.
- A separate assertion confirms that contract- and node-level tasks share the original prepared input. The node graphs were induced solely by the original node lists. The new analysis was never used to select files or nodes.

The resulting graphs are `after/<cohort>/E2_contract.gpickle` and `E2_node.gpickle`. See `D1_PROVENANCE.json` and `after/summary.json` for SHA digests, the original input manifest, and digests of the source and executed code. The original formal plan and seal remain binding. Existing checkpoints cannot be presented as results of training on the new graphs.

## 6. Tests and environment

The first full run produced 372 passed / 18 failed. In 17 cases, legacy scope tests hard-coded a worktree-relative grammar library path. In 1 case, an earlier resource report copied to the worktree still referenced the original absolute path. We retained all assertions, tests and original resource records.

We copied the existing `my-languages.so` to the same relative location in the new worktree and verified that its SHA digest matched. No download or recompilation was required. Because the path-dependent test and its formal implementation were byte-identical, we ran that test in the original directory and the remainder in the modified worktree.
- Modified worktree, 389 passed, 1 deselected, 31 warnings.
- Separate test tied to the original path, 1 passed, 4 warnings.
- All 390 distinct tests ran, including the separately executed test.
- Subsequent audit safeguards and enhanced context validation yielded 19 passed. Of these, 10 were covered by the main regression suite and 9 were new. At this acceptance point, 399 distinct tests had passed.
- Warnings concerned deprecation of distutils in DGL/PyTorch and of gpickle in NetworkX.
- Regression testing retained the project's model tests on small synthetic graphs. We performed no Dataset A fitting or K-fold training.

See `D1_REGRESSION_RESULTS.json` for D1 acceptance. The read-only reporter for the earlier training archive verified `complete_tasks=4` and `pending_tasks=0`. The final digest check for original assets was recorded separately after D2/D3 and the authorized documentation additions. The current source code must not replace the original seal.

## 7. Conclusions and limitations

The two confirmed correctness fixes restored traceable scalar DDG edges while preserving earlier valid analyses. These results do not establish that difficult files such as buggy_18 have been resolved.

Restored edges alone establish no improvement in detection. This phase produced no new F1 scores and offers no guarantee that state augmentation or changes in message fusion will help. D2 will continue to use the archived labels and predictions. D3 will deliver only the design and oracle specifications.
