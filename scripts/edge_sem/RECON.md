# EdgeSem EP0 preliminary assessment report (Codex)

Date 2026-11-10. Based on PROMPTS r3, shared context §4.1 and EP0 §4.2. Actual HEAD was ce8fa93a3b795f9daff1e64ca0363be0b8c09129.
This round completed input verification, semantic and edge statistics for four tasks and three CPU probes. Formal training runs totaled 0, optimizer steps 0 and GPU runs 0. No F4, edge features or production models were generated. Completion of EP0 does not establish acceptance of all subsequent plans.
All machine-readable evidence is in recon.json and artifacts/ep0_v1/. All paths were obtained from verified historical manifests and plans. The assessment probes loaded no historical pt weights. Regression testing retained the existing synthetic serialization cases.

## 1. Input identity and historical configuration

8H plan SHA cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c. The plan.seal SHA is bd43c31ed0bec7a013524d088220378ca23bbf202e72917a18a8bcbdfbfa79fb.
Graph store SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4. The store.seal SHA is c12cb77c0e4e311e0ac7410e268c50ab5f82c203c1a69ebbf7075f48a7943bde.
For all four tasks, inputs.json records F0/F3, source code, L1–L3 evidence, anonymized feature manifests/NPZ files, grouped folds, label_view, zero-step preparation manifests and historical G3R receipts individually. Every file used underwent prior SHA verification. Anonymized inputs served only to verify historical 8H integration. A new primary view still requires user approval.
Historical node settings were initial_lr=0.0002, max_lr=0.005 and div_factor=25. The corresponding contract settings were 0.0005, 0.01 and 20. See inputs.json for the remaining settings, including 50/50 schedule/max epochs, patience 7, delta 0.001, hidden size 128, 2 layers, 8 heads, shared_projection and mean. Verification used each task’s actual configuration independently of abbreviated descriptions in the text.

| Task | Epochs actually completed (per fold, 1-based counts) | Best epoch (1-based) |
|---|---|---|
|access_control_contract|[15, 13, 15, 14, 15]|[8, 6, 8, 7, 8]|
|access_control_node|[24, 22, 37, 28, 19, 20, 19, 21, 19, 20]|[18, 22, 32, 28, 13, 13, 12, 21, 17, 13]|
|reentrancy_contract|[23, 15, 15, 16, 15]|[17, 8, 8, 9, 8]|
|reentrancy_node|[28, 25, 23, 22, 22, 26, 22, 25, 23, 23]|[21, 18, 17, 15, 15, 19, 16, 18, 17, 16]|

The original best/last fields use 0-based indices. We read the receipts and final_result/history/effective_config and verified hashes and epoch counts. Predictions were excluded from model selection. Additional P2 epochs can be estimated by subtracting the completed epoch count from 50. This calculation provides no estimate of actual server runtime.

## 2. Edge types, directions and parameter counts

| Task | Stored canonical relations | G3R merge | typed | Additional parameters per layer | Typed relations with <20 edges |
|---|---:|---:|---:|---:|---:|
|access_control_contract|122|235|244|36936|110|
|access_control_node|117|225|234|36936|114|
|reentrancy_contract|123|233|246|53352|102|
|reentrancy_node|110|212|220|32832|94|

Each task’s JSON lists canonical relations and edge counts before reflection, after base reflection, for G3R and for typed. Merges of identical types and collisions between reverse keys and existing forward keys are listed separately. The typed graph was generated only in probe memory, leaving the stored graph unchanged. The parameter difference is ΔR×(2×8×16²+8). For the two-layer backbone, the difference is 2 times this value. Sparse relations retain separate parameters and all edges.

## 3. CFGs, back edges and projection

| Task | Functions with bodies | CFG/dominance support | Full postdominance coverage on finite exit paths | Semantic back edges | Corresponding next_line | cf_back |
|---|---:|---:|---:|---:|---:|---|
|access_control_contract|3306|2943|2943|34|32|Disabled|
|access_control_node|2019|1918|1918|31|29|Disabled|
|reentrancy_contract|3569|3297|3297|26|26|Disabled|
|reentrancy_node|2101|2018|2018|26|26|Disabled|

We reused FileCFG’s legacy CFGBuilder→V2CFGBuilder path and version metadata because this path shares event anchors with sealed L1 and NodeSem. All CFG blocks were retained. Dominance was computed from the entry. A natural back edge was identified only when its target dominated its source. Projection traversed only event-free blocks to locate the nearest event, then matched the HCG using exact AST anchors. Final counts included only next_line edges already present in the original graph. Source line numbers played no role in identifying back edges.
Postdominance was computed by connecting reachable real exits to a virtual exit for analysis. Coverage is limited to finite paths reaching an exit and provides no proof that all executions terminate. Unsupported functions, missing event anchors and unprojected AST statements were recorded by file. Every task had fewer than 50 modifiable next_line back edges, so cf_back was disabled under the established rule.
Anonymized source code was reconstructed in memory from the sealed 8G replacement records without writing separate files. Projector rejects a graph paired directly with the original code text. After reusing the existing node_code_view to change only the temporary copy’s code, the AST ID→original graph node mappings matched exactly for 384/384 task files. This check constitutes neither a new anonymization experiment nor full acceptance of edge semantic invariance.

## 4. Feasibility of new relations (counts only)

| Task | MOD_APPLY candidates/bindings/graph endpoints | CALL_SITE unique bindings/graph endpoints | GUARDS records/mappable records/deduplicated edges |
|---|---|---|---|
|access_control_contract|551/528/527|512/510|8165/6767/6701|
|access_control_node|204/195/195|188/186|4537/3822/3787|
|reentrancy_contract|566/549/549|488/486|10274/8928/8828|
|reentrancy_node|187/178/178|182/180|6956/6340/6305|

For each category, the projected edge count including REV equals the deduplicated forward edge count ×2. See prospective_relations for each task for the breakdown by canonical relation. MOD_APPLY binding counts and GuardAnalyzer.audit are recorded separately. The former checks only definition identity binding, while the latter also checks placeholders, arguments and guards. They cannot be treated as a single success criterion.
CALL_SITE first distinguishes built-ins, events, type conversions, libraries and member calls across all expressions, then reports internal function resolution. The initial coarse scan classified built-ins such as require as unknown. The authoritative final denominator is in call_classification.json. Each node task retained 13 unresolved overloads and 3 unresolved super calls. The conditional projection rates of 180/182 and 186/188 cannot be reported as overall internal call recall.
The JSON records complete GUARDS distributions by kind and count per statement. Reentrancy nodes have 616 modifier records and access control nodes have 715, with 0 currently mapped in either task. The actual _anchor is modifier_invocation. Mappable ordinary guard records cannot compensate for missing modifier source endpoints. Projected GUARDS counts include only the currently mappable set. The planned modifier edges remain incomplete.

## 5. Sources for the 73 attribute bits

The recon.json.attribute_slots field enumerates the source, status and limitations of each bit. The file attribute_sources.json lists fact fields, observed enumerations and L1 evidence keys for all four tasks.
- L1 has no strong/weak update flag. Bit 15 remains 0 as specified by the template. This provides no proof that every edge represents a strong update.
- The observed dfg variable kind values include local, parameter and return. The template’s four categories leave return unspecified. Objects contain only var/kind/from_offset and lack a type field.
- The state.writes.shape field describes declaration types such as integer/address/mapping/array/struct_contract. It cannot directly represent scalar/mapping/array/struct_member access modes. The syntax field also fails to express all decl/param/incdec distinctions directly.
- The source of READS_STATE is a state declaration. Its use as an intrafunction def for cross-call path checks requires clarification of applicability.
- All env_source values and per-file counts were recorded. Pragmas were parsed with the frozen interval parser. Missing or unsupported cases were marked unknown without inferring compiler versions.
- AST identities in graph DOT labels serve only for exact Projector alignment. Vulnerability labels play no role in determining relations. CPU probe B reads frozen L-audit labels separately for the supervised loss.

## 6. CPU integration probes

A used reentrancy node fold 0 and a fresh G3R anchor model. The DGL graph and layers were reconstructed as originally defined and all parameters were copied. The state digests matched and eval forward outputs were bitwise identical, with a maximum absolute difference of 0.
B used a typed model with 220 canonical relations and 5176676 parameters. A single cross-entropy backward pass used 8518 nodes in the frozen inner_train set, with optimizer step=0. All copied relation rows were bitwise identical. Forward and backward values were finite, and the frozen gradient_audit passed. Relations without training support were retained and treated as having 0 gradients.
Passing B’s shallow schema and gradient checks does not establish checkpoint acceptance. Deep validation with dfg_profile=G3R returned Graph/schema mismatch. With G3R-T it returned Unknown DFG v2 profile. The legacy checkpoint.validate_binding first compares task/profile/reducer/layer_impl, then invokes the frozen runtime_model.validate_registration and verifies canonical relations, auxiliary nodes, initial SHA, configuration and graph/folds/labels/label_view/feature_view/feature_npz file references. A separate EdgeSem binding adapter is required. The legacy allowlist must remain unchanged, and the model must not be misrepresented as G0P.
C used random endpoints within each file solely to simulate the currently mappable G4R scale, with 274 canonical relations, 60732 directed edges and 5619908 parameters. The CPU train-mode forward pass with autograd retained took 2.216 seconds. RSS before the pass was 1469.62 MiB, the sampled peak was 2878.14 MiB, the increase was 1408.51 MiB and the process high-water mark was 2886.52 MiB.
C excludes currently unmappable modifier guards, future edge attribute activations, backward passes and Adam state. The random new relations used standard constructor initialization solely for memory estimation. These results cannot establish r3 initialization acceptance or predictive performance. CPU RSS cannot be converted to GPU memory usage. The formal GPU probe remains scheduled for EP7.
See recon.json.interfaces for integration function line ranges and file SHA digests. No frozen entry point was modified through monkeypatching.

## 7. Discrepancies requiring subsequent decisions

- **D-01 EP3 blocker**:Modifier _anchor is modifier_invocation, not the guard statement in its body; all modifier records unmapped. Later add an EdgeSem-local read-only provenance resolver using frozen binding/guard logic; do not edit NodeSem. Requires approval before implementation.
- **D-02 EP1/checkpoint integration blocker**:Existing checkpoint.validate_binding imports frozen runtime registration; neither G3R nor G3R-T can pass typed deep validation. An EdgeSem-local binding adapter must dispatch to its own registration. A profile string alone is insufficient. No bypass implemented.
- **D-03 EP4 source/schema blocker**:L1 kind includes return; variable facts lack declaration type; state.writes.shape describes root declaration type rather than scalar/member access. Decide return-kind mapping and exact declaration/access joins before attribute implementation; do not silently coerce or broaden schemas.
- **D-04 EP4 applicability clarification**:READS_STATE starts at a state declaration; intra-function def-to-use path is not directly defined for that source. Specify applicability/unknown handling for cross-call attribute on READS_STATE; do not invent a reaching definition.
- **D-05 EP5 integration prerequisite**:Renamed source cannot be checked against unchanged original code text by Projector. Reuse existing temporary node_code_view for parity only; all 384 task/file identities pass; formal graph stays original.
- **D-06 documentation**:Section 1.4 gives contract LR values; node tasks use initial_lr=.0002/max_lr=.005/div_factor=25. Bind future execution to task-specific sealed configuration; r3 introduction already acknowledges node max_lr.

This round preserves these discrepancies without independently revising PROMPTS or the frozen analyzers or proceeding to EP1. User confirmation is still required for the D1 primary view, D2 training protocol and D3 rules for freezing seven categories. EP0 results confer no training authorization.

## 8. Execution, regression testing and scope

All commands ran in mando with CUDA_VISIBLE_DEVICES='', PYTHONDONTWRITEBYTECODE=1 and OMP/MKL=2. Each execution/*.started.json records the actual command, and *.json records the exit code, duration and log SHA.
The execution sequence was python -B -m scripts.edge_sem.recon.inventory, semantic --task <each of the four tasks>, attributes, calls and model_probe --probe A/B/C, followed by pytest for three test directories and doc_check. Exclusive output creation prevented overwriting successful artifacts.
All development integration errors were recorded. These involved the initial import location of STATEMENTS, the -- separator in the run wrapper, an empty dfg group for auxiliary nodes, missing psutil in mando (resolved with Linux /proc without installing dependencies) and metadata in split that precluded treating it as a three-way list. Corrections were limited to the new assessment scripts. There were no production training failures or automatic retries. Successful probes were never repeated.
See artifacts/ep0_v1/verification.json for verification results and acceptance checks on frozen source code and document prefixes. The scripts and report are committed locally without an automatic push.
Final experiments will use a separate batch on a server with sufficient GPU memory. The RTX3050 with 4 GiB limits only local development. Server deployment and acceptance remain pending. Local and server results are kept separate.


## 9. EP0b modifier provenance and call coverage review (Codex, 2026-11-10)

Under PROMPTS r4, input HEAD was 0ddbb07e. The original EP0 inputs and artifacts were retained, and ep0b_v1 was added. The final figures are defined by summary.json and calls_refined_*. The first-round calls_* files and revised source code were both retained. Work covered only parsing and counting, without graph construction or training.

### 9.1 Provenance within modifiers

The guard_source.py module reproduces the frozen _modifiers binding and filtering steps, invoking _scope/_bindings/_lexical/_require/_guard. The required list interface returns record, invocation and inner_anchor. The inspect_modifier_guards helper returns unresolved/audit for acceptance checks without modifying the frozen audit or modifier cache. The file header identifies the original line ranges and SHA.

Across 12285 function instances in the four tasks, including declarations without bodies, each function’s record sequence, order and increments to unresolved and audit matched exactly. Expansion by statements protected under for_node yielded the following counts.

|Task|Function instances|Mapped modifier records|Deduplicated modifier edges|Non-modifier edges|Total forward GUARDS|Projected total including REV|
|---|---:|---:|---:|---:|---:|---:|
|reentrancy_node|2283|616/616|616|6305|6921|13842|
|access_control_node|2206|715/715|715|3787|4502|9004|
|reentrancy_contract|4035|1346/1346|1344|8828|10172|20344|
|access_control_contract|3761|1398/1398|1397|6701|8098|16196|

All inner_anchor mapping rates reached 100%, with no mapping failures. See modifier_mapping_summary.json for distinct anchors, application records and projected edge counts by modifier. See summary.json.guards for incoming edge distributions per statement, including 0. The maximum for the two node tasks was 13. Record counts and deduplicated edge counts remain separate. The original fallback behavior for multiple placeholders, missing bindings, argument mismatches and related cases remains unchanged, with no expansion of semantic coverage.

### 9.2 CALL_SITE coverage and stopping threshold

Each HCG multiedge (f,g,key) was checked individually. Coverage required an edge (s→g) under the original EP0 definition and exact attribution of s to f. Counts of function-level multiedges, distinct function pairs, call expressions and statement-level edges cannot be directly subtracted from one another.

|Task|internal_call edges|Covered|Original coverage|Excluded for missing expression|Adjusted coverage|80% threshold|
|---|---:|---:|---:|---:|---:|---|
|reentrancy_node|464|178|38.36%|76|178/388 = 45.88%|Failed|
|access_control_node|591|197|33.33%|76|197/515 = 38.25%|Failed|

The following table counts uncovered internal_call edges by category. Representative files, line numbers and expressions appear only in the artifacts.

|Category|Reentrancy nodes|Access control nodes|
|---|---:|---:|
|Overload|18|18|
|super|2|2|
|Modifier endpoint|10|8|
|Library/using|38|27|
|No matching expression found|76|76|
|Same-name candidate matching multiple declarations|75|150|
|State variable initialization|0|0|
|Modifier invocation argument|0|0|
|Other|67|113|

Expressions with matching names serve only to locate gaps. Name matches cannot establish binding to the HCG target, particularly because an external member call with the same name may belong to a different object. Uncertain cases remain in the denominator. The frozen AST incorporates unary/binary contexts into the callee. In the initial round, 66 reentrancy and 55 access control cases (including external_call) were incorrectly classified as having no expression. After localization with the frozen _postfix, these were reassigned to other categories, including 30/31 internal_call cases, respectively. All coverage flags and EP0 candidates remain unchanged. See revisions and call_category_changes.json for revision SHA digests and itemized changes.

The external_call results are reported separately. Of the reentrancy and access control calls, 7/707 and 6/688, respectively, corresponded to EP0 candidates. Most remaining cases involved library or external member calls outside the current internal call subset. They do not contribute to the internal call threshold. The numbers of distinct internal_call function pairs were 396/530, of which 146/164 were covered. The corresponding counts of distinct EP0 statement-level edges were 180/186. Parallel edges and calls to the same function from multiple statements account for the counting differences.

**CALL_SITE failed the preregistered threshold. Work stopped for reporting without automatically advancing to EP1/EP2.** This measure quantifies correspondence between the current restricted subset and the authors’ HCG. It does not estimate recall across actual internal calls. Library, super and unknown cases must remain in the denominator even if removing them would achieve 80%. Failure to locate an expression also provides insufficient evidence of an error in the authors’ graph. Before deciding on an EP2 revision, review scope exclusions, uniquely bindable calls with unsupported AST shapes and disputed HCG correspondences. This round proposes these reviews only. It implements no changes and retains the threshold.

### 9.3 Feasibility of deriving r4 attributes

The denominator counts items of variable evidence on existing data edges. A single edge may carry multiple items. L1 variables are retrieved from the frozen declaration table by full symbol identity. Under r4, identifiers are then matched in the target statement and resolved with root_binding. L2 uses the sealed variable name. WRITES_STATE is resolved in the source statement. Missing matches or any unresolved match result in unknown. No types are inferred by guesswork.

|Task|Relation|Resolvable types|Success rate|Multiple declarations|
|---|---|---:|---:|---:|
|reentrancy_node|DATA_DEF_USE|4150/4200|98.81%|0|
|reentrancy_node|READS_STATE|3042/3187|95.45%|0|
|reentrancy_node|WRITES_STATE|2142/2254|95.03%|0|
|access_control_node|DATA_DEF_USE|5118/5168|99.03%|0|
|access_control_node|READS_STATE|1105/1185|93.25%|0|
|access_control_node|WRITES_STATE|687/767|89.57%|0|

|Task|decl_or_param|assign|compound|incdec_or_delete|unknown|
|---|---:|---:|---:|---:|---:|
|reentrancy_node|3770|263|73|47|47|
|access_control_node|4857|200|7|55|49|

The unknown counts for def_kind were 47/4200 (1.12%) and 49/5168 (0.95%). Unique pairs of definition node and variable are reported separately to avoid repeated counting due to high fan-out.

|Task|write_access plain|indexed|member|other/unknown|
|---|---:|---:|---:|---:|
|reentrancy_node|1036|972|246|0|
|access_control_node|352|277|138|0|

Token-based counts for the write operations assign/increase/decrease/other were 1783/236/209/26 for reentrancy and 680/36/36/15 for access control. The expression x = x + 1 remains assign. Other compound operators are not assumed to imply increase/decrease. In both real tasks, the set of types for which shape_safe produced a different result was empty. Counterexample tests including addressBook passed. No actual type classifications changed in this batch. See attributes_* for all type names and individual evidence records. No 73-dimensional vectors were generated.

### 9.4 Acceptance and limitations

CPU test results were EdgeSem 34 passes, NodeSem 1353 and DFG v2 2653, for 4040 passes in total. See execution for actual commands, environment, elapsed times, exit codes and log SHA digests. The verification.json record covers frozen source code, _code_refs, loading of the 8H archive, inputs and EP0 artifacts, and the original byte prefixes of four documents. This round involved no HGT training, GPU execution, historical model weight loading, new graphs or attribute vectors.

The final experiments will use a separate batch on a server with sufficient GPU memory. The RTX3050 with 4 GiB describes local development conditions only. No server deployment or acceptance checks took place in this round. This read-only task did not grant approval for decisions such as the D1 primary view or P2.


## 10. EP0c — Call resolution and the reference set for call types (Codex, 2026-11-10)

Work followed PROMPTS r5 §4.1/4.2c and began at edge-sem@8b5463e6. Fast-forward synchronization returned Already up to date. Separate artifacts reside in artifacts/ep0c_v1. The original EP0/EP0b artifacts remain intact. This round implemented call_resolve.py and read-only measurements. It did not construct F4, generate edge attributes or start training.

### 10.1 Resolution rules and scope of acceptance

Resolution first uses the frozen AstSemantics.resolve_callable. Unique same-file targets are classified as internal, inherited or library according to the contract containing the definition. The new arity-based disambiguation of overloaded bare identifiers returns overload_arity only if the scope is confirmed, there is no variable binding, all members with the same name are functions, and exactly one matches the argument count. Overloads with the same arity but different types remain unresolved. The target is identified by the original AST definition. A matching HCG node name alone is insufficient.

Address built-ins, external contract objects, members accessed after a cast, new, super, built-in functions and events/structs receive classifications only, with no dependency target returned. Address types must match address or address payable exactly. Contract/interface names must come from the original declarations and same-file type definitions. Name prefixes cannot establish the type. Complex receivers whose type cannot be established remain unknown. The library classification identifies only the owner of the called definition and does not establish the EVM call mechanism.

Targeted tests confirmed that address(owner) is a type_cast_expression without a type field, payable(owner) is a payable_conversion_expression, and emit E(x) is an emit_statement rather than a call_expression. Support for these observed AST forms was added within the established scope. Ordinary calls inside emit arguments are still analyzed individually. The initial results of 4 failed/16 passed and the first source version are preserved in execution/resolver_tests_v1.* and development/. One failure arose from an invalid test fixture. After correction, 20 tests passed. Additional coverage of observed boundary cases brought the final number of new tests to 25. Neither the grammar nor the frozen analyzer changed.

No internal binding support was added for compound callees such as !f() or a + f(). The frozen resolve_callable returns None for these observed ASTs. The frozen _postfix serves only the existing diagnostic localization and non-target classification procedures. These uses cannot establish recovery of an internal definition. Dispatch through super and overloads with equal arity also remain unknown.

### 10.2 Reference categories for all HCG internal_call edges

Each record retains (task, file, source SHA, source node, target node, edge key), the AST byte anchor, the observed expression and the reason for the resolution outcome. The expression candidate lists agree item by item with the final EP0b version. Matching names serve only to locate candidates. Confirmation of an internal call requires an exact match to the target definition.

| Reference category | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| internal_confirmed | 221 | 229 |
| not_internal | 105 | 225 |
| rebinding | 8 | 8 |
| undetermined | 54 | 53 |
| no_expression | 76 | 76 |
| Total original HCG edges including parallel edges | 464 | 591 |

Among not_internal cases, address built-ins accounted for 99/219 and other confirmed external calls or casts for 6/6. In rebinding cases, the actual target differs from the HCG target. See gap_review.json for the complete identities of both definitions. For example, three SafeMath calls with different argument counts actually resolve to another definition, whereas the original HCG edges point to the current function of the same name. The original graph edges remain unchanged.

**Comparison with the coarse r5 classification.** The r5 counts were 76/99/33=208 and 76/219/34=329. The strict classification in this round yields verifiable counts of 76/99/6=181 and 76/219/6=301, with respective shortfalls of 27/28 in the final category. Combining no_expression and confirmed non-internal cases here serves only to facilitate comparison with r5. Failure to locate an expression cannot establish that a call is non-internal. Revision r5 recorded aggregate counts without preserving individual edge membership. The evidence therefore cannot identify which specific 27/28 edges changed their earlier labels. For all 1055 edges, rough_comparison in calls_*.json provides the original EP0b category, final type, candidate status and reason. The gap_review.json file lists all exclusions, unknown cases, incorrect bindings and missing expressions. The incomplete reproduction of the coarse counts requires review. Those counts cannot continue to be treated as verified facts.

### 10.3 Coverage, thresholds and stopping decision

| Measure | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| Original EP0 scope / confirmed reference set | 178/221 = 80.54% | 197/229 = 86.03% |
| Extended r5 scope / confirmed reference set | 219/221 = 99.10% | 227/229 = 99.13% |
| undetermined / internal_confirmed | 54/221 = 24.43% | 53/229 = 23.14% |
| Coverage ≥80% | Pass | Pass |
| Undetermined proportion ≤20% | **Fail** | **Fail** |
| Admission to EP1 | **Stop** | **Stop** |

This measure quantifies projection coverage on a reference set defined by the same resolver. It primarily tests whether resolved calls can be mapped to statement/function nodes in the graph. It provides neither recall nor accuracy against independently annotated internal calls. Coverage of approximately 99% cannot establish semantic completeness.

The 2 missing projections in each task occurred in buggy_43.sol and buggy_44.sol. The call hasActiveOperator() inside an emit argument was bound to a function, but the emit statement in the original HCG lacked an exact source-side projection. These calls were left unattached to functions or neighboring statements. The following table lists all reasons for unknown outcomes.

| Reason for undetermined edge | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| Compound callee shapes, including unary/binary expressions | 38 | 39 |
| Argument count insufficient for unique disambiguation | 12 | 12 |
| Unsupported super dispatch | 2 | 2 |
| Receiver/member still unconfirmed | 2 | 0 |

**EP0c implementation and measurements were delivered, but the admission criteria failed. In accordance with r5, work stopped here before EP1.** The 80% threshold was not lowered, the 20% threshold was not raised, and no unknown cases were reclassified as not_internal to pass the criteria. Possible topics for the next review include restricted callee suffix binding and verification of the provenance of the coarse classification. This alternative design was not implemented in this round.

### 10.4 Statement-level candidates and cases without HCG correspondence

This analysis counts candidates only. None were written to any graph. The complete EP0 candidate set was reproduced item by item and retained.

| Candidate kind | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| internal | 173 | 180 |
| inherited | 7 | 6 |
| library | 139 | 132 |
| overload_arity | 3 | 3 |
| Unique statement→definition candidates | 322 | 321 |
| Original EP0 candidates | 180 | 186 |
| Additional candidates | 142 | 135 |
| No corresponding function-level internal_call in the original HCG | 138 | 125 |

All additions came from library calls (139/132) and overload disambiguation (3/3). The 7/9 resolved call expressions in modifier bodies were assigned to their original statements. Modifier applications were excluded from CALL_SITE. Among candidates without a corresponding HCG edge, library calls numbered 111 in each task, internal calls 20/8 and inherited calls 7/6. Lack of correspondence alone establishes an error in neither the new resolution nor the original graph. See projected_call_sites and gap_review.json for complete endpoints, call anchors and provenance. Function-level parallel edges, call expressions and distinct statement edges have separate denominators.

### 10.5 Regression tests, sealing and limitations

EdgeSem recorded 59 passes, NodeSem 1353 and DFG v2 2653, for **4065 passing CPU regression tests** in total. The new resolution and reference tests numbered 25. The execution directory records actual commands, elapsed times, exit codes and log SHA digests. The verification.json record documents independent recomputation of classifications, coverage and candidate set differences, along with checks of frozen source code, 354 _code_refs entries, loading of the 8H archive, historical inputs and EP0/EP0b artifacts, and the original byte prefixes of four documents. Documentation was appended in UTF-8 and checked with doc_check.

No formal model training, GPU execution, weight loading or graph modification took place. Synthetic computations in the regression suite provide no new experimental performance results. New entry points are confined to EdgeSem. Three records received corresponding additions and were committed locally without an automatic push. The final experiments will run in a separate batch on a server with sufficient GPU memory. The local RTX3050 with 4 GiB constrains only local development. No server was deployed in this round. The D1 primary view, D2 P2 and the seven D3 rule categories still require explicit confirmation.


## 11. EP0d — Compound callee resolution and recalculation of threshold results (Codex, 2026-11-10)

Work followed PROMPTS r6 §4.1/4.2d with edge-sem@099174ed as input. Fast-forward synchronization returned Already up to date. Separate artifacts for this round reside in artifacts/ep0d_v1. All original EP0/EP0b/EP0c artifacts and previous reports were preserved. Work was confined to restricted call resolution, recalculation of coverage and verification. No graphs were constructed, attribute vectors generated or training performed.

### 11.1 Implementation and approved adjustment

The frozen resolve_callable takes precedence. If it fails and unwrap(callee) is a unary_expression/binary_expression, the frozen _postfix extracts the suffix. EdgeSem’s local _resolve_callee then binds it under the original declaration identity rules. An identifier requires a function binding, a confirmable scope and a unique match to the same declaration. A member uses the original same-file library member or _using_callable. Overloaded bare names are still disambiguated only by a unique arity match. Successful resolution sets reason=postfix_callee and retains kind as internal/inherited/library/overload_arity. Support was not extended to super or type-based overloads of equal arity.

The local helper identifies the copied source as lines 189–205 of facts_ast.py, with SHA256 644ca31a1dd890f67ac850e28fa68b9ae6b585cb0be019a6611aba154fc1d5a5. The original NodeSem methods, grammar and bytecode remain unchanged.

**The user approved a single design adjustment.** In the actual AST for the template case !msg.sender.send(v), the callee is a member_expression and negation occurs in its receiver. Processing the outer callee alone cannot classify this case. Following user confirmation, the frozen _postfix was applied to receivers only during address_builtin classification. Exact address type, scope and shadowing checks remain in force, and no function dependency target is returned. Counterexamples covering shadowed msg and non-address types were added. See adjustment_approval.json for the original approval. This adaptation left the number of non-internal exclusions unchanged on the actual corpus. The improved threshold results therefore cannot be attributed to extra exclusions of unknown cases.

The initial targeted tests yielded 1 failed/36 passed/2 deselected. The failure involved the receiver case described above. The logs and new source code as it stood before the fix were retained. After approval, targeted testing yielded 39 passed/2 deselected. A pre-write compile check of the acceptance script also detected an error in the assembly of parentheses. It was corrected before the actual acceptance run without affecting inputs, resolution results or frozen code.

### 11.2 Equivalence of frozen bindings and per-call differences

For all original EP0c call expressions, the original sets of byte anchors were checked file by file. For every call whose original callee was an identifier/member_expression, the definition identity returned by the local helper was compared with that returned by the frozen resolve_callable.

| Measure | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| File instances | 71 | 57 |
| Original call expressions | 3834 | 3342 |
| identifier/member equivalence checks | 3420/3420 | 3287/3287 |
| Other shapes outside the scope of this equivalence check | 414 | 55 |
| Call expressions changing from unknown → resolved | 40 | 35 |
| Only the diagnostic reason changed, status still unknown | 1 | 0 |

In total, 6707 bindings were identical. The status/kind/reason/target of previously resolved calls and the identities of the original statement candidates were unchanged. The sole change in reason occurred in modifier_reentrancy.sol for reentrancy. The suffix of a compound expression still could not be bound, but the diagnostic was refined from unsupported_callee_shape to unbound_or_unsupported_identifier. No targets or edges were added.

All 1055 HCG internal_call multiedges were aligned by task, file, source SHA, source/target node, and edge key. The file ep0c_comparison.json contains the complete transition table, before-and-after records for the 77 changed edges, differences in the raw calls, and new statement candidates. The only category transition was undetermined → internal_confirmed for 38 reentrancy edges and 39 access control edges. The counts of transitions to rebinding/not_internal were both 0. All other categories were preserved.

### 11.3 Results under the same thresholds

| Reference category or metric | Reentrancy nodes EP0c → EP0d | Access control nodes EP0c → EP0d |
|---|---:|---:|
| Original HCG internal_call total | 464 → 464 | 591 → 591 |
| internal_confirmed | 221 → 259 | 229 → 268 |
| not_internal | 105 → 105 | 225 → 225 |
| rebinding | 8 → 8 | 8 → 8 |
| undetermined | 54 → 16 | 53 → 14 |
| no_expression | 76 → 76 | 76 → 76 |
| Projection coverage within the current scope | 219/221 → 257/259 (99.23%) | 227/229 → 266/268 (99.25%) |
| undetermined / internal_confirmed | 24.43% → 6.18% | 23.14% → 5.22% |
| Coverage ≥80% and undetermined ratio ≤20% | **Passed** | **Passed** |

With the expanded denominators of confirmed calls, the original EP0 results are 178/259=68.73% and 197/268=73.51%. The numerators remain 178/197, respectively. The percentages are lower than in EP0c because the denominators increased. They do not indicate a loss of original candidates.

Revision r6 explicitly corrected the error in r5 that broadly classified conversion_new_or_wrapper as external/new. The strictly reproducible reference counts remain 76+99+6=181 for reentrancy and 76+219+6=301 for access control, as in EP0c. The rough_expected/rough_delta fields in the calls JSON retain the historical r5 counts and differences. The summary.coarse_count_provenance field explicitly identifies these figures as historical, and 208/329 are no longer current acceptance targets. The no_expression category still means only that no corresponding expression was found. It does not establish that the original HCG edge was erroneous or noninternal.

**Both CALL_SITE admission thresholds were met. Work stops after EP0d for review, with no automatic transition to EP1.** The approximately 99% figure measures projection coverage within the set confirmed by the same resolver. It establishes neither semantic recall, precision, or completeness against an independent oracle nor vulnerability detection performance.

### 11.4 Statement candidates and remaining gaps

| kind / candidate | Reentrancy nodes in EP0d (additions since EP0c) | Access control nodes in EP0d (additions since EP0c) |
|---|---:|---:|
| internal | 196 (+23) | 205 (+25) |
| inherited | 7 (+0) | 6 (+0) |
| library | 154 (+15) | 140 (+8) |
| overload_arity | 3 (+0) | 3 (+0) |
| Distinct statement → definition candidates | 360 (+38) | 354 (+33) |
| No corresponding function-level internal_call in the original HCG | 151 (+13) | 132 (+7) |

Relative to the original 180/186 candidates in EP0, the cumulative increases were 180/168. The additions since EP0c involved 15 file instances in each task. Raw calls, parallel function edges in the HCG, and distinct statement edges use different counting units. Their respective counts of 40/35, 38/39, and 38/33 therefore need not match and are not interchangeable. All additions without corresponding HCG function edges were library calls. We report only identity correspondences and draw no inference of errors in the original graph.

For reentrancy, the remaining undetermined edges comprised 12 for which arity still failed to resolve ambiguity uniquely, 2 involving super, and 2 with unknown receivers or members. The corresponding access control counts were 12, 2, and 0. In each task, 2 confirmed calls still lacked an exact source-endpoint projection. They occurred in arguments to emit in buggy_43.sol/buggy_44.sol and were left unconnected to other nodes. All 8/8 rebinding and 76/76 no_expression edges were retained. See gap_review.json for the complete evidence.

### 11.5 Acceptance, files, and limits on subsequent work

The changes modified call_resolve.py and tests/test_call_resolve.py and added recon/ep0d_common.py, ep0d_run.py, ep0d_calls.py, ep0d_equivalence.py, ep0d_report.py, and ep0d_verify.py. The file before.json stores snapshots of earlier source code and references to inputs and documents. The files summary.json, ep0c_comparison.json, gap_review.json, and verification.json provide machine-readable findings. The execution records contain the actual commands, elapsed times, exit codes, and log SHA digests.

The full CPU regression suites recorded 75 EdgeSem, 1353 NodeSem, and 2653 DFG v2 passes, for a total of **4081 tests passed**. These included 41 resolver tests, with two full equivalence tests on real corpora. The environment was mando with CUDA_VISIBLE_DEVICES empty, PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2, and the original TREE_SITTER_LIB_DIR. Independent acceptance checks recomputed categories, coverage, candidate set differences, and old and new bindings. They verified 750 frozen source files, 354 DFG computation references, 697 input references, 196 previous artifacts, 29 other EdgeSem source files, and the archived 8H load. The original byte prefixes of all four documents were preserved, and UTF-8/CJK checks were performed.

There was no formal HGT training, GPU work, loading of historical weights, or modification of graphs, features, labels, or splits. Synthetic model computations in regression tests do not count as new experiments. The final experiments will use a separate batch on a server with sufficient GPU memory. The local RTX3050 with 4GiB constrains development only. No server deployment occurred in this round. Subsequent design decisions such as D1/D2/D3 still require explicit resolution at the appropriate stages. This round involves only a local commit, with no automatic push or transition to EP1.


## 12. EP0e: Receiver types for using-for and library call recall (Codex, 2026-11-10)

### 12.1 Implementation and acceptance findings

Building on r7 (starting commit `6e95c9d7`) and EP0d, this stage implemented restricted receiver type inference, using-for binding, and classification of call options and ABI built-ins. The code and historical inputs passed integrity checks. However, library call recall for both tasks was **312/347=89.9135%**, strictly below the preregistered 90% threshold. **This stage failed the admission criterion. Work stops at EP0e without proceeding to EP1.** Rounding to 90% does not constitute a pass. Neither the denominator nor the scope of the binding rules was adjusted to reach the threshold.

`call_resolve.py::receiver_type` supports declarations, parentheses, successive mapping and array accesses, unique struct fields, confirmed built-in environment values, calls with a single return value, primitive type conversions, and specified binary operations. It returns None when the type cannot be confirmed. Successful targets from the frozen resolver and EP0d are retained before attempting typed_receiver. None of the new call classifications produces a target. Resolution relies solely on structure, declaration identity, and unshadowed built-in names, without guessing from vulnerability or application-specific names.

The user approved a single change to the design. The frozen `_using_callable` compares `any_source_type("*")` in the actual AST with a concrete type. EdgeSem skips this comparison for a wildcard source. **The first parameter type, library uniqueness, method name uniqueness, and argument count remain subject to strict checks.** The frozen code is unchanged. A separate synthetic test covers the approved exception in which the frozen resolver returns no result and the new resolver produces a binding. The number of wildcard exceptions in the real corpora was 0. See [wildcard_approval.json](artifacts/ep0e_v1/wildcard_approval.json) for the authorization and the state at the first failure.

### 12.2 Independent candidate set and recall

The denominator is enumerated independently using visible using libraries, method names, and argument counts, excluding direct calls by library name. Neither receiver types nor successful results from this resolver are used to filter candidates. This preregistered structural candidate set does not represent all actual calls confirmed by a compiler. Recall on this set does not measure vulnerability detection accuracy.

| Task | Structural candidates | Correct bindings to candidate targets | Recall | Bindings outside candidate set | Ambiguous multiple targets | ≥90% |
|---|---:|---:|---:|---:|---:|---|
| Reentrancy nodes | 347 | 312 | 89.9135% | 0 | 0 | Failed |
| Access control nodes | 347 | 312 | 89.9135% | 0 | 0 | Failed |

The two tasks have identical counts but different source SHA and AST coordinate identities. They cannot be pooled as independent replications. Each record retains task/file/source SHA/call anchor/expected declaration.

| Receiver form | Reentrancy bindings/candidates | Access control bindings/candidates | Recall for each task |
|---|---:|---:|---:|
| identifier | 114/131 | 114/131 | 87.02% |
| Mapping subscript | 134/134 | 134/134 | 100% |
| Array subscript | 4/4 | 4/4 | 100% |
| Parenthesized expression | 11/11 | 11/11 | 100% |
| Chained call | 19/33 | 19/33 | 57.58% |
| Struct member | 30/30 | 30/30 | 100% |
| Other | 0/4 | 0/4 | 0% |

### 12.3 Preservation of existing bindings and addition of candidates

For the calls successfully bound in EP0d, 364 for reentrancy and 358 for access control, the status/kind/target and original records remained entirely unchanged. Equivalence checks against the frozen bindings for ordinary callees covered 3,420+3,287=6,707 cases. Call-by-call comparisons of using bindings for identifiers and previously supported array receivers showed 439/439 and 743/743 matches, with 0 unauthorized differences. Manually written renaming tests cover all new forms and check targets by declaration correspondence. The full-corpus invariance check at EP5 remains necessary.

| Task | EP0d statement candidates | EP0e statement candidates | Additions | internal | inherited | library | overload_arity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reentrancy nodes | 360 | 548 | 188 | 196 | 7 | 342 | 3 |
| Access control nodes | 354 | 542 | 188 | 205 | 6 | 328 | 3 |

In each task, 194 calls changed from unknown to library/typed_receiver. Of these, 5 projected onto existing statement pairs, and the remaining 189 calls consolidated into 188 new statement pairs. All new candidates were classified as library. The counts of candidates without corresponding HCG function edges are now 339/320, an increase of 188 each. This round counted the candidates without adding them to the graph as edges.

Reentrancy gained 353 call_option classifications (351 confirmed addresses and 2 unconfirmed) and 30 ABI builtin classifications. The corresponding access control counts were 337 (334 and 3) and 19. The rough background counts of 338/27 in r7 were excluded from acceptance criteria. In access control, 1 intermediate option with a prefix-wrapped receiver remains unknown. The observed number of ABI calls for reentrancy was 30. Outer low-level calls and intermediate options are distinct AST calls. We make no claim that all outer calls have been resolved.

### 12.4 Continued compliance with the EP0d thresholds

Each of the 1,055 original HCG internal_call reference edges retained its identity and category.

| Task | HCG edges | confirmed | not_internal | rebinding | unknown | No corresponding expression | covered/confirmed | unknown/confirmed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Reentrancy nodes | 464 | 259 | 105 | 8 | 16 | 76 | 257/259=99.23% | 16/259=6.18% |
| Access control nodes | 591 | 268 | 225 | 8 | 14 | 76 | 266/268=99.25% | 14/268=5.22% |

Both previous thresholds were met, with projection coverage ≥80% and unknown/confirmed ≤20%. These criteria cannot substitute for the new recall threshold on the independently enumerated library candidates.

### 12.5 Reasons for failure, evidence, and scope

Each task had 35 unbound candidates.

- In 18 cases, multiple library function declarations shared a name. Argument count uniquely identified the candidate, but the frozen using rules first require a unique method name. The candidate and binding rules in the template differ in scope, and this round strictly preserved that distinction.
- In 6 cases, the frozen canonical strings could not establish equivalence between the qualified struct type and the short type name of the library’s first parameter. Equivalence should be established by declaration identity. Simply stripping the namespace is insufficient.
- In 11 cases, 4 depended on the return types of unbound external calls, 4 involved chained calls affected by inner overloads, 2 involved array bases that the original parser attached to expressions spanning Boolean operations, and 1 had an unconfirmed root variable declaration. These cases conservatively retain the status unknown.

The source code, type inference traces, definition anchors, and source SHA digests for all gaps reside exclusively in [residual_evidence.json](artifacts/ep0e_v1/residual_evidence.json) and [gap_review.json](artifacts/ep0e_v1/gap_review.json). The report body omits the source code of actual calls. Any future extensions to overload handling, type identity, or AST adaptation require a separate decision and approval. This round implements none of these alternatives.

The three CPU regression suites recorded **115** passes for EdgeSem, **1,353** for NodeSem, and **2,653** for DFG v2, totaling **4,121**. Records preserve the initial wildcard test failure and the results after approval. Read-only verification covered 750 frozen source files, 354 `_code_refs`, 697 input references, 239 previous artifacts, 35 other EdgeSem source files, and the 8H load. All four documents received append-only updates and UTF-8/CJK checks. For complete commands, receipts, and individual differences, see [summary.json](artifacts/ep0e_v1/summary.json), [verification.json](artifacts/ep0e_v1/verification.json), [ep0d_comparison.json](artifacts/ep0e_v1/ep0d_comparison.json), and `execution/`.

This round involved no training or changes to graphs, features, labels, folds, or previous plans. Artifacts remain in WSL. The final experiments are planned for a server with sufficient GPU memory. The current RTX3050 with 4GiB limits only local development experiments and has no bearing on this stage’s CPU-based resolution findings.
