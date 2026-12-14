# EdgeSem v1 — Plan and Codex Prompts for the Third MANDO-LLM Contribution (Edge Semantic Enhancement)

Version r18 (2026-11-12). Branch `edge-sem` was created from `node-sem@306c135b`.
The design document, MANDO-LLM Edge Semantic Enhancement — Design v3 (https://claude.ai/artifact/DoZLiFncW2mrxWJwWfKaFn), is open for comments. Sections 1–3 of this document specify the implementation of that design in code. In the event of a discrepancy, this document takes precedence. Record the discrepancy in PROGRESS.md.

**Changes in r18 relative to r17** (following review of the final EP8 output at 2968735c)
1. EP8 was accepted. Independent verification used custom scripts without invoking Codex's analysis code.
   - All 160 results (EP7 original-name G3R runs totaling 20, 60 primary runs and 80 sensitivity runs) covered 50 epochs. The best epoch minimized inner_val loss, with ties resolved in favor of the earliest epoch. Prediction identities were unique. BF1 recomputed from node-level predictions matched the result files. Within each task and fold, the test node sets and labels were identical across all profiles and both views.
   - For all 24 paired comparisons (2 views × 2 tasks × 3 controls × best/last), a custom Wilcoxon implementation reproduced the mean differences and p-values. It used the exact distribution in the absence of differences equal to 0 and ties, and otherwise used the zsplit normal approximation with tie-adjusted variance and no continuity correction. All results agreed to within 1e-6. For H1, the original-name p = max(0.199677, 0.038867) = 0.199677, and the descriptive anonymized p = max(0.048828, 0.160156) = 0.160156.
   - Recomputing the 96 pooled and SolidiFI/non-SolidiFI stratified confusion matrices under the frozen 8C filename rules yielded 0 discrepancies.
   - The snapshot correction specified in r17 was appended as required. The original snapshot remained byte-for-byte unchanged.
2. Interpretive considerations (no error identified). The frozen name-based rule achieved BF1 scores of 99.74/99.64 on this node set. No model's best checkpoint exceeded these scores in the original-name view (G4R 99.74/99.59). In the SolidiFI stratum, the name-based rule scored 99.98/99.97, exceeding all models. Differences in the original-name view largely fall within the scope of name recognition. The raw H1 p = 0.1997 already exceeds 0.05, and Holm adjustment can only increase it. H1 fails to meet the registered criterion regardless of the H2 result.
3. On 2026-11-12 the user selected an anonymized sensitivity batch for E-B as well (“Original + anonymized”). EP9 was rewritten to reflect the actual execution structure. It reuses EP8 G4R, G3R-T and G3R without retraining, specifies initialization and zero-step equivalence gates, defines the Holm family as {H1 (EP8 original-name), H2 (EP9 original-name)}, includes all mandatory EP8 descriptive reports, and lists the items to freeze and known limitations.

**Changes in r17 relative to r16** (review of interim EP8 snapshot db61b86d, with 140 preparations complete, 11/60 primary runs complete and 0/80 sensitivity runs complete)
1. The completed work was accepted. Background training requires no interruption or modification.
   - Each of the 11 fits was checked against the raw files. Every history covered 50 epochs. The best epoch minimized inner_val loss, with ties resolved in favor of the earliest epoch. The outer_test prediction identities were unique. BF1 recomputed from node-level predictions matched result.json. G4R and G4R-P had identical initial state_sha256 values within each fold.
   - Both user-approved integration decisions were implemented correctly. The primary and sensitivity batches have explicit, distinct roles. Only recon/ep8_run.py::prepare (line 379) calls the preparation shortcut for assembly. Formal workers never call it. Evidence of bitwise equivalence to full assembly is complete for 2 tasks × 3 derived profiles, totaling 6 groups. Formal training still performs full assembly and verifies initialization digests, so an erroneous shortcut would be rejected during training.
   - The correction for sparse diagnostics is valid. Attribute diagnostics list only rows with anomalies or gaps. Subset validation with rejection of duplicate or extraneous keys is appropriate.
   - analysis_ea.py conforms to the registration. It groups by edge_profile. H1 comprises two comparisons of best BF1 for reentrancy in the original-name view, takes the larger p-value and requires both mean differences to be positive. It calls the frozen stats.paired_comparison and diagnostics8c.scoring directly, marks anonymized results as outside the family, and raises an error if the populations differ across views.
2. The only defect concerns recordkeeping. In github_sync_20261112T060127Z.json, completed_receipts recorded each profile as job.profile (the base DFG profile "G3R" retained by EdgeSem). The actual profile resides in job.edge_profile (G3R-T/G4R/G4R-P). The receipts themselves are correct, and the analysis uses edge_profile, so results are unaffected. Append a correction at the end of EP8 without overwriting the original snapshot. All subsequent synchronizations and summaries must record edge_profile.

**Changes in r16 relative to r15** (following review of EP7 outputs)
1. EP7 was accepted following independent verification.
   - Recalculation from the fold-level confusion matrices in folds.csv covered 40 rows of BF1, means and standard deviations across folds, pooled OOF results and differences from 8H. There were 0 discrepancies (reentrancy best 99.729 ± 0.206, pooled TN/FP/FN/TP 4997/26/10/6773, access control best 99.203 ± 1.080, 4184/32/19/3054).
   - All function ASTs in the trainer copy match those in the frozen trainer apart from import routing. Two imports in _validate_fit_inputs use absolute paths, and module-level .support/.checkpoint resolve to the EdgeSem adaptations under the user-approved routing. Numerical computation remains unchanged.
   - G4R-P uses make_edge_model(…, "G4R"), so its canonical relations, parameter count and initialization match G4R by construction. Real rows still pass through strict add_edges validation. Placebo rows undergo separate checks for fields, file consistency, uniqueness and degree signatures. Verification regenerates them from the seed for comparison.
   - The user changed D1 to the original-name primary view (ep7_original_v1/user_decision.json also records the earlier instruction to “use the original for subsequent experiments”). The executor dispatches by explicit view. Zero-step initializations were bitwise identical, and the original 26 files were correctly reused. Two development failures (complete/success in the report field and Python 3.7 ast arguments) affected only verification scripts. Training and results remained unchanged.
   - In the norm pilot, encoder gradients were finite and nonzero after the first update. The final norms of u and U were well above 1e-3. Peak reserved memory across GPU probes was 1696 MiB (G4R, reentrancy).
2. A substantive finding for EP8 is that G3R already approaches the ceiling in the original-name view. The best checkpoints were evaluated on 11806/7289 nodes and made only 36/51 errors. The 8B review (REVIEW_8B_LABELS_AND_LEAKAGE.md) established label leakage through SolidiFI-injected identifiers (re_ent, txorigin). A rule requiring no learning, “the node is in a function whose name contains re_ent/txorigin,” achieves 99.44/98.97 BF1. The maximum scope for improvement under H1 in the original-name view is approximately 0.27/0.8 percentage points and largely concerns name recognition. On 2026-11-11 the user chose to retain the registered original-name tests of H1/H2 and preregister the same profiles in the anonymized view (N-anon-s) as a descriptive sensitivity analysis outside the Holm family. Section 3.6 and EP8 were revised accordingly.
3. Code organization follows the user's requirements for functional cohesion, a layered directory structure, moderate modularity and a controlled file count. EP8 adds only one production module, analysis_ea.py, and one recon driver script. Reuse execution.py, feature_views.py and trainer.py for execution. Do not duplicate executors, trainers or scorers.

**Changes in r15 relative to r14** (following review of EP6 outputs)
1. EP6 was accepted following independent verification.
   - The layer implementation matches the specification line by line. It adds psi·u_r only before edge_softmax and changes the message to attn·(v + psi·U_f). The copy_e/sum operations, cross-relation mean aggregation, shared projection, residual connection, dropout and LayerNorm match the parent class. When psi = None, it calls the parent class directly. The number of added parameters matches the receipt, totaling 92,784 = encoder (2,160) + u (274×16×8×2 = 70,144) + U (5×16×128×2 = 20,480).
   - The forward implementation was copied from the correct source. DfgV2Node/GraphClassifier do not override forward. Lines 420–432 and 590–613 of the authors' model_hgt.py contain the forward methods actually executed.
   - For attribute alignment, rows are bound to multiedges in the original graph by (src, dst, relation, nx_key). Endpoints are checked in EID order, and REV_ copies the forward row. Within all 222/206 groups of parallel edges of the same relation in the two tasks, the vectors are identical. Even if parallel edges exchange order after the Aπ permutation, the sum at the destination node remains unchanged.
   - Attribute differences were confined to columns 22–28 and 37–40, exclusively on DATA_DEF_USE rows with a no_exact_dfg_to gap in ep5_v1 diagnostics. All changes were 0 → 1. The sink source counts 1942 + 47 = 1989 and 3118 + 49 = 3167 match the respective gap counts exactly. All 1480/756 recomputed sinks with existing records matched those records. The core/context sets were unchanged.
   - The modifier of the sole fallback candidate (access_control_contract 0x0d689d1d…) was uniquely bound. The frozen projection contains no fallback function node, although statement node 3678 in its body was projected. The candidate was correctly classified as not_in_graph under the protocol, and F4 remained byte-for-byte unchanged for all four tasks. Record this limitation and report MOD_APPLY counts of not_in_graph by owner type during the E-C0 server port.
   - The rerun of the anonymization gate passed for 128 files. Synthetic library-call tests covered library names, structs, overloaded methods, receivers and three name lengths. Edges were identical when compared by AST location.
   - Relaxed EP2 archive loading was accepted because it applies only through the explicit archive interface and accepts only byte-for-byte snapshots from before EP6. The production loader remains strict.
2. Three additions to EP7 prevent EP7/EP8 from stalling or producing misleading checks.
   - (a) No prompt previously specified G4R-P model construction (model.py says “reserved for EP7,” but the original EP7 omitted it), although EP8 requires it. Placebo rows lack anchors and would fail the existing add_edges check. EP7 Section 0 specifies construction and the gate.
   - (b) With u and U initialized to zero, the chain rule gives an initial encoder gradient of exactly 0, as explained in EP6. A gradient audit requiring nonzero gradients for all parameters would produce a false alarm for G4R-A. The expected behavior is now specified.
   - (c) Checkpoint binding and support must cover the additional identities of attribute profiles (attribute manifest, selected bits and Aπ permutation audit).

**Changes in r14 relative to r13** (following review of EP5 outputs. EP5 ran under r12, without the r13 additions to EP5 Section 0.)
1. Each completed component of EP5 was verified and accepted.
   - The revision of bit 20 conforms to r12 (natural loop = header + blocks that can reach the tail of the back edge without passing through the header. Remove all back edges from the forward graph). Independent checks confirmed that edge_keys were unchanged in both tasks, only column 20 changed, and the new set of positive entries was a subset of the previous set (311 → 61 and 322 → 68), all on DATA_DEF_USE. There were 0 self-loops, so the user-approved exception for self-dependencies was never triggered.
   - All 24/25 cases of “bit 20 = 1 but ctx_in_loop = 0” were outermost for/while headers (the `--i`/`i++` update reaches the condition only via a back edge). The frozen loop.bound describes only loops enclosing the node and excludes the loop for which the node itself is the header. The result is therefore correct. The r12 statement “expected 0” does not apply to loop headers. The user approved retaining these cases, and the decision was accepted.
   - The bits that were always 0 (6, 14, 33 and 38) entered the core (46 → 50). The context remained unchanged. There were no other core changes.
   - The anonymization adapter translates only via “occurrence location → declaration → new name” and raises an error for any ambiguity. Both user-approved extensions are narrowly scoped, covered by counterexample tests and accepted. State variable initializers are treated as callables, consistent with frozen L2. An end_if inherits identity only when its unique neg_next parent has an exact if AST anchor and the original text matches. For every renamed file, the gate strictly requires identical edge sets and row-by-row agreement across all 74 bits.
   - The initial topology failure arose from incorrectly comparing a feature_view fingerprint with a historical store fingerprint. After the original store algorithm was reinstated, the stored fingerprints for both tasks matched the recomputed values. The file SHAs already matched. The correction was appropriate.
   - Both placebo implementations meet the specification. G4R-P performs double-edge swaps within (file, source type, relation, destination type) groups, preserves each node's degree exactly and reports groups where swaps are impossible. G4R-Aπ permutes entire rows within relations, preserving the multiset exactly.
2. Complete the following additions in EP6 Section 0 before proceeding to any other section of EP6.
   - (a) Two r13 requirements remain outstanding, inclusion of fallback in MOD_APPLY and use of the frozen sink for DATA_DEF_USE parameter entries. The user confirmed that EP5 had been committed before r13 was issued. The baseline changes to ep5_v1/attributes, which already incorporates the bit 20 and all-0 rules.
   - (b) The anonymization gate has limited coverage. Quantify it and add targeted tests. The 30/24 files actually renamed contain only 5171/31372 and 3158/21830 attribute rows (approximately 16%/14%) and just 3/364 and 3/… library-call CALL_SITE rows. Fallback files mainly involve ERC20 overloading/hidden members and import/assembly, precisely where using-for library resolution occurs. This reflects a limitation of the frozen 8G anonymizer. EdgeSem is functioning as intended. Retain the gate, avoid claims of universal name independence, report coverage by relation and directly test the name independence of library resolution with synthetic fixtures.
   - (c) The permuted_attrs.npz produced by EP5 is based on ep5_v1 attributes. Once attributes are recomputed, it serves only as a historical diagnostic. For EP7–EP9, regenerate permutations at training time using the constructor seed.
3. Textual correction. The EP8 analysis line incorrectly stated H1 as “G4R − G3R.” It now follows the definition in Section 3.6 (G4R − G3R-T and G4R − G4R-P).

**Changes in r13 relative to r12** (itemized review of issues encountered during EP4 execution and their resolution)
1. Findings by item
   - (a) Mixed-ID digest failure (attempt1). The resolution correctly changed only digest serialization.
   - (b) Empty target dfg for i++ in a for header (attempt2). The handling was correct. All 44 cases involved for → update_expression and local variables, and dfg was indeed empty. Because the source is a for node, def_kind is unknown and unk_dfg is set, accurately reflecting the available evidence.
   - (c) Taking the union of multiple sources of evidence for var_kind/value_shape is correct. In practice, var_kind was never multi-hot. On 328/869 DATA_DEF_USE edges, value_shape was multi-hot because one parameter-entry edge carried multiple parameters. State edges were never multi-hot.
   - (d) Encoding uncovered unknowns as 0 and recording each edge is correct and has limited impact (22 return_handling cases and 0 fn_summary cases). The only substantial issue concerns bit 61 (a context bit). Without a pragma upper bound, the analysis cannot determine which side of version 0.8 applies, affecting 2274/1605 data edges. Report the pragma distribution.
   - (e) Restricting use_context to exact dfg.to matches had a **wider impact than estimated at approval**. Among DATA_DEF_USE edges, 1989/3469 (57%) and 3167/3923 (81%) lacked dfg.to, including 1942/3118 from parameter entries. Function nodes lack a dfg group, so the frozen _bind_layers never records to for them. Consequently, all data edges carrying parameters into calls, conditions or arithmetic lose bits 22–29 and 37–40, affecting central patterns such as `withdraw(uint amount) { msg.sender.call.value(amount)(); }`. The sink recorded by frozen NodeSem is already `sem.sink(destination_node, sealed_symbol)`. It depends only on the destination statement and the declaration identity of the sealed symbol. The attrs module has already reconstructed that exact symbol for var_kind. Calling the same frozen function with the same inputs on these edges introduces no invented context. Add this requirement to EP5 Section 0 and impose a consistency gate requiring exact agreement between each recomputed result and the record for every edge with an existing dfg.to. This change revises the “do not supplement parameter entries” clause of item 2 of the user's approval (call_3ed2…). Explain it to the user and obtain confirmation before execution.
   - (f) MOD_APPLY for the contract task fell from 528→527. Codex followed the EP2 specification restricting coverage to function/constructor, but the specification itself was flawed. The frozen guard analysis also computes modifier guards for fallback_receive_definition. F4 GUARDS already includes the modifier guard for that fallback (1 case in access_control_contract), whereas MOD_APPLY excludes it. The two relations are thus inconsistent. Modified fallback/receive functions are common after version 0.6, and generalization across seven categories also requires coverage. Include fallback_receive_definition.
   - (g) Development test failures involving selectors, fixtures and related issues all originated in test code. The frozen analyzer remained unchanged. All 238 tests ultimately passed, and the resolution was accepted.
2. Item (f) changes build_f4.py, requiring F4 to be rebuilt as f4_v2. Item (e), bit 20 and the all-0 rule require attribute recomputation in ep5_v1. Define mandatory conditions separately for each permitted scope of change (see EP5 Section 0).

**Changes in r12 relative to r11** (following review of EP4 outputs)
1. Most of EP4 was accepted. Independent checks confirmed that node-task edges remained byte-for-byte unchanged after generalizing F4. The contract-task smoke checks produced 10274/8165 guard records, matching EP0 with 100% mapping. Recomputing GUARDS bits 43–54 from F4 evidence for 6921/4502 rows yielded 0 differences. CALL_SITE bit 73 also showed 0 differences. The WRITES_STATE distributions of write modes and write operations were internally consistent (1028 mapping-type cases corresponding to 972 indexed writes, with no other or mixed cases). My independent implementation of the endpoint test reproduced the exact core membership in selection.json. Only the merged labels for 32/35/36 differed, with core for one task and undetermined for the other. Both retained these bits in the core. The three user-approved adjustments (union of multiple sources of evidence for var_kind/value_shape, encoding uncovered unknown sources as 0 with per-edge records, and deriving var_kind for the i++ target in a for header from the sealed L1 symbol) and the responses to two failures were correct. Frozen facts remained unchanged.
2. An implementation error affected bit 20, def_loop_carried. The attr_sources.carried function required only “the existence of a path through a back edge.” Consequently, it set the bit to 1 for any data edge from an earlier definition to a later use within a loop body, as well as for definitions before a loop with uses after it. In both tasks, all DATA_DEF_USE edges with destinations inside loops (204/215 edges) had value 1, and 107/107 additional edges with destinations outside loops also had value 1. The sole positive test case was i++ → i < n. The bit effectively captured proximity to a loop rather than a loop-carried dependence. The original phrase “the path traverses a back edge” in Section 3.3 was ambiguous. Revision r12 supplies a precise definition (see Section 3.3). Correct and recompute this bit in EP5 Section 0.
3. I revised my own r4 rule that “bits equal to 0 in both node tasks are excluded from the core.” This excluded bits 6, 14, 33 and 38 (where 38 = call_delegatecall). They have no examples in the two local tasks but may occur among the seven server categories, including unchecked low-level calls and access control. The core cannot change after the EP9 freeze, so the r4 rule would permanently exclude them, violating the D3 generality requirement for seven categories. Input columns consisting entirely of 0 values affect neither encoder outputs nor gradients, so retaining them leaves local results unchanged. Under the revised rule, candidate bits that are always 0 (except bit 15) remain in the core and are marked no_local_support. This revision addresses generality alone and is independent of outcomes, labels, models and the shape of bit distributions.
4. Section 3.3 originally listed “data edges” as applicable to bits 22–26. In the frozen facts, only DATA_DEF_USE has a sink in dfg.to. READS_STATE, WRITES_STATE and ENV_FLOW have no sink source. Restrict applicability to DATA_DEF_USE. For other data edges, a value of 0 for these bits means “inapplicable.” Record only source_gaps and do not mark unknown. Bits 27–29 and 37–40 can likewise differ from 0 only on DATA_DEF_USE.
5. Retain the following known issues as documented limitations without changing the rules. (a) Bits 46, 50, 51 and 53 are 100% constant on eligible source nodes, but the eligible count is < 30, so they remain in the core under the preregistered rule. Locally they behave almost like source endpoint properties. Account for this when interpreting gains of G4R-A over G4R. The G4R-Aπ placebo helps control for this effect. (b) Of bits 43–48, only 47 can be set on MOD_APPLY because the frozen _modifiers always records kind as modifier. This bit is therefore constant for the relation. (c) The semantic CFG does not support functions with modifiers or synthetic nodes such as end_if. Consequently, unk_cfg occurs on 100% of end_if and approximately 16–21% of next_line cases.
6. The EP5 name-invariance gate faces a predictable obstacle in the EP4 code. Both declaration_shape and DATA_DEF_USE symbol lookup use exact joins on original names in the sealed L1/L2 evidence, and extract_source also verifies the source SHA. Running directly on anonymized source would necessarily fail. EP5 Section 1 adds a requirement for an evidence translation adapter.

**Changes in r11 relative to r10** (following review of EP3 outputs)
1. EP3 was verified and accepted. Independent verification without Codex's ep3_verify checked all 6956/4537 guard evidence records for both tasks individually by anchor. For require, early_exit and internal_check, every source statement ended before the destination. For if_branch and loop_cond, every source strictly contained the destination. All 616/715 modifier records satisfied the condition “the invocation occurs in some function F, the destination lies within F, and the source lies within a modifier targeted by a MOD_APPLY edge from F.” All loop_cond operand lists were empty. The top-level kind agreed with the evidence, with 0 anomalies. Per-file counts reproduced RECON (71/71 and 57/57). Mapping reached 100% for both non-modifier and modifier records. All 35 duplicates removed were internal_check records. The frozen resolve_identifier classified all 9 unresolved modifier_invocation cases as contract_declaration (base constructor calls). All 12 unknown destinations were within those constructors. EP2 rows matched individually. Added parameters totaled 42/46 rows × 4104 × 2 layers = 344,736/377,568, matching the probe. Codex correctly handled both recorded development issues (switching the descriptive query to resolve_identifier and explicit user-approved EP2 archive loading) without affecting any edges.
2. A newly identified structural defect leaves EP3 data unaffected. The build_f4.build_task function currently invokes the EP2 archive loader and ep0_v1 census unconditionally, restricting execution to the two node tasks. Contract tasks and the five server-stage categories would all fail, violating the D3 generality requirement for seven categories and preventing reuse of the builder frozen at EP9. Since EP4 attribute artifacts will bind the F4 manifest, correct the defect in EP4 Section 0 before generating attributes.
3. EP4 adds three rules that could be specified precisely only after EP3, covering the source of MOD_APPLY guard bits, the criterion for unk_guard, and the mapping table from raw operand_classes to bits 49–54.

**Changes in r10 relative to r9** (following review of EP2 outputs)
1. EP2 was checked item by item and accepted. Both corrections in Section 0 conform to the specification (`_using_resolve` requires a unique match satisfying “parameter count = argument count + 1 and canonical type of the first parameter = receiver type.” Outer calls involving call_option are classified as address_builtin/call_option and generate no targets). EP0e candidate-set recall increased from 312→334/347 (a correction made after observing the results, reported descriptively only). There were 0 bindings outside the candidate set. In EP0d, all 558/552 resolved calls remained unchanged.
2. Edge construction was reviewed individually as well as in aggregate. Under the frozen `regions()`, the statement regions to which CALL_SITE events belong do not overlap (if/while/do_while own only the condition, and for owns only init/cond/update). For all 3830/3332 assigned call events, the owning statement contains the call. The 4/10 calls outside any statement occur in state variable initializers and modifier arguments (`LogFile(0x…)`, `sha3(msg.data)`, etc.). None generates an internal target. From EP0d, all 360/354 projected call edges were retained. All 210/210 added edges are library calls. The 8/8 edges supported by multiple pieces of evidence represent repeated calls from the same statement to the same definition (e.g., `a.add(b).add(c)` and recursive `fib(n-1)+fib(n-2)`), with consistent evidence kind. Both sets of 2/2 not_in_graph cases involve calls in arguments to emit statements (emit statements are not graph nodes). The MOD_APPLY counts of 178/195 match EP0 Section 4 exactly. All 9/9 unresolved cases occur in constructor headers, with spans including arguments. They are likely base constructor calls and will be described further in EP3. Counts for each canonical relation match the jsonl records exactly (12 new rows per task). The 3 failures in builder_tests.log predate the MultiDiGraph correction. After correction, builder_tests_multigraph passed 17/17 tests. The SHA values for build_f4.py and call_resolve.py in the manifest match the committed versions.
3. The EP3 specification was tightened to conform to the frozen code. Targets are restricted to graph nodes of type STATEMENTS. The correspondence between modifier records and guard_source is defined in a verifiable form. All evidence for the same edge is retained (multiple require statements in internal_check share the same _anchor). EP3 retains the original frozen operand_classes values (e.g., msg.sender rather than caller_identity), with mapping deferred to EP4. Additional requirements include GUARDS role checks in add_edges, row-by-row regression checks of EP2 rows, reproduction of RECON record counts, and the same model acceptance criteria as in EP2.
4. In the EP4 tests, `len(EDGE_FEATURE_NAMES) == 68` was a remnant from before r5 and has been corrected to 74. EP4 explicitly requires taking the union of all evidence for the same GUARDS edge.

**Changes in r9 relative to r8** (after review of EP1 outputs)
1. EP1 was reviewed line by line and accepted. The typed forward key `(A,e,B)` is copied from G3R’s `(A,e,B)`. The key `(B,REV_e,A)` is copied from the G3R key `(B,e,A)` that carries these reflected edges (`(A,e,A)` when both endpoints have the same type), consistent with the actual merging behavior of reflect_graph. The Xavier bounds for new relation rows match the fan calculation of `nn.init.xavier_uniform_` on a `[R,H,d_k,d_k]` tensor (using R from the anchor model to keep new rows on the same scale as copied rows, as documented in the file header). relation_pri is 1. The global RNG state is not advanced. G3R is bitwise equivalent to the frozen implementation on two folds. The relation counts for G3R-T (212→220, 234) agree with EP0. The only development correction concerned the if_true/if_false aliases and was justified. All three regression suites passed with 149/1353/2653 tests. Changes were confined to scripts/edge_sem and record documents.
2. The user instructed us to “refine EP0 first.” Both consistency corrections from r8 item 4 were moved forward to EP2 Section 0, to be completed before any edge construction and reported separately (recalculate recall on the EP0e candidate set, flag the correction as having been made after observing the results, and preserve the historical EP0e threshold decision).
3. A newly identified downstream gap lies outside EP1. In the frozen training path, `benchmark_v2/support.py::support()` (line 40) calls DFG materialize with `model.dfg_profile` to generate registration support and relation counts. `gradient_audit` uses these to check the model. The typed model records its dfg_profile as "G3R" (the anchor source). If EP7 uses frozen support directly, it will obtain the G3R relation table. `validate_registration(deep=False)` will raise an explicit schema mismatch error. EP7 therefore requires local support/gradient_audit and executor dispatch in addition to checkpoint handling. These requirements have been added to EP7.
4. In EP1, the path in model.py that accepts E1 edges (working graph) has yet to run with actual E1 edges. EP2 adds acceptance criteria. G4R with an empty E1 edge set must be bitwise identical to G3R-T. With E1 edges present, construction and deep validation must succeed, and all E1 relation rows must originate from name-based seeds.

**Changes in r8 relative to r7** (after review of EP0e outputs)
1. The EP0e implementation was checked and accepted. `_using_resolve` agrees with lines 226–244 of the frozen `_using_callable`, apart from the approved `using … for *` exception (the frozen code compares the literal `*` with a type name, which can never match. The exception occurred 0 times in the actual corpus). `receiver_type` relies only on parenthesis structure, declarations, and unshadowed built-in names, returning None when it cannot confirm a type. There were 0 bindings outside the candidate set. All calls resolved in EP0d remained unchanged. Each of the 1182 using calls with identifier/array receivers matched the frozen function. Both EP0d acceptance criteria were still met.
2. Review of the full distribution beyond the acceptance thresholds found no remaining major class of unknown cases that would yield internal targets. In the reentrancy task, 353 unknown cases (unsupported_callee_shape) were outer low-level calls `x.call.value(v)()` themselves (the callee is a call_option invocation). These affect only classification, leaving CALL_SITE unchanged. The remaining cases are external interface conversion calls, array push operations, and the 35 residual library calls described below.
3. EP0e missed the threshold with 312/347 = 89.91% (short by 1 call). Codex correctly refrained from rounding up or broadening the rule. Of the 35 residual cases, 18 stem from an inconsistency in my specification. Candidate membership requires uniqueness by “method name + parameter count,” whereas the frozen using rule requires a “unique method name.” This necessarily fails for overloaded library methods sharing a name (e.g., sub with and without an error message).
4. Decision (proposed, pending user confirmation). Under the stopping rule proposed in the previous round, there will be no further EP0 iterations for call resolution. Record EP0e as “threshold missed by 1 call, accepted as a measured limitation,” and document the 89.91% library call recall among the limitations. Prespecify two consistency corrections in EP2 and report their effects separately without retrospectively claiming that the threshold was met. (a) As with bare calls, when the method name is ambiguous in using-for matching, disambiguate only if the argument count yields a unique match (consistent with the approved overload_arity rule). (b) When an outer call has a call_option invocation as its callee, classify it as address_builtin (a low-level call) based on the call_option receiver and generate no target. The remaining 17 cases (6 qualified struct type names, 8 dependent on unresolved external return types or inner overloads, 2 anomalous syntactic attachments, and 1 unconfirmed declaration) remain unknown.
5. EP1 is independent of call resolution and may begin. User confirmation of item 4 is a prerequisite only for EP2.

**Changes in r7 relative to r6** (after review of EP0d outputs)
1. EP0d was checked and accepted. `_resolve_callee` matches lines 189–205 of the frozen `resolve_callable` line by line, with 6707 equivalent bindings. Handling compound callees confirmed 40/35 call expressions and 38/39 reference edges. Both thresholds were met (coverage 257/259 and 266/268, undetermined 6.18% and 5.22%). The user-approved receiver adaptation (used only for address_builtin classification) is semantically correct. `!msg.sender.send(v)` means `!(msg.sender.send(v))`.
2. A newly identified gap undetectable by the thresholds concerns receiver types in using-for library function calls. The frozen `_using_callable` (facts_ast.py, lines 214–243) accepts only identifiers and array subscripts as receivers. Mapping subscripts (`balances[msg.sender].sub(x)`), parenthesized expressions (`(20 * a).div(100)`), chained library calls (`a.mul(b).div(c)`), struct members, and similar forms all lack a resolved type and become unknown. Among raw_calls in ep0d_v1 with reason = receiver_or_member_not_confirmed, the method names add/sub/mul/div/mod/pow alone account for 221 calls (23 files, identical across both tasks), compared with only 154/140 resolved library calls. The authors’ HCG does not connect library calls, so neither the internal_call reference set nor the thresholds detect this gap. These calls provide precisely the evidence needed for the arithmetic category. The gap must be addressed before EP2.
3. The same unknown pool also contains 353/338 intermediate `x.call.value(v)` / `.gas(g)` calls and 27/19 calls such as `abi.encodePacked`. These should yield no targets, but must be classified as call_option and builtin, respectively, to prevent unknown cases from obscuring genuine gaps.
4. Added EP0e (read-only analysis plus changes to call_resolve.py), to be completed before EP1.

**Changes in r6 relative to r5** (after reviewing EP0c outputs by joining ep0b_v1/calls_refined_* and ep0c_v1/calls_*.rough_comparison edge by edge on (file, source_node, target_node, edge_key))
1. EP0c correctly stopped under the r5 criteria. Coverage of 219/221 and 227/229 passed, but undetermined counts of 54/221 (24.4%) and 53/229 (23.1%) exceeded 20%.
2. Compound callees account for most undetermined cases. The frozen grammar parses calls such as `!isInvestExpired(user)` and `x >= y + findOnePercent(y)` as call_expression(function = unary/binary_expression, …), causing frozen `resolve_callable` to return None (38 reentrancy edges and 39 access control edges). The frozen fact pipeline itself uses `AstSemantics._postfix` to recover the actual callee in such calls (`facts_ast.py`, line 281, `_call`). Using the same `_postfix` result in EdgeSem to resolve targets therefore follows the frozen semantics without introducing a new heuristic. See EP0d for the changes.
3. Correction to the preliminary classification at the beginning of r5. In r5, edges labeled conversion_new_or_wrapper by EP0b were counted as “casts to external contract types or new calls” (33/34). In fact, 38/39 of these were internal calls with the compound callees described above, 2 had been confirmed as internal calls, and only 6/6 were confirmed as external conversions/new calls. Under the strict classification, internal_call edges in the authors’ HCG classified as noninternal total 76 + 99 + 6 = 181 (reentrancy) and 76 + 219 + 6 = 301 (access control). Within these counts, no_expression indicates only that no expression could be found and does not establish an error. The conclusion that “HCG links edges by function name” still holds (99/219 address built-in transfer/send edges were linked to functions of the same name). The r5 counts of 208/329 were my classification error. This correction supersedes them.
4. The thresholds remain unchanged (coverage ≥ 80%, undetermined ≤ 20%). EP0d recalculates the results in a new batch.

**Changes in r5 relative to r4** (after review of EP0b outputs, with figures from an edge-by-edge review of ep0b_v1/calls_refined_*.json)
1. The reference set for the CALL_SITE criterion is invalid. EP0b correctly stopped under the preregistered threshold (coverage 45.88% / 38.25%). Individual inspection of uncovered internal_call edges revealed that the authors’ HCG constructs internal_call edges by function name. In the reentrancy node task, of 464 edges, at least 208 were not internal calls. For 76 edges, no corresponding call expression could be found in the caller function. For 99 edges, address built-ins `msg.sender.transfer(x)`/`x.send(v)` were linked to identically named ERC20 `transfer` functions. Another 33 were calls involving external contracts, such as `ERC20Interface(addr).transfer(...)` and `new T(...)`. In the access control node task, of 591 edges, at least 329 fell into the same categories (76/219/34). Treating these edges as “expected internal calls” in recall calculation measures agreement with the authors’ name-matching errors. The threshold itself (80%) remains unchanged. The revised reference set comprises “internal_call edges confirmed by type resolution to be internal calls” (EP0c). This definition changed after the results were observed. Document the rationale and evidence in RECON Section 10 without adjusting the threshold.
2. Under this preliminary classification, the gaps for genuine internal calls comprise library calls 38/27, overloads 18/18, super 2/2, modifier-related cases 10/8, and bindings to different declarations 7/7. Current CALL_SITE coverage of genuine internal calls is approximately 178/253 (70.4%) and 197/259 (76.1%).
3. Expand CALL_SITE coverage to include edges for library function calls (internal jumps in the EVM, with libraries such as SafeMath providing evidence for the arithmetic category), same-name overloads uniquely matched by argument count, and calls originating from statements in modifier bodies (modifier invocations themselves remain represented by MOD_APPLY). Add attribute bit 73 `call_to_library` as a core candidate subject to the endpoint test. The vector length is 74.
4. Added EP0c (read-only analysis plus one production module, call_resolve.py). Before EP1, complete the measurements for items 1–3.
5. The remaining EP0b results were checked and accepted. guard_source.py matches the frozen `_modifiers` line by line, and `_lexical` has no audit or cache side effects. Mapping of inner modifier anchors reached 100%. Attribute source feasibility (type resolution 89.6–99.0%, unknown def_kind approximately 1%) supports EP4.

**Changes in r4 relative to r3** (after review of EP0 outputs, with each item checked against code or ep0_v1 artifacts)
1. Modifier guard sources (EP0 D-01, verified). Lines 380–381 of `facts_guards._modifiers` use `invocation` as the anchor for `_guard`. Consequently, for 616/715 modifier guard records, `_anchor` is the `modifier_invocation` in the function header rather than the guard statement in the modifier body. The description in r1–r3 Section 1.5 was incorrect. An EdgeSem-local read-only resolver will reproduce the resolution performed by `_modifiers` and use the inner guard anchor returned by `_lexical(holes[0], modifier)` (the require/if statement in the modifier body) as the GUARDS source node (3.2, EP0b, EP3). HCG includes modifier body statements (the reentrancy node task contains 55 next_line edges from modifier_definition→expression_statement).
2. CALL_SITE coverage gap (new, unchecked in EP0). The reentrancy node task HCG contains 464 function-level internal_call edges, compared with only 182 uniquely resolved statement-level internal calls (plus 13 overloads and 3 super calls). EP0b checks each internal_call edge for a corresponding CALL_SITE and classifies gaps before proceeding to EP2.
3. Binding adaptation (D-02, verified). Both validate_registration in EP1 and checkpoint binding in EP7 require local EdgeSem implementations. Changing the profile string alone is insufficient.
4. Attribute sources (D-03/D-04, verified). Change var_kind to {local, parameter, return_var, other} (state and environment are determined by the relation type and invariant within a relation). Obtain value_shape from the type after resolving the variable declaration in the target statement. Derive def_kind and write_op from the AST form and operator of the defining statement. Reassign bits 30–33 to write_access {plain, indexed, member, other} (AST form of the written lvalue). The declared type remains represented by value_shape. Use bit 21 only for DATA_DEF_USE. Disable bit 15 because it has no source. Exclude bits that are always 0 from the core.
5. `facts_ast.shape()` uses `startswith("address")` on type names. User-defined types such as addressBook are classified as address under their original names and as struct_contract after anonymization, violating name invariance. An EdgeSem-local wrapper classifies a type as address only when its name is exactly address or address payable.
6. The learning rates in §1.4 apply to contract tasks (D-06, verified). Node tasks use initial_lr 0.0002, max_lr 0.005, and div_factor 25. Execution must always follow the sealed configuration for each task.
7. Added EP0b (read-only). Complete measurements for items 1 and 2 before proceeding to EP1.

**Changes in r3 relative to r2** (independent review of r2, with all of r2’s 11 revisions and the measurements in items 6 and 7 confirmed by recomputation from sealed facts)
1. The endpoint test now asks “Whenever a 1 occurs, is the bit invariably 1?” Under the r2 formulation, sparse bits that are 0 almost everywhere (e.g., def_loop_carried) would be “constant” at every node and would all be removed from the core. Restricting the analysis to nodes with at least 2 edges of the same relation also left very few eligible nodes. See 3.3 for the new rule. EP4 was updated accordingly.
2. Specify the initialization bound for relation rows without a source. For `xavier_uniform_` on `[R, H, d_k, d_k]`, fan_out = R·d_k², so the bound varies with the number of relations R (R=30 gives 0.025, R=60 gives 0.019). Always calculate the bound using R from the corresponding anchor model (G3R) layer so that new and copied rows share a scale. In PyTorch 1.8.1, `xavier_uniform_` and `uniform_` do not accept a generator. Apply a linear transformation to `torch.rand(shape, generator=g)` to obtain values in [−b, b].
3. Correct the figures in r2 item 9. The value 0.26 applies to contract tasks (max_lr = 0.01). E-A and E-B run only node tasks (max_lr = 0.005). Over 50 steps, the cumulative step size is approximately 0.12, while at the current stopping points (epochs 18–37) it is approximately 0.05–0.11. The conclusion is unchanged.

**Changes in r2 relative to r1** (independent review of the 11 issues raised in the final message of the “Mando-LLM node-augmentation scheme” conversation, with each revision checked against code or sealed data. Measurements showed that items 6 and 9 were unsupported or overstated, so they were only documented or narrowed in scope.)
1. Shared parameter copying. `copy_common_layer_parameters` requires all relation keys of the anchor model to be present in the new model. In typed mode, reflected `(B, e, A)` keys disappear, triggering an error. The function also fills new relation rows with 0 (`relation_pri` with 1), contradicting “initialization with name-based seeds.” Replace it with a dedicated mapping and copying function in edge_sem (EP1).
2. Sparse relation sharing was never integrated into `HGTLayer` (one parameter row per relation key). Omit it in the local phase, set `min_edges = 0`, and report counts only.
3. Compare name invariance in graph node space. `anon_binding.replace_spans` replaces names with `vN` strings of different lengths, so byte anchors necessarily shift.
4. Correct the statistical test to the two-sided Wilcoxon test with zsplit actually used in `experiment/stats.py`. For each joint hypothesis, take the larger of the two p-values, then apply Holm adjustment to H1 and H2.
5. Change H1 to G4R versus G3R-T (previously G3R) to eliminate confounding from direction correction. Change G3R-A to G3R-TA (built on G3R-T).
6. GUARDS fan-out. Measurements of sealed facts yielded approximately 1.0 guard record per statement (reentrancy_node 6956/6635, access_control_node 4537/4664, maximum 13), posing no problem. Retain “guard → all guarded statements” because connecting only sensitive statements would omit statements protected by arithmetic bounds checks.
7. Add 5 unknown bits (unk_cfg, unk_dfg, unk_order, unk_state, unk_guard). In the sealed facts, 5.6–9.6% of statements have unknown order and 6.6–11.4% have unknown dfg. The rule-based baseline excludes statements with unknown guard_status and reports their count.
8. The EP4 endpoint test determines core bits before training. Treat bits constant across all outgoing edges of each source node (or all incoming edges of each target node) as endpoint facts and move them to the context group. Call and callee function bits are expected to move out of the core.
9. Retain only “completion of the annealing phase” as the rationale for P2. Under this protocol, node tasks (max_lr = 0.005) have a cumulative Adam step size over 50 steps of approximately 0.12, versus 0.05–0.11 at the current stopping points (corrected in r3. The original r2 values of 0.26 and 0.11–0.24 apply to contract tasks with max_lr = 0.01). P2 will not substantially change how far zero-initialized parameters can move, nor does it remedy a supposed “inevitable failure of zero initialization.” Add a single-fold pilot in EP7 and report the norms of u and U.
10. User confirmation of D1–D3 must be recorded before EP7. Training must not begin without confirmation.
11. Correct the wording of the sentence on recursive_method_call. Allocate one row of u per relation key.

Usage. In each new session, first paste the shared context from Section 4.1, followed by one prompt. Proceed in this order. EP0 → EP0b → EP0c → EP0d → EP0e → EP1 (before EP2, obtain user confirmation of r8 item 4) → EP2 → EP3 → EP4 → EP5 → EP6 → EP7 → EP8 → EP9. Submit the output of each prompt for review and proceed only after it passes.

---

## 1. Current status (code and data checked item by item on 2026-11-10)

### 1.1 Edge types in the authors’ graphs (the claim that “almost all edges are next” is incorrect)

Training in benchmark v2 uses the authors’ precompiled graphs (DFG v2 profile F0, F3 = F0 + DFG v2 relations). `scripts/DFG/dfg_v2/RECON.md` records the following edge counts for the reentrancy contract task.

| Edge type | Count | Meaning |
|---|---:|---|
| next_line | 10161 | Sequential control flow (including loop back edges) |
| neg_next / pos_next | 1260 / 578 | False branch / true branch |
| end_if | 568 | Branch merge |
| first_next_line | 157 | Function entry → first statement |
| external_call / internal_call | 1589 / 973 | Function → function call (different contracts / same contract) |
| recursive_method_call | 3981 | Contract → function membership edge (count = 3651 functions + 165 constructors + 165 modifiers) |

The repository’s tree-sitter graph builder `process_graphs/.../CFG_solidity.py` does label most edges as `next`. This matters only when rebuilding graphs with that tool, which lies outside this phase.

### 1.2 Loss of directionality

In `sco_models/graph_utils.py::reflect_graph` (lines 426–446), forward and reverse edges are concatenated into the same relation when both endpoint types are identical. When the types differ, reverse edges use the same relation name in `(B, e, A)` and merge with any existing forward relation of that name in the graph. The local patch exempts only `DATA_DEF_USE`. DFG v2’s `model_input.py::materialize` adds `REV_*` for its own four relations. Base edges still pass through `reflect_graph`.

### 1.3 Model path

- The G3R baseline is fixed at `layer_impl="shared_projection"` and `reducer="mean"` (lines 57, 200, and 273 of `experiment/batch_plan.py`), corresponding to `dfg_v2/hgt_layer.py::HGTLayerSharedProjection`.
- `dfg_v2/model.py::_construct` calls `materialize(edge_data(nx), profile)`. The `profile` must be in DFG v2’s `PROFILES`. `validate_registration` calls `materialize` again, compares endpoints individually, and checks `type(layer) is expected_layer`. Consequently, new profiles cannot use `make_model` directly.
- The 8H G0P placebo (`benchmark_v2/runtime_model.py`) provides a directly applicable precedent. It deep-copies a fresh G0 anchor model, replaces the graph data, rebuilds the layers for the new etypes, copies shared parameters using `diagnostics8c/placebo.py::copy_common_layer_parameters` and supplies its own `validate_registration` (delegating to the original function outside G0P). Derived EdgeSem models follow this pattern exactly.
- Views. `benchmark_v2/feature_view.py` replaces only the token arrays. The original-name and N-anon-s views have identical nodes, node order and edges. Edges and edge attributes therefore need to be computed only once on the original graph.

### 1.4 Training protocol (8H)

Use Adam + OneCycle with `schedule_epochs`=50 and `maximum_training_epochs`=50. Node tasks use initial_lr 0.0002, max_lr 0.005 and div_factor 25. Contract tasks use initial_lr 0.0005, max_lr 0.01 and div_factor 20 (r4 correction, see ep0_v1/inputs.json. The sealed configuration for each task governs execution). Other settings are final_div_factor 1, patience 7, delta 0.001, hidden 128, 2 layers, 8 heads, seed=1, 10 folds for node tasks and 5 folds for contract tasks. Each epoch performs one full-graph update. Select best by inner_val loss (`experiments/checkpoint.py::StopMonitor` saves every strictly lower minimum, and patience above 50 effectively disables early stopping). Early stopping halted node tasks at epochs 18–37, leaving the annealing phase largely unexecuted. For node tasks, `experiment/stats.py` applies a two-sided Wilcoxon signed-rank test with zsplit, no continuity correction and mode=auto.

### 1.5 Reusable semantic facts (NodeSem)

- `scripts/node_sem/facts.py::extract(task_id)` returns `StatementFacts` (`facts_schema.py`) for each node. Fields include `external` (call kinds, attached value and return value handling), `state` (reads and writes), `dfg` (kind for defs/uses, sink for to), `order` (before or after an external call), `arith` (operators and unchecked status), `loop`, `function_ctx`, `fn_summary` (function-level state writes, external calls and related information), `env` and `guards`.
- Experimental policy restricts `extract` to `view="original"`. The function `extract_source(source_text, ...)` accepts arbitrary source text and can be used for the name-invariance check.
- Guards. `facts_guards.GuardAnalyzer.for_node(node)` returns guard records with `kind` ∈ {require, if_branch, early_exit, loop_cond, modifier, internal_check}, `operand_classes`, `is_sender_guard` and the internal field `_anchor`. For an ordinary guard, `_anchor` refers to the guard statement or the if/while/for node. For internal_check, `_anchor` refers to the statement calling the helper function within the same function. **For modifier guards, `_anchor` points to the `modifier_invocation` in the function header (lines 380–381 of `_modifiers`). It does not point to the guard statement in the modifier body** (r4 correction). Guard statements in the modifier body appear only in the result of `_lexical(holes[0], modifier)` inside `_modifiers` and are inaccessible externally. GUARDS requires a local read-only EdgeSem resolver to obtain them (3.2).
- `facts_io.load_context(task_id)` reads the 8H plan, the F0/F3 graphs from `graphs_v2_r1/store.json`, source code and L1–L3 evidence, all with SHA verification.
- Modifier resolution statistics are available through `GuardAnalyzer.audit` (modifier_resolved / modifier_unresolved / modifier_inherited).

### 1.6 Outstanding prerequisites for extension to seven categories

The DFG v2 graph store, benchmark v2 (grouped folds, L-audit and anonymization) and NodeSem facts cover only reentrancy and access control. The other five categories (arithmetic, denial of service, front-running, time manipulation and unchecked low-level calls) first require the E-C0 port during the server phase, including anonymization of SolidiFI injection names such as `_intou`, `_tmstmp`, `_TOD` and `_unchk`. EP0–EP9 in this document exclude E-C0.

---

## 2. Decisions

| ID | Decision | Status |
|---|---|---|
| D1 | The primary endpoint uses the original-name view (user decision on 2026-11-11). N-anon-s serves as a preregistered descriptive sensitivity analysis (r16, selected by the user on 2026-11-11) | Confirmed |
| D2 | Training protocol P2 runs all 50 epochs and retains the checkpoint with the lowest inner_val loss. All other settings match 8H. Rerun the G3R baseline under P2 without reusing 8H results. The sole rationale is to complete annealing and avoid model selection near the peak learning rate | Proposed. User confirmation must be documented before EP7 |
| D3 | Generality rule. Freeze the relation list, attribute layout and hyperparameters after EP9. Apply them unchanged to all seven categories without category-specific feature selection or tuning | Proposed. User confirmation must be documented before EP7 |
| D4 | The primary comparison uses S0 node features (anonymized token features from 8H). This phase excludes NodeSem features. Add an S2 arm in the server phase | Decided |
| D5 | The only new relations are MOD_APPLY, CALL_SITE and GUARDS. Exclude edges encoding rules specific to a single vulnerability, such as “state write after an external call” | Decided |
| D6 | Initialize both E3 components (attention bias and additive edge messages) to zero. Do not use multiplicative FiLM | Decided |

---

## 3. EdgeSem v1 design

### 3.1 E0 — Direction

- **Typed reverse edges**. For each base relation `(A, e, B)`, additionally generate `(B, "REV_" + e, A)`. Never merge forward and reverse directions. Mode `merge` calls the original authors’ `reflect_graph` and must match G3R element by element. Mode `typed` introduces the new behavior. Retain the DFG v2 treatment of the four DFG v2 relations and their `REV_*` counterparts.
- **Optional cf_back**. Use dominance in the DFG v2 semantic CFG to identify loop back edges (target dominates source) and relabel the corresponding `next_line` edges as `cf_back`. Do not use line numbers. EP0 counts these edges. If there are fewer than 50 edges per task, leave the option disabled and document the reason.
- **Parameter initialization (r2)**. `HGTLayer` allocates one row of `relation_att`/`relation_msg`/`relation_pri` per relation key. Map parameters from the anchor model (G3R) to the typed model. Copy the typed keys `(A, e, B)` and `(B, REV_e, A)` from the merged keys carrying these edges in G3R. For identical endpoint types, the source key is `(A, e, A)`. For different types, the respective keys are `(A, e, B)` and `(B, e, A)`. Copy DFG v2 relations key by key. Only new relations without a corresponding source in G3R (E1 and their REV_ counterparts) use initialization seeds derived from sha256(canonical key string). Sample att and msg from U(−b, b), where b = sqrt(6 / ((H + R_anchor)·d_k²)) and R_anchor is the number of relations in that anchor layer. This matches the `xavier_uniform_` bound for the anchor layer and keeps new and copied rows on the same scale. Set pri to 1 (r3).
- **Parameter sharing for sparse relations**. Disable sharing during the local phase (`min_edges = 0`, one parameter row per relation key). EP0 reports edge counts by relation. If necessary, design and register sharing separately in the server phase.

### 3.2 E1 — Three new relations, each with REV_

| Relation | Direction | Construction |
|---|---|---|
| MOD_APPLY | Function/constructor definition node → applied modifier definition node | Resolve `modifier_invocation` in the function header using the same rules as `GuardAnalyzer._modifiers`, including inheritance. Count resolution failures and create no edge for them |
| CALL_SITE | Statement node containing an internal call (including statements in modifier bodies) → callee definition node | Under r5, `scripts/edge_sem/call_resolve.py` (EP0c) first uses `AstSemantics.resolve_callable`. Create edges for library function calls. For same-name overloads, create an edge only if the argument count uniquely matches one definition. Exclude calls to external contracts, low-level calls, built-in address transfer/send, `this.f()`, `new`, member calls following type conversion and event emission via emit. All targets must be definition nodes in the same file |
| GUARDS | Node containing the guard condition → protected statement node | Run `GuardAnalyzer.for_node` in process. Map the `_anchor` of each non-modifier guard record exactly to a graph node by AST identity (EP0 mapped 100% of non-modifier records exactly without a “smallest enclosing statement” fallback). For a modifier guard, map the inner anchor supplied by the local EdgeSem resolver (a require/if statement in the modifier body) to the source node and connect it to statements in the modified function. Discard and count unmappable guards. Target all protected statements (approximately 1.0 guard record per statement in the sealed facts, maximum 13), including statements beyond state writes and external calls |

For self-loops and duplicates, retain only one edge per (source, target, relation) and record counts.

### 3.3 E2 — Edge attributes (uint8[74])

The eligibility criteria require an attribute to (1) vary within a relation, (2) describe the relationship between the two endpoints rather than either endpoint alone and (3) be difficult to recover from topology within two HGT layers. Bits 0–54, 68–72 and 73 are **core candidates**. Bits 55–67 constitute the node context group (enabled only for profile G4R-AC). The EP4 endpoint test determines actual core membership before any training (see below). Record the result in `core_indices` in the attrs manifest and freeze it in EP9. Reverse edges copy the corresponding forward vectors.

| Index | Name | Applicable edges | Source |
|---|---|---|---|
| 0 | ctrl_src_dominates_dst | Control edges | Dominator tree of the semantic CFG |
| 1 | ctrl_dst_postdominates_src | Control edges | Postdominator tree of the semantic CFG |
| 2 | ctrl_branch_contains_ext_call | pos_next/neg_next | A statement in the branch has nonempty `external.kinds` |
| 3–6 | var_kind {local, parameter, return_var, other} | DATA_DEF_USE | Map `dfg.uses[].kind` as local→local, parameter→parameter, return→return_var, anything else→other (r4 observed local/parameter/return. The relation type determines state and environment, which no longer occupy separate bits) |
| 7–14 | value_shape {mapping, array, address, integer, bool, bytes_string, struct_contract, other} | DATA_DEF_USE, READS_STATE, WRITES_STATE | Under r4, find identifiers whose text matches the variable in the target statement (source statement for WRITES_STATE). Resolve the declaration with `AstSemantics.root_binding`, obtain `type_name` and call the local EdgeSem function `shape_safe()` (identical to `facts_ast.shape` except that only exact type names address and address payable qualify as address). If the name resolves to multiple declarations in the same statement or cannot be resolved, set all bits to 0 and set unk_dfg |
| 15 | def_weak_update (disabled) | — | EP0 found no strong/weak field in L1 evidence. This bit remains 0 and is excluded from the core. Its index is reserved solely to preserve the numbering of other bits |
| 16–19 | def_kind {assign, compound, decl_or_param, incdec_or_delete} | DATA_DEF_USE | Under r4, use the AST form and operator token of the definition node. Variable declaration statement or function definition (parameter) → decl_or_param, `=` assignment → assign, `+=` `-=` `*=` and similar operators → compound, `++` `--` or delete → incdec_or_delete. For other or indeterminate cases, set all bits to 0 and set unk_dfg |
| 20 | def_loop_carried | DATA_DEF_USE | The exact r12 definition requires a back edge (a → h) whose natural loop (h plus all blocks that can reach a without traversing h) contains blocks for both def and use. In the semantic CFG with all back edges removed, no use block may be reachable from any def block (def can reach use only via the next iteration). If the same statement serves as both def and use (a self-loop) inside a loop, set the bit to 1. A definition before the loop used after it, or a definition inside the loop used outside it, yields 0 |
| 21 | use_path_crosses_ext_call | DATA_DEF_USE | There exists an external call statement x reachable from def such that use is reachable from x in the same function. Under r4 this is inapplicable to READS_STATE, whose source is a state declaration with no defined intrafunction path (context bit 58 represents a read after an external call) |
| 22–26 | use_context {condition, call, arithmetic, state_write_value, return} | DATA_DEF_USE (under r12 other data edges lack a frozen sink source and are inapplicable) | Map `dfg.to[].sink` as guard/loop_bound→condition, call_arg/call_target/call_value/value→call, arith→arithmetic, state_write/state→state_write_value, return→return |
| 27–29 | arith_op {additive, multiplicative, exponent} | Data edges with arithmetic in use_context | `arith.ops` |
| 30–33 | write_access {plain, indexed, member, other} | WRITES_STATE | Under r4, map the AST form of the written lvalue as identifier → plain, array/mapping subscript → indexed, member access → member, anything else → other. Bits 7–14 encode the declared type (`state.writes.shape` gives the root declaration type, not the access mode) |
| 34–36 | write_op {assign, increase, decrease} | WRITES_STATE | Under r4, map operator tokens as `=` → assign, `+=` or `++` → increase, `-=` or `--` → decrease. All other compound operations have all bits set to 0. Classify `x = x + 1` as assign and document this known limitation in the report |
| 37 | call_low_level | Data edges with use_context=call | `external.kinds` ∩ {call, send, delegatecall, staticcall} |
| 38 | call_delegatecall | Same as above | `external.kinds` |
| 39 | call_sends_value | Same as above | `external.value_attached` |
| 40 | call_return_checked | Same as above | `external.return_handling` ∈ {checked_in_require, checked_in_if, assigned_checked} |
| 41 | call_callee_writes_state | CALL_SITE, internal_call, external_call | Callee’s `fn_summary.state_write` |
| 42 | call_callee_external_call | Same as above | Callee’s `fn_summary.external_call` |
| 43–48 | guard_kind {require, if_branch, early_exit, loop_cond, modifier, internal_check} | GUARDS, MOD_APPLY (union of guards in the modifier) | Guard record `kind` |
| 49–54 | guard_operands {caller_identity, block_time, amount_balance, external_result, hash, state} | Same as above | Map `operand_classes` as msg.sender/tx.origin→caller_identity, timestamp/block→block_time, msg.value/balance→amount_balance, external_result, hash, state |
| 55 | ctx_src_is_ext_call | All | Nonempty `external.kinds` at the source node |
| 56 | ctx_dst_is_ext_call | All | Target node |
| 57 | ctx_src_after_ext_call | All | Source node `order.reachable_from_ext_call` |
| 58 | ctx_dst_after_ext_call | All | Target node |
| 59 | ctx_in_loop | All | Target node `loop.bound` ≠ none |
| 60 | ctx_leads_to_exit | Control edges | Target node `syntax` contains exit or return |
| 61 | ctx_unchecked_arith | Data edges | Target node `arith.in_unchecked` or file pragma < 0.8 |
| 62 | ctx_fn_externally_visible | All | Target node `function_ctx.visibility` ∈ {public, external, default} |
| 63 | ctx_call_in_loop | All | Target node `order.ext_call_in_loop` |
| 64–67 | env_kind {caller_identity, value, block_time_number, blockhash} | ENV_FLOW | `code` of the env_source node |
| 68 | unk_cfg | Edges using dominance, postdominance or reachability | The enclosing function falls outside semantic CFG coverage or an endpoint cannot be mapped to the semantic CFG |
| 69 | unk_dfg | Data edges | Either endpoint has `dfg.status` = unknown |
| 70 | unk_order | Edges with bits that use order fields | The relevant endpoint has `order.status` = unknown |
| 71 | unk_state | WRITES_STATE, READS_STATE | The relevant endpoint has `state.status` = unknown |
| 72 | unk_guard | GUARDS, MOD_APPLY and all edges targeting statements with unknown guard_status | `guard_status` = unknown |
| 73 | call_to_library | CALL_SITE | Under r5, resolve_call returns kind = library (core candidate subject to the endpoint test) |

**Unknown values (r2)**. If a fact required by a bit is unknown, write 0 to that bit and 1 to the corresponding unk bit. Rule-based baselines must never treat unknown as false. The baseline “state writes with no incoming caller_identity GUARDS edge” excludes statements with unknown guard_status and reports the number excluded. In the sealed facts, order is unknown for approximately 5.6–9.6% of statements, dfg for approximately 6.6–11.4% and guard for 12 statements per task.

**Endpoint test (r3, performed in EP4 before training)**. Determine whether a core candidate bit b merely represents a property of one endpoint. For each applicable relation r and each side (outgoing r edges per source node and incoming r edges per target node), a node qualifies if it has at least 2 r edges on that side and at least one has b = 1. A constant node is a qualifying node whose r edges all have b = 1. Sum qualifying and constant counts separately across relations, pooling node counts to compute the constant proportion on each side. If either side has ≥ 30 qualifying nodes and a constant proportion ≥ 99%, classify b as an endpoint fact and move it to the context group. If both sides have < 30 qualifying nodes, retain b in the core, mark it “undetermined” and list it in the report. The thresholds of 99% and 30 are registered now and must not be adjusted in response to results. The test asks only whether a bit is always 1 when a 1 occurs, because sparse bits that are 0 almost everywhere appear “constant” at every node and the r2 formulation would misclassify them all as endpoint properties. Call bits (37–42) and guard operand bits (49–54) are expected to move out of the core. Guard kind bits (43–48) may remain because the same `require` in a modifier is classified as require for statements inside that modifier and modifier for statements in the modified function. Unknown bits (68–72) are exempt from endpoint testing. Each unknown bit joins the group of the bits it qualifies, or both groups if those bits span both. Bit 15 is disabled and excluded from the core. Other candidates equal to 0 on every edge in both node tasks remain in the core with the label no_local_support (r12 revision of r4. These bits affect no local output but must remain available for all seven categories on the server).

All bits on `recursive_method_call` edges are 0. For every other edge type, populate only the bits for which it appears in the “Applicable edges” column and set the rest to 0. Store the names in the constant `EDGE_FEATURE_NAMES` (length 74). The endpoint test determines the core index list `core_indices`, which must not be hard-coded. No bit computation may read identifier spellings.

### 3.4 E3 — Edge-aware layer

For `EdgeAwareHGTLayer(HGTLayerSharedProjection)`, record the SHA256 digests of the source files `scripts/DFG/dfg_v2/hgt_layer.py` and `sco_models/model_hgt.py` in the file header and verify them at import time.

- Use one shared encoder per model across all layers. Compute `φ_e = W2·GELU(W1·a_e)` once per relation per forward pass. Convert a_e from uint8 to float and select only `core_indices` (also include the context group for G4R-AC). Use hidden dimension 32, output dimension 16 and dropout 0.1.
- For each relation r in each layer, compute attention `s̃_e = s_e + u_rᵀ φ_e` (u_r has shape 16×heads, one unshared row per relation key). Add the bias before `edge_softmax`. Compute the message `m_e = α̃_e · (v_src W_r^MSG + U_{f(r)} φ_e)`, sharing U within each relation family (control, call, data, guard, structure), with mapping 16 → heads×d_k.
- Initialize u_r and U entirely to zero. Use default initialization for W1 and W2, which have no effect on the output under this zero initialization.
- Replace the original `fn.u_mul_e('v_%d', 't', 'm')` with `apply_edges` to compute `m` per edge, followed by `multi_update_all({etype: (fn.copy_e('m','m'), fn.sum('m','t'))}, cross_reducer='mean')`. Keep shared projection, residual connections, dropout and LayerNorm identical to the parent class line by line.
- Acceptance criteria. When edge features are disabled, invoke the parent forward method and require bitwise identity. When enabled at initialization, require a maximum absolute output difference of ≤ 1e-6 from the parent class.

### 3.5 Profiles

| Profile | Specification |
|---|---|
| G3R | DFG v2 baseline (merge), rerun under P2 |
| G3R-T | G3R + typed reverse edges (+ cf_back if enabled) |
| G4R | G3R-T + MOD_APPLY, CALL_SITE, GUARDS |
| G4R-P | G4R with edges of the three new relations replaced by random edges of the same types and counts, preserving degrees by file and (source type, target type) with a fixed seed |
| G4R-A | G4R + E2 core + E3 |
| G4R-Aπ | G4R-A with attribute vectors randomly permuted among edges of the same relation using a fixed seed |
| G4R-AC | G4R-A + node context group (server phase) |
| G3R-TA | G3R-T + E2 core + E3 (existing relations only, with typed directions) |

### 3.6 Experiments and statistical analysis

| Phase | Location | Profiles | Tasks | Number of fits |
|---|---|---|---|---:|
| E-A | Local | G3R, G3R-T, G4R, G4R-P | reentrancy_node, access_control_node | 80 |
| E-B | Local | G4R-A, G4R-Aπ, G3R-TA | Same as above | 60 |
| E-C0 | Server | Data port (see 1.6) | Five categories | 0 |
| E-C | Server | G3R, G3R-T, G4R, G4R-A and both placebos, using S0 and S2 | Seven categories, node and contract tasks, 5 seeds | To be determined after E-B |
| E-D | Server | G4R−r, G4R-A−g, G4R-AC, gating and interpretation | Seven categories | To be determined after E-C |

The primary hypotheses concern reentrancy_node, L-audit, best, BF1 and the original-name view (D1 confirmed by the user on 2026-11-11). Pair results by fold and use the existing two-sided Wilcoxon signed-rank test with zsplit from `experiment/stats.py`, as in 8H.
- H1 (new relations). The mean differences G4R − G3R-T and G4R − G4R-P are both positive. The H1 p-value is the larger of the two test p-values.
- H2 (edge attributes). The mean differences G4R-A − G4R and G4R-A − G4R-Aπ are both positive. The H2 p-value is the larger of the two test p-values.
- Apply the Holm correction to the two p-values for H1 and H2 (α = 0.05).
- Report G3R-T − G3R (direction correction) and G3R-TA − G3R-T (attributes alone) descriptively as secondary contrasts.
- Anonymized-view sensitivity analysis (r16, selected by the user on 2026-11-11). In the original-name view, SolidiFI identifiers leak labels (8B verification found 99.44/98.97 BF1 for a name-based rule without learning), and G3R is already near the ceiling. Train each E-A and E-B profile on N-anon-s as well, using the same folds, seed, initial values and P2 protocol. Use the same paired statistics to report the corresponding H1/H2 differences and unadjusted p-values. Explicitly label these results as a descriptive sensitivity analysis, exclude them from the Holm family and retain the primary conclusions. If the views yield inconsistent conclusions, report both side by side.

Required descriptive reporting includes access_control_node results, node-level tables for non-SolidiFI positives in both tasks (TP/FP/FN), and a case-level table of persistently missed nodes in scripts/node_sem/artifacts/summary_NS_v1/cases_attempt2/persistent_cases.json (separately flag cases involving modifiers, statement-level calls or unguarded state writes). Also report the rule-based baselines (“state writes with no incoming caller_identity GUARDS edge” and “edges with use_path_crosses_ext_call targeting a state write”), edge counts by relation, peak GPU memory, time per fit and post-training norms of u_r and U in E3.

---

## 4. Codex Prompts

### 4.1 Shared context (paste this section first in every session)

```text
# Shared context (EdgeSem v1)

## Project
Implement edge semantic augmentation (EdgeSem v1) in the private MANDO-LLM repository. Build on DFG v2 (scripts/DFG/dfg_v2, including the benchmark_v2 runner) to add typed reverse edges, three new relations (MOD_APPLY, CALL_SITE, GUARDS), a deterministic attribute vector for each edge and an edge-aware HGT layer to the HCG. Evaluate using the benchmark v2 protocol (P2 training protocol). The full design is in scripts/edge_sem/PROMPTS.md (sections 1–3 cover the design, section 4 contains the individual prompts). Consult it first when questions arise.

Use the working tree /home/zhao/SmartContract/ge-sc-llm-ddg-v11. Before starting for the first time, run
  git fetch origin edge-sem
  git checkout -b edge-sem origin/edge-sem
Make all subsequent commits on edge-sem. Do not push unless the user explicitly requests it. Before starting each prompt, run git pull --ff-only origin edge-sem and read the latest PROMPTS.md.

Configure the WSL environment as follows.
  conda activate mando
  cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
  export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
  export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
Python 3.7.12, PyTorch 1.8.1+cu111, DGL 0.6.1, tree_sitter 0.20.4, RTX 3050 4 GiB.
Code must support Python 3.7. Do not use :=, runtime annotations such as list[str]/dict[str,int], dict | dict, dataclass(slots=...) or match.

## Locations for new code
- Put code in scripts/edge_sem/ (including __init__.py).
- Put tests in scripts/edge_sem/tests/ and fixtures in scripts/edge_sem/tests/fixtures/.
- Write artifacts to scripts/edge_sem/artifacts/<batch-name>/ and reject attempts to overwrite existing directories.
- Append a section to scripts/edge_sem/PROGRESS.md after each prompt covering work completed, file inventory, test commands and results, acceptance figures, outstanding issues and any discrepancies with PROMPTS.md and their resolution. Also append brief records to HANDOVER.md and docs/training_changes_2026-10-07.md. All three files are append-only. Leave existing text unchanged.

## Prohibited modifications and additions
1. Do not change or add any files under scripts/DFG/** (experiment/run.py::_code_refs() enumerates the .py files there, and the 8B/8H seals bind this inventory).
2. Do not change or add any files under scripts/node_sem/** (NodeSem is sealed and may only be imported).
3. Preserve the original authors’ code in process_graphs/**, sco_models/**, node_classifier.py, graph_classifier.py, infer_smart_contract.py and experiments/*.py, including existing local modifications.
4. Preserve all existing artifacts, graphs, labels, folds, feature NPZ files, initial values, checkpoints and plans/seals.
Reuse code through imports, subclassing or composition. If a frozen function’s behavior must change, copy it to scripts/edge_sem, document its source path and original file SHA256 in the header, and add tests demonstrating identical outputs on legacy inputs. Do not monkeypatch frozen modules or rebind bytecode.

## Invariants
- Preserve all nodes, node ordering, node attributes and existing edges of the original graph (F3) exactly. New edges and edge attributes may appear only in in-memory deep copies or new graph files under scripts/edge_sem/artifacts. The original graph fingerprint (benchmark_v2.feature_view.graph_fingerprint) must be identical before and after assembly.
- Edge construction and attribute computation may use only AST structure and built-in names (msg, tx, block, this, etc.), NodeSem StatementFacts, GuardAnalyzer guard records, sealed DFG v2 L1–L3 evidence and semantic CFGs, and compiler pragma versions. Do not read identifier spellings to determine edges or attributes. Do not read type_label, node_info_vulnerabilities, method, label text or any label or prediction files.
- Name invariance. Running the edge builder on the original-name and 8G anonymized sources of the same file must produce bitwise-identical new edges and attribute vectors (EP5 acceptance check).
- Record provenance for every new edge, including relation, source node, target node, rule ID and AST anchor byte range (omit source text). Also record counts of resolution failures.
- With all EdgeSem switches disabled, the model must match dfg_v2.model.make_model(profile="G3R") bitwise in canonical relation keys, endpoint tensors, initial values and forward outputs (EP1 acceptance check).
- Follow benchmark v2 for training, including 8D grouped folds, L-audit, seed=1 and the 8H training configuration. The only difference is P2 (run all 50 epochs, select best by inner_val loss and disable early stopping). Score outer_test only after training ends.
- Use the same constructor seeds as 8H (constructor = 10000 + fold + 1000·[contract task], fit = constructor + 1000000). Copy shared parameters for each derived model from a fresh G3R anchor model with the same seed. Initialize new relation parameters with seeds derived from sha256(relation name). Set u_r and U in E3 to zero.
- Use the same GPU lock as 8H at scripts/DFG/experiments/artifacts/dfg_v2/.training.lock (experiment.run._Lock).
- Write all documents in UTF-8 using Python. After writing, run python -B -m scripts.node_sem.doc_check --expect-cjk <file>:<byte-count-before-append> ... (omit the byte count for new files). Do not commit if validation fails.

## Integration
Follow the G0P pattern in benchmark_v2/runtime_model.py. First use dfg_v2.model.make_model to construct a fresh G3R anchor model with the same seed. Then derive the model in edge_sem by deep-copying the anchor, obtaining new graph data via materialize in edge_sem, rebuilding layers (EdgeAwareHGTLayer or HGTLayerSharedProjection) for the new etypes and copying shared parameters with diagnostics8c/placebo.py::copy_common_layer_parameters. Provide a separate validate_registration in edge_sem that delegates to dfg_v2.model.validate_registration for profiles outside EdgeSem. Model the runner on scripts/node_sem/execution.py, itself adapted from benchmark_v2/execution.py.

## Key reusable modules (read before use)
- In dfg_v2, consult __init__.py (relation names, PROFILES, AUX_NODE_TYPES), model.py (make_model, _construct, _features, validate_registration), model_input.py (edge_data, materialize, build_dgl), hgt_layer.py (HGTLayerSharedProjection), l1_cfg.py and env.py.
- In dfg_v2/benchmark_v2, consult runtime_model.py (G0P derivation precedent), execution.py, trainer.py, checkpoint.py, input_guard.py, audit_supervision.py, support.py, reporting.py, feature_view.py, spelling_features.py, prepare_spelling.py and anon_binding.py.
- dfg_v2/diagnostics8c/placebo.py (make_placebo_data, copy_common_layer_parameters)
- dfg_v2/experiment — init.py (seeds), run.py (_Lock, _code_refs), stats.py
- node_sem — facts.py (extract, extract_source, kind_of), facts_io.py (load_context), facts_ast.py (AstSemantics), facts_guards.py (GuardAnalyzer), facts_cfg.py (FileCFG), facts_schema.py, execution.py (precedent for the executor), carrier.py (row_key)
- scripts/DFG/projection.py::Projector, dfg_v2/projection_view.py, scripts/DFG/semantic_cfg.py

## Working procedure
- Stay within the scope of each prompt. Where the code differs from this document, follow the code and record the discrepancy in PROGRESS.md. If the discrepancy affects the design (for instance, an integration point is unavailable), stop and report it. Do not substitute another design independently.
- At the end of each prompt, run the following on the CPU.
  CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
  CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
  CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
  Also verify that git status shows no tracked changes outside scripts/edge_sem/ and the three record documents, that benchmark_v2.execution.load(8H plan) succeeds in read-only mode and that experiment.run._code_refs() remains unchanged.
  Once all checks pass, run git commit with a message beginning with EPn.
- Do not start HGT training except in steps explicitly marked “training”. Formal batches require a prior record of user authorization (scripts/edge_sem/artifacts/<batch>/authorization.json).
- On failure, stop and preserve the state of the run. Do not retry automatically.
```

### 4.2 EP0 — Reconnaissance (read-only)

```text
# EP0 — Reconnaissance (read-only, no algorithm implementation)

Produce scripts/edge_sem/RECON.md and scripts/edge_sem/recon.json. Place read-only scripts in scripts/edge_sem/recon/*.py. Support each conclusion with a command, path, SHA digest or count.

## 1. Input identity
- Record SHA digests for the 8H plan/plan.seal, graphs_v2_r1/store.json and store.seal.json, the F0/F3 graph paths and SHA digests for reentrancy_node and access_control_node (and both contract tasks for documentation only), the N-anon-s feature manifest/NPZ, grouped folds and label_view.
- List the 8H training configuration item by item, confirming schedule_epochs, maximum_training_epochs, patience, delta, max_lr, layer_impl and reducer.
- Report the distributions of actual stopping epochs and best epochs across folds for the 8H node tasks under G3R (for P2 cost estimation).

## 2. Base edges and direction
- For each task, list the canonical relations (source type, edge type, target type) in the F3 graph and their edge counts before reflection.
- After reflection with reflect_graph, report the edge count for each relation. For relations that merge endpoints of the same type and relations whose reverse keys merge with existing forward keys, report the number of relations and edges in each category separately.
- Report the total relation count and the distribution of edge counts per relation in typed mode. List relations with fewer than 20 edges separately. At the local stage, report only. Do not implement sharing for sparse relations.
- Report the additional parameter count per HGT layer for typed relative to merge.

## 3. Loops and dominance
- For each task, count for/while/do nodes, back edges identified using the DFG v2 semantic CFG (use whichever of scripts/DFG/semantic_cfg.py and dfg_v2/l1_cfg.py maps to HCG nodes and explain the choice) and corresponding next_line edges in the HCG. Determine whether to enable cf_back under the rules in 3.1.
- Report the proportion of functions covered by dominator and postdominator trees and the number of statements that cannot be mapped to the HCG.

## 4. Feasibility of new relations (counts only, no edge writes)
- For MOD_APPLY, report total modifier invocations in function headers, the numbers resolved successfully, unresolved and resolved through inheritance (compare with GuardAnalyzer.audit), and the proportion of modifier definition nodes found in the graph.
- For CALL_SITE, report total internal calls in statements, the number uniquely resolvable to same-file definition nodes and a breakdown of reasons for unresolved calls.
- For GUARDS, report record counts for each guard kind, the proportion of _anchor values mappable to graph nodes (by kind, with modifier guards listed separately) and the distribution of guard counts per statement.
- Estimate the edge count for each new relation, including REV_ relations.

## 5. Verification of attribute sources
- Verify individually that each source field in the table in 3.3 exists in StatementFacts and its value range agrees with the assumptions here. Check the values of dfg.uses/defs[].kind, dfg.to[].sink, SHAPES, syntax, external.return_handling, arith.ops and the fn_summary fields.
- Determine whether DFG v2 L1 evidence includes a strong/weak update marker. Provide the field name and location. If absent, state this explicitly. Bit 15 will then always be 0.
- Report the set of code values for env_source nodes and counts per file.
- For the compiler pragma, list the version constraint for each file and whether it establishes a version < 0.8.
- Determine whether the 8G anonymized source has been materialized and provide the path. If unavailable, determine whether prepare_spelling.load_result / anon_binding.replace_spans can reconstruct it in memory.

## 6. Verification of integration points (CPU)
- Cite line by line the checks concerning profile, etypes and layer type in runtime_model.py::make_placebo, its validate_registration and checkpoint.py::validate_binding. Specify the fields required for derived EdgeSem models to pass checkpoint binding, including the value of dfg_profile.
- Experiment A. For one fold of reentrancy_node, construct a G3R anchor model and make a deep copy. Reconstruct the graph and layers from the unmodified output of reflect_graph and copy the shared parameters. Determine whether the forward output is bitwise identical to that of the anchor model.
- Experiment B. Switch the relations of the model in Experiment A to typed mode using only the reflected data, without training. Determine whether construction and one forward/backward pass succeed. Assess whether gradient_audit (support.py) passes or specify the inputs it requires.
- Experiment C. Estimate peak CPU memory for one forward pass at G4R scale by adding random edges according to the expected counts in Section 4. Defer the GPU memory probe to EP7.

## 7. Conclusions
- List all discrepancies with Sections 1–3 of this document. For each, explain whether it affects the design. Stop and report any discrepancy that affects the design.
- Determine whether cf_back is enabled, whether bit 15 is available, the GUARDS mapping rate, the MOD_APPLY and CALL_SITE resolution rates, and whether ProjectionView + Projector maps 8G anonymized source to the same graph nodes as the original-name source. Report the projection statistics by file. Use these results as parameters for EP1–EP5.
```

### 4.2b EP0b — Modifier guard sources and CALL_SITE coverage (read-only, added in r4)

```text
# EP0b — Modifier guard sources and CALL_SITE coverage (read-only, no production code)

Append results to Section 9 of scripts/edge_sem/RECON.md and to scripts/edge_sem/artifacts/ep0b_v1/. Place read-only scripts in scripts/edge_sem/recon/. Retain the input verification and execution recording procedures from EP0.

## 1. Inner sources of modifier guards
- Create scripts/edge_sem/guard_source.py. EP3 will use this module later. At this step, implement resolution only and construct no edges.
  modifier_guard_sources(analyzer, function) -> list[dict]
  Reproduce the resolution procedure in GuardAnalyzer._modifiers. In the file header, cite scripts/node_sem/facts_guards.py lines 333–383 and its SHA256 digest. Call the frozen _scope, _bindings, _lexical, _require and _guard without copying their implementations. For each retained modifier guard, return {"record": the same record as in _modifiers (excluding _anchor/_auth_declarations), "invocation": the modifier_invocation node, "inner_anchor": the _anchor of the record returned by _lexical (a require statement or if node in the modifier body)}.
- Equivalence test for every function in both node tasks and both contract tasks. For each function, after removing internal fields from both sequences, the record sequence from modifier_guard_sources must match that from analyzer._modifiers(function)[0] exactly in order, count and fields. The unresolved counts must agree. Stop and report any discrepancy.
- Mapping rate. Report the proportion of inner_anchor values mapped exactly to HCG nodes by AST identity, by task and by modifier. List the types and reasons for unmapped cases.
- Scale. Estimate the number of distinct GUARDS edges from each inner guard node to every statement identified by for_node in the modified function. Combine these with the non-modifier GUARDS edges from EP0. Report totals per task and the distribution of incoming edge counts per statement.

## 2. CALL_SITE coverage of HCG internal_call edges
- For each internal_call edge (f → g) in the F3 graphs of both node tasks, determine whether a CALL_SITE pair (s → g) exists under the EP0 definition, where s is a statement node owned by f. Evaluate external_call edges separately.
- Classify each uncovered internal_call edge and provide representative examples. Record files, line numbers and call expression text exclusively in the artifacts, excluding them from the report body. Categories are overloads, super, modifiers (g or f is a modifier_definition), library/using, HCG edges without a corresponding call expression (possibly redundant edges created by HCG name matching), names corresponding to multiple declarations, calls in state variable initializers or modifier invocation arguments, and other.
- Report coverage (covered edges / internal_call edges) and counts by category. Apply the preregistered rule. If coverage remains below 80% after excluding the “no call expression found for the HCG edge” category, stop and report. The EP2 CALL_SITE design must first be revised. Otherwise follow EP2 and document the gaps as limitations.

## 3. Feasibility of attribute source rules (counts only)
Following the table in r4 Section 3.3, report for both node tasks the declaration resolution success rate and multiple-declaration rate for value_shape, the proportions for each def_kind category and for indeterminate cases, the proportions for each write_access category and all type names for which shape_safe and facts_ast.shape differ. Do not compute attribute vectors.

## Acceptance criteria
Equivalence tests pass. Section 9 of RECON.md gives the figures and conclusions for all three parts. No frozen files have changed. All three test suites pass.
```

### 4.2c EP0c — Call resolution and the CALL_SITE reference set (read-only with one additional module, added in r5)

```text
# EP0c — Call resolution module and CALL_SITE coverage confirmed by type

Append results to Section 10 of scripts/edge_sem/RECON.md and to scripts/edge_sem/artifacts/ep0c_v1/. Place read-only scripts in scripts/edge_sem/recon/. Retain the EP0/EP0b input verification and execution recording procedures. Do not construct graphs, train models or generate attribute vectors.

## 1. scripts/edge_sem/call_resolve.py (for direct use in EP2)
resolve_call(sem, call_node) -> dict with fields {"status", "kind", "target"}.
- First call AstSemantics.resolve_callable(call_node). If it returns a function/modifier/constructor definition, set kind = library (the contract containing the definition is a library), inherited (the definition is outside the calling contract) or internal.
- If resolve_callable returns unknown because several function declarations share a name and the callee is a bare identifier, obtain the same-name function definitions in the caller’s scope. Compare the parameter count with the argument count. If exactly one matches, set kind = overload_arity. Otherwise set status = overload_unresolved. Do not compare parameter type names.
- In all other cases, classify only and return no target. Use status ∈ {builtin (require/assert/keccak256, etc.), address_builtin (the receiver has type address/address payable or is msg.sender, tx.origin, payable(...) or address(...), and the method is transfer/send/call/delegatecall/staticcall), external_member (the receiver type is a contract or interface, or the expression is this.f), cast_member (T(x).f(...)), new_contract, super, event_or_struct, unknown}. Always determine receiver types from declared type names resolved with AstSemantics.root_binding. Never infer types from names using regular expressions.
- List frozen function dependencies and SHA digests in the file header.

## 2. Type-based reference set for HCG internal_call
For every internal_call edge (f → g) in the F3 graphs for both node tasks, enumerate call expressions in all statements owned by f (including modifier bodies) whose callee name matches the name of g. Use the EP0b localization procedure and classify each expression with resolve_call.
- If any expression has target exactly equal to g, assign reference class internal_confirmed.
- If expressions exist but all are address_builtin, external_member, cast_member, new_contract or builtin, assign reference class not_internal (incorrect linkage by the authors’ HCG due to identical names).
- If a target exists but differs from g, assign reference class rebinding and record both definitions.
- For overload_unresolved, super or unknown, assign reference class undetermined.
- If no expression exists, assign reference class no_expression.
Report counts for each class and compare edge by edge with the coarse classification at the beginning of r5 (208 non-internal edges for reentrancy and 329 for access control). List discrepancies and their causes.

## 3. Coverage and thresholds
- Coverage is the proportion of internal_confirmed reference edges for which a resolve_call edge (s → g) exists with s owned by f. Report the r5 scope (including libraries and overload disambiguation) and the original EP0 scope separately.
- Admission rule registered in r5 with the threshold unchanged at 80%. Coverage of internal_confirmed under the r5 scope must be ≥ 80% to proceed to EP1. Otherwise stop and report. Exclude undetermined from the denominator but report its count separately. Also stop and report if undetermined exceeds 20% of internal_confirmed.
- Also report the number of statement-level CALL_SITE edges under the r5 scope by kind, additions relative to EP0, and the count and examples of CALL_SITE edges with no HCG correspondence (a resolve_call edge exists but the HCG lacks an internal_call edge f → g).

## 4. Tests in scripts/edge_sem/tests/test_call_resolve.py
Fixtures must cover a same-contract internal call, an inherited function, library calls (SafeMath.sub(a, b) and a.sub(b) with using SafeMath for uint), two same-name functions of different arities (call each once), equal-arity overloads (overload_unresolved), msg.sender.transfer(x) and owner.send(v) alongside a transfer function in the same contract (address_builtin, with no edge to that function), ERC20Interface(token).transfer(a, b) (cast_member), token.transfer(a, b) with token a contract-typed state variable (external_member), this.f(), new C(), a call to an internal function in a modifier body, super.f(), require, keccak256 and an emit event. Add a renaming test. After renaming all non-reserved identifiers, each call must retain its status/kind, and its target must map to the same declaration under its new name.

## Acceptance criteria
Tests pass. Section 10 of RECON.md gives the reference set classification, coverage and threshold conclusions. All three regression suites pass. No frozen files have changed.
```

### 4.2d EP0d — Compound callee resolution and recalculation of threshold results (added in r6)

```text
# EP0d — Resolve compound callee targets and recalculate EP0c threshold results

Append results to Section 11 of scripts/edge_sem/RECON.md and to scripts/edge_sem/artifacts/ep0d_v1/. Leave EP0c artifacts unchanged. Do not construct graphs, train models or generate attribute vectors.

## 1. Modify scripts/edge_sem/call_resolve.py
- If `resolve_callable(call_node)` returns no function definition and the unwrapped callee is a unary_expression or binary_expression, set pc = sem._postfix(callee). This frozen function is the one used by `_call` in the facts pipeline.
  - If pc is an identifier, apply the same rules as in lines 192–196 of the frozen resolve_callable. The binding kind must be function, the scope must exist and the name must be unique in members and correspond to the binding declaration. If uniqueness fails, enter the existing arity disambiguation branch using the name of pc and the argument count of call_node.
  - If pc is a member_expression, follow the frozen rules in lines 197–203 (a member of a library declaration or `_using_callable(call_node, receiver, name)`).
  - On success, set status = resolved, use the existing rules for kind (library / inherited / internal / overload_arity) and record postfix_callee as the reason.
  - Otherwise retain the existing classification procedure (address_builtin, external_member, cast_member, new_contract, super, unknown, etc.). These categories already use the _postfix result.
- Implement the copied rules in a local function `_resolve_callee(sem, call_node, callee)`. Cite `scripts/node_sem/facts_ast.py` lines 189–205 and the file’s SHA256 digest in the header. Do not modify or monkeypatch `resolve_callable`. Add an equivalence test. For a bare identifier or member_expression callee, `_resolve_callee(sem, call, unwrap(callee))` and `sem.resolve_callable(call)` must return identical results across all EP0c calls.

## 2. Tests (append to tests/test_call_resolve.py and remove or rewrite test_composite_callee_remains_unknown_without_binding_adapter)
- `require(!isOwner(msg.sender));` and `if (!_check(a)) revert();` → internal, targeting the corresponding definitions.
- `x >= y + findOnePercent(y)` → the definition of findOnePercent.
- Library calls of the forms `-negate(a)` (if syntactically valid) and `!SafeMath.lt(a, b)` → library.
- `!msg.sender.send(v)` → remains address_builtin, with no edge to a function of the same name.
- Two same-name functions of different arities called as `!f(a)` and `!f(a, b)` → their respective definitions (overload_arity).
- Extend the renaming test to compound callees. After renaming, status/kind must remain unchanged and the target must correspond to the same declaration.

## 3. Recalculation (same inputs, definitions and thresholds as EP0c)
- Rerun the reference set classification and coverage calculations from EP0c Sections 2 and 3. The recon/ep0c_*.py scripts may be reused. Write results to ep0d_v1. Report edge-level differences relative to EP0c, identifying each change from undetermined to internal_confirmed / rebinding / not_internal and the reason.
- Keep both thresholds unchanged. Under the r5 scope, coverage of internal_confirmed must be ≥ 80% and undetermined / internal_confirmed must be ≤ 20%. Proceed to EP1 only if both criteria pass. Otherwise stop and report.
- Also report the number of statement-level CALL_SITE candidates by kind and additions relative to EP0c.

## Acceptance criteria
Tests pass. Section 11 of RECON.md reports differences and threshold conclusions. All three regression suites pass. No frozen files have changed.
```

### 4.2e EP0e — Receiver types for using-for library calls (added in r7)

```text
# EP0e — Library call receiver type inference, call option classification and library call recall

Append results to Section 12 of scripts/edge_sem/RECON.md and to scripts/edge_sem/artifacts/ep0e_v1/. Leave EP0–EP0d artifacts unchanged. Do not construct graphs, train models or generate attribute vectors.

## 1. Modify scripts/edge_sem/call_resolve.py
### 1.1 receiver_type(sem, expr) -> canonical type string or None (new function using structure and declarations only, with no inference from names)
- For an identifier, return the declared type from root_binding, processed by the frozen _canonical_type.
- For a parenthesized_expression, return the type of the enclosed expression.
- For indexed access, if the base expression has type mapping(K => V), return V. Support nested mappings by removing one layer at a time. Split mapping text only according to `=>` and matching parentheses. For T[] or T[n], return T.
- For a member_expression whose base type is a unique same-file struct declaration, use the declared type of the field. Assign uint256 to `msg.value`, `block.timestamp`, `block.number`, `now`, `x.length` and `x.balance`. Assign address to `msg.sender` and `tx.origin`. Verify that none of these built-in names is shadowed before applying these rules.
- For a call_expression that resolve_call resolves to a function with exactly one return parameter, use its return type. For a cast such as `uint256(x)`, use the target type.
- For binary arithmetic (+ - * / % **), use the common type if the operands have identical types. If one operand is a numeric literal, use the type of the other operand. If both are literals, use uint256. Comparison and logical operations yield bool. A standalone numeric literal has type uint256.
- Return None in all other cases.
### 1.2 Resolution of using-for
- Add `_using_resolve(sem, call_node, receiver_type, method)`. Copy the traversal and matching of using directives from lines 214–243 of the frozen `_using_callable`. Cite the source and SHA256 in the file header. The sole difference is that the caller supplies receiver_type. Preserve every matching condition (a unique same-file library, a unique method name, parameter count = argument count + 1, canonical first parameter type = receiver_type, and no source type comparison for `using L for *`).
- In resolve_call, if both the frozen resolve_callable and the EP0d compound callee procedure fail and the callee (after applying _postfix if necessary) is a member_expression, determine the receiver type using receiver_type and then call _using_resolve. On success, set status = resolved, kind = library and reason = typed_receiver.
### 1.3 Classification without a target
- For intermediate calls applying `.value(...)` or `.gas(...)` to call/delegatecall/staticcall members, set status = call_option. Set reason to address_receiver if _address_receiver confirms an address as the base receiver, and unconfirmed_receiver otherwise.
- For unshadowed `abi.encode`, `abi.encodePacked`, `abi.encodeWithSelector`, `abi.encodeWithSignature` and `abi.decode`, set status = builtin.
- Neither category returns a target.

## 2. Equivalence and invariance
- Across all EP0d call expressions, every call resolved in EP0d must retain exactly the same status/kind/target. For EP0d using-for calls with identifier or array subscript receivers, compare _using_resolve against the frozen _using_callable call by call. Their results must be identical.
- Renaming test. After all non-reserved identifiers are renamed, each call must retain its status/kind and its target must correspond to the same declaration.

## 3. Library call recall (threshold registered in this prompt and fixed before observing the results)
- Define the candidate set independently of the resolver. Include member call expressions for which, among same-file libraries attached by using directives visible along the calling contract’s inheritance chain, exactly one function matches the method name and has parameter count = argument count + 1. Exclude direct calls whose receiver is the library name itself, which the frozen rules already handle.
- Recall is the proportion of candidates resolved to that function. Report it by task and by receiver shape (identifier, mapping subscript, array subscript, parentheses, chained call, struct member, other). Classify unresolved cases by reason and give examples.
- Both node tasks must achieve recall ≥ 90%. The number of calls resolved to functions outside the candidate set must be 0. If the count differs from 0, list each case and stop. Stop and report any failure to meet the criteria.
- Report the new statement-level CALL_SITE candidate counts by kind and additions relative to EP0d. Recalculate both EP0d threshold results and confirm that both still pass.

## 4. Tests (append to tests/test_call_resolve.py)
Cover `balances[msg.sender].sub(x)` (mapping(address => uint256)), `allowed[a][b].sub(v)` (nested mappings), `(20 * a).div(100)`, `a.mul(b).div(c)` (chained calls), `s.total.add(x)` (struct field), `msg.value.mul(2)` and `using L for *`. Resolution must fail if the receiver type differs from the type of the first library parameter. In `msg.sender.call.value(v)("")`, classify `.value(v)` as call_option. Classify `abi.encodePacked(x)` as builtin. Include a counterexample with shadowed `msg` and apply renaming tests to all the above forms.

## Acceptance criteria
Tests pass. Section 12 of RECON.md reports recall, threshold results and differences. All three regression suites pass. No frozen files have changed.
```

### 4.3 EP1 — Relation registration and materialize (E0)

```text
# EP1 — Relation registration, typed reverse relations and equivalence checks

## 1. scripts/edge_sem/__init__.py
- VERSION = "edgesem-v1"
- NEW_RELATIONS = ("MOD_APPLY", "CALL_SITE", "GUARDS") and REVERSE_PREFIX = "REV_"
- RELATION_FAMILY maps each base edge type, DFG v2 relation and new relation to its family (control, call, data, guard, structure). Assign recursive_method_call to structure.
- PROFILES includes G3R, G3R-T, G4R, G4R-P, G4R-A, G4R-Aπ (written as "G4R-Api" in code), G4R-AC and G3R-TA. Each profile declares direction_mode (merge/typed), cf_back (bool), new_relations (set), edge_features (none/core/core_context) and placebo (none/relations/attributes).
- Profile validation requires typed mode for the G4R family. If edge_features ≠ none, EdgeAwareHGTLayer is mandatory.

## 2. scripts/edge_sem/materialize.py
materialize(data, profile) -> (symmetrical_data, rel_meta)
- Obtain data from dfg_v2.model_input.edge_data(nx_graph), preserving the original insertion order.
- Process DFG v2 relations (DATA_DEF_USE, etc.) and their REV_* counterparts according to dfg_v2.model_input.materialize. Call that function for this portion without reimplementing it.
- Base edges. In merge mode, call gu.reflect_graph. In typed mode, generate the forward key and (B, "REV_"+e, A) for each (A, e, B). Concatenate repeated occurrences of the same key in the original iteration order.
- New relations. Generate forward and REV_ keys. Raise an error if any key conflicts with an existing key.
- rel_meta = {canonical: {"base": base_type, "reverse": bool, "family": family}}.
- Do not implement parameter sharing for sparse relations (r2 allocates one parameter row per relation key during the local phase).

## 3. scripts/edge_sem/model.py (structure only in this step, excluding E3)
make_edge_model(task, graph_or_path, profile, device, fold, ...)
- Construct the anchor model with dfg_v2.model.make_model(profile="G3R", layer_impl="shared_projection", reducer="mean", remaining 8H settings). Set the seed according to dfg_v2/experiment/init.py and its 8H rules.
- Follow the derivation pattern of runtime_model.make_placebo. Make a deep copy, construct a DGL graph from the output of edge_sem.materialize (copying node features inp from the anchor model), rebuild etypes_dict and edges[c].data["id"], and reconstruct gcs using the new etypes. Use HGTLayerSharedProjection throughout this step.
- Parameter copying. Do not use copy_common_layer_parameters directly. It requires all anchor model relation keys to exist in the new model. In typed mode, reflected (B, e, A) keys disappear, causing an error. It also fills new relation rows with 0/1. Implement edge_sem/init.py::copy_typed_layer_parameters(anchor_layer, new_layer, key_map). Cite diagnostics8c/placebo.py and its SHA256 in the file header.
  * Obtain key_map from materialize. Map each new key to the anchor model key carrying its edges. A typed forward key (A,e,B) maps to G3R’s (A,e,B). For (B,REV_e,A), equal endpoint types map to G3R’s (A,e,A), and different types map to G3R’s (B,e,A). DFG v2 relations and merge mode keys map to identically named keys. Omit keys without a source (E1 and corresponding REV_ keys) from key_map.
  * Copy non-relation parameters individually, raising an error on shape mismatch. Copy relation_att/msg/pri row by row according to key_map. For rows without a source, seed a torch.Generator with int(sha256(canonical_key_string)[:16], 16). Sample att and msg from U(−b, b), where b = sqrt(6 / ((H + R_anchor)·d_k²)) and R_anchor is the number of relations in the anchor layer (len(anchor_layer.edge_dict)). Generate values with `torch.rand(shape, generator=g) * 2b − b` because xavier_uniform_/uniform_ in PyTorch 1.8.1 do not accept generator. Set pri to 1. Do not consume the global RNG state.
  * After copying, assert that each row with a source is bitwise identical to that source and all non-relation parameters are bitwise identical to their anchor model counterparts.
- Set model.edge_profile = profile. Set model.dfg_profile according to the conclusions in EP0 section 6 to support checkpoint binding.
- validate_registration(model, ...). When edge_profile is G3R, delegate to dfg_v2.model.validate_registration. Otherwise, reuse its profile-independent checks (cite the source and SHA when copying) and recompute expected canonical keys and endpoints with edge_sem.materialize for item-by-item comparison. Under r4, EP0 established that typed models necessarily fail frozen deep validation (dfg_profile=G3R returns Graph/schema mismatch and G3R-T returns Unknown DFG v2 profile). Accordingly, EdgeSem profiles must never call the frozen runtime_model.validate_registration or checkpoint.validate_binding or circumvent validation by changing dfg_profile to another string. Implement checkpoint binding adaptation in EP7.

## 4. Tests in scripts/edge_sem/tests/test_materialize.py and test_model_equivalence.py
- Small graph with node types X and Y, base relations (X,next_line,X)×3, (X,a,Y)×2 and (Y,a,X)×1, and DFG relation (X,DATA_DEF_USE,X)×1. In merge mode, keys and endpoints must match dfg_v2.model_input.materialize(…, "G3R") element by element. In typed mode, the edges of each REV_ relation must exactly reverse the forward edges. Forward relations must contain no reverse edges.
- Raise an error when a new relation conflicts with an existing key.
- For copy_typed_layer_parameters, construct merge and typed layers from the small graph. Check key_map coverage, row-wise copying, determinism of rows without sources (bitwise identical across two calls, different for different keys) and preservation of the global RNG state (torch.random.get_rng_state() identical before and after invocation).
- After copy_typed_layer_parameters, the model derived in merge mode must be bitwise identical to the anchor model (key_map is the identity mapping).
- Gate 1 (actual reentrancy_node task, fold 0 and fold 9, CPU). The canonical keys, endpoints and all parameter tensors of make_edge_model(profile="G3R") and dfg_v2.model.make_model(profile="G3R") must be bitwise identical. A single forward pass in eval mode must also yield bitwise-identical outputs.
- The G3R-T model must be constructible, its typed relation count must match EP0 statistics, and forward/backward passes must succeed.

## Acceptance
All tests pass. Record the G3R-T relation count, parameter count, construction time and list of relations with < 20 edges in PROGRESS.md.
```

### 4.4 EP2 F4 edge builder (MOD_APPLY and CALL_SITE)

```text
# EP2 F4 edge builder for MOD_APPLY and CALL_SITE

## 0. Call resolution consistency corrections (r9, per the user's instruction to refine EP0 first, complete before constructing any edges)
- Implement both corrections from r8 item 4 in scripts/edge_sem/call_resolve.py. (a) When multiple library functions share a name, `_using_resolve` must require a unique match satisfying “formal parameter count = actual argument count + 1 and canonical first parameter type = receiver type”. Leave the call unresolved if the match remains ambiguous. (b) When the callee of the outer call is a call_option call (`x.call.value(v)()`, `x.call.gas(g).value(v)()`), set status = address_builtin if `_address_receiver` confirms the receiver, otherwise call_option. Produce no target.
- Tests. Invoke each of two functions named sub (2 parameters and 3 parameters) once via using and verify their respective bindings. Bind two identically named library functions of equal arity but different first parameter types by receiver type. Leave them unresolved if the first parameter types also coincide. The outer call in `msg.sender.call.value(v)("")` must be address_builtin. Include renaming cases.
- Recompute the following and write results to scripts/edge_sem/artifacts/ep2_v1/call_fix/. Report recall on the EP0e candidate set (change from 312/347, listing each new binding). The number of bindings outside that set must be 0. All previously resolved EP0e calls must remain unchanged (compare each call). Both EP0d thresholds must still be met. Report changes in the unknown pool by reason. Stop and report if any mandatory condition fails.
- State explicitly in the report that the correction followed observation of the EP0e results. The preregistered EP0e threshold remains recorded as unmet. The new recall is descriptive only.

## 1. scripts/edge_sem/build_f4.py
build_task(task_id, out_dir) -> manifest
- Inputs are the F3 graph, source code and evidence from node_sem.facts_io.load_context(task_id). Read-only access.
- For each source_file, use node_sem.facts_ast.AstSemantics and ProjectionView/Projector to construct the mapping “AST node identity → graph node” using the same method as facts.py. Its internal functions may be called. If behavior must change, copy the relevant code and document the source SHA.
- MOD_APPLY. For each function_definition/constructor_definition node, extract modifier_invocation from the function header. Apply the resolution rules of GuardAnalyzer._modifiers, including inheritance and argument binding checks, to locate a unique modifier_definition. Map it to a graph node and create the edge. Count resolution failures by reason (unresolved / not_unique / not_in_graph).
- CALL_SITE. For each statement node, including statements in modifier bodies, enumerate call_expression nodes in its AST subtree. Invoke scripts/edge_sem/call_resolve.py::resolve_call from EP0c–EP0e to obtain a unique same-file definition, including library functions with typed receivers, overloads disambiguated by actual argument count and compound callees. Count cases without edges by resolve_call status. Create only one edge from a given statement to a given definition. Retain the resolve_call kind (internal, inherited, library, overload_arity) in each edge record.
- Outputs are out_dir/f4_edges.jsonl with one record per line {"relation", "src", "dst", "rule", "src_anchor": [start_byte, end_byte, type], "dst_anchor": [...], "file"}, out_dir/f4_audit.json (counts by category) and out_dir/manifest.json (input SHA, implementation file SHA, line count and jsonl SHA). Do not write a new gpickle. The model adds edges from jsonl to an in-memory copy.
- add_edges(nx_graph_copy, edges) -> nx_graph_copy. Add edges only to a deep copy, setting edge_type to the relation name. The original graph fingerprint must be identical before and after edge addition.

## 2. Tests in scripts/edge_sem/tests/test_build_f4_calls.py
Fixtures (small manually written contracts in tests/fixtures/*.sol)
- A function with two modifiers, one inherited from a parent contract, yields two MOD_APPLY edges. A modifier name that does not exist counts as unresolved and produces no edge.
- The statement `x = helper(a);` calling a same-file helper produces one CALL_SITE edge to the helper definition. Neither `token.transfer(a, b)` nor `msg.sender.call.value(v)("")` produces an edge. Count these as external and low_level, respectively.
- Two calls to the same function in a single statement produce one edge.
- r9 model gate (actual reentrancy_node and access_control_node tasks, fold 0, CPU). (1) The canonical relations, endpoints, all parameters and eval forward outputs of make_edge_model(profile="G4R") with no E1 edges must be bitwise identical to those of make_edge_model(profile="G3R-T"). (2) After adding the MOD_APPLY and CALL_SITE edges generated by this Prompt, G4R must be constructible and pass edge_sem.model.validate_registration. Initialize all E1 relation rows using relation_seed (bitwise identical to a second construction). All other rows must match G3R-T. A single forward/backward pass must yield finite values. (3) The original F3 graph and F3 file fingerprints must remain unchanged.
- r8 consistency corrections (implement in call_resolve.py and report effects separately, preserving the EP0e threshold outcome). (a) When a method name corresponds to multiple library functions, `_using_resolve` must require a unique match satisfying “formal parameter count = actual argument count + 1 and canonical first parameter type = receiver type”. Leave the call unresolved if the match remains ambiguous. (b) When the callee of the outer call is itself a call_option call (`x.call.value(v)()`, `x.call.gas(g).value(v)()`), set status = address_builtin (receiver confirmed by _address_receiver) or call_option (unconfirmed), producing no target. Add tests for both corrections. Report the change in recall on the EP0e candidate set from 312/347, the number of bindings outside the candidate set (must be 0) and whether all previously resolved EP0e calls remain unchanged.
- r5. The call `a.sub(b)` (using SafeMath for uint) yields one CALL_SITE edge to SafeMath.sub with kind = library. When `msg.sender.transfer(x)` coexists with `transfer(address,uint)` in the same contract, create no edge for the former. When two functions sharing a name but differing in arity are each called once, connect each call to its corresponding definition (kind = overload_arity).
- Real files. Locate reentrancy_bonus in the reentrancy data and rubixi and unprotected0 in access_control by source_file name in F3. Report any missing files. After manual verification, encode the expected edges as tests.

## Acceptance
Finish processing all files for both node tasks. In PROGRESS.md, record edge counts, resolution rates and failure distributions by reason for each relation and compare them with projections in EP0 section 4.
```

### 4.5 EP3 F4 edge builder (GUARDS)

```text
# EP3 GUARDS

## 1. Add GUARDS to build_f4.py
- Target set (clarified in r10). Use the same projection mapping as EP2. Include AST statements whose types belong to node_sem.facts.STATEMENTS and that map to graph nodes, including statements in modifier bodies and the if/loop statements themselves. Exclude function/constructor/modifier definition nodes as GUARDS targets (MOD_APPLY represents function-to-modifier links). For each target, invoke GuardAnalyzer(semantics).for_node(ast_node) using a single shared instance per file, as in the frozen pipeline.
- Non-modifier guards (kind ∈ require, if_branch, early_exit, loop_cond, internal_check). Take _anchor and map it exactly to a graph node by AST identity. Discard unmappable records and count them by kind, without falling back to the smallest enclosing statement. In EP0, 100% of non-modifier records were mappable. If any cannot be mapped in this step, list each case, stop and report.
- Modifier guards (kind = modifier). Ignore _anchor, which refers to the modifier_invocation in the function header. Use inner_anchor from scripts/edge_sem/guard_source.py::modifier_guard_sources(analyzer, function), where function = semantics.owner(target_statement). Correspondence rule. The for_node records with kind == "modifier" must match the modifier_guard_sources list in length and have identical public_record values at each position. Because _lexical never emits this kind, these records are exactly the output of _modifiers and occur at the end of the list. If any function violates this rule, stop and report. Discard unmappable inner_anchor records and count them separately (EP0b measured 100% mapping).
- Edge construction. Guard node → protected statement node, edge_type = GUARDS, rule identifier E1-GUARD-1. A modifier guard originates in the modifier body (possibly in a parent contract in the same file) and targets a statement in the modified function without traversing MOD_APPLY.
- Deduplication and evidence (clarified in r10). Keep only one edge per (guard node, target), but retain all records in for_node order in the evidence list. Each record contains the guard_source.public_record fields (rule, kind, polarity, operand_classes, eq_pairs, is_sender_guard, disjunctive) plus source ∈ {lexical, modifier}. Modifier records also include invocation_anchor. For internal_check, each require or early exit in the called check function generates a record with the same _anchor (the call statement), so a single edge may have multiple evidence records. In EP4, take the union of evidence on the same edge using bitwise OR for kind and operand bits. Set the top-level kind of each edge record to the sorted list of distinct evidence kinds. Report the number of edges with > 1 evidence record and their kind combinations.
- Preserve the original facts_ast.operand_classes values in operand_classes (msg.sender, tx.origin, msg.value, timestamp, block, balance, state, param, local, literal, hash, external_result). Defer mapping to the bits defined in 3.3 at positions 49–54 until EP4.
- Also construct edges for loop_cond guards to cover denial of service and loops. Record kind as loop_cond. Its operand_classes is always empty in the frozen implementation. Preserve this known design.
- Do not create edges when the guard node equals the target. Count these records (expected 0).
- For targets with guard_status unknown (the function contains an unresolved modifier_invocation), create edges for resolved guards as usual and count these targets separately for unk_guard in EP4. In EP2, all 9 unresolved MOD_APPLY cases occurred in constructors. For these 9 modifier_invocation nodes, report the declaration type to which the first identifier resolves in scope (expected contract_declaration, indicating a base constructor call). This is descriptive only. Add no edges and leave frozen behavior unchanged.
- add_edges. Add role validation for GUARDS. Both src_anchor and dst_anchor must have types belonging to STATEMENTS. Preserve the MOD_APPLY and CALL_SITE checks.
- Regression. Write outputs to scripts/edge_sem/artifacts/ep3_v1/<task>/. The MOD_APPLY and CALL_SITE lines of f4_edges.jsonl must match their ep2_v1 counterparts line by line. Sort by (relation, src, dst) before comparing canonical JSON text. On any mismatch, stop and report.
- Count comparison (a reproducibility check, with no new threshold). The total GUARDS record count across all targets should equal the count in RECON section 4 (reentrancy_node 6956, access_control_node 4537). If counts differ, list differences and reasons by file. Stop and report if any cause differs from “different definitions of the target node set”.

## 2. Tests in scripts/edge_sem/tests/test_build_f4_guards.py
Fixtures
- require(msg.sender == owner); owner = n; → GUARDS(require statement → assignment), kind=require, operand_classes includes msg.sender, is_sender_guard is true.
- if (now > deadline) { x = 1; } → GUARDS(if → x=1), kind=if_branch, polarity = 1, operand_classes includes timestamp or block (assert the actual frozen operand_classes output and document it in the test comments).
- if (c) { x = 1; } else { y = 2; } → evidence for y=2 has polarity = -1.
- The check function _check() contains two require statements. The sequence `_check(); z = 1;` yields one GUARDS(`_check();` → z=1) edge and two internal_check evidence records.
- Two modifiers applied to one function each contain a require statement. Each function body statement receives two GUARDS edges originating from the respective modifiers’ require statements.
- A base constructor call in the constructor header (`constructor() Base(1) public`) produces no GUARDS/MOD_APPLY edge. Count the target under guard_status unknown.
- if (!ok) revert(); y = 2; → an early_exit guard connects to y=2.
- The modifier onlyOwner containing require(msg.sender == owner); _; is applied to function f. From the require statement node inside the modifier, create one GUARDS edge to each statement in f with kind=modifier. Do not use the modifier_invocation in the header of f as the source.
- When an internal check function _check() containing require is called, create edges for mappable records with kind=internal_check and count unmappable records.
- require(a + b >= a) → operands excludes caller_identity.
- for (i = 0; i < arr.length; i++) { arr[i].transfer(1); } → a loop_cond guard connects to the loop body statement.
- add_edges. Reject a GUARDS edge if its source or target lacks a statement type, leaving the input unchanged.

Model gate (same procedure as EP2, both actual node tasks, fold 0, CPU). (1) With no E1 edges, G4R and G3R-T must remain bitwise identical. (2) After adding MOD_APPLY, CALL_SITE and GUARDS, G4R must be constructible and pass edge_sem.model.validate_registration. Initialize all new canonical relations (including REV_GUARDS) using relation_seed, with bitwise-identical results across two constructions. All remaining rows must match G3R-T. One forward/backward pass must yield finite values. (3) The original F3 graph and file fingerprints must remain unchanged. Report the list of new canonical relations and edge counts per relation, listing those with < 20 edges separately.

## Acceptance
Complete both node tasks without triggering any stopping condition in section 1. Record in PROGRESS.md the record counts by kind, mapping rates (modifiers separately), GUARDS edge count, number of edges with > 1 evidence record, number of targets with guard_status unknown and distribution of incoming GUARDS edges per original node (mean, median, maximum and the file and function containing the maximum).
```

### 4.6 EP4 E2 edge attributes

```text
# EP4 edge attributes (uint8[74]) and endpoint testing

## 0. Generalize the builder (r11, complete before generating any attributes)
- Restrict build_f4.build_task(task_id, out_dir) to task-independent work and invariants. Run inspect_file for each file, enforce uniqueness of (relation, src, dst), preserve the original F3 fingerprint, require 100% mapping for non-modifier guards (otherwise write the audit and raise an error as in EP3) and enforce the modifier correspondence rule from EP3. Remove calls to recon/ep3_archive.load_ep2_edges, the EP2 line comparison and the ep0_v1 census. Make the EP0 comparison in task_guard_audit optional (when None, skip comparison and return only the in-degree distribution and counts). Production modules build_f4.py and guard_edges.py must import no modules under scripts.edge_sem.recon. Remove recon/ep3_archive.py from implementation_refs.
- Move the historical EP3 regression checks to recon/ep4_rebuild.py (read-only, outside production code).
- Set the manifest version to "edgesem-f4-v1". Have load_edges accept only this version. Older batches may be read only through an explicit archive entry point.
- Rebuild. Write both node tasks to scripts/edge_sem/artifacts/f4_v1/<task>/. Mandatory conditions. The f4_edges.jsonl SHA256 digest must match that of the corresponding ep3_v1 file, with byte-for-byte equality. Audit counts for guards and record counts by kind must match ep3_v1. If any condition fails, stop and report.
- Generality smoke test (record only, exclude from E-A/E-B). Run build_task in the same manner for reentrancy_contract and access_control_contract, writing outputs to f4_v1/<task>/. Report edge counts per relation and guard record counts in comparison with RECON section 4 (GUARDS records 10274/8165, MOD_APPLY bindings 549/528 and graph endpoints 549/527), as well as non-modifier and modifier mapping rates. If a contract task violates a mandatory condition (mapping failure or failed modifier correspondence), stop and report. Do not relax the conditions.
- Tests. Statically verify that build_f4.py and guard_edges.py do not import recon. Verify that load_edges rejects ep2/ep3 manifests and that the bytewise comparison in ep4_rebuild fails after a single line is altered.
- Subsequently, EP4–EP9 must all use build_f4.load_edges to read artifacts/f4_v1/<task>/manifest.json. Artifacts from EP3 and earlier stages are no longer inputs.

## 1. scripts/edge_sem/attrs.py
- EDGE_FEATURE_NAMES (length 74, in exactly the order of the table in PROMPTS.md 3.3), CORE_CANDIDATES (0–14, 16–54, 68–72 and 73, with bit 15 disabled under r4), CONTEXT (55–67), GROUPS (name → index list) and ONE_HOT_GROUPS (var_kind, value_shape, def_kind, write_access and write_op are one-hot groups with exactly one 1 when applicable and all 0 when inapplicable).
- compute_attributes(context, f3_graph, f4_edges, facts) -> {edge_key: uint8[74]}
  - edge_key = f"{source_file}::{src}->{dst}::{edge_type}::{k}", where k is the ordinal of a multiedge of the same type between the same pair of nodes (numbered in sorted nx key order).
  - Obtain facts from node_sem.facts.extract(task_id) using the original-name view. Obtain guard fields from F4 edge records. Take the union of all evidence for the same GUARDS edge (set bits 43–48 by each record’s kind and combine bits 49–54 by bitwise OR after mapping each original operand_classes value according to the table below) (r10).
  - Original operand_classes → 49–54 (r11, fixed mapping, no other text may be read). Map msg.sender and tx.origin → caller_identity, timestamp and block → block_time (preserve the frozen implementation’s classification of block.number as timestamp), msg.value and balance → amount_balance, external_result → external_result, hash → hash and state → state. Leave param, local and literal unmapped. For loop_cond evidence, operand_classes is always empty by frozen design. Its bits 49–54 are 0. Document this limitation.
  - MOD_APPLY(F → M) bits 43–54 (r11). Use one GuardAnalyzer per file to invoke guard_source.modifier_guard_sources(analyzer, F). Select records whose inner_anchor lies within the span of M’s modifier_definition and take the union using the same rule. Do not infer these records from GUARDS evidence, which is absent for empty function bodies. When M contains no guard records (for example, a modifier used only for locking or counting), bits 43–54 are all 0. This is a known absence, not an unknown value.
  - unk_guard (bit 72, r11). For GUARDS and all other edges except MOD_APPLY, set the bit when the target statement in the F4 audit targets has guard_status = unknown, assigning 1. For MOD_APPLY, set it to 1 if F contains an unresolved modifier_invocation (F has unknown guard_status). Report the number of edges with unk_guard = 1 by relation (EP3 expectation of 12 unknown targets per task).
  - Compute dominance, postdominance and reachability using the semantic CFG selected in EP0, caching results by function.
  - Compute each bit strictly from the source specified in table 3.3. For bits designated “always 0 if absent”, follow the EP0 conclusions. When a required fact is unknown, set the corresponding unk bit according to the unknown-value rules in 3.3.
  - Read no identifier spellings. Code review must ensure that attrs.py performs no string matching on node code/label text. Only reserved environment expressions may be compared for env_kind (corresponding to dfg_v2/env.py and its 14 keys).
- Do not compute reverse edges here. The model copies the forward edge vector.
- explain_edge(vec) -> list[str]. The function validate_vector(vec, relation) checks one-hot group validity and requires inapplicable groups to be 0.
- endpoint_test(attrs, f4_edges, f3_graph) -> {bit: {"source": (eligible_node_count, constant_node_count, proportion), "target": (...), "per_relation": {...}, "verdict": core/endpoint/undetermined}}. Derive core_indices under the endpoint test rules in 3.3 (r3). An eligible node has at least 2 edges of the same relation and at least one with b = 1. Sum counts across relations. Classify a bit as endpoint when the eligible count is ≥ 30 and the proportion is ≥ 99%. If the eligible counts on both sides are < 30, classify it as undetermined and retain it in the core.
- write_attributes(task_id, out_dir). Output attrs.npz (edge_keys and a uint8 matrix), manifest.json (input and implementation SHA digests, combined endpoint test results for both node tasks and core_indices, completing both tests at this step and taking bits classified as non-endpoint in both tasks for core_indices) and stats.json (proportion of values equal to 1 for every bit in each relation and separately among incoming edges to positive and negative target nodes). These statistics are descriptive only. Label access is permitted solely within this statistics function, and no feature code may import its output.

## 2. Tests in scripts/edge_sem/tests/test_attrs.py
- len(EDGE_FEATURE_NAMES) == 74 (r10 correction, since r5 the length has been 74). Check that one-hot group validation correctly distinguishes valid and invalid vectors and that explain_edge is consistent on round trips.
- Include at least one fixture case per core group.
  * Reentrancy example var acc = Acc[msg.sender]; if (acc.balance >= _am) { if (msg.sender.call.value(_am)()) { acc.balance -= _am; } }. The data edge from the statement reading acc.balance to acc.balance -= _am has use_path_crosses_ext_call=1. The WRITES_STATE edge has write_op=decrease. Data edges targeting the call statement have call_low_level=1, call_sends_value=1 and use_context=call.
  * The data edge from i++ to i < n in a loop has def_loop_carried=1.
  * For unchecked { c = a * b; } or c = a * b under pragma ^0.4.24, the data edge has arith_op=multiplicative and ctx_unchecked_arith=1 (context group).
  * For (bool ok, ) = a.call(d); followed by unconditional use, the edge targeting the call has call_return_checked=0. For if (!a.send(x)) revert(); → 1.
  * The GUARDS edge for require(msg.sender == owner) has guard_kind=require and guard_operands includes caller_identity.
  * A CALL_SITE edge to a helper that writes state has call_callee_writes_state=1.
  * A CALL_SITE edge to a library function has call_to_library=1. For a function in the same contract, the value is 0.
- Unknown values. Construct a statement with dfg.status=unknown. The relevant bits must be 0 and unk_dfg=1. A target statement with guard_status=unknown yields unk_guard=1.
- Endpoint tests. Construct a small graph with a bit dependent only on the target node and classify it as endpoint. In a small graph with a bit varying by edge, classify it as non-endpoint. Classify a sparse bit that is 0 almost everywhere, equals 1 on only a few edges and varies by edge as non-endpoint (r3 regression test). With fewer than 30 eligible nodes, classify it as undetermined.
- Name independence (quick check, with the formal gate in EP5). Rename all non-reserved identifiers in the fixture and recompute. Vectors must be bitwise identical.

- MOD_APPLY guard bits. Apply two modifiers to the same function, each containing one require. Bits 43–54 of each of the two MOD_APPLY edges must come solely from its corresponding modifier. A modifier containing only `locked = true; _; locked = false;` yields bits 43–54 all 0 and unk_guard = 0.
- Operand mapping. The GUARDS edge for a block.number comparison has block_time = 1. For the GUARDS edge of require(a + b >= a), among bits 49–54 only those corresponding to the frozen operand_classes are set to 1, with caller_identity = 0.

## Acceptance
Pass the bytewise reconstruction in section 0 (report contract-task smoke test outcomes separately). Complete attrs.npz generation for both node tasks. Include the key stats.json figures in PROGRESS.md (nonzero proportions by relation and group, fraction of edges with all-zero vectors and proportion of unk bits equal to 1 by relation).
```

### 4.7 EP5 gates and edge statistics (read-only)

```text
# EP5 name invariance, reachability and edge statistics

## 0. EP4 corrections (r12/r13, complete before all other sections of this Prompt)
- (r14) The original 0.0–0.2 were moved to EP6 section 0. EP5 actually executed the following steps under r12, namely 0.3 and 0.4.
- 0.3 Bit 20. Rewrite attr_sources.carried according to the definition in 3.3 under r12. Compute a natural loop for back edge (a → h) as h plus all blocks that can reach a in the graph after removing h. The forward graph is the semantic CFG with all back edges removed (retain the existing definition of a back edge, whose target dominates its source). When def or use maps to multiple blocks, set the bit to 1 if some pair (def block, use block) belongs to the same natural loop and no pair has a path from def to use in the forward graph (a block is reachable from itself). Read no names.
- 0.4 Selection rule. In select_groups, add candidate bits that are always 0 (except 15) to core_indices and set decision to no_local_support. Also store the individual endpoint verdicts for each task in selection.json (per_task_verdicts). Retain the existing combined decision procedure.
- (r14) Recompute the attributes under r12 in ep5_v1/attributes (completed and verified). The mandatory conditions, reporting requirements, and tests concerning fallback and sink in the original 0.5–0.7 have moved to EP6 Section 0.

## 1. Name invariance gate
- r12 addition (evidence translation adapter). The sealed L1–L3 evidence and F3 graphs retain original names. Both extract_source and attrs check source SHA digests and perform exact joins on original names, so anonymized source code cannot be run directly against the original evidence. Implement a read-only adapter in scripts/edge_sem/recon/ep5_anon.py. Use 8G’s anon_binding.anonymize(source, metadata) to reconstruct the anonymized source and the occurrence-level binding table in memory. Translate every name used for joins in the evidence (L1 symbol names, L2 state names, state_vars on F3 edges, etc.) exclusively through exact bindings of the form “occurrence position → declaration → new name”. Do not translate by name similarity or global replacement. Replace the source SHA in the evidence with the anonymized source SHA only in the in-memory copy. Pass original_names (new name → original name) to extract_source to preserve frozen decisions that depend on original name capitalization, such as those for legacy constructors sharing the contract name. Files for which anonymize returns fallback undergo an identity transformation. Count them separately. If any evidence item cannot be translated exactly, list the file, evidence, and reason, then stop and report. Do not skip it. Leave both the frozen code and sealed evidence files unchanged.
- For each source_file in both node-level tasks, invoke node_sem.facts.extract_source and the edge_sem builders (GUARDS, MOD_APPLY, CALL_SITE, attrs) on the 8G anonymized source (provenance specified in EP0 Section 5) and compare the results with those for the original names. Compare in graph-node space. Compare new edge sets by (source graph node, target graph node, relation) and attribute vectors by the same key, requiring bitwise identity. Do not compare AST byte anchors (anon_binding.replace_spans changes identifier lengths, so byte offsets necessarily differ). For files whose anonymized source cannot be projected onto the same graph nodes, follow the EP0 finding. List them, stop, and report.
- For any discrepancy, list the file, edge, and differing bits, then stop and report. Do not proceed to EP6.

## 2. Two-hop reachability
- For each persistent false-negative node (reentrancy and access control) in scripts/node_sem/artifacts/summary_NS_v1/cases_attempt2/persistent_cases.json, compute the number of evidence nodes (external call statements, state writes, guard conditions, and modifier definitions) reachable within two hops from that node in each of G3R, G3R-T, and G4R after reflection. Produce a case-by-case table.
- This descriptive check leaves the design unchanged. Flag the result in red in PROGRESS.md only if G4R increases the amount of reachable evidence relative to G3R in none of the cases.

## 3. Edge statistics
- For each task, report the edge count by relation, mean in-degree per node by node type, and relation count after reflection. Provide the random edge generation function for G4R-P (preserving within-file connectivity constraints, (source type, target type) pairs, and degrees) and compare its statistics with G4R.
- Provide the permutation function for G4R-Aπ (permutation within each relation, fixed seed). Implement both placebo functions in scripts/edge_sem/placebo.py. Test that edge counts, type distributions, and per-node degrees are preserved and that the multiset of vectors within each relation remains unchanged after permutation.

## Acceptance
The gate passes, PROGRESS.md records the reachability table and statistics, and the placebo tests pass.
```

### 4.8 EP6: E3 edge-aware layer

```text
# EP6: EdgeAwareHGTLayer

## 0. Prerequisite corrections (r14, complete before all other sections of this Prompt and do not begin Section 1 until all checks pass)
- 0.0 User confirmation. Section 0.2 changes the user-approved treatment in call_3ed2… of “set to 0 when a parameter entry lacks dfg.to”. First explain the rationale to the user and obtain confirmation. The sink recorded by frozen NodeSem is precisely `sem.sink(target_statement, sealed_symbol)`, which depends only on the target statement and the declaration identity of the sealed symbol. Function nodes lack a dfg group, so _bind_layers never records to for parameter entries. In the ep5_v1 attributes, 1989/3469 and 3167/3923 DATA_DEF_USE edges are affected, of which 1942/3118 originate at parameter entries, respectively. Record confirmation in artifacts/ep6_v1/decisions.json. Stop if confirmation is absent.
- 0.1 Include fallback in MOD_APPLY. Add fallback_receive_definition to the modifier loop in build_f4 and the MOD_APPLY source-role check in add_edges. Keep all other rules of modifier_target and frozen _modifiers unchanged. Rebuild the four tasks in scripts/edge_sem/artifacts/f4_v2/<task>/ (leave f4_v1 unchanged). Mandatory condition relative to f4_v1: the only permitted changes are new MOD_APPLY rows with source type fallback_receive_definition. All other rows must match exactly, row by row. List each new row (expect 1 addition for access_control_contract in file 0x0d689d1d…, fallback offset 3383, modifier 3409–3418. Expect 0 additions for node-level tasks. If the count differs from 0, list each addition). If a fallback node cannot be projected onto a graph node, count and report it as not_in_graph. Do not relax projection rules.
- 0.2 Source of sink values for DATA_DEF_USE. For each item of sealed evidence for each DATA_DEF_USE edge, invoke the frozen `source.sem.sink(source.raw[dst], symbol)` with the reconstructed sealed symbol (the same function and inputs used by node_sem/facts.py::_bind_layers to record dfg.to.sink). Set bits according to SINK_BITS using the union of sinks across all evidence. Leave the conditions for 27–29 and 37–40 unchanged. Consistency gate: when the source node’s dfg.to already contains records pointing to dst, the recomputed sink sets must match the recorded sets entry by entry. Stop and report any discrepancy. Record the sink source for each edge (recorded or frozen_sink_sealed_symbol). For edges whose target dfg.status is unknown, continue to set the values to 0 and flag unk_dfg. READS_STATE, WRITES_STATE, and ENV_FLOW remain inapplicable.
- 0.3 Recomputation. Derive attributes from f4_v2 and write them to scripts/edge_sem/artifacts/ep6_v1/attributes/ (leave ep5_v1/attributes unchanged). Mandatory conditions relative to ep5_v1/attributes: (1) edge_keys must match (node-level tasks should have no new MOD_APPLY edges. If any appear, list them individually and stop). (2) Bits 22–29 and 37–40 may change only on DATA_DEF_USE edges flagged with the no_exact_dfg_to_for_this_edge gap in ep5_v1 diagnostics, and only 0 → 1 changes are permitted. (3) All other columns must be bitwise identical across all edges. Stop and report any violation.
- 0.4 Rerun the anonymization gate. Apply the same procedure as EP5’s recon/ep5_anon_run.py to the new attributes (new output directory ep6_v1/anonymous_gate). Every file with actual renaming must still match row by row. On the anonymized side, compute sinks using the translated sealed symbols. Also write coverage.json, reporting the number of edges in files with actual renaming / total edges by relation (including the internal/library categories of CALL_SITE and each kind of GUARDS) and the distribution of fallback reasons.
- 0.5 Synthetic tests for name-independent library resolution (add to tests/test_build_f4_calls.py). Construct two versions of the same contract that differ only in the spelling of user-defined names (library names, library function names, struct names for using target types, and receiver variable names, including cases with overloads and members sharing a name). Require identical E1 edge sets (compared by AST identity) and kind values. Add a version changing only name lengths to confirm independence from byte length.
- 0.6 Report the ep5_v1 → ep6_v1 counts for each bit in 22–29 and 37–40 (totals and additions on parameter-entry edges), the number of edges compared in the sink consistency gate, the number of DATA_DEF_USE edges still lacking any set sink mapping bit, and the distribution of pragma text and availability of recorded compiler versions for files where bit 61 is indeterminate (descriptive). Report the new endpoint tests and differences between the old and new core_indices and context_indices (apply the new test results to 22–29, 37–40, and their associated unk bits. Expect substantial increases in positives for bits 23, 37, and 39).
- 0.7 Tests (add to tests/test_attrs.py). (a) For `function w(uint amount) { msg.sender.call.value(amount)(); }`, the parameter entry → call statement edge must have use_context_call = 1, call_low_level = 1, and call_sends_value = 1. (b) A parameter used in require → use_context_condition = 1. (c) For an edge with dfg.to, the recomputed sink must match the record. Deliberately tampering with the record must trigger a gate error. (d) A fallback with a modifier → one MOD_APPLY edge, with add_edges accepting that role.
- From this point onward, EP6–EP9 must read the manifests for f4_v2 and ep6_v1/attributes. Retain f4_v1, ep4 attempt1–3, ep5_v1/attributes, and EP5’s permuted_attrs.npz solely as historical records. In EP7–EP9, generate G4R-P random edges and G4R-Aπ permutations at training time using placebo.py with the constructor seed.

## 1. scripts/edge_sem/hgt_edge.py
- At import time, check the SHA256 digests of scripts/DFG/dfg_v2/hgt_layer.py and sco_models/model_hgt.py against hard-coded constants. Raise an error on mismatch.
- class EdgeAttrEncoder(nn.Module): __init__(in_dim, hidden=32, out_dim=16, dropout=0.1) and forward(a_uint8[E, in_dim]) -> [E, 16]. Use one instance per model.
- class EdgeAwareHGTLayer(HGTLayerSharedProjection):
  - In __init__, invoke the parent constructor first (matching its parameter allocation order and RNG consumption exactly). Only then create u ([R, 16, heads], zeros) and U (a ModuleDict or parameters by family, [16, heads*d_k], zeros), where R is the number of relations.
  - forward(G, h, psi=None): when psi is None, directly return super().forward(G, h). Otherwise, copy the parent forward method (cite the source line numbers) with only two changes. (1) Before edge_softmax, apply attn += (psi_r @ u[e_id]). (2) Compute messages per edge as m = attn * (v_src + (psi_r @ U[family]).view(-1, heads, d_k)), write them to edata with apply_edges, then invoke multi_update_all({etype: (fn.copy_e("m","m"), fn.sum("m","t"))}, cross_reducer="mean"). Keep all other operations (shared projections, residuals, dropout, LayerNorm) identical to the parent method line by line.
- In model.py, rebuild gcs with EdgeAwareHGTLayer for the G4R-A, G4R-Api, G4R-AC, and G3R-TA profiles (copy shared parameters as in EP1). Write edges[c].data["ea"] to the graph (uint8, aligned by edge_key. REV_ edges copy the corresponding forward edges. Relations without attributes receive all zeros). During the forward pass, compute psi once and pass it to each layer. If forward requires a wrapper, copy the authors’ forward method as in runtime_model and document the source SHA.
- Extend validate_registration to require row-by-row agreement between the ea tensor and attrs.npz and consistency between layer type and profile.

## 2. Tests in scripts/edge_sem/tests/test_hgt_edge.py
- Gate 2a. For identical input, EdgeAwareHGTLayer(psi=None) and HGTLayerSharedProjection produce bitwise identical outputs (parameters loaded from the same state_dict).
- Gate 2b. With nonempty psi and zero u and U, the maximum absolute difference is ≤ 1e-6 (CPU, float32).
- With nonzero u and U, the output changes and gradients reach u, U, and EdgeAttrEncoder.
- Attribute and endpoint alignment. Construct a small graph with a unique attribute encoding for each edge. After typed reversal, check that every REV_ edge has the same attributes as its forward counterpart.
- For the real task reentrancy_node, fold 0, construct G4R-A, run validate_registration, and perform one forward/backward pass (CPU).

## Acceptance
All tests pass, and PROGRESS.md records the number of additional G4R-A parameters and CPU forward-pass time.
```

### 4.9 EP7: Executor, P2, and G3R rerun (training)

```text
# EP7: Executor, P2 protocol, and G3R baseline (training)

## 0. G4R-P model construction (r15, complete before Section 1 on CPU)
- For profiles with placebo = relations, make_edge_model must invoke placebo.randomize_edges(F3 graph copy with E1 removed, rows, seed = seeds(task, fold)["constructor"]) using the actual E1 rows from f4_v2. Generate the same number of randomized E1 rows with identical per-node canonical degrees, add them to the graph, and materialize it using the typed procedure for G4R.
- Do not relax the anchor or evidence checks in build_f4.add_edges. Implement placebo.add_placebo_edges(graph_copy, rows, real_rows). Accept only rows with rule = "EP5-degree-placebo" and semantic_evidence = False. Both endpoints must be in the graph and in the same file. Reject duplicate (src, dst, relation) triples, duplicates of existing graph edges with the same relation, and self-loops. Require degree_signature(rows) == degree_signature(real_rows), raising an error otherwise. Return a deep copy with edge_type populated.
- Gates (fold 0 for each of reentrancy_node and access_control_node). (1) G4R-P must have the same canonical relation set, row order for each relation, and parameter count as G4R, with bitwise identical initial parameters (same constructor seed). (2) Two constructions must yield identical randomized edge sets, and changing the fold must change the set. (3) For each canonical relation, the edge count and per-node canonical degrees must match G4R. (4) The original F3 graph fingerprint must remain unchanged. (5) validate_registration must recompute the randomized edges, which must match the model edges individually. The binding must record the randomize_edges audit summary (seed, changed_edges, zero_switch_partitions). Report the proportion of changed edges for each task (the EP5 result of 5805/7669 and the corresponding value for the other task with seed 1729 are for reference only).
- Tests. validate_registration must reject tampering with a single randomized edge, a changed seed, or a changed fold. add_placebo_edges must reject actual E1 rows and row sets with differing degrees.

## 1. scripts/edge_sem/execution.py
Adapt scripts/node_sem/execution.py (document the source and SHA in the file header) to implement plan/seal/authorization, construct (invoking edge_sem.model.make_edge_model), binding (add edge_profile, f4 manifest SHA, attrs manifest SHA, core_indices, and the P2 identifier), fit_one, verify_one, and controller. Invoke the training function benchmark_v2.trainer.fit unchanged. Implement P2 through the configuration patience = maximum_training_epochs + 1 (StopMonitor accepts any patience ≥ 1 and saves each strictly lower minimum, preventing early stopping under this setting while still selecting best by inner_val loss). Do not copy or modify the trainer.
- Adapt registration support and gradient auditing (r9). Frozen `benchmark_v2/support.py::support()` invokes DFG materialize with `model.dfg_profile` (line 40), and `gradient_audit` uses the result to check the model. EdgeSem models always have dfg_profile = "G3R" (anchor source). Do not use frozen support for typed profiles. Create scripts/edge_sem/support.py by copying support() and gradient_audit() (document source and SHA in the file header). Replace materialize with edge_sem.materialize(…, model.edge_profile) and validate_registration with edge_sem.model.validate_registration. Extend the relation audit from V2_RELATIONS to DFG v2 relations plus E1 relations and their REV_ counterparts. Test that the original and new support and gradient_audit outputs agree field by field for G3R. All executor dispatches for make_model/validate_registration must go through edge_sem.
- Attribute profiles (G4R-A, G4R-Api, G4R-AC, G3R-TA, r15). Always pass artifacts/ep6_v1/attributes/<task>/manifest.json to make_edge_model. For these profiles, gradient_audit must additionally list edge_encoder and each layer’s u and U. At initialization u and U are zero, so the chain rule yields an encoder gradient of exactly 0. This is expected and does not indicate a disconnected computation graph. The audit requires finite gradients for both u and U on the first backward pass, with neither gradient identically zero. Encoder gradients must be all zero at initialization and recorded as observed. The pilot in Section 5 must also report the encoder gradient norm after the first optimizer update (it must be finite and nonzero, otherwise stop and report).
- Adapt checkpoint binding (r4, EP0 D-02). Create scripts/edge_sem/checkpoint.py by copying benchmark_v2/checkpoint.py::validate_binding and the checks it depends on (document source and SHA in the file header). Replace the call to frozen runtime_model.validate_registration with edge_sem.model.validate_registration. Add edge_profile, the key_map digest, f4/attrs manifest SHA digests, core_indices and the actual selected bits (edge_indices), the G4R-Api permutation audit, and the G4R-P randomized edge audit summary (r15) to the binding. Retain every other comparison (task, reducer, layer_impl, canonical, auxiliary nodes, initial SHA, configuration, and graph/folds/labels/label_view/feature_view/feature_npz references). Tests must show identical decisions by the new and frozen functions on the same checkpoint for G3R (construct one acceptance and one rejection case). G3R-T and G4R must pass their own validation checks, and tampering with any binding field must trigger rejection.
- Node features. Use S0 of N-anon-s (8H anonymized token NPZ) with the same assembly procedure as 8H. (r16 note: by the time EP7 ran, the user had changed D1 to make original names the primary view. See ep7_original_v1.)
- Runtime version. Bind only the list of modules on the training path under scripts/edge_sem (as in NS-P1b). For read-only verification of completed fits, compare against sealed records, excluding current code from the comparison.

## 2. P2 registration
Before any training, write scripts/edge_sem/artifacts/protocol_p2/registration.json with the definition of P2, itemized differences from the 8H configuration, primary hypotheses H1/H2, the Holm family, mandatory reporting items, and the status of D1–D3. Training may begin only after this file has been committed.

## 3. GPU memory probe (GPU, authorization required)
Measure peak GPU memory usage for G3R, G3R-T, G4R, and G4R-A on one fold each of reentrancy_node and access_control_node. If usage exceeds 3.5 GiB, stop and report. Propose a solution using the sharing rules in 3.1 or computing psi in blocks.

## 4. User confirmation (r2)
Before training, scripts/edge_sem/artifacts/protocol_p2/decisions.json must exist and record the user’s decision for each of D1–D3 (confirmation or the specified alternative) and the date. If this file is missing, or if any item lacks both confirmation and a corresponding alternative, stop. Do not train.

## 5. Edge parameter pilot (training, single fold, norms only)
Train G4R-A once on fold 0 of reentrancy_node (P2). Report only the evolution by epoch and final values of the Frobenius norms of u and U for each layer. Do not read or report any outer_test or inner_val metrics. Exclude this fit from all comparisons. Apply the preregistered rule that if all final norms of u and U are < 1e-3, stop and report. Otherwise proceed as usual.

## 6. Training
G3R × 2 node-level tasks × 10 folds = 20 fits (P2). Execute once the authorization file is ready. Upon completion, report BF1 by fold and the distribution of best epochs, and compare with G3R from 8H (descriptive only).

## Acceptance
All 20 fits succeed and pass read-only verification. PROGRESS.md records GPU memory usage, time per fit, and results.
```

### 4.10 EP8: Stage E-A (training)

```text
# EP8: Stage E-A (G3R-T, G4R, G4R-P, training)

## 0. Decisions and registration (r16, complete before training)
- Record the user’s exact choice of 2026-11-11 (“Original + anonymized check”) in scripts/edge_sem/artifacts/ep8_v1/decisions.json, referencing EP7’s ep7_original_v1/user_decision.json. H1/H2 remain on the original-name view. The same set of profiles on the anonymized view serves as a preregistered descriptive sensitivity analysis.
- Append the registration to ep8_v1/protocol_p2/registration.json (leave the committed EP7 registration unchanged). Primary view = original names. Sensitivity view = N-anon-s. Exclude sensitivity results from the Holm family. See Section 2 for mandatory reporting items. Generate authorization and begin training only after committing this registration.

## 1. Training (P2, execute after authorization, serially on a single GPU)
- Primary batch (original-name view). 2 node-level tasks × {G3R-T, G4R, G4R-P} × 10 folds = 60 fits. For the G3R baseline, reuse the 20 results from ep7_original_v1 (read-only verification without retraining).
- Sensitivity batch (N-anon-s view). 2 node-level tasks × {G3R, G3R-T, G4R, G4R-P} × 10 folds = 80 fits. For G3R, use the step-zero initial values corresponding to the sealed but unexecuted anonymized preparation from EP7 (ep7_v1). EP7 established that the initial values are view-independent and bitwise identical. Reference the original files directly without copying weights.
- Complete the primary batch before executing the sensitivity batch. Use separate plans, seals, and authorizations for the batches. Keep the results separate. Random edge seed for G4R-P = constructor seed. Stop on any failure without automatic retries or reductions in configuration.

## 2. Analysis (scripts/edge_sem/analysis_ea.py)
- Primary analysis (original names). Compute H1 under 3.6 (G4R − G3R-T and G4R − G4R-P for reentrancy_node, corrected in r14). Use the larger of the two p-values for H1. Perform Holm adjustment in EP9 together with H2, reporting the unadjusted p-value here. Treat G3R-T − G3R as a secondary contrast and access_control_node results as descriptive. Report fold-level differences and the number of folds with a difference of 0 (handle ties with zsplit as in stats.py).
- Sensitivity analysis (N-anon-s). Compute the same paired differences and unadjusted p-values as in the primary analysis. Present them alongside the corresponding primary results and label them descriptive.
- Mandatory descriptive analyses for both views. Report fold-level error counts and relative error reductions, the pooled confusion matrix, and pooled counts and Wilson intervals stratified by SolidiFI/non-SolidiFI. Directly invoke confusion, metric_counts, wilson, and the stratification definitions from frozen scripts/DFG/dfg_v2/diagnostics8c/scoring.py without copying them. Include the frozen 8C lexical_identifier_rule baseline on the same strata, a node-level table of non-SolidiFI positives, a case-by-case table of persistent false negatives, and BF1 for two F4/attrs rule baselines (using only F4 edges and attributes, without learning).
- Write scripts/edge_sem/EP8_REPORT.md.

## 3. Code organization (r16, user requirement)
Add only scripts/edge_sem/analysis_ea.py (keep analysis and report tables together as a cohesive unit) and scripts/edge_sem/recon/ep8_run.py (single entry point for preparation, sealing, authorization, and scheduling). Retain execution.py, feature_views.py, and trainer.py for execution and the frozen implementation for scoring. Do not add copies of the executor, trainer, or scorer. Test files are exempt from this restriction.

## Acceptance
All 60 primary and 80 sensitivity fits succeed and pass verification. The report is complete. Under r17, add the correction record github_sync_20261112T060127Z.correction.json for github_sync_20261112T060127Z.json (list edge_profile for the 11 receipts and explain that the original profile field refers to the base DFG profile. Leave the original file unchanged). All subsequent synchronization records must include edge_profile. Regardless of the results, leave the registered hypotheses and profiles unchanged. After the EP8 report, the user will confirm the view arrangement for EP9 (whether E-B should also include an anonymized sensitivity batch).
```

### 4.11 EP9: Stage E-B and freezing (training)

```text
# EP9: Stage E-B (G4R-A, G4R-Aπ, G3R-TA, training) and design freeze (rewritten in r18)

## 0. Decisions and registration (complete before training)
- Record the user’s exact choice of 2026-11-12 (“Original + anonymized (Recommended)”) in scripts/edge_sem/artifacts/ep9_v1/decisions.json, referencing ep8_v1/decisions.json. Perform H2 and Holm adjustment on the original-name view as registered. Use the same set of profiles on the anonymized view for a preregistered descriptive sensitivity analysis.
- Append the registration to ep9_v1/protocol_p2/registration.json (leave the committed EP7 and EP8 registrations unchanged). H2 = positive mean differences for both G4R-A − G4R and G4R-A − G4R-Aπ on reentrancy_node, original names, best, BF1. Use the larger of the two unadjusted p-values. Holm family = {H1 (read the sealed unadjusted original-name H1 p-value from ep8_v1/results/summary.json in read-only mode), H2}. Exclude anonymized results from the family. See Section 2 for mandatory reporting items. Generate authorization and begin training only after committing this registration.

## 1. Training (P2, execute after authorization, serially on a single GPU, starting the anonymized batch only after completion and acceptance of the original-name batch)
- Original-name batch. 2 node-level tasks × {G4R-A, G4R-Api, G3R-TA} × 10 folds = 60 fits.
- Anonymized batch (N-anon-s). The same 60 fits.
- Reuse results without retraining. For both views, take G4R and G3R-T from ep8_v1 (primary for original names, sensitivity for anonymized names). Take original-name G3R from ep7_original_v1 and anonymized G3R from ep8_v1 sensitivity. Reference these results only after read-only verification of receipts and seals.
- Always obtain attributes from artifacts/ep6_v1/attributes/<task>/manifest.json and F4 from f4_v2. Generate G4R-Api permutations using placebo.py with the constructor seed.
- Initial-value gate (preparation stage, CPU, every fold of each task). (1) In G4R-A and G4R-Api, parameters sharing names with G4R parameters must be bitwise identical to the step-zero initial values of G4R for the same fold in EP8. All new u and U values must be 0. Initialize the encoder with the constructor seed. All initial values of G4R-Api and G4R-A must be bitwise identical. (2) In G3R-TA, parameters sharing names with G3R-T parameters must be bitwise identical to the initial values of G3R-T for the same fold in EP8. (3) For fold 0 of each task, initial logits for G4R-A and G4R must be bitwise identical on CPU in eval mode (when u = U = 0, the edge term is 0). The same applies to G3R-TA and G3R-T. Stop and report any violation.
- When initial values are independent of the view, reference the same file directly for both views (as in EP8). The fast assembly procedure approved in EP8 for preparation may be reused, but first establish bitwise equivalence to full assembly for each task × profile combination. Formal workers must always use full assembly.
- Stop on any failure without automatic retries or reductions in configuration.

## 2. Analysis and reporting
- Primary analysis (original names). Compute H2 as registered in Section 0. Report Holm-adjusted p-values and conclusions for H1 and H2 (two-hypothesis family). Explicitly state that the unadjusted H1 result of p = 0.1997 was already nonsignificant and that Holm adjustment does not change this conclusion. G3R-TA − G3R-T (adding attributes alone, without adding E1 edges) is a secondary contrast.
- Sensitivity analysis (anonymized names). Compute the same paired differences and unadjusted p-values as in the primary analysis, present each alongside its primary counterpart, and label the results descriptive and outside the testing family.
- Mandatory descriptive analyses (both views, same definitions as EP8). Report fold-level differences and the number of folds with a difference of 0, fold-level error counts and relative error reductions, the pooled confusion matrix, stratified SolidiFI/non-SolidiFI counts and Wilson intervals, and the frozen 8C name-rule baseline (invoke diagnostics8c.scoring directly). Include a node-level table of non-SolidiFI positives, a table of persistent false-negative cases, and two F4/attrs rule baselines without learning.
- Mechanism description. Read the norms of u_r (by relation) and U_f (by family) for each layer from the best checkpoint of each fit. On incoming edges of outer_test target nodes, compare the distributions of attention bias u_rᵀφ_e for positive and negative targets (summarize by relation family, descriptively, without statistical testing). Read weights only locally and report only aggregate figures.
- Write scripts/edge_sem/EP9_REPORT.md. Summarize E-A and E-B in scripts/edge_sem/EDGESEM_REPORT.md, covering all registered contrasts for both views, Holm conclusions, comparisons with the name rule, results for the non-SolidiFI stratum, and the list of limitations in Section 4.

## 3. Code organization (user requirements for functional cohesion, hierarchical directories, moderate modularity, and a limited file count)
- Add only scripts/edge_sem/analysis_eb.py (E-B analysis, Holm adjustment, and EDGESEM summary, reusing analysis_ea functions by import without copying) and scripts/edge_sem/recon/ep9_run.py (single entry point for preparation, sealing, authorization, scheduling, and freezing, with imports of ep8_run helpers permitted).
- Leave analysis_ea.py and recon/ep8_run.py unchanged (frozen EP8 verification binds their SHA digests). If a shared function must change, first stop and explain why. Retain execution.py, feature_views.py, and trainer.py for execution. Do not add copies of the executor, trainer, or scorer. Test files are exempt from this restriction.

## 4. Freeze
Write scripts/edge_sem/artifacts/frozen_schema/schema.json and its seal with the following contents.
- Version edgesem-v1, relation lists (RELATION_FAMILY, NEW_RELATIONS, PROFILES), EDGE_FEATURE_NAMES, core_indices, context_indices, E3 hyperparameters (encoder dimension 16, hidden dimension 32, zero initialization of u/U), P2 definition, and seed rules.
- Artifact references including the manifest SHA digests for f4_v2 and ep6_v1/attributes and the anon_binding/8G version.
- View decision D1 designating original names as primary and anonymization as a preregistered descriptive sensitivity analysis (EP8, EP9).
- SHA digests of all production implementation files (.py files under scripts/edge_sem outside tests and recon).
- Known limitations (continue reporting these in the server stage). The frozen projection excludes fallback/receive function nodes, so MOD_APPLY counts them as not_in_graph (report by owner type in E-C0). The anonymization gate actually covers approximately 16%/14% of attribute rows and 3 library calls per task. Report the proportion of cases in which bit 61 is indeterminate because the pragma lacks an upper bound. Bits 46/50/51/53 are near-endpoint features on the source side. The MOD_APPLY guard type bit is always 47. Functions with modifiers and synthetic nodes lack a semantic CFG (unk_cfg). ENV/state edges have no source for use_context. The original-name view exhibits name leakage (name rule ≥ model).
The server stage (E-C0, E-C, E-D) may use only these frozen contents. Any change requires a new version number and justification.

## Acceptance
All 60 original-name and 60 anonymized fits succeed and pass verification. Both reports are complete, and the frozen files are committed. Regardless of results, leave the registered hypotheses and profiles unchanged. Do not proceed automatically to the server stage.
```
