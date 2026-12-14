# DFG v2 Prompt 6d — span alignment, discrepancy classification and graph invariance verification

Implemented and reviewed by Codex on 2026-10-25, starting at commit f14194be329cae5eab236da3270afdfa8f1b74a8 on branch dfg-v2.

The updated PROMPTS.md §4.1 and Prompt 6d were reviewed first. The command git pull --ff-only origin dfg-v2 reported that the branch was up to date. Prompt 6b/6c had already concluded. This stage reused the final graphs in graphs_v2_r1/store.json and the sealed Slither report without repeating 6b, broadening analysis, training or starting Prompt 7.

This phase added external comparison and validation tools. The sole analyzer change was the explicitly permitted defensive branch for direct call_argument children of new_expression. All four task corpora had 0 instances of this shape. The actual rebuild checks at the end of this report establish final graph identity.

Scope of findings. A fixed seed=0 sample comprised 172 events classified as other. Individual review of the original sources and evidence from both sides found no v2_defect violating the declared support scope. Unsampled events remain without individual semantic verification. This finding establishes neither correctness of the complete DDG nor vulnerability F1 or manually assessed edge precision.

## 1. Comparison criteria and corrections

The original 6c metrics are retained in full. New byte-span counts supplement the earlier line, variable name and read/write set metrics. The primary table includes all comparable contexts. A supplementary analysis excludes aliases and modifiers. The different denominators preclude interpreting differences between the two sets of scores as analyzer improvements.

- L1 candidates use statement anchors from sealed IR events. Entry definitions use declaration spans. Preserve every distinct IR event_id even when events share an anchor and symbol.
- L2 candidates use occurrences from the F3 audit. Reference spans use sealed Slither CFG node start/end positions. Half-open byte intervals that touch without overlapping do not match.
- Within each file, variable name and access type, match greedily one-to-one by start position. At equal starts, prioritize actual events over entry initializations, then sort by end position and ID. Never reuse matched events.
- Normalize Slither’s internal _scope_N renaming only when the reference declaration start agrees with a unique AST declaration identity and the original name is verified from source. Retain the original name and evidence. Do not simply strip suffixes.
- Rule-based classification uses the first applicable condition in Prompt order. Handling of delete covers full chains and occurrences recording only the operand identifier. The latter requires evidence of delete in the direct AST parent chain. Ordinary assignments and other unary expressions are excluded.
- L2 supported/fallback strata inherit the 6c L1 function status. This is not an L2 fallback indicator. L2 can still extract state relations from functions with L1 fallback.

Remaining limitations include L1 structural anchors that may span nested statements. Matching names and spans does not prove complete type or binding agreement. Declaration agreement is recorded separately. L2 counts repeated lexical occurrences, whereas Slither counts distinct variables per CFG node, yielding different denominators. No graphs, labels or analyzer policies were changed to improve metrics.

All three outputs, alignment_v1, v2 and v3, are preserved. Changes from v1→v2 corrected merging of distinct IR events, scope names, premature entry matches and delete chains. Changes from v2→v3 added two delete classifications for identifier operands. The final version is dfg-v2-slither-span-alignment-v3.

## 2. Original 6c metrics and supplementary span metrics

Comparable files numbered 131/142 and 108/114 for the two categories, respectively. Compilation failures remained at 8/3 and incomparable sources at 3/3. File and failure counts were unchanged. P/R measure event agreement, distinct from detection performance.

### Primary 6c metrics (unchanged)

|Task|Layer|Candidates|References|Matches|P (%)|R (%)|
|---|---|---|---|---|---|---|
|Reentrancy|L1|11821|9693|8623|72.9465|88.9611|
|Reentrancy|L2|7105|8082|7027|98.9022|86.9463|
|Access control|L1|13956|9613|8447|60.5259|87.8706|
|Access control|L2|3587|4128|3526|98.2994|85.4167|

### New primary span metrics (all contexts)

|Task|Layer|Candidates|References|Matches|P (%)|R (%)|
|---|---|---|---|---|---|---|
|Reentrancy|L1|12345|10215|8974|72.6934|87.8512|
|Reentrancy|L2|7658|8563|7368|96.2131|86.0446|
|Access control|L1|14359|10024|8719|60.7215|86.9812|
|Access control|L2|3994|4425|3802|95.1928|85.9209|

### Supplementary analysis excluding alias/modifier contexts

|Task|Layer|Candidates|References|Matches|P (%)|R (%)|
|---|---|---|---|---|---|---|
|Reentrancy|L1|12042|9796|8709|72.3219|88.9036|
|Reentrancy|L2|7260|8291|7086|97.6033|85.4662|
|Access control|L1|14136|9705|8527|60.3212|87.8619|
|Access control|L2|3733|4191|3578|95.8478|85.3734|

### Strata based on original L1 function status

The L2 status column inherits L1 status and does not imply complete L2 fallback. The unmapped category includes standalone modifiers, synthetic initializations and other reference contexts outside ordinary L1 function status.

|Task|Layer|Status|Candidates|References|Matches|P (%)|R (%)|
|---|---|---|---|---|---|---|---|
|Reentrancy|L1|supported|12345|9009|8974|72.6934|99.6115|
|Reentrancy|L1|fallback|0|1162|0|—|0.0000|
|Reentrancy|L1|unmapped|0|44|0|—|0.0000|
|Reentrancy|L2|supported|7027|7034|6760|96.2004|96.1046|
|Reentrancy|L2|fallback|503|577|480|95.4274|83.1889|
|Reentrancy|L2|unmapped|128|952|128|100.0000|13.4454|
|Access control|L1|supported|14359|8755|8719|60.7215|99.5888|
|Access control|L1|fallback|0|1240|0|—|0.0000|
|Access control|L1|unmapped|0|29|0|—|0.0000|
|Access control|L2|supported|3212|3197|3044|94.7696|95.2143|
|Access control|L2|fallback|663|756|639|96.3801|84.5238|
|Access control|L2|unmapped|119|472|119|100.0000|25.2119|

### Strata by version provenance

|Task|Source|Layer|Candidates|References|Matches|P (%)|R (%)|
|---|---|---|---|---|---|---|---|
|Reentrancy|metadata|L1|878|765|654|74.4875|85.4902|
|Reentrancy|metadata|L2|648|682|549|84.7222|80.4985|
|Reentrancy|pragma_derived|L1|11467|9448|8320|72.5560|88.0610|
|Reentrancy|pragma_derived|L2|7004|7875|6813|97.2730|86.5143|
|Reentrancy|fallback_default|L1|0|2|0|—|0.0000|
|Reentrancy|fallback_default|L2|6|6|6|100.0000|100.0000|
|Access control|metadata|L1|64|70|40|62.5000|57.1429|
|Access control|metadata|L2|128|130|123|96.0938|94.6154|
|Access control|pragma_derived|L1|14295|9626|8679|60.7135|90.1621|
|Access control|pragma_derived|L2|3694|4099|3508|94.9648|85.5818|
|Access control|fallback_default|L1|0|328|0|—|0.0000|
|Access control|fallback_default|L2|172|196|171|99.4186|87.2449|

### Changes from line-based to span-based matching

The second numeric column requires both a previously unmatched extra event and a previously unmatched missing event to be matched now. It includes gains from declaration-verified name normalization. Cross-line corrections alone cannot explain all gains.

|Task|Layer|Matches with different starting lines|Previously unmatched on both sides → newly matched event pairs|
|---|---|---|---|
|Reentrancy|L1|6|31|
|Reentrancy|L2|58|57|
|Access control|L1|0|25|
|Access control|L2|51|51|


## 3. Rule-based classification of all discrepancies

The 13,857 unmatched events each received exactly one category, with 773 classified as other and 13,084 assigned to named categories. Each cell gives the count and share of discrepancies for that task, layer and direction. Zero-count categories remain visible. Classification alone cannot establish analyzer correctness.

### L1

|Category|Reentrancy FP|Reentrancy FN|Access control FP|Access control FN|
|---|---|---|---|---|
|entry_initialization|3347 (99.29%)|0 (0.00%)|5278 (93.58%)|0 (0.00%)|
|v2_fallback|0 (0.00%)|1162 (93.63%)|0 (0.00%)|1240 (95.02%)|
|unreachable_ir|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|named_return_implicit|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|declaration_without_initializer|9 (0.27%)|0 (0.00%)|10 (0.18%)|0 (0.00%)|
|tuple_or_var_declaration|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|other|15 (0.44%)|79 (6.37%)|352 (6.24%)|65 (4.98%)|

### L2

|Category|Reentrancy FP|Reentrancy FN|Access control FP|Access control FN|
|---|---|---|---|---|
|constant_excluded|0 (0.00%)|342 (28.62%)|0 (0.00%)|363 (58.27%)|
|state_initializer|0 (0.00%)|613 (51.30%)|0 (0.00%)|158 (25.36%)|
|write_base_read|0 (0.00%)|185 (15.48%)|0 (0.00%)|70 (11.24%)|
|modifier_inlining|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|alias|155 (53.45%)|2 (0.17%)|72 (37.50%)|2 (0.32%)|
|v2_binding_unresolved|0 (0.00%)|53 (4.44%)|0 (0.00%)|23 (3.69%)|
|assembly|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|push_pop_skipped|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|other|135 (46.55%)|0 (0.00%)|120 (62.50%)|7 (1.12%)|

[PROMPT6D_CATEGORY_EXAMPLES.md](PROMPT6D_CATEGORY_EXAMPLES.md) presents the first 5 examples from each nonempty category (all if fewer), original lines, Slither node text, v2 evidence and classification criteria, totaling 119 examples in 25 groups. Local category_examples.json and alignment_v3/report.json contain complete byte evidence and all discrepancies. These 119 examples are distinct from the random review sample.


## 4. Individual assessment of the fixed sample

Of the final 773 other events, up to 30 per task, layer and direction were sampled after sorting by difference_id using an independent Random(0) for each stratum. Smaller strata were included in full, yielding 172 events. Both sampling rounds were preserved. For 165 events shared by final v3 and v2, prior decisions were reused only after every field of the full event evidence matched. Codex individually checked the remaining 7 anew. Independent review confirmed complete and unique identities for all 172 events and no mismatches in 524 source span/context checks. All decision files are bound to source SHA and final selection.

All 172 events were classified as slither_convention, including differences between reference IR conventions and the explicit conservative scope of v2. There were 0 v2_defect, 0 unresolved comparator_artifact and 0 unclear events. The main cases follow.

- Slither includes standalone modifier bodies and their parameters and locals in the reference. Frozen L1 does not separately analyze modifier bodies. Original records were already marked unmapped with a modifier tag. These cases cannot be characterized as omissions from ordinary function extraction.
- Slither additionally records DEF/WRITE at loop conditions without corresponding source assignments. Read-only inspection of the installed Slither SSA update method supports the interpretation that writes are recorded at control-flow joins. The sealed report did not retain per-event IR, so individual Phi operations were not directly verified for every node.
- For repeated reads of a state variable within a statement, Slither retains a set of distinct variables while v2 preserves separate lexical occurrences.
- Under the established coarse-grained semantics, v2 L1 reads the base object when writing to a local array or structure. The corresponding Slither IR write target may omit this read.
- Source traversal and operational IR yield different read sets for standalone x; and to.call.value(amount); without an actual invocation.

All 7 remaining L2 FN for access control were examined. Of these, 6 occur in 0x0a43edfe106d295e7c1e591a4b04b5598af9474c.sol, which uses local var aliases and lacks pragma or metadata version evidence. The v2 records include legacy_alias_version_unconfirmed and callable_local_shadows_state. Prompt 3 supports such implicit storage aliases only in confirmed legacy mode, while Slither uses fallback_default=0.4.25. This is an accepted conservative scope limitation. The default compiler does not establish the actual source version, and adding version evidence may leave other typing issues unresolved. The remaining 1 event concerns the balance write convention at a pure while condition on line 72 of rubixi.sol.

No v2_defect patterns emerged in this sample, so there are no new minimal defect reproductions or affected-event estimates. Observing 0 defect patterns in the sample cannot exclude defects in unsampled events. The original Oracle 18/20 outcome and expectation issues remain recorded without revision to 20/20.

## 5. Six-file mapping and targeted safeguards

Mapping evidence for the six files missing CFG filenames was checked only with the approved original compiler versions. Absence of imports was insufficient to establish provenance. Among 254 nodes, 76 expressions matched source exactly, 98 had no standalone expression and 80 showed text discrepancies. Any failing node leaves the entire file not_comparable. All six retained this status. No partial-match P/R was published or incorporated into 6c. Main obstacles were the lack of independently verifiable text for ENTRY/END and differences between Slither-formatted expressions and the literal source.

The new_expression change traverses only direct call_argument children. Type names do not count as USE. Existing fallback for nested writes and unknown shapes remains. Before the change, the four tasks contained 11/7/6/3 new_expression instances (reentrancy contract/node and access control contract/node), with 0 direct call_argument instances throughout. Tests cover new uint[](n), new bytes(len), new string(len), new C(a,b), a synthetic AST branch with direct arguments and rejection of nested writes. Parser tests do not establish language validity under solc.

The new review_v1b exports all 111 DATA_DEF_USE edges added by F3 for the two contract tasks, including 51 for reentrancy and 60 for access control. It reuses the original CSV/seal and score_review conventions without sampling or automatically filling verdict/note. The human review denominator is 0, precision/Wilson fields are empty and completed=false. The 512 rows and seal of review_v1 remain unchanged. The 172 AI event assessments are excluded from human edge precision.

CSV SHA256：75b97a5e545c6b9f61304b274e94e6c0f61ccf41a13d913cf0ecdd90813e358a。


## 6. Files and testing

|Files|Change and rationale|
|---|---|
|l1_access.py, tests/test_l1_access.py|Only analyzer change. Read direct arguments of new_expression to avoid missing USE when valid syntax tree shapes vary.|
|slither_align.py, tests/test_slither_align.py|One-to-one span matching, deterministic classification, all discrepancies and stratified metrics, with original metrics preserved.|
|slither_mapping.py, tests/test_slither_mapping.py|Require verifiable whole-file mapping for the 6 files missing filenames. Failures remain incomparable.|
|slither_review.py, tests/test_slither_review.py|Fixed sampling, source/selection/decision binding and completion checks for defects and comparator issues.|
|review_supplement.py, tests/test_review_supplement.py|Complete blank human review table for 111 new edges and verification of prior graph equivalence evidence.|

The final full v2 suite passed 970 tests and legacy DDG/graph_utils passed 223, totaling 1193 passes with 0 failures or skips. Existing DGL distutils and NetworkX gpickle deprecation warnings numbered 8/29, respectively. Targeted passes included 34 comparator, 23 mapping and 16 sampling tool tests. The combined L1, supplementary table and earlier table checks passed 92 tests. Overlapping suites are excluded from additional totals.

Initial fixture imports and Path type errors, mapping test expectations for exception wrapping and potentially nonunique local IDs in the sampler were corrected before formal verification. Prior logs remain available. No tests were removed or semantic assertions relaxed. The sampling program verifies identities and bindings but cannot automatically establish the correctness of AI semantic assessments. Independent human-assisted cross-checks supplemented the underlying evidence.

Actual environment and commands (use a new output directory for reruns because existing directories cannot be overwritten)
~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.slither_align \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --report scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/alignment_v3
python -B -m scripts.DFG.dfg_v2.slither_review prepare \
  --alignment scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/alignment_v3/report.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/review_other_v3
python -B -m scripts.DFG.dfg_v2.slither_review validate \
  --selection scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/review_other_v3/selection.json \
  --decisions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/review_other_v3/decisions.json
python -B -m scripts.DFG.dfg_v2.cli build \
  --manifest scripts/DFG/experiments/artifacts/dfg_v2/inputs/manifest.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/temp_graphs_verify
~~~

Actual entry points for six-file mapping and the supplementary table
~~~bash
python -B -m scripts.DFG.dfg_v2.slither_mapping \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --old-report scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json \
  --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/mapping/six_files
python -B -m scripts.DFG.dfg_v2.review_supplement \
  --diff scripts/DFG/experiments/artifacts/dfg_v2/prompt6b_v1/store_diff_r2/store_diff.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/review_v1b
~~~


## 7. Temporary rebuild and invariance verification

cli build exited successfully with code 0 after 842.47 seconds. Its final verify_store read actual graphs and recomputed full and computational fingerprints and DGL schemas. Separate checks compared actual old and new file SHA digests. Both fingerprints agreed for all 12 enhanced graphs. All 4 original F0 file references were unchanged, 20 model schema/profile records matched, and gpickle SHA digests agreed byte for byte for all 16 graph entries.

|Task|Graph|Nodes|Edges|Full fingerprint|Computational fingerprint|File SHA|
|---|---|---|---|---|---|---|
|reentrancy_contract|F1|18312|24977|Identical|Identical|Identical|
|reentrancy_contract|F2|18312|32399|Identical|Identical|Identical|
|reentrancy_contract|F3|18610|36256|Identical|Identical|Identical|
|reentrancy_node|F1|12036|15179|Identical|Identical|Identical|
|reentrancy_node|F2|12036|20503|Identical|Identical|Identical|
|reentrancy_node|F3|12223|23703|Identical|Identical|Identical|
|access_control_contract|F1|13432|21311|Identical|Identical|Identical|
|access_control_contract|F2|13432|25128|Identical|Identical|Identical|
|access_control_contract|F3|13693|27664|Identical|Identical|Identical|
|access_control_node|F1|7710|12763|Identical|Identical|Identical|
|access_control_node|F2|7710|14621|Identical|Identical|Identical|
|access_control_node|F3|7892|16569|Identical|Identical|Identical|

The existing corpus never triggered the sole defensive analyzer branch. Original HCG nodes and attributes, labels/tokens, CFG/CG, L1/L2/L3 relations and model schemas remain unchanged. Formal inputs were retained. graphs_v2_r1/store.json remains the final graph store for Prompt 7/8. This establishes passage of the current stage only. Human precision assessment and new training verification remain outstanding.

As required by Prompt 6d, only the newly created temp_graphs_verify was removed, comprising 31 files and 839,208,415 bytes (approximately 0.84 GB). Prior checks verified the exact absolute path within the worktree, absence of symlinks and exact agreement with the directory file list and sizes. temporary_rebuild_comparison.json, execution logs and cleanup receipts remain. No cleanup affected drive C, prior graphs or historical artifacts. The project continues to write to WSL on drive E.

Of the original 11,188 tracked files, only two existing v2 files and three documents could change in this phase. The remaining 11,183 files require exact SHA agreement. The three documents must retain exact original prefixes. The final protection receipt is prompt6d_v1/final_acceptance.json.


## 8. Execution deviations, retained decisions and stopping point

No alternative design replacing the original plan was proposed or implemented. Comparator corrections addressed errors explicitly specified in Prompt 6d. Previously approved decisions on new type handling, evidence index reordering, fallback reason progression and separate reporting of the default compiler remain in effect within the original scope.

One execution deviation must be documented. During supplementary review, an agent ran additional read-only Slither probes on access control buggy_43.sol (1 invocation) and buggy_30.sol (2 invocations), exceeding the restriction to rerunning only the 6 mapping files in this phase. The activity stopped immediately upon discovery. The 3 calls across 2 files used existing trusted compilers without installations, downloads or modifications to source files, graphs or labels. Their results were excluded from formal 6c/6d statistics and did not replace sealed evidence. Commands and raw outputs remain in review_other_v1/unplanned_read_only_verification.json. This deviation lacked user approval.

One human-assisted assessment was also corrected. The 5 earlier modifier events already carried the unmapped/modifier_inlining designation. The initial interpretation of an _scope misclassification was withdrawn after checking the sealed SHA. The original assessment and v1_modifier_correction.json are both preserved. The original selection/report remains unchanged. The earlier misreading gives no basis for further comparator changes.

Outstanding items include a full Slither rerun, additional compilation checks of modern Oracle examples, human assessment of 111 edges, full manual inspection of all other events, training, Prompt 7/8 and push. The 11 compilation failures and 6 incomparable files in 6c remain. No dataset samples were removed.

Work concluded at Prompt 6d verification. Future extraction errors within the supported scope should proceed separately to 6e. Do not alter the analyzer solely to pass this comparison.

## 9. Artifacts, digests and subsequent entry points

All machine-generated artifacts for this stage reside in scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/, with review_v1b in a separate sibling directory. Large graphs and reports on the order of hundreds of MB remain local and are excluded from the code commit.

|Path relative to artifacts/dfg_v2|SHA256|
|---|---|
|graphs_v2_r1/store.json|ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4|
|prompt6c_v1/slither_full/report.json|db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6|
|prompt6d_v1/alignment_v3/report.json|c1f68cd9ea37d00653700545d3cce322114f132ce29db127f6222f8ae6cbd22a|
|prompt6d_v1/review_other_v3/selection.json|50be18b44f273821bb9f37a82e12ea8037caa335059659b35909b2ebac743188|
|prompt6d_v1/review_other_v3/decisions.json|99554b42ba8e92df7638f857e0b2662254873711555a9b955bc2d88efbffd619|
|prompt6d_v1/temporary_rebuild_comparison.json|d546366f3b2bea1ad19618e4386101f7e00b8c6d32ec68f3f78a63e65f03ed93|

Machine-readable statistics reside in alignment_v3_compact.json and category_counts.csv. See review_other_v3/ for sampling and individual rationales, mapping/six_files/ for six-file evidence and review_v1b/ for the new blank table. Prior v1/v2 reports and decisions are retained. Candidate versions must remain separate from final statistics.
