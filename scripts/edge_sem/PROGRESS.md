# EdgeSem implementation progress

## EP0 input and integration assessment (Codex, 2026-11-10)

Under PROMPTS r3 §4.1/4.2, work started at 7692bc88 and advanced to ce8fa93a after the user explicitly authorized a fast-forward synchronization with the remote. DNS resolution failed in WSL. Windows Git and the existing proxy completed the same ff-only synchronization without a reset, force operation or overwrite of historical files. This round did not execute EP1.

Added recon/common.py, inventory.py, semantic.py, attributes.py, calls.py, model_probe.py, run.py, report.py and assessment tests. Their scope is limited to reading historical inputs, counting, in-memory CPU probes and report generation. Deliverables include RECON.md, recon.json and artifacts/ep0_v1. The work reuses existing parsing, projection, CFG and model construction routines without changing DFG, NodeSem or the authors’ code.

SHA verification passed for F0/F3, features, folds, label_view, source code and L1–L3 across all four tasks. The legacy 8H.load check passed. The actual configurations and best/last epochs of 30 historical G3R fits were recorded. Node tasks used max_lr=.005/div_factor 25 and contract tasks used .01/20. For each task, complete canonical relation counts, counts after merging reflected edges, sparse relation counts, CFGs for 384 files, declaration and guard projections and temporary anonymized views were saved on a per-file basis.

For the two node tasks, 26/29 back edges were modifiable. cf_back was disabled. With no source, bit 15 was always 0. Modifier guard mappings totaled 0/616 and 0/715. Forward edge counts were MOD_APPLY 178/195, CALL_SITE 180/186 and mappable GUARDS 6305/3787. The final CALL_SITE denominators exclude built-ins and events. Unresolved overloads (13+13) and super calls (3+3) were retained separately. Conditional projection rates cannot be interpreted as overall recall.

CPU probe A produced exactly equal states and forward outputs. Typed probe B performed one backward pass on inner_train loss at step 0. Relation parameters and gradients passed verification, and the legacy deep checkpoint entry point rejected the input as expected. For probe C, the forward pass with random within-file edges at the target scale yielded a peak RSS of approximately 2.81 GiB. This CPU-only estimate excludes future edge attributes, backward passes and optimizer state. The assessment probes loaded no historical model weights, used no GPU and created no new semantic graph.

See recon.json.discrepancies for differences from the plan. Observed modifier anchors differed from the assumptions. The frozen checkpoint requires a separate adapter. Provenance is incomplete for return variable categories, missing declaration types and write forms. The applicability of READS_STATE across call paths remains undefined. Anonymized projection requires an existing temporary code copy. The task learning rate passage must be interpreted using the sealed values. Only recommendations were recorded. No alternative design was implemented. Submit for user review before EP1. D1–D3 still await confirmation.

Acceptance testing passed for 11 new probe tests, 1353 NodeSem tests and DFG v2 tests (2653 passes). Commands, durations, exit codes and log SHA digests appear in the execution directory. Evidence was retained for development errors involving imports, wrappers, empty fields, missing psutil, split structure and the emit fixture. Corrections were limited to the new assessment code. No formal training was retried. See verification.json for final checks of frozen inputs, source code, prefixes of the three documents and UTF-8.

Final experiments are planned on a server with sufficient GPU memory. The local 4 GiB limit applies only to development. This round uses a local commit without automatic pushes or training.

The final delivery adds read-only verify.py to check 743 frozen source files, 354 DFG runtime source references and all input SHA digests. PROMPTS.md uses CRLF locally and LF in the committed version. The texts are identical after line-ending normalization. Existing file bytes were preserved to keep this line-ending-only difference out of the EP0 commit.

Final check record. The first git diff --check exited after treating existing CRLF endings in PROMPTS as trailing whitespace. The log was retained. Setting cr-at-eol only for the check command allowed checks for actual trailing whitespace to continue without changing files. Text equivalence and preservation of the original SHA were verified.


## EP0b modifier provenance and CALL_SITE coverage (Codex, 2026-11-10)

Under r4/§4.1, input HEAD was 0ddbb07e. Fast-forward synchronization under existing authorization confirmed that the branch was up to date with the remote. Added guard_source.py, recon/ep0b_{common,run,guards,calls,attributes,report,verify}.py and two test files. Outputs went to a separate ep0b_v1. Only §9 was appended to RECON. The earlier ep0_v1 and recon.json were retained.

The list API returns record/invocation/inner_anchor. The inspect_modifier_guards helper supports unresolved/audit checks without modifying the original audit/cache. All 12285 function instances were individually equivalent. Node-task modifier mappings covered 616/616 and 715/715, yielding deduplicated GUARDS totals of 6921/4502. Contract-task mappings covered 1346/1346 and 1398/1398, with totals of 10172/8098. Distributions by modifier and by incoming edge count per statement were saved.

Internal call coverage was 178/464 and 197/591. Excluding 76/76 cases without expressions yielded 45.88%/38.25%, below 80%. External calls were reported separately at 7/707 and 6/688. The initial diagnosis missed unary/binary callee suffixes. Only the frozen _postfix was used to correct candidate localization, reclassifying 121 cases from no expression to other categories. Earlier outputs, source code and changes were retained. Exact coverage and the EP0 statement edge counts of 180/186 remained unchanged. Neither parsing scope nor thresholds changed.

Attributes were counted under r4, with success rates of 89.57%–99.03% and 0 multiple declarations. Unknown values were left unresolved. Unknown def_kind counts were 47/4200 and 49/5168. All write_access values were plain/indexed/member. The observed shape_safe difference set was empty, and counterexample tests passed. No attribute vectors were generated.

The execution directory records the actual CPU test commands. Running pytest -q -p no:cacheprovider separately on edge_sem/tests, node_sem/tests and DFG/dfg_v2/tests yielded 34+1353+2653=4040 passes. See verification.json for acceptance checks of doc_check, frozen SHA digests, _code_refs, 8H.load, EP0 artifacts and earlier document prefixes.
EP0b is complete. The CALL_SITE threshold was missed, so further implementation stopped for review. No independent change to EP2 or training launch occurred. Final experiments will use a server with sufficient GPU memory. The local 4 GiB environment is for development only. This round uses a local commit without an automatic push.


## EP0c call resolution and type reference set (Codex, 2026-11-10)

Under r5 §4.1/4.2c, input HEAD was 8b5463e6. Fast-forward synchronization under existing authorization confirmed that the branch remained up to date. Added call_resolve.py, recon/ep0c_common.py, ep0c_run.py, ep0c_calls.py, ep0c_report.py, ep0c_verify.py and tests/test_call_resolve.py. Read-only results were written separately to ep0c_v1. Section §10 was appended to RECON, preserving the original prefixes of all three documents.

Resolution prioritizes the frozen resolve_callable and distinguishes internal/inherited/library calls by definition identity. Overloads of bare identifiers are resolved only when the number of actual arguments uniquely identifies a candidate. Explicit exclusions include address_builtin, external_member, cast_member, new, builtin and event. Cases involving super or insufficient evidence remain unknown. Adaptation to the observed address/type_cast, payable_conversion and emit AST forms covers only the template’s specified scope. It does not extend binding within compound callees.

Reentrancy/access control counts were internal_confirmed=221/229, not_internal=105/225, rebinding=8/8, undetermined=54/53 and no_expression=76/76, totaling 464/591. Coverage under r5 was 219/221 and 227/229, compared with EP0 at 178/221 and 197/229 using the same denominators. The unknown proportions of 24.43%/23.14% exceeded 20%. Both tasks failed the eligibility criteria. Work stopped at EP0c without entering EP1 or starting training.

Statement candidates totaled 322/321, retaining all 180/186 original candidates. Additions comprised 139/132 library calls and 3/3 overloads. The 138/125 candidates lacking corresponding function-level internal_call edges in the original HCG were reported separately. For each task, 2 calls within emit lacked exact source endpoint projections. The rough r5 counts of 208/329 could be reproduced only as 181/301. No per-edge identities were supplied for the rough classification. This round preserved all final edge-level classifications and comparisons with EP0b without fabricating historical membership lists.

The initial targeted run recorded 4 failures and 16 passes due to the new code’s incomplete adaptation to the actual address/payable/emit AST interfaces and invalid fixtures. The initial source code and failure records were retained. After correction, 20 tests passed, and 5 boundary cases were added. Formal CPU regression ran python -B -m pytest -q -p no:cacheprovider on scripts/edge_sem/tests, scripts/node_sem/tests and scripts/DFG/dfg_v2/tests, yielding 59+1353+2653=4065 passes. See execution for actual wrapper commands, durations and SHA digests. Independent acceptance checks recomputed categories, coverage and set differences and verified frozen code, inputs, earlier artifacts, 8H.load, _code_refs, document prefixes and UTF-8.

Limitations. The 99% figure measures projection conditional on the resolver and cannot serve as independent semantic recall. The r5 thresholds were unchanged. Neither the proposed extension to callee suffix binding nor changes to earlier graphs were implemented. Final experiments will use a separate batch on a server with sufficient GPU memory. The local 4 GiB limit applies only to development. This round uses a local commit without an automatic push.


## EP0d compound callee resolution and threshold recalculation (Codex, 2026-11-10)

Under PROMPTS r6 §4.1/4.2d, input HEAD was 099174ed. Fast-forward synchronization confirmed the branch was up to date. Updated call_resolve.py and test_call_resolve.py and added six modules, recon/ep0d_common, ep0d_run, ep0d_calls, ep0d_equivalence, ep0d_report and ep0d_verify. Results were written separately to artifacts/ep0d_v1. Section §11 was appended to RECON. Updates to the three records were append-only.

When the frozen resolve_callable fails and the callee is a unary or binary expression, the frozen _postfix selects the suffix. EdgeSem replicates the original binding rules locally. Successful resolution records reason=postfix_callee. For ordinary identifiers and members across all original EP0c calls, targets were exactly equivalent in 3420+3287=6707 cases. All previously successful bindings and candidates were retained. Cases involving super, overloads with equal argument counts or unconfirmed types remain unresolved.

The sole approved adjustment to the template concerned !msg.sender.send(v), where negation actually occurs on the receiver. The user approved applying the frozen _postfix to the receiver only when classifying address built-ins, preserving type and shadowing checks. The first run with 1 failure/36 passes/2 deselections and the pre-change source were retained. After approval, 39 passed/2 were deselected, followed by full regression testing. The correction introduced no additional not_internal exclusions in the actual corpus. A parenthesis error detected by compile before writing the acceptance script was corrected without a formal acceptance retry.

The original reentrancy/access control HCG totals remained 464/591. Counts were internal_confirmed=259/268 and undetermined=16/14. Other counts remained unchanged at not_internal 105/225, rebinding 8/8 and no_expression 76/76. All 38/39 newly confirmed cases came from undetermined, with none reclassified as not_internal/rebinding. Projection reached 257/259=99.23% and 266/268=99.25%, with unknown proportions of 6.18%/5.22%. Both original 80%/20% thresholds were met. The 360/354 candidates represent increases over EP0c of 38/33 (internal 23/25, library 15/8). The r6 revision corrects the rough r5 classification. The reproducible comparison remains 181/301, while 208/329 is retained only as a historical reference.

The actual commands used mando python -B.
- -m scripts.edge_sem.recon.ep0d_common
- ep0d_run wrapped ep0d_calls --task reentrancy_node/access_control_node
- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests, scripts/node_sem/tests, scripts/DFG/dfg_v2/tests
- ep0d_report, doc_check --expect-cjk <path:original-byte-count>, ep0d_verify
Full commands, environments, durations and log SHA digests appear in execution. The three formal CPU regression suites yielded 75+1353+2653=4081 passes. Final acceptance covered 750 frozen source files, 354 computational references, 697 inputs, 196 earlier artifacts, 29 other EdgeSem source files, 8H.load and the original document prefixes.

This round delivers only resolution and evidence. The approximately 99% figure provides no independent measure of semantic recall or precision. Remaining gaps include overloads 12/12, super 2/2, receivers 2/0 and 2 emit projections per task. No graph construction or training occurred. Work stopped for review without automatically starting EP1 or pushing. Final experiments will use a separate batch on a server with sufficient GPU memory. The local 4 GiB limit applies only to development.


## EP0e receiver types, library candidate recall and stopping report (Codex, 2026-11-10)

- Starting point was edge-sem `6e95c9d7` under PROMPTS r7. We read §4.1 and preserved EP0–EP0d. Completed receiver_type, restricted using binding, call_option/ABI classification, independent candidate enumeration, comparisons with original bindings and evidence for unresolved cases.
- The user approved skipping only the wildcard source comparison for `using L for *`. The library’s first parameter type and other constraints are still checked. Frozen methods remain unchanged. The initial failure, pre-correction source code, approval record and synthetic equivalence exceptions were retained. The actual corpus had 0 exceptions.
- Principal changes affected `call_resolve.py` and `tests/test_call_resolve.py`. Added `recon/ep0e_{common,run,using,calls,examples,report,verify}.py`. Results are in `artifacts/ep0e_v1/`. Updates to RECON §12, HANDOVER and training changes §103 were append-only.
- Each task achieved **312/347 = 89.9135%** recall against the independently enumerated library candidates, with 0 cases outside the candidate set. **The 90% threshold was missed, so work stopped at EP0e.** Details by syntactic form and individual records for all 35 gaps were saved. The denominator was unchanged and the rules were not extended to meet the threshold.
- All 364/358 previously successful calls were unchanged. Equivalence checks covered 6707 ordinary callees and 439/743 using cases. Each task gained 194 resolved calls. After merging existing pairs and duplicate projections, each gained 188 statement candidates, bringing totals to 548/542. Only candidate statistics were computed. No graph was written.
- The EP0d reference classifications of 1,055 HCG edges were unchanged. Coverage remained 99.23%/99.25%, with unknown proportions of 6.18%/5.22%, still meeting the original thresholds. The library recall threshold for this round was evaluated separately.
- Each task retained 18 same-name overloads, 6 qualified type strings and 11 unknown receivers. Access control also retained 1 prefix option classified as unknown. Changes to the plan require separate discussion. None were implemented automatically.
- CPU regression used `CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider <directory>`. EdgeSem recorded 115 passes, NodeSem 1353 and DFG 2653, totaling **4121 passed**. Read-only verification covered 8H load, 750 frozen source files, 354 _code_refs, 697 input references, 239 previous artifacts and 35 other EdgeSem source files. Prefix bytes and UTF-8/CJK were checked for four documents. Execution receipts and complete commands appear in `execution/`.
- The report `summary.json` records gate_pass=false. The integrity result passed=true in `verification.json` indicates successful verification alone and cannot establish that the 90% admission threshold was met. No training, EP1 execution or modification of frozen inputs occurred. Local commit only, without an automatic push.
- Final experiments are planned on a server with sufficient GPU memory. The current 4 GiB limit applies only to local development. Artifacts remain in WSL.


## EP1 relation registration and typed model integration (Codex, 2026-11-10)

Under PROMPTS r8 §4.1/4.3, the starting point was a71b2bc1. The ff-only synchronization confirmed the branch was up to date. Revision r8 permits this stage to proceed independently. The historical EP0e result of 312/347 still falls short of the 90% recall threshold. The EP2 resolution extension has neither been approved nor implemented.

Updated __init__.py and added materialize.py, init.py, model.py, tests/test_materialize.py, tests/test_model_equivalence.py and recon/ep1_{common,run,report,verify}.py. The report is EP1_REPORT.md, with separate evidence in artifacts/ep1_v1. Frozen source code, inputs and previous artifacts were preserved. Updates to the three documents were append-only.

- Registered 8 profiles. All disable cf_back. The recursive_method_call relation belongs to structure and MOD_APPLY to call. Attribute and placebo models have only been registered. The current entry point explicitly rejects attempts to use them as implemented models.
- For base edges, merge calls the original reflect_graph. The typed mode retains forward relations and separate REV_ relations. DFG reverse edges are delegated to the frozen materialize routine. The metadata now includes anchor_key to supply the required key_map while preserving the original two-element return interface.
- Shared parameters and source relation rows are copied bitwise from a freshly initialized G3R anchor. For E1 rows without a source, the SHA digest of the canonical relation serialized as compact ASCII JSON supplies the seed, and initialization uses the anchor model’s Xavier bounds without consuming the global RNG state. No trained weights were used.
- The dfg_profile field preserves G3R anchor provenance, while edge_profile records the actual structure. Typed models use independent deep validation without bypassing the frozen checkpoint. Formal binding will be integrated in EP7.
- Initial testing revealed missing if_true/if_false registrations, with 19 passes, 2 failures, 9 errors and 4 deselections. Source code and logs were archived. Adding only EdgeSem control aliases yielded 30 passes and 4 deselections. The substantive design in the template was unchanged. No new design requiring approval was adopted independently.

| Task/profile | fold | Canonical relations | Parameters | Construction time (seconds) | Acceptance |
|---|---:|---:|---:|---:|---|
| reentrancy_node/G3R | 0 | 212 | 5,111,012 | 20.860 | Bitwise equivalent |
| reentrancy_node/G3R | 9 | 212 | 5,111,012 | 20.976 | Bitwise equivalent |
| reentrancy_node/G3R-T | 0 | 220 | 5,176,676 | 20.178 | Finite forward and backward passes |
| access_control_node/G3R-T | 0 | 234 | 5,291,588 | 8.446 | Finite forward and backward passes |

For G3R folds 0/9, keys, endpoints, all parameters and eval outputs were bitwise identical, with a maximum absolute difference of 0. Typed counts by relation matched EP0 exactly. CPU forward and backward passes produced finite values, with optimizer step count 0. The two-layer typed reentrancy model added 65,664 parameters. The access control model had 5,291,588 parameters in total. Timings measure a single construction through the CPU entry point, including the anchor model, reconstruction and validation. The original graph fingerprint was unchanged.

The empirical probe reused the historical 8H N-anon-s view as an equivalence fixture. This round leaves selection of the primary view for later experiments open. The typed backward objective mean(logits²) uses no labels. The frozen assembly routine still checks labels. The historical configuration retains device cuda:0 for provenance. Actual execution used CPU with cuda_initialized=false.

Full CPU regression yielded 149+1353+2653=4155 passes. The actual command was python -B -m scripts.edge_sem.recon.ep1_run --name <name> -- -m pytest -q -p no:cacheprovider <edge_sem/tests, node_sem/tests, DFG/dfg_v2/tests>. Reporting and verification used ep1_report and ep1_verify. The doc_check --expect-cjk command checked newly added Chinese text against the original byte counts. Complete commands, durations, exit codes and log SHA digests appear in execution. Read-only checks covered 750 frozen source files, 354 _code_refs, 43 other EdgeSem source files, 287 historical artifacts, 697 input references and 8H.load. See verification.json for the final results.

The following tables list every canonical relation with edge count <20 in the typed graphs for the two node tasks. Counts refer to the entire fixed task graph rather than support within individual train/val folds. The respective totals are 94 and 114. No parameter sharing for sparse relations or edge removal was performed.

<details>
<summary>reentrancy_node (94 low-support relations)</summary>

| Source type | Relation | Target type | Edge count |
|---|---|---|---:|
| constructor_definition | DATA_DEF_USE | if | 4 |
| constructor_definition | REV_READS_STATE | new_variable | 3 |
| constructor_definition | REV_next_line | contract_declaration | 3 |
| constructor_definition | external_call | function_definition | 8 |
| constructor_definition | first_next_line | end_if | 3 |
| constructor_definition | first_next_line | end_loop | 2 |
| constructor_definition | first_next_line | expression_statement | 1 |
| constructor_definition | first_next_line | function_definition | 1 |
| constructor_definition | internal_call | function_definition | 17 |
| constructor_definition | next_line | new_variable | 1 |
| continue_statement | REV_next_line | expression_statement | 1 |
| continue_statement | next_line | while | 1 |
| contract_declaration | REV_next_line | end_if | 5 |
| contract_declaration | next_line | constructor_definition | 3 |
| end_if | REV_end_if | if | 4 |
| end_if | REV_end_if | while | 1 |
| end_if | REV_first_next_line | constructor_definition | 3 |
| end_if | next_line | contract_declaration | 5 |
| end_if | next_line | modifier_definition | 1 |
| end_if | next_line | return | 10 |
| end_loop | REV_first_next_line | constructor_definition | 2 |
| end_loop | REV_neg_next | while | 7 |
| end_loop | next_line | expression_statement | 11 |
| end_loop | next_line | for | 2 |
| end_loop | next_line | if | 1 |
| end_loop | next_line | new_variable | 14 |
| end_loop | next_line | return | 6 |
| env_source | ENV_FLOW | return | 11 |
| expression_statement | DATA_DEF_USE | if | 8 |
| expression_statement | DATA_DEF_USE | return | 8 |
| expression_statement | DATA_DEF_USE | while | 4 |
| expression_statement | REV_first_next_line | constructor_definition | 1 |
| expression_statement | REV_next_line | end_loop | 11 |
| expression_statement | REV_pos_next | for | 13 |
| expression_statement | REV_pos_next | while | 3 |
| expression_statement | next_line | continue_statement | 1 |
| expression_statement | next_line | while | 6 |
| for | DATA_DEF_USE | new_variable | 11 |
| for | REV_DATA_DEF_USE | function_definition | 11 |
| for | REV_DATA_DEF_USE | new_variable | 2 |
| for | REV_READS_STATE | new_variable | 8 |
| for | REV_next_line | end_loop | 2 |
| for | REV_next_line | function_definition | 8 |
| for | REV_next_line | new_variable | 11 |
| for | pos_next | expression_statement | 13 |
| for | pos_next | new_variable | 13 |
| function_definition | DATA_DEF_USE | for | 11 |
| function_definition | REV_external_call | constructor_definition | 8 |
| function_definition | REV_external_call | modifier_definition | 4 |
| function_definition | REV_first_next_line | constructor_definition | 1 |
| function_definition | REV_internal_call | constructor_definition | 17 |
| function_definition | next_line | for | 8 |
| if | REV_DATA_DEF_USE | constructor_definition | 4 |
| if | REV_DATA_DEF_USE | expression_statement | 8 |
| if | REV_next_line | end_loop | 1 |
| if | REV_next_line | modifier_definition | 1 |
| if | end_if | end_if | 4 |
| if | neg_next | new_variable | 2 |
| if | neg_next | return | 1 |
| if | pos_next | new_variable | 14 |
| library_declaration | next_line | struct_declaration | 1 |
| modifier_definition | REV_next_line | end_if | 1 |
| modifier_definition | external_call | function_definition | 4 |
| modifier_definition | next_line | if | 1 |
| new_variable | DATA_DEF_USE | for | 2 |
| new_variable | DATA_DEF_USE | while | 4 |
| new_variable | READS_STATE | constructor_definition | 3 |
| new_variable | READS_STATE | for | 8 |
| new_variable | REV_DATA_DEF_USE | for | 11 |
| new_variable | REV_WRITES_STATE | new_variable | 2 |
| new_variable | REV_neg_next | if | 2 |
| new_variable | REV_next_line | constructor_definition | 1 |
| new_variable | REV_next_line | end_loop | 14 |
| new_variable | REV_pos_next | for | 13 |
| new_variable | REV_pos_next | if | 14 |
| new_variable | REV_pos_next | while | 4 |
| new_variable | WRITES_STATE | new_variable | 2 |
| new_variable | next_line | for | 11 |
| new_variable | next_line | while | 7 |
| return | REV_DATA_DEF_USE | expression_statement | 8 |
| return | REV_ENV_FLOW | env_source | 11 |
| return | REV_neg_next | if | 1 |
| return | REV_next_line | end_if | 10 |
| return | REV_next_line | end_loop | 6 |
| struct_declaration | REV_next_line | library_declaration | 1 |
| while | REV_DATA_DEF_USE | expression_statement | 4 |
| while | REV_DATA_DEF_USE | new_variable | 4 |
| while | REV_next_line | continue_statement | 1 |
| while | REV_next_line | expression_statement | 6 |
| while | REV_next_line | new_variable | 7 |
| while | end_if | end_if | 1 |
| while | neg_next | end_loop | 7 |
| while | pos_next | expression_statement | 3 |
| while | pos_next | new_variable | 4 |

</details>

<details>
<summary>access_control_node (114 low-support relations)</summary>

| Source type | Relation | Target type | Edge count |
|---|---|---|---:|
| constructor_definition | DATA_DEF_USE | if | 4 |
| constructor_definition | REV_READS_STATE | new_variable | 3 |
| constructor_definition | REV_next_line | contract_declaration | 3 |
| constructor_definition | external_call | function_definition | 8 |
| constructor_definition | first_next_line | end_if | 3 |
| constructor_definition | first_next_line | end_loop | 2 |
| constructor_definition | first_next_line | expression_statement | 1 |
| constructor_definition | first_next_line | modifier_definition | 1 |
| constructor_definition | internal_call | function_definition | 17 |
| constructor_definition | next_line | new_variable | 1 |
| continue_statement | REV_next_line | expression_statement | 1 |
| continue_statement | next_line | while | 1 |
| contract_declaration | next_line | constructor_definition | 3 |
| contract_declaration | next_line | struct_declaration | 4 |
| end_if | REV_end_if | if | 7 |
| end_if | REV_end_if | while | 1 |
| end_if | REV_first_next_line | constructor_definition | 3 |
| end_if | next_line | modifier_definition | 1 |
| end_if | next_line | return | 9 |
| end_if | next_line | struct_declaration | 1 |
| end_if | next_line | while | 2 |
| end_loop | REV_first_next_line | constructor_definition | 2 |
| end_loop | REV_neg_next | while | 9 |
| end_loop | next_line | expression_statement | 12 |
| end_loop | next_line | for | 2 |
| end_loop | next_line | function_definition | 13 |
| end_loop | next_line | if | 2 |
| end_loop | next_line | new_variable | 2 |
| end_loop | next_line | return | 3 |
| end_loop | next_line | while | 1 |
| env_source | ENV_FLOW | function_definition | 7 |
| env_source | ENV_FLOW | if | 17 |
| env_source | ENV_FLOW | return | 12 |
| expression_statement | DATA_DEF_USE | if | 8 |
| expression_statement | DATA_DEF_USE | return | 7 |
| expression_statement | DATA_DEF_USE | while | 6 |
| expression_statement | REV_first_next_line | constructor_definition | 1 |
| expression_statement | REV_next_line | end_loop | 12 |
| expression_statement | REV_pos_next | for | 13 |
| expression_statement | REV_pos_next | while | 4 |
| expression_statement | next_line | continue_statement | 1 |
| expression_statement | next_line | while | 8 |
| for | DATA_DEF_USE | if | 1 |
| for | DATA_DEF_USE | new_variable | 11 |
| for | REV_DATA_DEF_USE | function_definition | 10 |
| for | REV_DATA_DEF_USE | new_variable | 3 |
| for | REV_READS_STATE | new_variable | 8 |
| for | REV_next_line | end_loop | 2 |
| for | REV_next_line | function_definition | 8 |
| for | REV_next_line | new_variable | 9 |
| for | pos_next | expression_statement | 13 |
| for | pos_next | new_variable | 13 |
| function_definition | DATA_DEF_USE | for | 10 |
| function_definition | REV_ENV_FLOW | env_source | 7 |
| function_definition | REV_external_call | constructor_definition | 8 |
| function_definition | REV_external_call | modifier_definition | 4 |
| function_definition | REV_internal_call | constructor_definition | 17 |
| function_definition | REV_next_line | end_loop | 13 |
| function_definition | next_line | for | 8 |
| if | REV_DATA_DEF_USE | constructor_definition | 4 |
| if | REV_DATA_DEF_USE | expression_statement | 8 |
| if | REV_DATA_DEF_USE | for | 1 |
| if | REV_ENV_FLOW | env_source | 17 |
| if | REV_next_line | end_loop | 2 |
| if | REV_next_line | modifier_definition | 4 |
| if | REV_pos_next | if | 7 |
| if | end_if | end_if | 7 |
| if | neg_next | new_variable | 2 |
| if | neg_next | return | 2 |
| if | pos_next | if | 7 |
| if | pos_next | new_variable | 15 |
| library_declaration | next_line | struct_declaration | 1 |
| modifier_definition | REV_first_next_line | constructor_definition | 1 |
| modifier_definition | REV_next_line | end_if | 1 |
| modifier_definition | external_call | function_definition | 4 |
| modifier_definition | next_line | if | 4 |
| new_variable | DATA_DEF_USE | for | 3 |
| new_variable | DATA_DEF_USE | while | 6 |
| new_variable | READS_STATE | constructor_definition | 3 |
| new_variable | READS_STATE | for | 8 |
| new_variable | READS_STATE | while | 8 |
| new_variable | REV_DATA_DEF_USE | for | 11 |
| new_variable | REV_WRITES_STATE | new_variable | 2 |
| new_variable | REV_neg_next | if | 2 |
| new_variable | REV_next_line | constructor_definition | 1 |
| new_variable | REV_next_line | end_loop | 2 |
| new_variable | REV_pos_next | for | 13 |
| new_variable | REV_pos_next | if | 15 |
| new_variable | REV_pos_next | while | 4 |
| new_variable | WRITES_STATE | new_variable | 2 |
| new_variable | next_line | for | 9 |
| new_variable | next_line | while | 6 |
| return | REV_DATA_DEF_USE | expression_statement | 7 |
| return | REV_ENV_FLOW | env_source | 12 |
| return | REV_neg_next | if | 2 |
| return | REV_next_line | end_if | 9 |
| return | REV_next_line | end_loop | 3 |
| struct_declaration | REV_next_line | contract_declaration | 4 |
| struct_declaration | REV_next_line | end_if | 1 |
| struct_declaration | REV_next_line | library_declaration | 1 |
| while | REV_DATA_DEF_USE | expression_statement | 6 |
| while | REV_DATA_DEF_USE | new_variable | 6 |
| while | REV_READS_STATE | new_variable | 8 |
| while | REV_next_line | continue_statement | 1 |
| while | REV_next_line | end_if | 2 |
| while | REV_next_line | end_loop | 1 |
| while | REV_next_line | expression_statement | 8 |
| while | REV_next_line | new_variable | 6 |
| while | REV_pos_next | while | 1 |
| while | end_if | end_if | 1 |
| while | neg_next | end_loop | 9 |
| while | pos_next | expression_statement | 4 |
| while | pos_next | new_variable | 4 |
| while | pos_next | while | 1 |

</details>


This round involved no training, GPU use or construction of new semantic graphs. Passing the structural checks does not establish improved effectiveness. The typed variant also changes the number of relation parameters and the aggregation denominator. Checkpoint adaptation and the EdgeAware layer remain deferred to their respective stages. Work stopped at EP1 with a local commit and no automatic push. The final experiments will run on a server with sufficient GPU memory. The local RTX3050 with 4 GiB constrains only current development. The artifacts from this round are stored in WSL.


## 2026-11-10 EP2 completed — MOD_APPLY/CALL_SITE and G4R CPU acceptance checks (Codex)

Revision r9 started at 799865ec. The §0 call corrections passed before edge construction began for all files in both node tasks. Additions comprised EP2_REPORT.md, build_f4.py, recon/ep2_*, three test files and one fixture. Changes covered call_resolve.py and the tests for its r9 exception. Artifacts are stored separately in artifacts/ep2_v1. The existing DFG, NodeSem, original authors’ code and historical artifacts remain unchanged.

On each node task's frozen set of 347 EP0e candidates, resolved calls increased from 312 to 334, reaching 96.2536%. Each task added 22 resolutions with 13 remaining and 0 bindings outside the candidate set. All 558/558 previously resolved reentrancy calls and 552/552 access control calls were preserved field by field. See call_fix/<task>.json for itemized corrections and comparisons with previous bindings.

Both mandatory EP0d criteria still passed. Reentrancy projection was 257/259=99.2278%, with 16/259=6.1776% unresolved. Access control projection was 266/268=99.2537%, with 14/268=5.2239% unresolved. These rates measure projection coverage of the confirmed set. They do not estimate semantic recall across all actual calls.

The correction followed observation of the EP0e results. Historical EP0e recall of 312/347=89.9135% and failure at the 90% threshold remain unchanged. The new 334/347 is descriptive only and cannot revise the preregistered conclusion. Real edge construction began only after both call_fix runs succeeded and the Section 0 report had been written. Final verification checked this sequence.

1. Revision r9 explicitly required two corrections. For library methods, first filter for a formal parameter count equal to the argument count + 1 and a canonical first-parameter type equal to the receiver type, then require a unique match. Classify outer call_option expressions only as address_builtin/call_option without fabricating a function target. Retain uncertainty if multiple candidates still have the same first-parameter type.
2. The user approved use of the frozen Projector to check structural identity in label solely for AST numbers, types and coordinates (call_c43ebd18ece144ba813d112d5caad2d3). Edge rules use no vulnerability labels, predictions or semantic text from label. Identifier spelling serves only to bind AST declaration references. Names do not imply vulnerabilities. Projector was unchanged.
3. Beyond the r9 estimate of 18 direct fixes, the existing receiver_type recursion recovered 4 chained calls. The user approved retaining the observed 22 additions, 334/347 resolved and 13 remaining (call_839a863f2dcb4911bdbeac95e9dcac0a). No type inference rule was added. Decisions are recorded in decisions.json and decisions_chain.json.
4. The add_edges function returns its own independent deep copy. Even if the original graph is passed inadvertently, the function first validates it fully and modifies only the copy. Callers must use the return value. All existing nodes, ordering, attributes and original edge keys/attributes are preserved. No new gpickle file is written.
5. MOD_APPLY retains the frozen GuardAnalyzer rules for scope, inheritance, argument binding and a single placeholder. It expresses application without establishing authorization protection. CALL_SITE retains kind. Nested calls in each statement are enumerated by exact AST identity. A statement receives only one edge to a given definition, retaining evidence for every call.
6. Formal edges derive from original source/F3. The CPU equivalence probe reuses the EP1 binding of the historical 8H feature fixture without reinstating an anonymized primary experiment. The stored cuda:0 comes from the historical config. In the actual run CUDA_VISIBLE_DEVICES was empty and cuda_initialized=false.

### Comparison with expected values across all files

| Task | File instances | MOD_APPLY | CALL_SITE | Total forward edges | EP0 expected MOD/CALL | EP0e CALL candidates |
|---|---:|---:|---:|---:|---|---:|
| reentrancy_node | 71 | 178 | 570 | 748 | 178/180 | 548 |
| access_control_node | 57 | 195 | 564 | 759 | 195/186 | 542 |

| Measure | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| Uniquely resolved modifiers / applications | 178/187 = 95.1872% | 195/204 = 95.5882% |
| Projectable resolved calls / resolved calls | 578/580 = 99.6552% | 572/574 = 99.6516% |

There were 88/86 inherited modifier bindings and 9 unresolved applications per task (modifier_binding). Counts for not_unique/not_in_graph/self_loop/duplicate were all 0. There were 580/574 resolved calls, with 2 not_in_graph and 8 duplicate events per task. The provenance of each call is retained, with only one edge per statement–target pair. The distribution of statement-level call events follows. Expected exclusions such as address_builtin do not count as failures.

| Call event outcome | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| address_builtin | 1191 | 560 |
| builtin | 1443 | 1682 |
| call_option | 355 | 340 |
| cast_member | 22 | 20 |
| duplicate | 8 | 8 |
| emitted | 570 | 564 |
| event_or_struct | 11 | 22 |
| external_member | 69 | 31 |
| new_contract | 7 | 3 |
| not_in_graph | 2 | 2 |
| overload_unresolved | 10 | 10 |
| super | 3 | 3 |
| unknown | 139 | 87 |

| Bound call kind before merging duplicates | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| internal | 198 | 208 |
| inherited | 7 | 6 |
| library | 372 | 357 |
| overload_arity | 3 | 3 |

| §0 reason for unknown in the original call pool | Reentrancy before → after | Access control before → after |
|---|---:|---:|
| receiver_or_member_not_confirmed | 104→82 | 74→52 |
| unbound_or_unsupported_identifier | 61→61 | 36→36 |
| unsupported_callee_shape | 353→0 | 4→1 |

The original call pool in §0 and the statement subtrees have different denominators. Counts for the transitions unknown→address_builtin, unknown→call_option and unknown→resolved were 351/2/22 for reentrancy and 0/3/22 for access control. Each task still has 13 unbound candidates in the frozen using set.

### Model and regression acceptance checks

| Task/fold0 | G3R-T → G4R canonical count | New canonical rows/layer | G4R parameters | Construction (s) | Forward and backward passes (s) |
|---|---|---:|---:|---:|---:|
| reentrancy_node | 220→232 | 12 | 5,275,172 | 23.336 | 4.495 |
| access_control_node | 234→246 | 12 | 5,390,084 | 9.955 | 2.803 |

With E1 empty, G4R matched G3R-T on both tasks bit for bit in canonical keys, endpoints, all parameters and evaluation outputs. Adding the current E1 passed independent validate_registration checks. The 12 new canonical rows per layer, including explicit REV_ relations, were checked bitwise using the existing relation_seed and anchor model's Xavier range. A second fresh construction produced identical results. All shared non-relation parameters and previous relation rows remained bitwise identical to G3R-T.

Each task gained 98,496 parameters. A single CPU forward and backward pass used mean(logits²) solely to check finite values and differentiability, without a supervised objective or optimizer invocation, step=0. Assembly retained frozen label integrity checks. The single local measurements of construction and computation times do not provide performance benchmarks or training times. Original F3 file SHA digests and in-memory graph fingerprints were preserved.

Full CPU regression results were EdgeSem 177 passed, NodeSem 1353 passed and DFG v2 2653 passed, totaling 4183 without skips. Relative to EP1, EdgeSem added 28 tests covering library overloads and call options, renaming and shadowing counterexamples, modifier inheritance, parameters and placeholders, merging repeated statement edges, rejection of altered edges, invariance to label perturbation and real G4R model acceptance. Existing dependency deprecation warnings were retained.

Expectations for three real files were established by manual source review and source SHA binding before the builder ran. For reentrancy_bonus.sol the expectation was 0 MOD_APPLY edges and 1 withdrawReward call. For rubixi.sol it was 6 MOD_APPLY and 3 CALL_SITE edges. For unprotected0.sol both counts were 0. Defining a modifier without applying it does not justify adding an edge.

Three development failures and their corresponding source snapshots were preserved.
- call_fix_tests failed during collection because a new test used a relative import in a directory outside a package. An absolute import resolved the issue.
- call_fix_tests_import recorded 88 passes and 2 failures. The previous equivalence assertion incorrectly required unchanged behavior when the built-in now had an empty legacy_type. Differences are permitted only for the same-name overloads specified in r9 when argument count and canonical receiver type yield a unique match. All other bindings remain subject to strict comparison. After correction, 90 passed.
- builder_tests recorded 14 passes and 3 failures. The third positional argument of NetworkX MultiDiGraph.get_edge_data is key, so the code switched to the keyword argument default={}. After correction, 17 passed.

Logs are in execution/ and snapshots of previous implementations in development/. Failure records were preserved and no formal training was repeated. All three full regression suites ran only after completion of the changes. Development failures were excluded from the experimental run count.

### Records, commands and outstanding work

The before.json file binds r9 HEAD 799865ec79f085ab100d009aadd8fed7a9a048f7 and PROMPTS SHA 362d1d6462c39adaf16b10aef56f7c78386f76f8dafcce992f0cf04a02436455. Initial ff-only synchronization confirmed that the branch was current. Each task manifest binds the original F0/F3, plan, store, audit, source code, implementation files and JSONL/Audit SHA digests. Matching filenames alone do not establish identity.

Final verification by ep2_verify.py checked 750 frozen source files, 354 DFG _code_refs entries, 51 other EdgeSem source files, 321 earlier artifacts, 697 input references and the read-only 8H load. It checked AST anchors at new edge endpoints, provenance evidence and call audits individually. Removing the new edges from the in-memory copy must reproduce the original graph fingerprint exactly. The original byte prefixes of three documents were unchanged. Appended text and the new report passed UTF-8/Chinese checks. The acceptance receipt is in verification.json. The summary.json file and two probe records contain the computation results.

Execution used mando on CPU with the original TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1 and OMP/MKL each set to 2.

    python -B -m scripts.edge_sem.recon.ep2_common
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_tests_legacy_type -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_call_fix.py scripts/edge_sem/tests/test_call_resolve.py
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_reentrancy_node -- -m scripts.edge_sem.recon.ep2_call_fix --task reentrancy_node
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_access_control_node -- -m scripts.edge_sem.recon.ep2_call_fix --task access_control_node
    python -B -m scripts.edge_sem.recon.ep2_run --name builder_tests_multigraph -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep2_run --name build_reentrancy_node -- -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/ep2_v1/reentrancy_node
    python -B -m scripts.edge_sem.recon.ep2_run --name build_access_control_node -- -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/ep2_v1/access_control_node
    python -B -m scripts.edge_sem.recon.ep2_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name collect_report -- -m scripts.edge_sem.recon.ep2_report
    python -B -m scripts.edge_sem.recon.ep2_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:291526 docs/training_changes_2026-10-07.md:1076536 scripts/edge_sem/PROGRESS.md:25964 scripts/edge_sem/EP2_REPORT.md scripts/edge_sem/artifacts/ep2_v1/call_fix/REPORT.md
    python -B -m scripts.edge_sem.recon.ep2_run --name verify -- -m scripts.edge_sem.recon.ep2_verify

The first formal edge_tests run also set EDGESEM_EP2_RECEIPTS to the absolute probes path for the new batch. Two receipts were created in exclusive mode only on success. Routine regression runs leave this variable unset. Existing directories and receipts cannot be overwritten. Exact argv, start times, exit codes, elapsed times and log SHA digests are recorded in execution/. Do not rerun these commands to overwrite the completed batch.

GUARDS, edge attributes, the EdgeAwareHGT layer and formal checkpoint/training scheduling remain unimplemented. G4R currently contains only the MOD_APPLY/CALL_SITE subset of E1. Each task retains 9 modifier binding failures, 10 equal-arity overloads, 3 super calls and other unknowns under the original rules. Each task has 2 resolved calls without exact graph projections. No nearby nodes are substituted. MOD_APPLY alone cannot establish access control. CALL_SITE does not constitute complete cross-file or dynamic call analysis.

The final experiments will run in a separate batch on a server with sufficient GPU memory. The current RTX3050 4 GiB limits local development only. This stage involved no server deployment or acceptance testing. All artifacts remain in WSL without additional large caches on drive C. There was no GPU use, training or new weight generation. Work stopped at EP2 with a local commit under the shared workflow, without an automatic push or transition to EP3.


## 2026-11-10 EP3 completed — GUARDS and integration of the full E1 relation set (Codex)

Starting revision edge-sem f138c6b2b42cc2131866005deaf6d98bb070f651. PROMPTS r10 SHA 5946f94a53dd04f4e73a62967e0ef15f3e85f958f680bc00351deda5890ab00f. Work began with a review of §4.1 and the design/EP3 requirements. An ff-only synchronization confirmed that the branch was current. Historical documents received append-only updates.

## Implementation and approved decisions

The changes modified build_f4.py and tests/test_build_f4_model.py and added guard_edges.py, recon/ep3_common.py, ep3_archive.py, ep3_run.py, ep3_report.py, ep3_verify.py, tests/test_build_f4_guards.py, test_build_f4_guards_model.py and fixtures/ep3_guards.sol. The report is EP3_REPORT.md and the separate artifact directory is artifacts/ep3_v1. Existing guard_source, call_resolve, DFG, NodeSem, the authors' code and all previous artifacts were unchanged.

1. Each file reuses a single GuardAnalyzer. Targets are limited to exactly projected nodes with AST types in STATEMENTS, including conditions, loops and statements in modifier bodies. Definition nodes are excluded as GUARDS targets. Non-modifier guards use _anchor directly. Missing mappings trigger a complete audit record and prevent sealing the task manifest. Nearby statements are never substituted.
2. The existing modifier_guard_sources procedure supplies inner_anchor for modifier sources. Modifier records for each target must appear at the end of the for_node list and match the source list entry by entry on public_record. GUARDS links a guard in the modifier body directly to the modified statement, retaining invocation_anchor for provenance without traversing MOD_APPLY. Inheritance uses the original frozen same-file binding.
3. Each source/target pair receives a single GUARDS edge. The evidence field retains all records in the original for_node order. The top-level kind field is a sorted list of distinct values. The operand_classes field retains original values such as msg.sender and timestamp without mapping them to caller_identity. Empty operand_classes for loop_cond follow the frozen design. The existing offset=0 in public_record is also preserved without treating it as a new attribute.
4. Targets classified as unknown retain confirmed guard edges. Self-loops are counted but excluded. The add_edges function additionally checks both GUARDS endpoints against STATEMENTS. Role checks for the other two relation types are unchanged. The function still returns an independent deep copy.
5. The user approved explicit read-only loading of the EP2 archive (call_77a0cd9dcd464ce3b3ab20d7ad8bb54f). The previous manifest binds the build_f4 SHA, so normal loading still rejects implementation changes. The ep3_archive module checks the earlier verification/summary/report, original source SHA digests, pre-change snapshots and all inputs/artifacts. Exceptions are limited to two fixed EP2 manifests and snapshots of two explicitly modified files. The previous plan/seal/artifacts remain intact. EP2 model regression now uses this explicit entry point. The default production load_edges still checks current SHA digests.
6. Under the previously approved Projector structural identity restriction, only frozen code may read AST numbers, types and coordinates from label. Edge construction uses no vulnerability labels, predictions or interpretations of identifiers as vulnerability indicators. Function names appear only in diagnostics for maximum in-degree locations. Declaration names participate only in the original binding process.

## Results on real data

| Task | File instances | MOD_APPLY | CALL_SITE | Forward GUARDS edges | Guard records | Edges with multiple evidence records | Unknown targets |
|---|---:|---:|---:|---:|---:|---:|---:|
| reentrancy_node | 71 | 178 | 570 | 6921 | 6956 | 31 | 12 |
| access_control_node | 57 | 195 | 564 | 4502 | 4537 | 31 | 12 |

The two tasks completed 71 and 57 file instances, respectively. The 6956/4537 GUARDS records matched EP0/RECON exactly for each file, with no differences in target sets. All non-modifier records (6340/6340, 3822/3822) and modifier records (616/616, 715/715) mapped exactly. There were no missing mappings or self-loops. The resulting 6921/4502 distinct edges matched the EP0b estimates exactly.

Each task had 31 edges with multiple evidence records, all with kind combinations consisting of internal_check. A total of 35 duplicate records were merged into these edges without discarding the records themselves. Sorting by normalized text reproduced every EP2 MOD_APPLY and CALL_SITE JSON row (178/570, 195/564), extending verification beyond aggregate counts.

Each task had 12 targets with guard_status=unknown, of which 2 still had confirmed incoming GUARDS edges and retained unknown status. In EP2, all 9 unresolved modifier_invocation cases occurred in constructor headers. Frozen general identifier resolution classified them as contract_declaration. The original modifier member lookup returned no match, retaining modifier_binding as the failure reason. No MOD_APPLY edge was added and base constructor applications were excluded from modifier guards.

| kind | Reentrancy records/mapped | Access control records/mapped |
|---|---:|---:|
| require | 4082/4082 | 2586/2586 |
| if_branch | 994/994 | 748/748 |
| early_exit | 1008/1008 | 226/226 |
| loop_cond | 175/175 | 181/181 |
| modifier | 616/616 | 715/715 |
| internal_check | 81/81 | 81/81 |

## In-degree statistics and identities of nodes attaining the maximum

| Task | Population | Nodes | Mean GUARDS in-degree | Median | Maximum |
|---|---|---:|---:|---:|---:|
| reentrancy_node | All original F3 nodes including env | 12223 | 0.566228 | 0 | 13 |
| reentrancy_node | Authors' nodes excluding env | 12036 | 0.575025 | 0.0 | 13 |
| reentrancy_node | Statement targets in this stage | 6635 | 1.043105 | 1 | 13 |
| access_control_node | All original F3 nodes including env | 7892 | 0.570451 | 0.0 | 13 |
| access_control_node | Authors' nodes excluding env | 7710 | 0.583917 | 0.0 | 13 |
| access_control_node | Statement targets in this stage | 4664 | 0.965266 | 1.0 | 13 |

| Task | File/function | Source SHA256 | Node IDs attaining the maximum |
|---|---|---|---|
| reentrancy_node | buggy_24.sol/invest | 56a65952a6be4eaf4f21d09d2e2c10d99dfebfb0cf85bf16b7e085af76197bdb | 1868, 1869, 1870 |
| access_control_node | buggy_24.sol/invest | 1c5ac378add0c2d531237ca87366e49101a7002528c81a90f8355d9bc66c2a4b | 689, 690, 691 |

The two files named buggy_24.sol are distinguished by task/cohort and source SHA. Complete per-node in-degrees and histograms are in f4_audit.json. The shared filename does not establish identity.

## CPU model acceptance

| Task/fold0 | G3R-T → G4R canonical count | GUARDS rows added since EP2 | All new E1 rows/layer | Parameters | Construction (s) | Forward and backward passes (s) |
|---|---|---:|---:|---:|---:|---:|
| reentrancy_node | 220→274 | 42 | 54 | 5,619,908 | 24.695 | 5.436 |
| access_control_node | 234→292 | 46 | 58 | 5,767,652 | 10.453 | 3.289 |

With E1 empty, G4R matched G3R-T on both tasks bit for bit in canonical keys, endpoints, all parameters and evaluation outputs. Independent validate_registration checks passed after all three relations were added. Relative to EP2, the 42/46 new GUARDS/REV_GUARDS canonical rows, together with the existing 12 MOD_APPLY/CALL_SITE rows, yielded 54/58 E1 parameter rows per layer. All were checked bitwise using the original relation_seed and the anchor model's Xavier range. Repeated fresh construction yielded identical results. All shared parameters and previous relation rows matched G3R-T.

The CPU objective was mean(logits²). Both forward and backward passes yielded finite values, with optimizer step=0. This check involved no supervised training or detection scores. Single local measurements of construction and forward/backward times cannot establish GPU memory needs or training performance. Historical 8H features remain CPU equivalence fixtures carried over from EP1/EP2. They do not determine the subsequent primary view. The recorded config.device=cuda:0 comes from the historical configuration. In the actual run CUDA_VISIBLE_DEVICES was empty and cuda_initialized=false.

## Complete list of new canonical relations

### reentrancy_node — all new GUARDS canonical relations

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | expression_statement | 3323 |
| expression_statement | GUARDS | for | 24 |
| expression_statement | GUARDS | if | 546 |
| expression_statement | GUARDS | new_variable | 575 |
| expression_statement | GUARDS | return | 249 |
| expression_statement | GUARDS | while | 18 |
| expression_statement | REV_GUARDS | expression_statement | 3323 |
| expression_statement | REV_GUARDS | for | 60 |
| expression_statement | REV_GUARDS | if | 1658 |
| expression_statement | REV_GUARDS | while | 36 |
| for | GUARDS | expression_statement | 60 |
| for | GUARDS | if | 21 |
| for | GUARDS | new_variable | 34 |
| for | GUARDS | while | 2 |
| for | REV_GUARDS | expression_statement | 24 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | expression_statement | 1658 |
| if | GUARDS | if | 173 |
| if | GUARDS | new_variable | 81 |
| if | GUARDS | return | 90 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | expression_statement | 546 |
| if | REV_GUARDS | for | 21 |
| if | REV_GUARDS | if | 173 |
| if | REV_GUARDS | while | 13 |
| new_variable | REV_GUARDS | expression_statement | 575 |
| new_variable | REV_GUARDS | for | 34 |
| new_variable | REV_GUARDS | if | 81 |
| new_variable | REV_GUARDS | while | 8 |
| return | REV_GUARDS | expression_statement | 249 |
| return | REV_GUARDS | if | 90 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | expression_statement | 36 |
| while | GUARDS | if | 13 |
| while | GUARDS | new_variable | 8 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |

### access_control_node — all new GUARDS canonical relations

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | expression_statement | 2562 |
| expression_statement | GUARDS | for | 20 |
| expression_statement | GUARDS | if | 166 |
| expression_statement | GUARDS | new_variable | 237 |
| expression_statement | GUARDS | return | 240 |
| expression_statement | GUARDS | while | 18 |
| expression_statement | REV_GUARDS | expression_statement | 2562 |
| expression_statement | REV_GUARDS | for | 58 |
| expression_statement | REV_GUARDS | if | 678 |
| expression_statement | REV_GUARDS | while | 42 |
| for | GUARDS | expression_statement | 58 |
| for | GUARDS | if | 21 |
| for | GUARDS | new_variable | 33 |
| for | GUARDS | while | 2 |
| for | REV_GUARDS | expression_statement | 20 |
| for | REV_GUARDS | if | 1 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | expression_statement | 678 |
| if | GUARDS | for | 1 |
| if | GUARDS | if | 185 |
| if | GUARDS | new_variable | 90 |
| if | GUARDS | return | 115 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | expression_statement | 166 |
| if | REV_GUARDS | for | 21 |
| if | REV_GUARDS | if | 185 |
| if | REV_GUARDS | while | 14 |
| new_variable | REV_GUARDS | expression_statement | 237 |
| new_variable | REV_GUARDS | for | 33 |
| new_variable | REV_GUARDS | if | 90 |
| new_variable | REV_GUARDS | while | 8 |
| return | REV_GUARDS | expression_statement | 240 |
| return | REV_GUARDS | if | 115 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | expression_statement | 42 |
| while | GUARDS | if | 14 |
| while | GUARDS | new_variable | 8 |
| while | GUARDS | while | 2 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |
| while | REV_GUARDS | while | 2 |

## Sparse new canonical relations (fewer than 20 edges)

### reentrancy_node — new relations with fewer than 20 edges

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | while | 18 |
| for | GUARDS | while | 2 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | while | 13 |
| new_variable | REV_GUARDS | while | 8 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | if | 13 |
| while | GUARDS | new_variable | 8 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |

### access_control_node — new relations with fewer than 20 edges

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | while | 18 |
| for | GUARDS | while | 2 |
| for | REV_GUARDS | if | 1 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | for | 1 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | while | 14 |
| new_variable | REV_GUARDS | while | 8 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | if | 14 |
| while | GUARDS | new_variable | 8 |
| while | GUARDS | while | 2 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |
| while | REV_GUARDS | while | 2 |

## Tests and development failures

The full CPU regression run passed 198 EdgeSem, 1353 NodeSem and 2653 DFG v2 checks, totaling 4204 without skips. The additions comprised 19 guard/archive cases and 2 real model acceptance checks. The original EP2 model tests remained in the suite. Coverage included require, temporal and false-branch polarity, multiple evidence records for internal checks, paired modifiers/inheritance, unknown base constructors, preservation of known edges under uncertainty, early_exit, arithmetic, loop and conditional targets, missing exact sources, illegal GUARDS roles, input invariance and rejection of altered archive digests.

The first guard_unit_tests run recorded 35 passed and 1 failed. The diagnostic code incorrectly queried only ClosedScopeJ.declarations, which contains contract members but excludes contract declarations. As a result, declaration types for base constructor names were empty. The correction uses frozen AstSemantics.resolve_identifier to report declaration types while retaining the original query results for modifier_scope_declaration_types/anchors. Only the description changed. Binding, guard and edge selection rules remained intact. The failure log and original guard_edges snapshot remain in execution/ and development/. After correction, guard_unit_identifier recorded 36 passed. Failure evidence was preserved. Real edge construction and model acceptance each passed on the first attempt. No training was retried.

Final read-only ep3_verify checks covered 750 frozen source files, 354 DFG computational references, 60 other EdgeSem source files, 389 historical artifacts, 697 input references and the 8H load. The verifier recovered the frozen guard sequence for each statement from original sources and checked node identity, anchors, provenance, polarity, original operand classes, ordering and all evidence for each JSONL entry. It also checked EP2 rows, per-node in-degrees and canonical edge counts in the model. Removing new edges from the in-memory copy must reproduce the original F3 fingerprint exactly. See verification.json for the receipt. The three documents retained their original byte prefixes and passed UTF-8/Chinese checks.

## Commands used

Execution used mando on CPU with the original TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1 and OMP/MKL each set to 2.

    python -B -m scripts.edge_sem.recon.ep3_common
    python -B -m scripts.edge_sem.recon.ep3_run --name guard_unit_identifier -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_guards.py scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep3_run --name build_reentrancy_node -- -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/ep3_v1/reentrancy_node
    python -B -m scripts.edge_sem.recon.ep3_run --name build_access_control_node -- -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/ep3_v1/access_control_node
    python -B -m scripts.edge_sem.recon.ep3_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name collect_report -- -m scripts.edge_sem.recon.ep3_report
    python -B -m scripts.edge_sem.recon.ep3_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:293293 docs/training_changes_2026-10-07.md:1087897 scripts/edge_sem/PROGRESS.md:37100 scripts/edge_sem/EP3_REPORT.md
    python -B -m scripts.edge_sem.recon.ep3_run --name verify -- -m scripts.edge_sem.recon.ep3_verify

The first complete EdgeSem regression run set EDGESEM_EP3_RECEIPTS to the absolute probes path for this batch and created two CPU receipts in exclusive mode after success. Routine tests leave it unset. All output directories and receipts reject overwriting. Exact argv, elapsed times, exit codes and log SHA digests are stored in execution/. Do not rerun these commands to overwrite the completed batch.

## Limitations and stopping point

GUARDS represents lexical and restricted call-related guard evidence within the frozen analyzer's supported scope. It establishes neither complete control dependence, authorization correctness nor effective vulnerability prevention. All three E1 relations, MOD_APPLY, CALL_SITE and GUARDS, are now integrated. E2 edge attributes, the EdgeAware layer, the formal runner and effectiveness evaluation remain assigned to subsequent prompts. EP3 does not implement EP4. Empty loop_cond operands, unknowns and call coverage limitations are retained. The historical EP0e result of 312/347 remains below its threshold.

The final experiments will run in a separate batch on a server with sufficient GPU memory. The local RTX3050 4 GiB limits current development only. This stage involved no server deployment, GPU memory measurement or training. Artifacts remain in WSL without additional large caches on drive C. D1 primary view, D2 training protocol and D3 freeze for seven categories still require confirmation under the documentation before training. CPU fixtures confer no implicit approval. The shared workflow calls for a local commit and a stop at EP3 without an automatic push.


# EP4 Generic F4 construction, 74-dimensional attributes and endpoint tests (2026-11-10, modified by Codex)

EP4 was completed in accordance with PROMPTS.md r11, covering generic F4 construction, 74-dimensional edge attributes, endpoint tests for both tasks and a common set of core bits. Attributes were computed from original-name source code, frozen facts and sealed L1–L3 evidence. At model integration, reverse edges will receive copies of the corresponding forward vectors. No training or GPU use occurred, so no conclusions can be drawn about detection performance or GPU memory consumption. Previous graphs, labels, folds, features, initial values, checkpoints and plans remain unchanged.

## Generic construction and consistency with historical results

The production modules build_f4/guard_edges no longer depend on recon or EP2/EP0 at runtime. Historical comparisons moved to recon/ep4_rebuild.py. The new manifest version is edgesem-f4-v1. The default loader rejects older versions. Historical artifacts undergo explicit read-only verification. The new edges in both node tasks are byte-for-byte identical to those in EP3. Guard classifications and mapping counts are unchanged.

| Task | MOD_APPLY | CALL_SITE | GUARDS | Guard records | Ordinary mappings | Modifier mappings | Unknown targets |
|---|---|---|---|---|---|---|---|
| access_control_contract | 526 | 1247 | 8098 | 8165 | 6767/6767 | 1398/1398 | 59 |
| access_control_node | 195 | 564 | 4502 | 4537 | 3822/3822 | 715/715 | 12 |
| reentrancy_contract | 547 | 1317 | 10172 | 10274 | 8928/8928 | 1346/1346 | 18 |
| reentrancy_node | 178 | 570 | 6921 | 6956 | 6340/6340 | 616/616 | 12 |


The contract tasks verify only the generic construction entry point and are excluded from local E-A/E-B runs. Deduplication reduced 549 modifier applications to 547 edges in the reentrancy contract task and 527 to 526 in access control. The earlier EP0 access control count of 528 included traversal of an additional fallback_receive_definition. The formal MOD_APPLY rule covers only function_definition/constructor_definition. The file was 0x0d689d1d3ef39e379329d9fc88eabceccc1215a0.sol, source SHA ac6e70721c9d4ff51c6c6653195b62892672321253cf38883bd5d4d771bb82de, fallback offset 3383, modifier span 3409–3418. The rule was left unchanged despite the discrepancy with the earlier count. Both guard record counts, 10274/8165, matched EP0, with 0 missing mappings. See development/contract_scope.py and execution/contract_scope.log for evidence.

## Attribute artifacts and endpoint screening

| Task | Attribute rows | All-zero rows | Proportion of all-zero rows | Rows with missing-value or unknown-value diagnostics |
|---|---|---|---|---|
| access_control_node | 21830 | 2728 | 12.497% | 9530 |
| reentrancy_node | 31372 | 2786 | 8.881% | 14562 |


The active directory is scripts/edge_sem/artifacts/ep4_v1/attributes_attempt3. Each task has attrs.npz, manifest/seal, stats.json, diagnostics.json, fact_provenance.json and endpoint_test.json. The shared layout/selection files seal the 74-dimensional layout and common selection. Exact alignment of the uint8 binary matrix uses the file, endpoints, relation and parallel-edge index. Source SHA digests, row order and numeric_digest were all verified.

The 46 core dimensions are [0, 1, 2, 5, 7, 8, 9, 10, 11, 12, 13, 17, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 31, 32, 34, 35, 36, 37, 39, 40, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 68, 69, 71, 72].

The 26 context dimensions are [3, 4, 16, 18, 30, 41, 42, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 69, 70, 71, 72, 73]. An unknown bit may belong to both groups.

Candidates [6, 14, 33, 38] were zero throughout both tasks and were excluded from the core. Bit 15 remains disabled at all times.

| Core bit | Name | Joint decision |
|---|---|---|
| 0 | ctrl_src_dominates_dst | undetermined |
| 1 | ctrl_dst_postdominates_src | undetermined |
| 2 | ctrl_branch_contains_ext_call | undetermined |
| 5 | var_kind_return_var | undetermined |
| 7 | value_shape_mapping | core |
| 8 | value_shape_array | core |
| 9 | value_shape_address | core |
| 10 | value_shape_integer | core |
| 11 | value_shape_bool | undetermined |
| 12 | value_shape_bytes_string | core |
| 13 | value_shape_struct_contract | core |
| 17 | def_kind_compound | undetermined |
| 19 | def_kind_incdec_or_delete | core |
| 20 | def_loop_carried | core |
| 21 | use_path_crosses_ext_call | core |
| 22 | use_context_condition | core |
| 23 | use_context_call | core |
| 24 | use_context_arithmetic | undetermined |
| 25 | use_context_state_write_value | core |
| 26 | use_context_return | core |
| 27 | arith_op_additive | undetermined |
| 28 | arith_op_multiplicative | undetermined |
| 29 | arith_op_exponent | undetermined |
| 31 | write_access_indexed | core |
| 32 | write_access_member | undetermined |
| 34 | write_op_assign | core |
| 35 | write_op_increase | undetermined |
| 36 | write_op_decrease | undetermined |
| 37 | call_low_level | undetermined |
| 39 | call_sends_value | undetermined |
| 40 | call_return_checked | undetermined |
| 43 | guard_kind_require | core |
| 44 | guard_kind_if_branch | core |
| 45 | guard_kind_early_exit | core |
| 46 | guard_kind_loop_cond | core |
| 47 | guard_kind_modifier | core |
| 48 | guard_kind_internal_check | undetermined |
| 49 | guard_operands_caller_identity | core |
| 50 | guard_operands_block_time | core |
| 51 | guard_operands_amount_balance | core |
| 52 | guard_operands_external_result | core |
| 53 | guard_operands_hash | core |
| 68 | unk_cfg | The unknown bit follows the field it qualifies |
| 69 | unk_dfg | The unknown bit follows the field it qualifies |
| 71 | unk_state | The unknown bit follows the field it qualifies |
| 72 | unk_guard | The unknown bit follows the field it qualifies |


The thresholds are fixed. An endpoint qualifies only if it has at least 2 edges of the same relation on the same side and at least one of these has bit value 1. A bit moves to context if the aggregate qualifying count is ≥30 and the proportion with constant values is ≥99%. Classification as an endpoint attribute in either task removes the bit from the common core. If both sides have fewer than 30 qualifying endpoints, the bit is retained and marked undetermined. An undetermined result provides no proof of independent edge information. Unknown bits follow the fields they qualify and are excluded from endpoint testing. Screening uses neither labels nor model scores.

One substantive limitation is that 17 known attribute bits in the common core remain undetermined because of insufficient sample sizes. The preregistered rule retains them without establishing that they add independent information. For relations such as READS_STATE/ENV_FLOW, use_context lacks an exact dfg.to source, so all 0 values do not imply the absence of context. The end_if nodes and some control edges lack mappable semantic CFG endpoints, resulting in high unk_cfg proportions. Subsequent interpretation and rule-based baselines must consult the corresponding unknown and gap records. This stage left the frozen facts unchanged despite these gaps.

## Nonzero proportions by relation and attribute group

### access_control_node

| Relation | Edges | All zero | control | var_kind | value_shape | def_kind | data_path | use_context | arith_op | write_access | write_op | call | guard_kind | guard_operands | context | env_kind | unknown | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALL_SITE | 564 | 2.660% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 26.950% | 0.000% | 0.000% | 69.504% | 0.000% | 11.879% | 62.057% |
| DATA_DEF_USE | 3923 | 0.000% | 0.000% | 100.000% | 98.929% | 98.751% | 33.520% | 12.388% | 0.357% | 0.000% | 0.000% | 0.688% | 0.000% | 0.000% | 96.227% | 0.000% | 3.135% | 0.000% |
| ENV_FLOW | 1948 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.846% | 85.010% | 4.825% | 0.000% |
| GUARDS | 4502 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 57.774% | 88.627% | 0.000% | 20.347% | 0.000% |
| MOD_APPLY | 195 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.487% | 85.641% | 100.000% | 0.000% | 0.000% | 0.000% |
| READS_STATE | 1091 | 0.000% | 0.000% | 0.000% | 92.851% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 98.350% | 0.000% | 24.198% | 0.000% |
| WRITES_STATE | 767 | 0.000% | 0.000% | 0.000% | 89.570% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 98.044% | 0.000% | 0.000% | 0.000% | 84.355% | 0.000% | 22.034% | 0.000% |
| end_if | 221 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 31.674% | 0.000% | 100.000% | 0.000% |
| external_call | 688 | 68.023% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 5.523% | 0.000% | 0.000% | 29.797% | 0.000% | 0.000% | 0.000% |
| first_next_line | 73 | 0.000% | 1.370% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 93.151% | 0.000% | 98.630% | 0.000% |
| internal_call | 591 | 10.660% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 48.223% | 0.000% | 0.000% | 69.036% | 0.000% | 0.000% | 0.000% |
| neg_next | 239 | 0.000% | 26.360% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 34.728% | 0.000% | 74.895% | 0.000% |
| next_line | 4614 | 0.000% | 83.875% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 87.169% | 0.000% | 16.558% | 0.000% |
| pos_next | 232 | 0.000% | 81.897% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 85.776% | 0.000% | 28.017% | 0.000% |
| recursive_method_call | 2182 | 100.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% |


| Relation | unk_cfg | unk_dfg | unk_order | unk_state | unk_guard |
|---|---|---|---|---|---|
| CALL_SITE | 0 / 0.000% | 0 / 0.000% | 67 / 11.879% | 0 / 0.000% | 0 / 0.000% |
| DATA_DEF_USE | 0 / 0.000% | 93 / 2.371% | 54 / 1.376% | 0 / 0.000% | 0 / 0.000% |
| ENV_FLOW | 0 / 0.000% | 92 / 4.723% | 54 / 2.772% | 0 / 0.000% | 8 / 0.411% |
| GUARDS | 0 / 0.000% | 0 / 0.000% | 916 / 20.347% | 0 / 0.000% | 2 / 0.044% |
| MOD_APPLY | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| READS_STATE | 0 / 0.000% | 250 / 22.915% | 166 / 15.215% | 9 / 0.825% | 12 / 1.100% |
| WRITES_STATE | 0 / 0.000% | 169 / 22.034% | 132 / 17.210% | 0 / 0.000% | 0 / 0.000% |
| end_if | 221 / 100.000% | 0 / 0.000% | 56 / 25.339% | 0 / 0.000% | 0 / 0.000% |
| external_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| first_next_line | 72 / 98.630% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| internal_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| neg_next | 177 / 74.059% | 0 / 0.000% | 64 / 26.778% | 0 / 0.000% | 0 / 0.000% |
| next_line | 744 / 16.125% | 0 / 0.000% | 370 / 8.019% | 0 / 0.000% | 12 / 0.260% |
| pos_next | 53 / 22.845% | 0 / 0.000% | 65 / 28.017% | 0 / 0.000% | 1 / 0.431% |
| recursive_method_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |


The source gaps were {"no_exact_dfg_to_for_this_edge": 6550, "target_dfg_inapplicable_var_kind_from_sealed_symbol": 22}.

### reentrancy_node

| Relation | Edges | All zero | control | var_kind | value_shape | def_kind | data_path | use_context | arith_op | write_access | write_op | call | guard_kind | guard_operands | context | env_kind | unknown | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALL_SITE | 570 | 2.456% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 27.895% | 0.000% | 0.000% | 72.632% | 0.000% | 9.825% | 63.860% |
| DATA_DEF_USE | 3469 | 0.000% | 0.000% | 100.000% | 98.789% | 98.645% | 50.649% | 31.450% | 0.922% | 0.000% | 0.000% | 6.486% | 0.000% | 0.000% | 95.734% | 0.000% | 3.488% | 0.000% |
| ENV_FLOW | 3200 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.906% | 93.562% | 2.594% | 0.000% |
| GUARDS | 6921 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 64.153% | 93.484% | 0.000% | 10.779% | 0.000% |
| MOD_APPLY | 178 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.438% | 84.831% | 100.000% | 0.000% | 0.000% | 0.000% |
| READS_STATE | 3070 | 0.000% | 0.000% | 0.000% | 96.059% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.414% | 0.000% | 8.404% | 0.000% |
| WRITES_STATE | 2254 | 0.000% | 0.000% | 0.000% | 95.031% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 98.846% | 0.000% | 0.000% | 0.000% | 94.676% | 0.000% | 7.542% | 0.000% |
| end_if | 379 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 63.325% | 0.000% | 100.000% | 0.000% |
| external_call | 707 | 66.195% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 12.588% | 0.000% | 0.000% | 31.683% | 0.000% | 0.000% | 0.000% |
| first_next_line | 67 | 0.000% | 1.493% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 2.985% | 0.000% | 98.507% | 0.000% |
| internal_call | 464 | 12.284% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 45.690% | 0.000% | 0.000% | 63.793% | 0.000% | 0.000% | 0.000% |
| neg_next | 1083 | 0.000% | 6.094% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 83.657% | 0.000% | 94.090% | 0.000% |
| next_line | 6355 | 0.000% | 78.993% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 80.661% | 0.000% | 21.353% | 0.000% |
| pos_next | 408 | 0.000% | 92.647% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 94.118% | 0.000% | 12.990% | 0.000% |
| recursive_method_call | 2247 | 100.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% |


| Relation | unk_cfg | unk_dfg | unk_order | unk_state | unk_guard |
|---|---|---|---|---|---|
| CALL_SITE | 0 / 0.000% | 0 / 0.000% | 56 / 9.825% | 0 / 0.000% | 0 / 0.000% |
| DATA_DEF_USE | 0 / 0.000% | 91 / 2.623% | 54 / 1.557% | 0 / 0.000% | 0 / 0.000% |
| ENV_FLOW | 0 / 0.000% | 80 / 2.500% | 46 / 1.438% | 0 / 0.000% | 8 / 0.250% |
| GUARDS | 0 / 0.000% | 0 / 0.000% | 746 / 10.779% | 0 / 0.000% | 2 / 0.029% |
| MOD_APPLY | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| READS_STATE | 0 / 0.000% | 244 / 7.948% | 114 / 3.713% | 9 / 0.293% | 12 / 0.391% |
| WRITES_STATE | 0 / 0.000% | 169 / 7.498% | 96 / 4.259% | 0 / 0.000% | 0 / 0.000% |
| end_if | 379 / 100.000% | 0 / 0.000% | 39 / 10.290% | 0 / 0.000% | 0 / 0.000% |
| external_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| first_next_line | 66 / 98.507% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| internal_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| neg_next | 1017 / 93.906% | 0 / 0.000% | 44 / 4.063% | 0 / 0.000% | 0 / 0.000% |
| next_line | 1335 / 21.007% | 0 / 0.000% | 308 / 4.847% | 0 / 0.000% | 12 / 0.189% |
| pos_next | 41 / 10.049% | 0 / 0.000% | 53 / 12.990% | 0 / 0.000% | 1 / 0.245% |
| recursive_method_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |


The source gaps were {"no_exact_dfg_to_for_this_edge": 10195, "target_dfg_inapplicable_var_kind_from_sealed_symbol": 22}.

The file stats.json also records the proportion of incoming edges with each bit set for positive and negative target nodes under the original authors’ labels. The original node_info_vulnerabilities rule assigns 0 to None and 1 to non-None, excluding env nodes. These groups are independent of L-audit. Labels were read only after attribute computation, screening and sealing, and played no role in decisions about features, samples, thresholds or core bits.

## Approved adjustments and scope

1. call_3ed2f55f68424011a5631df0cab83e86 — A single data edge may carry multiple variables. The union of all evidence yields multi-hot var_kind/value_shape groups. The representation retains 74 dimensions without splitting edges or arbitrarily selecting one variable. Other one-hot groups remain unchanged.
2. Under the same approval, use_context takes the sink only from a dfg.to entry that exactly matches the current src/dst. Sources for READS_STATE/ENV_FLOW lack this field. WRITES_STATE, parameter entries and other cases may lack a match. Such cases receive 0 and are recorded in source_gaps without inferring context. The corresponding call/arith bits remain constrained by known use_context values.
3. call_ce3526a147bb49c0bb210e8a9c1349a6 — The five unk bits do not cover every source of uncertainty. Unknowns involving function summaries, return value handling, version intervals and similar fields receive 0, with reasons recorded per edge in unknown_fields. No dimensions are added and no other unk bits are repurposed. These 0 values cannot establish confirmed absence.
4. call_52397237416e41b3baa8612deb0ad2b4 — The first attempt failed when sorting int IDs of original nodes together with str environment IDs. Digest computation now uses arrays of fact rows that preserve types and order. The previous attributes directory, failure logs and earlier source code were retained. A new attributes_attempt2 directory was created after approval. No NPZ file was generated and no training occurred.
5. call_fa5c42293d4747daa5a6ad5932843d4d — The second attempt revealed 22 dependencies per task targeting i++ in a for-loop header. Frozen NodeSem classifies the raw update_expression as other, leaving the entire dfg group empty. Only in this case is var_kind taken from an exactly verified sealed L1 symbol, with provenance recorded. Disagreement with nonempty facts still causes failure. NodeSem, DFG, graphs and facts were unchanged. The attributes_attempt3 directory was created after approval. The 44 evidence records are in development/dfg_target_diagnosis.json.
6. MOD_APPLY obtains guards via the call to F and filters them by whether inner_anchor falls within M. Empty function bodies remain valid. A modifier that only acquires a lock and has no guard receives 0 and is considered known. GUARDS takes the union of all evidence, retaining 12 unknown targets per task.
7. Frozen loop_cond operands are empty, so bits 49–54 remain 0. The expression x=x+1 is recorded as assign. Other unlisted write operations retain 0. The 14 reserved env keys map only to the four categories in the table. The recursive_method_call field is zero throughout. Semantic CFG or type gaps are recorded using unk bits and sidecar files. No claim of complete program semantics is made.

## Verification and preservation of failures

- edge_tests_final — 238 passed, 4 warnings in 464.95s (0:07:44), exit 0.

- nodesem_tests — 1353 passed, 4 warnings in 28.66s, exit 0.

- dfg_tests — 2653 passed, 9 warnings in 192.39s (0:03:12), exit 0.

- attrs_target_complete — 34 passed, 4 warnings in 4.19s, exit 0.

Targeted tests cover the 74 dimensions, types supported by multiple pieces of evidence, loop and call paths, call return checks, independent modifier provenance, guard operands, unknowns, endpoint thresholds, quick renaming, invariance to label perturbation, rejection of incorrect sources/layouts/graphs/arrays, mixed-ID digests and provenance for empty dfg groups.
Development failure logs were also preserved. A selector incorrectly matched an entire function, a parameter entry lacked dfg.to, and a tuple call selector required the full prefix. The all-zero unknown test required a positive example to test inheritance. An earlier fixture for the new loop test omitted the raw update node. The test passed after addition of the actual node role. Running the diagnostic script directly by path failed to import a package, so execution switched to the -m entry point. These changes left the frozen analyzer intact and involved no repeat training or seed runs.
The final ep4_verify run rechecked frozen source files, historical artifacts, read-only 8H loading, DFG_code_refs, original graph fingerprints/nodes/edges, EP3 edge bytes, attribute row order and digests, the guard union, library and unknown bits, endpoint screening and recomputed statistics. The three documents retained their original byte prefixes and were committed after passing UTF-8 and Chinese text checks. The machine-readable receipt is artifacts/ep4_v1/verification.json.

## Files and commands used

Production code includes io.py, attrs.py, attr_sources.py, attr_batch.py and attr_stats.py, with minimal decoupling of build_f4/guard_edges. Tests and fixtures include tests/test_f4_generic.py, test_attrs.py, test_attr_store.py and ep4_attributes.sol. The recon/ep4_* files cover the baseline, read-only historical comparisons, logging, reporting and verification.
The production entry point is python -B -m scripts.edge_sem.attr_batch --out <new-directory>. The function write_attributes(task_id,out_dir) likewise performs joint screening across both tasks before returning the requested task manifest. All directories reject overwriting. The commands below include failed runs and diagnostics. Do not rerun them against the original paths and overwrite the evidence.

- attr_loader_boundary (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attr_store.py

- attributes_build (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes

- attributes_build_attempt2 (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes_attempt2

- attributes_build_attempt3 (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes_attempt3

- attrs_storage_identity_fix (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_target_complete (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_target_facts_fix (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_unit_complete (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_exact_selectors (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_final (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_initial (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_source_corrected (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- build_access_control_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task access_control_contract --out scripts/edge_sem/artifacts/f4_v1/access_control_contract

- build_access_control_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/f4_v1/access_control_node

- build_reentrancy_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task reentrancy_contract --out scripts/edge_sem/artifacts/f4_v1/reentrancy_contract

- build_reentrancy_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/f4_v1/reentrancy_node

- contract_scope (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.contract_scope

- dfg_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests

- diagnose_dfg_target (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B scripts/edge_sem/artifacts/ep4_v1/development/diagnose_dfg_target.py

- diagnose_dfg_target_module (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.diagnose_dfg_target

- diagnose_initial (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.diagnose_initial

- edge_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests

- edge_tests_final (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests

- generic_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_f4_generic.py scripts/edge_sem/tests/test_build_f4_guards.py scripts/edge_sem/tests/test_build_f4_calls.py

- nodesem_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests

- verify_access_control_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task access_control_contract

- verify_access_control_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task access_control_node

- verify_reentrancy_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task reentrancy_contract

- verify_reentrancy_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task reentrancy_node

## Next steps and stopping point

EP4 completed attribute preparation without establishing any improvement in detection. The EP5 full-scale renaming and reachability checks on real data, EP6 edge-aware layer, and planning and training from EP7 onward remain outstanding. Quick renaming tests on fixtures cannot substitute for EP5.
The D1 anonymized primary view, D2 P2 protocol and D3 freeze for seven categories still require confirmation before training. Neither original-name attribute computation nor historical fixtures confer authorization. Final experiments will use a separate batch on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to current local development. No server was deployed or training configuration changed in this stage. Artifacts remain in WSL without additional large caches on drive C. The shared procedure calls for a local commit and a stop at EP4 without an automatic push.


## 2026-11-11 EdgeSem EP5 completed — invariance, reachability and placebos (modified by Codex)

EP5 was completed without training or GPU use. Counts for bit 20 changed from 311 to 61 for reentrancy and from 322 to 68 for access control. The edge_keys and all other 73 columns remained strictly unchanged. The core expanded from 46 to 50 dimensions with the addition of the all-zero candidates 6/14/33/38. The 26 context dimensions remained unchanged. EP6–EP9 will read ep5_v1/attributes.

All 128 instances passed, including 54 actual renamings and 74 fallbacks to the original text. Fallbacks provide no evidence of nontrivial invariance. The user approved adaptations for state initializer callables and anchoring end_if with a unique neg_next/AST match. Frozen modules remained unchanged. The 49 loop-header context exceptions were retained. Statistics generation resumed in a new directory after a correction to use both digests from the historical store. All failure records, snapshots and approvals were preserved.

Among 21 cases, reentrancy node 8498 in modifier_reentrancy.sol and node 12 in reentrancy_bonus.sol each gained 2 evidence nodes within two hops. The other 19 cases were unchanged, and none of the 15 access control cases showed an increase. These path diagnostics provide no proof of improved detection. The two placebos preserve per-node canonical degrees and within-relation attribute multisets, respectively. All unchanged groups and vectors were disclosed.

The three CPU regression suites recorded 4274 passes. See EP5_REPORT.md, §108 of the training change log and ep5_v1/verification.json. Final experiments will run in a separate batch on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to the current local machine. Artifacts remain in WSL. Work stopped at EP5 with a local commit and no automatic push.

| Task | Forward attribute rows | Original bit 20=1 | Revised bit 20=1 | Loop-header exceptions |
| --- | --- | --- | --- | --- |
| Reentrancy nodes | 31372 | 311 | 61 | 24 |
| Access control nodes | 21830 | 322 | 68 | 25 |

| Task | File instances | Actual renamings passed | Original-text fallbacks passed |
| --- | --- | --- | --- |
| Reentrancy nodes | 71 | 30 | 41 |
| Access control nodes | 57 | 24 | 33 |

| Task | File / first 12 characters of source SHA | Graph node ID | G3R | G3R-T | G4R | Increase |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy nodes | etherbank.sol / 63d14a7dd1a1 | 15759 | 2 | 2 | 2 | 0 |
| Reentrancy nodes | modifier_reentrancy.sol / 5675bc25a679 | 8498 | 5 | 5 | 7 | 2 |
| Reentrancy nodes | reentrancy_bonus.sol / 628f60b16c87 | 12 | 3 | 3 | 5 | 2 |
| Reentrancy nodes | reentrancy_dao.sol / e507ae792671 | 8315 | 5 | 5 | 5 | 0 |
| Reentrancy nodes | spank_chain_payment.sol / 15724a9aecd2 | 12958 | 95 | 95 | 95 | 0 |
| Reentrancy nodes | spank_chain_payment.sol / 15724a9aecd2 | 12961 | 95 | 95 | 95 | 0 |
| Access control nodes | FibonacciBalance.sol / d54dc819f08b | 10581 | 4 | 4 | 4 | 0 |
| Access control nodes | FibonacciBalance.sol / d54dc819f08b | 10583 | 2 | 2 | 2 | 0 |
| Access control nodes | arbitrary_location_write_simple.sol / bbbdb5367463 | 11472 | 5 | 5 | 5 | 0 |
| Access control nodes | mapping_write.sol / a4c6ab0924fe | 12959 | 2 | 2 | 2 | 0 |
| Access control nodes | multiowned_vulnerable.sol / ee0df823e630 | 3174 | 3 | 3 | 3 | 0 |
| Access control nodes | proxy.sol / 3016dcfca805 | 8854 | 0 | 0 | 0 | 0 |
| Access control nodes | rubixi.sol / a4c33aa1b035 | 11356 | 2 | 2 | 2 | 0 |
| Access control nodes | rubixi.sol / a4c33aa1b035 | 11357 | 6 | 6 | 6 | 0 |
| Access control nodes | simple_suicide.sol / 07ab4f0b502c | 12756 | 1 | 1 | 1 | 0 |
| Access control nodes | simple_suicide.sol / 07ab4f0b502c | 12757 | 0 | 0 | 0 | 0 |
| Access control nodes | unprotected0.sol / 8cfc8702a1a0 | 10847 | 2 | 2 | 2 | 0 |
| Access control nodes | wallet_02_refund_nosub.sol / 3bf849eea5a2 | 11913 | 7 | 7 | 7 | 0 |
| Access control nodes | wallet_03_wrong_constructor.sol / 6f5e18f2dbfb | 7893 | 1 | 1 | 1 | 0 |
| Access control nodes | wallet_03_wrong_constructor.sol / 6f5e18f2dbfb | 7894 | 6 | 6 | 6 | 0 |
| Access control nodes | wallet_04_confused_sign.sol / 5ec3d85c76b1 | 9865 | 6 | 6 | 6 | 0 |

| Task | Profile | Nodes | Edges after reflection | Canonical relations | Relation names |
| --- | --- | --- | --- | --- | --- |
| Reentrancy nodes | G3R | 12223 | 47406 | 212 | 16 |
| Reentrancy nodes | G3R-T | 12223 | 47406 | 220 | 24 |
| Reentrancy nodes | G4R | 12223 | 62744 | 274 | 30 |
| Reentrancy nodes | G4R-P | 12223 | 62744 | 274 | 30 |
| Access control nodes | G3R | 7892 | 33138 | 225 | 16 |
| Access control nodes | G3R-T | 7892 | 33138 | 234 | 24 |
| Access control nodes | G4R | 7892 | 43660 | 292 | 30 |
| Access control nodes | G4R-P | 7892 | 43660 | 292 | 30 |

| Task | E1 edges | Edges changed in the final graph | Groups with no rewiring / total | Rows with actual attribute changes / total |
| --- | --- | --- | --- | --- |
| Reentrancy nodes | 7669 | 5805 | 195/487 | 25679/31372 |
| Access control nodes | 5261 | 3444 | 184/393 | 16309/21830 |

| Suite | Passed | Seconds | Receipt |
| --- | --- | --- | --- |
| EdgeSem | 268 | 499.83 | edge_tests.json |
| NodeSem | 1353 | 26.07 | nodesem_tests.json |
| DFG v2 | 2653 | 163.51 | dfg_tests.json |

Implementation decisions included an exception for self-dependencies of the same node within a loop, retention of bit 59 for the outermost loop header, exact AST-based translation of initialization callables, use of a unique neg_next anchor as the only permitted resolution for an ambiguous end_if, and use of the store's dual digests for historical graphs. The ep5_v1 records document each approval, initial failure and new attempt. The report gives full explanations and commands.

Files include attrs.py, attr_sources.py and placebo.py, the recon/ modules ep5_common, ep5_run, ep5_delta, ep5_loop_context, ep5_anon, ep5_anon_run, ep5_projection_diagnostic, ep5_topology, ep5_verify and ep5_report, and the tests test_attrs.py, test_ep5_anon.py, test_ep5_topology.py and test_placebo.py. See the report and topology_attempt2/<task>/graph_statistics.json for statistics by relation and mean in-degree by type.


### EP5 final acceptance correction and approval to resume (2026-11-11, Codex)

The automated approval service timed out twice while the report was being written. Short WSL commands approved through the normal process and operations to write, read back and delete temporary files succeeded. Writing resumed successfully in smaller segments. Approval, sandbox and proxy settings remained unchanged. There is no evidence identifying the server-side root cause or establishing that the approval service itself was repaired.

The first final acceptance check stopped because the row order used for the per-file numerical digests differed. The original gate used file-subgraph traversal order, whereas the verifier incorrectly used the order obtained by filtering the full graph. Read-only checks found order differences in 80/128 files. Once the original generation order was restored, all 128/128 sealed digests matched, with edge identities and vectors unchanged. The 3 new targeted regression tests passed, covering order differences, altered or missing vectors, and empty files. The record of 4274 passes across the original three regression suites was retained.

The user approved retention of the first acceptance receipt, the previous verifier and the diagnostics, and continuation of final acceptance and the local commit under the verify_attempt2 receipt. See ep5_v1/verification_resume1.json for approval and execution/verify_attempt2.json and verification.json for the final results. No attributes were recomputed, the anonymization gate was not rerun, and no training took place. EP5_REPORT.md and the initial summary retain their original bytes. This addendum documents the subsequent acceptance correction.


## EP6 complete — prerequisite corrections for r14 and edge-aware HGT (2026-11-11)

Verification covered f4_v2 for all four tasks, new attributes for both node tasks and invariance under renaming. G4R-A / G4R-Api / G4R-AC / G3R-TA were integrated. Under user approval call_1c4fc0064fb94266be56b656e6399928, the frozen sink was invoked using the sealed symbols to complete the parameter entries, with strict comparisons against existing records. The original graphs, previous artifacts and frozen implementation were preserved. See scripts/edge_sem/EP6_REPORT.md.

The F4 edge sets remained unchanged for all four tasks. Binding succeeded for 1 fallback modifier in the access control contract task, but the frozen projection returned not_in_graph, so no edge was added. Attribute completion covered 1,727 reentrancy edges and 2,941 access control edges. Only the designated columns changed from 0→1. All other bits were identical. Checks passed for 54 files with actual renaming. The 74 fallback cases served only as original-text controls. The core/context widths remain 50/26 bits.

On the actual reentrancy fold 0 CPU run, the implementation added 92,784 parameters. The maximum difference at zero initialization was 0. The forward pass took 1.43 seconds and the backward pass 2.28 seconds. Shared parameters were bitwise identical, optimizer_steps=0, and no GPU was used. The final 4,300 tests passed (EdgeSem 294, NodeSem 1353, DFG 2653). The archive SHA failure was preserved, and targeted checks followed the correction to read-only snapshot verification. No formal training took place, and no conclusion was drawn about detection gains.

The final experiments will run on a server with sufficient GPU memory. Current constraints apply only to the local machine. EP7 requires a separate plan and authorization. This stage uses a local commit without automatic push.


## 2026-11-11 — EdgeSem EP7 implementation and sealing before training

G4R-P, the P2 executor and CPU acceptance checks before training are complete. See scripts/edge_sem/EP7_REPORT.md for the report and scripts/edge_sem/EP7_README.md for commands. GPU execution has yet to begin, with probes at 0/8, the norm pilot at 0/1 and formal G3R fits at 0/20. D1–D3 and authorization for this training stage await confirmation. Commit registration.json first. The plan retains execution_authorized=false. Following approval, create separate decisions and execution authorization records, leaving the previous seal unchanged.

The user approved two integration adjustments in call_fa9553b4bee0410b8b1dfa2fcc7c490b. Because the frozen trainer provides no interface for replacing verification, EdgeSem may use a minimally adapted copy recording the source SHA, changing only verification and audit imports. The norm pilot has a separate train_only mode that prohibits validation/test scoring and best checkpoint selection. The ASTs of the formal _fit/fit functions match the originals. Across three CPU epochs on a small graph, parameters, losses, predictions, Adam state and OneCycle state were bitwise identical. Frozen source code, graphs, labels, folds and historical artifacts remained unchanged.

All 4318 tests in three regression suites passed (EdgeSem 312, NodeSem 1353, DFG 2653). For both tasks, G4R-P preserves per-node degrees by canonical relation and has initializations bitwise identical to G4R. Edge changes totaled 5834/7669 and 3487/5261. The 26 zero-step initializations were sealed and reloaded, occupying approximately 524.6 MiB. Local weights are excluded from ordinary Git uploads. Verification covered 750 frozen source files and 1134 historical artifacts. The 8H entry point still passed, and historical document prefixes remained unchanged.

The new G3R anchor initialization differs from the paired 8H initialization, as intended in the original design. Future comparisons with 8H are descriptive only. The entire difference cannot be attributed to the removal of early stopping in P2. The only effective configuration change in P2 is patience 7→51. Training runs for all 50 epochs, and best is selected by strictly minimizing inner_val loss. D1 proposes N-anon-s as the primary view and does not carry forward authorization for NodeSem's original-name primary view. D2 covers P2 and the new G3R baseline. D3 specifies freezing after EP9 for reuse across seven categories.

The final experiments will run on a server with sufficient GPU memory. Current constraints arise solely from the local RTX3050 with 4 GiB. If authorized, run 8 single-epoch GPU memory probes, 1 training-only norm pilot of 50 epochs and 20 formal G3R fits in sequence. Stop on resource, numerical or input errors without automatic retries or automatic progression to EP8/9. Only a local commit is planned. No push instruction was received.


## 2026-11-11 — EP7 switches to the original-name primary view and receives authorization for sequential training

In call_f3878be032dc4782ae2d23b4a5711b9b, the user selected “Adjust the primary view first, then seal the execution plan” and authorized 8 GPU probes → 1 norm pilot of 50 epochs → 20 formal G3R fits. In line with the earlier explicit requirement for an original-name primary view, D1 was changed to original S0. The D2 proposal for P2 and the D3 freezing rule for EP9 were retained. The anonymized interface remains available, but this stage excludes execution of the anonymized plan. See ep7_original_v1/user_decision.json for the original response and interpretation.

A new directory, scripts/edge_sem/artifacts/ep7_original_v1, was created. The ep7_v1 directory and prior registration, plan, seal and initializations remain unchanged. Original-name features were retrieved from the sealed 8H source_preparation index using the frozen assemble routine. The two tasks contain 12036/7710 rows, respectively, of which 11224/7436 have vectors that differ from the anonymized view. Graphs, nodes, labels, splits, edge attributes, configurations and seeds remained unchanged. All 26 original-name preparation checks established bitwise identity between the newly constructed parameters and the previous zero-step initializations. The 26 prior initializations were reused directly without creating additional weight files.

The previous 4318 regression test results were retained. All 26 targeted tests passed in this stage. After sealing, actual CPU assembly and binding succeeded for G3R and G4R-A. Read-only checks passed for the 3 previous anonymized plans. All 299 prior EP7 files, 750 frozen source files and 1134 earlier artifacts remained unchanged. The new runtime contains 382 entries (28 EdgeSem + 354 frozen). After committing the new P2 registration, write separate decisions and execution authorization records before starting execution. The existing authorization for sequential training in this stage remains sufficient.

See scripts/edge_sem/EP7_ORIGINAL_REPORT.md. Comparisons with 8H involve simultaneous differences in view, initialization and stopping rules, limiting interpretation to description without single-factor attribution. The final experiments will run on a server with sufficient GPU memory. Current constraints apply only to the local machine. No automatic authorization was granted for EP8/9 or a GitHub push.


## EP7 execution with the original-name primary view complete (2026-11-11)

All 8/8 GPU memory probes, 1/1 G4R-A norm pilot of 50 epochs and 20/20 formal G3R fits passed acceptance. Each formal fit ran for 50 epochs, totaling 1000 epochs with no training failures or retries. Original-name S0 served as the primary view, with the anonymized interface held in reserve. The ten-fold mean BF1 ± sample SD for best was 99.729±0.206% for reentrancy and 99.203±1.080% for access control. The corresponding last values were 99.788±0.171% and 99.568±0.269%. The primary results continue to use best.

The report is in scripts/edge_sem/EP7_ORIGINAL_REPORT.md. Per-fold and OOF results are in scripts/edge_sem/artifacts/ep7_original_v1/results/. Resource, independent recomputation and integrity receipts are in completion_attempt2/ for the same batch. These results establish the new G3R baseline required for subsequent edge augmentation. Classification gains from edge augmentation remain unproven. Differences from 8H reflect simultaneous changes in original-name versus anonymized inputs, initialization and stopping rules and are descriptive only. The final experiments will run on a server with sufficient GPU memory. Local constraints apply only to local trials. Neither EP8 nor EP9 was started, and no push to GitHub occurred.

Detailed implementation record

- The training commit was 6f634746ca655d6ba7e2a6d31a503e4d466faea9. The original-name selection and the user's original response are in user_decision.json/view_revision.json. The previous anonymized plan and seal were unchanged.
- Execution proceeded from 8 probes to the norm pilot, then reentrancy folds 0–9 and access control folds 0–9. Each job ran in a separate process with serial GPU execution. The 26 prepared initializations were reused by SHA without copying weights.
- P2 uses patience=51 and runs for 50 epochs without early stopping. Other optimizer, OneCycle and supervision settings remain unchanged. The strict minimum inner_val loss determined best. Higher last scores did not alter the selection.
- The norm pilot did not read validation or test scores. After the first update, the encoder gradient had L1=0.000921278304304. The final u norms for the two layers were 0.032152813/0.846325636. All U families exceeded 1e-3.
- Peak reserved memory reached 1696 MiB for the single-epoch probes and 1820 MiB for the norm pilot. The minimum device-wide free memory of 52 MiB was recorded as memory_tight under local_dev_v1. There was no OOM, configuration reduction, CPU fallback or termination of other programs.
- Relative to historical 8H, differences in the best means were +0.604845 percentage points for reentrancy and +0.849090 percentage points for access control. Counts of folds with improved/unchanged/lower scores were 10/0/0 and 3/3/4, respectively. These comparisons provide no single-factor causal evidence.
- The original executor accepted 20/20 runs. Supplementary independent verification covered 503 files (40 checkpoints). Per-fold and OOF recomputations agreed. The 299 historical EP7 files, 750 source files and 1134 previous artifacts remained unchanged.
- The report addendum script initially recorded the formal status as success, whereas the actual value was complete. The failure and previous source code were retained in completion/. Checks in completion_attempt2/ passed with the actual interface. The formal verifier was unchanged, and no retraining occurred.
- Results of the existing 4318 regression tests and 26 targeted tests for the original-name revision were retained without rerunning them. New work comprised independent recomputation of results, archive verification and UTF-8/CJK checks on the documentation.
- The training command was `python -u -B -m scripts.edge_sem.recon.ep7_run --root scripts/edge_sem/artifacts/ep7_original_v1`. Historical verification on CPU used `python -B -m scripts.edge_sem.recon.ep7_original frozen`.


## 2026-11-11 — EP8 registration and resumption of CPU preparation (formal fitting still incomplete)

Under PROMPTS r16, the original-name batch comprises 60 new fits plus reuse of EP7 original-name G3R results from 20 runs. The anonymized sensitivity analysis comprises 80 new fits. The primary batch runs first, and the anonymized batch is excluded from Holm correction. Only analysis_ea.py and recon/ep8_run.py were added. Integration changes to execution/feature_views/protocol_p2/runtime support role registration. The ASTs of existing numerical training functions and the frozen directories remain unchanged.

The user selections and registration of both views were written to ep8_v1. Read-only checks passed for the checkpoints, predictions and metrics of the 20 EP7 baseline runs. The full CPU regression suites passed 340+1353+2653 tests. The sparse diagnostics interface correction passed 35 targeted tests, and preparation optimizations passed 37 targeted tests. The first reentrancy G3R-T case demonstrated bitwise agreement between fast and full assembly.

Approved decisions included call_068df1e5a5b44c43930a9e7fb1018a34, explicitly separating the primary and sensitivity batches, and call_545e729cd68640a39272d166dc807d0e, allowing installation of sealed anonymized tokens only during preparation after equivalence with the full build has been demonstrated for each task/profile. Under the latter decision, the 16 complete records and initializations from the previous preparation were retained, the project's own CPU process was stopped, and preparation resumed in a new preparation_attempt2. Formal training still uses full assembly in separate processes. The new index is referenced through a separate preparation_index.json/seal, preserving the old directories and source code.

Development discrepancy. Attribute diagnostics list exceptions sparsely. The first analysis check incorrectly assumed exhaustive coverage. The previous script and failure were retained. The revised check accepts valid subsets and rejects extraneous or duplicate entries. The second read-only check passed with no changes to existing attributes. Rule-based predictions are distinct from vulnerability labels. L-audit remains a frozen diagnostic label.

The current recovery process is recorded in preparation_attempt2_process.json. Its command is python -B -m scripts.edge_sem.recon.ep8_run prepare --root scripts/edge_sem/artifacts/ep8_v1 --preparation-name preparation_attempt2. Do not run it again. The remaining sequence is full preparation acceptance → sealing of both plans → authorization after the registration commit → 60 original-name runs → 80 anonymized runs → verification of 160 results and the EP8 report. Stop on any failure without automatic retries. This entry makes no claim that training is complete.

The final experiments will run on a server with sufficient GPU memory. The local RTX3050 with 4GiB is for pilot work only. Do not start EP9, add seeds or classes, or initiate contract-level tasks. The prefixes of all three historical documents have been preserved. No push has occurred yet.


EP8 recovery addendum. The same recon entry point now provides a background finish-preparation step that waits for the approved CPU preparation to finish. Sealing and creation of a separate execution authorization under this round’s instruction to “implement EP8 and resume the interrupted task” require all six sets of bitwise equivalence proofs, 80 unique sets of step-zero initial values, three regression suites, 39 final targeted checks, and frozen-file verification to pass. The registration commit precedes authorization. This step directly invokes the existing seal/authorize/run operations and executor, introducing no separate training path. Negative tests for failure and duplicate launches passed. GPU fitting cannot begin until all initial values and preparation records are complete. This entry documents the order of execution only. Results are still pending.


## EP8 GitHub synchronization snapshot (2026-11-12 06:01 UTC)

Preparation of initial values and CPU acceptance checks are complete for 140 jobs. Fast and full assembly produced bitwise identical results for 6 actual task/profile combinations. The two sealed plans cover 60 runs in the original-name primary batch and 80 in the anonymized sensitivity batch, respectively. The original-name primary batch is running in the background. This fixed snapshot includes 11 completed formal fits and 0 fits from the anonymized batch. These counts describe only the state at the time of the snapshot. EP8 remains in progress, and the final report has yet to be generated.

The synchronization covers the committed EP8 implementation, tests, and documentation, as well as the preparation index, initial-value identity digests, separate plans and seals, execution authorization, and complete text receipts, predictions, metrics, and resource records for the 11 runs above. Checks covered each receipt and seal, task assignment, and SHA digest for every artifact bound to a receipt, including weights retained only locally. No retraining or changes to runtime code occurred. The snapshot excludes incomplete attempts, active logs, and locks. The pt weights and initial tensors remain local and are excluded from uploads. See scripts/edge_sem/artifacts/ep8_v1/github_sync_20261112T060127Z.json for details.

The background process continues in the prescribed order, with acceptance of the 60 original-name runs preceding the 80 anonymized runs. It stops on failure without automatic retries. The final experiments will run on a server with sufficient GPU memory. The current resource constraints are local to this machine. This synchronization left the model, training settings, and batch identities unchanged.


## EP8 E-A completion and acceptance (2026-11-13 UTC)

Training and aggregation are complete for 60/60 runs in the original-name primary batch and 80/80 runs in the N-anon-s sensitivity batch. Read-only reuse of 20 original-name G3R results from EP7 brings the total to 160 formal results. The complete records for both batches, pipeline_complete, and followup_complete all show passed=true. The background process has exited. The final report was generated on 2026-11-12 at 20:27 UTC. This section supersedes the earlier point-in-time status of “training in progress” while preserving the historical record.

The results use node-level L-audit, 10 folds with seed1, and all 50 epochs of P2, with best as the primary endpoint and last as a secondary endpoint. They constitute neither a contract-level evaluation nor a replication using the paper’s protocol. For original names, the G4R−G3R-T differences in best BF1 were +0.0188pp for reentrancy and +0.3986pp for access control. The corresponding anonymized differences were +0.3083pp and +0.1328pp. Both mean differences for reentrancy H1 were positive, but the unadjusted H1 result for original names was p=0.1996767915 and the descriptive result for anonymized names was p=0.16015625. Neither supports a claim of statistical significance for H1. Holm adjustment awaits H2 from EP9. The anonymized analysis is excluded from the testing family. For access control, some advantages disappeared at last. For anonymized nonSolidiFI reentrancy, G4R achieved a pooled best BF1=63.1579, below 72.7273 for G3R and 75.0000 for G4R-P. High overall scores do not establish that performance on difficult samples or generalization is satisfactory.

Deliverables include scripts/edge_sem/EP8_REPORT.md and the JSON/CSV tables in ep8_v1/results/ covering per-fold results, means, paired comparisons, folds with zero differences, changes in errors, pooled confusion matrices, SolidiFI stratification and Wilson intervals for P/R, the lexical rule and two edge rules without learning, per-node results for non-SolidiFI samples, persistent cases, and resource use, together with the sealed summary. A new final review record preserves the completion sequence for this round and the report SHA. Verification covered 160 receipts and seals, the summary tables, and the SHA digests of the analysis and scoring source code. The CPU invocation of ep8_run frozen succeeded. Frozen source code, historical artifacts, previous _code_refs, and document prefixes remain intact. Evidence has been retained for the earlier 340 EdgeSem, 1353 NodeSem, and 2653 DFG regression tests and 39 final targeted tests. This closing step only appended documentation and acceptance records. It left training code unchanged and repeated no fits.

All historical attempts and approved adjustments are preserved. Work stops at EP8 without automatically starting EP9. The selection of views for EP9 awaits user confirmation. The final seven-class experiments will use a separate batch on a server with sufficient GPU memory. The current resource constraints apply only to the local machine. The weights remain local. The completion report and closing records have been committed locally, with no new push to GitHub yet.


## EP8 final synchronization and correction of r17 records (2026-11-13 UTC)

The remote PROMPTS r17 review update has been merged. As required, github_sync_20261112T060127Z.correction.json was added after individually verifying and correcting the profile identities in the 11 early synchronization index entries. The original profile field held the base DFG profile job.profile, whereas the actual EdgeSem profile is job.edge_profile. The original snapshot remains byte-for-byte unchanged. The formal receipts and analysis had used the correct edge_profile from the outset, so training and results are unaffected. The final synchronization manifest explicitly records both edge_profile and base_profile throughout.

This synchronization adds the complete textual results of the 129 previously unsynchronized runs, completing coverage of all 60 original-name and 80 anonymized training runs. SHA verification passed for 2800 text artifacts bound to receipts. The final manifest at ep8_v1/github_sync_final_20261113T010949Z.json includes the remaining predictions, best/last metrics, audits, history, resource records, and the correction above. Weights, step-zero tensors, locks, and empty process logs remain local. No training was launched, and the existing plans and seals are unchanged. Only records were updated, so the training regression tests were not repeated.


## EP9 launch of the E-B original-name primary batch and anonymized sensitivity batch

Work began on 2026-11-13 UTC under the user’s instruction to “complete EP9” and PROMPTS r18. The initial HEAD was 65034b16f6c2013d56b9431ba74bb21dfc0817b2. Fast-forward synchronization confirmed that edge-sem was up to date. The user’s registered choice was “Original + anonymized (Recommended)”. The original-name view provides the sole primary endpoint. The anonymized view serves as a preregistered descriptive sensitivity analysis. Across the two node-level tasks and G4R-A/G4R-Api/G3R-TA, each view requires 60 new fits. Existing G3R/G3R-T/G4R results are reused under their respective original plans, with no supplementary training.

The new analysis_eb.py and recon/ep9_run.py reuse helper functions from analysis_ea/ep8_run without changing those files. Extensions to the existing execution/feature_views/protocol_p2/runtime modules cover only E-B identity, the 60+60 matrix, and source-code sealing. The ASTs of the numerical training functions match the originals. H2 uses the larger p-value from two comparisons of best BF1 for original-name reentrancy nodes. Together with H1 sealed in EP8, it forms a two-hypothesis Holm family. The unadjusted H1 result of p=0.19967679150643913 is already nonsignificant and will remain unchanged. The descriptive mechanism analysis reads the best weights for each fit and summarizes biases on incoming edges of outer_test target nodes by relation family, head, and label. It makes no significance claims based on an assumption of independent nodes.

At the time of this entry, 120 previous baseline results had passed read-only acceptance checks. For reentrancy fold0, the initial logits for A/G4R and TA/G3R-T were bitwise identical in both views, with a maximum difference of 0. The first 59 targeted tests passed. The remaining CPU preparation and full EdgeSem/NodeSem/DFG regression suites are running. Formal fitting has yet to start. EP9 has not been declared complete, and no final frozen schema has been created. Each failure triggers a stop while preserving the state at failure, with no automatic retries or reductions in configuration.

All three records are append-only. Fingerprints of the earlier code, artifacts, and document prefixes are stored in scripts/edge_sem/artifacts/ep9_v1/before.json. Writing files in chunks or via base64-encoded standard input resolved the Windows command-length limit without changing the experiment. The original source code of the running preparation functions was saved before completion of the CLI. Acceptance checks compare the ASTs along the preparation call path. New weights and checkpoints remain local and outside Git.

Run python -B -m scripts.edge_sem.recon.ep9_run register / prepare / tests, followed by accept → seal → local registration commit → authorize → run. A separate record of the user’s authorization binds the instruction to “complete EP9” to the 120 jobs in this round and their serial execution order. Earlier authorizations do not apply to this batch. The final seven-class experiments will use a separate batch on a server with sufficient GPU memory. The current GPU memory constraint is local to this machine. This round will not automatically proceed to the server stage.


## EP9 addendum on approved lossless compression for delivery (2026-11-12)

The user explicitly selected “Approve compressed delivery while preserving all content (recommended)” (call_f85c9465a8e84af5809fb817c3ae9a67). Binding edge attributes increases each job’s JSON file to approximately 4–7MB, and aggregate plans and preparation indices can reach hundreds of MB. The change applies only to Git delivery. JSON files of at least 1MiB are compressed deterministically with gzip (level 6, mtime=0, no embedded filename). For each file, verification after decompression checks the original SHA256 and byte count. The compressed file’s SHA, original path, and restoration command are recorded. Local originals, plans and seals, initial values, and training computations remain unchanged.

The restoration command is python -B -m scripts.edge_sem.recon.ep9_run restore-delivery --manifest <github_delivery/manifest_*.json>. It restores only missing JSON files. Identical existing files undergo verification only. The command refuses to overwrite files with differing content and rejects out-of-bounds paths and symbolic links. Delivery excludes weights, NPZ, and NPY files. Because the repository ignores extensions including JSON, git add -f applies only to the listed delivery paths. Files are never forcibly added across the entire repository. Live monitoring logs remain local. Individual job records, regression logs, and audit records continue to follow the original retention rules.

To incorporate this approved change, only the old scheduler process, which was still waiting for CPU preparation, was terminated. Its process records and source code were retained. Initial-value preparation continued uninterrupted, and no formal fit was executed or repeated. See ep9_v1/delivery_revision1/ for the new scheduler and its provenance. It continues to await full CPU acceptance before committing the registration and proceeding in the authorized order.

Before the delivery revision, the full CPU regression suites recorded 368 EdgeSem, 1353 NodeSem, and 2653 DFG passes, totaling 4374. After the revision, 36 targeted tests of EP9 initial values, statistics, and delivery passed. The three full regression suites for the revised version are running separately in cpu_tests_delivery1/ to preserve the first-round records. AST comparisons confirmed that the preparation functions and the initialization and baseline verification algorithms they invoke remain unchanged. Verification of all frozen source files continues to use their original SHA digests.

This entry documents integration in progress. It does not establish completion of the 120 formal training runs. The final seven-class experiments will use a separate batch on a server with sufficient GPU memory. The current GPU memory constraint applies only to the local machine. This round will neither launch server experiments automatically nor push to GitHub.


## Diagnosis and correction of the EP9 delivery interruption (2026-11-13)

CPU preparation is complete for 120 jobs. All 8 checks of actual fold0 step-zero logits and 6 cross-view comparisons of full and fast assembly passed bitwise verification. For the current runtime version, 381 EdgeSem, 1353 NodeSem, and 2653 DFG regression tests passed, totaling 4387. Both plans and their seals have been generated, each covering 60 jobs.

Before training, git diff --cached --check in the new delivery entry point blocked the local registration commit because 10 archived text files had trailing blank lines. These comprised 9 sealed source snapshots and 1 implementation draft from this round. The delivery check had incorrectly treated archives requiring verbatim preservation as newly written source code. This was a delivery configuration error. At that point, no registration commit had been made, no execution authorization had been generated, and no formal fit had started (0/120). This event conveys no training result.

The sole correction added artifacts/ep9_v1/.gitattributes for this batch, setting whitespace=-blank-at-eof for the 10 explicitly listed files. All 9 sealed snapshots matched the referenced SHA digests, original source files, and staged content exactly. The implementation draft also matched a complete section of the current implementation. Every archived byte remains unchanged. All other files remain subject to the full Git whitespace checks. In an independent temporary repository, 3 checks passed. Trailing blank lines in ordinary source files and trailing spaces on archive lines were still rejected, while the specifically listed archives could be committed with trailing blank lines. The current staged content has passed verification.

The model, trainer, runtime version, initial values, plans and seals, and numerical rules remain unchanged. The earlier full regression results still apply to the current runtime version. Initial values were not regenerated, and training was not repeated. The original failure receipt and logs remain in delivery_revision1. See delivery_revision2 for evidence of the correction and checks of readiness to resume. Under PROMPTS.md §4.1, “stop on failure, preserve the state at failure, and do not retry automatically,” formal training remains halted at the time of this entry, pending user confirmation to resume from the existing plans. The arrangement to use a server with sufficient GPU memory for the final experiments remains in place. There is no automatic transition to the server stage or push to GitHub.


## Explicit authorization to resume EP9 (2026-11-13)

In call_fe100bc6a54f421ca3bcc890d744e8b9, the user explicitly selected “Preserve the existing state and resume the original plan (recommended).” The prior delivery failure, plans, initial states, and all existing CPU acceptance records were preserved. See ep9_v1/delivery_revision2/resume1/authorization.json for the resumption record. The registration and corrections were committed locally as 0aa2327564a444ebd7c185642a175315b68b1145.

The original authorize entry point in recon/ep9_run.py generated separate execution authorizations for the original-name and anonymized batches of 60 jobs each, binding this confirmation to the original registration commit. A separate background run process was then launched (see pipeline_process.json in the same directory). Once all 60 original-name runs pass acceptance, the 60 anonymized runs will proceed, followed by paired statistical analysis, mechanism descriptions, reporting, and version freezing. This entry records the resumption of scheduling only. Training remains incomplete. The runtime revision SHA remains a90a8ea587964eff8a6682217cfc31d638405693692059491449107e3d84ef19. Initial state preparation was not repeated, and model/training parameters were unchanged. Any new failure still halts execution without automatic retry.

Commands executed
python -B -m scripts.edge_sem.recon.ep9_run authorize --commit 0aa2327564a444ebd7c185642a175315b68b1145 --request scripts/edge_sem/artifacts/ep9_v1/delivery_revision2/resume1/authorization.json
python -B -m scripts.edge_sem.recon.ep9_run run

The pre-execution GPU check identified an RTX3050 Laptop with 4096 MiB total and 3480 MiB free. The formal worker still performs its own resource sampling and eligibility checks. The final experiments across seven categories will use a separate batch on a server with sufficient GPU memory. The current limitation is local, and the server phase will not start automatically.



## EP9 — GPU memory sampling failure correction and resumption registration (2026-11-13)

The user explicitly requested, “Is the current training part of EP9? If it is not, stop. If it is, fix the failure and complete EP9.” Verification confirmed that the current experiment was EP9 / E-B, with 60 original-name runs followed by 60 anonymized runs. The correction and resumption proceeded under this authorization without switching experiments. Before resumption, 4 formal success receipts existed. The 5th job, original-name reentrancy_node / fold1 / G4R-Api, completed 14 epochs before stopping at the GPU memory monitoring check preceding the next epoch.

The only established cause was that the monitor failed to obtain a valid reading at that point. The preceding 170 successful samples had a minimum of 185 MiB and a final value of 191 MiB. The previous sampler stored underlying errors only in process memory. The failure file omitted that list, so a timeout cannot be confirmed. There is also no evidence of OOM. Slower queries support the hypothesis of a possible timeout, but the root cause remains unconfirmed.

The correction was confined to EdgeSem execution.py, runtime.py, and recon/ep9_run.py. Frozen DFG / NodeSem / original author code remained unchanged. Only TimeoutExpired / CalledProcessError from nvidia-smi queries permit up to 3 attempts, retaining the original 5-second query timeout with intervals of 0.5/1 second. Error types, original exceptions, stderr, and recovery events are written to disk immediately. Format or GPU identity errors and log write errors are never retried. Persistent query failures halt execution. Logs are sealed only after the monitoring thread exits to prevent background writes to sealed files. Training errors, OOM, nonfinite values, and input errors still halt execution without automatically rerunning the fit.

Previous plans/seals, initial states, and failure artifacts remain unchanged. Separate recovery records are in scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1. An explicit runtime revision binds both original plans, permits changes only to the 3 source files listed above, and binds the three regression suites and previous success receipts. The 4 successful results are reused after verification. Only the failed 5th job receives a new attempt_002, rerunning 50 epochs from the same sealed step-zero initial state without resuming from an intermediate best.pt. The remaining jobs retain their original order. All 60 original-name runs must pass before the 60 anonymized runs start, followed by analysis, two reports, and version freezing. This round provided no authorization to start other phases automatically or push to GitHub.

The 80 targeted CPU tests passed. The three full regression suites and recovery sealing are still in progress. See recovery_sampling_v1/cpu_tests, runtime_revision.json, and the pipeline records for the final status. This section makes no claim that all 120 training runs are complete. The final experiments across seven categories will still use a separate batch on a server with sufficient GPU memory. Current GPU memory constraints are local.


## EP9 — Monitoring correction accepted and original batch resumed (2026-11-13)

The full regression run in recovery_sampling_v1 was preserved as a failure record. There were 409 passes and a single failure. An earlier EP8 test required even the monitoring wrapper to remain entirely unchanged. The test scope was updated to accommodate the monitoring correction authorized in this round, while retaining strict comparisons of the training block, model construction, and all prior result checks. The 31 relevant targeted checks then passed. Automatic approval initially misclassified the second CPU acceptance directory as requiring separate authorization. Approval was granted after the user’s exact instructions for this round and read-only evidence were supplied. The approval process was not bypassed.

The final recovery used recovery_sampling_v2. Full CPU regression results were {"scripts/edge_sem/tests": 411, "scripts/node_sem/tests": 1353, "scripts/DFG/dfg_v2/tests": 2653}. The receipts, weights, predictions, and metrics from 4 successful fits were rechecked and reused. Verification passed for frozen source files, prior artifacts, and document prefixes. A separate runtime_revision.json / seal binds the new monitoring implementation to the original 120 jobs. Only the failed 5th job was registered for attempt_002, rerunning from the same step-zero initial state. After the local commit, execution proceeds in the order of 60 original-name runs → 60 anonymized runs. Successful jobs are not rerun. The model, initial states, graphs, labels, folds, and P2 training rules remain unchanged. This is a resumption record. See ep9_v1/pipeline_complete.json, EP9_REPORT.md, and EDGESEM_REPORT.md for evidence of full completion.

The command executed was python -B -m scripts.edge_sem.recon.ep9_run tests --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2. Both seal-recovery and run used the same --recovery argument. Final experiments will still use a separate batch on a server with sufficient GPU memory. This round covers only local EP9.


After EP9 recovery sealing, local delivery checks stopped because of pre-existing trailing blank lines in 3 frozen source copies and pre-existing trailing spaces in the first failed pytest log. GPU execution had not yet restarted. SHA checks confirmed that the archives were identical to the originals. The corresponding whitespace exceptions were registered in ep9_v1/.gitattributes only for these 4 exact archive paths, preserving all original bytes and failure records. Acceptance of the runtime source, plan/seal, step-zero initial states, 4417 regression tests, and 4 successful results remained unchanged. The same approved recovery_sampling_v2 continued without adding training jobs.


Background EP9 recovery has entered training (local correction commit 9ccdc5f2). recovery_sampling_v2/training_process.json records the current supervisor process. The earlier followup_failure.json records only a resolved historical error in Git archive whitespace checks. Original-name reentrancy_node/fold1/G4R-Api attempt_002 has completed at least 1 epoch. An observed nvidia-smi query raised TimeoutExpired after 5 seconds. The 2nd query succeeded, matching a new live reading, and training continued. See live_recovery_check.json for evidence. The specific underlying cause of the prior failure remains indeterminable from historical records. This timeout does not establish it retrospectively. Formal results still stand at 4/120, with the remainder running in the background in the original order. EP9 remains incomplete.


The EP9 monitoring correction has passed end-to-end verification on an actual job. Original-name reentrancy node fold1/G4R-Api attempt_002 completed all 50 epochs and passed full receipt acceptance. Reloaded best/last outputs were bitwise identical on both inner_val/outer_test. This fit recorded 1 query timeout followed by successful recovery, with no terminal sampling errors. The controller automatically launched the 6th run, reentrancy_node/fold1/G3R-TA. Formal completion now stands at 5/120. EP9 continues in the background. See recovery_sampling_v2/recovered_fit_acceptance.json for evidence. This interim recovery acceptance does not establish completion of the full EP9 batch.


## 2026-11-14 EP9 GPU memory sampling and loading efficiency recovery (v3)
The user authorized the following work. “Fix the problem and optimize training time as well. Prevent further interruptions during training.” Of the formal results, 39/120 were complete. The 40th job, access_control_node/fold_3/G4R-A, stopped after 6 epochs because nvidia-smi timed out on 3 consecutive queries of 5 seconds each. The last valid reading showed 694 MiB free, with no recorded OOM. The failure and previous receipts were preserved in full.
The new execution revision uses 10-second background queries. TimeoutExpired/CalledProcessError are recorded only as explicit monitoring gaps. Intra-epoch checks neither invoke nor await external queries. Contextual readings are never presented as new observations during training. Monitoring results disclose gaps, coverage counts, and the sampling interval. Device identity errors, record write failures, input errors, nonfinite values, and actual CUDA errors still raise errors. The matrix of 60 original-name → 60 anonymized runs totaling 120 jobs, the original initial states, and the P2 training core remain unchanged.
Within each plan load, shared files undergo SHA verification on first use, followed by inode/size/mtime/ctime checks on reuse and at the end. The frozen historical loader is verified at both ends. Checkpoint deserialization still includes immediate SHA verification. Both actual batches of 60 jobs passed the original and new checks. Loading times changed from 24.53→6.62 seconds for original names and 13.88→3.12 seconds for anonymized names. These are sequential measurements of loading alone, with no claim of proportional acceleration for a complete fit.
The 121 newly executed targeted tests passed, including 3 epochs of CPU numerical equivalence testing. The previous passing records for 1353 NodeSem and 2653 DFG tests were reused after confirming that frozen source files were unchanged. Those suites were explicitly not rerun. Production changes were limited to execution.py, runtime.py, and recon/ep9_run.py. The ASTs for construction, binding, and the complete guarded training block were identical, and the trainer SHA was unchanged.
Evidence for this round is in scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/. The 39 successful results continue to be reused. The failed job enters attempt_002 from its sealed initial state. The remaining 81 runs proceed serially in the background under the original plan. This record covers recovery preparation. Actual launch and completion status are established by the new training_process, pipeline_started/complete, and formal receipts.
The final experiments across seven categories will use a separate batch on a server with sufficient GPU memory. Current memory limitations arise solely from the local computer.

Additional recovery measurements. The first resumed job, access_control_node/fold_3/G4R-A, completed 50 epochs and passed best/last reload acceptance. The controller has launched the 41st job, G4R-Api. Formal results now stand at 40/120. The fit function took 236.39 seconds, compared with a mean of 436.34 seconds across three previous folds of the same task and profile, a decrease of 45.8%. The interval from launch to receipt writing was 295.59 seconds, compared with the previous mean of 524.44 seconds, a decrease of 43.6% (excluding subsequent controller acceptance and transition to the next job). Fold differences and the number of best selections may affect duration. These descriptive measurements were obtained without a controlled rerun of the same fold. The new job recorded 24 background queries, 0 monitoring gaps, and 0 terminal errors. See recovery_sampling_v3/live_recovery_acceptance.json for evidence. The remaining 80 jobs continue in the background. EP9 is still incomplete. Neither code commit b1d324fd nor recovery evidence commit b11e7b11 was pushed.


### EP9 — Recovery from a reboot interruption (2026-11-14)

The user explicitly requested, “Resume the training that was interrupted by the earlier reboot.” Recovery checks found sealed receipts for 60/60 jobs in the primary original-name batch and 17/60 in the anonymized sensitivity batch, totaling 77/120. None of the original background processes remained. Anonymized reentrancy_node/fold_5/G3R-TA attempt_001 began before the current WSL startup time. There was no history.jsonl, completion receipt, or Python exception file. The state was preserved in full. A separate attempt_001.interruption.json records the user-reported reboot, startup time, previous PID, and SHA values of all files present at interruption. The telemetry gap does not establish that the reboot caused the interruption.

The recovery directory is scripts/edge_sem/artifacts/ep9_v1/recovery_reboot_20261114T133748Z. Separate recovery authorization and retry approval were created to launch attempt_002 from the original sealed step-zero initial state. The 77 successful runs will not be retrained. Of the original 120 planned runs, 43 remain. Runtime code and configuration are unchanged, reusing the asynchronous GPU memory monitoring and optimized plan loading accepted in recovery_sampling_v3. The new directory’s runtime_revision.json is byte-identical to the v3 original. A separate seal was generated for the new path, and resume_authorization.json binds this resumption. The 39 historical acceptances in the previous revision reflect only the scope at that time. For the current 77 receipts, receipt seals/SHA values are checked first. The original controller.verify_one still verifies complete artifacts, metrics, and weights individually before reuse.

The original plan/seal, initial states, graphs, features, folds, 50 training epochs, and P2 best selection and scoring rules remain unchanged. No algorithms, executors, comparisons, or GPU parallelism were added. This explicitly authorized recovery from an external interruption does not enable automatic training retries. Final experiments across seven categories are still planned for a server with sufficient GPU memory. The local 4 GiB limit affects only the current pilot batch.


## EP9 — E-B completion and EdgeSem v1 freeze

Under PROMPTS r18, this round completed 60 original-name and 60 anonymized formal P2 fits. It reused 120 baseline results in read-only mode. The original-name evaluation is the sole primary endpoint. The anonymized evaluation serves only as a preregistered descriptive sensitivity analysis. H2 uses the larger of the two paired p-values and forms a two-hypothesis Holm family with the sealed H1. The raw p-value for H1 was approximately 0.1997 and remained nonsignificant.

Shared parameters were verified bitwise across all initial states. All A/Api initial states were identical, and u/U were zero. Checks passed for 8 actual fold0 step-zero outputs and 6 cross-view assemblies. Training computations remained unchanged. The additions were analysis_eb.py and recon/ep9_run.py, with E-B identity, matrix verification, and explicit monitoring recovery revisions added to existing entry points. For the three CPU regression suites and verification of all receipts, see ep9_v1/cpu_tests and cpu_tests_delivery1, cpu_acceptance.json, and results/summary.json.

The results report is scripts/edge_sem/EP9_REPORT.md, the consolidated report is scripts/edge_sem/EDGESEM_REPORT.md, and the frozen schema is scripts/edge_sem/artifacts/frozen_schema/schema.json. Mechanism descriptions use only best weights and aggregate incoming edges of outer_test targets without treating nodes/edges as independent experiments. The original graphs, labels, folds, prior artifacts, and frozen DFG/NodeSem retain their original SHA values.

Final experiments across seven categories will use a separate batch on a server with sufficient GPU memory. Current limitations are local, and the server phase will not start automatically. Under the approved delivery adjustment, JSON files of at least 1 MiB are delivered as deterministic gzip copies, with original files, SHA values, and recovery entry points fully preserved. Local training continues to read the original JSON. The plan/seal and computations remain unchanged. Long Windows commands now use base64 standard input for writes solely as a file transfer mechanism.

See ep9_v1/recovery_sampling_v2 for the sampling recovery revision. The original plan remained unchanged. The 4 completed results were reused, and the 5th run restarted from its sealed initial state. Failed queries retain the original exception. Up to 3 query attempts are permitted, with persistent failure halting execution. The three post-revision regression suites are in recovery_sampling_v2/cpu_tests. The actual recovery command was python -B -m scripts.edge_sem.recon.ep9_run run --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2. Separate records cover initial state preparation (prepare), registration (register), acceptance (accept), sealing (seal), and authorization (authorize).
