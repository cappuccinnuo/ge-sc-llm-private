# NS-P3a3 implementation and acceptance report

Modified by Codex on branch node-sem, input HEAD 9c78d0e8, following NS-P3a3 in PROMPTS.md r11 and prior implementation e2d7e195. The original-name view (original) was used without reading anonymized features or model scores. New facts reside in artifacts/facts_v1/accepted_attempt4/. CURRENT switched after acceptance. All 23 files from attempt3 remained byte-identical.

## 1. Completed work

- Conjunctions, disjunctions and prefix negations now share grouping based on original AST tokens and parentheses while preserving declaration identity. The revision fixes missed positive-polarity conjunctions without changing the grammar, source or DFG. A direct sender comparison is distinguished from a sender in a mapping index. The presence of msg.sender in an index alone cannot establish a sender guard.
- The language keyword throw is excluded from state-name uncertainty. Across the four tasks, 10/10/32/8 diagnostics and corresponding statement support classifications were corrected. Original L2 diagnostics are retained.
- K/L/M use three-valued aggregation. Existence fields confirmed true remain known. The read/write_functions fields remain known after reaching many. A confirmed write from an ordinary function establishes only_constructor_writes as false. Exact counts that may increase remain unknown. The condition status==unknown holds precisely when unknown_fields is nonempty. Unanalyzed default records receive explicit masks to avoid spurious supported values.
- K uncertainty applies only to declaration identity targets. Unresolved identifiers match same-name state declarations in the same scope. Unknown storage aliases are restricted to potential reference types, excluding confirmed integers, addresses, bool, fixed bytes and contract/enum value types. Unknown user-defined types remain potential references conservatively. Failure to resolve a type cannot establish absence of effects. Same-file inheritance collection identifies only potentially affected targets. It neither selects overloads or overrides nor generates new binding facts.
- Assembly recognizes designated storage operations only through the AST yul_evm_builtin field. The operations sstore/delegatecall/callcode introduce write uncertainty and sload introduces read uncertainty. Operations such as extcodesize alone raise no state issue. Ordering facts remain unknown where the CFG itself lacks assembly support.
- The semantic CFG dominator tree now includes entry→entry. Original networkx 2.6.3 results and simulated return values omitting the root entry gave identical outcomes. No NetworkX installation or upgrade occurred. Simulated compatibility testing provides no direct measurement in a newer environment.

## 2. Adjustments approved after consultation

1. The template rule retaining only sender equality pairs in conjunctions conflicted with exact preservation of correctly parsed conditions. For example, (x==p)&&ready, !(x!=p) and (now==deadline)&&ready previously yielded state_param/time_state_param pairs. The user approved retaining all provable existing equality pairs. Sender flags still require a sender comparison, and every passing disjunctive branch must constrain the sender.
2. The template’s misparse criterion checked only whether member_expression.object was a binary_expression, missing array bases spanning Boolean operators. An actual example in buggy_21 is msg.sender==feeAddress && tokendetails[tokenAddress].status==false. The user approved extending the criterion. Under the original criterion, each of the four tasks showed 1 discrepancy. The full source SHA, AST and before-and-after values were preserved, with no misreporting of zero differences.

Other integration changes moved oracle checks of K support to graph tests with sealed L2 evidence. Source-only tests cannot assume this evidence. Three existing tests that masked state_write despite confirmed writes were revised under the three-valued rules, adding assertions for known true and continuing auth_write uncertainty. Case uu uses nested same-name storage aliases to trigger an actual unsupported case in the frozen binder, which was unchanged. All new fixtures carry parser_only_not_compiled.

## 3. Row-level results for four tasks

| task / rows | state unknown | K unknown | L unknown | M unknown |
| --- | --- | --- | --- | --- |
| reentrancy_contract / 18610 | 78 -> 68 / 10067 (0.77% -> 0.68%) | 410 -> 105 / 2369 (17.31% -> 4.43%) | 68 -> 52 / 3981 (1.71% -> 1.31%) | 13 -> 13 / 543 (2.39% -> 2.39%) |
| reentrancy_node / 12223 | 32 -> 22 / 6635 (0.48% -> 0.33%) | 299 -> 85 / 1788 (16.72% -> 4.75%) | 29 -> 18 / 2247 (1.29% -> 0.80%) | 8 -> 8 / 214 (3.74% -> 3.74%) |
| access_control_contract / 13693 | 75 -> 43 / 7858 (0.95% -> 0.55%) | 139 -> 33 / 922 (15.08% -> 3.58%) | 65 -> 52 / 3723 (1.75% -> 1.40%) | 15 -> 15 / 474 (3.16% -> 3.16%) |
| access_control_node / 7892 | 29 -> 21 / 4664 (0.62% -> 0.45%) | 86 -> 15 / 403 (21.34% -> 3.72%) | 26 -> 18 / 2182 (1.19% -> 0.82%) | 8 -> 8 / 177 (4.52% -> 4.52%) |

The four tasks contained 52,418 rows with 538/413/278/171 changes, respectively, totaling 1,400 within-task row instances. Node identity, order, read/write variables, shapes, counts, calls, environment, arithmetic, syntax, DFG, graphs and labels remained intact. Unauthorized differences totaled 0. The strict comparator specifically restricts mutable K/L/M fields for ns-p3a3 while preserving reproducibility of the ns-p3a2 comparison rules.

| task | guard | throw direct rows | three_value | target_scope |
| --- | ---: | ---: | ---: | ---: |
| reentrancy_contract | 21 | 10 | 97 | 210 |
| reentrancy_node | 21 | 10 | 85 | 133 |
| access_control_contract | 21 | 32 | 26 | 43 |
| access_control_node | 21 | 8 | 13 | 36 |

The columns above overlap and cannot be treated as mutually exclusive ablations. The guard column measures actual field differences between versions. The throw column counts directly restored statement support rows, excluding indirect K effects. The three_value column counts field masks lifted by three-valued rules under the current precise scope. The target_scope column compares fields under the old broad scope and new targets with identical current facts and three-valued rules. A node may contribute to several columns, so their sum cannot represent independent fixes or model performance. See precision_summary.json and each task’s audit.json for row_key and field lists.

## 4. Specific evidence for changeOwner

In buggy_2 and buggy_3 the following evidence concerns owner=newOwner after assert(msg.sender==owner && msg.sender!=newOwner).
The former is_sender_guard=false and eq_pairs=[] became true and [env_state], with disjunctive=false. Other guards had already identified owner as an authorization variable. This correction concerns the protection of that write. In K, unguarded_write_functions fell from 2→1. The unguarded_writer flag remains true because one other function still performs a confirmed unguarded write. Vulnerability labels remain unchanged.

| cohort | source | SHA256 | write row_key | declaration row_key |
| --- | --- | --- | --- | --- |
| reentrancy | buggy_2.sol | b6401bf3a4be6e2ce35cb53091fc04a306a57983e8b7e24488d619be13c27f9f | 5134 | 5042 |
| reentrancy | buggy_3.sol | 9eaa874f037cc6ee0f642d250d199a4722d3f8265e1654d9a33565a1237ca21a | 3515 | 3415 |
| access_control | buggy_2.sol | 2e1677e0a51e74bc0bcbc21bd83dfb29625521c56d2c8e1568cbbf10ed1f2bc3 | 3277 | 3212 |
| access_control | buggy_3.sol | b5b60378a837403ab39cdfd51c276a4312225acf42f73cbda52f5f4d06449f3a | 2336 | 2267 |

Contract and node tasks within the same category in the table use the same underlying source but represent different tasks. Overlap does not constitute independent samples. The complete before-and-after fields for each assertion, function, write and declaration node are indexed by task, source SHA and row_key in precision_summary.json.

## 5. Condition consistency, tests and integrity

| population | well-grouped conditions | differences | original-heuristic differences |
| --- | ---: | ---: | ---: |
| oracle | 27 | 0 | 0 |
| reentrancy_contract | 4203 | 0 | 1 |
| reentrancy_node | 3195 | 0 | 1 |
| access_control_contract | 2926 | 0 | 1 |
| access_control_node | 1963 | 0 | 1 |

The consistency comparator loads an independent reference implementation from SHA-pinned historical facts_boolean/facts_guards sources without monkey-patching frozen modules or rebinding bytecode. It enumerates require/assert, if and loop conditions across all oracle cases and the four tasks, adding negative polarity for else and early exits. Initial failures preceding the array criterion correction and the mapping-index counterexample found during implementation are preserved. Final differences for correctly grouped conditions totaled 0.

| suite | passed | failed/errors | skipped | warnings | seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| node_sem | 650 | 0 | 0 | 4 | 10.942 |
| dfg_v2 | 2653 | 0 | 0 | 9 | 166.812 |
| original | 223 | 0 | 0 | 29 | 3.699 |

Adding 8 oracle cases oo–vv brought the total to 52. Tests passed for graph evidence, name bijections, unknown truth tables, inherited namesakes, reference types, assembly, dominator trees missing root entries and strict rejection of differences. The first targeted run had 20 failures and 6 passes. All passed after correction. Earlier expectation conflicts and consistency failures were preserved with key assertions intact.

The other five categories each contributed 10 fixed files to a source-only smoke test, totaling 50 files, 2,098 function units and 8,016 rows. There were 0 parse failures and 0 exceptions. This verifies operation of the general extractor only. Complete graph features, model experiments across these categories and Solidity compilation remain unverified.

The facts_verify check passed for all four manifests, sealed inputs, original-name text row identities and order, source SHA digests, all implementation references and the schema. The 8H execution.load result matched the approved runtime_resume_v2, and 22,813 frozen files remained byte-identical. Additional SHA checks passed for all 23 attempt3 files. The original graphs were neither regenerated nor relabeled.

## 6. Files and commands

Core changes affected facts_boolean, facts_guards, facts_state, facts_summary, facts_cfg and facts_schema. The only change to facts.py integrated summary diagnostics. The facts_revision_audit module added stage-specific restrictions. The new facts_consistency module is a read-only acceptance tool. Tests, 8 oracle cases, historical reference implementations, failure and success receipts and correction decisions are under scripts/node_sem.

Execution used mando on CPU with the existing TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and CUDA_VISIBLE_DEVICES=''.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.node_sem.facts_consistency --out <new_path>/boolean_consistency.json
python -B -m scripts.node_sem.facts_acceptance tasks --out <new_directory>
python -B -m scripts.node_sem.facts_acceptance smoke --out <new_directory>
python -B -m scripts.node_sem.facts_revision_audit --revision ns-p3a3 --old scripts/node_sem/artifacts/facts_v1/accepted_attempt3 --new <new_directory> --out <new_path>/revision_comparison.json
python -B -m scripts.node_sem.facts_verify --out <new_directory>
```

The actual destination was accepted_attempt4. It is sealed and must receive no further writes. The reporting.py script documents how to reconstruct row-level effects and difficult-file reports. Execution records reside in artifacts/ns_p3a3/. The first attempt to update CURRENT using the frozen create-only writer was rejected without damaging the previous file. Only CURRENT, the file eligible for updating, was then replaced atomically. See current_switch.json for the rationale. The three records received append-only updates in the prior format using Python UTF-8 writes and ASCII escapes, followed by doc_check --expect-cjk.

## 7. Limitations and stopping point

Solidity binding, alias and interprocedural analysis remain incomplete. NS-P3b must handle unknowns field by field. Known bits alone cannot establish group completeness. CFG, state resolution and node projection differ in scope. Unknown cannot imply safety or absence of vulnerabilities. This stage involved no training, GPU use, vector encoding, compiler validation or new F1 scores.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB constraint applies only to local development. This stage included no server deployment. All new artifacts reside in the WSL project. No large models or duplicate training logs were written to drive C. Work stopped after the local NS-P3a3 commit without automatically pushing or advancing to NS-P3b.
