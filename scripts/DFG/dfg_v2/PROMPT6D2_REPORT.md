# Prompt 6d.2: category-level verification and acceptance of residual effects

Implementation and review by Codex, 2026-10-25. Branch dfg-v2, initial HEAD 95775d3abee50c368070f33de48b6668fea8a8b7. As specified in the shared context, pull --ff-only advanced from a32caa2, which completed 6d.1, to the updated template. Only verification tools and records were added in this phase.

## 1. Conclusion and acceptance scope

**The stricter user-approved criterion for bounded residual FNs was met, yielding passed_with_bounded_FN_residuals. The final graph store for Prompt 7/8 is graphs_v2_r1/store.json, subject to the 10 residual events and scope limitations documented here.** Neither complete resolution of discrepancies nor comprehensive correctness of the Solidity DDG has been established.

The original 13,553 discrepancies and their alignment_v4_r2 classifications remained unchanged. Stratification by task × layer × direction × category produced 28 nonempty groups. Within each group, a separate Random(0) sampled 10 entries from sorted identities, or all entries when fewer were available. The mechanical criteria were reviewed individually for 242 sampled entries. Verdicts comprised 129 slither_convention, 110 v2_scope_limit and 3 unclear. Category statuses comprised 25 accepted and 3 accepted_with_residual. The 3 unresolved sample entries correspond to 10 in the full population. Reporting only 3 would understate the residual count.

The full residual set comprises 9 aggregate loop merge event FNs and 1 rubixi state-variable WRITE FN in a condition. Each was checked for definition overwriting/KILL and effects on existing dependences under the current weak-definition abstraction. No v2_defect was confirmed. The analyzer, pipeline, HGT, tokenizer, original graphs, tokens, labels, folds and training code remained unchanged. No Slither rerun on the actual corpus, dependency installation, graph reconstruction or formal training occurred.

The 16 unclear records from 6d.1 corresponded to 15 distinct events. Empirical evidence explained 9 indexed storage writes. The remaining 5 loop events and rubixi remained unexplained. Exhaustive examination identified another 4 loop events of the same kind, bringing the final residual count to 10. Earlier decisions were preserved.

Graph store SHA: ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4.
Original alignment report SHA: 487640ab0b6a0993615f7a1f9fb39ccde426f244e411e3a5da1e884a713244e4.

## 2. Adjustments proposed and adopted

|Adjustment|Rationale and user decision|Implementation|
|---|---|---|
|Stricter residual criterion|The user agreed to require verification of definition overwriting/KILL and existing dependences in addition to the ≤20 and FN-only conditions. Missing writes might allow earlier definitions to propagate incorrectly|All 10 events checked individually, with a validator and negative tests|
|Declaration controls|The original five mechanism groups did not directly cover entry, declarations without initialization or state initialization. The user agreed to minimal controls in the original fixtures|Parameters, named returns, uninitialized locals and explicit local/state initialization, retaining the original 11 case/version identities|
|Subdivision of alias by actual READ behavior|The template assumed WRITE, but all 178 FPs were READs. The user agreed to add reference reads and compound assignments|Original classifications preserved. All 182 events audited individually without inventing WRITEs|
|Supplementary evidence for specific forms|A structure member write differs from an indexed storage array write. Scalar Phi cannot directly explain bytes loops|The user authorized 1 additional small fixture, run once per version. Negative observations were retained and the actual corpus was not rerun|

Separate sampling in 28 strata provided stricter coverage than pooling categories across R/AC or FP/FN. The seed was never changed to select particular samples. Only the four substantive changes above required user approval, which was obtained.

## 3. Code, files and logic

Added 7 verification modules (.py) under scripts/DFG/dfg_v2:

- slither_targeted_probes.py fixes the fixture allowlist and two existing trusted versions, saves source/compiler SHA digests, node reads and writes, IR/SSA and declaration metadata, and rejects overwrites.
- slither_composite_retry.py permits only the two recorded reserved-word failure versions to be retried after a byte-constrained correction.
- slither_shape_supplement.py and slither_shape_retry.py implement the approved additional form-specific tests and a constrained conversion syntax correction for the only failed version.
- slither_alias_audit.py checks ASTs, declarations, initialization provenance, unique state roots and duplicate local-name identities for 182 alias events without running the original analyzer.
- slither_bare_audit.py exhaustively checks the AST forms of 342 bare expressions, distinguishing option setters from actual enclosing invocations.
- slither_category_audit.py fixes the sample and top 10 form histograms and verifies documentation quotations, probe JSON pointers and values, event identities, source manifests, residual effects and final acceptance criteria.

The 5 new test files are test_slither_targeted_probes.py, test_slither_shape_supplement.py, test_slither_alias_audit.py, test_slither_bare_audit.py and test_slither_category_audit.py. The 9 fixtures under convention_cases/p6d2 include failed originals and corrected files. The default entry point selects only valid corrected versions for future runs.

The validator does not infer semantic verdicts automatically. Codex recorded individual decisions in a separate JSON file. Negative tests cover tampered sources, identities, quotations, pointers or values, sample omissions or duplicates, fabricated residuals or defects, concealed unclear verdicts, residual FPs, 21 FNs and missing evidence on KILL or effects on existing facts.

Only PROMPT6D2_REPORT.md was added as a report. HANDOVER, training_changes and PROGRESS received append-only updates. References to the earlier training_changes text use its before SHA snapshot so that these additions do not invalidate historical scope citations.

## 4. Empirical checks across two versions and actual failures

**The 16 Slither attempts comprised 13 successes and 3 retained syntax failures. There were 13 distinct successful case/version identities, 0 calls on the actual corpus and 0 downloads/installations.** The trusted manifest supplied versions 0.4.24 and 0.5.11. Legacy var was tested only on 0.4.24.

- Of the initial 11 attempts, 9 succeeded and 2 failed because a handwritten fixture used the reserved word indexed as a function name. Only that name was changed to arrayWrite. Both failed versions were retried in a separate directory without repeating the original 9 successes.
- Of the 2 approved supplementary attempts, 0.4.24 succeeded and 0.5.11 failed on the conversion syntax byte(1). The only correction was bytes1(uint8(1)). Only the failed 0.5.11 run was retried once. The loop body remained unchanged regardless of the desired Phi observation.
- Two initial shell/PATH preflight failures preceded compilation and are excluded from the 16 attempts. Work resumed after completing the existing mando PATH without installing dependencies.
- Original failed sources, reports, exceptions, seals and executed version SHA digests are all preserved. Executed sources are archived as .py.txt to prevent the original _runtime() scan of all *.py files from treating them as computational modules. Relocation records map old→new paths while preserving the earlier seals.
- The initial documentation write call contained a JS string syntax error. No script ran and no file was written. Documentation was written after correcting the invocation. Tests and experiments were unaffected.

|Mechanism|Observations on 0.4.24 and 0.5.11|Limits of inference|
|---|---|---|
|balance loops with and without send|Neither condition contains a state balance WRITE|The rubixi hypothesis was not reproduced|
|Loop with storage reference p|Local p has Phi/WRITE. The condition contains no WRITE to the state root|Applies only to this form, without extrapolation to records/out|
|Assignments to s.f, m[k].f, arr[i].f and s.inner.g|State root READ + WRITE|Supports the write_base_read discrepancy for member chains|
|Scalar mapping assignment / delete|Assignment produces only WRITE, deletion produces READ + WRITE|The distinction is retained|
|storage p.f=v|Local p READ + WRITE and state root WRITE|Rules out a blanket claim that all storage base variables lack READ|
|Indexed assignment to storage arrays/bytes|Local base variable WRITE without READ|Corresponds to 25 actual indexed-write base-use cases|
|records/out loop conditions|Only counter i has Phi/WRITE, with none for records/out|The 9 observed aggregate condition merge events remain unclear|
|Reference reads and compound assignments|State READ absent. Compound assignments still record state WRITE|Supports the observed 178 alias READ discrepancies|
|Write after reference rebinding|Writes only second, leaving first untouched|The actual data contain no multi-root union FP|
|Bare identifier/option setter without enclosing invocation|Target READ absent|Corresponds to the 342 exhaustively examined forms|
|Parameters, named returns and uninitialized locals|Declaration metadata present without corresponding DEF IR at entry or the uninitialized declaration|Differs from v2’s entry/implicit initialization event conventions|
|Initialization of a state variable at its own declaration|Slither records WRITE in a synthetic constructor|Existing v2 policy excludes declaration self-writes and self-loops|

Conclusions apply only to the specified versions and forms. Tree-sitter parsing does not establish successful compilation. This analysis distinguishes the 13 successful identities, 3 failed originals and actual corpus files that were not recompiled.

## 5. Exhaustive targeted checks and category distribution

Alias FPs: R 117 and AC 61. All were single-root state READ events (227 original occurrences). Missing state WRITE FPs totaled 0 and multi-root union FPs totaled 0. Locations, local declarations, initialization sources and unique state roots matched individually.

Alias FNs: R 2 and AC 2, all in the corresponding buggy_24.sol::calcDynamicCommission. Separate for blocks contain 2 storage declarations and 1 memory declaration sharing the name user. The current binder rejects repeated local names across an entire callable. The target block actually has a unique storage declaration. This is the conservative scope limit documented in §42.3, **without ambiguity in Solidity itself**. L2 does not perform RD/KILL, so this cannot propagate stale L1 definitions.

Bare expressions (342): AC 340 = 334 instances of to.call.value(amount); without final outer invocation parentheses + 6 standalone identifiers. Both R entries (2) were standalone identifiers. There were no actual outer invocations or predicate errors, so earlier classifications remained unchanged. All 334 cases used 0.5.x. Of the 8 identifiers, 7 used 0.4.x and 1 used 0.5.x. Supplementary probes covered both version families.

state_initializer (771): all were WRITEs to the same declaration from explicit RHS initialization, consistent with the original instruction to exclude self-writes/self-loops. Including initialization expressions does not require adding self-write edges. v2_fallback (2402): exact functions, reasons, absence of events/occurrences/facts and partial_facts_published=false were all verified. Acceptance of scope does not recover these functions. aggregate_base_use (25): 12 fixed-size storage arrays of structures and 13 memory bytes cases. All were indexed writes and were examined individually without extrapolating from p.f.

Acceptance of the 76 binding discrepancies, 705 constant exclusions and 6 legacy aliases lacking version evidence, among others, followed the original scope and random samples. Neither compiler versions nor labels were altered or invented. The top 10 template forms and counts in categories/selection.json.histograms serve descriptive purposes only and do not drive classification or analysis.

|Task|Layer/direction|Category|Total|Randomly reviewed|Status|Residual|
|---|---|---|---:|---:|---|---:|
|AC|L1 FN|loop_header_merge_write|36|10|accepted_with_residual|4|
|AC|L1 FN|modifier_body_unanalyzed|29|10|accepted|0|
|AC|L1 FN|v2_fallback|1240|10|accepted|0|
|AC|L1 FP|aggregate_base_use|12|10|accepted|0|
|AC|L1 FP|bare_expression_use|340|10|accepted|0|
|AC|L1 FP|declaration_without_initializer|10|10|accepted|0|
|AC|L1 FP|entry_initialization|5278|10|accepted|0|
|AC|L2 FN|alias|2|2|accepted|0|
|AC|L2 FN|constant_excluded|363|10|accepted|0|
|AC|L2 FN|legacy_alias_unconfirmed|6|6|accepted|0|
|AC|L2 FN|other|1|1|accepted_with_residual|1|
|AC|L2 FN|state_initializer|158|10|accepted|0|
|AC|L2 FN|v2_binding_unresolved|23|10|accepted|0|
|AC|L2 FN|write_base_read|70|10|accepted|0|
|AC|L2 FP|alias|61|10|accepted|0|
|R|L1 FN|loop_header_merge_write|35|10|accepted_with_residual|5|
|R|L1 FN|modifier_body_unanalyzed|44|10|accepted|0|
|R|L1 FN|v2_fallback|1162|10|accepted|0|
|R|L1 FP|aggregate_base_use|13|10|accepted|0|
|R|L1 FP|bare_expression_use|2|2|accepted|0|
|R|L1 FP|declaration_without_initializer|9|9|accepted|0|
|R|L1 FP|entry_initialization|3347|10|accepted|0|
|R|L2 FN|alias|2|2|accepted|0|
|R|L2 FN|constant_excluded|342|10|accepted|0|
|R|L2 FN|state_initializer|613|10|accepted|0|
|R|L2 FN|v2_binding_unresolved|53|10|accepted|0|
|R|L2 FN|write_base_read|185|10|accepted|0|
|R|L2 FP|alias|117|10|accepted|0|

## 6. Ten residual events and individual evidence of impact

The table lists **event-level FNs, distinct from vulnerability prediction FNs**. It reports original source lines. Full identities also include task, file SHA, declaration and byte span. Same-named files across categories are not interchangeable. See categories/category_decisions.json.residuals for complete evidence.

|Task|File:original line|Variable|difference_id|
|---|---|---|---|
|R|buggy_24.sol:584|records|bc2926a02d4819e771eb18df8cc5e8120e80d4da9a00dc5419b07d4c67220895|
|R|buggy_24.sol:603|records|67752ea17725fdf910124558b448965e7a9478d3509e2e2bed5e4fe9359b8ac3|
|R|buggy_24.sol:620|records|d4992669d5b84e89772f1a96ddce3d8abbc389f5a4bfdd751504d8dce31046de|
|R|buggy_44.sol:282|out|5a3ba584c12b02fd45be60d690984736aec3a36704cfc4fbe3716f18baa53163|
|R|spank_chain_payment.sol:174|result|fb9ff767395025afb989b3209b96e05f68becabe57ac3e80de853f57c76b8fbc|
|AC|buggy_24.sol:484|records|2536e13abf586058374adc721247526bd552ebc9dfd97662cd335acc05c17d8b|
|AC|buggy_24.sol:497|records|032fbd78293a5c0e6c6a007a7a60c61341f5878226a0b7916527ec79a3ec6b97|
|AC|buggy_24.sol:509|records|1befae2915f10cbb22a96faf871123cb74e874545fd4ea847fed4aaccc16cca5|
|AC|buggy_43.sol:162|out|e215076b432233f2e6d39b891b87077cb4e0fb8bc1319839d2b3922191fc299b|
|AC|rubixi.sol:72|balance|bdf6280be639984106343991a13d0856cf2a2c0e25f534010c61da49455ab5cf|

Aggregate loops (9): all conditions are pure comparisons. Weak DEFs already exist for actual loop-body writes to the same declarations. All 9 retain initialization definitions and have non-self-loop facts reaching reads after the loop. Of these, 6 have non-self-loop loop-carried dependences and 3 memory bytes cases express loop-carried dependences through self-facts in the analysis (no model self-edges added). Predecessor union and weak GEN without KILL retain these dependences. No evidence indicates an omitted actual condition write or KILL. **Acceptance is limited to the current weak-definition abstraction over base variables.** The cause of Slither’s actual condition merges remains unreproduced. See aggregate_loop_residual_impact.json.

rubixi: the actual condition contains no assignment, update, delete or call. Both READ and WRITE for balance-= in the body were projected. Frozen L1 processes only _fee and payoutToSend. L2 independently adds hub edges afterward without feeding condition events back into RD. The complete L1 audits and endpoints, keys and attributes of 5773 DATA_DEF_USE edges match across F1/F2/F3. The reason for the condition WRITE in the historical 0.4.15 run remains unknown. This file was not rerun. See rubixi_residual_impact.json.

No equivalence of model information is inferred from the missing edges. Absent L2 relations may still affect message passing. Full field-sensitive storage alias semantics remain unproven. Unexplained events retain their status without forced reclassification as conventions.

Automated approval rejected an additional independent pickle read because deserialization might execute code. That action was neither retried nor circumvented. The review instead used frozen JSON facts and graph file SHA digests. A separate formal cli verify run had already passed for 16 graphs/20 schemas. Its log is preserved separately. The unexecuted action contributes no acceptance evidence.

## 7. Tests, invariants and bindings

- All 84 new tests passed: alias 17, bare 16, category 28, targeted 14 and shape 9.
- Full v2 suite: 1159 passed, 8 existing warnings, 60.97 seconds (process time 61.66 seconds).
- Legacy DDG + graph_utils: 223 passed, 29 existing warnings, 3.09 seconds (process time 3.65 seconds).
- Total: 1382 passed, 0 failed, 0 skipped. Warnings were limited to existing DGL/distutils and NetworkX gpickle deprecations.
- cli verify passed for 4 tasks, 16 graphs and 20 registered schemas, with 0 model constructions, 0 forward passes and 0 training runs during verification.
- Before documentation updates, all 11211 original tracked files retained identical SHA digests. Only 3 documents received appended text. The remaining 11208 earlier files and the 3 original byte prefixes were unchanged. SHA digests were rechecked for 9 selected earlier report/seal inputs. The original store/manifest validator verified token, label and fold assets.
- Independent review and testing do not establish manual verification of every graph edge across the dataset. The original 512/111 edge review sheets were not completed by proxy. Original Oracle results remained unchanged.

Final categories/validation.json and seal:
selection SHA 94e545c3a56c41b9fa1d3bc967af6b928c79a2c2edd5bd0126a801420255c678；
decisions SHA b40a967a0dd9d27b65c4c1dbc2fb75440d2f2a163357b4c7c2ea6637008e21a5；
categories SHA 247a2379a3d61a27f71edcfcaf3c1aa798d8f521345337c2b63ab11e3d0c20cd.

## 8. Commands, artifacts and stopping point

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m scripts.DFG.dfg_v2.slither_category_audit validate \
  --selection scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1/categories/selection.json \
  --decisions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1/categories/decisions.json \
  --categories scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1/categories/category_decisions.json
python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

Generation commands executed:
slither_category_audit prepare --alignment <alignment_v4_r2/report.json> --output <O>/categories；
slither_alias_audit --alignment ... --output <O>/alias_identity_audit_r2；
slither_bare_audit --alignment ... --output <O>/bare_audit.
O denotes scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1. The directory already exists and generators reject overwriting. Do not rerun in place.

Handwritten probe entry point arguments: `--trusted-compilers <prompt6c_v1/trusted_compilers_complete.json> --output <new-directory>`.
Both restricted retry modes additionally require `--failed-report <original-failed-report.json>`. Actual batches were probes, probes_retry1, probes_shape_supplement and probes_shape_retry1. The default runner now selects the valid corrected sources, so future batches will not replay the original failed attempts verbatim.

New artifacts under O include the before snapshot, executed sources, all success and failure reports, the full event review, histograms, follow-up on earlier unresolved entries, both impact analyses, test XML/logs and final_acceptance. Following repository practice, original runtime artifacts remain local in WSL. The local commit includes code, fixtures, readable reports and three documents.

This phase ended without starting 6e/7/8, training or pushing. The next step may integrate Prompt 7 using the same graphs_v2_r1. No implementation or execution of that step is claimed here.
