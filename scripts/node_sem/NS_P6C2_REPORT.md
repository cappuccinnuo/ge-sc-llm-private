# NS-P6c2. Redundancy probes for applicable nodes and non-SolidiFI sensitivity analysis (Codex)

Among applicable nodes, the ratios of STATIC bits with mean CODE AUC ≥0.95 across folds to estimable bits are Access control (contract) 66/136 (48.53%, 136 eligible bits) / Access control (node) 67/134 (50.00%, 137 eligible bits) / Reentrancy (contract) 81/142 (57.04%, 142 eligible bits) / Reentrancy (node) 85/136 (62.50%, 137 eligible bits). The three weakest semantic parent groups under this probe, ranked by the lowest median across bits of mean AUC over folds, are Reentrancy (contract): H=0.8214, D=0.8641, M=0.9001 / Access control (contract): H=0.7761, I=0.8771, D=0.8787 / Reentrancy (node): H=0.8613, D=0.9023, I=0.9106 / Access control (node): H=0.8331, C=0.8678, D=0.8921. Low scores do not establish that CODE lacks the information. Non-estimability is distinct from unpredictability. Restricting the analysis to non-SolidiFI statement and condition nodes yields Reentrancy (node) static minus code: BF1 2.1429pp, AUC 0.0681 (10/10 folds) / Reentrancy (node) code_static minus code: BF1 4.1429pp, AUC 0.0442 (10/10 folds) / Access control (node) static minus code: BF1 -1.8519pp, AUC 0.0485 (9/10 folds) / Access control (node) code_static minus code: BF1 -1.0582pp, AUC 0.0650 (9/10 folds). These are descriptive diagnostics from small samples with a fixed seed. They cannot directly establish HGT gains or causal effects.

The original-name view was analyzed on the CPU, with 0 new HGT fits, 0 HGT model loads and 0 GPU jobs. All 30 original file-level folds were completed, yielding 12390 redundancy probe results and 60 sensitivity results. The diagnostic computations included 48360 logistic regression fits for candidate C values.

## 1. Review findings and implementation

NS-P6c did not restrict each field to applicable nodes, allowing node types and inapplicable bits to inflate AUC. This was an omission in the previous probe definition. The revised analysis reads frozen behavior_schema.applicable for each field and aligns it with sealed facts.node_kind using row_key and file and code identities. The [1%,99%] criterion is computed in the intersection of nodes with both CODE and STATIC present. CTX must be available for this same population. Sample substitution is prohibited. One-hot not_applicable bits become ineligible when constant in the applicable population. Some rare semantic features become eligible under this restriction.

The primary analysis uses CODE only. CTX derives from the same facts and measures encoding fidelity, providing no independent evidence of redundancy. The additional control includes only one-hot facts.node_kind and frozen syntax fields. It reads no names, vulnerability labels or other STATIC fields. Group J targets are already included in the control inputs, explaining their high AUC structurally. Group N characterizes analysis support and uncertainty, which differ from vulnerability semantics.

The procedure directly reuses the unmodified p6c_core.logistic_probe, split_indices, original folds, C={0.01,0.1,1,10} and seed=1. Only inner_train is used to fit the standardization and models. Only inner_val governs the choice of C and threshold. The outer_test split is reserved for scoring. Single-class and empty folds remain non-estimable without borrowing test data. Prevalence filtering across the full applicable task population uses no vulnerability labels and constitutes a transductive feature audit.

New code is confined to p6c2_core.py, p6c2_run.py, p6c2_report.py, p6c2_finalize.py and tests/test_p6c2.py. All previous ns_p6c artifacts, source code, graphs, labels, features, initial states and N-A/N-B plans and results were read-only. The CPU feature cache reuses SHA-verified files from the previous round. The new directory stores only node kinds, control inputs, plans and diagnostic results.

## 2. CODE across all prior rows and the applicable population

A bit has high AUC if its equally weighted mean over estimable folds is ≥0.95. The fraction uses estimable bits as the denominator. Eligible bit counts are listed separately. The old and new eligible sets differ, so a single percentage is insufficient for comparison. See old_new.csv for all parent and atomic groups and paired_groups.csv for changes matched by bit and fold.

|Task|Old high-AUC/estimable bits|New high-AUC/estimable bits|Old/new eligible bits|New median AUC|
|---|---:|---:|---:|---:|
|Access control (contract)|84/119|66/136|119/136|0.9472|
|Access control (node)|75/111|67/134|111/137|0.9509|
|Reentrancy (contract)|92/118|81/142|118/142|0.9618|
|Reentrancy (node)|89/115|85/136|115/137|0.9660|

|Task|Parent group|Eligible/estimable bits|High-AUC bits|Median AUC|Bits estimable in all folds|
|---|---|---:|---:|---:|---:|
|Access control (contract)|A|14/14|11|0.9885|14|
|Access control (contract)|B|10/10|6|0.9721|10|
|Access control (contract)|C|4/4|1|0.8967|4|
|Access control (contract)|D|31/31|10|0.8787|30|
|Access control (contract)|E|7/7|7|0.9970|7|
|Access control (contract)|F|4/4|3|0.9840|4|
|Access control (contract)|G|8/8|3|0.9214|8|
|Access control (contract)|H|2/2|0|0.7761|2|
|Access control (contract)|I|9/9|2|0.8771|9|
|Access control (contract)|J|5/5|4|0.9926|5|
|Access control (contract)|K|18/18|12|0.9955|17|
|Access control (contract)|L|8/8|3|0.9331|8|
|Access control (contract)|M|7/7|3|0.9267|6|
|Access control (contract)|N|9/9|1|0.8215|3|
|Access control (node)|A|14/14|11|0.9917|12|
|Access control (node)|B|10/10|6|0.9583|8|
|Access control (node)|C|4/4|1|0.8678|4|
|Access control (node)|D|29/29|10|0.8921|21|
|Access control (node)|E|8/8|7|0.9966|7|
|Access control (node)|F|4/4|3|0.9854|4|
|Access control (node)|G|9/9|2|0.8960|8|
|Access control (node)|H|2/2|0|0.8331|0|
|Access control (node)|I|9/9|2|0.9275|7|
|Access control (node)|J|5/5|4|0.9817|4|
|Access control (node)|K|18/18|11|0.9903|12|
|Access control (node)|L|9/9|5|0.9527|6|
|Access control (node)|M|7/7|3|0.9385|3|
|Access control (node)|N|9/6|2|0.9150|3|
|Reentrancy (contract)|A|17/17|15|0.9957|17|
|Reentrancy (contract)|B|10/10|7|0.9716|10|
|Reentrancy (contract)|C|4/4|1|0.9327|4|
|Reentrancy (contract)|D|26/26|8|0.8641|26|
|Reentrancy (contract)|E|8/8|8|0.9975|8|
|Reentrancy (contract)|F|7/7|5|0.9760|7|
|Reentrancy (contract)|G|9/9|7|0.9680|9|
|Reentrancy (contract)|H|2/2|0|0.8214|1|
|Reentrancy (contract)|I|9/9|2|0.9105|8|
|Reentrancy (contract)|J|7/7|7|0.9892|7|
|Reentrancy (contract)|K|18/18|13|0.9994|18|
|Reentrancy (contract)|L|7/7|5|0.9530|7|
|Reentrancy (contract)|M|7/7|3|0.9001|7|
|Reentrancy (contract)|N|11/11|0|0.6971|7|
|Reentrancy (node)|A|17/17|15|0.9971|17|
|Reentrancy (node)|B|9/9|7|0.9657|9|
|Reentrancy (node)|C|4/4|1|0.9440|4|
|Reentrancy (node)|D|25/25|10|0.9023|21|
|Reentrancy (node)|E|8/8|8|0.9976|8|
|Reentrancy (node)|F|6/6|6|0.9820|6|
|Reentrancy (node)|G|7/7|5|0.9553|6|
|Reentrancy (node)|H|2/2|0|0.8613|0|
|Reentrancy (node)|I|9/9|2|0.9106|7|
|Reentrancy (node)|J|7/7|7|0.9876|7|
|Reentrancy (node)|K|18/18|14|0.9982|14|
|Reentrancy (node)|L|8/8|5|0.9636|7|
|Reentrancy (node)|M|7/7|3|0.9191|5|
|Reentrancy (node)|N|10/9|2|0.8806|2|

## 3. Node kind and syntax control and CTX fidelity

The CODE minus control contrast uses AUCs estimable under both methods for the same bit and fold. Differences are averaged across folds per bit before aggregation across bits. Neither folds nor nodes are independent replicates. See paired_groups.csv for all parent-group differences. All per-fold differences are retained locally and indexed by SHA digest.

|Task|Mean CODE minus kind/syntax AUC difference|Matched bits|Matched bit–fold pairs|
|---|---:|---:|---:|
|Access control (contract)|0.1669|136|660|
|Access control (node)|0.1738|134|1248|
|Reentrancy (contract)|0.1614|142|702|
|Reentrancy (node)|0.1628|136|1264|

|Task|CTX high-AUC/estimable bits|Median CTX AUC (generated from facts, encoding fidelity only)|
|---|---:|---:|
|Access control (contract)|87/136|0.9672|
|Access control (node)|80/134|0.9678|
|Reentrancy (contract)|105/142|0.9763|
|Reentrancy (node)|102/136|0.9778|

## 4. Non-SolidiFI sensitivity analysis restricted to statements and conditions

|Task|Original node kind distribution among positives|Original/restricted positives|Original/restricted nodes|
|---|---|---:|---:|
|Access control (node)|condition:7, function:8, statement:5|20/12|264/147|
|Reentrancy (node)|condition:24, function:1, statement:7|32/31|1051/635|

|Task|Population|Input|Mean BF1 (%)|Estimable BF1 folds|Mean AUC|Estimable AUC folds|
|---|---|---|---:|---:|---:|---:|
|Reentrancy (node)|all_nodes|code|87.0563|10/10|0.9338|10/10|
|Reentrancy (node)|all_nodes|static|89.2381|10/10|0.9727|10/10|
|Reentrancy (node)|all_nodes|code_static|89.2381|10/10|0.9730|10/10|
|Reentrancy (node)|statement_condition|code|86.0952|10/10|0.9262|10/10|
|Reentrancy (node)|statement_condition|static|88.2381|10/10|0.9943|10/10|
|Reentrancy (node)|statement_condition|code_static|90.2381|10/10|0.9704|10/10|
|Access control (node)|all_nodes|code|15.8730|9/10|0.5804|9/10|
|Access control (node)|all_nodes|static|30.1852|9/10|0.7224|9/10|
|Access control (node)|all_nodes|code_static|15.4762|9/10|0.7829|9/10|
|Access control (node)|statement_condition|code|7.4074|9/10|0.5233|8/10|
|Access control (node)|statement_condition|static|5.5556|9/10|0.5718|8/10|
|Access control (node)|statement_condition|code_static|6.3492|9/10|0.5882|8/10|

The two populations differ in both node and positive counts. This analysis measures sensitivity and cannot establish model gains on identical observations. No challenging files were removed. Labels and file folds are unchanged. AUC on inner_val determines C, followed by selection of the BF1 threshold on inner_val. AUC and BF1 may move in opposite directions. Both are retained without selecting the more favorable result. The original analysis is cited read-only from NS-P6c receipts without recomputation.

## 5. Verification, limitations and next steps

3973 tests passed, with 0 failures and 42 existing deprecation warnings. New tests cover applicability across all fields, prevalence calculations, source identity, control column boundaries, separation of fitting and selection, a counterexample for node-kind confounding, summary denominators and pairing identities.
The plan and source SHA digests were sealed before execution. Each fold has an input split digest, a separate receipt and reasons for non-estimability. Verification continues for the 354 prior DFG/author runtime source files and the effective 8H revision. Documentation is append-only. The original submission required doc_check --expect-cjk to pass.

The predictability of STATIC from CTX is not independent proof of redundancy. Lower linear AUC does not imply that information is absent. A small response to removal cannot directly establish that the model ignored STATIC. Scale differences and training sample composition remain hypotheses to test. This round leaves STATIC scaling, the anonymized view, model fusion, training loss and data proportions unchanged. NS-P7 remains on hold.

At the request of the user, the final experiments will run separately on a server with sufficient GPU memory. The local 4 GiB limit concerns only current development. These CPU diagnostics are unaffected by the GPU memory limit. Local and server results are kept separate.

## 6. Commands and archiving

The original mando environment was used with PYTHONDONTWRITEBYTECODE=1, TREE_SITTER_LIB_DIR, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2, OPENBLAS_NUM_THREADS=2, CUDA_VISIBLE_DEVICES=''.

~~~bash
python -B -m scripts.node_sem.p6c2_run prepare
python -B -u -m scripts.node_sem.p6c2_run run
python -B -m scripts.node_sem.p6c2_finalize
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

The directory artifacts/ns_p6c2 is created exclusively. A rerun requires a different --out and a new seal. The 12 CPU processes affect scheduling alone. Failures are retained and stop execution without automatic retries. Git archives only code, plans, reports, compact tables, receipts and SHA indices. Per-row predictions, control arrays and per-bit candidate details remain in WSL. No weights or large caches are uploaded. Appended runtime logs are excluded from the result identity inventory. Test logs are bound separately by tests_final. The reporting entry point tightened this archiving rule before its first execution. The original source and binding remain in checks/finalizer_before_inventory_fix.py and reporting_binding.json. The new binding is reporting_binding_v2.json.
