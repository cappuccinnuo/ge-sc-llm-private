# Prompt 6d.1: statement-level counting, comprehensive classification and empirical review

Implementation and review by Codex. Recorded 2026-10-25 14:15 UTC. Starting branch dfg-v2, HEAD 2e7d21554521cc81a06e815f708b035198b01e77. The command git pull --ff-only origin dfg-v2 reported that the branch was up to date. Updated §4.1 and Prompt 6d.1 were read before work began. Prompt 6b reused the completed results without repeating implementation.

## Findings and limits of acceptance

This phase completed the required verification tool changes, six direct empirical cases, reclassification of 172 earlier records, exhaustive examination of the remaining other category and spot checks of 5 examples from each of five categories. **No new v2_defect was confirmed. The analyzer and existing graphs remained unchanged. Comprehensive correctness of DDG semantics remains unproven.**

Correcting the L2 unit eliminated 255 previous FPs directly traceable to repeated counting in the same statement: 135 for reentrancy and 120 for access control. The 773 previous other entries comprised 255 resolved duplicates, 517 entries covered by new mechanical criteria and 1 unexplained rubixi state loop. All 13,553 current discrepancies received mechanical classifications. The required review of remaining other entries covered 1/1, leaving 0 unexamined. The verdict on that 1 entry remains unclear.

Combining earlier reclassifications, remaining other entries and examples of the new criteria produced 198 review records, including repeated reviews of the same event for different purposes: 60 comparator_artifact, 50 v2_scope_limit, 72 slither_convention, 16 unclear and 0 v2_defect. The 16 unclear records correspond to 15 distinct discrepancy identities. An additional 76 binding discrepancies were independently verified one by one. Among the 13,553 current discrepancies, 203 distinct entries underwent individual review and **13,350 received no individual semantic adjudication**. Among the 517 entries covered by the five new criteria, 126 underwent individual inspection and 391 received only mechanical classifications. Reducing other to 1 entry cannot be reported as manual verification of every discrepancy.

The fixed graph store remains graphs_v2_r1/store.json, the designated input to Prompt 7/8. No new graph version will be created. The current review status is unresolved_analyst_findings because the evidence gaps below persist. Neither Prompt 7/8 nor training began automatically. No claim of uncontested semantic acceptance was made.

## Changes made

- slither_units.py: on the verification side only, group L2 by (file, Unit statement span/role, callable, variable name, READ/WRITE). Different declarations under the same key raise an error. Retain every lexical occurrence, original evidence and the old ID→new Unit mapping. Prefer statement intervals, falling back to the union of statement and occurrence spans when necessary. Never guess the nearest node for a missing statement.
- slither_align.py: v4.2 reuses the sealed 6c outputs. L1 retains IR events and the L2 reference retains variable sets from Slither CFG nodes. Preserve v3 metrics and replay original FP identities to distinguish consolidation of duplicates from changes in span matching. Integrate new categories and binding reasons. Verify the previous v3 version, the same 6c report SHA, the store, source files, empirical evidence and seals.
- slither_patterns.py: five precise AST/declaration predicates avoid direct classification by variable name. Apply them only when earlier categories do not match. Gate empirical loop evidence separately for L1/L2. suggested_verdict is a mechanical suggestion only and cannot replace a review decision.
- slither_review.py: retain support for reading v1 and add prepare-followup and five verdict classes. Freeze earlier reclassifications, remaining other entries and 5 cases per predicate separately. Bind the complete event, nearby evidence, source SHA and earlier verdict. Scope decisions require an exact documentation quotation, conventions require a location in the fixed probe JSON, and resolved artifacts require an exact mapping into the new report.
- slither_conventions.py and convention_cases/: six fixed handwritten files use the existing trusted solc 0.5.11. Preserve Slither 0.8.0 node sets, IR/SSA, source and compiler digests.
- Added three test files, test_slither_units, test_slither_patterns and test_slither_conventions, and extended test_slither_review.
- This report was added and three historical documents received append-only updates. No changes were made to L1/L2/L3, the pipeline, HGT, tokenizer, labels, folds, training scripts, earlier reports or manual edge review sheets.

No alternative to the user’s design was adopted. Both tool errors discovered during the phase were corrected within the authorized comparator scope. Earlier approved choices remain in force. Analysis scope was not extended.

## Metrics before and after unit correction

The table measures **read/write event-set agreement, distinct from Buggy-F1 and DDG edge precision/recall**. The reference files are the same as in 6c: 131/142 comparable files for reentrancy and 108/114 for access control. The original 11 compilation failures and 6 files with incomparable mappings remain excluded from comparison as recorded, with their samples preserved in the model graphs. Original 6c line-set metrics remain intact.

|Task|Layer|Version|Candidate/reference/matched|FP/FN|Precision %|Recall %|
|---|---|---|---|---|---:|---:|
|Reentrancy|L1|v3|12345/10215/8974|3371/1241|72.6934|87.8512|
|Reentrancy|L1|v4.2|12345/10215/8974|3371/1241|72.6934|87.8512|
|Reentrancy|L2|v3|7658/8563/7368|290/1195|96.2131|86.0446|
|Reentrancy|L2|v4.2|7485/8563/7368|117/1195|98.4369|86.0446|
|Access control|L1|v3|14359/10024/8719|5640/1305|60.7215|86.9812|
|Access control|L1|v4.2|14359/10024/8719|5640/1305|60.7215|86.9812|
|Access control|L2|v3|3994/4425/3802|192/623|95.1928|85.9209|
|Access control|L2|v4.2|3863/4425/3802|61/623|98.4209|85.9209|

L1 match counts and all metrics remained identical. At L2, lexical candidates decreased by 173 (7658→7485) for reentrancy and 131 (3994→3863) for access control. Match counts and FNs were unchanged. Total FPs fell from 482→178, a net decrease of 304. Of these, 255 former FPs mapped unambiguously to a Unit that already contained a matched lexical event. The remaining 49 arose from merging duplicates within still-unmatched alias Units. **The net reduction of 304 and the elimination of 255 within matched statements measure different quantities. Report them separately.** In this batch, 0 previous FPs were resolved by expanding spans alone. See unit_comparison.old_fp_resolution and units for item-level evidence in each file.

The AST span of an if/loop statement Unit may include child statements. Span matching alone therefore cannot establish correct binding or dependence. The report retains this limitation. To classify whether a read or write belongs to a statement, use the actual occurrence location instead of inferring membership from the entire enclosing Unit span.

## Exhaustive mutually exclusive categories

Each cell reports count (percentage) within the task, layer and direction. FP/FN denote extra/missing events relative to Slither. Neither automatically indicates a v2 semantic error. The explanation column distinguishes candidate explanations from individual judgments. Unreviewed entries are never assigned convention by default.

### L1

|Category|Reentrancy FP|Reentrancy FN|Access control FP|Access control FN|Label/evidence status|
|---|---:|---:|---:|---:|---|
|entry_initialization|3347 (99.29%)|0 (0.00%)|5278 (93.58%)|0 (0.00%)|Entry modeling difference. No final semantic labels assigned individually|
|v2_fallback|0 (0.00%)|1162 (93.63%)|0 (0.00%)|1240 (95.02%)|Fallback scope diagnostic. The appropriateness of every fallback has yet to be verified|
|unreachable_ir|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|No matches|
|named_return_implicit|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|No matches|
|declaration_without_initializer|9 (0.27%)|0 (0.00%)|10 (0.18%)|0 (0.00%)|Declaration modeling difference. No additional targeted empirical test|
|tuple_or_var_declaration|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|No matches|
|modifier_body_unanalyzed|0 (0.00%)|44 (3.55%)|0 (0.00%)|29 (2.22%)|v2_scope_limit (5 checked)|
|loop_header_merge_write|0 (0.00%)|35 (2.82%)|0 (0.00%)|36 (2.76%)|Supported by local scalar evidence. Aggregate/storage loops remain unclear|
|aggregate_base_use|13 (0.39%)|0 (0.00%)|12 (0.21%)|0 (0.00%)|Supported by memory evidence. Storage references remain unclear|
|bare_expression_use|2 (0.06%)|0 (0.00%)|340 (6.03%)|0 (0.00%)|slither_convention (5 checked, restricted to confirmed address-call forms)|
|other|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|1 rubixi state-loop WRITE, unclear|

### L2

|Category|Reentrancy FP|Reentrancy FN|Access control FP|Access control FN|Label/evidence status|
|---|---:|---:|---:|---:|---|
|constant_excluded|0 (0.00%)|342 (28.62%)|0 (0.00%)|363 (58.27%)|Scope difference due to explicit exclusion of constants. Mechanical category|
|state_initializer|0 (0.00%)|613 (51.30%)|0 (0.00%)|158 (25.36%)|State initialization scope difference. Mechanical category|
|write_base_read|0 (0.00%)|185 (15.48%)|0 (0.00%)|70 (11.24%)|Empirical evidence for 14 delete cases. No corresponding minimal evidence for 241 member writes|
|modifier_inlining|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|No matches|
|alias|117 (100.00%)|2 (0.17%)|61 (100.00%)|2 (0.32%)|Alias association convention. No individual adjudication|
|v2_binding_unresolved|0 (0.00%)|53 (4.44%)|0 (0.00%)|23 (3.69%)|76 individually verified as v2_scope_limit|
|assembly|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|No matches|
|push_pop_skipped|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|No matches|
|loop_header_merge_write|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|Supported by local scalar evidence. Aggregate/storage loops remain unclear|
|legacy_alias_unconfirmed|0 (0.00%)|0 (0.00%)|0 (0.00%)|6 (0.96%)|v2_scope_limit (6 earlier and 5 newly fixed cases verified)|
|other|0 (0.00%)|0 (0.00%)|0 (0.00%)|1 (0.16%)|1 rubixi state-loop WRITE, unclear|

## Review records, empirical evidence and unresolved issues

Only the revised verdicts and explanations changed for the previous 172 records. The original selection, decisions and source/excerpt/primary/nearby fields were retained intact. The final breakdown for the 172 was 60 artifact, 40 scope, 61 convention and 11 unclear. The draft conflated 3 array/storage-reference loops with scalar Phi. After cross-checking declarations, the lead reviewer narrowed their classification to unclear and retained the draft. All 25 new predicate spot checks yielded predicate_verified=true, with 10 scope, 11 convention and 4 unclear. Satisfying a predicate does not establish the mechanism underlying a convention. The 1 additional rubixi case received an unclear verdict.

|Handwritten probe|Direct observation|Supported scope|
|---|---|---|
|while/for local i|IF_LOOP contains local WRITE and SSA Phi|Supports local scalar loop merge writes without extending the result automatically to storage references|
|while state s|Condition contains only READ, with no state WRITE/Phi|Does not establish L2 loop merge writes|
|m[k]=v|Writes only m|Cannot explain all base reads for structure member writes|
|delete m[k]|Reads and writes m|Supports the explanation for 14 delete discrepancies of the same form|
|m[k]+m[k] and s+s|Only one corresponding READ per CFG node|Direct support for statement-level consolidation|
|memory a[i]=v|Writes a without reading a|Supports a difference in conventions for memory array base use|
|Parameterized modifier|Condition node belongs to the modifier itself|Supports a contextual distinction without establishing modifier inlining in v2|
|x; / to.call.value(amount); without invocation|The former does not read x. The latter reads to but not amount|Limited to bare expressions and confirmed low-level address call options. An actual invocation reads both to and amount|

Each of six fixed .sol files ran once. Compilation and Slither succeeded for 6/6. There was no Slither rerun on the actual corpus, installation, download or global solc version switch. scoped_conclusions was derived read-only from the same report with 0 additional Slither calls. slither_conventions/ retains source files, all nodes, IR/SSA and compiler version/SHA. A minimal test with one compiler cannot establish identical behavior across every historical version and type.

Remaining uncertainties:
1. In rubixi.sol (access control, metadata 0.4.15), the while condition at 2456:2498 records a balance WRITE. The source condition only reads. The subsequent loop body contains send and balance -=. The minimal state-loop example in this phase had no Phi and the historical sealed reference lacks SSA for this node. An analogy with local Phi cannot substitute for direct evidence. Retain unclear without asserting that v2 missed a write.
2. For reviewed storage array/reference writes and array/storage loop merge writes, the predicate holds but the full reference mechanism lacks targeted evidence. Retain unclear.
3. Of 255 existing write_base_read entries, 14 concern delete and 241 concern state structure/member-chain assignments. Only mechanical provenance was verified for the latter. Neither a counterexample for ordinary mapping assignment nor a positive delete example can establish a convention for all such assignments.
4. This phase did not complete individual semantic review of all earlier mechanical categories such as alias. Both the original 512-edge review sheet and the new 111-edge sheet remain blank. This was an AI-assisted analysis of event discrepancies, distinct from independent human annotation of DDG edge precision.

## 76 binding discrepancies

The 53 reentrancy and 23 access control discrepancies involved 116 diagnostics matching by name and actual span, declaration and callable. All had reason=state_name_ambiguous. Each received v2_scope_limit under §3.3, “If no match is found or the match is ambiguous, skip only this occurrence and retain the entire function.” binding_review/final_report.json records each file, variable, declaration, source SHA, original quotation and diagnostic.

There were 0 actual instances of the sequence “ClosedScopeJ fails → only the current contract is inspected → inherited state cannot be found.” Tests include positive and negative cases for this subtype. Constructed tests do not establish occurrence in the actual corpus. The binder was left unchanged without extending coverage.

## Tests, failure records and invariants

Final results: v2 had 1075 passes and 8 existing warnings. Legacy DDG/graph_utils had 223 passes and 29 existing warnings. Overall, 1298 passed and 0 failed/skipped. Warnings concern DGL distutils and NetworkX gpickle deprecations. No training was performed.

Intermediate failures and revisions retained:
- targeted_tests_r1: incorrect newline escaping in a patch caused 3 collection errors. After correction, 149 tests passed without removing tests or relaxing assertions.
- alignment_v4.log: the first actual integration run failed with NameError because binding_audits lacked initialization. A negative integration case was added before rerunning.
- alignment_v4: the full Unit span allowed a condition READ to affect classification of 34 body writes. After switching to exact occurrence positions, v4_r1 retained only 1 other entry with unchanged matching metrics.
- Independent review added checks of the v3 version and identical 6c report SHA. The final v4_r2 matches r1 item by item for task statistics and every discrepancy, as documented in alignment_guard_only_equivalence.json. No previous directory or seal was overwritten.
- Full v2 suites after successive substantive revisions yielded 1070, 1071 and finally 1075 passes. The final count excludes earlier runs.

The final run verified 16 graph entries and 20 registered schemas read-only and rechecked source, input and runtime digests. The final protection snapshot in final_acceptance.json confirms that, apart from this phase’s verification tools and documentation, previously tracked files remained unchanged, as did the historical prefixes of three documents and 11 sealed input digests. No graphs were rebuilt and no HGT forward pass or training run was used to compare F1.

## Artifacts and commands executed

Formal artifact root:
scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/
- alignment_v4_r2/report.json and report.seal.json provide complete final evidence.
- metrics.csv, categories.csv and review_coverage.json provide compact results.
- review_r2/selection.json, decisions.json and validation.json record the full review of 198 entries.
- binding_review/final_report.json contains complete verification of the 76 binding discrepancies.
- slither_conventions/ and scoped_conclusions provide direct empirical evidence from six files.
- before.json, final_acceptance.json and logs document invariants and tests. All intermediate versions were retained.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

python -B -m scripts.DFG.dfg_v2.slither_conventions --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/slither_conventions

python -B -m scripts.DFG.dfg_v2.slither_align --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json --report scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json --prior-alignment scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/alignment_v3/report.json --conventions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/slither_conventions_scoped_conclusions.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/alignment_v4_r2

python -B -m scripts.DFG.dfg_v2.slither_review validate --selection scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/review_r2/selection.json --decisions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/review_r2/decisions.json
~~~

The output directories above already exist. Do not rerun in place or overwrite them. Use separate directories and obtain any required authorization for new experiments. Read-only validate and pytest can run directly. Through the API/CLI, prepare-followup binds the previous v3 selection/decisions, final alignment and both conventions inputs. The selection records every SHA.

## Stopping point

Verification ended here. No automatic execution of Prompt 6e, 7 or 8 followed. Neither model nor labels changed to improve scores. No newly confirmed defect pattern requires immediate repair, but the passing test suite does not resolve the semantic uncertainties above. Continue to use frozen graphs_v2_r1 without overwriting or migrating historical experiments. Commits were local in accordance with the shared context. No push was requested or performed automatically in this phase.
