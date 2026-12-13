# NS-P3b2 — Acceptance of three-valued STATIC corrections and CTX entry labels

Date 2026-11-02. Inputs were node-sem@e06b983d and PROMPTS r13 (document dated 2026-11-03), synchronized by fast-forward under shared §5.1. Implementation and documentation by Codex. This round covered only NS-P3b2, with no training or progression to NS-P4. The primary view remained original, with locally masked CTX as a control. There was no switch to an anonymized primary view.

## Implementation

- static_profile.py / behavior_schema.json use schema version nodesem-static-v2, expanding from 243 to 245 dimensions. G adds arith.checked_by_helper and N adds unknown.checked_call. Both supported and result_condition_check=true are strictly required. For ambiguous unknowns, the value is 0 and N is 1. Applicability follows checked_call.
- The field attribute unknown_policy=keep_true governs multi-hot B, C and D/D1/D2. When a field is unknown, established true values remain set with N=1. D excludes none via unknown_exclude. The one-hot B read/write counts and other zero policies remain unchanged. No field names are hard-coded to retain values under uncertainty.
- The only change in ctx_alignment.py adds node_kind to the existing exact-projection sidecar. The ctx_fields.py module generates entry from function-entry identity and parameter declaration roles. Non-entry or indeterminate sources remain unknown. Local relative distances are unchanged. Constructors and fallback functions retain the function fact category. Modifiers retain modifier.
- The p3_prepare.py module counts entry and unknown separately. The original facts, code text, DFG, graph, labels and folds remain unchanged. The new attempt_b2 directory is created exclusively. Existing ns_p3 artifacts and seals remain in place, with the previous CURRENT copied to the archive first.
- The p3_acceptance.py module adds explicit new-directory and snapshot arguments while preserving the default entry point. The new p3b2_acceptance.py module realigns columns by name under the old schema, examines STATIC column by column and CTX character by character, and verifies previous implementation SHA values against Git blobs at aa81bcde. The modified producer cannot represent the version that generated earlier artifacts. Archive verification preserves the earlier seal. New carrier acceptance still requires strict SHA verification of the current implementation.
- New tests in tests/test_p3b2.py cover checking functions and ambiguity, three-valued logic, entry identity and counterexamples, and independent rejection of discrepancies. The test_ctx_static dimension and policy assertions follow the new 245-column contract while retaining existing Oracle, perturbation, identity and unknown checks.

## Observed changes

| Task | Rows | Checked arithmetic=1 | Checked arithmetic unknown | CTX rows changed per set | FROM unknown old→new | FROM entry |
|---|---:|---:|---:|---:|---:|---:|
| access_control_contract | 13693 | 214 | 80 | 4602 | 6010→1452 | 4569 |
| access_control_node | 7892 | 103 | 35 | 3118 | 3647→566 | 3091 |
| reentrancy_contract | 18610 | 271 | 115 | 3671 | 4706→1102 | 3615 |
| reentrancy_node | 12223 | 105 | 35 | 1942 | 2353→468 | 1896 |

Changes in the previous 243 columns were confined to 0→1 transitions on unknown rows in authorized keep_true columns. Both new columns were independently recomputed from sealed checked_call facts. See comparison/summary.json for old and new indices and counts of changes by column. Row-level checks of original-name and masked CTX allowed only unknown→entry for FROM entry and parameter sources. All other characters matched exactly. The four tasks had 4602/3118/3671/1942 changed rows, respectively. Cross-task occurrences do not constitute independent source samples.

## Encoding and truncation

| Task | Names | Distinct texts | Rows with a changed truncation level | Seconds |
|---|---|---:|---:|---:|
| access_control_contract | original | 6267 | 0 | 170.648 |
| access_control_contract | masked | 4876 | 0 | 143.807 |
| access_control_node | original | 3199 | 0 | 94.271 |
| access_control_node | masked | 2601 | 0 | 85.489 |
| reentrancy_contract | original | 7129 | 0 | 198.484 |
| reentrancy_contract | masked | 5380 | 0 | 162.607 |
| reentrancy_node | original | 3536 | 0 | 103.969 |
| reentrancy_node | masked | 2805 | 0 | 86.849 |

Successful encoding took 1046.126 seconds in total. Peak allocated memory reached 677.321 MiB. Timing includes loading, length control, two inference passes, output and verification. These values do not measure GPU computation alone or device-wide memory use.

## Acceptance checks and failure records

Actual rows restored (multi-hot B/all five C bits/D–D2, deduplicated within task) {'access_control_contract': {'state.': 11, 'order.': 35, 'guards.': 7}, 'access_control_node': {'state.': 5, 'order.': 35, 'guards.': 2}, 'reentrancy_contract': {'state.': 8, 'order.': 39, 'guards.': 2}, 'reentrancy_node': {'state.': 5, 'order.': 35, 'guards.': 2}}. For C, counting only the first four bits yields 31/31/35/31, matching the background counts. Including the explicitly required ext_call_in_loop adds 4 rows per task. State read/write entries need not correspond to multi-hot bits. For example, the one-hot count of scalar reads remains 0 when unknown. Raw entry counts therefore cannot be treated as counts of restored rows.

CodeT5p110m revision d9f3a534af4252f04b10cd9f78e05037542d10f6, asset SHA 2e4c548e3ebeb2f8a1c05cbe0197f8381c9f3249682e14dccb827c1827f55140, pooling=model_default, precision=torch.float16, max_length=256. The original assets and offline environment were reused without downloads, installations or tokenizer changes.

The 746 NodeSem, 2653 DFG v2, 223 original DDG/graph_utils and 6 offline budget tests yielded 3628 passes, with 0 final failures, 0 skips and 4+9+29=42 pre-existing DGL distutils/NetworkX gpickle deprecation warnings. All 52 Oracle renaming and re-extraction cases, STATIC and masked invariance checks, label/metadata/DOT prefix perturbations and invalid-anchor rejection checks continued to pass. AST evidence covers both unique helpers and ambiguity from identical names. No Solidity compilation was performed on the examples this round.
Each of the 8 CTX sets matched bit for bit over two passes, with 0 error and 0 implicit tail truncations. The model, revision, asset SHA, pooling, fp16, 256-token limit and two-pass rule were unchanged. The original encode_ctx.py and ctx_budget.py were untouched. All 8 CTX + 4 STATIC + 4 previous CODE carriers and 32 actual assemblies passed acceptance. S3=514 and S4=760, matching FeatureSpec.carrier_dim() on both G0/G3R.
8H execution.load and runtime_resume_v2 passed verification. All 22813 frozen historical files remained unchanged. Only authorized files and the three append-only documents differed from the snapshot taken at the start of this round. The facts CURRENT still points to accepted_attempt4. Training scores were never read and labels were never used for grouping.

Development failures were preserved. The first run yielded 4 failures and 90 passes because tests used nonexistent constructor/fallback fact enumerations. After switching to the actual unified function category, we found that L1 already lacked support for the modifier fixture, making entry an invalid expectation. The test now explicitly asserts unknown and retains the supported constructor case. All 94 tests then passed. The initial full run yielded 1 failure and 744 passes because the new difference-test fixture lacked file metadata. After completing its identity metadata and adding a STATIC tampering rejection test, 746 tests passed. These fixture issues led to no relaxation of production logic or critical acceptance assertions. Formal preparation and encoding incurred no failures or retries.

## Limitations and protocol review

- The background states that checked_call was absent from STATIC and CTX. For this round, §1 requires only additional STATIC columns, and §2/§3 allow only unknown→entry for CTX. Thus STATIC now includes the checking summary. CTX has no additional field and the text design remains within scope.
- For reentrancy nodes, 468/6635 FROM rows (7.05%) still contain unknown. L1 lacks support for 439 rows. In 29 rows, existing facts classify loop update expressions as other with offset=None. The source nodes exist, but the frozen relative distance is undefined. These are not parameter entries, so blanket conversion to entry would be invalid. Facts were left intact regardless of the unknown rate. The 11 rows containing both entry and unknown preclude treating these counts as mutually exclusive when subtracting.
- Local masking differs from 8G whole-file anonymization and cannot eliminate naming shortcuts in original-name CODE. The primary original-name view and historical anonymization interfaces remain in place. Future comparisons require a matching original-name S0. Anonymized 8H scores cannot serve as a paired baseline.
- The restricted AST facts backend still lacks full Solidity binding and alias analysis. The new bits describe checked arithmetic without establishing safety. No new F1 conclusions follow.
- As arranged by the user, the final experiments will run on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. The server was neither deployed nor tested this round. Models and artifacts remain in the WSL working tree without additional copies on drive C.

## Commands executed and artifacts

    python -B -m scripts.node_sem.p3_prepare --task <task> --ctx-out <new_dir>/fields/original/<task> --static-out <new_dir>/static/original/<task>
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B scripts/node_sem/offline/encode_ctx.py --fields <fields_jsonl> --out <new_encoding_dir>
    CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p3b2_acceptance --base scripts/node_sem/artifacts/ns_p3/attempt_b2
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B -m unittest discover -s scripts/node_sem/offline -p test_ctx_budget.py


All runs used PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and the original TREE_SITTER_LIB_DIR. Offline GPU encoding used the original nonblocking .training.lock check and ran one process at a time. See attempt_b2/pipeline_runs.json for the runner, full commands and timings, tests_v2.json for tests and acceptance_status.json for overall acceptance.

New results reside in artifacts/ns_p3/attempt_b2. The comparison directory holds row-level differences and column-name mappings. The acceptance directory holds carrier and frozen-input checks. The ns_p3/CURRENT pointer changed only after all checks passed. The previous_CURRENT and all earlier artifacts remain available. Three historical documents were updated by appending only, with checks of original prefix SHA values and UTF-8/CJK. Source code, reports, field text, manifests, statistics and test records were committed locally under the existing process. NPZ files, weights and the HF cache remain local only. No automatic push or transition to NS-P4 occurred.
