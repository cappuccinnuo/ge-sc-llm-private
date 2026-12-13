# NodeSem results on the local machine and analysis of persistent false negatives (NS-P9, Codex)

This read-only synthesis covers 450 existing formal fits and 900 per-fold best/last records across N-A/N-B/N-C1/N-C2. The 660 repeated references to historical results matched bit for bit. Equally weighted fold means and sample standard deviations for all four metrics also matched their sources bit for bit. Counts of new training runs, model evaluations, LLM calls and features were all 0. S3m was not run. S4-noG retains its actual G0 identity with zero HGT layers.

**The evidence supports retaining several candidate baselines. Missing edges alone cannot account for all persistent false negatives on the available evidence.** The primary endpoint is outer-fold BF1 for node-level reentrancy using G3R, the best checkpoint and L-audit. The original preregistered comparison of S2 with S0o yielded Holm-adjusted p=0.03906. For S4 versus S0o, adjusted p=0.07422. S4 showed no improvement over S2. S5 differed from S4 by +0.00814 pp, adjusted p=0.64560. For access control nodes, S5 eliminated 10 non-SolidiFI false positives but still missed 18/20 positive cases. S6 identified 5/20. The user will choose the next baseline.

S0o/S2/S4/S6/S5/S8 all missed the same 6 reentrancy and 15 access control HCG nodes. The 21 nodes need not represent independent vulnerabilities. Function and statement nodes or nodes on the same line may cover a single vulnerability site. All 21 cases retain the original authors’ labels. This analysis establishes no new gold standard.

## 1. Scope, sources and protocol

- The analysis follows PROMPTS r29 §5.1/§5.12 and EXPERIMENT_POLICY, starting at HEAD a5702240. The primary view retains the original names (original). The anonymized N-D run was canceled.
- Grouped nested CV uses inner_train for fitting, inner_val for best-checkpoint selection and outer_test only for scoring. The held-out outer folds belong to cross-validation and do not constitute an independent external test set. Scoring units are HCG nodes for node tasks and files for contract tasks.
- Contracts use 5 folds and nodes use 10, with seed=1. The four tasks are summarized separately. The prespecified primary result is best. The secondary last result cannot replace it on the basis of performance. Separate tables report pooled OOF scores and equally weighted fold means.
- Formal results comprise 240 for N-A, 120 for N-B, 30 for N-C1 and 60 for N-C2. The NS-P6c/6c2/7c diagnostics are read-only references. See source_inventory.json and the receipts for each stage for source-specific SHA digests.
- The user previously deleted the 480 N-A best/last weight files. This analysis cites only sealed predictions and receipts. It neither reloaded weights nor retrained models, so renewed verification of the deleted weights cannot be claimed.
- The user approved marking S3m as not run, without retraining or substitution. S4-noG retains its G0 identity. It uses 0 HGT layers and differs from G0/S4 in N-A.

## 2. Primary best-checkpoint results, equally weighted fold means ± sample standard deviations (%)

S0o applies Linear directly to the original 512-dimensional token ID vector. S1o uses trainable token embeddings and pooling. S2 uses CodeT5+ CODE. S3 uses CODE+CTX. S4 uses CODE+CTX+STATIC (245 dimensions sealed in this batch). S4g uses gated fusion. S4m masks CTX while retaining original names in the source code. S6 adds teacher vectors. S5 adds within-fold student vectors. S8 is a permutation control for student vectors with identical initialization and the same random state at the start of training.

### Contract-level reentrancy

|Graph/configuration|Buggy-F1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|G0/S0o|95.1016 ± 5.2643|95.1271 ± 5.2475|95.9615 ± 5.7852|94.3810 ± 5.9514|
|G0/S1o|95.9080 ± 1.4393|95.7838 ± 1.5040|93.3333 ± 0.0000|98.6667 ± 2.9814|
|G0/S2|97.8818 ± 3.1811|97.8818 ± 3.1811|97.2381 ± 3.7856|98.5714 ± 3.1944|
|G0/S4|97.1921 ± 2.9741|97.1921 ± 2.9741|97.2381 ± 3.7856|97.2381 ± 3.7856|
|G0/S4-noG|97.2414 ± 1.5421|97.1903 ± 1.5720|96.0000 ± 3.6515|98.6667 ± 2.9814|
|G3R/S0o|94.9188 ± 4.2129|95.0877 ± 3.9714|97.0330 ± 4.0674|92.9524 ± 5.0553|
|G3R/S1o|97.2414 ± 1.5421|97.1903 ± 1.5720|96.0000 ± 3.6515|98.6667 ± 2.9814|
|G3R/S2|97.2348 ± 1.5550|97.1870 ± 1.5737|96.0833 ± 3.5795|98.5714 ± 3.1944|
|G3R/S3|97.2414 ± 1.5421|97.1903 ± 1.5720|96.0000 ± 3.6515|98.6667 ± 2.9814|
|G3R/S4|96.5977 ± 2.3579|96.4696 ± 2.5394|94.8333 ± 5.2836|98.6667 ± 2.9814|
|G3R/S4g|97.1903 ± 1.5746|97.1903 ± 1.5720|97.3333 ± 3.6515|97.2381 ± 3.7856|
|G3R/S4m|96.5517 ± 0.0000|96.4751 ± 0.0700|94.6667 ± 2.9814|98.6667 ± 2.9814|
|G3R/S5|96.5517 ± 0.0000|96.4751 ± 0.0700|94.6667 ± 2.9814|98.6667 ± 2.9814|
|G3R/S6|97.2414 ± 1.5421|97.1903 ± 1.5720|96.0000 ± 3.6515|98.6667 ± 2.9814|
|G3R/S8|95.8588 ± 2.8939|95.7562 ± 3.0124|94.7381 ± 5.3216|97.2381 ± 3.7856|
|G3R/S3m|Not run|Not run|Not run|Not run|

### Contract-level access control

|Graph/configuration|Buggy-F1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|G0/S0o|90.1781 ± 6.3092|91.1132 ± 5.4434|100.0000 ± 0.0000|82.5758 ± 10.0789|
|G0/S1o|91.1359 ± 2.9445|91.2121 ± 3.0673|93.1818 ± 7.0255|89.5455 ± 3.4881|
|G0/S2|89.7036 ± 4.7122|89.5106 ± 4.9028|88.4149 ± 6.4353|91.3636 ± 5.9071|
|G0/S4|92.2245 ± 3.3468|92.1060 ± 3.6268|91.7716 ± 5.4700|93.1818 ± 7.0255|
|G0/S4-noG|93.5893 ± 2.4525|93.8584 ± 2.3479|98.1818 ± 4.0656|89.5455 ± 3.4881|
|G3R/S0o|91.8961 ± 6.2196|92.0925 ± 6.4394|94.8485 ± 7.5454|89.3939 ± 7.2664|
|G3R/S1o|92.8750 ± 2.3710|92.9856 ± 2.3255|94.8485 ± 4.7128|91.3636 ± 5.9071|
|G3R/S2|92.9578 ± 2.4789|92.9922 ± 2.3349|93.1818 ± 3.8256|93.1818 ± 7.0255|
|G3R/S3|92.9578 ± 2.4789|92.9922 ± 2.3349|93.1818 ± 3.8256|93.1818 ± 7.0255|
|G3R/S4|92.2245 ± 3.3468|92.1060 ± 3.6268|91.6200 ± 5.4841|93.0303 ± 3.9145|
|G3R/S4g|90.2767 ± 3.5966|90.3868 ± 3.5618|91.0606 ± 0.3388|89.6970 ± 6.8935|
|G3R/S4m|91.0606 ± 0.3388|91.2121 ± 0.1694|92.8788 ± 3.9944|89.5455 ± 3.4881|
|G3R/S5|91.2759 ± 2.7517|91.2332 ± 3.0372|91.6200 ± 5.4841|91.3636 ± 5.9071|
|G3R/S6|92.1607 ± 1.9882|92.0850 ± 2.0009|91.3636 ± 0.4149|93.0303 ± 3.9145|
|G3R/S8|90.6303 ± 1.5184|90.3260 ± 1.9461|88.5431 ± 3.5988|93.0303 ± 3.9145|
|G3R/S3m|Not run|Not run|Not run|Not run|

### Node-level reentrancy

|Graph/configuration|Buggy-F1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|G0/S0o|99.4203 ± 0.3418|99.3342 ± 0.3273|99.2127 ± 0.4749|99.6296 ± 0.3263|
|G0/S1o|99.3952 ± 0.4974|99.2953 ± 0.5684|99.0948 ± 0.7777|99.6992 ± 0.2989|
|G0/S2|99.7162 ± 0.2609|99.6792 ± 0.2702|99.5701 ± 0.4214|99.8634 ± 0.1772|
|G0/S4|99.7435 ± 0.2145|99.7055 ± 0.2448|99.6265 ± 0.4225|99.8620 ± 0.1773|
|G0/S4-noG|98.1741 ± 0.6996|97.8316 ± 0.6686|96.5210 ± 1.3178|99.8931 ± 0.1701|
|G3R/S0o|99.6247 ± 0.2818|99.5431 ± 0.3701|99.4884 ± 0.5200|99.7628 ± 0.2023|
|G3R/S1o|99.7894 ± 0.2299|99.7482 ± 0.2892|99.7324 ± 0.4229|99.8474 ± 0.2062|
|G3R/S2|99.8265 ± 0.1151|99.8000 ± 0.1233|99.7604 ± 0.2111|99.8931 ± 0.1701|
|G3R/S3|99.8308 ± 0.1441|99.8028 ± 0.1702|99.7829 ± 0.2509|99.8792 ± 0.1661|
|G3R/S4|99.7721 ± 0.1885|99.7347 ± 0.2242|99.6521 ± 0.3396|99.8931 ± 0.1701|
|G3R/S4g|99.7663 ± 0.1384|99.7297 ± 0.1474|99.6533 ± 0.2344|99.8801 ± 0.1770|
|G3R/S4m|99.8437 ± 0.1010|99.8175 ± 0.1120|99.8105 ± 0.1573|99.8773 ± 0.1824|
|G3R/S5|99.7803 ± 0.1538|99.7419 ± 0.1866|99.6683 ± 0.2954|99.8931 ± 0.1701|
|G3R/S6|99.7231 ± 0.2728|99.6823 ± 0.2984|99.5419 ± 0.5521|99.9067 ± 0.1608|
|G3R/S8|99.7198 ± 0.2151|99.6644 ± 0.2774|99.5480 ± 0.4214|99.8931 ± 0.1701|
|G3R/S3m|Not run|Not run|Not run|Not run|

### Node-level access control

|Graph/configuration|Buggy-F1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|G0/S0o|99.3753 ± 0.3460|99.4567 ± 0.3182|99.3880 ± 0.4766|99.3637 ± 0.3715|
|G0/S1o|99.5401 ± 0.2716|99.6078 ± 0.2199|99.6511 ± 0.5009|99.4316 ± 0.3898|
|G0/S2|99.2319 ± 1.2344|99.3233 ± 1.0982|99.0511 ± 2.1699|99.4316 ± 0.3898|
|G0/S4|99.6358 ± 0.2673|99.6841 ± 0.2322|99.8093 ± 0.2693|99.4637 ± 0.3963|
|G0/S4-noG|99.4514 ± 0.5903|99.5247 ± 0.5163|99.4737 ± 0.8994|99.4316 ± 0.3898|
|G3R/S0o|99.4998 ± 0.2182|99.5578 ± 0.2016|99.6380 ± 0.3844|99.3637 ± 0.3715|
|G3R/S1o|99.5388 ± 0.2543|99.6029 ± 0.2197|99.6476 ± 0.3587|99.4316 ± 0.3898|
|G3R/S2|99.5595 ± 0.2334|99.6184 ± 0.2084|99.6894 ± 0.3797|99.4316 ± 0.3898|
|G3R/S3|99.5758 ± 0.3270|99.6329 ± 0.2848|99.6891 ± 0.3865|99.4637 ± 0.3963|
|G3R/S4|99.5074 ± 0.3519|99.5730 ± 0.3049|99.5844 ± 0.4536|99.4316 ± 0.3898|
|G3R/S4g|99.5715 ± 0.3023|99.6299 ± 0.2579|99.7485 ± 0.3316|99.3958 ± 0.3847|
|G3R/S4m|99.5976 ± 0.3168|99.6538 ± 0.2706|99.7100 ± 0.3616|99.4865 ± 0.4300|
|G3R/S5|99.6853 ± 0.2322|99.7277 ± 0.2019|99.9408 ± 0.1252|99.4316 ± 0.3898|
|G3R/S6|99.6691 ± 0.2264|99.7118 ± 0.1985|99.8210 ± 0.2731|99.5191 ± 0.4308|
|G3R/S8|99.5541 ± 0.3250|99.6134 ± 0.2812|99.7106 ± 0.4168|99.3990 ± 0.3808|
|G3R/S3m|Not run|Not run|Not run|Not run|

## 3. Secondary last-checkpoint results and original preregistered statistics

See last_fold_means.csv for all four last-checkpoint metrics. The table below reports BF1. The four secondary metrics based on original labels appear separately in orig_all_fold_metrics.json and remain separate from L-audit.

|Graph/configuration|Contract-level reentrancy|Contract-level access control|Node-level reentrancy|Node-level access control|
|---|---:|---:|---:|---:|
|G0/S0o|94.6986 ± 4.2541|85.3723 ± 5.3678|99.3382 ± 0.3662|99.2137 ± 0.5094|
|G0/S1o|95.9540 ± 2.7758|92.9446 ± 2.4756|99.5554 ± 0.3500|99.4885 ± 0.2883|
|G0/S2|95.8128 ± 4.5350|91.3702 ± 3.0905|99.6625 ± 0.3156|99.5086 ± 0.3223|
|G0/S4|96.4514 ± 2.5276|89.3826 ± 2.8331|99.7232 ± 0.2804|99.5699 ± 0.2927|
|G0/S4-noG|97.9310 ± 1.8887|91.2121 ± 0.4149|98.1817 ± 0.7084|99.5875 ± 0.2612|
|G3R/S0o|94.5696 ± 5.0096|80.9302 ± 5.4004|99.7888 ± 0.1413|99.4712 ± 0.3282|
|G3R/S1o|97.2414 ± 1.5421|93.8932 ± 2.4085|99.8226 ± 0.1790|99.5553 ± 0.2473|
|G3R/S2|97.1410 ± 2.9900|91.2187 ± 3.0909|99.8078 ± 0.1721|99.6166 ± 0.2198|
|G3R/S3|97.1410 ± 2.9900|90.9703 ± 3.5369|99.8142 ± 0.1405|99.6027 ± 0.3368|
|G3R/S4|94.4335 ± 3.1136|91.8361 ± 4.0156|99.7562 ± 0.1872|99.5859 ± 0.2732|
|G3R/S4g|97.1410 ± 2.9900|88.2297 ± 3.6690|99.8126 ± 0.1414|99.5681 ± 0.4281|
|G3R/S4m|97.1921 ± 2.9741|88.0883 ± 4.8842|99.8496 ± 0.1177|99.5990 ± 0.3194|
|G3R/S5|96.5025 ± 2.5263|90.1910 ± 5.0778|99.7795 ± 0.1712|99.6858 ± 0.2319|
|G3R/S6|95.8588 ± 2.8939|89.7512 ± 6.5032|99.7348 ± 0.1868|99.6338 ± 0.3044|
|G3R/S8|97.8799 ± 1.9381|89.2424 ± 4.1632|99.7941 ± 0.1590|99.5539 ± 0.2502|

The primary endpoint tests are reproduced as originally reported. All sources used SciPy 1.7.3. The four N-A tests and two N-C2 tests retain separate Holm families. The single preregistered N-C1 test remains separate from both families. N-B provides descriptive results only. This analysis calculates no new p-values and combines no test families.

|Batch|Comparison|Mean fold difference (pp)|Raw p|Holm p|
|---|---|---:|---:|---:|
|NA|S4-S0o|+0.147412|0.03710938|0.07421875|
|NA|S1o-S0o|+0.164628|0.01443282|0.04329847|
|NA|S2-S0o|+0.201793|0.00976562|0.03906250|
|NA|S4-S2|-0.054381|0.22127182|0.22127182|
|NC1|S6-S4|-0.049008|0.95924774|Single test|
|NC2|S5-S4|+0.008145|0.64560342|0.64560342|
|NC2|S5-S8|+0.060519|0.13683831|0.27367662|

Folds share training samples. The standard deviation across folds does not estimate variance across independent seeds. The p-values do not isolate a purely semantic contribution. Post hoc gains in access control cannot replace the preregistered primary endpoint.

## 4. Non-SolidiFI node-level results and changes in errors

positive_nodes_best/last.csv contains predictions and probabilities for 32 reentrancy and 20 access control positives across six configurations, together with source SHA/source_id, HCG ID and fold, in 104 wide-format rows. Each identity and floating-point probability matches the corresponding entries in 104 existing paired N-C1 records and 312 N-C2 records.

The following pooled OOF results differ in interpretation from equally weighted fold means and independent external test results.

|Task|Configuration|TP|FP|FN|BF1 %|
|---|---|---:|---:|---:|---:|
|Node-level access control|S0o|0|3|20|0.0000|
|Node-level access control|S2|2|9|18|12.9032|
|Node-level access control|S4|2|10|18|12.5000|
|Node-level access control|S5|2|0|18|18.1818|
|Node-level access control|S6|5|4|15|34.4828|
|Node-level access control|S8|1|7|19|7.1429|
|Node-level reentrancy|S0o|20|11|12|63.4921|
|Node-level reentrancy|S2|25|5|7|80.6452|
|Node-level reentrancy|S4|25|7|7|78.1250|
|Node-level reentrancy|S5|25|9|7|75.7576|
|Node-level reentrancy|S6|26|8|6|78.7879|
|Node-level reentrancy|S8|25|9|7|75.7576|

The following 10 access control false positives under S4 were eliminated by S5. Corrections are relative to the frozen labels. They provide no new manual proof of the absolute safety of these statements.

|File / HCG ID|Function|Original source line|Node type|S4 probability → S5 probability|
|---|---|---|---|---|
|incorrect_constructor_name3.sol / 8500|function withdraw()         public         onlyowner|[29, 29]|expression_statement|0.580176→0.046098|
|multiowned_vulnerable.sol / 3183|function withdrawAll() onlyOwner|[56, 58]|function_definition|0.620863→0.072906|
|mycontract.sol / 11608|function sendTo(address receiver, uint amount) public|[18, 22]|function_definition|0.879167→0.113022|
|mycontract.sol / 11610|function sendTo(address receiver, uint amount) public|[21, 21]|expression_statement|0.944003→0.177330|
|phishable.sol / 7563|function withdrawAll(address _recipient) public|[18, 22]|function_definition|0.986028→0.221727|
|phishable.sol / 7565|function withdrawAll(address _recipient) public|[21, 21]|expression_statement|0.997343→0.350760|
|rubixi.sol / 11394|function collectAllFees() onlyowner|[85, 85]|expression_statement|0.848846→0.007706|
|rubixi.sol / 11404|function collectFeesInEther(uint _amt) onlyowner|[95, 95]|expression_statement|0.683963→0.007441|
|rubixi.sol / 11419|function changeMultiplier(uint _mult) onlyowner|[115, 115]|expression_statement|0.596511→0.003005|
|wallet_02_refund_nosub.sol / 11916|function migrateTo(address to) public|[43, 43]|expression_statement|0.812309→0.012684|

## 5. Case-level evidence for persistent false negatives

Source lines follow exact AST identity mappings from the frozen ProjectionView+Projector. The raw_lines and graph_stored_lines after graph preprocessing by the original authors are stored separately. G3R message direction was verified using the frozen materialize implementation. REV_* does not imply reverse execution dependencies. Both full graphs had 0 cross-file edges, so per-file searches omitted no paths through other files.
A path alone establishes neither execution feasibility, authorization protection nor model use. Paths longer than 2 hops do not rule out relevant information from CODE/CTX or shared declarations. The following four evidence-based categories are preliminary. Multiple factors may coexist.
The label provenance chain runs from 8G source_preparation through 8C node_label_audit/node_views to 8D label_views. All 21 cases are non-SolidiFI, with rule_target=null, C1=orig=1 and C2_include=true. This verifies label provenance only. Vulnerability ground truth remains unverified.

### Node-level access control: FibonacciBalance.sol / 10581

Source SHA d54dc819f08b71f66ac36b5b5a97edbd66953f60576b14d3ebac115aa6da6c00. Type expression_statement. Function function withdraw().
Original source lines [31, 31], graph coordinates [[13, 13]], orig=1, L-audit=1.
Preliminary classification (b) Gap in a specific semantic relation — STATIC identified delegatecall, a state target and a return value checked by require. No graph path connects the caller to setFibonacci in FibonacciLib in the same file. Nor is there a relation between library writes and the caller’s storage context. A one-hop CFG path connects the call to payment.
Candidate — Consider a restricted representation of delegatecall targets and storage-context effects. Retain unknown when a dynamic target cannot be bound uniquely.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "other", "kinds": ["delegatecall"], "return_handling": "checked_in_require", "target_classes": ["state"], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "address", "var": "fibonacciLibrary"}, {"auth": false, "shape": "integer", "var": "withdrawalCounter"}], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.kinds=delegatecall, external.target_classes=state, external.value_class=none, external.data_class=other, state.write_count=zero, state.read_count=many, guards.kinds=none, condition.present=true, self_condition.operand_classes=state, self_condition.operand_classes=external_result, external.return_handling=checked_in_require, loop.bound=none, function_ctx.visibility=default, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- fallback delegatecall to library setter (10583→10587) — original forward direction unreachable, G3R message path None, relations [].
- withdraw delegatecall to library function (10581→10589) — original forward direction unreachable, G3R message path None, relations [].
- library write to caller storage address (10588→10572) — original forward direction unreachable, G3R message path None, relations [].
- delegatecall to payout (10581→10582) — original forward direction 1 hop(s), G3R message path [10581, 10582], relations [['next_line']].

Original statement/function

    require(fibonacciLibrary.delegatecall(fibSig, withdrawalCounter));

### Node-level access control: FibonacciBalance.sol / 10583

Source SHA d54dc819f08b71f66ac36b5b5a97edbd66953f60576b14d3ebac115aa6da6c00. Type expression_statement. Function function() public.
Original source lines [38, 38], graph coordinates [[17, 17]], orig=1, L-audit=1.
Preliminary classification (b) Gap in a specific semantic relation — STATIC identified delegatecall(msg.data) in the fallback. No path leads to setStart in the library in the same file or to its write. Ordinary state-variable edges in the library cannot be interpreted as writes to the caller’s storage.
Candidate — Consider the storage context of delegated calls. Do not bind a library in the same file as the actual target without supporting evidence.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "msg.data", "kinds": ["delegatecall"], "return_handling": "checked_in_require", "target_classes": ["state"], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "address", "var": "fibonacciLibrary"}], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.kinds=delegatecall, external.target_classes=state, external.value_class=none, external.data_class=msg.data, state.write_count=zero, state.read_count=one, guards.kinds=none, condition.present=true, self_condition.operand_classes=state, self_condition.operand_classes=external_result, env.merged=msg.data_sig, env.uses=guard, external.return_handling=checked_in_require, loop.bound=none, function_ctx.visibility=public, function_ctx.is_fallback=true, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- fallback delegatecall to library setter (10583→10587) — original forward direction unreachable, G3R message path None, relations [].
- withdraw delegatecall to library function (10581→10589) — original forward direction unreachable, G3R message path None, relations [].
- library write to caller storage address (10588→10572) — original forward direction unreachable, G3R message path None, relations [].
- delegatecall to payout (10581→10582) — original forward direction 1 hop(s), G3R message path [10581, 10582], relations [['next_line']].

Original statement/function

    require(fibonacciLibrary.delegatecall(msg.data));

### Node-level access control: arbitrary_location_write_simple.sol / 11472

Source SHA bbbdb5367463fd3d1e11b2c569695d8b4734e3f88fcf937a34469a23121b01ab. Type expression_statement. Function function PopBonusCode() public.
Original source lines [27, 27], graph coordinates [[15, 15]], orig=1, L-audit=1.
Preliminary classification (d) Insufficient evidence to localize the cause — The label falls on require(0 <= bonusCodes.length), immediately followed by length--. CFG and state read/write relations exist. STATIC records the state/literal operand classes but omits the tautological nature of the comparison, underflow and storage effects across calls. Operators remain visible in the local text, so the information cannot be considered absent from all inputs.
Candidate — Consider verifying numeric constraints and storage side effects. Establish the required semantics before deciding on an edge or node representation.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "array", "var": "bonusCodes"}], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=zero, state.read_count=one, state.read_indexed=true, guards.kinds=none, condition.present=true, self_condition.operand_classes=state, self_condition.operand_classes=literal, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=public, syntax=literal, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- bound check to decrement (11472→11473) — original forward direction 1 hop(s), G3R message path [11472, 11473], relations [['next_line']].
- indexed write to owner storage declaration (11477→11465) — original forward direction 2 hop(s), G3R message path [11477, 11464, 11465], relations [['WRITES_STATE'], ['next_line']].

Original statement/function

    require(0 <= bonusCodes.length);

### Node-level access control: mapping_write.sol / 12959

Source SHA a4c6ab0924feb97c929511f65e9f86a82ca5efa307aa29dcae69a21d2fc0fbd6. Type expression_statement. Function function set(uint256 key, uint256 value) public.
Original source lines [20, 20], graph coordinates [[9, 9]], orig=1, L-audit=1.
Preliminary classification (b) Gap in a specific semantic relation — The unguarded array index write was identified. The graph reaches the owner declaration through the array declaration and an ordinary next_line edge, but it lacks an alias relation expressing how an indexed write might affect owner storage. Ordinary connectivity does not prove storage aliasing.
Candidate — Consider a restricted representation of storage aliasing and write effects. Avoid guessing specific EVM slots or treating ordinary adjacency as aliasing.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": [{"auth": false, "shape": "array", "var": "map"}]} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=one, state.read_count=zero, state.write_indexed=true, guards.kinds=none, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=public, syntax=assign, syntax=index, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- array write to owner declaration (12959→12953) — original forward direction unreachable, G3R message path [12959, 12954, 12953], relations [['WRITES_STATE'], ['next_line']].
- array write to withdrawal owner guard (12959→12963) — original forward direction unreachable, G3R message path [12959, 12954, 12953, 12963], relations [['WRITES_STATE'], ['next_line'], ['READS_STATE']].

Original statement/function

    map[key] = value;

### Node-level access control: multiowned_vulnerable.sol / 3174

Source SHA ee0df823e630dd8fc538222bfb82ad97fd563b9f1185e3eba3d02dfefd812fc6. Type function_definition. Function function newOwner(address _owner) external returns (bool).
Original source lines [38, 42], graph coordinates [[13, 17]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — The function summary already records external, auth_write=true, state_write=true and sender_guard=false. A DATA_DEF_USE edge reaches the owners write, and a two-hop path via state links the write to the modifier check. There is no direct modifier application edge from withdrawAll to onlyOwner. Information about the unprotected authorization write is at least partially present for this positive case.
Candidate — Distinguish inadequate learning from function summaries from a gap in modifier execution semantics. The 5–7 positive training examples of the same type cannot establish the cause on their own.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [6, 5, 7, 6, 6, 7, 6, 7, 7, 5]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={} / state={} / order={} / guard_status=none / fn_summary={"auth_write": true, "call_then_write": false, "delegatecall": false, "ext_call_in_loop": false, "external_call": false, "loop": false, "selfdestruct": false, "sender_guard": false, "state_write": true, "status": "supported", "timestamp": false, "tx_origin": false, "unknown_fields": [], "write_then_call": false}.
All active STATIC bits — external.value_class=not_applicable, external.data_class=not_applicable, state.write_count=not_applicable, state.read_count=not_applicable, external.return_handling=not_applicable, loop.bound=not_applicable, function_ctx.visibility=external, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, fn_summary.state_write=true, fn_summary.auth_write=true, contract_summary.kind=not_applicable.

- unprotected entry to owner mapping write (3174→3176) — original forward direction 1 hop(s), G3R message path [3174, 3176], relations [['DATA_DEF_USE']].
- owner write to modifier check (3176→3172) — original forward direction 2 hop(s), G3R message path [3176, 3167, 3172], relations [['WRITES_STATE'], ['READS_STATE']].
- withdraw entry to modifier (3183→3171) — original forward direction unreachable, G3R message path [3183, 3184, 13272, 3172, 3171], relations [['next_line'], ['REV_ENV_FLOW'], ['ENV_FLOW'], ['next_line']].

Original statement/function

    function newOwner(address _owner) external returns (bool) {
        require(_owner != 0);
        owners[_owner] = msg.sender;
        return true;
      }

### Node-level access control: proxy.sol / 8854

Source SHA 3016dcfca8050200ae9e64d9bfced9bfb6cb106268c10d714aa13d386c1d1e11. Type expression_statement. Function function forward(address callee, bytes _data) public.
Original source lines [19, 19], graph coordinates [[8, 8]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — The facts already include a delegatecall with param target and param data and the absence of a guard. The public entry point is one hop from the call. The actual dynamic callee’s body is unknown. An unknown target cannot be represented as a bound function without evidence.
Candidate — Information about the local sensitive call is already present. Sample scarcity and dynamic effects are both possible factors, but causal attribution remains unresolved.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "param", "kinds": ["delegatecall"], "return_handling": "checked_in_require", "target_classes": ["param"], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.kinds=delegatecall, external.target_classes=param, external.value_class=none, external.data_class=param, state.write_count=zero, state.read_count=zero, guards.kinds=none, condition.present=true, self_condition.operand_classes=param, self_condition.operand_classes=external_result, external.return_handling=checked_in_require, loop.bound=none, function_ctx.visibility=public, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- public entry to delegatecall (8853→8854) — original forward direction 1 hop(s), G3R message path [8853, 8854], relations [['DATA_DEF_USE', 'next_line']].

Original statement/function

    require(callee.delegatecall(_data));

### Node-level access control: rubixi.sol / 11356

Source SHA a4c33aa1b035feff8e114e5afab6a15e524636d4ea4660459d3b5909272eabed. Type function_definition. Function function DynamicPyramid().
Original source lines [23, 25], graph coordinates [[9, 11]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — DynamicPyramid is an ordinary function in rubixi. The summary records writable authorization state, no sender_guard and is_constructor=false. The creator assignment is one hop from entry and two hops from the onlyowner check.
Candidate — Do not use the function name in the source as the sole criterion. Analyze the existing authorization-write summary and sample scarcity separately.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [6, 5, 7, 6, 6, 7, 6, 7, 7, 5]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={} / state={} / order={} / guard_status=none / fn_summary={"auth_write": true, "call_then_write": false, "delegatecall": false, "ext_call_in_loop": false, "external_call": false, "loop": false, "selfdestruct": false, "sender_guard": false, "state_write": true, "status": "supported", "timestamp": false, "tx_origin": false, "unknown_fields": [], "write_then_call": false}.
All active STATIC bits — external.value_class=not_applicable, external.data_class=not_applicable, state.write_count=not_applicable, state.read_count=not_applicable, external.return_handling=not_applicable, loop.bound=not_applicable, function_ctx.visibility=default, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, fn_summary.state_write=true, fn_summary.auth_write=true, contract_summary.kind=not_applicable.

- public initializer to creator write (11356→11357) — original forward direction 1 hop(s), G3R message path [11356, 11357], relations [['next_line']].
- creator write to onlyowner check (11357→11359) — original forward direction 2 hop(s), G3R message path [11357, 11355, 11359], relations [['WRITES_STATE'], ['READS_STATE']].
- protected function to modifier (11390→11358) — original forward direction unreachable, G3R message path [11390, 11349, 11358], relations [['recursive_method_call'], ['recursive_method_call']].

Original statement/function

    function DynamicPyramid() {
                     creator = msg.sender; //anyone can call this
             }

### Node-level access control: rubixi.sol / 11357

Source SHA a4c33aa1b035feff8e114e5afab6a15e524636d4ea4660459d3b5909272eabed. Type expression_statement. Function function DynamicPyramid().
Original source lines [24, 24], graph coordinates [[10, 10]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — The creator=msg.sender assignment is marked as a state write with auth=true. It has neither a modifier nor a sender_guard. The onlyowner read is two hops away.
Candidate — Relevant local facts already exist, with 7–9 positive training examples of the same type. The evidence does not distinguish model failure to use them from masking by other signals.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": [{"auth": true, "shape": "address", "var": "creator"}]} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=one, state.read_count=zero, state.write_scalar=true, state.write_auth=true, guards.kinds=none, env.merged=msg.sender, env.uses=state, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=default, syntax=assign, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- public initializer to creator write (11356→11357) — original forward direction 1 hop(s), G3R message path [11356, 11357], relations [['next_line']].
- creator write to onlyowner check (11357→11359) — original forward direction 2 hop(s), G3R message path [11357, 11355, 11359], relations [['WRITES_STATE'], ['READS_STATE']].
- protected function to modifier (11390→11358) — original forward direction unreachable, G3R message path [11390, 11349, 11358], relations [['recursive_method_call'], ['recursive_method_call']].

Original statement/function

    creator = msg.sender;

### Node-level access control: simple_suicide.sol / 12756

Source SHA 07ab4f0b502c4d91859f2446f4dd3edf8330000c9e21ddb9940bb70580526300. Type function_definition. Function function sudicideAnyone().
Original source lines [12, 14], graph coordinates [[3, 5]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — The function summary includes selfdestruct=true, external_call=true and sender_guard=false. The function is one hop from selfdestruct. The local pattern is visible without an additional interprocedural path.
Candidate — Examine how rare sensitive operations and unprotected patterns are represented. Additional edges cannot be assumed to resolve the issue.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [6, 5, 7, 6, 6, 7, 6, 7, 7, 5]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={} / state={} / order={} / guard_status=none / fn_summary={"auth_write": false, "call_then_write": false, "delegatecall": false, "ext_call_in_loop": false, "external_call": true, "loop": false, "selfdestruct": true, "sender_guard": false, "state_write": false, "status": "supported", "timestamp": false, "tx_origin": false, "unknown_fields": [], "write_then_call": false}.
All active STATIC bits — external.value_class=not_applicable, external.data_class=not_applicable, state.write_count=not_applicable, state.read_count=not_applicable, external.return_handling=not_applicable, loop.bound=not_applicable, function_ctx.visibility=default, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, fn_summary.external_call=true, fn_summary.selfdestruct=true, contract_summary.kind=not_applicable.

- public entry to selfdestruct (12756→12757) — original forward direction 1 hop(s), G3R message path [12756, 12757], relations [['next_line']].

Original statement/function

    function sudicideAnyone() {
        selfdestruct(msg.sender);
      }

### Node-level access control: simple_suicide.sol / 12757

Source SHA 07ab4f0b502c4d91859f2446f4dd3edf8330000c9e21ddb9940bb70580526300. Type expression_statement. Function function sudicideAnyone().
Original source lines [13, 13], graph coordinates [[4, 4]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — STATIC already records selfdestruct(msg.sender) and the absence of a guard. The entry CFG and msg.sender environment edge are present.
Candidate — The available evidence does not attribute this false negative to missing interprocedural semantics.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": ["selfdestruct"], "return_handling": "ignored", "target_classes": ["msg.sender"], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.kinds=selfdestruct, external.target_classes=msg.sender, external.value_class=none, external.data_class=none, state.write_count=zero, state.read_count=zero, guards.kinds=none, env.merged=msg.sender, env.uses=call, external.return_handling=ignored, loop.bound=none, function_ctx.visibility=default, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- public entry to selfdestruct (12756→12757) — original forward direction 1 hop(s), G3R message path [12756, 12757], relations [['next_line']].

Original statement/function

    selfdestruct(msg.sender);

### Node-level access control: unprotected0.sol / 10847

Source SHA 8cfc8702a1a0afe407c2ea83e0c48e97909f66af1955ee5e1321f1dc2818a045. Type function_definition. Function function changeOwner(address _newOwner)          public.
Original source lines [25, 29], graph coordinates [[13, 17]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — changeOwner omits the onlyowner modifier defined in the source. Its summary includes auth_write=true and has_modifier=false. The owner assignment is one hop from entry. Sharing a contract with the unused modifier creates a two-hop connection that does not imply protection by the modifier.
Candidate — Distinguish ordinary connectivity from actual protection. The current summary already records the unprotected write.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [6, 5, 7, 6, 6, 7, 6, 7, 7, 5]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={} / state={} / order={} / guard_status=none / fn_summary={"auth_write": true, "call_then_write": false, "delegatecall": false, "ext_call_in_loop": false, "external_call": false, "loop": false, "selfdestruct": false, "sender_guard": false, "state_write": true, "status": "supported", "timestamp": false, "tx_origin": false, "unknown_fields": [], "write_then_call": false}.
All active STATIC bits — external.value_class=not_applicable, external.data_class=not_applicable, state.write_count=not_applicable, state.read_count=not_applicable, external.return_handling=not_applicable, loop.bound=not_applicable, function_ctx.visibility=public, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, fn_summary.state_write=true, fn_summary.auth_write=true, contract_summary.kind=not_applicable.

- public entry to owner write (10847→10848) — original forward direction 1 hop(s), G3R message path [10847, 10848], relations [['DATA_DEF_USE', 'next_line']].
- unprotected function to unused modifier (10847→10842) — original forward direction unreachable, G3R message path [10847, 10840, 10842], relations [['recursive_method_call'], ['recursive_method_call']].

Original statement/function

    function changeOwner(address _newOwner)
             public
         {
            owner = _newOwner;
         }

### Node-level access control: wallet_02_refund_nosub.sol / 11913

Source SHA 3bf849eea5a234dcf2755aa526f934b3edfa560ee7eac3d70385887e3bc6ff79. Type expression_statement. Function function refund() public.
Original source lines [36, 36], graph coordinates [[18, 18]], orig=1, L-audit=1.
Preliminary classification (d) Insufficient evidence to localize the cause — refund transfers funds from balances without a corresponding deduction in the function. STATIC identifies a transfer with an amount derived from state. Two-hop paths through shared declarations lead to writes in deposit and another function, withdraw. These paths cannot express the cross-transaction invariant requiring refund to deduct the balance or establish safety.
Candidate — Consider state-update completeness and repeated-call semantics. A missing update cannot be represented by a fictitious write edge.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": ["transfer"], "return_handling": "ignored", "target_classes": ["msg.sender"], "uninvoked_call_value": false, "value_attached": true, "value_class": "state"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "mapping", "var": "balances"}], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.kinds=transfer, external.value_attached=true, external.target_classes=msg.sender, external.value_class=state, external.data_class=none, state.write_count=zero, state.read_count=one, state.read_indexed=true, guards.kinds=none, env.merged=msg.sender, env.uses=call, external.return_handling=ignored, loop.bound=none, function_ctx.visibility=public, syntax=index, syntax=deep_member, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- refund to deposit write through shared state (11913→11907) — original forward direction unreachable, G3R message path [11913, 11902, 11907], relations [['REV_READS_STATE'], ['READS_STATE', 'REV_WRITES_STATE']].
- refund to different function balance debit (11913→11911) — original forward direction unreachable, G3R message path [11913, 11902, 11911], relations [['REV_READS_STATE'], ['READS_STATE', 'REV_WRITES_STATE']].

Original statement/function

    msg.sender.transfer(balances[msg.sender]);

### Node-level access control: wallet_03_wrong_constructor.sol / 7893

Source SHA 6f5e18f2dbfb404c4bece60b475d17bd49d66ad3da34cffee8a47f7326ae0aa9. Type function_definition. Function function initWallet() public.
Original source lines [19, 21], graph coordinates [[5, 7]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — initWallet is an ordinary public function with is_constructor=false. The summary records auth_write=true and sender_guard=false. The creator assignment is one hop from entry.
Candidate — Local clues about repeated invocation are present in the input. Assess these separately from sample scarcity.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [6, 5, 7, 6, 6, 7, 6, 7, 7, 5]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={} / state={} / order={} / guard_status=none / fn_summary={"auth_write": true, "call_then_write": false, "delegatecall": false, "ext_call_in_loop": false, "external_call": false, "loop": false, "selfdestruct": false, "sender_guard": false, "state_write": true, "status": "supported", "timestamp": false, "tx_origin": false, "unknown_fields": [], "write_then_call": false}.
All active STATIC bits — external.value_class=not_applicable, external.data_class=not_applicable, state.write_count=not_applicable, state.read_count=not_applicable, external.return_handling=not_applicable, loop.bound=not_applicable, function_ctx.visibility=public, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, fn_summary.state_write=true, fn_summary.auth_write=true, contract_summary.kind=not_applicable.

- public initializer to creator write (7893→7894) — original forward direction 1 hop(s), G3R message path [7893, 7894], relations [['next_line']].
- creator write to migration guard (7894→7903) — original forward direction 2 hop(s), G3R message path [7894, 7891, 7903], relations [['WRITES_STATE'], ['READS_STATE']].

Original statement/function

    function initWallet() public {
             creator = msg.sender;
         }

### Node-level access control: wallet_03_wrong_constructor.sol / 7894

Source SHA 6f5e18f2dbfb404c4bece60b475d17bd49d66ad3da34cffee8a47f7326ae0aa9. Type expression_statement. Function function initWallet() public.
Original source lines [20, 20], graph coordinates [[6, 6]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — The creator=msg.sender assignment was identified as an unguarded write to authorization state. A two-hop state relation connects it to the authorization check in migrateTo.
Candidate — New edges are unnecessary for some persistent false negatives. The relevant state and permission facts already exist in this case.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": [{"auth": true, "shape": "address", "var": "creator"}]} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=one, state.read_count=zero, state.write_scalar=true, state.write_auth=true, guards.kinds=none, env.merged=msg.sender, env.uses=state, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=public, syntax=assign, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- public initializer to creator write (7893→7894) — original forward direction 1 hop(s), G3R message path [7893, 7894], relations [['next_line']].
- creator write to migration guard (7894→7903) — original forward direction 2 hop(s), G3R message path [7894, 7891, 7903], relations [['WRITES_STATE'], ['READS_STATE']].

Original statement/function

    creator = msg.sender;

### Node-level access control: wallet_04_confused_sign.sol / 9865

Source SHA 5ec3d85c76b1f1a15ec1295085087f1d969742bdc2aaf9c6fb1a79bfffa8735d. Type expression_statement. Function function withdraw(uint256 amount) public.
Original source lines [30, 30], graph coordinates [[13, 13]], orig=1, L-audit=1.
Preliminary classification (d) Insufficient evidence to localize the cause — The source uses amount >= balances[msg.sender], one hop from payment and two from deduction. STATIC retains only the presence of a condition and the operand classes, with no dedicated bit for comparison direction. CODE/CTX still contains >=.
Candidate — The issue could involve fine-grained representation of numeric conditions or learning. Current evidence cannot distinguish them. Leave this batch’s features unchanged.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [9, 8, 7, 9, 9, 8, 9, 8, 8, 9]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "mapping", "var": "balances"}], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=none / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=zero, state.read_count=one, state.read_indexed=true, guards.kinds=none, condition.present=true, self_condition.operand_classes=msg.sender, self_condition.operand_classes=state, self_condition.operand_classes=param, env.merged=msg.sender, env.uses=guard, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=public, syntax=index, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- comparison to payout (9865→9866) — original forward direction 1 hop(s), G3R message path [9865, 9866], relations [['next_line']].
- comparison to balance debit (9865→9867) — original forward direction 2 hop(s), G3R message path [9865, 9866, 9867], relations [['next_line'], ['next_line']].

Original statement/function

    require(amount >= balances[msg.sender]);

### Node-level reentrancy: etherbank.sol / 15759

Source SHA 63d14a7dd1a1f2f6f5cdc04be0c509606012af3742dff18a671519c56a63ec36. Type expression_statement. Function function withdrawBalance().
Original source lines [21, 21], graph coordinates [[12, 12]], orig=1, L-audit=1.
Preliminary classification (a) Label location or scope requires review — The label follows the original authors’ line-level projection. The call and throw both occur on original source line 21, so the nested throw also receives a positive label despite not being an external call itself. A CFG edge connects the call condition to throw. Missing this node cannot be equated directly with missing a separate attack or used to justify an unauthorized label change. The order.status value is unknown.
Candidate — Review the statement-level evaluation location first. This finding alone does not necessitate adding a relation.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [3, 2, 4, 2, 3, 5, 3, 2, 2, 2]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "unknown", "write_then_call": false} / guard_status=present / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=zero, state.read_count=zero, guards.kinds=if_branch, guards.operands=msg.sender, guards.operands=local, guards.operands=external_result, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=default, syntax=exit, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable, unknown.order=true.

- call condition to throw (15757→15759) — original forward direction 1 hop(s), G3R message path [15757, 15759], relations [['pos_next']].
- call condition to later balance clear (15757→15760) — original forward direction 2 hop(s), G3R message path [15757, 15758, 15760], relations [['neg_next'], ['next_line']].

Original statement/function

    throw;

### Node-level reentrancy: modifier_reentrancy.sol / 8498

Source SHA 5675bc25a679e6e3cae0252605b00ab569a66757e91fbcf8873b5994960cbef7. Type function_definition. Function function airDrop() hasNoBalance supportsToken  public.
Original source lines [15, 17], graph coordinates [[5, 7]], orig=1, L-audit=1.
Preliminary classification (b) Gap in a specific semantic relation — The airDrop header contains two modifiers. The support check includes an external call, and the attack contract contains a callback. The graph includes function-level call edges and a two-hop path via ENV_SOURCE but lacks explicit airDrop-to-modifier application and execution-order relations. The function summary records external_call=false, indicating that the modifier’s external call effect was not incorporated. There are only 0–1 positives of the same function type in inner_train.
Candidate — Consider restricted modifier application and call-effect summaries. The node cannot be described as completely disconnected.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [0, 0, 1, 1, 1, 0, 1, 1, 1, 1]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={} / state={} / order={} / guard_status=none / fn_summary={"auth_write": false, "call_then_write": false, "delegatecall": false, "ext_call_in_loop": false, "external_call": false, "loop": false, "selfdestruct": false, "sender_guard": true, "state_write": true, "status": "supported", "timestamp": false, "tx_origin": false, "unknown_fields": [], "write_then_call": false}.
All active STATIC bits — external.value_class=not_applicable, external.data_class=not_applicable, state.write_count=not_applicable, state.read_count=not_applicable, external.return_handling=not_applicable, loop.bound=not_applicable, function_ctx.visibility=public, function_ctx.has_modifier=true, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, fn_summary.state_write=true, fn_summary.sender_guard=true, contract_summary.kind=not_applicable.

- airDrop to supportsToken modifier (8498→8500) — original forward direction unreachable, G3R message path [8498, 8511, 8500], relations [['external_call'], ['internal_call']].
- modifier check to body write (8501→8499) — original forward direction unreachable, G3R message path [8501, 18485, 8499], relations [['REV_ENV_FLOW'], ['ENV_FLOW']].
- callback callsite to airDrop (8515→8498) — original forward direction unreachable, G3R message path [8515, 18485, 8499, 8498], relations [['REV_ENV_FLOW'], ['ENV_FLOW'], ['next_line']].
- callback function to airDrop (8511→8498) — original forward direction 1 hop(s), G3R message path [8511, 8498], relations [['external_call']].

Original statement/function

    function airDrop() hasNoBalance supportsToken  public{
        tokenBalance[msg.sender] += 20;
      }

### Node-level reentrancy: reentrancy_bonus.sol / 12

Source SHA 628f60b16c878d8dfe5a271a26f6a83574fbeaae27a62a059467dab8974db332. Type expression_statement. Function function getFirstWithdrawalBonus(address recipient) public.
Original source lines [28, 28], graph coordinates [[15, 15]], orig=1, L-audit=1.
Preliminary classification (b) Gap in a specific semantic relation — withdrawReward contains an external call, after which the caller writes claimedBonus. An internal_call connects caller 9 to callee 4. Call site 12 is two hops from callee 4. External call 7 in the callee is three hops from subsequent write 13. Node 12 has empty external.kinds and call_then_write=false. Call effects and interprocedural order after return lack explicit representations.
Candidate — Consider call-site binding, restricted callee effects and post-return dependencies. The three-hop path reflects a limitation of the current two-layer message passing. It cannot establish that additional edges will improve results.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [3, 2, 4, 2, 3, 5, 3, 2, 2, 2]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": [], "return_handling": "not_applicable", "target_classes": [], "uninvoked_call_value": false, "value_attached": false, "value_class": "none"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": []} / order={"call_then_write": false, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=present / fn_summary={}.
All active STATIC bits — external.value_class=none, external.data_class=none, state.write_count=zero, state.read_count=zero, guards.kinds=require, guards.operands=state, guards.operands=param, external.return_handling=not_applicable, loop.bound=none, function_ctx.visibility=public, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- callsite to callee (12→4) — original forward direction unreachable, G3R message path [12, 9, 4], relations [['REV_DATA_DEF_USE'], ['internal_call']].
- caller function to callee (9→4) — original forward direction 1 hop(s), G3R message path [9, 4], relations [['internal_call']].
- callee external call to caller post-call write (7→13) — original forward direction unreachable, G3R message path [7, 4, 9, 13], relations [['REV_DATA_DEF_USE'], ['internal_call'], ['DATA_DEF_USE']].

Original statement/function

    withdrawReward(recipient);

### Node-level reentrancy: reentrancy_dao.sol / 8315

Source SHA e507ae792671a38307734b38b8d35abf062a7e78889e0178f8647838a2527dd2. Type new_variable. Function function withdrawAll() public.
Original source lines [18, 18], graph coordinates [[9, 9]], orig=1, L-audit=1.
Preliminary classification (c) Relevant inputs present but few positive examples of the same type — The call was identified, with a local amount, assigned_checked and call_then_write=true. A two-hop CFG/DATA_DEF_USE path reaches zeroing node 8317. Only 1–4 non-SolidiFI positives of the same type occur per fold. This evidence does not directly attribute the false negative to missing local information about a write after a call.
Candidate — Examine rare patterns and representation learning. The small sample is descriptive evidence only and cannot establish inadequate training as the cause.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [3, 2, 3, 3, 3, 3, 2, 3, 4, 1]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": ["call"], "return_handling": "assigned_checked", "target_classes": ["msg.sender"], "uninvoked_call_value": false, "value_attached": true, "value_class": "local"} / state={"array_size_change": false, "reads": [], "status": "supported", "writes": []} / order={"call_then_write": true, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=present / fn_summary={}.
All active STATIC bits — external.kinds=call, external.value_attached=true, external.target_classes=msg.sender, external.value_class=local, external.data_class=none, state.write_count=zero, state.read_count=zero, order.call_then_write=true, guards.kinds=if_branch, guards.operands=local, guards.operands=literal, env.merged=msg.sender, env.uses=call, external.return_handling=assigned_checked, loop.bound=none, function_ctx.visibility=public, syntax=deep_member, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable.

- external call to balance clear (8315→8317) — original forward direction 2 hop(s), G3R message path [8315, 8316, 8317], relations [['DATA_DEF_USE', 'next_line'], ['next_line']].

Original statement/function

    bool callResult = msg.sender.call.value(oCredit)();

### Node-level reentrancy: spank_chain_payment.sol / 12958

Source SHA 15724a9aecd227749e4e3441bf408892ead6639d7c2830b116014183fb537d09. Type expression_statement. Function function LCOpenTimeout(bytes32 _lcID) public.
Original source lines [426, 426], graph coordinates [[293, 293]], orig=1, L-audit=1.
Preliminary classification (d) Insufficient evidence to localize the cause — The ETH transfer and subsequent delete appear in the source. STATIC records call_then_write. The shortest two-hop message path to delete node 12962 passes through DATA_DEF_USE for a function parameter, without a dedicated ordering edge. Interpretation depends on callback feasibility and call type. Current evidence is insufficient to localize the cause.
Candidate — Retain the unknown projection/state diagnostics and the original label. This round does not assess actual exploitability.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [3, 2, 4, 2, 3, 5, 3, 2, 2, 2]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": ["transfer"], "return_handling": "ignored", "target_classes": ["literal", "param", "state"], "uninvoked_call_value": false, "value_attached": true, "value_class": "state"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "mapping", "var": "Channels"}], "status": "supported", "writes": []} / order={"call_then_write": true, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": null, "reachable_from_ext_call": false, "status": "supported", "write_then_call": false} / guard_status=present / fn_summary={}.
All active STATIC bits — external.kinds=transfer, external.value_attached=true, external.target_classes=param, external.target_classes=state, external.target_classes=literal, external.value_class=state, external.data_class=none, state.write_count=zero, state.read_count=one, state.read_indexed=true, order.call_then_write=true, guards.kinds=require, guards.kinds=if_branch, guards.operands=msg.sender, guards.operands=state, guards.operands=param, guards.operands=literal, guards.operands=timestamp, external.return_handling=ignored, loop.bound=none, function_ctx.visibility=public, syntax=index, syntax=literal, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable, unknown.projection=true.

- caller to stored token transfer target (12953→12891) — original forward direction 1 hop(s), G3R message path [12953, 12891], relations [['external_call']].
- token callsite to stored transfer function (12961→12891) — original forward direction unreachable, G3R message path [12961, 12953, 12891], relations [['REV_DATA_DEF_USE'], ['external_call']].
- ETH transfer to channel deletion (12958→12962) — original forward direction unreachable, G3R message path [12958, 12953, 12962], relations [['REV_DATA_DEF_USE'], ['DATA_DEF_USE']].
- token transfer to channel deletion (12961→12962) — original forward direction unreachable, G3R message path [12961, 12953, 12962], relations [['REV_DATA_DEF_USE'], ['DATA_DEF_USE']].

Original statement/function

    Channels[_lcID].partyAddresses[0].transfer(Channels[_lcID].ethBalances[0]);

### Node-level reentrancy: spank_chain_payment.sol / 12961

Source SHA 15724a9aecd227749e4e3441bf408892ead6639d7c2830b116014183fb537d09. Type expression_statement. Function function LCOpenTimeout(bytes32 _lcID) public.
Original source lines [430, 430], graph coordinates [[296, 296]], orig=1, L-audit=1.
Preliminary classification (d) Insufficient evidence to localize the cause — The token.transfer call has a function-level external_call to 12891 and a two-hop message path to delete. Existing facts classify it as transfer with value_attached=true, the same broad category as the native currency transfer at 12958. A shared method name does not establish equivalent call semantics. The sender identity comparison involving struct member access went unrecognized as a sender_guard, and a projection diagnostic is present.
Candidate — Consider checking the accuracy of call receiver types and restricted struct-member guards. Current evidence cannot establish that these caused the false negative. Do not change this batch’s inputs on that basis.
Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — [3, 2, 4, 2, 3, 5, 3, 2, 2, 2]. These are counts by node type. The number of examples with an identical vulnerability pattern may differ.
STATIC/facts: external={"data_class": "none", "kinds": ["transfer"], "return_handling": "checked_in_require", "target_classes": ["param", "state"], "uninvoked_call_value": false, "value_attached": true, "value_class": "state"} / state={"array_size_change": false, "reads": [{"auth": false, "shape": "mapping", "var": "Channels"}], "status": "supported", "writes": []} / order={"call_then_write": true, "dominated_by_ext_call": false, "ext_call_in_loop": false, "pre_ext_call": {"node": 12958, "offset": -2}, "reachable_from_ext_call": true, "status": "supported", "write_then_call": false} / guard_status=present / fn_summary={}.
All active STATIC bits — external.kinds=transfer, external.value_attached=true, external.target_classes=param, external.target_classes=state, external.value_class=state, external.data_class=none, state.write_count=zero, state.read_count=one, state.read_indexed=true, order.reachable_from_ext_call=true, order.call_then_write=true, guards.kinds=require, guards.kinds=if_branch, guards.operands=msg.sender, guards.operands=state, guards.operands=param, guards.operands=literal, guards.operands=timestamp, condition.present=true, self_condition.operand_classes=state, self_condition.operand_classes=param, self_condition.operand_classes=literal, self_condition.operand_classes=external_result, external.return_handling=checked_in_require, loop.bound=none, function_ctx.visibility=public, syntax=index, syntax=deep_member, syntax=literal, state_decl.shape=not_applicable, state_decl.write_functions=not_applicable, contract_summary.kind=not_applicable, unknown.projection=true.

- caller to stored token transfer target (12953→12891) — original forward direction 1 hop(s), G3R message path [12953, 12891], relations [['external_call']].
- token callsite to stored transfer function (12961→12891) — original forward direction unreachable, G3R message path [12961, 12953, 12891], relations [['REV_DATA_DEF_USE'], ['external_call']].
- ETH transfer to channel deletion (12958→12962) — original forward direction unreachable, G3R message path [12958, 12953, 12962], relations [['REV_DATA_DEF_USE'], ['DATA_DEF_USE']].
- token transfer to channel deletion (12961→12962) — original forward direction unreachable, G3R message path [12961, 12953, 12962], relations [['REV_DATA_DEF_USE'], ['DATA_DEF_USE']].

Original statement/function

    require(Channels[_lcID].token.transfer(Channels[_lcID].partyAddresses[0], Channels[_lcID].erc20Balances[0]),"CreateChannel: token transfer failure");

Counts by category — {"b": 5, "d": 5, "c": 10, "a": 1}. Category (c) does not establish that a small sample caused the false negatives. Category (b) does not guarantee that adding relations will help.

## 6. Existing diagnostics and limits of interpretation

- NS-P6c evaluated only 30 S4g fits. They cannot substitute for S4 with its missing weights. Removing CTX/STATIC changes predictions, demonstrating sensitivity to the intervention. An independent semantic contribution remains unproven.
- After NS-P6c2 restricted each field to applicable nodes, CODE could linearly predict some STATIC fields. CTX derives from the same facts, so high predictability from CTX measures encoding fidelity and does not establish independent new information. Low AUC also cannot establish the absence of information in CODE.
- The NS-P7c teacher used only the summary and function intent, excluding role. Cosine similarities between node-type means are already high. Teacher reconstruction residuals may contain information, noise and nonlinear components. The unreconstructible component cannot all be ascribed to useful new semantics. The summary may still contain errors.
- The S6/S5 HGT results address whether the teacher and student improve detection. Access control gains with S5 came primarily from fewer false positives. It still missed 18/20 non-SolidiFI positives. S6 covered more positives without a significant improvement on the primary endpoint.

## 7. Historical costs and resources

Fit hours sum fit_seconds from the source resources.csv files. Successful process hours sum total_seconds from receipts and include assembly and other overheads. The two columns overlap and must not be added. Neither measures integrated GPU utilization. Both exclude failed attempts, diagnostics and controller wait time.

|Batch|Formal fits|Fit hours|Successful process hours|Minimum free memory on entire GPU (MiB)|Peak allocated/reserved (MiB)|
|---|---:|---:|---:|---:|---:|
|NA|240|7.6805|10.4816|34|1958.70/2386|
|NB|120|4.5967|6.5309|40|2044.68/2386|
|NC1|30|1.1355|1.7129|42|2031.81/2422|
|NC2|60|2.3011|3.4624|34|2031.81/2368|

LLM generation took 26812.33 seconds (7.4479 hours). Teacher sentence-vector encoding took 30.69 seconds. The 30 CPU student fits and diagnostics took 289.23 seconds, excluding most SHA and final export preparation. S8 reused the S5 students. Shared costs are counted once across tasks. See preprocessing_costs.json for the original references. NS-P9 performed 0 GPU runs.

## 8. Candidate baselines for the next stage (user decision)

|Candidate|Primary node-level reentrancy BF1 and existing tests|Non-SolidiFI reentrancy / access control TP,FP,FN|Dependencies|Mean fit seconds (contract reentrancy / contract access control / node reentrancy / node access control)|
|---|---|---|---|---|
|S0o|99.6247% / Reference, no self-comparison|20,11,12 / 0,3,20|Original tokenizer/512 token IDs + HGT. No additional CODE, CTX or teacher required|106.4 / 98.5 / 140.2 / 120.3|
|S2|99.8265% / Holm p=0.03906 vs S0o|25,5,7 / 2,9,18|CodeT5+ CODE + HGT|119.9 / 101.3 / 119.9 / 119.6|
|S4|99.7721% / Holm p=0.07422 vs S0o, p=0.22127 vs S2|25,7,7 / 2,10,18|CodeT5+ CODE/CTX + facts/STATIC + HGT|139.7 / 116.8 / 130.2 / 145.6|
|S5|99.7803% / Holm p=0.64560 vs S4, p=0.27368 vs S8|25,9,7 / 2,0,18|S4 + within-fold CPU student. Student training requires the teacher. Deployment requires no online LLM|135.3 / 115.4 / 130.9 / 143.2|
|S6|99.7231% / Single test p=0.95925 vs S4|26,8,6 / 5,4,15|S4 + LLM descriptions/BGE teacher encoding, cacheable offline|140.2 / 120.4 / 129.7 / 148.8|

See baseline_candidates.csv for the complete metrics and timing ranges across all four tasks for each candidate. The highest current score does not determine selection automatically. Different levels of granularity remain separate, without a combined F1.

## 9. Limitations and factual corrections to the template

- A single seed was used on the local RTX3050. The fold standard deviation describes variability across folds and cannot estimate variance across repeated seeds. The current grouped nested CV differs from the earlier paper_kfold protocol. Score differences alone cannot establish superiority over the paper.
- SolidiFI predominates, but FN counts are not uniformly 0. In the node table for the six configurations, S0o had 4 SolidiFI reentrancy FNs each at best and last. S6 had 2 at last. All other listed conditions had 0. See cohort_scores.csv for the full denominators. High overall F1 can coexist with low recall on real cases.
- Reentrancy covers 142 contract files, 28–29 per fold. Access control covers 114 files, 22–23 per fold. One file changes accuracy by approximately 100/n percentage points. BF1 does not change by a fixed 3.4 percentage points. See contract_fold_sizes.json for actual fold sizes.
- Descriptions and filtering by a local 3B LLM cannot guarantee semantic correctness. Unverifiable teacher outputs retain the unverified designation. Excluding role cannot rule out similar errors in the summary.
- L-audit is not a gold standard. Graphs, labels, folds, features, initial values and historical artifacts remain unchanged. Every disputed node is retained, and difficult files remain in the analysis.
- The primary view retains original names. REV_* in G3R supports message flow and does not imply a reverse dependency. Paths, semantic validity, feasible execution and actual model use are considered separately.
- **The final experiment is planned for a server with sufficient GPU memory. The current memory limit applies to the local machine only.** Server runs will form a separate batch. Local and server results will remain separate in paired analyses.
- This round ends with a read-only synthesis. It adds no seeds, vulnerability categories, independent tests, models or edge extensions. The user will choose the next baseline and research direction.

## 10. Acceptance and reproducibility

All 900 metric records and their source aggregates agree bit for bit. Missing inputs or SHA mismatches trigger rejection. Outputs use exclusive creation. Per-positive tables agree with N-C1/N-C2. ASTs, STATIC fields, graph paths and label provenance can be checked for 21 persistent false negatives and 10 false positives. The read-only frozen 8H load check passed. All 354 computational source files match runtime_resume_v2.
Three integration failures during development of the new aggregator remain documented. They involved extra fields in secondary original-label rows, a duplicate n field and row_key for auxiliary environment nodes. Only the current aggregator was corrected. Existing artifacts remain unchanged. The valid collection is collection_attempt3 and the case collection is cases_attempt2. See README and verification for verification commands and results. These development failures were excluded from model training failure counts.
Machine-readable entry points include fold_metrics.json, aggregates.json, registered_inference.json, positive_nodes_best/last.csv, reviewed_cases.json, paths_and_labels.json and baseline_candidates.csv. Every statistic is traceable to a source SHA.
