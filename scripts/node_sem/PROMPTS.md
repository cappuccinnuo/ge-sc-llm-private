# MANDO-LLM node semantic augmentation (NodeSem v1) — design and Codex implementation prompts

Revision r31 (2026-11-09). Design and review by Claude. Implementation by Codex.

**Changes from r30 to r31**. A comprehensive review of the NodeSem design (section 5X) found no implementation errors but identified four categories of design issues. Name leakage and the training protocol determine whether the existing results are interpretable. I was wrong to cancel N-D in r29. It serves as a leakage control in addition to providing a secondary view. The proposed improvements await user decisions and have yet to be formulated as prompts.

**Changes from r29 to r30**. NS-P9 passed review (section 5W). I accepted Codex’s corrections to three of my statements. Added **NS-P9b** (section 5.12b, read-only, CPU, recommended) to count positive and negative training examples by vulnerability pattern instead of node type and test whether limited diversity of patterns among positive training examples explains persistent false negatives.

**Changes from r28 to r29**. NS-P8b passed review (section 5V). NS-P9 was rewritten as a read-only summary of the local NodeSem phase and analysis of persistent false negatives, without training or LLM calls. The original N-D batch was canceled because the original-name view was already primary. Milestone M6 was updated accordingly.

**Changes from r27 to r28**. NS-P8a passed review (section 5U). Under the preregistered continuation rule, condition b was met and NS-P8b is next. NS-P8b now reuses the independent adapters and initial-value pairing procedure from N-C1. The wording changed from “the student cannot perform better” to “stop if the teacher yields no gain.” The original NS-P9, which treated the original-name view as a secondary endpoint, no longer matches the current protocol. It will be rewritten as a summary prompt after NS-P8b.

**Changes from r26 to r27**. NS-P7c passed review (section 5T), and NS-P8a is next. NS-P8a now specifies that if the N-A S4 initialization files are no longer available locally, use node_sem.init to reconstruct them deterministically and verify them against the sealed parameter digests.

**Changes from r25 to r26**. On 2026-11-08, the user decided to (1) run describe_v2 locally on the full dataset with the current 3B model, removing the role field from teacher text (this rule applies only to the current 3B model and must be reassessed if the model changes), and (2) design experiments for the local LLM phase, omitting nonessential controls. The resulting changes follow.
- Added **NS-P7c** (section 5.10c) for full generation, teacher vectors without role and two required read-only diagnostics.
- Split NS-P8 into **NS-P8a** (S6 = S4 + teacher vectors, first assess the upper bound and decide whether to continue under a preregistered rule) and **NS-P8b** (student distillation, S5 and S8 only if S5 yields a gain).
- Omitted nonessential controls include judge_v2 generation and S7 (control for leakage of evaluative content), S2-based LLM variants, teacher text variants with role and the CODE-only signal probe.
- Section 4.8 removes the student’s auxiliary role loss for the 3B model (precision of the role targets is only approximately 70%).

**Changes from r24 to r25**. NS-P7b review (section 5S). Execution and code were correct, but the second pilot still failed. NS-P8 requires the complete set of teacher vectors and cannot yet begin as designed. The user must choose among three paths.

**Changes from r23 to r24**. NS-P7 pilot review (section 5R). The pilot was correctly classified as unsuccessful under the preregistered criteria. However, part of the failure arose from metric and template defects I left in section 4.7 (unnormalized subscript paths, overlapping role categories, a self-contradictory judge template and missing contract names in prompts). Added **NS-P7b** (section 5.10b). First seal the corrected metrics and describe_v2 template, then conduct a second pilot on 50 new functions with no overlap. Numerical thresholds remain unchanged.

**Changes from r22 to r23**. Completed the full design for NS-P7 (LLM descriptions) in section 5.10 at the user’s request. Updated section 4.7 to reflect the current procedure. Generate prompts from original-name source code and consistently rename identifiers to a_k at the prompt level, independently of the view. Added preregistered pilot acceptance criteria, stratified sampling for non-SolidiFI cases and read-only diagnostics of teacher vectors. All my unimplemented recommendations are labeled [Proposed, not implemented] and listed together at the end of NS-P7 and after section 4.12. Each requires a separate user decision.

**Changes from r21 to r22**. NS-P6c2 passed review (section 5Q) and requires no corrections. The diagnostic phase is complete. The user will choose between “NS-P7 (LLM descriptions)” and “a small batch targeting STATIC.”

**Changes from r20 to r21**. NS-P6c review (section 5P). Added a small CPU correction, **NS-P6c2** (section 5.9c2). Compute redundancy probes only on nodes to which each field applies. The original probes used all nodes, confounding the AUC with recognition of node types. Add a sensitivity analysis restricted to statement/condition nodes for the non-SolidiFI signal probe. NS-P7 remains on hold.

**Changes from r19 to r20**. NS-P6 (N-B) review (section 5O). Added **NS-P6c** (section 5.9c), an evaluation-only diagnostic prompt requiring no training. Correct the recorded reason for the missing N-A weights (deliberate deletion by the user), specify weight retention and Git size rules and use existing N-B checkpoints to test two explanations, “ineffective gating” and “redundant information.” Defer NS-P7 until the evaluation conventions are settled.

**Changes from r18 to r19**. NS-P5A (240 N-A training runs) passed review (section 5N). NS-P6 adds execution details and post hoc descriptive items based on N-A results, explicitly labeled as post hoc and for descriptive use only.

**Changes from r17 to r18**. NS-P5A adds section 0b (runtime optimization and execution order without changing results) and section 0c (background execution independent of the Codex session and network, sleep prevention and interruption recovery). In 8H, each fit took approximately 143 seconds of wall time, including approximately 102 seconds of training. NS-P4b stage logs for NodeSem on reentrancy_contract/S4 show approximately 90 seconds for pre-training construction and verification, 27 seconds for GPU transfer and binding, and 18 seconds for post-training acceptance. The first 8H run was interrupted at 71/170 when Windows slept for approximately 80 minutes.

**Changes from r16 to r17**. NS-P5 passed review (section 5M). NS-P5A now specifies how to bind the production worker (record an execution revision without changing the sealed plan), prohibits reuse of the 1-epoch smoke-test override and clarifies the relationship between local and server batches.

**Changes from r15 to r16**. NS-P4b passed review (section 5L). In accordance with EXPERIMENT_POLICY (original names primary), the batches and preregistration in section 4.12, NS-P5, NS-P5A and NS-P6 were rewritten. Replace reuse of the anonymized 8H S0 results with a new original-name S0o run. N-A comprises {S0o,S1o,S2,S4}×{G0,G3R}=240 runs. N-B adds the S4m name control. All comparisons require identical device types and TF32 settings. SolidiFI/non-SolidiFI stratification is preregistered for descriptive reporting.

**Changes from r14 to r15**. NS-P4 review (section 5K). Added **NS-P4b** (section 5.6b, to be completed before NS-P5). Correct the absolute 100 MiB GPU memory threshold I specified in NS-P4. The 8H S0 baseline itself had only 44–74 MiB of minimum free memory on the same task. Use a threshold relative to 8H and complete GPU functional acceptance. Include node type in the modality dropout seed.

**Changes from r13 to r14**. NS-P3b2 passed review (section 5J), and NS-P4 is next. Section 3 of NS-P4 adds registration and verification of the original-name S0o/S1o configurations required for paired baselines when original names are primary.

**Changes from r12 to r13**. NS-P3b review (section 5I). Added a narrowly scoped corrective prompt, **NS-P3b2** (section 5.5b2, to be completed before NS-P4). Implement the approved but unencoded “one-level checked arithmetic” in STATIC, preserve true bits supported by conclusive evidence when the group status is unknown and stop assigning unknown to parameter provenance in CTX. NS-P4 now derives configuration dimensions from the carrier and registers a masked CTX control configuration.

**Changes from r11 to r12**. NS-P3a3 passed review (section 5H), and NS-P3b is next. The recommendation on view selection in section 5H awaits the user’s decision.

**Changes from r10 to r11** (after the NS-P3a2 review, see section 5G). Added a narrowly scoped corrective prompt, **NS-P3a3** (section 5.5a3, to be completed before NS-P3b). Correct missed conjunctive sender guards due to frozen grammar misparsing, misclassification of `throw` as an unresolved state name, three-valued logic for unknown summary fields, the targets affected by group K unknowns and one expression dependent on the networkx version. NS-P3b was rewritten under the current EXPERIMENT_POLICY (original-name view) and the field-specific unknown_fields of facts v1.1. A CTX control without variable names was added.

**Changes from r9 to r10** (after the NS-P3a review, see section 5F). Added a corrective prompt, **NS-P3a2** (section 5.5a2, to be completed before NS-P3b). Correct erroneous propagation of unknown state facts across an entire function, revise guard handling of disjunctions composed exclusively of sender comparisons and add name-independence tests. The EXPERIMENT_POLICY.md written during NS-P3a (switching exclusively to the original-name view) conflicts with this document’s primary endpoint design. See section 5F. User confirmation is pending.

**Changes from r8 to r9** (design review before NS-P3 delivery). Checking M2/M3a against real source code from 7 vulnerability categories showed that the original design focused chiefly on reentrancy and access control and could not express the central patterns of the other 5 categories. Sections 4.5 and 4.6 and NS-P3 were rewritten.
- M3a now adopts a general design (approximately 200 dimensions). Add call target/amount/data categories, uninvoked `.call.value(x)`, separate return value checks in require and if, external calls inside loops, array length changes, hashing and ecrecover, uses of environment values (arithmetic, hashing, guards, state writes and calls), arithmetic operand type widths and provenance, `unchecked` blocks, authorization variables (name-independent), state variable declaration nodes (group K), function summaries (group L), contract summaries (group M), the node’s own condition (group D3) and standardized unknown bits (group N).
- Add guard rules 5′ (modifiers of the form `if (msg.sender == owner) _;`) and 6 (one level of internal checking functions). Exclude `||` from valid combinations of equality tests.
- Clarify the principles. No vulnerability category names may appear in code. Exclude compiler version features because their association with data provenance creates a shortcut. Normalize version-specific syntax to the same facts. Keep unknown distinct from false. The only exception involving names is “function and contract names differ only in letter case.”
- M2 adds CALL, LOOP, COND, STATE_DECL, FN_SUMMARY and CONTRACT fields and more TO sink types.
- Split NS-P3 into NS-P3a (facts and tests, including smoke tests on source code for the remaining 5 categories) and NS-P3b (M2 encoding, M3a vectors and modality files), with review between them.

**Changes from r7 to r8** (after the NS-P2b review, see section 5E). NS-P2b passed acceptance. Proceed to NS-P3. Correct the erroneous explanation for residual names in section 5D. Update the shared context’s document verification command to reflect actual doc_check usage (`--expect-cjk` and `path:pre-append-byte-count`).

**Changes from r6 to r7** (after the NS-P2 review, see section 5D). Review confirmed the NS-P2 data and code. However, all Chinese text written by NS-P2 in four document locations (NS_P2_REPORT.md, the NS-P2 section in PROGRESS.md, the NS-P2 section in HANDOVER.md, and training_changes §74) was replaced with literal `?` characters, making recovery impossible. Added a corrective prompt, **NS-P2b** (section 5.4b, to be completed before NS-P3), to rewrite these four sections, add document write checks and conduct a read-only diagnostic of numbering effects. The shared context now includes a document encoding invariant. Anonymized M2 text retains the 8G per-file numbering convention (section 4.5).

**Changes from r5 to r6** (after the NS-P1b review, see section 5C). NS-P1b passed acceptance and NS-P2 may begin. Correct the r5 characterization of the r4 initialization scale (one cannot assert that r4 “cannot learn”). NS-P2 now specifies the carrier contract for modality manifests and the rule requiring feature regeneration after producer code changes.

**Changes from r4 to r5** (after the NS-P1 review, see section 5B)
- Review confirmed NS-P1 S0 equivalence, 60 initialization digests and 3 user-approved procedures. Added a corrective prompt, **NS-P1b** (section 5.3b), which must be completed before NS-P2.
  1. **Separate runtime version binding rules**. Currently `execution.load` requires all .py files under `scripts/node_sem` to be byte-identical to their sealed versions. Adding even one file in NS-P2 would prevent read-only verification of the NS-P1 acceptance plan. Subsequent N-B references to N-A results and summary reporting would also fail (this is why 8H needed two runtime revisions). Instead, starting a new fit requires an exact runtime version match. For read-only verification of completed fits, compare the runtime version recorded at sealing with the launch record of each fit, without comparing current code. Restrict the NodeSem runtime version to an inventory of modules on the training path.
  2. **S1 initialization scale**. The r2–r4 specification of N(0, 0.02) for EmbeddingBag was a design error. After mean pooling, each node vector has a standard deviation of approximately 0.02/√L (L is the node’s token count). After a Xavier-initialized Linear(64,128), the order of magnitude is approximately 10⁻³. Full-graph training performs only 1 Adam update per epoch, with a learning rate starting at 0.0002 over 50 epochs. S1 would receive almost no input signal during the first few epochs, making the S1−S0 comparison unfair under early stopping (patience 7). Switch to the default EmbeddingBag initialization N(0,1) (set row 0 to 0) and apply a shared LayerNorm(64) after pooling. This decision predates all S1 training and is independent of the results.
- Shift the emphasis of feature perturbation acceptance tests to the feature producers (NS-P2/P3/P7). The carrier only copies precomputed vectors, limiting the evidentiary value of perturbation tests on the carrier (section 4.2).
- G0 and G3R share a single feature manifest (all F3 nodes form the full set, and G0 selects only the original nodes). Implement this in NS-P2 (section 4.2).

**Changes from r3 to r4** (after the NS-P0 review. NS-P0 passed acceptance, see section 5A)
- Accept the three design issues raised in NS-P0 and record decisions (sections 4.2, 4.5 and 4.6, NS-P3).
  - NS-Q1. The `label` field is a structural DOT label from the generator (code text + AST anchor), distinct from a vulnerability label. Only the frozen Projector may use it for AST identity alignment. Exclude it from all feature text.
  - NS-Q2. Read variable names only from sealed F3 L1 evidence (Symbol.name, Symbol.kind) and state_vars on L2 edges, then apply the 8G bijection. Do not use Symbol.id, spans or file paths.
  - NS-Q3. Use lexical AST rules with polarity for guards (preceding require/assert, containment in an if branch, early-exit if and modifier prefixes). Discontinue guard inference from dominance by if/while conditions. Use the CFG only for order and reachability. Mark unsupported functions unknown.
- Correct three errors in the design itself.
  - For S1 embeddings, use a single `EmbeddingBag(V, 64, mode="mean")` shared across the model. The r3 proposal of one Embedding(V,128) per node type requires 17×4.10 million ≈ 70 million parameters. Masked averaging also requires materializing an N×512×128 intermediate tensor, exceeding local memory.
  - The layer-count fallback must be `cfg.layers if spec.layers is None else spec.layers` (the r3 expression `spec.layers or cfg.layers` changes 0 layers to 2).
  - Verify the 8H runtime version through the effective revision chain in `benchmark_v2.execution.load` (runtime_resume_v2) instead of requiring literal equality with runtime in the original plan.
- Remove the HCG’s own CFG edges as a fallback because they include interprocedural edges (88/1/147/67).
- Begin NS-P1 by independently recomputing tensor digests for 60 initializations (omitted from NS-P0 because of approval restrictions). The user must explicitly approve torch.load in Codex for local files with verified SHA digests.
- Add one GPU memory probe in NS-P4 (authorization required) because minimum free memory across the entire GPU was only 44 MiB for the reentrancy contract task with G3R in 8H.

**Changes from r2 to r3** (supplementary DFG review, preserving the design structure and NS-P0)
- Offline GPU jobs must check the GPU lock and must never overlap with training (invariants in 5.1).
- The primary endpoint is near its ceiling. Also report per-fold error counts and relative error reduction for the primary comparison (descriptive only).
- For reentrancy, additionally provide a node-level table of non-SolidiFI positive cases and false positives.
- The LLM pilot may run on the CPU in parallel with N-A.
The branch is `node-sem`, created from `dfg-v2@ffc48d79`. All new code, documentation and artifacts reside in `scripts/node_sem/`, separate from `scripts/DFG/`.

**Principal changes from r1 to r2**
1. Feature integration now uses a “token attribute carrier” (section 4.9). Reuse dfg_v2 model construction, registration verification, checkpoint binding, input protection and the benchmark_v2 trainer unchanged. Leave the authors’ code and `scripts/DFG/**` intact.
2. Address an additional leakage source. Spelling attributes on DFG edges contain original names. The primary view must first map them to anonymized names through the within-file 8G bijection (section 4.2).
3. Rename feature configurations S0–S8 to distinguish them from graph store versions F0–F3.
4. Rewrite the prompts to specify functions, data formats, call sequences, tests and acceptance criteria, drawing on Prompts 1–9 in “Mando-LLM paper analysis” (oracle cases, LLM schema, fidelity formulas, distillation leakage checks and related details).

---

## 1. Current status based on repository code and three record documents

### 1.1 Repository structure and existing changes

- **Original authors’ code** (`process_graphs/`, `sco_models/`, `node_classifier.py`, `graph_classifier.py`) already contains local modifications. Preserve the following changes under section 2 of HANDOVER and the shared DFG context.
  - Restoration of call edge types, corrections to end_if/end_loop and the EarlyStopping message.
  - Special handling of DATA_DEF_USE in `reflect_graph`.
  - GRADIENT FIX in `model_hgt`.
  
  NodeSem makes no further changes to the authors’ code.
- **DFG v2** comprises `scripts/DFG/dfg_v2/` (approximately 32,000 lines) and `benchmark_v2/` (the benchmark v2 runner for 8D–8H).

### 1.2 Inputs provided by DFG v2

- **Graph storage** uses `graphs_v2_r1/store.json`, covering F0 (the authors’ original graphs) through F3.
- **Profiles** include G0, G1R, G2R, G3R and G3. Relation names are `DATA_DEF_USE`, `WRITES_STATE`, `READS_STATE`, `ENV_FLOW` and their respective `REV_*` counterparts.
- **Auxiliary nodes** consist solely of `env_source`. Existing declaration nodes serve as intermediaries for state variables in L2.
- **Original node attributes** are `code`, `label`, `method`, `node_info_vulnerabilities`, `node_source_code_lines`, `node_type`, `source_file`, `token` and `type_label`.
  - The `code` text comes from files cleaned by the authors, with comments and blank lines removed.
  - The `token` attribute is a float32[512] array storing codet5p-770m token IDs with right padding of 0.
- **Node types** are `contract_declaration`, `function_definition`, `constructor_definition`, `modifier_definition`, `new_variable`, `expression_statement`, `return`, `if`, `end_if`, `for`, `while`, `end_loop`, `continue_statement`, `library_declaration`, `interface_declaration`, `struct_declaration` and `env_source`.
  - The HCG has nodes for modifier definitions but none for modifier invocations.

### 1.3 Model and training paths (implementation details required for NodeSem integration)

**Model construction and forward pass**
- `dfg_v2/model.py::_construct`
  - For `inside_token`, `_features(model)` calls `gu.get_node_token(model.nx_graph)` to read each node’s `token` attribute.
  - The value of `in_size` is the feature dimension.
  - `adapt_ws = [nn.Linear(in_size, 128)]`, one per node type.
- The authors’ forward method performs only `h[ntype] = F.gelu(self.adapt_ws[n_id](G.nodes[ntype].data['inp']))` before passing the result through `gcs` and `classify`.

**Verification chain**
- The function `dfg_v2/model.py::validate_registration` (called by `benchmark_v2/runtime_model.py` and `benchmark_v2/checkpoint.py::validate_binding`) reruns `_features(model)` and compares the output bitwise with `inp` in the graph.
- The function `paper_runtime.validate_registration` checks only whether `len(adapt_ws)` equals the number of node types.
- The function `benchmark_v2/checkpoint.py::validate_binding` verifies the file SHA digests for `graph`, `folds`, `labels`, `label_view`, `feature_view` and `feature_npz` in the binding.

**Training and auditing**
- The function `benchmark_v2/trainer.py::fit(model, parts, task, labels, config, dest, binding, original_ids, support, memory_guard)` uses Adam + OneCycle, selects best by inner_val loss and scores outer_test only after training.
- The function `benchmark_v2/support.py::gradient_audit` traverses `model.gcs`. Whenever the profile contains a v2 relation with training support, the v2 message parameters must have gradients. Consequently, models with 0 layers are restricted to G0.

**Runner**
- The module `benchmark_v2/execution.py` hard-codes the 8H `DEFAULT`, `VERSION` and plan structure. Use it as a reference for adaptation. Do not call its `load`/`construct` directly.
- Its runtime version binding uses `experiment/run.py::_code_refs()`, which enumerates all `.py` files under `scripts/DFG/**` and `sco_models/**`, excluding artifacts and tests.

**Two direct consequences**
1. **Adding any new `.py` file under `scripts/DFG/` changes the runtime version binding for earlier plans**, causing 8B/8H verification to fail. This is a technical requirement for placing NodeSem under `scripts/node_sem/`.
2. **GPU lock**. NodeSem must use the same lock at `scripts/DFG/experiments/artifacts/dfg_v2/.training.lock` through `experiment/run.py::_Lock`.

### 1.4 Retained benchmark v2 protocol

- **Features** use N-anon-s. For all HCG nodes, 8G has generated renamed `code` (`benchmark_v2/anon_parity.py::node_code_view`), renamed source files (`prepare_spelling.load_result`) and anonymized token feature NPZ files (original and anonymous views).
- **Folds** follow the 8D grouped nested splits, with 5 folds for contract tasks and 10 for node tasks.
- **Labels** use L-audit (C1 as the target, C2 exclusions masked).
- **Other settings** include seed=1 and local_dev_v1. See 8H for the training configuration (Adam + OneCycle, 50 epochs, patience 7, delta 0.001, hidden 128, 2 layers, 8 heads, shared_projection, mean).
- **Initialization** uses constructor seed = 10000 + fold + 1000·[contract task] and fit seed = constructor + 1000000. For each (task, fold, profile), 8H sealed the initialization before any updates.

### 1.5 Evidence motivating node augmentation

**8H results (L-audit, best, mean BF1% across folds)**

| Task | G0 | G3R | G3R − G0 |
|---|---:|---:|---|
| Reentrancy nodes (DFG primary endpoint) | 98.09 | 99.12 | +1.04, 10/10 folds, Holm p=0.0078 |
| Access control nodes | 97.71 | 98.35 | +0.64 (descriptive) |
| Reentrancy contracts | 93.68 | 95.02 | +1.34 (descriptive) |
| Access control contracts | 91.02 | 93.01 | +1.99 (descriptive) |

**Limitations of node features**
1. The features are raw IDs (approximately 0–32k) passed directly to a linear layer as floating-point values.
2. The attention probe in Prompt 5 showed that first-layer attention concentrated almost entirely on one neighbor (maximum head weight ≥0.99 for 96–99% of heads on `next_line` and 98.6–99.8% on `READS_STATE`).
3. Results from 8C/8D show that these features are extremely sensitive to positional changes.
4. In 8D-A, many predictions for access control flipped because of function context. Changing the enclosing function’s name altered the prediction even when the node’s own text remained unchanged.

**Semantic gaps**
- The access control keyword baseline is saturated at 99.5. The reentrancy keyword baseline is 85.6.
- Only 2/20 real access control positives were detected. The checks `require(tx.origin == owner)` in phishable and mycontract were missed. The SolidiFI template compares tx.origin with a parameter, whereas these two files compare it with a state variable.
- Three types of information are missing from the graph — guard dominance, modifier application and constructor identity.

### 1.6 Unresolved issues in the records relevant to this design

- **L-audit is a diagnostic label view and cannot serve as a gold standard.** Manual dependency verification (512/111 entries) remains incomplete.
- **Single-seed local execution.** Cross-validation folds share training data. Forward passes on the complete fixed graph constitute a transductive setting.
- **SolidiFI samples predominate** (40/57 access control files and 40/71 reentrancy files in the node tasks). Non-SolidiFI positives are scarce (20 for access control, 32/33 for reentrancy).
- **`gu.get_node_token` concatenates rows individually with `torch.cat`**, giving O(n²·D) complexity. CPU preparation was already slow in 8H. Keep the NodeSem carrier dimension D at or below 1000 and measure it in NS-P4.
- **Git pushes from WSL previously failed because of DNS issues** (resolved by 8D). Codex must not push unless requested by the user.

### 1.7 Constraints

- Training runs offline with Python 3.7.12, PyTorch 1.8.1+cu111, DGL 0.6.1, transformers 4.30.2 and tree_sitter 0.20.4.
- The local GPU is an RTX 3050 with 4 GiB. The mando environment cannot run modern LLMs or sentence-transformers.

---

## 2. Confirmed decisions

1. **Primary view**. Benchmark v2 (N-anon-s + grouped folds + L-audit) is the sole primary endpoint. The original-name view is a preregistered secondary endpoint. Reporting is mandatory, but conclusions must not be based on it.
2. **Execution location**. Run everything locally first (including the pilot with a 3B-class LLM), then repeat on the server. Keep the two sets of results separate.
3. **Code location**. Use a new directory `scripts/node_sem/` and a new branch `node-sem`. Reuse `scripts/DFG/**` only through imports. Leave the authors’ code and `scripts/DFG/**` unchanged. Do not add any files under `scripts/DFG/`.
4. **Compilation and IR**. Retain the MANDO-LLM approach without a compilation dependency for now. Implement M3a fact extraction with a replaceable backend (currently AST only). Once a component can compile all contracts, add an IR backend that emits the same fact schema.

---

## 3. Revisions to the original node augmentation design and their rationale

| # | Item | Original design | Revision | Rationale |
|---|---|---|---|---|
| 1 | Base graph and relations | “G2 graph,” `data_dep`, etc. | Use the four v2 relations in F3 graphs and conduct feature experiments on G0 and G3R | Consistent with the implemented DFG v2. G3R is the preregistered DFG primary endpoint profile. G\*=G3 is for reference only |
| 2 | Protocol | 5 seeds, ordinary KFold | Benchmark v2 with grouped nested folds, L-audit, seed=1, selection by inner validation only and Holm correction | Comparability with DFG results |
| 3 | Token verification | First step | Removed | Already verified in Prompt 0/4/5 |
| 4 | Addition of S1 | None | Learnable token embeddings with masked mean pooling | Distinguish gains from proper ID handling from gains attributable to pretrained knowledge |
| 5 | Text views | Original code | N-anon-s as the primary view and original text as the secondary view | Remove the SolidiFI name channel |
| 6 | Spellings on edges | Unaddressed | In the primary view, map to anonymized names via the 8G within-file bijection. Add a full-text leakage test | Spelling attributes on DFG edges contain original names. Omitting the mapping would reintroduce those names |
| 7 | Position information | Absolute line numbers such as `@L57` | Use only relative distances within functions | Absolute line numbers may correlate with injection locations |
| 8 | M2 successors (illustrated design) | Only `FROM` | Add `TO` with sink types (call argument, call value, guard, state write and return) | Reentrancy and access control require information on where values flow |
| 9 | Guards | Regular expressions for names such as owner | Structural operand categories and combinations of comparisons | The renamed view lacks “owner.” Comparing tx.origin with a state variable versus a parameter distinguishes phishable from the SolidiFI template |
| 10 | Modifiers and constructors | Only “protected by a modifier” | Add modifier resolution, sender-based guards in modifier bodies and constructor identity | Results from 8B/8C confirm all three are missing from the graph |
| 11 | Bag of syntactic features (illustrated design) | None | Add approximately 12 dimensions to M3a | Low cost, deterministic and name-independent |
| 12 | Auxiliary nodes | Placeholder text plus zero vector | Use the key itself as the text of `env_source` | Consistent with 8G |
| 13 | Presence bits and LayerNorm | None | One presence bit per modality. Apply LayerNorm first to continuous modalities | Distinguish missing values from genuine zeros and avoid repeating the attention saturation caused by raw ID scale |
| 14 | PCA | Fit per fold | Replace with learnable per-modality projections | At approximately 13,000–18,000 nodes per task, GPU memory is sufficient |
| 15 | Integration | Modify the forward method of `model_hgt` and the training script | Write concatenated vectors to the `token` attribute of an in-memory graph copy. Replace only the modules in `adapt_ws`. Preserve the authors’ code | Existing registration checks, checkpoints, input protection and trainer remain usable unchanged (section 4.9) |
| 16 | Initial values | Unspecified | Copy `gcs` and `classify` from the 8H zero-step initialization for the same (task, fold, profile). Initialize new modules with name-derived seeds | Paired initial values |
| 17 | Graph-free control (ORACAL) | Listed only as a risk | S4-noG uses the G0 graph with 0 HGT layers | Test whether graph structure still contributes |
| 18 | LLM | Local 7B model via an OpenAI-compatible interface | Pilot a 3B GGUF Q4 model locally (llama.cpp + JSON schema grammar constraints). Use a larger model on the server | 4 GiB of GPU memory cannot accommodate 7B |
| 19 | LLM input | Function source code | Rename identifiers, remove comments via the AST and renumber within each function by first occurrence. Generate relative line numbers from the AST and save their mapping to nodes | Renamed 8G source retains comments. Renumbering enables cache reuse for duplicate functions across files |
| 20 | Extraction environment | Unspecified | Run the encoder, LLM and sentence embedding model in the offline nodesem environment, emitting only files with SHA digests | The mando environment is constrained by py3.7 |
| 21 | S3/S4 on G0 | Unspecified | S3/S4 features derive from DFG analysis. On G0, S3/S4 therefore supply DFG information through features instead of edges. Interpret interaction terms accordingly | Avoid misinterpreting G0+S4 as free of DFG information |
| 22 | Exclusions | — | IR (this version), RAG, node selection by centrality, security analysis fields in the primary design (S7 control only) and edge descriptions (reserved for the third research contribution) | See section 2, item 4, and considerations of leakage and scope |

---

## 4. NodeSem v1 design

### 4.1 Overall architecture

```
F3 graph (DFG v2) + source AST (primary view N-anon-s, secondary view original text)
 ├─ M0 token IDs (8G anonymized features, 512) ──→ learnable embeddings + masked mean pooling (S1)
 ├─ M1 node code text → frozen code encoder → e_code (256)
 ├─ M2 DFG context (structured fields) → same encoder → e_ctx (256)
 ├─ M3a static behavior profile (AST backend, optional future IR backend) → b_static (approximately 200)
 └─ M3b function-level LLM description → sentence embedding t_sem (384, teacher, training only)
       M3c student MLP([e_ctx; b_static]) trained per fold → s_sem (384)
 → Concatenate into carrier vector x_v = [presence bits | modalities] and write to the token attribute of an in-memory graph copy
 → Construct with unmodified make_model → replace only adapt_ws with NodeSemAdapter → original HGT (G0 or G3R) → node/contract classification
```

### 4.2 General rules

- **Permitted node attributes** are `code`, `node_type`, `source_file` and `node_source_code_lines` (the latter two for alignment only, excluded from features). Graph edges and edge attributes may also be read.
  - The `label` field is a structural DOT label produced by the authors’ generator (node code text + a `-{AST id}-{type}-{first line}-{last line}` anchor). The vulnerability label is `node_info_vulnerabilities`. **Only the frozen `Projector`/`node_code_view` may read the structural label for AST identity alignment**. NodeSem’s own code must never read it. No part of it, including absolute line numbers in the anchor, may enter features.
  - Do not read `type_label`, `node_info_vulnerabilities`, `method` or any label or prediction files.
  - **Perturbation acceptance tests** are mandatory for every feature-producing module. (a) Modify `node_info_vulnerabilities`, `type_label` and `method` → bitwise-identical output. (b) Replace only the text preceding the anchor in `label` → bitwise-identical output. (c) Corrupt the `label` anchor → raise an explicit error. Never emit output silently.
  - **Apply perturbation acceptance tests to feature producers** (r5). The carrier and 8G `assemble` verify integrity with whole-graph fingerprints and correctly reject perturbed graphs in production. The NS-P1 test with temporarily rebound fingerprints establishes only that the carrier ignores these attributes. Potential leakage occurs in the producers (NS-P2 text_view, NS-P3 facts/ctx_fields/static_profile and NS-P7 llm_inputs). Apply perturbations (a) and (b) to deep copies of the graph, call the production functions directly without passing through the carrier and check output row contents and arrays for bitwise identity. Input graph fingerprints recorded in the manifests may differ.
- **Row set** (r5). Feature producers output manifests covering the full set of F3 graph nodes (original nodes + env_source). The manifest’s `profiles` field records graph fingerprints for both F0 (G0) and F3 (profiles other than G0). For G0, the carrier selects only original node rows and verifies that the omitted rows correspond exactly to auxiliary nodes. For G3R, it selects all rows. DFG invariants guarantee identical original node attributes in F0 and F3. NS-P2 must confirm this with tests.
  - Implement an allowlist and add perturbation tests verifying bitwise feature identity after modification of these prohibited attributes.
- **Primary-view text**. Obtain node text from 8G `node_code_view` and source code from 8G renaming results.
  - **Variable name provenance (decision NS-Q2)**. A `DATA_DEF_USE` edge carries no variable name, only `ddg_fact_indices`, pointing to `audit.layers.L1.evidence` in the sealed F3 store. Each evidence record’s `symbol` is a Symbol with `name`, `kind`, `type_name`, `function`, a `declaration` span and `id`. L2 edges carry `state_vars` (original names). The `spellings` on L3 edges are preserved environment expressions.
    - Use only the Symbol’s `name` and `kind` and the shape category derived from `type_name` (mapping, array, address, uint/int, bool, bytes/string, struct/contract, other). **Do not use `id`, `function`, `declaration`, any span, file path or raw `type_name` text**.
    - In the primary view, map each identifier through the file’s 8G bijection (`prepare_spelling.load_result(row)["mapping"]`). Split member chains such as `a.b` at the dot and leave reserved names unchanged. If an identifier is neither reserved nor present in the bijection, raise an error immediately. Never emit it unchanged.
    - Check evidence file SHA digests against the store references and record them in each modality’s manifest.
  - **Full-text leakage test**. In every primary-view feature text and every LLM prompt, each identifier token must be either a reserved name or a member of the file’s set of anonymized names. Any original name constitutes a failure.
- **No feature text may contain absolute line numbers or filenames.** Use only relative distances within functions, `@-k` and `@+k`.
- Project all **AST facts** to nodes by AST identity using `ProjectionView` + `Projector`. Do not guess by line number or “nearest node.” Discard and count facts that cannot be projected.
- **Artifacts per modality** comprise an NPZ file (only one float32 array named `features`) and a manifest. The manifest records the following.
  - Version, view, task, row identity and order (`original_graph_node_id`, or `env:<file>:<key>` for auxiliary nodes).
  - Per-row code SHA digest, dimensions, implementation file SHA digests and model asset SHA digests.
  - SHA digest of the input text file.
- **Cache key** = text SHA + encoder or LLM asset SHA + prompt template SHA.

### 4.3 M0 / S1 — Learnable token embeddings

- The input consists of 512 token IDs from the 8G anonymized view. Raise an error if any floating-point value is not an exact nonnegative integer or is outside the vocabulary.
- **Share a single embedding bag across the entire model** using `nn.EmbeddingBag(V, 64, mode="mean")`. Register it on the model (`model.nodesem_shared["token_bag"]`). It requires only approximately 2.05 million parameters. Follow pooling with a shared `nn.LayerNorm(64)` (`model.nodesem_shared["token_norm"]`, applied only to nonempty rows, with empty rows remaining 0). Each node type’s adapter holds only unregistered references to these shared modules, followed by its own `Linear(64, 128)`.
  - Initialization (r5). Use N(0, 1) for EmbeddingBag (PyTorch default, with row 0 set to 0) and 1/0 for LayerNorm. The N(0, 0.02) specified in r2–r4 would reduce the input signal to nearly 0 early in training (see the r5 explanation).
  - Do not create a separate `Embedding(V,128)` for each node type (approximately 70 million parameters) or materialize an N×512×d tensor before masked averaging (at approximately 18,000 nodes for the reentrancy contract task, this intermediate tensor alone exceeds 1 GB).
  - In each forward pass, extract nonzero IDs from the token columns of each row of `inp` (ID 0 denotes contiguous right padding). Concatenate them into one-dimensional `input` and pass it with `offsets` to EmbeddingBag. Empty rows yield zero vectors. Recompute from `inp` on every forward pass so that FitInputGuard protection of `inp` also covers this input path.
  - On CUDA, EmbeddingBag backpropagation uses atomic addition and does not guarantee bitwise determinism, as with scatter accumulation in 8H. Record this in the manifest.
- Read and verify V from the vocabulary size of the frozen tokenizer assets. Do not hard-code it.
- For all-padding rows, output 0 and set the modality’s presence bit to 0.

### 4.4 M1 — Node code encoding

**Extract text for encoding by node type.**

| Node type | Text to encode |
|---|---|
| `expression_statement`, `new_variable`, `return`, `continue_statement`, `struct_declaration` | Full text |
| `if`, `while` | `if ( <cond> )` / `while ( <cond> )` |
| `for` | `for ( <init> ; <cond> ; <update> )`, excluding the body |
| `function_definition`, `constructor_definition`, `modifier_definition` | Signature (name, parameters, visibility, mutability, modifier invocations and returns), excluding the body |
| `contract_declaration`, `library_declaration`, `interface_declaration` | Header, e.g., `contract v3 is v7` |
| `end_if`, `end_loop` | `<END_IF>`, `<END_LOOP>` |
| `env_source` | Environment key, e.g., `msg.sender` |

- Extract by AST identity from the corresponding ProjectionView compat text (the authors’ preprocessed version without comments). Do not slice the original commented source. On failure, fall back to full text and count fallbacks by type.
- Normalize whitespace consistently by collapsing each run of whitespace into one space. Apply this only to feature text and leave source code unchanged.
- **Encoder**
  - The primary encoder is `Salesforce/codet5p-110m-embedding` (256 dimensions).
  - The alternative is `microsoft/unixcoder-base` (768 dimensions, mean pooling) for later use as a control.
  - Freeze the encoder, run fp16 inference with maximum length 128, encode identical text only once and output float32.
  - The user downloads weights. Codex must remain offline.

### 4.5 M2 — DFG context (structured fields, truncated by priority in nodesem)

In mando, emit one JSON object per node with a fixed set of fields. Use `"-"` for missing values and `"unknown"` for indeterminate values. In nodesem, assemble these into text and truncate by priority using the encoder’s own tokenizer. All field contents come from StatementFacts (NS-P3). Do not read labels. The following example represents a statement node.

```
[STMT] v12 . v3 -= v9 ;
[FUNC] function v4 ( uint v9 ) public payable | guards:modifier
[DEF] v12.v3:state
[USE] v12:local@-1 | v9:param
[FROM] @-1: var v12 = v2 [ msg.sender ] ;
[TO] -
[STATE_R] -
[STATE_W] v3:mapping
[ENV] -
[CALL] -
[LOOP] -
[PRE_EXT_CALL] @-2: msg.sender.call.value ( v9 ) ( )
[GUARD] require + sender==state @-3 (+1)
```

**Relative distance** `@±k` is the difference in positions among HCG statement nodes in AST preorder within the same function (or modifier). Include condition nodes and exclude END placeholders and the function node itself. Omit absolute line numbers.

| Field | Applicable nodes | Contents | Source |
|---|---|---|---|
| `STMT` | All | Text extracted by M1 | Node |
| `FUNC` | Nodes within a function | Enclosing function signature (M1 rules) + summary of the function’s guard mechanisms | Enclosing function in the AST + guard rules |
| `DEF`, `USE` | Statements | Variables and categories (state, local, param, env). Include the relative distance to the source statement for local variables and parameters. Use `unknown` if L1 does not support the function | `DATA_DEF_USE` → `ddg_fact_indices` → sealed L1 evidence (Symbol.name/kind, mapped through the 8G bijection in the primary view) + L2 `state_vars` + L3 environment keys |
| `FROM` | Statements | Up to 2 source statements (relative distance + STMT text) | Incoming `DATA_DEF_USE` edges |
| `TO` | Statements | Up to 2 destinations labeled by sink type — `call_target`, `call_value`, `call_arg`, `guard`, `state_write`, `arith`, `hash_input`, `array_index`, `loop_bound`, `return`, `other` | Outgoing `DATA_DEF_USE` edges + the variable’s AST role at the target node |
| `STATE_R`, `STATE_W` | Statements | State variables read or written and their shapes (mapping, array, scalar). Append `:auth` for writes to an “authorization variable” | `READS_STATE`, `WRITES_STATE` + contract-level set of authorization variables (group B in section 4.6) |
| `ENV` | Statements | Environment keys and uses (arith, hash, guard, state_write, call) | `ENV_FLOW` + AST role |
| `CALL` | Statements containing external calls | Call type, target category, amount category, data category and return value handling | Groups A and F in section 4.6 |
| `LOOP` | Statements in loops | Loop bound category and whether an external call occurs in the loop body | Group H in section 4.6 |
| `PRE_EXT_CALL` | Statements | Nearest external call in the same function that can reach this statement via control flow, excluding the statement itself. Use `unknown` when the function’s CFG is unsupported | Reverse BFS on the intraprocedural semantic CFG |
| `GUARD` | Statements | Type, polarity, valid combination of comparisons and relative distance of the nearest guard. Report only the count of additional applicable guards | Guard rules (section 4.6) |
| `COND` | require/assert/if/while/for nodes | Operand categories and valid combinations of comparisons for the node’s own condition, and whether this is an early-exit if | Same as above, evaluated on the node’s own condition |
| `STATE_DECL` | State variable declaration nodes | Shape, visibility, constant status, presence of an initializer, authorization variable status, counts of functions reading and writing the variable (0/1/multiple), whether writes occur only in constructors and the number of writing functions without sender guard protection | L2 evidence + guard rules |
| `FN_SUMMARY` | Function/constructor/modifier/fallback nodes | Group L summary in section 4.6 (external calls, state writes, sender guard mechanism, writes to authorization variables, selfdestruct, delegatecall, loops, external calls within loops, timestamp use and tx.origin use) | Aggregated facts within the function |
| `CONTRACT` | Contract/library/interface declaration nodes | Kind, presence of an explicit constructor, presence of a payable fallback/receive and number of authorization variables | Aggregated facts within the contract |

Auxiliary nodes (env_source), `end_if` and `end_loop` have only `STMT`.

**Anonymized numbering** (r7 decision). The primary view retains 8G per-file random numbering (vN) without renumbering inside node or context text. S0/S1 and all DFG results use this scheme. Switching to local canonical numbering would confound numbering with pretrained knowledge in the S2−S0 comparison. Local canonical numbering would also turn identical SolidiFI injection statements across files into identical strings, increasing template memorization. NS-P2b quantified the effect (mean cosine similarity of 0.90–0.92 for variants of the same original statement and approximately 0.60–0.64 for different original statements). The decision stands. Renumbering LLM inputs (NS-P7) by first occurrence within each function serves a separate purpose, namely caching and prompt stability.

**Truncation order** (count with the encoder’s tokenizer, limit 256. Apply each stage in sequence and recount after each stage.)
1. Retain only 1 entry each for `TO` and `FROM`.
2. Keep only the first 4 entries in `FN_SUMMARY`, `CONTRACT` and `STATE_DECL`.
3. Retain only types and comparison pairs in `GUARD` and only comparison pairs in `COND`.
4. Retain only relative distance in `PRE_EXT_CALL` and only type and target category in `CALL`.
5. Keep at most 3 variables per category.
6. Retain only visibility and the guard summary in `FUNC`.
7. Truncate `STMT` only as the last step.

Always preserve the field labels `STMT`, `DEF` and `USE`. Record the truncation level for each node.

### 4.6 M3a — static behavioral profile (approximately 200 dimensions, with the exact dimensionality specified by behavior_schema.json)

**Design principles (r9, applicable to all 7 vulnerability categories)**
1. **General semantics independent of category**. Each field captures a general property of Solidity statements or declarations (calls, state, guards, environment variables, arithmetic, loops, function and contract structure). Neither code nor schema may contain vulnerability category names or branch by category. Document the correspondence between fields and the 7 vulnerability categories only in `behavior_coverage.md` (for the paper and review, never read by the code).
2. **Name independence**. With one explicitly documented exception (group I, “function and contract names differ only in case”), fields must be independent of spelling. The two views must produce bitwise identical M3a values.
3. **Version independence**. Exclude file-level features such as pragma versions and compiler intervals, which correlate strongly with SolidiFI/non-SolidiFI provenance and provide shortcuts. Normalize version-specific spellings to common facts. `throw`/`revert()`/`require(false)` → exit statement, `sha3`/`keccak256` → hash, `suicide`/`selfdestruct` → self-destruction, `now`/`block.timestamp` and `address(this).balance`/`this.balance` → the same respective environment keys (using L3 merging rules), `.value(x)`/`{value: x}` → attached value, `callcode`/`delegatecall` → delegated call, and `constant` functions/`view`/`pure` → read-only functions.
4. **Separate unknown from negative**. For any fact dependent on L1 support, CFG support, modifier resolution or projection, set the corresponding unknown bit in group N whenever the fact is indeterminate. Do not encode it as 0.
5. **Applicability by node type**. Statement nodes (expression_statement, function-local new_variable, return, continue_statement and if/while/for condition nodes) use groups A–J. State variable declaration nodes use group K and applicable bits in E and J. Function/constructor/modifier/fallback nodes use groups I and L. Contract/library/interface declaration nodes use group M. Set only group E for env_source. For end_if/end_loop, set only the default values in each one-hot group. Set all inapplicable groups to 0, with the “not applicable” bit set in one-hot groups.

| Group | Fields (encoding) | Approximate dimensions |
|---|---|---|
| A External interactions | Low-level call, delegatecall/callcode, staticcall, send, transfer, member call (external contract target of unknown type), contract creation with `new`, selfdestruct/suicide, `.call.value(x)` formed but never invoked (multi-hot) | 9 |
| A1 Value attached | Yes/no | 1 |
| A2 Call target category | msg.sender, tx.origin, parameter, state variable, local variable, literal/constant address, this, other expression (multi-hot, external calls only) | 8 |
| A3 Amount category | None, literal, parameter, state variable, msg.value, this.balance, local variable, arithmetic expression (one-hot, primary source) | 8 |
| A4 Call data category | None, msg.data, parameter, other (one-hot) | 4 |
| B State access | Write count (0/1/multiple, one-hot), mapping/array element write, scalar write, read count (0/1/multiple, one-hot), mapping/array element read, authorization variable write, authorization variable read, array length change (push/pop/assignment to length/deletion of the entire array) | 12 |
| C Ordering | Reachable from an external call in the same function, dominated by an external call, state write from which an external call is subsequently reachable, external call from which a state write is subsequently reachable, external call inside a loop body | 5 |
| D Guard mechanisms (all applicable guards) | Unguarded, preceding require/assert, inside an if branch, early-exit if, loop condition, modifier guard, internal check function (rule 6), at least one sender guard (effective equality comparison with msg.sender or tx.origin as an operand) | 8 |
| D1 Guard operands (union) | msg.sender, tx.origin, state variable, parameter, local variable, literal, timestamp/block number, other block properties such as block hash/difficulty, msg.value, balance (this.balance or x.balance), external call result, hash result | 12 |
| D2 Effective equality comparison pairs (union, adjusted for polarity) | Sender environment variable vs state variable, sender environment variable vs parameter, sender environment variable vs literal, state variable vs parameter, hash result vs state variable/literal, timestamp environment variable vs state variable/parameter | 6 |
| D3 Node's own condition (require/assert/if/while/for nodes only) | Guard node indicator, own operand categories (as in D1, 12 categories), own effective equality pairs (as in D2, 6 categories), early-exit if indicator | 20 |
| E Environment variables | msg.sender, msg.value, msg.data/msg.sig, tx.origin, tx.gasprice, block.timestamp, block.number, block.difficulty/coinbase/gaslimit, blockhash, gasleft, this.balance (merged according to L3’s 14 keys) | 11 |
| E1 Environment variable use | Arithmetic, hash input, guard condition, flow into a state write, flow into a call target or amount | 5 |
| F Call return value (one-hot for external calls, otherwise “not applicable”) | Not applicable, checked in require/assert, checked in an if condition, assigned then checked in a subsequent condition, assigned but unchecked, ignored | 6 |
| G Arithmetic | +, −, ×, ÷, %, **, operates on a state variable, operands include an integer type narrower than 256 bits, operand derived from a parameter, operands include an environment variable, result flows into a state write/guard/call amount, inside an `unchecked {}` block | 12 |
| H Loop | Outside a loop, constant bound, state variable or array length bound, parameter or local variable bound (one-hot) | 4 |
| I Function context (statement and function nodes) | Visibility public/external/internal/private (one-hot), payable, read-only function, constructor (constructor keyword or legacy name identical to the contract name), fallback/receive, modifier applied, function name differs from the enclosing contract name only in case (exception below) | 10 |
| J Bag of syntactic features | `=`, `+=`, `-=`, other compound assignment, delete, emit, ternary operator, subscript access, member access depth ≥2, literal, built-in hash function (keccak256/sha3/sha256/ripemd160), ecrecover, abi.encode family, exit statement (throw/revert/require(false)), return, inline assembly | 16 |
| K State variable declaration | Shape (mapping, array, address, integer, bool, bytes/string, struct/contract type, other, one-hot), public, constant/immutable, initializer present, authorization variable, number of writing functions (0/1/multiple, one-hot), written only in constructor, at least one writing function without a sender guard, read in a guard condition, used as call amount or target | 19 |
| L Function summary (function/constructor/modifier/fallback nodes) | Contains an external call, writes state, has a sender guard (any rule), writes an authorization variable, contains selfdestruct, contains delegatecall, contains a loop, contains an external call inside a loop, uses a timestamp, uses tx.origin, external call reachable after a state write, state write reachable after an external call | 12 |
| M Contract declaration | Kind contract/library/interface (one-hot), explicit constructor, payable fallback/receive, contains selfdestruct, has an authorization variable | 7 |
| N Unknown bits | Unknown def–use (function unsupported by L1), unknown order (function CFG unsupported), unknown guard (modifier unresolved or lacks `_;`), unknown state binding (unresolved by L2), missing projection | 5 |

**Definitions**
- **Authorization variable** (name independent). A state variable in the same contract or its base contracts in the same file that occurs in any sender guard (effective equality comparison with msg.sender or tx.origin under rules 1, 3, 5 or 6). Compute all guards first, then authorization variables, then populate groups B, K, L and M.
- **External call**. Count only expressions actually invoked. Without subsequent call parentheses, `x.call.value(v)` makes no call. Set the last bit in group A and exclude it from all other external call bits and groups C and F.
- **Member call**. In `x.f(...)`, count a call to an external contract when x is none of this, super, msg, block, tx or abi and cannot be resolved to a library declared in the same file or to a member of the current contract or its same-file base contracts. Exclude calls resolvable to library functions in the same file from external calls.
- **Primary source of the amount** (A3). Within the `value` argument or the argument expression of `send/transfer`, select the last category present in the ordering literal < parameter < local < state < msg.value < this.balance. Classify arithmetic expressions as “arithmetic expression.”

**Guard rules** (NS-Q3 decision, with r9 adding rules 5′ and 6, based exclusively on lexical AST structure and independent of CFG coverage). For statement node S, with AST statement s in function f, the set of applicable guards is defined below.
1. **Preceding require/assert**. Expression statement R calls the built-in `require`/`assert` (no function of the same name declared in the file and no member call). R precedes s in an enclosing block of s, from the immediate block through the body of f. Polarity +.
2. **Inside an if branch**. Statement s occurs in the consequence (polarity +) or alternative (polarity −) of an if statement C within f.
3. **Early-exit if**. The if statement C lacks an else. Its consequence is a single exit statement (throw, revert(...), return or require(false)) or a block ending in one. C precedes s in an enclosing block of s. Polarity −.
4. **Loop condition**. Statement s occurs in the body of a while/for loop. Polarity +, type loop_cond (count only in group D and exclude from D1/D2).
5. **Modifier prefix guard**. A modifier applied to f resolves to a definition in the same file, with inheritance handled by ClosedScopeJ. Before the first `_;` in its body, a guard satisfies rule 1 or 3. Adjust polarity under the applicable rule.
5′. **Conditional modifier placeholder**. If `_;` lies in the consequence of an if statement C within the modifier body (e.g., `if (msg.sender == owner) _;`), C guards the function body of f with polarity +. In the alternative, use polarity −.
6. **Internal check function** (one level only). An expression statement preceding s in an enclosing block of s consists solely of a call that resolves by spelling to an internal or private function g in the same file, including base contracts. If the top level of g's body contains guards satisfying rule 1 or 3 (without entering branches), those guards apply to s with type internal_check. Do not follow a second level or external contracts.
- Under rules 5 and 5′, if the modifier cannot be resolved or its body lacks `_;`, record “unknown guard” in group N. Do not mark it unguarded. Under rule 6, if a call name cannot be resolved, record neither a guard nor an unknown (otherwise any unresolved call would make guard status unknown).
- **Effective comparisons**. Apply polarity to `==`/`!=` in guard conditions (including `!(a == b)` and `a != b` nested under `!`) to determine effective equality or inequality. D2/D3 record category pairs only for effective equality. For example, under rule 3, `if (msg.sender != owner) throw;` yields effective `msg.sender == owner`, pairing a sender environment variable with a state variable. Evaluate each conjunct joined by `&&` separately. Exclude subconditions joined by `||` from effective equality pairs because any one suffices to pass.
- **Nearest guard** (GUARD field of M2). Select the nearest guard by AST distance (innermost branch or closest preceding statement), with modifiers and internal checks considered last. D, D1 and D2 take the union of all applicable guards.
- Do not infer guards from CFG dominance by if/while conditions. The condition node also dominates statements after the if statement ends, although the condition does not guard them.

**Sole name-dependent exception**. Group I records “function and enclosing contract names differ only in case” (e.g., function `wallet` in contract `Wallet`, a defining feature of the incorrect constructor name vulnerability). For both views, compute this bit from the original spelling (recovered through the 8G bijection for the primary view) and emit only a Boolean. The spelling-based 8G bijection assigns different vN values to `Wallet` and `wallet`. Anonymized names in the primary view cannot establish this relationship, so original spellings are necessary. This bit carries no name content and is unrelated to SolidiFI injection markers. Document the exception explicitly in behavior_coverage.md and the report.

- **Both views must be bitwise identical**. Apart from the exception above, M3a is independent of specific non-reserved names. Within-file bijections preserve name equality for modifier resolution, internal function resolution and legacy constructors.
- **Backend interface**. `FactBackend.extract(file_ctx) → {row_key: StatementFacts}`. Implement only `AstBackend` for now. Future IR backends must produce the same schema.

### 4.7 M3b — LLM behavioral descriptions (description only, no judgments)

- **Unit**. Make one call per function, including modifiers, constructors and fallback functions.
- **Inputs**
  - Original-name source (r23 uses the original-name view under EXPERIMENT_POLICY. All non-reserved identifiers in the prompt are subsequently renamed to a_k, making prompt content independent of view). Replace the byte ranges of AST comment nodes with equal-length whitespace (NS-P0 verified that ERROR/MISSING remain at 0 and executable tokens remain unchanged). Remove whitespace-only lines when rendering the prompt. Base line-number mappings on the source after replacement.
  - Renumber non-reserved identifiers within each function in order of first appearance as `a1, a2, …`.
  - Include state variable declarations from the same contract using the same numbering scheme.
  - Prefix every line with a function-relative line number `L1|`, `L2|`, …
  - For statements requiring descriptions, provide a list of relative line numbers per HCG node. Store the mappings in `prompt_map` as relative line number → node ID and number → anonymized name.
  - For functions exceeding 120 lines, make separate calls for 60-line segments, attaching the signature to each.
- **Cache key**. sha256(prompt template version + model asset SHA + full prompt text).
- **Backend**. Use llama.cpp (llama-cpp-python or llama-server) with a GGUF Q4 instruction-tuned code model in the 3B class. Set temperature to 0, fix the seed, use n_ctx 4096 and constrain output with a JSON schema grammar.
- **Schema**:
  - `function_intent` — ≤25 words.
  - `statements[]` — `line` (must be a supplied line), `role` (one of `input_validation`, `access_check`, `state_read`, `state_update`, `value_transfer`, `external_call`, `computation`, `event_emit`, `control`, `other`), `summary` (≤20 words), `reads[]`, `writes[]`, `external` (Boolean).
- **System prompt**. Store the exact text as a module constant. See NS-P7.
- **Filtering and validation**
  - Retry parsing failures 1 time. Discard entries with line numbers outside the supplied list. Retain the first entry per line.
  - Replace any role outside the vocabulary with `other`.
  - Clear and flag summaries and intents matching the blacklist (case-insensitive, word boundaries, common variants included).
  - **Faithfulness**. Restore names using `prompt_map` and compare with StatementFacts.
    - `faithfulness = (Jaccard(reads) + Jaccard(writes) + 1[external agrees]) / 3`. Set Jaccard to 1 when both sets are empty.
    - For member access `a.b`, accept both `a.b` and `a`.
    - Mark nodes scoring below 0.5 as unfaithful.
- **Teacher vectors**. Compute only for valid nodes (successful parsing, valid line number, faithful, nonempty summary). Encode `role: <role>. <summary>. function: <intent>` using `BAAI/bge-small-en-v1.5` with normalization to obtain 384 dimensions. Set the presence bit of invalid nodes to 0.
- **S7 control**. Use template `judge_v1`, allow `security_note` (≤20 words), omit blacklist filtering and encode as `t_judge`. Mark the manifest `control_judgement`.
- **Local procedure**. First pilot 50 function units (stratified by task × SolidiFI/non-SolidiFI, fixed sampling seed). Apply the criteria preregistered in NS-P7 Section 4. Proceed to the full run after user confirmation. Since a_k renaming makes the prompt view-independent, one run serves both original-name and anonymized views without separate runs per view.

### 4.8 M3c — student distilled separately for each fold

- **One student per (view, task, outer fold)**
  - Training nodes are those with valid teacher outputs in the fold's inner_train files.
  - Early-stopping nodes are those with valid teacher outputs in the inner_val files.
  - Never use teacher vectors of outer_test nodes for training or early stopping.
- **Architecture**. Standardize `e_ctx` per dimension (estimate and save means and variances using training nodes only), then concatenate with `b_static` → `Linear(→512)` → GELU → Dropout 0.1 → `Linear(512→384)` = `s_sem`. Add a role head `Linear(384→10)`.
- **Loss**. `1 − cos(s_sem, t)` + 0.3 × CE(role). Under r26, when using the current 3B model, omit the role head and CE(role) and use only `1 − cos(s_sem, t)` as the loss (LLM role precision is approximately 70%, making it too noisy as a supervision target). Reassess after a model change.
- **Training**. Use AdamW (lr 1e-3, wd 1e-4), batch size 1024 and at most 30 epochs. Monitor inner_val cosine loss for early stopping (patience 5). Run on CPU with a seed derived from parameter_seed(fit seed, "student", task/fold).
- **Export**. Generate `s_sem` for all task nodes, including auxiliary nodes.
- **Leakage prevention assertions** (mandatory before export, raising an error on failure)
  1. All training and early-stopping nodes originate from the fold's inner_train or inner_val files.
  2. No outer_test node is included.
  3. Student code has read no labels.
- **Diagnostic**. Record mean student–teacher cosine similarity over valid outer_test nodes. Exclude it from selection.

### 4.9 M4 — carrier and fusion (core integration method)

**Rationale for using the token attribute as a carrier**. Model construction, feature comparisons in `validate_registration`, checkpoint input snapshots, FitInputGuard and the trainer all read the `token` attribute via `_features(model)` → `get_node_token(nx_graph)`. Writing concatenated NodeSem vectors to `token` in an in-memory graph copy allows these components to treat the new vectors as frozen features during construction, validation and protection without changing any code.

**Construction procedure** (`node_sem/model.py::make_nodesem_model`)
1. Read the graph reference used in 8H for the (task, profile) pair (G0 = F0 original graph, G3R = F3).
2. For the primary view, invoke `benchmark_v2.spelling_features.assemble(graph, 8G anonymous view)` to obtain an in-memory copy with anonymized token IDs (required by S0/S1, with env_source tokens unchanged). Use the 8G original view for the secondary view.
3. `node_sem.carrier.carry(graph, spec, view, task)` makes another deep copy. For each node, assign `token` ← carrier vector `x_v` = [presence bits (M) | modality 1 | …] (float32, finite values). Retrieve rows by node ID from each modality manifest. Look up auxiliary nodes by `env:<file>:<key>`. Verify the code SHA for every row. Require identical original graph fingerprints before and after the operation.
4. `dfg_v2.model.make_model(task, carried, profile, "cpu", node_feature="inside_token", hidden_size=128, layers=(cfg.layers if spec.layers is None else spec.layers), heads=8, reducer, layer_impl)`. Construct as usual, with `adapt_ws[i] = Linear(D, 128)`, and require registration validation to pass.
5. For S0, perform no replacement (the model is identical to 8H). For other configurations, proceed as follows.
   - If spec includes TOKEN_IDS (embed_pool), first register `model.nodesem_shared = nn.ModuleDict({"token_bag": nn.EmbeddingBag(V, 64, mode="mean"), "token_norm": nn.LayerNorm(64)})` (token_norm added in r5).
   - `model.adapt_ws = nn.ModuleList([NodeSemAdapter(spec, ntype, shared=model.nodesem_shared) for ntype in ntypes_dict_order])`, iterating in ntypes_dict order and preserving length. The adapter stores shared module references via `object.__setattr__` to register the parameters only once under `nodesem_shared.*`.
6. Load the NodeSem zero-step initialization (see below) and verify tensor_digest.
7. `node_sem.model.validate(model, spec)` verifies adapter types, counts and layout and checks that D matches the manifest. Then invoke `dfg_v2.model.validate_registration(model)`.

**NodeSemAdapter**(`node_sem/adapter.py`):
- Split `inp` according to the spec layout. The first M columns hold presence bits, followed by the modalities in order.
- Token modality (S1). Apply the shared EmbeddingBag and shared LayerNorm(64) (Section 4.3, LayerNorm only on nonempty rows), then the type-specific `Linear(64, 128)`. Continuous modalities use LayerNorm followed by `Linear(d_m, 128)`. For `b_static`, use `Linear(d_static, 128)` directly.
- Fusion methods
  - `concat` (default) computes `Σ_m p_m · z_m + b`.
  - `gated` computes `g = softmax(mask(W_g [p_1 z_1; …]))`. Set modality logits to −inf when the presence bit is 0. If all modalities are absent, return `b` without producing NaN. Use `h = Σ g_m z_m + b`. Retain `last_gates` as read-only.
- Pass the output to the existing `gelu` in the authors' forward method.
- Modality dropout (active only during `self.training`). For each node and modality, with probability p=0.1 set the presence bit to 0. Draw random numbers from a CPU generator derived from (fit seed, "modality_dropout"), then move the mask to the device without consuming global random numbers.

**Initialization** (`node_sem/init.py`)
- Copy every `gcs.*` and `classify.*` key from the SHA-sealed zero-step initialization file for the same (task, fold, profile) in 8H. Raise an error for any shape mismatch. All remaining keys (`adapt_ws.*`, `nodesem_shared.*`) are new parameters.
- New parameters. Use Xavier uniform for Linear (bias 0), N(0, 1) for EmbeddingBag (set row 0 to 0) and 1/0 for LayerNorm. Draw all random numbers from `torch.Generator().manual_seed(parameter_seed(constructor_seed, parameter_name, [task_id, fold, profile, spec_digest]))`.
- Record the state SHA. For S0, require bitwise identity with the 8H initialization.

**S4-noG**. Use the G0 graph with `layers=0`. With 0 layers, the authors' forward method sends `h` directly to classify, retaining normal pooling for contract tasks. The `gradient_audit` can pass on G0 because there are no v2 relations. Verify this empirically in NS-P0 and NS-P4.

### 4.10 Executor (`node_sem/execution.py`, adapted from benchmark_v2/execution.py)

- Document the source `scripts/DFG/dfg_v2/benchmark_v2/execution.py` and its SHA256 in the file header.
- **Separate VERSION, plan, seal and authorization**. Store artifacts under `scripts/node_sem/artifacts/<batch>/`.
- **Binding**. Reuse `benchmark_v2.checkpoint.build_binding`. Keep `protocol` as `dfg-v2-grouped-nested` because the experimental protocol is unchanged. Add the following.
  - `nodesem_version`.
  - `feature_spec` and its digest.
  - `feature_view` = the carrier manifest for this configuration.
  - `feature_npz` = the carrier NPZ.
  - `label_view`, `label_policy` and `source_preparation`, as in 8H.
- **Reuse via direct imports**
  - `benchmark_v2.trainer.fit`, `input_guard.FitInputGuard`, `audit_supervision.make_part`, `protocol.validate_parts`, `support.model_support`.
  - `checkpoint.validate_binding`.
  - `experiment.preflight.run_preflight`, `initialize_context`, `make_observed_resources`, `LOCAL_DEV_POLICY`.
  - `experiment.run._Lock` (same lock path as 8H).
  - `tasks.read_labels`.
- **Runtime version**. `plan["runtime"]` = `experiment.run._code_refs()` plus SHAs for `scripts/node_sem/**/*.py` (excluding tests and artifacts). Compare before every fit.
- **S0 reuse**. For S0 × {G0, G3R}, reference the 8H set of 60 receipts by path and SHA in the plan without rerunning. The report reads their predictions directly.
- **Failure policy**. Execute fits serially in separate processes. Stop on failure, preserve the state and disable automatic retries. Retries require user approval and follow the 8H attempt_00k convention.

### 4.11 Environments and storage

| Environment | Purpose | Prepared by |
|---|---|---|
| mando (existing) | Text views, facts, M2 fields, M3a, carrier assembly, student, training and statistics | Already available |
| nodesem (new) | M1/M2 encoding, M3b (llama.cpp), teacher sentence vectors | User prepares under NS-P2 Section 0 and NS-P7 Section 0. Codex verifies only, without installation or network access. |

- Keep nodesem code exclusively in `scripts/node_sem/offline/`. It may use Python 3.10 syntax. The mando code must never import these modules. Exchange data only through files accompanied by SHAs.
- Store artifacts in `scripts/node_sem/artifacts/<batch_name>/`. Refuse to overwrite existing directories.

### 4.12 Experimental design

**Feature configurations** (S0–S8, graph G0 or G3R)

| ID | Modalities | LLM at inference | Research question |
|---|---|---|---|
| S0 | Original token IDs (8H, reused) | No | Baseline |
| S1 | Learnable token embeddings | No | How much improvement results solely from correcting ID handling? |
| S2 | e_code | No | Pretrained code knowledge |
| S3 | S2 + e_ctx | No | DFG context |
| S4 | S3 + b_static (**deterministic primary method**) | No | Static behavioral profile |
| S4g | S4 with gated fusion | No | Fusion method |
| S4-noG | S4, G0 graph, 0 layers | No | Does graph structure still contribute? |
| S5 | S4 + s_sem (**primary LLM method**) | No | Distilled intent semantics |
| S6 | S4 + t_sem | Yes | Upper bound |
| S7 | S4 + t_judge | Yes | How much leakage does judgmental content introduce? |
| S8 | S5 with s_sem randomly permuted within each task and node type | No | Are gains attributable to actual semantics? |

**Batches** (local, seed=1, 30 folds across four tasks, approximately 100 seconds per fit, subject to NS-P4 measurements)

| Batch | Contents | Fits |
|---|---|---:|
| N-A | {S0o, S1o, S2, S4} × {G0, G3R} (original-name view, r16. Run S0o anew without reusing anonymized 8H.) | 240 |
| N-B | S3 × G3R, S4g × G3R, S4-noG (G0), S4m × G3R (name control) | 120 |
| N-C | r26. N-C1 = S6 × G3R (30). If the preregistered continuation rule is met, N-C2 = S5 × G3R (30). If S5 shows a gain, add S8 × G3R (30). Omit S7 for the local 3B version. | 30–90 |
| N-D | Anonymized-view verification {S0 (reuse 8H), S4-anon} × G3R. First integrate anonymized CTX (map names using the 8G bijection). This remains unimplemented. The user decides whether to proceed. | 30 |

**Preregistration (record in the plan and leave unchanged thereafter)**
- **View** (r16). Under EXPERIMENT_POLICY, the primary experiment uses the original-name view. S0 denotes original-name S0o (token IDs with names unchanged on the graph). Anonymized 8H S0 scores serve only as historical references and must be excluded from all paired comparisons.
- **Primary endpoint**. Reentrancy nodes, G3R, S4 − S0o (L-audit, best, outer BF1, paired across 10 folds, two-sided Wilcoxon).
- **Holm family for N-A** (reentrancy nodes, G3R). S4−S0o, S1o−S0o, S2−S0o, S4−S2.
- **Interaction** (descriptive). (S4−S0o)\_G3R − (S4−S0o)\_G0, interpreted according to Section 3 item 21.
- **Mandatory name-leakage reporting** (descriptive, r16). Report BF1, TP/FP/FN and Wilson intervals for each configuration stratified by SolidiFI (buggy_*) and non-SolidiFI files. In N-B, report S4−S4m (only CTX names change, CODE retains original names). Approximately 39%–49% of original-name CTX node rows contain SolidiFI marker substrings (Section 5I). Interpret conclusions in light of the stratified results.
- **Device and numerical consistency** (r16). Both configurations in a comparison (including S0o) must run on the same device type with identical torch/CUDA versions and TF32 settings. Record torch.backends.cuda.matmul.allow_tf32 and cudnn.allow_tf32 in the plan and the actual values and GPU model in each receipt. Reject aggregation on any mismatch.
- **N-B**. All analyses are descriptive only.
- **Holm family for N-C** (reentrancy nodes, G3R). S5−S4 (primary comparison), S6−S5, S7−S6, S5−S8. Identify this as the local pilot version. Base formal conclusions on server reruns.
- **Access control nodes and both contract tasks**. Descriptive only. For access control, append a node-level probability table for the 20 non-SolidiFI positives. For reentrancy, append a node-level probability table for the 32 non-SolidiFI positives and all non-SolidiFI false positives.
- **Ceiling effect** (added in r3). In 8H, reentrancy node G3R S0 already reached 99.12, with the 10 folds totaling only 120 errors (5–23 per fold). The expected effect on the primary endpoint is very small. For the primary comparison, also report per-fold errors (FP+FN) and relative error reduction 1 − err(S4)/err(S0). This descriptive measure lies outside the Holm family and leaves the primary endpoint unchanged.
- **S\***. Select using inner_val under the 8H rules, for reference only.

**Each batch report must include the following**
- Supplementary results using original labels on all original HCG nodes.
- Supplementary results from the last checkpoint.
- SolidiFI and non-SolidiFI strata (report only pooled counts and Wilson intervals for non-SolidiFI).
- Comparisons with the keyword baseline and 8H.
- Distribution of maximum weights by first-layer attention head (reuse the method from `attention_probe.py`, evaluation forward passes only).
- Per-fold error counts and relative error reduction for the primary comparison (see “Ceiling effect” above).
- Gate weights for gated configurations.
- Resources and elapsed time.

### 4.13 Risks and mitigation

1. **Encoders may have seen public benchmarks.** The primary view uses renamed code, which may mitigate but cannot eliminate this risk. Document it as a limitation.
2. **The 3B LLM may produce inadequate descriptions**, yielding S5≈S4. This does not affect N-A conclusions. Use a larger model for server reruns.
3. **Semantic features may dominate structure**. Test this with S4-noG and modality dropout.
4. **Access control is already saturated**. Draw conclusions only from reentrancy. For access control, examine only the qualitative table for 20 real positives.
5. **Single seed, transductive setting and SolidiFI dominance**. As with DFG, conclusions in the paper require multiple-seed reruns on the server.
6. **M3a may be challenged as “designed around labels.”** Its fields represent general statement behavior without reading labels. Include both the bitwise consistency check across views and the S4−S3 ablation in the paper.
7. **`get_node_token` is slow**. Control D (after r9, S4 has approximately 715 dimensions and S5 approximately 1100) and measure construction time in NS-P4. NS-P0 measurements on the real reentrancy node G3R task showed that increasing dimensionality from 512 to 600 increased construction time from 8.46→9.49 seconds.
8. **GPU memory margin**. In 8H, minimum device-wide free memory for reentrancy_contract G3R was only 44 MiB. S1 must use a shared EmbeddingBag (Section 4.3). Run GPU probes in NS-P4 Section 4b.
9. **Incomplete CFG coverage**. The legacy→V2 semantic CFG supports 3135/3404, 1964/2045, 2797/3148 and 1859/1958 functions with bodies (NS-P0). Record ordering facts as unknown for unsupported functions. Guard analysis uses lexical AST rules and remains unaffected.

---

## 5. Codex Prompts

Usage. At the start of each new session, paste the shared context from 5.1 followed by one prompt. Execute in the order NS-P0 → P1 → P1b → P2 → P2b → P3a → P3a2 → P3a3 → P3b → P3b2 → P4 → P4b → P5 → P5A → P6 → P6c → P7 → P8 → P9. Submit each completed prompt for review and proceed only after approval.

### 5.1 Shared context (paste this first in each session)

```text
# Shared context (NodeSem v1)

## Project
Implement node semantic enhancement (NodeSem v1) in the private MANDO-LLM repository. Build new HCG node input features on top of the completed DFG v2 (scripts/DFG/dfg_v2, including the benchmark_v2 executor) and evaluate them under the 8H benchmark v2 protocol. Consult the full plan in scripts/node_sem/PROMPTS.md first if questions arise (Sections 1–4 cover the design, Section 5 contains the prompts).

Worktree /home/zhao/SmartContract/ge-sc-llm-ddg-v11. Before starting for the first time, run the following.
  git fetch origin node-sem
  git checkout -b node-sem origin/node-sem
Make all subsequent commits on node-sem. Push only if the user explicitly requests it. Before each prompt, run git pull --ff-only origin node-sem and read the latest PROMPTS.md (it may change between prompts).

Training and graph processing environment (WSL)
  conda activate mando
  cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
  export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
  export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
Python 3.7.12, PyTorch 1.8.1+cu111, DGL 0.6.1, transformers 4.30.2, tree_sitter 0.20.4, RTX 3050 4GiB.
Code for mando must be compatible with Python 3.7. Avoid :=, runtime annotations such as list[str]/dict[str,int], dict | dict, dataclass(slots=...) and match.
The user prepares the offline extraction environment nodesem. Place its code only in scripts/node_sem/offline/. The mando code must never import it. Exchange data only via files accompanied by SHAs.

## New code locations
- Code goes in scripts/node_sem/ (including __init__.py, with offline scripts in scripts/node_sem/offline/).
- Tests go in scripts/node_sem/tests/ (fixtures in scripts/node_sem/tests/fixtures/).
- Artifacts go in scripts/node_sem/artifacts/<batch_name>/. Reject attempts to overwrite existing directories. Untracked artifact directories may appear in git status.
- Progress goes in scripts/node_sem/PROGRESS.md. Append a section after each prompt describing work completed, file inventory, test commands and results, acceptance figures, outstanding issues and discrepancies with this document and their resolution. Also append brief entries to HANDOVER.md and docs/training_changes_2026-10-07.md. All three files are append-only. Preserve existing text.

## Files and locations protected against modification and additions
1. Do not modify or add files under scripts/DFG/**. The experiment/run.py::_code_refs() function enumerates .py files under scripts/DFG/** and sco_models/**. The 8B/8H seals bind this inventory. Additions or modifications would invalidate historical verify checks.
2. Original authors' code in process_graphs/**, sco_models/**, node_classifier.py, graph_classifier.py, infer_smart_contract.py and experiments/*.py (including existing local changes).
3. All existing artifacts, graphs, labels, folds, feature NPZ files, initializations, checkpoints and plans/seals (including prompt8g_v1 and prompt8h_v1).
Reuse through imports, subclassing or composition. If a frozen function's behavior must change, copy it into scripts/node_sem, record the source path and original file SHA256 in the header, and add a test demonstrating identical outputs to the original function on legacy inputs. Do not rebind bytecode with types.FunctionType or monkeypatch frozen modules.

## Invariants
- Preserve the original graph's nodes, node order, attributes and edges exactly. Assemble features only on deep copies in memory. The original graph fingerprint (benchmark_v2.feature_view.graph_fingerprint) must match before and after assembly.
- Feature extraction may read only node code, node_type, source_file and node_source_code_lines (for alignment only), plus graph edges and their attributes. The label field is a structural DOT label (code text + AST anchor). Only the frozen Projector/node_code_view may read it for AST identity alignment. NodeSem code must never read it, and no part of it may enter features. Never read type_label, node_info_vulnerabilities, method or any label or prediction file. Follow all three perturbation acceptance checks in PROMPTS.md Section 4.2 (a)(b)(c).
- Variable names may come only from the sealed F3 store's L1 evidence (Symbol.name/Symbol.kind located via ddg_fact_indices), state_vars on L2 edges and reserved environment expressions on L3 edges. In the primary view, map every identifier through the 8G bijection and immediately raise an error for unmapped non-reserved identifiers. Never use Symbol.id, function, declaration, spans, file paths or raw type_name text.
- The layer-count fallback must be written as `cfg.layers if spec.layers is None else spec.layers`. Do not use `spec.layers or cfg.layers`.
- Primary-view (anonymous) text comes from the 8G renaming results. Map spelling attributes on DFG edges through the file's 8G bijection first. Ensure through tests that identifiers in any primary-view feature text or LLM prompt are either reserved names or anonymized names from that file.
- Exclude absolute line numbers and filenames from all feature text. Use only within-function relative distances @-k/@+k.
- Project every AST fact onto nodes by AST identity via ProjectionView + Projector. Discard and count unprojectable facts without guessing by line number.
- Retain the benchmark v2 training protocol with 8D grouped folds, L-audit, seed=1, local_dev_v1 and 8H training configuration. Score outer_test only after training ends. Make selections only on inner_val.
- Use the same GPU lock as 8H, scripts/DFG/experiments/artifacts/dfg_v2/.training.lock (experiment.run._Lock).
- Document encoding (r7). Write all .md/.json/.jsonl files in UTF-8. Never pass Chinese text through Windows standard input pipes (this converted all Chinese text to `?` in NS-P2). Write files with Python scripts (Chinese characters can be represented using \u escapes in scripts), then run `python -B -m scripts.node_sem.doc_check --expect-cjk <file>:<byte_count_before_append> ...` (omit byte counts for new files). Files must decode strictly as UTF-8. Newly written sections must contain Chinese characters and must contain neither runs of 3 or more consecutive `?` characters nor U+FFFD. Do not commit if checks fail. In nodesem, offline GPU tasks (M1/M2 encoding, llama.cpp, teacher sentence vectors) must never run concurrently with training. Before startup, offline scripts must check this lock file in nonblocking mode. If occupied, exit immediately and report. Never take over the GPU during training. Offline CPU tasks are exempt.

## Integration method (Section 4.9)
Write the concatenated NodeSem vector into each node's token attribute in an in-memory graph copy. Construct the model normally using dfg_v2.model.make_model(node_feature="inside_token") and replace only each model.adapt_ws entry with a NodeSemAdapter. This preserves validate_registration, checkpoint binding, FitInputGuard and benchmark_v2.trainer.fit without modifying frozen code.

## Key reusable modules (read before use)
- dfg_v2/model.py (make_model, _construct, _features, validate_registration), model_input.py, hgt_layer.py and __init__.py (relation names and AUX_NODE_TYPES)
- dfg_v2/benchmark_v2/execution.py (executor structure comprising plan/seal/authorization, construct, binding_parts, fit_one, verify_one and controller, for reference when adapting only), trainer.py (fit), checkpoint.py (build_binding, validate_binding), input_guard.py (FitInputGuard), audit_supervision.py (make_part, bind_rows), protocol.py, support.py (model_support, gradient_audit), reporting.py (wilson, scored, stratified_score), runtime_model.py and retry.py
- dfg_v2/benchmark_v2/spelling_features.py (assemble demonstrates NPZ + manifest and row identity verification), anon_parity.py (node_code_view), prepare_spelling.py (load_result) and spelling_names.py (the reserved name table reserved)
- dfg_v2/experiment/init.py(seeds, parameter_seed), run.py(_Lock, _code_refs, job_id, _job_directory), preflight.py, stats.py
- dfg_v2/attention_probe.py
- dfg_v2/projection_view.py, scripts/DFG/projection.py::Projector, scripts/DFG/frontend.py, scripts/DFG/semantic_cfg.py, dfg_v2/l1_cfg.py and dfg_v2/env.py (14 environment keys)
- scripts/DFG/state/stage_j/binding.py::ClosedScopeJ
- dfg_v2/tokens.py::TokenEncoder
- 8H artifacts in scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/ (plan, prepared_attempt3 zero-step initializations and runs/*/receipt.json)

## Working procedure
- Restrict each prompt to its stated scope. If the code differs from this document, follow the code and record the discrepancy and resolution in PROGRESS.md. If a discrepancy affects the plan (e.g., an integration point is invalid), halt and report it. Do not independently substitute another plan.
- At the end of each prompt, run the following in the mando environment on CPU.
  CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
  CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
  CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
  Also verify that git status shows no tracked changes outside scripts/node_sem/ and the three record documents. Require a successful read-only benchmark_v2.execution.load(8H plan) check (it verifies the runtime against the approved effective revision runtime_resume_v2.json, SHA f18dd07d…, without requiring literal equality to the initial plan's runtime). Also require experiment.run._code_refs() to match the runtime recorded in that effective revision.
  After all checks pass, run git commit with a message beginning with NS-Pn.
- Start HGT training only for steps explicitly labeled “training.” Formal batches require prior user authorization on record.
- Stop on failure and preserve the state. No automatic retries or unilateral plan changes.
```

### 5.2 Prompt NS-P0 — reconnaissance (read-only)

```text
# NS-P0 — reconnaissance and integration point verification (read-only, no algorithm implementation)

Produce scripts/node_sem/RECON.md and scripts/node_sem/recon.json. Support each conclusion with a command, file path, SHA or count. Write only these two files, scripts/node_sem/recon/*.py (read-only scripts) and additions to the three record documents.

## 1. Input identity
- For 8H, record the SHAs of plan.json and plan.seal.json in prompt8h_v1, G0/G3R graph references for all four tasks (F0/F3 paths and SHAs), label_view, grouped fold files, and the feature manifests and NPZs of the 8G anonymous/original views.
- Identify successful 8H receipts for G0 and G3R across 30 folds (attempt directories and receipt SHAs), with an expected count of 60. Record corresponding zero-step initialization file paths and state_sha256 values. Verify that they can be reused by reference.
- List all 8H training configuration entries (task["config"]).

## 2. Empirical testing of carrier integration (CPU, small fixtures and 1 real task)
- Cite line by line the implementation of dfg_v2/model.py::_features, creation of in_size and adapt_ws in _construct, feature comparison in validate_registration and use of adapt_ws in the authors' forward method.
- Experiment A. Use the reentrancy_node G3R graph. Replace each node's token in an in-memory copy with a random float32[600]. Check whether make_model(node_feature="inside_token") succeeds and validate_registration passes. Record construction time and compare with the 512-dimensional case.
- Experiment B. Replace model.adapt_ws with an equal-length ModuleList containing Linear(600,128) layers. Invoke runtime_model.validate_registration, checkpoint.build_binding and validate_binding using a temporary binding and files. Confirm that all pass.
- Experiment C. Check construction with a G0 graph and layers=0, forward/backward passes on node and contract tasks, and support.gradient_audit acceptance on G0.
- Use only CPU for these experiments. Do not call trainer.fit or write formal artifacts.

## 3. Node text and AST mapping
- For each of the four tasks, sample 10 nodes each of types if, for, while, function_definition, constructor_definition, modifier_definition, contract_declaration and new_variable. Check whether code contains the full subtree text and whether pydot quotes are present.
- Obtain primary-view node text via node_code_view and verify coverage of all original nodes.
- Use ProjectionView(renamed source) + Projector to identify the AST node for each graph node. Report successes and failures by type for if/while condition children, for headers, function signatures (excluding bodies) and contract headers.
- Document the mapping of end_if/end_loop and synthetic else-if nodes (see the return_if_root rule in 8D A_v2).

## 4. DFG edges and spellings
- For the four relations in F3 graphs, report directions (source and destination node_type distributions), edge attribute keys and 5 examples.
- Establish whether spelling attributes retain original names and whether 8G renaming results provide a per-file mapping from original spelling → vN. Identify its location and how to read it.
- Report env_source node attributes, key text and counts per file.

## 5. CFG and dominance
- For scripts/DFG/semantic_cfg.py and dfg_v2/l1_cfg.py, determine whether statement-level successors and function entries are available and mappable to HCG nodes. Report function coverage by task.
- As a fallback, report the HCG's own CFG edge types (next_line, pos_next, neg_next, end_if, etc.) and coverage. Recommend one approach and explain the choice.
- Modifiers. Count modifier_definition nodes per task. Check whether modifier invocations in function headers can be resolved by spelling to definitions in the same file. Report counts of successes, failures and resolutions through inheritance.

## 6. Source code, comments and functions
- Count comments in 8G renamed source and check whether reparsing after removal of AST comment nodes yields ERROR=0, by task.
- Report total function count (including modifiers, constructors and fallback functions), the unique function count after renumbering by first appearance within functions, and function line-count distributions (median, 95th percentile and maximum).

## 7. Resources and elapsed time
- Summarize training time and peak GPU memory per fit in 8H by task and profile.
- Use these data to estimate local runtime for N-A, N-B, N-C and N-D.

## Acceptance
Complete RECON.md and recon.json and state clear conclusions for all three experiments in Section 2. If carrier integration or layers=0 proves infeasible, stop and report the reasons and options without independently changing the plan. Append the record to PROGRESS.md and commit NS-P0.
```

### 5.3 Prompt NS-P1 — framework, FeatureSpec, carrier, adapter, initialization, executor and S0 equivalence

```text
# NS-P1 — framework, FeatureSpec, carrier assembly, NodeSemAdapter (embed_pool), initialization, executor and proof of S0 equivalence

## 0. Before starting (complete first and record results in PROGRESS)
1. Record the r4 decisions on NS-Q1/Q2/Q3 (PROMPTS.md Sections 4.2 and 4.6) as the basis for subsequent implementation.
2. **Limits on torch.load (execution requires explicit user approval in this session)**. Call torch.load only on local files whose SHA256 is checked against the sealed reference immediately before loading. Limit the scope to zero-step initializations in prompt8h_v1/prepared_attempt3, checkpoints under prompt8h_v1/runs and files generated and sealed by NodeSem itself. Torch 1.8 lacks weights_only. This matches existing 8H executor practice. Without approval, stop and wait. Do not bypass the requirement.
3. After approval, complete the outstanding NS-P0 item. Individually load the 60 G0/G3R zero-step initializations, independently recompute tensor_digest and compare with state_sha256 in prepared, initialization_ref and binding. Write results to artifacts/ns_p1_initial_digests/digests.json. Halt and report any discrepancy.

## 1. Framework
In scripts/node_sem/__init__.py define VERSION = "nodesem-v1", modality constants TOKEN_IDS, CODE, CTX, STATIC, STUDENT, TEACHER and TEACHER_JUDGE, and view names ANON = "anonymous" and ORIG = "original".

## 2. FeatureSpec(feature_spec.py)
Use an ordinary class or namedtuple (compatible with py3.7). Include the following fields.
- name (e.g., "S1") and view.
- modalities, an ordered list with entries {name, dim, manifest(ref), normalize(bool)}.
- token_mode:raw_linear | embed_pool | none.
- fusion:raw_linear | concat | gated.
- modality_dropout (float) and layers (None uses the 8H configuration, 0 disables graph processing).
Methods include to_json(), from_json(), digest() (sha256 of canonical JSON), layout() (returns column ranges for modalities in the carrier vector, with columns 0..M-1 reserved for presence bits) and carrier_dim().
Validation. S0 must be {TOKEN_IDS, raw_linear} without presence bits (D=512, exactly as in 8H). Use raw_linear only with TOKEN_IDS as the sole modality.
Register configs/S0.json and configs/S1.json. Register other configurations in subsequent prompts.

## 3. Carrier assembly (carrier.py)
- load_modality(manifest_ref). Follow spelling_features.assemble to verify version, view, task, row identities and order, array shape, dtype, finiteness and file SHA. Return {row_key: vector}. For original nodes use original_graph_node_id as row_key, and for auxiliary nodes use "env:<file>:<key>".
- carry(graph, spec, task_id):
  1. Make a deep copy.
  2. Retrieve the modality vectors for each node by row_key, concatenate them as [presence bits | modalities...] and write them to token in the copy (one-dimensional numpy float32 array).
  3. Check that the node's code SHA matches the manifest.
  4. Verify identical original graph fingerprints before and after assembly.
  Return the copy and a carrier record (per-row SHA, D and spec digest).
- write_carrier(spec, task_id, graph, out_dir). Write the carrier matrix in graph node order to carrier.npz and carrier_manifest.json for use as feature_npz and feature_view in the binding.
- For the TOKEN_IDS modality of S0/S1, read tokens via benchmark_v2.spelling_features.assemble(graph, 8G view). Do not copy them from elsewhere.

## 4. NodeSemAdapter(adapter.py)
- For S0 (token_mode=raw_linear), leave adapt_ws unchanged and retain the nn.Linear(512,128) layers created by make_model. NodeSemAdapter does not implement raw_linear. For S0, carry() returns the spelling_features.assemble result directly (D=512, no presence bits).
- For embed_pool, use a model-wide shared nn.EmbeddingBag(V, 64, mode="mean") (Sections 4.3 and 4.9). Each adapter adds only its own Linear(64,128).
  - Forward pass. Before converting token columns to long, check that all values are exact nonnegative integers < V. Require nonzero IDs to form a contiguous prefix with right padding (raise an error for an internal 0). Concatenate into one-dimensional input and offsets for EmbeddingBag. Empty rows receive zero vectors.
  - Set V to the vocabulary size of TokenEncoder's tokenizer and verify that the maximum ID in the 8G features is < V.
  - Do not create a separate Embedding per node type or materialize an intermediate N×512×d tensor.
- Reserve interfaces for concat, gated and modality dropout (raise NotImplementedError) until their implementation in NS-P4.
- forward(inp) returns only the linear output. The authors' forward method applies gelu.

## 5. Model construction and validation (model.py)
Implement make_nodesem_model(task, graph_ref, profile, spec, config, device="cpu") according to Section 4.9 steps 1–7.
validate(model, spec):
- For S0, every adapt_ws entry must be nn.Linear(512,128). For other configurations, each must be a NodeSemAdapter. The count must equal the number of node types.
- Require the carrier dimension to equal spec.carrier_dim().
- Then call dfg_v2.model.validate_registration(model).

## 6. Initialization (init.py)
initial_state(model, spec, task_id, fold, profile, h8_initial_ref):
- Read the 8H zero-step initialization and verify the file SHA, state_sha256, kind=untrained_initial, optimizer_steps=0 and matching task/fold/profile.
- Verify the file SHA before loading (see torch.load limits in Section 0). After loading, independently recompute tensor_digest and compare with state_sha256.
- Copy all gcs.* and classify.* keys, requiring identical shapes.
- All remaining keys (adapt_ws.*, nodesem_shared.*) are new parameters. Initialize them under the rules in Section 4.9 using randomness derived from parameter_seed(constructor_seed, full_parameter_name, [task_id, fold, profile, spec.digest()]).
- Return state_dict and tensor_digest.
For S0, require bitwise identity with the 8H initialization.

## 7. Executor (execution.py, adapted from benchmark_v2/execution.py)
Document the source path and SHA256 in the file header. Implement the following.
- create(batch_dir, matrix, authorization_template) writes plan.json/plan.seal.json. Each job includes task_id, fold, seed, profile, spec reference and digest, graph reference, label_view, folds, zero-step initialization (path, state SHA), carrier manifest/NPZ and config.
  - Mark S0 jobs with reuse_8h=true and include the 8H receipt reference.
  - plan["runtime"] = _code_refs() ∪ SHAs of node_sem code.
- load(plan) verifies the seal, authorization and runtime.
- construct(plan, job, device) performs make_nodesem_model → load initialization → verify digest → confirm model_support matches the plan.
- binding_parts uses build_binding(...) and adds label_view, label_policy, feature_view (carrier manifest), feature_npz (carrier NPZ), source_preparation, nodesem_version, feature_spec and feature_spec_sha256. Use audit_supervision.make_part for parts.
- fit_one / verify_one / controller follow the 8H structure (preflight, resource monitoring, FitInputGuard, trainer.fit, final_result, receipt, verify). Use the same _Lock path. For S0 jobs, perform verification only by reading the 8H receipt. Do not train.

## 8. Proof of S0 equivalence (all checks mandatory, CPU, excluded from formal results)
Select the two 8H jobs reentrancy_node fold0 G3R and access_control_contract fold0 G0.
- Construction. Construct models separately using benchmark_v2.execution.construct (8H plan) and node_sem.execution.construct (S0 spec). On the node_sem side, likewise call seed_all(constructor_seed) before make_model and seed_all(fit_seed) before fit. Compare state_dict, inp for each node type, etypes_dict and feature-independent binding fields. Require bitwise identity.
- Training. Both paths must use benchmark_v2.trainer.fit for 2 epochs in temporary directories (change only maximum_training_epochs to 2 in config and identify it as an equivalence-check configuration). Require bitwise agreement of per-epoch losses, final parameters, Adam state, scheduler state and inner_val/outer_test predictions.
- Write results to scripts/node_sem/artifacts/ns_p1_equivalence/equivalence.json.

## 9. Tests (CPU, using existing small fixtures from dfg_v2/tests or fixtures from the same source)
- FeatureSpec. Test to_json/from_json round trips, digest stability, S0 constraints and layout column ranges.
- Carrier. Reject any tampering with row order, row identity, code SHA, graph fingerprint, NPZ array names, dimensions or dtype, and reject nonfinite values. Perturbing prohibited attributes must leave the carrier unchanged. Verify that the original graph remains unmodified.
- Adapter. Verify that EmbeddingBag means match manually computed row means (error ≤1e-6, including fully padded rows). Reject nonintegers, out-of-range IDs and noncontiguous padding. Verify that 17 adapters share a single EmbeddingBag (appearing once in named_parameters), S0 leaves adapt_ws unchanged and the total parameter increase for S1 matches the formula.
- Initialization. S0 must be bitwise identical to the 8H initialization. For S1, gcs.* and classify.* must match 8H. Generating twice with identical inputs must yield bitwise identical results.
- Layer fallback. With spec.layers=0, construct exactly 0 layers. With spec.layers=None, use cfg.layers.
- Perturbation acceptance. Apply all three checks in Section 4.2 (a)(b)(c).
- Model. After replacement of adapt_ws, require both validate and validate_registration to pass. Reject incorrect adapter counts.

## Acceptance
Require all tests and the proof in Section 8 to pass. Record the results in PROGRESS.md, including construction times, and commit NS-P1. Do not run formal training.
```

### 5.3b Prompt NS-P1b — separate runtime bindings and correct the S1 initial scale (mandatory before NS-P2)

```text
# NS-P1b — separate runtime bindings for execution and read-only verification, and correct the S1 initial scale

Prerequisite. NS-P1 (792ebeed). Preserve all NS-P1 artifacts (ns_p1_initial_digests, ns_p1_acceptance, ns_p1_equivalence, including acceptance_revision1) as read-only without overwriting or re-signing them. Write new artifacts to artifacts/ns_p1b/. No formal training or GPU use.

## Background (record review findings in PROGRESS)
1. execution.load requires plan["runtime"] == runtime_refs(), but runtime_refs() includes every .py file under scripts/node_sem except tests/artifacts, even recon/. Once NS-P2 adds text_view.py, the read-only verification command in the NS-P1 report will fail. Later N-B/N-C references to N-A results and report aggregation will fail for the same reason. This also explains why 8H required two revisions, runtime_cache_fix_v1 and runtime_resume_v2.
2. S1 follows r4 in initializing EmbeddingBag with N(0,0.02). After mean pooling, the vector standard deviation is approximately 0.02/√L and after Linear(64,128) falls to the order of 10⁻³. Full-graph training makes only 1 Adam update per epoch. With 50 epochs and a starting learning rate of 0.0002, S1 receives almost no input signal early in training. This error originated in the design. The implementation followed that design.

## 1. Separate runtime bindings (execution.py)
- Define RUNTIME_MODULES in scripts/node_sem/__init__.py to list NodeSem modules on the training path (currently __init__.py, feature_spec.py, carrier.py, adapter.py, model.py, init.py, checkpoint_io.py and execution.py). Add future training-path modules explicitly (e.g., the NS-P4 fusion module). Exclude feature producers (text_view, facts, offline/, etc.) from the runtime. Bind their implementation SHAs to features via the implementation field of each modality manifest.
- runtime_refs() = experiment.run._code_refs() ∪ {SHA of each file in RUNTIME_MODULES}. Raise an error for missing listed files.
- load(path, mode):
  - mode="execute" (default for worker, all and execute). Continue to require plan["runtime"] == runtime_refs().
  - mode="verify" (verify command, reports and cross-batch references). Skip comparisons with the current code. Verify plan/seal/authorization bindings, equality between each completed fit's started.json runtime and plan["runtime"], the receipt and all artifact SHAs. Record "current_code_equality": "not_required" in the result.
- Increment VERSION to "nodesem-execution-v2". Use v2 for new plans. Allow v1 plans (the NS-P1 batch and acceptance_revision1) to be read only in verify mode. Check started.json using the runtime definition in effect under v1.
- In controller(path), use execute mode for "all" and verify mode for the "verify" subcommand.
- For S0 reuse verification, continue calling the existing 8H load function, which depends only on scripts/DFG and sco_models.

## 2. S1 initial scale (adapter.py, model.py and init.py)
- Add "token_norm": nn.LayerNorm(64) (elementwise_affine=True) to model.nodesem_shared. In NodeSemAdapter.forward, compute pooled = token_bag(...), apply token_norm only to nonempty rows and keep empty rows at 0. Follow with the type-specific Linear(64,128). Adapters retain only unregistered references. In validate, verify that token_bag and token_norm each occur only once in state_dict.
- In init.py, initialize EmbeddingBag weights with N(0,1) (set row 0 to 0), LayerNorm weights to 1 and biases to 0. Continue to use Xavier uniform for Linear with bias 0. Retain parameter_seed as the randomness source.
- Leave the S0 path unchanged. S0 still omits nodesem_shared registration and retains the original Linear(512,128).

## 3. Initial scale diagnostics (CPU forward passes only, no training or access to labels or metrics)
For reentrancy_node fold0 G3R, construct S0, S1 (r4 initialization, N(0,0.02), no LayerNorm) and S1 (r5) separately. Load their respective zero-step initializations, perform one evaluation forward pass each and record the following.
- For each node type, report the mean and standard deviation of h0 = gelu(adapt_ws(inp)) and the 99th percentile of its absolute values.
- Report standard deviations of first-layer HGT outputs before and after LayerNorm.
- Report the proportion of first-layer attention heads with maximum weight ≥0.99 (method as in dfg_v2/attention_probe.py).
Write results to artifacts/ns_p1b/init_scale.json. These measurements are for documentation only. The r5 decision is independent of them. If the r5 standard deviation of h0 falls outside [0.05, 5], stop and report.

## 4. Regression and equivalence
- For reentrancy_node fold0 G3R, repeat the S0 CPU equivalence check (2 epochs each through the new and old entry points, using the comparison from NS-P1 Section 8 and the approved scheduler rule). Demonstrate that execution.py changes leave the S0 path unaffected. Write results to artifacts/ns_p1b/s0_equivalence.json.
- Use the new code in verify mode to perform read-only verification of the NS-P1 acceptance_revision1 plan. It must pass.
- For S1 (r5) on reentrancy_node fold0 G3R, call benchmark_v2.trainer.fit for 1 epoch (CPU, maximum_training_epochs=1, explicitly labeled a smoke configuration). Require finite loss, nonzero gradients for token_bag, token_norm and each Linear, and gcs/classify initializations matching 8H. Exclude the run from all results.

## 5. Tests
- Runtime. After adding a node_sem file unrelated to training, both verify and execute modes must pass (the file is outside RUNTIME_MODULES). After modifying any file in RUNTIME_MODULES, execute mode must reject execution while verify mode continues to pass for completed fits. In verify mode, reject any tampered receipt, artifact or runtime in started.json. Raise an error if any file listed in RUNTIME_MODULES is missing.
- S1. Apply token_norm only to nonempty rows (the output for empty rows is the bias). The shared module must appear exactly once in named_parameters and once in state_dict. Initial values must be deterministic (bitwise identical across two generations). For r5 initialization, row 0 of EmbeddingBag must be 0 and the empirical standard deviation of the remaining rows must lie within 1±0.05.
- Run all node_sem tests, dfg_v2 tests and the original regression tests.

## Acceptance criteria
All checks above pass. Append records to PROGRESS.md, HANDOVER.md and docs/training_changes_2026-10-07.md. Commit NS-P1b. Do not advance to NS-P2.
```

### 5.4 Prompt NS-P2 — Node text views and M1 encoding

```text
# NS-P2 — Node text views (mando) and M1 code encoding (nodesem)

## 0. Preparation by the user (Codex must not independently install or download anything)
The user creates a new conda environment named nodesem in WSL (Python 3.10, torch 2.x + CUDA, transformers, sentence-transformers) and downloads the following models to local directories.
- Salesforce/codet5p-110m-embedding (record the revision)
- microsoft/unixcoder-base (alternative)
- BAAI/bge-small-en-v1.5 (for NS-P7)
The user then provides Codex with the environment name, model directories and revisions. Codex computes the SHA256 of each model file and records it in scripts/node_sem/offline/assets.json. In nodesem, load models only with local_files_only=True.

## 1. Node text (mando, text_view.py)
build_text_view(task_id, view) -> rows
- Original nodes. Extract text according to Section 4.4 using AST identity in the corresponding view’s ProjectionView. If extraction fails, fall back to the full code and record fallback_reason.
- The primary view uses node text from node_code_view and the source renamed by 8G. The secondary view uses the original code and original source.
- Auxiliary nodes (env_source). The text is the environment key, with row_key = "env:<file>:<key>".
- Whitespace normalization. Collapse consecutive whitespace into a single space.
- Output fields per row are row_key, node_type, text, text_sha256 and cut_mode (ast_condition, ast_signature, ast_header, full, placeholder, fallback).
Output artifacts/text_v1/<view>/<task_id>/text.jsonl and manifest.json. Match the row order of the 8G features and append auxiliary nodes sorted by (file, key).

## 2. Leakage and consistency tests (mando)
- Row set. Use the full set of F3 graph nodes, including env_source. Register F0 and F3 graph fingerprints in the manifest profiles. First verify by test that original nodes in F0 and F3 have identical values for each of the 9 attributes. Also extend carrier._aligned to allow the manifest rows to form a superset of the graph nodes, provided that all omitted rows are auxiliary nodes and rows are retrieved in graph node order. Add positive and negative tests.
- Producer perturbation tests. Apply perturbations (a) and (b) in Section 4.2 to a deep copy of the graph and call build_text_view directly. Row contents in text.jsonl must remain bitwise identical. Perturbation (c) must raise an error. Tests on the carrier cannot substitute for these checks.
- The two views must have identical cut_mode values row by row.
- After reversing the 8G bijection on primary-view text, the result must be textually identical to the secondary view, with reserved names unchanged.
- Every identifier in primary-view text must be either a reserved name or an anonymized name from that file.
- Text must contain no absolute line numbers or filenames.
- Use handwritten fixtures to check extraction results as exact strings for each node type, covering function signatures with modifiers and returns, else-if chains, for-loop headers, contract inheritance headers and structs.

## 2b. Modality manifest contract (offline/encode.py output must satisfy carrier._load. Read that function before implementation.)
- version = carrier.MODALITY_VERSION ("nodesem-modality-v1"), modality = CODE (M1) or CTX (M2), view, task_id, feature_dtype = "float32", feature_shape = [row count, dimension], data = NPZ reference (the array must be named features).
- rows. Each row contains row_key, file, node_type, source_sha256, code_sha256, vector_sha256 and present (Boolean, with all entries in a present=false row required to be 0). Follow Section 4.2 for the row set (full F3 set).
- profiles records graph_fingerprint for F0 and F3. sources contains source code references. input_text references text.jsonl.
- implementation contains references to the producer source files (at least text_view.py and offline/encode.py). assets contains references to the model files from offline/assets.json.
- During assembly, the carrier verifies each SHA digest in implementation and assets. Once producer code (text_view.py, encode.py, etc.) changes, old features cannot be used to start a new fit. Regenerate features, write a new manifest and seal a new plan. Do not modify the producer during a batch. Read-only verification of completed fits is unaffected (NS-P1b verify mode).

## 3. M1 encoding (nodesem, offline/encode.py)
python offline/encode.py --texts <text.jsonl> --model <name in assets.json> --max-length 128 --pooling model_default|mean --out <dir>
- Deduplication. Use key = sha256(model SHA + max_length + pooling + text). Sort by length before batching, run fp16 inference and output float32.
- For codet5p-110m-embedding, use the model’s own output (256 dimensions). Follow the model card to determine whether to normalize and record the decision in the manifest. For unixcoder, use mean pooling (768 dimensions).
- Output emb_code_<model>.npz (array features, in the same row order as text.jsonl) and a manifest containing the model SHA, revision, max_length, pooling, normalization status, counts before and after deduplication, truncation count, elapsed time and torch/transformers versions.
- Determinism. Run twice on the same input. Require bitwise identity or a maximum error ≤1e-6 and specify which applies.

## 4. Assembly checks (mando)
Register configs/S2.json ({CODE, concat}). Use carrier.load_modality only to verify shape and row alignment. Do not train. The concat implementation is scheduled for NS-P4.

## Acceptance criteria
Both views and all four tasks have complete text.jsonl files and primary encoder vectors. Tests pass. Record extraction mode distributions, fallback counts, deduplication rates and elapsed time in PROGRESS.md. Commit NS-P2.
```

### 5.4b Prompt NS-P2b — Documentation rewrite, write verification and diagnostics of numbering effects (required before NS-P3)

```text
# NS-P2b — Rewrite four NS-P2 documentation passages, add documentation write checks and diagnose numbering effects (read-only)

Prerequisite. NS-P2 (f049d18e). Preserve all NS-P2 code, text views, encoded artifacts and environment records as read-only. Write new artifacts to artifacts/ns_p2b/. Do not train, use the GPU or change features or code except doc_check.py.

## Background (record review findings in PROGRESS)
All Chinese text in the four documentation passages written during NS-P2 was stored as literal `?` characters (0x3F). The files cannot recover the lost content through changes to display settings.
- The entire scripts/node_sem/NS_P2_REPORT.md
- The “## 2026-11-01 NS-P2…” section in scripts/node_sem/PROGRESS.md
- The “### 2026-11-01 NodeSem NS-P2…” section in HANDOVER.md
- In docs/training_changes_2026-10-07.md, the “## 74. …” section
NS-P1 had already recorded that “Windows stdin transmission requires ASCII Unicode escapes”. NS-P2 did not maintain this practice. The JSON evidence (environment/*.json, encoding_summary.csv, manifests, etc.) was ASCII and remained unaffected.

## 1. Cause and safeguards
- In PROGRESS, explain exactly how the four passages were originally written, including the commands and transmission channels, and why the Chinese text became `?`.
- Add scripts/node_sem/doc_check.py (exclude it from RUNTIME_MODULES).
  - check(path, since_bytes=None). The file must decode strictly as UTF-8. If since_bytes is supplied (the file length before appending), check only the additions. The added text must contain no run of 3 or more consecutive `?` characters. If the addition is declared to be Chinese (it contains a “## ” or “### ” heading that should originally contain Chinese), it must contain at least one CJK character.
  - Command line. Run python -B -m scripts.node_sem.doc_check <path>[:since_bytes] ... and return a nonzero status on failure.
  - Tests. Valid UTF-8 Chinese text passes. Literal “????” fails. Invalid UTF-8 fails. Exclude old content before since_bytes from the check.

## 2. Rewrite the four documentation passages
- First preserve the original bytes of the four corrupted passages in artifacts/ns_p2b/corrupted_docs/, one file per passage. Record the SHA256, source file and starting and ending byte positions.
- Rewrite all of NS_P2_REPORT.md in UTF-8.
- In PROGRESS.md, HANDOVER.md and training_changes, replace only the respective NS-P2 sections in place, since the original sections contain only `?` and no recoverable information. All bytes preceding each section must remain identical before and after replacement. Record the prefix SHA. No other content follows these sections.
- Use the NS-P2 JSON/CSV/manifest evidence, code at commit f049d18e and Codex’s local records as sources. The rewrite must match the evidence and include at least the work performed, file inventory, nodesem environment (versions, sources, user-site side effects and restoration, PYTHONNOUSERSITE), text row counts and cut_mode distributions for the four tasks, deduplication rates, truncation counts, elapsed times, peak GPU memory and repeatability for all eight encoding runs, test counts, the carrier superset change and outstanding issues. Reread all figures from the evidence files without relying on memory.
- Commit only after all four files pass doc_check.

## 3. Diagnostics of numbering effects (read-only, CPU, numpy suffices)
The review found that in reentrancy_node, of 12036 original nodes, 8770 had original code that also appeared in other files. Of the 841 original statements shared across files, 735 became different strings in the anonymized view due to file-specific numbering in 8G. The four task counts were 735/841, 561/669, 1155/1269 and 893/1005, respectively.
For each task and each anonymized view, compute the following using the CODE vectors from the NS-P2 NPZ files.
- Within-group similarity. For each original statement shared across files with more than one anonymized text, compute pairwise cosine similarities among vectors for its anonymized variants. Report the mean, median and 5th percentile.
- First control. Compute cosine similarities of randomly sampled statement pairs of the same node type with different original text. Fix the seed and sample as many pairs as in the within-group calculation.
- Second control. Use these statements in the original-name view to check the upper bound of 1.0. Vectors for identical original text should be identical.
Write results to artifacts/ns_p2b/numbering_effect.json. Record observations only. Do not change any features or decisions (Section 4.5).

## 4. Remaining unrenamed names
Use tree-sitter to count names occurring as words in primary-view node text that are neither vN nor in the reserved list. The review found over ten such names, including data, number, min, max, sig and interfaceId. All were retained by 8G because they were not identifier syntax nodes. For each task, report names, occurrence counts and syntax node types in artifacts/ns_p2b/residual_names.json. Verify that none are SolidiFI marker names, such as names containing re_ent or txorigin. Record observations only.

## 5. Tests and commit
- Run the doc_check tests, all node_sem tests, dfg_v2 tests and the original regression tests.
- Read-only verification. The carrier.load_modality check must still pass for all 8 encoding manifests, and loading the 8H plan must still succeed.
- Append NS-P2b records to PROGRESS, HANDOVER and training_changes and run doc_check on them as well. Commit NS-P2b. Do not advance to NS-P3.
```

### 5.5 Prompt NS-P3a — StatementFacts (AST backend), guards, authorization variables and a generalizability smoke test

```text
# NS-P3a — StatementFacts (AST backend), fact extraction, Oracle tests and generalizability acceptance (no feature vector generation)

Prerequisite. NS-P2b (6943c931) passed. The design follows PROMPTS.md Section 4.2 (read boundaries, name sources, row set and perturbation acceptance), Section 4.6 (M3a groups, definitions, guard rules 1–6, name exceptions and version normalization) and Section 4.5 (facts required by M2). This step produces only facts (facts.jsonl) and tests. Do not generate M2 text or M3a vectors, encode, train or use the GPU.

## 0. Read before writing (record conclusions in PROGRESS)
Read each item and record the interfaces to be reused and their actual behavior.
- Context loading in scripts/node_sem/text_view.py (8H plan → 8G renaming results → F0/F3 graphs) and how it obtains the source and ProjectionView/Projector for both views of each file.
- The procedure in scripts/DFG/dfg_v2/l1_cfg.py (V2CFGBuilder) and NS-P0 recon/cfg.py for selecting legacy→V2.
- Access procedures and SHA references in the F3 store for audit.layers.L1.evidence (meaning of ddg_fact_indices and Symbol fields), L2 evidence (state, statement, via_alias, status) and L3 evidence (env_key, spellings). See dfg_v2/pipeline.py::_evidence and store.py.
- scripts/DFG/state/stage_j/binding.py::ClosedScopeJ (same-file inheritance chain and member resolution).
- scripts/DFG/dfg_v2/env.py (14 environment keys and consolidation of spelling variants).
- The within-file bijection in benchmark_v2/prepare_spelling.load_result (original spelling ↔ vN), used for name mapping and the group I exception.
If interface behavior differs from this prompt, follow the code, document the discrepancy in PROGRESS and explain how it was handled. Stop and report if it affects the design, for example when a fact cannot be projected by AST identity.

## 1. Fact schema (scripts/node_sem/facts_schema.py)
Define StatementFacts (an ordinary class or dict with a validation function, compatible with Python 3.7). Map fields one to one to the groups in Section 4.6 and use fixed string enumerations that exclude vulnerability category names.
- node_kind: statement | condition | state_decl | function | modifier | contract | env | end | other
- external: {kinds: set, value_attached, uninvoked_call_value, target_classes: set, value_class, data_class, return_handling}
- state: {writes: [{var, shape, auth}], reads: [...], array_size_change: bool, status: supported|unknown}
- dfg: {defs: [{var, kind, from_offset}], uses: [...], from: [{node, offset}], to: [{node, offset, sink}], status: supported|unknown}
- order: {reachable_from_ext_call, dominated_by_ext_call, write_then_call, call_then_write, ext_call_in_loop, status: supported|unknown}
- guards: [{rule: 1|2|3|4|5|5p|6, kind, polarity, operand_classes, eq_pairs, is_sender_guard, offset}], guard_status (none|present|unknown), nearest
- self_condition (only for require/assert/if/while/for): {operand_classes, eq_pairs, early_exit_if}
- env: {keys: set, uses: set}, arith: {ops, on_state, small_int, from_param, from_env, sinks, in_unchecked}, loop: {bound}, syntax: set
- function_ctx: {visibility, payable, read_only, is_constructor, is_fallback, has_modifier, name_case_only_differs_from_contract}
- state_decl (only for state variable declarations) contains group K fields from Section 4.6. fn_summary (only for function-like nodes) uses group L. contract_summary (only for contract-like nodes) uses group M.
- names contains variable names for M2 (anonymized names in the primary view and original names in the original-name view), stored separately from the other facts.
- unresolved: {reason: count}, provenance: {source_sha256, store_refs, view}.
validate(facts) checks enumerations, types and the requirement that inapplicable groups be empty.

## 2. AST backend (scripts/node_sem/facts.py)
extract(task_id, view) -> {row_key: StatementFacts}. Process each file in the following fixed sequence.
1. Obtain the source, ProjectionView and Projector for the view through the same loading path as text_view. Read label only through Projector.
2. Enumerate function units (function, constructor, modifier, fallback/receive, including declarations without bodies). Build an AST preorder list of statement nodes for each function unit to compute relative distances @±k as defined in Section 4.5.
3. Function CFG. Use the NS-P0 legacy→V2 procedure to construct the semantic CFG. Project it onto HCG nodes using exact event anchors. For unsupported functions set order.status=unknown. Do not use the HCG’s own CFG edges.
4. L1/L2/L3. Read sealed evidence from the F3 store after verifying SHA digests. DATA_DEF_USE comes only from L1-supported functions. Otherwise set dfg.status=unknown. Obtain names only from Symbol.name/kind and L2 state_vars. In the primary view, map each identifier using the 8G bijection. Raise an error immediately for any unmapped non-reserved identifier. Use type_name only to classify shape.
5. External calls, amounts, targets, data and return values (groups A and F). Classify by AST shape under “Definitions” in Section 4.6. For an uninvoked `.call.value(x)`, record only uninvoked_call_value.
6. Guards. Under Section 4.6, apply rules 1, 2, 3, 4, 5, 5′ and 6, recording the rule number and polarity. Derive effective comparisons according to polarity. Split `&&` and exclude `||` from equality combinations.
7. Authorization variables. In each contract (including same-file base classes), collect all state variables participating in effective equality comparisons with msg.sender/tx.origin in sender guards. Then populate the auth flags for state.writes/reads and groups K/L/M.
8. Compute the remaining groups (E, E1, G, H, I, J, K, L, M, N) under Section 4.6. Normalize version-dependent spelling according to Section 4.6 principle 3. For the group I name exception, use original spellings to determine whether the name differs from the contract name only in case. Reverse the bijection in the primary view and output only a Boolean.
9. Projection. Map all AST conclusions to HCG nodes through Projector. Record unmappable cases as unresolved without guessing from line numbers. For env_source rows, populate only env and node_kind.
Output artifacts/facts_v1/<view>/<task_id>/facts.jsonl (full F3 row set, in text_v1 order) and manifest.json (version, view, task, row count, F0/F3 fingerprints, source references, F3 store and evidence references, implementation file SHA digests and unresolved summary). Seal both outputs.

## 3. Generalizability requirements
- No vulnerability category names may occur in code, schema or enumerations (reentrancy, access_control, arithmetic, denial_of_service, front_running, time_manipulation, unchecked, etc.). Add a test scanning facts.py and facts_schema.py.
- Create scripts/node_sem/behavior_coverage.md. For each field, document the general Solidity semantics it describes and its relevance to the 7 vulnerability categories. This document is explanatory only and must not be read by the code. State the group I name exception.
- **Cross-category smoke test** (read-only, original-name view only, no graphs or label access). For each of the other 5 categories under experiments/ge-sc-data/source_code/ (arithmetic, denial_of_service, front_running, time_manipulation, unchecked_low_level_calls), sort by filename and take a fixed set of 10 .sol files (5 each from SolidiFI buggy_N and non-SolidiFI). For each function unit, compute directly on the AST all facts independent of DFG edges (A, A1–A4, D, D1–D3, E, the AST portion of E1, F, G, H, I, J, K, L, M). Mark DFG/CFG-dependent components unknown. Require 0 exceptions. For each category, report the number of functions, nonzero rate per group, unknown rate and number of parse failures in artifacts/facts_v1/cross_category_smoke.json. These categories have no F3 graphs yet. The smoke test verifies only that fact extraction runs on source files across categories. It does not establish feature completeness.

## 4. Oracle tests (actual tree-sitter parsing, fixtures under scripts/node_sem/tests/fixtures/nodesem_oracle/, expected JSON written before execution)
Existing cases to retain
a) Standalone statement msg.sender.call.value(_am)() → call, amount attached, target msg.sender, amount from parameter, return value ignored.
b) if (!msg.sender.send(x)) throw; → send, return value checked_in_if.
c) (bool ok, ) = a.call(data); followed by no conditional use of ok → assigned_unchecked.
d) Executing balances[msg.sender] -= amount; after a call → mapping write, subtraction, operation on state, reachable_from_ext_call, call_then_write (on the call statement).
e) require(msg.sender == owner); owner = x; → rule 1 on the second statement, sender guard, env-to-state pair. The variable owner is an authorization variable and the second statement writes to it.
f) require(tx.origin == ownerState) and require(tx.origin == _param) → env-to-state and env-to-parameter pairs, respectively.
g) Applying modifier onlyOwner { require(msg.sender == owner); _; } to function kill() onlyOwner { selfdestruct(owner); } → rule 5, selfdestruct, target a state variable.
h) pragma 0.4.x, contract Wallet { function Wallet() public {...} } → is_constructor.
i) for (uint i = 0; i < users.length; i++) users[i].transfer(1); → transfer, loop bound from state/array length, ext_call_in_loop.
j) A state variable write followed by an external call → write_then_call.
k) A statement within if (now > deadline) {...} → rule 2, polarity +, operands include a timestamp.
l) if (msg.sender != owner) throw; owner = x; → rule 3 on the second statement, polarity −, effective env-to-state equality.
m) if (c) { a = 1; } b = 2; → b = 2 has no guard.
n) When the same file declares function require(bool), do not treat require(...) as a guard.
o) Unresolvable modifier → guard_status=unknown.
p) Unsupported function CFG → order.status=unknown, never false.
Additional cases covering general patterns in the remaining categories
q) uint8 v = 0; v = v + p; (p is a parameter) → addition, small_int, from_param, result written to a local variable.
r) uint256 amount = uint256(cnt) * _value; require(_value > 0 && balances[msg.sender] >= amount); → multiplication, operand from a parameter, result flowing to a guard (TO sink guard).
s) pragma 0.8, unchecked { x -= y; } → in_unchecked.
t) for (...) { addrs[i].send(1); } and require(bidder.send(bid)); → ext_call_in_loop and return value checked_in_require, respectively.
u) for (...) { list.push(msg.sender); } and list.length = 0; → array_size_change and a state write in the loop.
v) require(hash == sha3(solution)); msg.sender.transfer(1000 ether); → the second statement’s guard operands include a hash result and state, forming a hash-to-state pair. The transfer target is msg.sender, the amount is a literal and the syntax bag includes a hash.
w) owner.transfer(reward); reward = msg.value; → the amount is a state variable, msg.value flows to a state write, call_then_write.
x) if (now % 15 == 0) { msg.sender.transfer(this.balance); } → timestamp used in arithmetic and a guard, amount this.balance.
y) uint r = uint(keccak256(abi.encodePacked(block.timestamp))) % 2; → timestamp used as hash input, modulo operation.
z) pragma 0.5, function f(address payable c) public { c.call.value(1 ether); } → uninvoked_call_value=true, excluded from external calls, group F inapplicable. A standalone c.send(1); in the same file → send, ignored.
aa) target.delegatecall(msg.data) in a fallback function → delegatecall, data msg.data, target a state variable, is_fallback.
bb) modifier onlyOwner { if (msg.sender == owner) _; } → statements in the modified function satisfy rule 5′ with polarity + and a sender guard.
cc) function _check() internal { require(msg.sender == owner); } function f() public { _check(); x = 1; } → x = 1 satisfies rule 6 (internal_check).
dd) In the same contract, a modifier compares owner with msg.sender and function setOwner(address o) public { owner = o; } has no guard → the group K field for owner indicating “a writing function without sender guard protection exists” is true. The statement in setOwner writes an authorization variable without a guard.
ee) contract Wallet { function wallet() public { owner = msg.sender; } } → name_case_only_differs_from_contract=true, is_constructor=false. Results are identical across both views.
ff) Statements in `if (a || msg.sender == owner) {...}` → a guard exists, but the effective equality pair set is empty (|| is excluded).
gg) Corresponding statements using 0.4 forms throw, sha3, suicide, now and .value() and 0.5 forms revert(), keccak256, selfdestruct, block.timestamp and {value:} → identical facts field by field (version normalization).
hh) Two functions write and one reads the state variable declared as mapping(address=>uint) public balances; → group K records shape mapping, public visibility, writer count “multiple” and a read. Check the group M summary on the contract node and group L summaries on function nodes.

## 5. Additional tests
- View consistency. For all four tasks, facts must be identical node by node across both views except for names, which must match after reversing the bijection. List the reason for each discrepancy without relaxing the criterion.
- Name leakage. Identifiers in primary-view names may only be reserved names or anonymized names from the corresponding file. No filenames or absolute line numbers may occur outside provenance.
- Producer perturbation (Section 4.2). Apply perturbations (a) and (b) to a deep copy of the graph, then call extract directly. The resulting facts.jsonl must be bitwise identical. Perturbation (c) must raise an error.
- All outputs must pass validate(). The category name scan must pass.

## 6. Real-world data statistics (no training or grouping by label)
For each task and view, report row counts by node kind, nonempty rates for each fact field, unknown rates for dfg.status, order.status and guard_status, hit counts for each guard rule 1–6, successful/failed/inherited modifier resolution counts, the distribution of authorization variable counts, the number of uninvoked_call_value instances and the distribution of unresolved reasons. Write to artifacts/facts_v1/stats.json.

## Acceptance criteria
Tests and statistical checks pass. Append records to PROGRESS, HANDOVER and training_changes (doc_check --expect-cjk must pass). Commit NS-P3a. Do not proceed to NS-P3b.
```

### 5.5a2 Prompt NS-P3a2 — Refine unknown state classifications, handle disjunctive sender guards and test name independence (required before NS-P3b)

```text
# NS-P3a2 — Correct propagation of unknown state facts and handling of disjunctive guards, then regenerate and validate facts

Prerequisite. NS-P3a (bed6223f). Preserve facts_v1/accepted_attempt2 as read-only. Write new results to artifacts/facts_v1/accepted_attempt3/ and update CURRENT.json only after acceptance. Do not modify frozen DFG/L1/L2/L3 code or evidence, add DDG edges, train or use the GPU. Use the view specified by the current EXPERIMENT_POLICY.md (original) unless the user directs otherwise.

## Background (record review findings in PROGRESS)
1. For each L2 diagnostic whose kind contains "unresolved", facts.py::_bind_layers sets state.status to unknown for all statements in the enclosing function. In L2, state_name_missing means “this identifier is neither a local variable nor a member of the file-local scope”. Built-in functions and global names such as require, assert, keccak256 and now trigger this diagnostic. Consequently, 2123 reentrancy_node rows became unknown solely because of state_name_missing. Examples include `rewardsForA[recipient] = 0;` in reentrancy_bonus.sol (a write to a known state variable) and `if ( a == 0 )` and `return c;` in SafeMath (no state involvement). The four tasks have state unknown rates of 66%/66%/76%/81%.
2. Under the same mechanism, any event without an HCG node in a function (e.g., emit or revert) makes the function summary (group L) and contract summary (group M) unknown, even when the missing event has no bearing on the summary.
3. Guards. The condition `require(msg.sender == owner || msg.sender == address(this))` was classified as “not a sender guard”. This exposes an error in the Section 4.6 design rule excluding ||. If every disjunct is an equality comparison involving the sender (msg.sender or tx.origin), the condition necessarily restricts the sender to a set and therefore constitutes a sender guard.

## 1. Refining unknown state classifications (facts.py, adding facts_state.py if necessary)
1. **Diagnostic classification**. For each L2 unresolved diagnostic, retrieve the identifier and its syntactic role using the recorded AST position. If no position was recorded, rerun the frozen L2 binder in read-only mode to recover the position without changing frozen code. The following cases do not create state uncertainty and must never cause an unknown classification.
   - Solidity built-in functions and global names include require, assert, revert, keccak256, sha3, sha256, ripemd160, ecrecover, addmod, mulmod, selfdestruct, suicide, now, blockhash, gasleft, type, abi and msg/tx/block/this/super.
   - Names used as types or casts include address, payable, bool, string, byte, bytes, bytesN, intN, uintN, the fixed/ufixed families and type names in `new T(...)` or variable declarations.
   - Names of called functions appearing only in callee position (the function part of call_expression), event names after emit and modifier invocation names in function headers.
   Only the remaining unresolved identifiers in read or write value positions indicate state uncertainty. These are typically members of base classes declared outside the file.
2. **Scope of propagation**
   - Set a statement’s own state.status to unknown only when its AST contains a state-uncertain identifier as defined above, it uses a local variable with an unresolved alias, or it has an unprojected state effect.
   - Function-level uncertainty arises if any statement contains a state-uncertain identifier in a write position, an unresolved alias or an unprojected state write. Limit its effect to the state-write-related bits in that function’s group L, the group K writer counts and “unguarded writes” involving that function, and group C ordering under the existing missing_effects rules.
   - Compute the remaining bits of groups L and M directly from the complete function/contract AST, including emit, revert and other constructs lacking HCG nodes. Missing projections must not make those bits unknown. Use all L2 evidence for group K writer counts, including statement and function information in unprojected evidence.
3. Retain the unresolved counts on each row as diagnostics. Change only the determination of status.

## 2. Disjunctive sender guards (facts_guards.py)
- For effective comparisons, if every term in a disjunction (||) is an effective equality between a sender-class env value (msg.sender or tx.origin) and another operand, the condition is a sender guard. Set eq_pairs to the union of operand-class pairs across all terms and add disjunctive=true to the guard record. If any term is not a sender equality, retain the existing exclusion from equality pairs.
- For negative polarity, apply De Morgan’s laws. Under rule 3, `if (msg.sender != a && msg.sender != b) revert;` is effectively equivalent to `msg.sender == a || msg.sender == b` and is also a disjunctive sender guard.
- Recompute authorization variables and groups K/L/M accordingly.
- Add the following Oracle cases, writing expectations before execution.
  ii) require(msg.sender == owner || msg.sender == address(this)); x = 1; → sender guard, eq_pairs includes an env-to-state pair, disjunctive. The variable owner is an authorization variable.
  jj) if (msg.sender != a && msg.sender != b) revert(); y = 1; → rule 3, sender guard, eq_pairs includes both terms (env-to-state when a and b are state variables), disjunctive.
  kk) require(msg.sender == owner || paused == false); → not a sender guard because one term does not involve the sender.
  ll) In function f, `require(msg.sender == owner); rewards[a] = 0;` and in the other function `uint c = a * b; assert(c / a == b); return c;` → state.status is supported for every statement in both functions. Built-in names do not introduce uncertainty.
  mm) A contract inherits a base class from outside the file. A function accesses `inheritedVar = 1;` with no in-file declaration for this name → state.status=unknown for this statement. Another statement in the same function writing only to an in-file state variable remains supported.
  nn) A function contains `emit Log(now);` (emit has no HCG node) → its group L timestamp-use bit is 1, with status supported for groups L/M.
- Existing case ff (`a || msg.sender == owner`) retains “no equality pairs, not a sender guard”.

## 3. Name independence tests
- Fixture level (mandatory). Rename all non-reserved identifiers in every Oracle source using a deterministic bijection (e.g., n1, n2…) and extract the facts again. All facts must match field by field except names (identical after reversing the bijection) and the group I “differs only in case” bit. Compute that bit from the spelling before renaming by explicitly supplying the inverse map in the test.
- Real-world data level. Run only after the user confirms the view policy (see Section 5F). Do not read anonymized artifacts at this step.

## 4. Regeneration and comparison
- Extract all four tasks again into accepted_attempt3/original/ and compare row by row with accepted_attempt2.
  - Expected changes are confined to state.status, status and affected bits in groups L/M/K, is_sender_guard/eq_pairs/disjunctive on guards, authorization variables and the corresponding populated bits.
  - Per-row reads/writes lists, calls, environment, arithmetic, syntax and DFG facts must remain unchanged. List the cause of each additional difference without relaxing the criterion.
- Report each group’s unknown rate before and after correction using the same denominator as NS-P3a, together with a breakdown by cause. Report the number of disjunctive sender guards and newly identified authorization variables.
- Repeat the cross-category smoke test (the other 5 categories, original names, no graphs). Require 0 exceptions.

## 5. Tests and acceptance
All node_sem tests, dfg_v2 tests and original regression tests pass. The facts_verify check passes for accepted_attempt3. CURRENT.json points to accepted_attempt3, with the earlier version marked superseded. Append records to PROGRESS, HANDOVER and training_changes (doc_check --expect-cjk must pass). Commit NS-P3a2. Do not advance to NS-P3b.
```

### 5.5a3 Prompt NS-P3a3 — Conjunctive guards, throw, three-valued summaries and targets of uncertainty in group K (required before NS-P3b)

```text
# NS-P3a3 — Four corrections to the precision of facts and regeneration of accepted_attempt4

Prerequisite. NS-P3a2 (e2d7e195). Preserve accepted_attempt3 as read-only. Write new results to artifacts/facts_v1/accepted_attempt4/ and update CURRENT.json only after acceptance. Use the original view (EXPERIMENT_POLICY). Leave frozen DFG/L1/L2/L3 code, grammar, graphs and evidence unchanged. Do not train or use the GPU.

## Background (record review findings in PROGRESS)
1. The frozen grammar attaches a member suffix to the entire binary expression on the left. It parses `a && msg.sender == owner` as `(a && msg).sender == owner` and `msg.sender==owner && msg.sender!=newOwner` as `((msg.sender==owner) && msg).sender != newOwner`. The facts_boolean module activates only if a condition contains `||` or contains `&&` with negative polarity or a `!`. Positive conjunctions still use the old AST path, so neither example is identified as a sender guard. In real data, the changeOwner function in buggy_2.sol and buggy_3.sol contains `assert(msg.sender==owner && msg.sender!=newOwner)` (present in the SolidiFI base sources for all 7 categories). The subsequent `owner=newOwner` was recorded as an unguarded write to an authorization variable, inflating group K unguarded_write_functions by 1.
2. The frozen grammar parses `throw` (a statement keyword in 0.4.x) as an identifier inside an expression_statement. L2 reports state_name_missing. Because GLOBALS omits it, the result is classified as uncertain_state_value, with 10/10/32/8 occurrences across the four tasks. Examples include `{ throw; }` in etherbank.sol, `throw;` in reentrancy_simple.sol and multiple instances of `if(intitalized)throw;`. The containing statement receives state=unknown and the group K read fields become unknown for all state declarations in the same contract.
3. Summaries do not use three-valued logic for uncertainty. Values established by definite evidence are still included in unknown_fields. For example, a declaration with a confirmed read inside a guard (read_in_guard=true) or a confirmed unguarded write (unguarded_writer=true) is marked unknown solely because another access in the same contract is uncertain. Of the 410 unknown K rows in reentrancy_contract, more than 300 have at least some fields marked unknown whose values are already established.
4. Uncertainty in group K affects too broad a set of targets. Issues with targets=None (unresolved names, ambiguous names, alias uses and assembly) make the relevant fields unknown for all state declarations in the same contract, including inherited declarations. An unresolved or ambiguous name can refer only to declarations with the same name. A storage alias can refer only to declarations of reference types (mapping, array, struct, string, bytes). Assembly without sload/sstore/delegatecall/callcode neither reads nor writes the current contract’s storage.
5. facts_cfg.apply_order relies on the inclusion of the starting node in immediate_dominators under networkx 2.6.3. With networkx ≥3.5 the starting node is omitted and dominates() raises KeyError (reproduced under networkx 3.7). A different server environment may therefore cause an error.

## 1. Unified handling of conjunctions and disjunctions (facts_boolean.py, facts_guards.py)
- Whenever the top level of a condition after removing enclosing parentheses contains `&&`, `||` or a prefix `!`, use Boolean grouping based on the original AST tokens (the existing parse in sender_condition) regardless of polarity. Otherwise retain the original path.
- Conjunctions (positive && or negative ||). Any sender equality term suffices to establish a sender guard. Set eq_pairs to the union over all sender equality terms and disjunctive=false unless a term is itself a disjunctive sender guard. Nonequality terms (!=, >, ordinary Booleans) neither contribute pairs nor invalidate the guard.
- Retain the NS-P3a2 definition for disjunctions.
- Consistency check. Across all Oracle cases and all four tasks, for every condition without the parsing error (the AST contains no member_expression whose object is a binary_expression), both paths must yield identical (eq_pairs, is_sender_guard). Report the number of discrepancies (expected 0).
- Add the following Oracle cases after writing the expectations.
  oo) assert(msg.sender == owner && msg.sender != newOwner); owner = newOwner; → rule 1, sender guard, eq_pairs=[env_state], disjunctive=false. The variable owner is an authorization variable. Exclude this write from unguarded.
  pp) require(now > deadline && msg.sender == owner); x = 1; → sender guard, eq_pairs=[env_state].
  qq) require(paused && tx.origin == owner); x = 1; → sender guard (tx.origin), eq_pairs=[env_state].
  rr) if (b > 0 && msg.sender != p) { y = 1; } → rule 2, positive polarity, no sender guard (!= does not form an equality pair).

## 2. throw (facts_state.py)
- Add `throw` to the set of language keywords/built-in names that do not introduce state uncertainty (alongside require and revert).
- New Oracle case ss). In a 0.4.x function, `if (!ok) throw; balances[msg.sender] = 0;` (balances is a state variable in this file) and `{ throw; }` → every statement has state=supported and the state declarations in the same contract have no unknown group K fields.

## 3. Three-valued summaries (facts_summary.py)
Determine unknown_fields using Kleene’s three-valued logic. A field is unknown only if an uncertain contribution could change its value.
- Existential Boolean fields (K: read_in_guard, used_as_call_value_or_target, unguarded_writer. L: state_write, auth_write, sender_guard, write_then_call, call_then_write. M: auth_state). If definite evidence already establishes true, the field is known to be true. It is unknown only when the definite evidence yields false and relevant uncertainty exists.
- Count fields. The values of read_functions/write_functions are known once they reach "many". The fields unguarded_write_functions and auth_state_count remain unknown under relevant uncertainty because their numerical values may increase.
- only_constructor_writes is known to be false once a definite nonconstructor write exists. Otherwise apply the existing rules.
- Group L sender_guard is known to be true if the function already has a confirmed sender guard (its own require/early exit or a statement guard), even when guards on other statements are unknown.
- Extend schema validation to require status=="unknown" if and only if unknown_fields is nonempty.

## 4. Targets of uncertainty in group K (facts_state.py, facts_summary.py)
Record targets (a set of declaration identities) for each issue. Apply the effect on group K only to declarations in targets.
- Unresolved name/ambiguous name/uncertain_state_value (from identifier). Set targets to the state declarations with the same spelling as the identifier in the scope of the contract containing the issue, including inherited same-file base classes. An empty set affects no K row because the name refers to a declaration outside the file.
- unresolved_alias_use. Set targets to all state declarations of reference types (mapping, array, struct, string, bytes) in scope.
- assembly_effect. Treat the block as writing only if it contains a yul_evm_builtin of sstore, delegatecall or callcode. Treat it as reading if sload is present. If neither is present, generate no state issue. Set targets to all state declarations in scope.
- For file_fallback and unlocated_diagnostic, retain the full scope as a conservative measure.
- Leave the statement-level determination of state.status unchanged. It still depends on the statement’s own issues.
- New Oracle cases. tt) A contract declares `uint a; mapping(address=>uint) m;` and a function writes a member of an external-file base class via `inherited = 1;` → neither a nor m has unknown group K fields. uu) In the same contract, `Rec storage r = recs[i]; r.v = 1;` with an unresolved alias → only the reference-type declaration (recs) has unknown write fields. The declaration `uint a` is unaffected. vv) Assembly containing only `extcodesize` → no state issue.

## 5. Robustness across versions (facts_cfg.py)
After computing dominators in apply_order, execute dominators.setdefault(ir.entry, ir.entry). Add a test verifying unchanged results when networkx returns a dictionary that omits the starting node. This can be simulated with monkeypatch.

## 6. Regeneration and comparison
- Extract all four tasks again into accepted_attempt4/original/ and compare row by row with accepted_attempt3. Permitted changes are limited to eq_pairs/is_sender_guard/disjunctive in guards, self_condition.eq_pairs, state.status, order.status, diagnostic scope entries in unresolved, status and unknown_fields in K/L/M, bits affected by guard or authorization changes (auth, unguarded_*, sender_guard, auth_write, auth_state*) and auth bits in state read/write entries. Read/write variables, shapes and counts, calls, environment, arithmetic, syntax and DFG facts must remain strictly unchanged.
- Report the row count affected by each correction (guards, throw, three-valued logic, targets), state/K/L/M unknown rates before and after correction for the four tasks (same denominators as before), before/after comparisons for changeOwner in buggy_2/buggy_3 (source SHA and row_key), and the discrepancy count from the consistency check.
- Repeat the 5-category smoke test (original names, no graph). Require 0 exceptions.

## 7. Tests and acceptance
All node_sem, dfg_v2 and original regression tests pass. The facts_verify check passes on accepted_attempt4. CURRENT.json points to accepted_attempt4. Append records to PROGRESS, HANDOVER and training_changes (doc_check --expect-cjk must pass). Commit NS-P3a3. Do not advance to NS-P3b.
```

### 5.5b Prompt NS-P3b — M2 fields and encoding, M3a vectors and CTX/STATIC modalities

```text
# NS-P3b — Generate and encode M2 context fields (CTX) from facts, generate M3a multi-hot vectors (STATIC) and write modalities conforming to the carrier contract

Prerequisite. NS-P3a3 passed review. Inputs are artifacts/facts_v1/accepted_attempt4/original/<task_id>/facts.jsonl as referenced by CURRENT.json (facts v1.1, verify SHA and seal) and the original-name view of text_v1. Under EXPERIMENT_POLICY.md, generate only original, always set <view> to original and do not read anonymized artifacts. Do not train. Before GPU encoding, perform a nonblocking check of .training.lock.

**Field-level uncertainty (v1.1)**. Process unknown_fields for K/L/M individually. When a field occurs in unknown_fields, write "unknown" for it in M2. In M3a set all its value bits to 0 and its unknown bit to 1. Encode all other fields normally. Never clear an entire group solely because its status=unknown. Continue to handle status for state/order/dfg/guards according to Section 4.6 using the 5 unknown bits in group N.

## 1. M2 fields (scripts/node_sem/ctx_fields.py)
ctx_fields(facts_row, text_row, names="original") -> dict. Generate the fields in the order and for the applicable nodes specified in Section 4.5. Use "-" for absent values, "unknown" for indeterminate values and @±k for relative distances. Limit FROM/TO to 2 entries each, ordered by |offset|. Use only enumerated values and names from facts in the field text. Exclude filenames, absolute line numbers and category names.
- names="original". Use original variable spellings for the primary output.
- names="masked" (mandatory name leakage control generated concurrently). In each node’s field text, replace variable names with placeholders such as STATE1, PARAM1, LOCAL1 and ENV according to declaration role and order of first appearance in the fields of that node. Use the same placeholder for the same name within a node, without maintaining consistency across nodes. All other fields must match original character for character. This control is necessary to determine the contribution of names in CTX because injected SolidiFI names in the original view (owner_txoriginN, _re_ent, _intou, _TOD, _tmstmp, bug_unchk_send, etc.) almost directly reveal the label. The NS-P5 plan will determine whether to use this control during training.
Output artifacts/ctx_v1/original/<task_id>/{ctx_fields.jsonl, ctx_fields_masked.jsonl} and a manifest (row set = full F3 set, in text_v1 order).

## 2. Encoding (nodesem, add --ctx mode to offline/encode.py)
- Read ctx_fields.jsonl and assemble text in the format specified in Section 4.5. Using the primary encoder’s tokenizer, apply the progressive truncation order in Section 4.5 to reach 256 tokens, then encode with the same model, pooling and precision as M1.
- Encode each names variant separately. Output artifacts/ns_p3/encoded/original/<task_id>/emb_ctx_<model>.npz, emb_ctx_masked_<model>.npz and corresponding CTX modality manifests. Satisfy the carrier._load contract (Section 5.4, part 2b). Point input_text to ctx_fields.jsonl. Include at least facts.py, facts_schema.py, ctx_fields.py, encode.py and text_view.py in implementation. Also record the number of nodes truncated at each level in the manifest.
- Repeat encoding once on the same input. Require bitwise identity or maximum error ≤1e-6 and specify which applies.

## 3. M3a (scripts/node_sem/static_profile.py and behavior_schema.json)
- In behavior_schema.json, specify each field’s group, name, encoding (one-hot/multi-hot), column interval, applicable node kinds and default for “inapplicable”. Derive the total dimension from the schema without hardcoding it. In group N, after the Section 4.6 specification’s 5 unknown bits, add 1 unknown bit per field in K/L/M that may appear in unknown_fields. Read the field list from facts_schema without writing it manually.
- encode(facts_row) -> uint8 vector. explain(vec) -> list of field names. Ensure round-trip consistency and exactly one 1 in each one-hot group.
- Output artifacts/ns_p3/static/<view>/<task_id>/static.npz (float32 0/1) and a STATIC modality manifest satisfying the carrier contract. Set present to true for every row. Point input_text to facts.jsonl. Include facts.py, facts_schema.py, static_profile.py and behavior_schema.json in implementation.
- Name independence. Apply a bijective renaming of identifiers to the Oracle source, then extract and encode facts again. Static vectors must be bitwise identical (compute the group I “differs only in case” bit using the inverse map). The ctx_fields_masked text must be identical character for character.

## 4. Tests
- Schema. Column intervals must be disjoint and cover every dimension. Each group’s applicable node kinds must match Section 4.6. Each one-hot group must contain exactly one 1. Check encode/explain round trips. Set group N unknown bits to 1 when the corresponding status=unknown or the field occurs in unknown_fields, and set the associated fact bits to 0. Use constructed cases to assert that fields outside unknown_fields are encoded normally even when the group has status=unknown.
- M2. The field set for each node kind must match Section 4.5. Construct overlong examples to trigger every truncation level and verify that field labels survive. Exclude filenames and absolute line numbers. Scan the entire masked text for identifiers other than reserved names and placeholders and require none. Render fields in unknown_fields as "unknown".
- Producer perturbation. After perturbations (a) and (b) to the input graph of the facts generator, ctx_fields and static outputs must remain bitwise identical.
- Carrier. The carrier.load_modality check must pass for all CTX and STATIC manifests. The carrier.carry function must assemble S3 (CODE+CTX in addition to TOKEN) and S4 (CODE+CTX+STATIC) on G0 and G3R with the dimension given by FeatureSpec.carrier_dim(). Perform assembly only, without model construction or training. Use a temporary spec here. FeatureSpec configuration files will be registered in NS-P4.

## 5. Statistics
For each task, report for each M3a dimension the proportion of values equal to 1 (without grouping by label), nonempty and "unknown" rates by M2 field, truncation level distributions (separately for original and masked), encoding deduplication rate and elapsed time. Write to artifacts/ns_p3/stats.json.

## Acceptance criteria
Tests and statistical checks pass. Append records to PROGRESS, HANDOVER and training_changes (doc_check --expect-cjk must pass). Commit NS-P3b.
```

### 5.5b2 Prompt NS-P3b2 — STATIC additions and three-valued encoding, CTX parameter source labels (required before NS-P4)

```text
# NS-P3b2 — Apply three corrections to NS-P3b artifacts, regenerate STATIC and CTX and repeat encoding

Prerequisite. NS-P3b (aa81bcde). Leave facts unchanged (CURRENT remains accepted_attempt4). Keep previous ns_p3 artifacts read-only. Write new results to a new directory (e.g., artifacts/ns_p3/attempt_b2/) and update artifacts/ns_p3/CURRENT.json only after all acceptance checks pass. Follow EXPERIMENT_POLICY for the view (original + masked control). Do not train. Perform a nonblocking check of .training.lock before using the GPU for CTX encoding.

## Background (record review findings in PROGRESS)
1. The single-level checked operation approved and extracted in NS-P3a (checked_call, where a statement calls a uniquely resolved same-file internal/library function that performs an operation and checks its result) was omitted from STATIC and CTX. I omitted it from the tables in Sections 4.5/4.6. The implementation followed those tables. The four tasks contain 214/103/271/105 supported rows with result_condition_check=true (AC contract/node, reentrancy contract/node). This is the only STATIC bit that represents checked arithmetic, such as SafeMath, independently of names. It is necessary for extension to arithmetic and the other categories.
2. STATIC clears all value bits for groups B (state access), C (order) and D/D1/D2 (guards) when the group status is unknown. However, multi-hot bits in these groups represent existential facts. True values established by definite evidence (e.g., confirmed call_then_write with CFG support, a resolved sender guard or a projected state write) remain true under uncertainty. Under the same three-valued rule used for K/L/M in NS-P3a3, retain these values as 1 and set the corresponding group N unknown bits. In real data, statement rows with unknown order but confirmed true order bits numbered 35/31/31/31 (reentrancy contract/reentrancy node/AC contract/AC node). Rows with unknown guards but at least one confirmed guard numbered 2/2/7/2. Rows with unknown state but confirmed read/write entries numbered 10/7/13/7.
3. Parameters in CTX originate at function entry. Their relative distance in facts is None and was rendered as "unknown" (e.g., `USE recipient:param:unknown` and `FROM unknown: function withdrawReward(...)`). This conflates function entry with genuinely indeterminate sources. As a result, stats shows an unknown rate of 35% for FROM. Lack of L1 support actually accounted for only 439/6635 unknown cases (reentrancy_node).

## 1. STATIC (static_profile.py, behavior_schema.json)
- Add `arith.checked_by_helper` to group G (a single multi-hot bit). Set it to 1 when checked_call.status=supported and result_condition_check=true. Apply it to the same node kinds as checked_call (statements and functions).
- Add `unknown.checked_call` to group N. Set it to 1 when checked_call.status=unknown, in which case checked_by_helper is 0.
- Three-valued encoding. For the multi-hot bits in group B (write_indexed, write_scalar, read_indexed, write_auth, read_auth, array_size_change), all bits in group C and the multi-hot bits in groups D/D1/D2, continue to use confirmed entries when the group status is unknown (retain true as 1) and simultaneously set the corresponding N bit. Do not set the group D "none" bit to 1 when guards are unknown. Keep the group B write_count/read_count one-hot groups entirely at 0 when state is unknown. Express this rule as a field property in the schema (e.g., unknown_policy: "keep_true" / "zero"). Have encode use the property without branching on field names in code.
- Derive dimensionality from the schema (expected 243 → 245). Record the correspondence between old and new column names.
- Tests. Add cases covering checked_by_helper (a single-level call to a SafeMath-style `c = a + b; require(c >= a); return c;` → 1, ambiguity between two definitions with the same function name → excluded). Unknown order with confirmed call_then_write → C bit 1 and N.order 1. Unknown guards with another resolved require sender guard → D sender bit 1, none bit 0 and N.guard 1.

## 2. CTX (ctx_fields.py)
- When the source statement is a function/constructor/modifier/fallback node (where a parameter is defined), use the distance label "entry" instead of "unknown". Likewise, use ":entry" for parameter sources in DEF/USE. Use "unknown" only when the source node is genuinely missing or cannot be located.
- Count "entry" and "unknown" separately in stats.
- Regenerate and re-encode both original and masked text using the same model, assets, pooling, precision and truncation rules as NS-P3b. Require bitwise identity between the two passes.

## 3. Regeneration and acceptance
- Write the new STATIC and CTX outputs to a new directory and compare them row by row with the earlier artifacts. For STATIC, permit changes only in the two new columns and those affected by the three-valued rules in Section 1. Report the number of changed rows per column. For CTX text, permit only "unknown"→"entry" substitutions. Verify by row-level diff that all other characters are identical and report the number of rows whose truncation level changed as a result.
- All carrier checks for the new STATIC/CTX outputs pass. The assembled dimensions of S3/S4 on G0 and G3R equal FeatureSpec.carrier_dim().
- All node_sem, dfg_v2 and original regression tests pass. Append records to PROGRESS, HANDOVER and training_changes (doc_check --expect-cjk must pass). Commit NS-P3b2. Do not advance to NS-P4.
```

### 5.6 Prompt NS-P4 — Fusion, graph-free control and CPU smoke testing

```text
# NS-P4 — concat/gated fusion, modality dropout, layers=0, S2–S4-noG configurations and CPU smoke testing

## 1. Fusion (adapter.py)
- concat. Apply LayerNorm(d_m) → Linear(d_m,128) to each continuous modality m (CODE, CTX, STUDENT, TEACHER*). For STATIC, omit LayerNorm and apply Linear(d_static,128) directly. For TOKEN_IDS, if present, use the shared EmbeddingBag followed by the type-specific Linear(64,128). Output h = Σ_m p_m · z_m + b (shared bias b, no bias in any Linear layer).
- gated. Compute z_m as above. Set logits = W_g [p_1 z_1; …; p_M z_M] (Linear(M·128, M)). Set the logit for p_m=0 to −inf. If all modalities are missing, h=b. Otherwise, g = softmax(logits) and h = Σ g_m z_m + b. Store last_gates as a detached CPU tensor.
- Modality dropout applies only when self.training is true. For each forward pass, use a CPU torch.Generator to generate a Bernoulli mask (seed = parameter_seed(fit_seed, "modality_dropout", [task_id, fold, profile, spec_digest]) plus the current forward count), then move it to the device. Apply the mask to presence bits. Leave the global random number generator unaffected.
- Initialize parameters according to Section 4.9. Enforce stable parameter names (e.g., adapt_ws.3.proj.CODE.weight) in tests.

## 2. layers=0
When spec.layers=0, make_nodesem_model passes layers=0 to make_model. Confirm the findings of NS-P0 experiment C. The authors’ forward method can be used directly. Use this setting only on G0. Forward and backward passes must work for both node and contract tasks.

## 3. Configuration registration
Register configs/S2.json, S3.json, S4.json, S4g.json, and S4-noG.json (view original under EXPERIMENT_POLICY, using the primary encoder for CODE and CTX), plus the naming controls S3m.json and S4m.json (using ctx_masked for CTX, otherwise identical). Record carrier_dim for each configuration using FeatureSpec.carrier_dim() and behavior_schema.json after NS-P3b2 (after NS-P3b2, S3=514 and S4=760).
- Original-name baseline configurations. When EXPERIMENT_POLICY specifies original names, the paired baseline must match the feature view. Register configs/S0o.json and S1o.json. Obtain TOKEN_IDS from the original-name view’s token IDs (the original graph token attribute without 8G renaming). Verify provenance and SHA. Do not infer them from anonymized features. Check on CPU that the S0o carrier is bitwise identical to the original graph token attribute and that the model constructed for S0o is bitwise identical to the 8H S0 initial state except for input features. If a verifiable original-name token source cannot be found, stop and report without generating one independently. Whether to run S0o/S1o formally depends on the NS-P5 plan.

## 4. CPU verification and smoke tests (excluded from formal training)
Use reentrancy_node fold0 (G3R, except that S4-noG uses G0).
- For each configuration, construct the model, load the initial state, and call benchmark_v2.trainer.fit for 1 epoch (change only maximum_training_epochs to 1 in config and explicitly label it as a smoke-test configuration). Record whether the loss is finite, whether the new module parameters have nonzero gradients, whether gcs/classify initial states match 8H, construction time, carrier dimension, and GPU memory estimated from tensor sizes.
- gated. Gate weights for each node sum to 1 (error ≤1e-6). If all modalities are absent, the output equals the bias without NaN.
- Modality dropout. At p=1, all presence bits are 0 and the output equals the bias. At p=0, results are bitwise identical to those with dropout disabled. Two runs with the same fit seed must be bitwise identical.
- Construction time. If the ratio of construction times for S4 and 8H exceeds 3, report it in PROGRESS. Do not change get_node_token independently.

## 4b. GPU memory probe (user authorization required, 1 epoch, excluded from formal results)
In 8H, minimum free memory across the GPU for reentrancy_contract G3R was only 44 MiB. After authorization, under local_dev_v1 and holding the same .training.lock, use reentrancy_contract fold0 G3R with S1 and S4 for 1 epoch each. Record peak allocated/reserved memory and minimum free memory across the GPU. If either encounters OOM or minimum free memory falls below 100 MiB, stop and report. Do not reduce the configuration independently.

## 5. Tests
- Linear equivalence of concat. A single Linear operation on concatenated modalities must yield bitwise-identical results to Σ p_m z_m (without LayerNorm).
- Masking and normalization for gated.
- Deterministic dropout active only in training mode.
- Stable parameter names.
- Forward and backward passes with layers=0.

## Acceptance
Require all tests and smoke tests to pass. Record D, construction time, and smoke-test results for each configuration in PROGRESS.md. Commit NS-P4.
```

### 5.6b Prompt NS-P4b — GPU functional acceptance (relative threshold) and dropout seed correction (required before NS-P5)

```text
# NS-P4b — Correct the GPU memory threshold, complete GPU acceptance, and distinguish dropout seeds by node type

Prerequisite. NS-P4 (3b132618). Retain ns_p4/attempt2 in read-only mode (including the state at the S1o interruption). Write new results to ns_p4/attempt3/. Do not register a formal experiment or modify HGT, the trainer, graphs, features, or 8H.

## Background (review conclusions to record in PROGRESS)
1. In NS-P4 Section 4b, I incorrectly set the threshold to “stop if minimum free memory across the GPU falls below 100 MiB.” For 8H S0 on reentrancy_contract/G3R over 5 folds, peak reserved memory was 2094 MiB and minimum free memory was 44–74 MiB. The threshold would have disqualified 8H itself. S1o peak allocated memory of 1853 MiB and peak reserved memory of 2074 MiB were both no higher than 8H S0 values of 1895/2094 MiB, showing no memory regression in S1o. The inappropriate threshold caused the stop. The implementation was sound. Codex correctly followed the rules by stopping, avoiding retries, and preserving the state.
2. On the local 4 GiB GPU, CUDA/DGL context initialization alone occupies approximately 1244 MiB. S4 has input width 760 (8H has 512) and approximately 1.1M additional parameters. It will probably exceed the local headroom on reentrancy_contract/G3R. Local checks can verify the GPU execution path’s functional correctness. Measure full-scale GPU memory requirements on the server.
3. The seed in adapter.reset_dropout is parameter_seed(fit_seed, "modality_dropout", [task, fold, profile, spec_digest]), omitting node type. Adapters for all node types generate identical Bernoulli sequences at the same forward count, so nodes with identical row indices across types are retained or dropped simultaneously. I omitted ntype from the seed definition in NS-P4.

## 1. Dropout seed (adapter.py)
- Change the seed to parameter_seed(fit_seed, "modality_dropout", [task_id, fold, profile, spec_digest, ntype]).
- Test that adapters with different ntype values produce different masks at the same forward count (use enough rows to assert that the masks are not entirely identical), two runs for the same ntype are bitwise identical, evaluation mode does not advance the counter, and the global RNG is unaffected.
- Rerun the complete NodeSem suite. Repeat CPU smoke tests only for multimodal configurations with dropout (S3, S3m, S4, S4g, S4m, S4-noG) on reentrancy_node fold0 for 1 epoch each. Write results to attempt3. Preserve earlier results without comparing loss magnitudes.

## 2. GPU memory threshold (GPU mode in p4_acceptance.py)
- Remove the absolute 100 MiB threshold. Only OOM (or a CUDA error) requires an unconditional stop.
- Relative comparison. For the same task/fold/graph configuration, read 8H resources.csv (S0 peak_allocated, peak_reserved, minimum_free) and report the differences for NodeSem configurations. If the ratio of peak_reserved to its 8H value exceeds 1.25, flag “substantially increased GPU memory requirements” in the report without stopping.
- Pre-launch free memory must still be ≥3000 MiB (to ensure no other processes occupy the GPU). Otherwise, do not start and report the condition.

## 3. GPU acceptance (1 epoch, informal, holding .training.lock)
- For reentrancy_node fold0 G3R, use S1o, S2, S4, S4g, and S4m. For S4-noG, use G0. Each case must complete 1 epoch of training, save best/last, score inner_val/outer_test, and pass reload consistency checks (the same checks as CPU acceptance).
- GPU/CPU consistency. For S4 and S4g, perform one evaluation-mode forward pass per device (CPU and GPU) from identical initial states. Require maximum absolute logit difference ≤1e-4 (relative ≤1e-4) and check that last_gates resides on CPU and each row sums to 1.
- For reentrancy_contract fold0 G3R, run S1o and S4 for 1 epoch each to measure GPU memory (relative reporting in Section 2). If S4 encounters OOM, record the stage and allocated/reserved memory at that time. Mark it “requires server measurement” without reducing the configuration or retrying.
- Report a table with each case’s peak allocated memory, peak reserved memory, minimum free memory, differences from 8H S0, and elapsed time.

## 4. Acceptance
Require NodeSem, dfg_v2, and the original regression tests to pass. All GPU functional acceptance checks on reentrancy_node must pass for this step to succeed. Record actual reentrancy_contract GPU memory results (OOM does not constitute failure but must be included in NS-P5 resource prerequisites). Append to PROGRESS, HANDOVER, and training_changes and require doc_check --expect-cjk to pass. Commit NS-P4b. Do not advance to NS-P5.
```

### 5.7 Prompt NS-P5 — Plan and seal batch N-A (no training)

```text
# NS-P5 — N-A plan (original-name view, {S0o,S1o,S2,S4} × {G0,G3R} × 30 folds = 240 new fits)

Basis. PROMPTS r16 Section 4.12 and EXPERIMENT_POLICY (original names as primary). Do not reuse anonymized 8H S0 or use it as a paired baseline. Include it solely as a historical reference in the report.

## 1. Preparation
- Write a carrier NPZ and manifest for each (configuration, task, graph configuration). S0o/S1o use original-name token IDs (verify bitwise identity with original graph tokens). S2/S4 use CODE/CTX/STATIC from NS-P3b2 (ns_p3/CURRENT). Verify row identities and SHA values.
- Generate step-zero initial states for 240 jobs (node_sem.init). S0o must be bitwise identical to the 8H S0 initial state (same parameters, differing only in inputs). Shared parameters in the other configurations must match 8H. Record file SHA and state SHA, then construct each model on CPU and verify its digest.
- The plan must reproduce each job’s dropout identity (fit_seed, task, fold, profile, spec_digest, ntype).

## 2. Plan (create artifacts/batch_NA_v1/ exclusively)
- Each job specifies task_id, fold, seed=1, profile, spec (reference and digest), graph reference, label_view (L-audit), folds, initial state, carrier, config (identical to 8H), and device type.
- Preregister the following in the plan. Subsequent changes are prohibited.
  - Primary endpoint. For reentrancy_node, G3R, compare S4 − S0o using L-audit best outer BF1, paired over 10 folds with a two-sided Wilcoxon test.
  - Holm family (reentrancy_node, G3R). S4−S0o, S1o−S0o, S2−S0o, S4−S2.
  - Interaction (descriptive). (S4−S0o)_G3R − (S4−S0o)_G0, accompanied by the interpretation in Section 3 item 21.
  - Required descriptive results. For each configuration, stratify by SolidiFI/non-SolidiFI (BF1, TP/FP/FN, Wilson intervals, assigning strata solely by the filename prefix buggy_ without reading labels). For reentrancy, include per-node probability tables for the 32 non-SolidiFI positives and all non-SolidiFI false positives. For access control, include per-node probabilities for the 20 non-SolidiFI positives. Include per-fold error counts and relative error reduction in the discussion of ceiling effects. Report anonymized 8H S0 scores only in a historical reference column.
  - S* selection rule. Use inner_val best BF1, averaging first within folds and weighting all four tasks equally. Select among S1o/S2/S4 × G3R. Break ties in favor of the smaller carrier dimension.
  - Required report contents. Include everything in Section 4.12.
- Devices. Specify in the plan the device type for each comparison family (local RTX3050 or server, never mixed in the same comparison). Record allow_tf32 settings for matmul and cudnn. Leave default settings unchanged during training, but include actual values and the GPU model in every receipt.
- Resource prerequisites (measured in NS-P4b). On reentrancy_contract/G3R, S4 reached peak reserved memory of 2194 MiB and minimum free memory of 44 MiB (8H S0 reached 2094/44–74 MiB). Local execution is possible but has no headroom. Only OOM/CUDA errors require an unconditional stop. If any N-A fit encounters OOM, stop the entire batch and report. The user must decide whether to rerun all configurations for that task on the server. Moving only the configuration that encountered OOM is prohibited.
- runtime comprises _code_refs() ∪ node_sem code SHA values.
- Estimate local elapsed time and GPU memory from 8H measurements and NS-P4b single-epoch data. S0o/S1o should be approximately comparable to 8H. The expected time ratio per fit for S4 versus 8H is approximately 1.1–1.5.

## 3. Authorization template
Set execution_authorized=false in authorization.template.json. The user must fill in label scheme L-audit, seed=[1], execution location (local or server), resource policy local_dev_v1, and view original. Stop and await user authorization.

## Tests
Detect plan/seal tampering. Reject changes in carrier or initial state SHA. Refuse to launch after runtime changes. Refuse aggregation when a comparison family includes different device types or TF32 settings.

## Acceptance
Seal the plan and seal files. Record time and GPU memory estimates in PROGRESS.md. Commit NS-P5. Do not train.
```

### 5.8 Prompt NS-P5A — Execute and report N-A (after user authorization)

```text
# NS-P5A — Execute N-A

0. Formal worker (r17). The NS-P5 plan did not bind the execution entry point (legacy execution.py accepts only anonymized S0/S1 and must continue to reject this plan). Add scripts/node_sem/batch_na_worker.py and reuse the core run_fit path accepted in NS-P4/P4b (construction → carrier and initial state verification → FitInputGuard → frozen trainer.fit → best/last scoring and reload) subject to the following requirements.
   - Never override maximum_training_epochs, patience, learning rate, or any training configuration. effective_config must match the job’s config in the plan field by field. Assert in tests that the smoke-test setting maximum_training_epochs=1 cannot occur on the formal path.
   - Read initial states only from step-zero files referenced by the plan. Check the file SHA and state digest.
   - Each receipt records the actual GPU model, torch/CUDA versions, allow_tf32 (matmul, cudnn), peak GPU memory and minimum free memory. Under local_dev_v1, values below 100 MiB trigger only memory_tight and do not stop execution. OOM/CUDA errors stop the whole batch.
   - Create artifacts/batch_NA_v1/execution_revision.json exclusively. Bind the plan and seal SHA values and the source SHA values of the worker and its new dependencies. Demonstrate that all model/training/feature source SHA values in plan.runtime remain unchanged at execution. Do not modify the sealed plan or seal.
   - First run a CPU worker self-test (separate directory, excluded from formal results) on reentrancy_node fold0 G3R S4. Only for the self-test, set maximum_training_epochs to 1 (as in p4_acceptance.run_fit). Demonstrate bitwise-identical history, best/last parameter digests, and predictions for both paths. Then test that the formal invocation path contains no such override.
0b. Runtime optimization (remove only redundant validation and acceptance-only steps, preserving all training computations, random numbers, and results).
   - Carriers. NS-P5 preparation already wrote and deeply verified carriers for 32 (task, graph configuration, configuration) combinations, including anchors, per-row SHA values, provenance, and code SHA values. The formal worker reads this carrier matrix directly. Verify the NPZ file SHA, manifest SHA, graph fingerprint, and row order once each, then write the matrix into the graph copy’s token attribute. Do not repeat _anchor_gate, assemble, row-level SHA checks, or multiple deep copies/fingerprints in every fit. Before training, demonstrate once for each of the 32 combinations that the loaded carrier is bitwise identical to a fresh carrier.carry() result (construction only, no training).
   - Initial states. Check only the SHA and state digest of the step-zero file referenced by the plan. The tensor-by-tensor comparison against the 8H step-zero state was completed and sealed during preparation. Do not repeat it in every fit.
   - Exclude acceptance-only steps from the formal worker, including gradient audit hooks, step-zero CPU/GPU consistency forward passes, TF32 diagnostics, and extra intermediate evaluations. Retain all steps in the 8H protocol, including inner_val evaluation at each epoch (required for early stopping and best selection), best/last saving and reload consistency checks, outer_test scoring, and receipts.
   - Output only one progress line per epoch (time, epoch, loss, inner_val loss). Avoid extensive debugging output. Write prediction files once in the 8H format, without duplicate writes.
   - Execution order. Record the order in execution_revision without changing the plan or seal. Each fit has its own process and fixed seed, so order does not affect results. First run reentrancy_node × G3R × {S0o, S4, S2, S1o} (40 jobs) for the primary endpoint and Holm family, followed by the remaining tasks and G0. This prioritizes completion of the primary endpoint in case of later interruption.
   - Timing. Each fit receipt records stage durations (startup, carrier, construction, initialization, training, scoring, output). After the first 4 reentrancy_node fits, extrapolate total batch duration from observations and write it to progress.json.
0c. Background execution and interruption recovery (training is independent of the Codex session and network).
   - Launch. A controller process schedules all fits serially. Launch it with setsid nohup (or a tmux session), independently of the Codex session and terminal. The controller writes its pid, current job, completed count, and latest heartbeat time to artifacts/batch_NA_v1/controller_status.json by atomic replacement. Codex disconnection or exit must not affect training. After reconnection, read these files only to determine progress. Training does not access the network (precomputed embeddings, no model downloads or GitHub pushes).
   - Recovery. On restart, the controller performs read-only verification (verify) of existing successful receipts and resumes at the next incomplete job. Do not rerun successful fits.
   - For externally interrupted fits (process termination, machine sleep, or power loss, with no Python exception or OOM in the log), follow the 8H attempt_00k rule. If the user’s authorization explicitly permits “one restart of an externally interrupted fit from the sealed step-zero initial state as a new attempt,” the controller may do so automatically once. Otherwise, stop and await user approval. Numerical errors, OOM, and input or validation failures always halt execution without automatic retries.
   - Prevent sleep. The first 8H run was interrupted at 71/170 when Windows slept for approximately 80 minutes. Before training, check and document in the report that the laptop is connected to AC power, Windows power plan sleep and hibernation are set to “Never” during training (or an equivalent keep-awake tool is used), and a WSL terminal (e.g., a tmux session) remains open to prevent WSL from shutting down its virtual machine when no terminal is open. These settings are managed by the user. The controller only checks and issues reminders, without changing Windows settings.
1. Create artifacts/batch_NA_v1/authorization.json exclusively and record the user’s exact authorization. Bind the plan, seal, and execution_revision SHA values. Specify 240 jobs (original-name view, no reuse of anonymized 8H), execution location, and device family (under the approved plan, the local RTX3050 is the device family for this batch, with a separate batch for the server).
2. Establish the following before training.
   - Repeat the NS-P1 S0 equivalence check with the new plan (CPU, 2 epochs). As a regression check for S0o, verify bitwise identity of its initial state with 8H S0 and of its carrier with the original graph tokens.
   - Pilot. Complete 2 formal fits (reentrancy_node fold0 G3R S4 and reentrancy_contract fold0 G3R S4, the latter to verify full training memory requirements). Record elapsed time, GPU memory, and TF32 settings. Count the pilot results as formal artifacts and do not rerun them.
3. Run the remaining fits serially in plan order, each in a separate subprocess. On failure, stop and preserve the state. Retries require user approval under the 8H attempt_00k rule. During execution, record only progress without aggregating any F1 scores.
4. Upon completion, verify 240/240. Check that all receipts have identical device types and TF32 settings.
5. Reporting (node_sem/reporting.py, reusing wilson, scored, and stratified_score from benchmark_v2.reporting and experiment/stats.py).
   - Select S* solely from inner_val and seal selection.json before reading outer_test.
   - Main table. Report mean BF1 across folds for four tasks × configurations × profiles, a SolidiFI/non-SolidiFI stratification table, and a historical reference column for anonymized 8H S0 (no paired test).
   - Primary endpoint and Holm family (mean difference, 95% bootstrap interval, improvements/ties/declines, A12, raw Wilcoxon p-value and Holm-adjusted p-value).
   - Interaction term.
   - All required items in Section 4.12, including attention saturation diagnostics. For the best checkpoints of S0o, S1o, S2, S4 × G3R, perform one evaluation-mode forward pass each and calculate the proportion with maximum weight ≥0.99 for each first-layer relation head (same method as dfg_v2/attention_probe.py).
   - State on the first page that the entire batch ran on the local RTX3050 device family (TF32 enabled by default) and was analyzed according to the preregistration. Seal the server batch separately under the same preregistration and report it as a replication. Neither pool results nor selectively retain the better outcome. If conclusions disagree, report both.
   - Write artifacts/batch_NA_v1/reports/REPORT.md and report.json, plus scripts/node_sem/NS_P5A_REPORT.md. Then stop.
```

### 5.9 Prompt NS-P6 — Batch N-B

```text
# NS-P6 — N-B (S3 × G3R, S4g × G3R, S4-noG (G0, layers=0), S4m × G3R, four tasks, 120 fits in total)

Follow the same procedure as NS-P5 + NS-P5A. First plan and seal (create artifacts/batch_NB_v1/ exclusively), stop and await user authorization, then execute and report.

## 1. Plan
- Configurations. Use S3 (CODE+CTX, concat), S4g (CODE+CTX+STATIC, gated), and S4m (as S4 but with ctx_masked for CTX) on G3R. Use S4-noG on G0 with layers=0. Features come from ns_p3/CURRENT (NS-P3b2). Prepare and deeply verify carriers and initial states using the NS-P5 method. Explicitly state in the plan that S4m retains original names in CODE.
- Training configuration, folds, labels (L-audit), seed=1, and initialization rules must be identical to N-A. The device family must match N-A (local RTX3050, torch 1.8.1+cu111, TF32 enabled by default). Otherwise, reject comparison with N-A.
- Reuse the accepted N-A batch_na_worker and batch_na_controller (carrier fast path, no training configuration overrides, tmux/setsid background execution, heartbeat, recovery from verified receipts, at most one rerun following an external interruption subject to explicit user consent in the authorization). Bind execution through a revision record and leave all N-A files unchanged. Repeat the power checks before training.
- Order. Run reentrancy_node first (40 jobs), followed by the remaining tasks.
- Preregistered comparisons (all descriptive only, without Holm adjustment). S4−S3, S3−S2 (S2 from N-A), S4g−S4, S4−S4-noG (additionally report S4-noG versus the G0 configuration of S4), and S4−S4m.
- Post hoc descriptive analyses (r19, added on the basis of N-A results). Mark these explicitly in the plan as “post hoc, descriptive only, excluded from all significance judgments.” Include S3−S2, S4g−S2, S4m−S2, and the N-A comparisons S4−S1o and S2−S1o. For each comparison, stratify pooled TP/FP/FN and BF1 by SolidiFI/non-SolidiFI. For reentrancy and access control node tasks, also compare per-node probabilities for non-SolidiFI positives (32/20 cases), showing each node’s predictions across configurations.
- Also report S4g mean gate weights and distributions by node type (only rows with available modalities), and the relationship between S4g and S2 in terms of CODE gate weights (whether the gate assigns nearly all weight to CODE).
- When referencing N-A results, verify receipt SHA values in read-only mode.

## 2. Authorization and execution
Write authorization.template.json (execution_authorized=false), stop, and await the user. After authorization, follow the N-A procedure for execution, acceptance (verify all 120/120 receipts individually), and reporting. Write NS_P6_REPORT.md and update PROGRESS, HANDOVER, and training_changes (doc_check must pass). Stop upon completion without entering NS-P7.
```

### 5.9c Prompt NS-P6c — Record corrections and modality contribution diagnostics (evaluation only, no training)

```text
# NS-P6c — Correct the reason for missing N-A weights, specify retention rules, and conduct read-only diagnostics of CTX/STATIC contributions

Prerequisite. NS-P6 (a112d2bc). Do not train, update parameters, or modify N-A/N-B plans, seals, receipts, predictions, or reports. Write new results to artifacts/ns_p6c/ (exclusive creation). Use the GPU only for evaluation-mode forward passes after a nonblocking .training.lock check. CPU-only execution is also acceptable.

## 1. Record corrections
- The user clarified that they deliberately deleted the 480 N-A best.pt/last.pt files to save space. Append a correction to HANDOVER, PROGRESS, training_changes, and NS_P6_REPORT.md without changing prior text. State that intentional deletion by the user explains the missing files. N-A results remain intact in receipts, predictions, and metrics (all with SHA values). N-A attention diagnostics were completed and sealed before deletion. N-A models can no longer be reloaded. The server batch will retrain them.
- Leave batch_NB_v1/historical_weight_availability.json unchanged. Record the user’s exact statement and time separately in artifacts/ns_p6c/na_checkpoint_note.json.

## 2. Weight retention and Git size rules (add to the standing rules in HANDOVER)
- Retain N-B best.pt files until diagnostics in this prompt are complete. Afterward, the user may decide to delete them. Before deletion, generate a SHA index (path, size, sha256). Document any deletion in the report.
- Future Git commits must include only code, plans/seals, receipts, reports, and SHA indices. For large reproducible JSON files such as row-level carrier manifests and million-row indices, commit only their SHA values and generation commands. Do not rewrite existing history. Report the current .git size.

## 3. Diagnostics (use N-B S4g and S4, omitting analyses requiring unavailable N-A data)
Compute all statistics separately by (task, fold, model) before aggregation. Repeated appearances of the same node in different folds are not independent observations.

3.1 Effective contribution (S4g, G3R, 30 models)
- For each node type and modality m, calculate g_m · ‖P_m(x_m)‖ (gate weight × L2 norm of the projected vector) and its proportion of the sum of all three terms. Report these alongside results based on g_m alone. Explain that gate weight and contribution are distinct quantities.

3.2 Inference-time removal (S4g and S4, G3R, 30 models each)
- Use four inputs, namely full input, CTX removed, STATIC removed, and both removed (CODE only). “Remove” means set the modality’s presence bit to 0, consistent with training-time modality dropout. Do not leave the modality marked present after replacing it with a zero vector.
- For each condition, report outer_test BF1, number of nodes/contracts with changed discrete predictions, and mean absolute change in probability. Report separately changes among the 32 reentrancy and 20 access control non-SolidiFI positive nodes and among non-SolidiFI false positives.
- Interpretation rule (record in the report in advance). If removing CTX and STATIC leaves predictions virtually unchanged (changes for < 0.1% of nodes and no changes among non-SolidiFI positives), conclude that the model does not use these inputs functionally.

3.3 Redundancy probes (no model required)
- For each STATIC bit (include only bits with a proportion of 1 values between 1%–99% for the task), fit L2-regularized logistic regression on CODE vectors in inner_train of each outer fold (select the regularization parameter from {0.01,0.1,1,10} on inner_val). Report AUC and balanced accuracy on outer_test. Repeat using CTX vectors.
- Summarize the count and proportion of bits with AUC ≥ 0.95 by the groups in Section 4.6 (A–N). This assesses whether CODE/CTX already contain the information in STATIC.

3.4 Non-SolidiFI signal probe (no model required)
- Using only non-SolidiFI nodes in the reentrancy and access control node tasks, retain the same outer folds and compare three logistic regression inputs, CODE, STATIC, and CODE+STATIC. Report outer_test AUC and BF1 (threshold selected on inner_val) and per-fold differences for CODE+STATIC relative to CODE. The sample is very small, so the analysis is descriptive only.

## 4. Reporting and acceptance
- Write artifacts/ns_p6c/REPORT.md and report.json, plus scripts/node_sem/NS_P6C_REPORT.md. The opening paragraph must directly address whether the gating mechanism operates (3.1), whether the model functionally uses CTX/STATIC (3.2), whether STATIC is redundant with CODE (3.3), and whether STATIC provides additional signal on non-SolidiFI examples (3.4).
- Before loading each model, verify the best.pt SHA and state digest. Parameter digests must be unchanged across the forward pass. Use evaluation mode and never write to N-B files.
- Add tests showing that setting a presence bit to 0 matches modality dropout behavior, contribution calculations on constructed data agree with hand calculations, and probe fitting and selection use only inner_train/inner_val of the corresponding outer fold.
- Require all NodeSem tests to pass. Append to PROGRESS, HANDOVER, and training_changes (doc_check --expect-cjk must pass). Commit locally. Stop upon completion without entering NS-P7.
```

### 5.9c2 Prompt NS-P6c2 — Recompute redundancy probes on applicable nodes (CPU, evaluation only)

```text
# NS-P6c2 — Correct the STATIC redundancy probe population and add sensitivity analysis for the non-SolidiFI signal probe

Prerequisite. NS-P6c (684b8c39). Preserve ns_p6c artifacts in read-only mode. Write results to artifacts/ns_p6c2/ (exclusive creation). Use only CPU, load no HGT models, and perform no training. Reuse p6c_core.logistic_probe and split_indices with the same folds, C grid, and seed. Do not change them.

## Background (review conclusions to record in PROGRESS)
1. The redundancy probe in p6c_probes.run was fitted on “all rows where both CODE and STATIC are present,” and the proportion of 1 values was calculated over all rows. However, most fields in behavior_schema.json apply only to specific node kinds (A–D and F–H to statement/condition, K to state_decl, L to function/modifier, M to contract, I to statement/condition/function/modifier). On inapplicable rows, the fields are invariably 0. Consequently, much of the AUC for these bits reflects whether CODE can recognize node kinds (e.g., distinguish state declarations from statements), obscuring whether CODE contains the semantic fact itself. This omission arose because I did not specify the population in NS-P6c.
2. CTX text itself is generated from the same facts (fields such as STATE_R/W, CALL, and GUARD). High CTX→STATIC AUC follows from construction and supports only an assessment of CTX encoding fidelity. It cannot establish redundancy.
3. In NS-P6c paragraph 1, S4 belongs to N-A (models deleted). Evaluating only S4g was correct. My wording in NS-P6c was erroneous.

## 1. Redundancy probes (applicable nodes)
- For each STATIC bit, define the population as rows whose node kind is in the field’s schema.applicable and for which both CODE and STATIC are present. Calculate the proportion of 1 values within this population and retain only bits in [1%,99%].
- Keep all other settings identical to NS-P6c (fit and standardize on inner_train, select C on inner_val, score on outer_test, mark single-class folds as non-estimable without borrowing from the test set).
- Use only CODE for the primary analysis. Report CTX separately under “encoding fidelity” and include the table header note “CTX is generated from facts. This analysis does not establish redundancy.”
- Additional control. On the same population, calculate probe AUC using “one-hot node kind + syntax kind (syntax field)” as input. Report the AUC difference for CODE relative to this control to assess whether CODE carries information beyond node and syntax kinds.
- Report by A–N parent group and atomic group the number of eligible bits, number of estimable bits, count and proportion with AUC≥0.95, and median of fold-mean AUC values. Present these alongside the NS-P6c all-row results and identify the differences.

## 2. Sensitivity analysis for the non-SolidiFI signal probe
- First report node kind distributions for the 32 reentrancy and 20 access control non-SolidiFI positive nodes.
- Supplement the original analysis with a version restricted to statement/condition nodes, keeping all other settings unchanged. Compare AUC and BF1 for CODE, STATIC, and CODE+STATIC. Again, report descriptively only and list estimable folds separately.

## 3. Acceptance
- Test that population filtering matches schema.applicable, the proportion of 1 values is calculated within the population, control input columns derive solely from node kind and syntax fields, and all fitting uses only the outer fold’s inner_train/inner_val.
- Write artifacts/ns_p6c2/REPORT.md, report.json, and scripts/node_sem/NS_P6C2_REPORT.md. Directly state in the opening paragraph the proportion of STATIC bits linearly predictable from CODE after restriction to applicable nodes, which groups CODE clearly cannot predict, and whether the STATIC signal on non-SolidiFI examples persists when restricted to statement nodes.
- Require all NodeSem tests to pass. Append to PROGRESS, HANDOVER, and training_changes (doc_check --expect-cjk must pass). Commit only code, reports, compact summaries, and SHA indices to Git. Stop after committing without entering NS-P7.
```

### 5.10 Prompt NS-P7 — M3b LLM behavioral descriptions (local pilot → full run), no training

```text
# NS-P7 — LLM behavioral description pipeline, teacher vectors, and read-only diagnostics

Prerequisite. NS-P6c2 review passed (PROMPTS r22/r23). Follow Section 4.7. Use CURRENT (accepted_attempt4) for facts, the text_v1 original-name view for text and row identities, and ns_p3/CURRENT for STATIC/CTX/CODE. This prompt trains neither HGT nor the student (student and N-C belong to NS-P8). Create all outputs exclusively in artifacts/llm_v1/. On failure, preserve the state without automatic retries, except for the single JSON retry specified in Part 3.

## 0. User preparation and asset registration
- The user supplies a 3B-class instruction-tuned code model in a GGUF Q4 file (recommended Qwen2.5-Coder-3B-Instruct Q4_K_M) and a CUDA build of llama-cpp-python or llama-server available in the nodesem environment. Provide the paths to Codex. Do not independently download models from the network.
- Codex registers the following through offline/asset_registry.py: GGUF file SHA, size, license text location, llama.cpp/llama-cpp-python version, build options (CUDA support), and runtime arguments (n_ctx 4096, n_gpu_layers, temperature 0, top_k 1, seed 0, batch size). Reuse bge-small-en-v1.5 registered in NS-P2 (commit 5c38ec7c…) after verifying the SHA.
- Hold .training.lock whenever using the GPU (mutually exclusive with HGT training). Do not share the 4 GiB of GPU memory with concurrent training.

## 1. Prompt inputs (mando environment, llm_inputs.py)
- Units comprise individual functions, constructors, modifiers, and fallback/receive functions (as determined by facts.node_kind and the AST). Take the union of source files across the four tasks (approximately 254 files and 6900 function units, including approximately 3000 non-SolidiFI units, subject to actual counts). Generate the prompt for each unit only once and record references by task.
- Source code. Use original-name source code (verify source SHA). Under Section 4.7, replace comment byte ranges with equal-length whitespace and reparse to confirm ERROR=0 and MISSING=0. Remove whitespace-only lines when rendering prompts. Map line numbers using the source after replacement.
- Renaming. Rename all nonreserved identifiers in the function and the contract’s state variable declarations (variables, parameters, function names, event names, contract names, user-defined type names, modifier names) to a1, a2, … in order of first appearance. Use a common numbering table for state variables and functions of the same contract and the reserved set from NS-P2. Leave string and numeric literals unchanged.
- Prefix each line with a function-relative line number "L<k>| ". Lines requiring descriptions correspond to HCG nodes in the function other than end_if, end_loop, and the function definition itself. Reuse NS-P3b ctx_alignment to obtain node AST start positions and convert them to relative line numbers. The function node itself corresponds to function_intent.
- Save prompt_map with the prompt, containing {relative line number: [row_key…]} and {a_k: original name}. Original names must appear only in prompt_map and never in the prompt.
- Split functions longer than 120 lines into 60-line segments. Include the signature with each segment and record segmentation.
- cache_key = sha256(template version + model asset SHA + runtime parameters + full prompt text). Deduplicate by cache_key because many SolidiFI template functions repeat. Record the deduplication rate.
- Output llm_v1/inputs/units.jsonl (one row per unique prompt), llm_v1/inputs/<task_id>_rows.jsonl (row_key → cache_key, relative line number), and a manifest (function count, deduplication count, distributions of line and token counts, segment count).
- Tests
  - Renaming is bijective. Restoration through prompt_map reproduces the original function with comments removed, character for character.
  - A full-text scan of prompts must allow only reserved names and a_k identifiers. Exclude filenames and absolute line numbers. Require 0 occurrences of SolidiFI marker substrings (re_ent, txorigin, intou, tmstmp, TOD, unchk, bug_).
  - Name independence. Any bijective identifier renaming of the Oracle fixture yields character-for-character identical prompts.
  - The line-to-node mapping agrees with the AST. Each row_key requiring a description appears under exactly one relative line number.
  - Producer perturbation test (Section 4.2). Invoke llm_inputs directly and verify character-for-character identical prompts.

## 2. Prompt templates (module constants)
Original describe_v1 text (store verbatim as a module constant)
SYSTEM:
You describe what Solidity code does. You never assess security.
Rules:
1. Describe behavior only: what each statement reads, writes, computes, calls or checks, and its role in the function.
2. Do not judge safety. Never use these words or their variants: vulnerability, vulnerable, reentrancy, reentrant, exploit, attack, attacker, unsafe, insecure, risk, risky, bug, flaw, overflow, underflow, malicious, dangerous, safe, secure.
3. Identifiers have been renamed (a1, a2, ...). Do not guess their original names.
4. If unsure, write "unknown".
5. Output JSON only, matching the schema exactly.
USER:
Contract state variables:
{state_vars}
Function:
{function_with_lines}
Describe the statements at these lines: {line_list}
Schema: {"function_intent": "<= 25 words", "statements": [{"line": int, "role": one of [input_validation, access_check, state_read, state_update, value_transfer, external_call, computation, event_emit, control, other], "summary": "<= 20 words", "reads": [str], "writes": [str], "external": bool}]}
- judge_v1 (only for the S7 control). Replace item 2 of Rules with "2. You may add a short security_note (<= 20 words) describing possible weaknesses." Add "security_note": "<= 20 words" to each statements entry in the schema. Retain all other describe_v1 content. Do not apply blacklist filtering.
- Record the SHA of the template text in the manifest. Any template modification requires a version change and renewed registration.

## 3. Generation (nodesem environment, offline/llm_describe.py)
- Constrain output with llama.cpp JSON schema grammar, temperature 0, top_k 1, and seed 0. Write one raw response file per cache_key (input, output, duration, input/output token counts, cache hit status, and CPU/GPU backend mode).
- On a parsing failure, retry 1 time (append "Return valid JSON only." to the user message). If parsing still fails, record parse_failed without further retries.
- Follow the N-A background procedure with a tmux/setsid controller, heartbeat file, and resumption from completed cache_key entries. Perform power checks before training. Network disconnection must not affect execution.
- CPU and GPU outputs are not guaranteed to be bitwise identical. The pilot may use CPU (n_gpu_layers=0). For the full formal run, fix one mode, record it in the manifest, and do not mix modes.

## 4. Pilot and preregistered acceptance criteria (stop and await user confirmation)
- Sampling. With a fixed seed, draw 50 unique function units stratified by (task × SolidiFI/non-SolidiFI), including at least 25 non-SolidiFI units. Among functions containing the 32 reentrancy and 20 access control non-SolidiFI positive nodes, include at least 10 functions. Use only filename prefixes and identities of functions containing positive nodes for sampling. Do not place labels in the prompts.
- In pilot_report.json, report duration and token count per unit, parsing success rate, blacklist hit rate, faithfulness distribution (Section 4.7 formula), agreement of role with facts (role=external_call with external calls, role=state_update with state writes, and role=access_check with sender guards), 3 complete examples including prompt and output, and local duration estimates for full describe_v1 and judge_v1 runs extrapolated from measured throughput.
- Acceptance criteria (record in the manifest without subsequent changes). After retries, parsing success must be ≥ 95%. Median node-level faithfulness must be ≥ 0.7 and ≥ 80% of nodes must score ≥ 0.5. The describe_v1 blacklist hit rate must be ≤ 5%. Agreement between role and facts must be ≥ 80% for both external calls and state writes.
- If any criterion is unmet, stop and report, listing options (larger model, template adjustment, server-only execution). Do not independently modify templates or thresholds and rerun.
- Even if all criteria are met, stop and await user confirmation of the full run and estimated duration (a rough estimate ranges from a dozen to several dozen hours locally, subject to pilot measurements).

## 5. Full run (after user confirmation)
- Run describe_v1 first, then judge_v1. Deduplicate by cache_key and write progress and estimated remaining time to the heartbeat file.
- After completion, verify that every row_key requiring a description has either a result or an explicit failure reason (parse_failed, missing, segment_error).

## 6. Postprocessing (mando environment, llm_post.py)
- The line value must occur in the supplied list. Take the first entry for a repeated line. Replace any role outside the vocabulary with other.
- Apply blacklist filtering to describe_v1 summary and intent (clear and flag matches).
- Evaluate faithfulness under Section 4.7 by comparison with StatementFacts from accepted_attempt4 (restore names via prompt_map).
- A valid node requires successful parsing, a valid line number, faithfulness ≥ 0.5, and a nonempty summary.
- Output teacher_text.jsonl (row_key, role, summary, intent, faithfulness, flags) and stats.json (function count, deduplicated invocation count, token count, duration, parse_failed/missing/blacklist/unfaithful rates, faithfulness quantiles, and role distribution, all stratified by SolidiFI/non-SolidiFI).

## 7. Teacher vectors (nodesem environment, offline/teacher_encode.py)
- Encode the text "role: {role}. {summary}. function: {intent}" using bge-small-en-v1.5, normalize_embeddings=True, and 384 dimensions. For function nodes use "function: {intent}".
- The row set and order must equal the complete text_v1 F3 set. For invalid rows or those requiring no description (env, contract, state_decl, end nodes, failed rows), write zero vectors with presence bit 0.
- Output teacher.npz (describe_v1) and teacher_judge.npz (judge_v1, marked control_judgement in the manifest). The manifest must conform to nodesem-modality-v1 and be readable by carrier._load. Two encoding passes must be bitwise identical.
- Register only the TEACHER and TEACHER_JUDGE modalities in FeatureSpec (including dimensions and presence bits). Do not register training configurations (S5–S8 belong to NS-P8).

## 8. Read-only diagnostics (CPU, no HGT training, reuse NS-P6c2 probes, folds, C grid, and seed)
- 8.1 Redundancy. On valid nodes, predict teacher vectors by linear regression (ridge regression, regularization selected on inner_val) separately with CODE, CTX, STATIC, and CTX+STATIC. Report mean cosine similarity on outer_test. Explain that the NS-P8 student receives only CTX+STATIC. If CTX+STATIC already reconstructs teacher vectors with high fidelity, the student cannot add information beyond CTX/STATIC.
- 8.2 Signal. On non-SolidiFI statement/condition nodes only, follow NS-P6c2 Section 2 to compare AUC and BF1 for CODE, STATIC, TEACHER, and STATIC+TEACHER. Report descriptively only, listing estimable folds separately.
- 8.3 Leakage from judge. Compare TEACHER and TEACHER_JUDGE under the same settings and report changes in judge relative to describe to assess the relevance of S7.
- Directly address in the opening paragraph whether CTX+STATIC can reconstruct teacher vectors and whether teacher vectors provide signal beyond STATIC on non-SolidiFI nodes.

## 9. Tests (FakeBackend, no real model invocations)
Test parsing with one retry, line number validation, role normalization, blacklist clearing and counts, three faithfulness cases (complete agreement=1, partial agreement, complete disagreement<0.5), no backend invocation on cache hits, segmentation and signatures, zero vectors and presence bits, manifest readability by the carrier, and diagnostic splits using only inner_train/inner_val from the corresponding outer fold.

## 10. Acceptance
Stop after submitting the pilot report. Run the full set after user confirmation. Require all tests to pass. Append to PROGRESS, HANDOVER, and training_changes (doc_check --expect-cjk must pass). Commit only code, templates, plans, reports, compact summaries, and SHA indices to Git. Keep raw responses, vectors, and caches in WSL. Commit NS-P7. Stop upon completion without entering NS-P8.

## [Proposed, not implemented] (Claude’s recommendations, excluded from this prompt, requiring individual user decisions)
1. [Proposed, not implemented] STATIC scaling. Add LayerNorm or a learnable scale before STATIC projection. In NS-P6c, the STATIC projection norm was approximately 1/8–1/19 of the CODE norm, and removing STATIC changed only 3–10 predictions. This affects S4 and all subsequent configurations and requires a new batch.
2. [Proposed, not implemented] Small STATIC batch. Run S2+STATIC (including scaling from item 1) × G3R × 30 folds (approximately 1.5–2 hours) before NS-P8 to assess whether HGT can use the STATIC signal on non-SolidiFI examples.
3. [Proposed, not implemented] Non-SolidiFI co-primary endpoint. In the N-C preregistration (NS-P8), designate the non-SolidiFI stratum (32 reentrancy positive nodes) as a co-primary endpoint alongside overall BF1, going beyond descriptive reporting.
4. [Proposed, not implemented] Baseline for S5. In N-A/N-B, S4 did not outperform S2. Also register S2+s_sem in N-C (alongside S5 = S4+s_sem) to avoid adding student vectors only to a weaker baseline.
5. [Proposed, not implemented] Assess the upper bound before distillation. In NS-P8, first run S6 (direct teacher vectors) on reentrancy nodes with G3R over 10 folds. If S6 does not outperform its base configuration, omit training of the student and S5/S8.
6. [Proposed, not implemented] Anonymized view. With user consent, combine anonymized CODE (encoded in NS-P2) + STATIC/TEACHER (view-independent) + 8H S0 as an anonymized-view control to assess the effect of semantic features after removing naming shortcuts. This requires a change to EXPERIMENT_POLICY.
7. [Proposed, not implemented] Multiple seeds. Use at least 3 seeds in the server batch to resolve small differences near the ceiling.
8. [Proposed, not implemented] Larger LLM. If the local 3B model fails the Part 4 criteria or 8.2 shows no signal, reevaluate with a 7B-class or larger code model in the server batch instead of repeatedly tuning the template locally.
```

### 5.10b Prompt NS-P7b — Second pilot after metric and template corrections (no full run or training)

```text
# NS-P7b — describe_v2 / judge_v2, corrected faithfulness and role agreement metrics, and a second 50-function pilot

Prerequisite. NS-P7 (fff7141a). Retain all llm_v1 artifacts in read-only mode. Preserve the first pilot’s “failed” conclusion without rewriting it. Write new results to artifacts/llm_v2/ (exclusive creation). Reuse the llm_v1 model, backend, asset seal, GPU lock, power checks, and background execution method. Do not generate the full set, encode teacher vectors, or train.

## Background (review conclusions to record in PROGRESS)
In the first pilot, 100% of JSON responses were parseable and the blacklist hit rate was 1.6%. However, median faithfulness was 0.667, the proportion scoring ≥0.5 was 65%, external_call precision was 75% (recall 35%), and state_update precision was 72%. Some discrepancies were actual model errors (labeling the local computation `uint256 c = a / b` as state_update and assigning the buggy_50 summary to the wrong line). Others arose from defects in my plan.
1. Faithfulness evaluation reduced member access a.b to the root variable but did not handle indexed access. The model wrote `a3[a2]` (i.e., balances[msg.sender]), whereas the sealed facts recorded the root variable balances. Jaccard scoring treated them as mismatched. This form is the most common in state writes. A median of exactly 2/3 is also consistent with one component being systematically 0.
2. The role vocabulary overlaps between value_transfer and external_call (transfer/send/call.value fall into both). The threshold recognizes only role==external_call. The existing external Boolean field in the schema was not used for the threshold.
3. The template did not specify whether reads/writes should list root variables or full paths, or which role applies to local assignments.
4. Without the contract name in the prompt, the model cannot identify an “old-style constructor whose function name differs from the contract name” (e.g., DynamicPyramid in rubixi.sol), a typical class of access control problems.
5. judge_v1 states “You never assess security” while permitting security_note. The teacher text formula also omits security_note, rendering S7 meaningless as currently defined.
6. Codex identified that the access_check diagnostic incorrectly used guards (conditions guarding the statement) instead of self_condition (the statement’s own condition).
Recomputing corrected metrics on the same sample serves only as a post hoc diagnostic and cannot establish acceptance. Only the second pilot determines acceptance, using a new sample and metrics and templates sealed in advance. Threshold values remain unchanged and must not be lowered.

## 1. Metric corrections (new module llm_post_v2.py, leaving llm_post.py unchanged)
- Path normalization. Reduce variable expressions on both sides to root identifiers by removing [ … ] subscripts and .member accesses. Retain environment keys intact (msg.sender, msg.value, msg.data, msg.sig, tx.origin, tx.gasprice, block.*, now, this.balance, address(this).balance). Count identifiers and environment keys inside subscript expressions as reads (for example, for balances[msg.sender] = 0, reads includes msg.sender and writes contains balances). Apply the same treatment to facts (dfg uses/defs, state reads/writes, env keys).
- Keep the faithfulness formula unchanged (mean of Jaccard scores for reads and writes and agreement on external). Handle unknown as in llm_v1 (null, presence bit 0, included in the denominator for ≥0.5).
- Role agreement
  - External calls. The primary metric now compares the external Boolean with external calls in facts (precision, recall, unknown facts reported separately). Also report a secondary metric that treats both values of role ∈ {external_call, value_transfer} as assertions of an external call.
  - state_update. Measure precision/recall against state writes in facts.
  - access_check (diagnostic only, excluded from acceptance). Compare against sender equality checks in the statement’s self_condition (including disjunctions), excluding guards.
- Thresholds (identical values to llm_v1, recorded and sealed in the plan in advance). Parsing ≥95%, median faithfulness among verifiable nodes ≥0.7, proportion of all target nodes scoring ≥0.5 at least 80%, describe blacklist rate ≤5%, and both external call precision (external Boolean) and state_update precision ≥80%. Also report recall.
- Tests. Include positive and negative cases for subscript and member path normalization (balances[msg.sender] agrees with balances, msg.sender differs from msg.value, and a.b.c reduces to a), the two metrics for the external Boolean and role, and a counterexample for access_check using self_condition (construct a guarded statement that performs no check itself).

## 2. Templates describe_v2 and judge_v2 (new versions, llm_v1 templates unchanged)
- Add a contract header line “contract <aK>” to the prompt, sharing the numbering table for functions and state variables. This enables the model to determine whether a function name matches the contract name.
- For describe_v2, add the following to the v1 Rules (store verbatim as a module constant and register the SHA).
  6. reads and writes list root identifiers only (for x[i] or x.f write x), plus environment values such as msg.sender or block.timestamp exactly as written. Identifiers used inside an index count as reads.
  7. state_update means the statement writes one of the listed contract state variables. Assigning a local variable is computation.
  8. A statement that sends ether (transfer, send, call with value) has role value_transfer and external true. A call to another contract has role external_call and external true. Calls to functions of the same contract are not external.
  9. Return exactly one entry for every listed line, in the given order; do not describe lines that are not listed.
- judge_v2: Change the first sentence of SYSTEM to “You describe what Solidity code does and may note possible weaknesses.” Remove the prohibited words from rule 2. Add security_note (≤20 words) to the schema. Use the teacher judge text "role: {role}. {summary}. note: {security_note}. function: {intent}". Register only. Do not run it in this Prompt.
- Tests: Register the SHA digests of both templates. Use the same numbering for contract headers and function names in the prompt. Rerun all llm_v1 input tests on v2, including name invariance, absence of original names, and absence of SolidiFI markers.

## 3. Post hoc diagnostics: Rescore the first pilot with the corrected measures (diagnostic use only)
Recompute all metrics for the 50 responses cached by llm_v1 (describe_v1) using the measures in Section 1. Present them alongside the original metrics and break down changes by cause (subscript normalization, external Boolean, role consolidation, access_check provenance). State in the first line of the report that this is a post hoc recomputation and does not constitute a pass.

## 4. Second pilot (describe_v2)
- Sampling: Set seed=2 and follow the same rules as llm_v1 (stratify by the four tasks, include ≥25 non-SolidiFI samples with at least 10 functions containing non-SolidiFI positives). Exclude overlap with the 50 functions from the first pilot by source function SHA. If too few positive functions are available, allow overlap with the first pilot but list and report these functions separately.
- Use the llm_v1 procedures for execution, caching, heartbeats, one JSON retry, postprocessing, and reporting. Also include all metrics from Section 1, stratification by SolidiFI/non-SolidiFI, 5 complete examples (including at least 2 non-SolidiFI positive functions), and an itemized comparison with the first pilot.
- Stop and await the user’s decision regardless of the outcome. If the pilot passes, include an extrapolation of the full describe_v2 runtime (approximately 4,485 unique prompts). If it fails, list the unmet criteria and typical errors. Recommend switching to a larger model on the server and discontinue local template adjustments.

## 5. Acceptance
All tests pass. The llm_v1 artifacts and findings remain unchanged. Append to PROGRESS, HANDOVER, and training_changes (doc_check --expect-cjk passes). Commit only code, templates, plans, reports, compact results, and the SHA index to Git. Commit NS-P7b. Do not proceed to the full run or NS-P8.
```

### 5.10c Prompt NS-P7c: Full describe_v2 run, teacher vectors without role, and required diagnostics (user decision, 3B model)

```text
# NS-P7c: Full local LLM description generation (describe_v2), teacher vectors, and two read-only diagnostics

Basis: The user’s decision of 2026-11-08 (PROMPTS r26). The finding that the second pilot failed remains unchanged. The user explicitly accepted the quality of the current 3B model and requested a full run. The first page of the report must state that both pilots failed (see Sections 5R and 5S for the reasons) and that the full run was the user’s informed decision.
Retain the llm_v2 model, backend, asset seal, describe_v2 template (unchanged, including the known inaccuracy concerning this.f() in rule 8), measures, GPU lock, power checks, and background execution procedure. Write new results to artifacts/llm_v3/ (exclusive creation). Do not run judge_v2 or train any model.

## 1. Generation units and execution
- Units: The 4,485 unique prompts from llm_v2. For units with neither a function body nor any statement targets (interface or abstract function declarations), skip model invocation and record skipped_no_body (in the second pilot, outputs for such units reached the 2048-token limit twice). For units with a function body but no statement targets, generate function_intent as usual.
- Retain the parameters (temperature 0, top_k 1, seed 0, n_ctx 4096, max_tokens 2048, JSON schema constraints, one format retry).
- Use a background controller (setsid/tmux) with a 15-second heartbeat and resume from completed work by cache_key. Write progress and estimated remaining time to the heartbeat file. Stop and report only on OOM, a CUDA error, or an overall parsing failure rate exceeding 5%. Do not switch models automatically or change the template.
- Complete units associated with reentrancy_node first, then the remaining units (ordering does not affect results and prioritizes completion of the primary task in case of interruption).

## 2. Postprocessing and teacher validity
- Align and score using llm_post_v2.
- Rule for teacher “presence” (r26, differs from Section 4.7 for the reason below). Require successful parsing, a valid line number, a nonempty summary, no blacklist match, and exclusion from the category “verified with faithfulness < 0.5”. Treat nodes whose static reference is unknown (faithfulness is null) as present and mark them unverified.
  Rationale: In the second pilot, 23% of nodes lacked a static reference because of insufficient DFG coverage, rather than erroneous descriptions. Among verifiable nodes, 92.1% scored ≥0.5. Excluding nodes lacking a reference would make the absence of teacher vectors systematically associated with node structure.
- For comparison, also report the count of present nodes under the earlier rule (verification required and score ≥0.5). Do not generate a second set of vectors.
- Quality statistics (report only, no stopping criteria): parsing success rate, blacklist match rate, distribution of faithfulness among verifiable nodes, proportion unverified, and role precision/recall (external Boolean, state_update), all stratified by SolidiFI/non-SolidiFI.

## 3. Teacher vectors (nodesem, offline/teacher_encode.py)
- Teacher text (r26, applicable only to the current 3B model. Reassess whether to restore role before changing models in the future).
  - Statement/condition nodes: "{summary}. function: {intent}".
  - Function nodes: "function: {intent}".
- Use bge-small-en-v1.5 (registered in NS-P2, verify SHA), normalize_embeddings=True, and 384 dimensions. Row set and order = the complete F3 set from text_v1. Write zero vectors and set the presence bit to 0 for absent rows. Require bitwise identical results from two encoding passes.
- Output artifacts/llm_v3/teacher/teacher.npz and a manifest (nodesem-modality-v1, readable by carrier._load). Register the TEACHER modality in FeatureSpec (384 dimensions + presence bit), without registering a training configuration.

## 4. Two required read-only diagnostics (CPU, retain the folds, C/regularization grid, and seed from NS-P6c2)
- 4.1 Reconstructability. For nodes with a teacher present, predict teacher vectors from CTX+STATIC using ridge regression (fit on inner_train, select regularization on inner_val, score on outer_test). Report mean cosine similarity on outer_test. The control is the mean cosine similarity to “the mean teacher vector for the same node kind”. Purpose: The NS-P8b student takes only CTX+STATIC as input. If ridge regression already achieves nearly complete reconstruction, the student will supply no new information.
- 4.2 Non-SolidiFI signal. On non-SolidiFI statement/condition nodes only, compare STATIC with STATIC+TEACHER on AUC and BF1 (per fold and mean, list estimable folds separately, descriptive only).
- Present the numerical results of both diagnostics directly in the opening paragraph of the report.

## 5. Tests and acceptance
- Test skipped_no_body classification (generate normally when a body is present without targets), the four cases under the new presence rule (verified and ≥0.5, verified and <0.5, unverified, blacklisted), absence of role from teacher text, zero vectors and presence bits, manifest readability by carrier, and restriction of diagnostic fitting to inner_train/inner_val.
- All tests pass. Leave llm_v1/llm_v2 artifacts unchanged. Append to PROGRESS, HANDOVER, and training_changes (doc_check --expect-cjk passes). Commit only code, plans, reports, compact statistics, and the SHA index to Git (retain raw responses, caches, and vectors in WSL). Stop after committing. Do not proceed to NS-P8a.
```

### 5.11 Prompt NS-P8a: Batch N-C1 (S6 = S4 + teacher vectors, assess the upper bound first)

```text
# NS-P8a: N-C1 planning, sealing, execution after authorization, and reporting (S6 × G3R × 30 folds)

Prerequisite: NS-P7c passed review. S6 = S4 + TEACHER (concat, with the same fusion method, initialization rules, and training configuration as S4). Use G3R only. The 4 tasks comprise 30 fits (contracts: 5 folds × 2, nodes: 10 folds × 2). Reference the S4 results from N-A (read-only, verify by receipt SHA). Create the new directory artifacts/batch_NC1_v1/ exclusively.

## 1. Preparation and planning
- Carrier: S4 inputs + TEACHER (384 dimensions + presence bit, artifacts/llm_v3/teacher/<task>/teacher.npz). Prepare and perform deep verification as in NS-P5. Initialization: Parameters shared with S4 must be bitwise identical to the step-zero initial values of S4 in N-A. If the N-A initial files remain local, compare tensor by tensor directly. If deleted, use node_sem.init to reconstruct the S4 initial values deterministically under the N-A plan’s seed rules. First demonstrate that the reconstructed state digest matches the digest sealed in the N-A plan/receipts, then compare with the shared parameters of S6. If neither approach is possible, stop and report.
- The device family must match N-A (local RTX3050, torch 1.8.1+cu111, TF32 enabled by default). Otherwise reject comparison with N-A. Retain batch_na_worker/controller for execution (carrier fast path, no training configuration overrides, background execution, heartbeats, recovery from verified receipts). Check power status.
- Order: reentrancy_node → access_control_node → access_control_contract → reentrancy_contract (the last task had only 44 MiB of minimum free memory in N-A, and the extra 385 input dimensions in S6 may cause an OOM). On OOM, stop that task and report. Summarize completed tasks as usual. Move the S4/S6 comparison for reentrancy_contract to the server batch. Do not rerun only one side locally.
- Preregister the following in the plan without subsequent modification.
  - Primary comparison: reentrancy_node, G3R, S6 − S4, L-audit best outer-test BF1, paired across 10 folds, two-sided Wilcoxon test (the only inferential test in this batch).
  - Required descriptive analyses: mean fold difference S6 − S4 for each of the four tasks, pooled TP/FP/FN and BF1 stratified by SolidiFI/non-SolidiFI for each task, and node-by-node probability comparisons (S4 and S6) for the 32 non-SolidiFI positive reentrancy nodes and 20 non-SolidiFI positive access control nodes.
  - Continuation rule (determines whether to run NS-P8b and is not a conclusive test). Continue if either condition holds: (a) the mean fold difference S6 − S4 for reentrancy_node is > 0, or (b) for non-SolidiFI reentrancy_node, pooled BF1 is higher for S6 than for S4. If neither holds, end the local LLM stage (even the teacher as an upper bound provided no benefit, so a student designed to learn from CTX+STATIC alone cannot perform better). Do not run NS-P8b.
- Write the authorization template (execution_authorized=false), stop, and await the user.

## 2. Execution and reporting (after user authorization)
Follow NS-P5A for execution, individual verification of the 30 receipts, and aggregation. State on the first page that this batch is a pilot using the local 3B model and present the continuation decision directly. Write NS_P8A_REPORT.md, update PROGRESS, HANDOVER, and training_changes, then stop after committing.

## Tests
Test detection of plan/seal tampering, SHA verification of S4 references, rejection of aggregation when the device family or TF32 settings differ from N-A, and use of only the two preregistered figures in the continuation decision.
```

### 5.11b Prompt NS-P8b: Student distillation and batch N-C2 (execute only if NS-P8a indicates continuation)

```text
# NS-P8b: One student per fold, S5 = S4 + student vectors, run S8 (permutation control) only if S5 improves performance

Prerequisite: The NS-P8a report indicates “continue” (2026-11-09: condition b met, condition a unmet). Create artifacts/batch_NC2_v1/ exclusively. Reuse the independently implemented adapter, worker, controller, and paired initialization procedure accepted for N-C1. Parameters shared with S4 must match the step-zero initial values of S4 in N-A bitwise (if files are missing, reconstruct as in nc1_init and verify the sealed digest). Only new parameters of the STUDENT modality use semantic seed initialization. Generate carriers for S5 and S8 by fold and reference them separately in each job.

## 1. Student (mando CPU, student.py, Section 4.8, r26 loss)
- Train one student per (task, outer fold). Concatenate feature-wise standardized e_ctx (means and variances estimated only on training nodes) with b_static → Linear(→512) → GELU → Dropout 0.1 → Linear(512→384). Use only 1 − cos(s_sem, t) as the loss (no role head for the 3B model).
- Training nodes: nodes with a teacher present in the fold’s inner_train files. Early stopping: nodes with a teacher present in inner_val files (patience 5, maximum 30 epochs, AdamW lr 1e-3, wd 1e-4, batch 1024, seed derived from parameter_seed).
- Leakage prevention assertions (mandatory before export). Training and early stopping nodes must exclude outer_test files and be disjoint. Student code must not read labels (allowlist and perturbation tests).
- Export s_sem for all nodes in the task (including auxiliary nodes) and a manifest (training node count, early stopping epoch, inner_val cosine similarity, mean student–teacher cosine similarity on outer_test, and comparison with the ridge regression cosine similarity in NS-P7c Section 4.1).

## 2. Batch
- N-C2 first part: S5 = S4 + STUDENT (fold-specific carrier) × G3R × 30 folds.
- Preregister the primary comparison reentrancy_node, G3R, S5 − S4 (two-sided Wilcoxon). Include the same required descriptive analyses as NS-P8a (stratification and node-level comparisons) and also report the gap between S5 and S6 (how much of the upper-bound performance the student retains).
- S8 execution rule (preregistered). Only if the mean fold difference S5 − S4 for reentrancy_node is > 0, run S8 = S4 + permuted STUDENT (permute rows with a fixed seed within the same task, fold, and node type) × G3R × 30 folds. Apply Holm adjustment jointly to S5 − S8 and S5 − S4. Otherwise skip S8 and explain why in the report.
- Use the same device family, execution procedure, order, and OOM rules as NS-P8a.

## 3. Authorization, execution, and reporting
First plan and seal the batch, write the authorization template, and stop. After authorization, execute, verify receipts, and aggregate. Write NS_P8B_REPORT.md (including tables of LLM generation costs and student diagnostics). Update the three documents and stop after committing.

## Tests
Train and export on a small dataset (2 files, 2 folds), covering all nodes. Deliberately injecting outer_test nodes must trigger an assertion. Two exports with the same seed must be bitwise identical. Permutation must remain within the same task, fold, and node type. The S8 execution criterion must read only the preregistered figure.
```

### 5.12 Prompt NS-P9: Local NodeSem stage summary and persistent false-negative analysis (read-only)

Rewritten in r29. The original N-D (original-name view as a secondary endpoint) is canceled. EXPERIMENT_POLICY has designated the original-name view as primary, and all runs from N-A through N-C2 used it. The anonymized view is no longer required as a control and will not be run.

```text
# NS-P9: Summary of the local NodeSem stage (read-only, no training, LLM calls, or new feature generation)

Prerequisite: NS-P8b passed review (PROMPTS Section 5V). Create artifacts/summary_NS_v1/ exclusively. Reference the reports, receipts, and sealed plans for batch_NA_v1, batch_NB_v1, NS-P6c/6c2, NS-P7c, batch_NC1_v1, and batch_NC2_v1 in read-only mode, verifying each SHA digest. Stop if any source is missing or a SHA digest differs.

## 1. Primary table and statistics (no new tests)
- All configurations (S0o, S1o, S2, S3, S3m, S4, S4g, S4m, S4-noG, S6, S5, S8) × 4 tasks × G3R (N-A also includes G0). Use best as primary and last as secondary. Report equally weighted fold means ± SD across folds. Extract every value directly from the source fold_metrics and compare bitwise automatically.
- For each preregistered Holm family, reproduce the unadjusted and adjusted p-values from the original report and indicate the scipy version used at the time. Do not recompute, add tests, or merge families.

## 2. Node-level table of non-SolidiFI positives
- For 32 positive reentrancy nodes and 20 positive access control nodes × {S0o, S2, S4, S6, S5, S8}, report predictions and probabilities (best, with last in a separate appendix). Align by source SHA and HCG node identity. Flag nodes “missed by all configurations”.
- Access control nodes: List the 10 non-SolidiFI false positives eliminated by S5 relative to S4 (file, function, node type, source line).

## 3. Persistent false-negative analysis (descriptive)
For each positive “missed by all configurations” (expected 6 for reentrancy: etherbank 15759, modifier_reentrancy 8498, reentrancy_bonus 12, reentrancy_dao 8315, spank_chain_payment 12958/12961. Determine access control cases from Section 2), provide the following.
- File, function, node type, corresponding source line, provenance of the L-audit label, and whether it agrees with the original label.
- The node’s STATIC bits and a summary of facts (external calls, writes after calls, guards).
- Whether edges in the G3R graph connect the cross-function or modifier paths relevant to the pattern (modifier body, called function, callback entry point).
- The number of non-SolidiFI positives of the same node type in inner_train for each outer fold.
Classify each case according to the evidence: (a) questionable label location or annotation, (b) required cross-function or modifier relations absent from the graph (candidates for the edge semantics stage), (c) relevant information present in the input but too few training samples, or (d) indeterminate. Treat each classification as a preliminary assessment supported by evidence for review. Draw no definitive conclusions.

## 4. Costs and resources
Summarize only existing records of GPU hours per batch, minimum free GPU memory, LLM generation and teacher encoding costs, and student CPU time.

## 5. Candidate baselines for the next stage (evidence only, user decision)
Provide one row each for S0o, S2, S4, and S5/S6, covering primary endpoint results and their Holm conclusions, non-SolidiFI performance, runtime dependencies (CodeT5+, facts, LLM, teacher), and duration per fit. Leave selection to the user.

## 6. Limitations
Single seed, local RTX3050, grouped nested cross-validation without an external test set, SolidiFI dominance with FN equal to 0 on SolidiFI (saturation), approximately 28 files per contract-level fold with one file corresponding to about 3.4 percentage points, a 3B pilot LLM, and L-audit labels without gold-standard status. The S4 weights from N-A were deleted. Reference only the sealed predictions.

## Deliverables
Produce scripts/node_sem/NODESEM_REPORT.md and summary_NS_v1/reports/ (machine-verifiable CSV/JSON). Update PROGRESS, HANDOVER, and training_changes. Stop after committing.

## Tests
Require bitwise agreement between aggregated figures and sources (automated comparison). Raise an error for missing sources or SHA mismatches. Reject attempts to overwrite existing output. Node alignment in Section 2 must match nonSolidiFI_positive_pairs from NS-P8a/8b.
```

### 5.12b Prompt NS-P9b: Training counts for positives and negatives by vulnerability pattern (read-only, recommended)

```text
# NS-P9b: Training support by pattern for persistent false negatives (read-only, no training, inference, or new feature generation)

Prerequisite: NS-P9 passed review (PROMPTS Section 5W). Create artifacts/summary_NS_v1b/ exclusively. Use the sealed facts, STATIC (decoded across 245 dimensions), L-audit labels, original folds, and 21 persistent false negatives from summary_NS_v1 in read-only mode.

## 1. Pattern labels (derive solely from existing facts/STATIC, implement rules in code and register the SHA digest)
- Access control nodes: AC-txorigin (guard operands or environment values include tx.origin), AC-unguarded-auth-write (writes authorization state without a sender guard), AC-selfdestruct-unguarded, AC-delegatecall (distinguish targets of type param/state and data equal to msg.data), AC-constructor-name (is_constructor=false and name_case_only_differs_from_contract, or the function writes authorization state and occurs only in an initialization context. Document the rule explicitly), and AC-other. Use function summaries for function nodes and statement facts for statement nodes. A node may carry multiple labels.
- Reentrancy nodes: external call category (call.value / send / transfer / token or other contract method / internal call / no call) × node type (expression_statement, new_variable, if condition, etc.) × call_then_write. Also include function nodes whose modifier header contains an external call.
- Test the rules on small fixtures. Mark unknown cases as unknown without guessing.

## 2. Statistical tables
- For each node-level task, count nodes by pattern label × {SolidiFI, non-SolidiFI} × {L-audit positive, negative} (full dataset and minimum/maximum across outer folds’ inner_train sets).
- For the 21 persistent false negatives and the non-SolidiFI positives detected in NS-P9 (access control: mycontract, phishable, incorrect_constructor_name1/2/3. Reentrancy: 25–26 detected), report their pattern labels and the numbers of positives and negatives matching each pattern in inner_train for each fold (replacing the NS-P9 counts for “same node type”).
- Access control: proportion of AC-txorigin among SolidiFI positives and distribution of non-SolidiFI positives by pattern.

## 3. Deliverables
Provide CSV/JSON under summary_NS_v1b/reports/ and a one-page NS_P9B_REPORT.md. Present only counts and proportions and describe the training support for the same pattern for each of the 21 false negatives. Do not change labels or draw conclusions about vulnerability ground truth. Update PROGRESS, HANDOVER, and training_changes. Stop after committing.

## Tests
Require that each pattern rule works correctly on fixtures, counts align exactly with L-audit labels and folds, outputs are created exclusively, and source SHA mismatches raise errors.
```

### 5.13 Deferred execution: Server rerun

```text
# Server rerun (the user decides when to start after local results are available)
- Reproduce the environment, transfer inputs, and verify SHA digests (see DFG PROMPTS.md Section 4.9h).
- Rerun NS-P7 with a larger LLM (new template version and cache), update the teacher and student, and rerun key N-A and N-C configurations with multiple seeds.
- Seal server results separately and keep them distinct from local results.
```

---

## 5A. NS-P0 review record (2026-11-01, Claude)

NS-P0 passed acceptance. The following items could be recomputed from GitHub and were independently verified.
- SHA digests of the 8H plan and seal. The SHA digest of each of the 60 successful G0/G3R receipts was recomputed. All matched, with exactly one receipt per (task, fold, profile) and no duplicate attempts.
- The 22 groups of mean durations, peak GPU memory, and minimum free memory in resources.csv and the extrapolated 4.814/2.473/3.475/1.738 hours for N-A/B/C/D matched item by item.
- The original node counts for the four tasks, 18312/12036/13432/7710, and the breakdown into “ordinary Projector nodes + synthetic end_if/end_loop nodes” (1232/1059/363/215) matched the node type counts in DFG RECON item by item.
- The L2 edge counts (WRITES 3108/2254/1609/767, READS 4314/3070/2208/1091), 298 environment nodes, and 3857 ENV_FLOW edges matched DFG PROGRESS. The DATA_DEF_USE count of 5710 for reentrancy contracts exceeded the 5659 reported in Prompt 5 because of the 6b rebuild. The 6d.2 checks also confirmed 5773 for access control contracts.

The following could not be recomputed in the repository because the graph store and initial weights were not uploaded: the 600-dimensional carrier probe, the 0-layer probe, text and CFG coverage, and the SHA digests of initial-value files. Codex’s records are authoritative for these items. The initial tensor digests will be computed in NS-P1 Section 0.

All three design issues raised by Codex were valid. See Sections 4.2 and 4.6 and the r4 notes for the decisions. This review also identified and corrected three errors in the design itself (the size of the S1 embedding, layer-count fallback, and the wording of the 8H runtime version check).

## 5B. NS-P1 review record (2026-11-01, Claude)

**Independent verification by recomputation from artifacts committed to GitHub**
- S0 equivalence. Compare historical and nodesem outputs file by file for the two short CPU checks (reentrancy_node fold0 G3R and access_control_contract fold0 G0). The inner_val/outer_test predictions, auxiliary predictions for original labels, gradient audit, supervision manifests for all three partitions, and optimizer configurations were byte-identical. All numerical fields in history, best, last, result, and validation_performance (epoch losses, learning rates, beta1, F1, confusion matrices) matched. Differences were confined to timing, checkpoint SHA digests, binding (feature_view, feature_npz, feature_spec, nodesem_version), and input_sha256 derived from the binding.
- Independently computed tensor digests for 60 sets of initial values matched the state_sha256 values that NS-P0 recorded from a different set of files in every case (60/60).
- S1 parameters. At V=32100, the shared embedding has 2054400 parameters, an increase of 1079552 over S0, giving a total of 6190564, consistent with the NS-P0 baseline of 5111012 for 512 dimensions.

**Three user-approved measures**
1. Boundary for torch.load. The checkpoint_io.load_checked function first hashes an open file, then calls seek(0) on the same file before loading, preventing replacement between checking and loading. It restricts access to three root directories and checks the tensor digest again after loading. This handling is correct. The remaining risk lies in the pickle mechanism of PyTorch 1.8 itself and has been documented accurately.
2. Perturbation acceptance. Retaining the full-graph fingerprint gate in production is correct (label changes must invalidate old features). Tests rebind the fingerprint only on a disposable fixture and demonstrate separately that anchor corruption still triggers rejection. The procedure is correct, but the evidence is limited because the carrier merely copies precomputed vectors and never reads these attributes. The feature producers require perturbation acceptance checks, now specified in Section 4.2 and NS-P2/P3/P7.
3. Scheduler anneal_func. The OneCycleLR state stores an instance-bound method, which necessarily differs across two instances. The revised procedure checks the class and function implementation and strictly compares all remaining fields, consistent with the analogous treatment in 8D. This is correct and supported by my recomputed numerical comparisons.

**Additional issues identified**
1. **Runtime version binding is too broad (correction required)**. See NS-P1b Section 1.
2. **S1 initialization scale (design error, correction required)**. See NS-P1b Sections 2 and 3.
3. **Row sets for G0 and G3R**. Codex has already identified this issue. Implement NS-P2 under Section 4.2.
4. **Construction time doubled** (15→31 seconds) because of the carrier’s Projector anchor gate, 8G assemble, 4 full-graph fingerprints, and 2 deep copies. An additional 45 minutes of CPU time for the 180 fits in N-A is acceptable. Defer optimization and reassess after measuring S4 construction time in NS-P4.
5. **EmbeddingBag backpropagation on CUDA does not guarantee bitwise determinism**. This has the same characteristics as scatter accumulation in 8H. A note in the N-A manifest is sufficient.

Conclusion: The NS-P1 implementation and acceptance findings are valid, but NS-P1b must be completed before NS-P2 begins.

## 5C. NS-P1b review record (2026-11-01, Claude)

**Independent verification**
- Runtime version separation. The runtime_refs list includes only the 8 training modules in RUNTIME_MODULES and the frozen DFG and original authors’ code. The execute mode requires matching current code and accepts only v2 plans. The verify mode omits comparison with current code and instead checks plan/seal/authorization, the runtime in started.json for each completed fit, the receipt (with an additional receipt.seal.json for v2), and all artifact SHA digests. Review confirmed that the verify path never reconstructs the model from current code. It only reads checkpoints and recomputes metrics after SHA verification, so it is genuinely independent of the current model code. Plans from v1 permit only verify and are checked against the complete runtime recorded at the time, with no reduction to the new manifest. The implementation satisfies r5.
- S0 regression. File-by-file comparison of historical and nodesem outputs for s0_cpu showed byte-identical predictions, gradient audits, supervision manifests, and optimizer configurations. The remaining files differed only in timing, SHA digests, and binding fields. All numerical fields matched.
- S1 (r5). Shared LayerNorm applies only to nonempty rows. Both token_bag and token_norm occur only once each in state_dict and named_parameters. The parameter count is 6190692 = 6190564 + 128 (64+64 for LayerNorm). The 1-epoch CPU smoke test yielded finite losses (train 0.8548, inner-val 0.8261). All 37 new parameter tensors (bag 1 + norm 2 + 17×2 Linear) had nonzero gradients.

**Correction to the wording in r5 (Codex’s observation was valid).** Revision r5 stated that S1 (r4 initialization) had “almost no input signal early in training, making the comparison unfair”. The file init_scale.json shows that after the frozen HGT biases, residuals, and LayerNorm, the standard deviation of the first-layer output in r4 remained close to 1. Thus, one cannot conclude that r4 was unable to learn. More precisely, in r4 the standard deviation of h0 was approximately 0.002, whereas the signal before the first LayerNorm was approximately 0.037. Node inputs accounted for only about 6%, with the remainder attributable to node-independent biases and residual terms. In r5, h0 (approximately 0.46) exceeded the signal before LayerNorm (approximately 0.13). These statistics pool nodes and dimensions. They establish only that r5 makes node inputs dominant at initialization and do not demonstrate learning capacity. Retain the r5 decision because it preceded all training and was independent of the results.
Another observation worth reporting in the paper is that for targets with multiple neighbors, 88.9% of attention heads in S0 had maximum weights ≥0.99, compared with 0% for S1 under both r4 and r5. This agrees with the saturation diagnostics in DFG Prompt 5.

**User-approved diagnostic scope** (frozen make_model/validate_registration read labels in the graph during assembly, while diagnostic statistics themselves read neither labels nor scores). The handling is correct and consistent with the NS-P1 integrity gate.

Conclusion: NS-P1b passed acceptance with no unresolved issues. Proceed to NS-P2.

## 5D. NS-P2 review record (2026-11-02, Claude)

**Independent verification by recomputation from the committed text.jsonl and manifests**
- Row counts. The full F3 sets contained 12223/7892/18610/13693 rows, including 187/182/298/261 env_source rows, consistent with the DFG records.
- The cut_mode distributions derived item by item from DFG node type counts matched throughout. For example, the reentrancy contract counts were headers 412+86+45=543, signatures 3651+165+165=3981, conditions 1232+28+7=1267, END placeholders 1197+35=1232, and full text 11289 + env 298 = 11587. There were 0 fallbacks. Every text_sha256 matched the text. Row identities and cut_mode matched row by row across the two views.
- Spot checks confirmed correct extraction for all types (conditions, for headers, signatures including modifier/returns, contract inheritance headers, struct, END placeholders, and environment keys).
- The anonymized view contains no filenames or SolidiFI marker names. Only slightly more than ten names remain in their original form (data, number, min, max, sig, interfaceId, and built-in members such as abi.encodePacked). [r8 correction] These are identifier nodes listed in the 8G reserved-name table (EXCLUDED_NAMES consists of a string and a concatenated list. The review parsed only the string and overlooked the list). Since preservation is based on spelling, even a user-defined variable named data retains its original name. This is a property of the 8G view itself. NS-P2b quantified it using the AST.
- For all 8 encoding manifests, the version, modality, F0/F3 fingerprints, row sets, present, implementation, assets, and input_text met the carrier contract. In encoding_summary, repeated runs of all 8 encodings were bitwise identical.
- The superset change to carrier._aligned is correct. Original nodes must remain in exactly the same order. Only auxiliary nodes may be omitted, and auxiliary rows are located by identity.
- The producer perturbation tests (both views, all three cases (a)(b)(c)) are in test_text_view.py.
- The nodesem environment uses Python 3.10.21, torch 2.6.0+cu118, and transformers 4.46.3. The initial pip installation affected the Python 3.10 user-site (filelock, tqdm, typing_extensions). These packages were restored using the original versions and wheel SHA digests. All subsequent operations use PYTHONNOUSERSITE=1, and the encoder refuses to run with user-site enabled. The mando environment was unchanged. Documentation is complete.

**Issues**
1. **All Chinese text in four documentation passages was written as `?` (correction required)**. See NS-P2b.
2. **Impact of per-file numbering (quantify without changing the decision)**. The same statement receives different vN identifiers across files, yielding 2–3 times as many unique texts in the anonymized view as in the original-name view (7223 versus 2846 for reentrancy nodes). Approximately 87% of original statements shared across files split into variants as a result. Retain 8G numbering as decided in Section 4.5. NS-P2b will measure the effect on vectors.
3. **The implementation binding includes carrier.py**. This binding is correct because text_view imports functions from the carrier. Subsequent changes to carrier.py will require regeneration of all encoded features (approximately 4 minutes of GPU time, a modest cost).

Conclusion: The NS-P2 implementation and data are valid. Complete NS-P2b before proceeding to NS-P3.

## 5E. NS-P2b review record (2026-11-02, Claude)

**Independent verification**
- Document repair. Only one contiguous region changed in each of the four documents. In e5aab8d2, these regions contained only ASCII (0 non-ASCII bytes, with 377/2203/645/2058 question marks). Every byte preceding the region and the trailing bytes following it remained identical. The new content is UTF-8 Chinese (993/4697/2169/1038 Chinese characters), without consecutive question marks. A section sign written as a question mark in offline/README.md was also repaired. All six files now decode strictly as UTF-8 throughout, without any sequence of 3 question marks or any replacement characters.
- Row counts, deduplicated counts, deduplication rates, peak GPU memory usage, and environment versions in the rewritten NS-P2 report matched the evidence files. The discrepancy between the total runtime of 218.936 seconds and the sum of individual task durations, 218.937, is solely due to rounding.
- Numbering effects. I recomputed the number of groups, split groups, anonymized variants per group, and pairwise comparisons from the committed text.jsonl. All matched (e.g., 841/735 groups and 75457 pairs for reentrancy nodes). Computing the cosine similarities themselves requires local NPZ files unavailable in the repository. Codex’s results are authoritative for these values.
- doc_check performs strict UTF-8 decoding, checks only additions using the byte count before appending, and rejects consecutive question marks and replacement characters. The `--expect-cjk` option requires Chinese text. It is outside RUNTIME_MODULES. The implementation is correct.
- The user’s separate checks between the two rounds (training_changes §75 and artifacts/ns_p2_review_20261102/) agree with this review.

**Findings on numbering effects.** Different anonymized variants of the same original statement had mean vector cosine similarities of 0.90–0.92 (5% quantile approximately 0.80), compared with 0.60–0.64 for random controls pairing different original texts of the same type. Numbering visibly alters the vectors, but variants remain much closer to one another than different statements. Retain 8G numbering under Section 4.5. If the effect of this noise on detection needs to be quantified later, a descriptive control can be added to N-B (S2 with canonical numbering within each node’s text). Do not add it now.

**Correction.** My statement in Section 5D that “these names are not identifier nodes” was incorrect. Codex’s verification was correct, and I have amended 5D.

**Process issue (resolved appropriately).** The command `git diff --check` flagged trailing spaces in a diff archived verbatim. Codex exempted only this archive from formatting checks and strictly verified its SHA digest. The handling was reasonable.

Conclusion: NS-P2b passed acceptance with no unresolved issues. Proceed to NS-P3.

## 6b. Prerequisites for extension to the remaining 5 classes (recorded in r9, do not execute now)

NodeSem implements a general design (Section 4.6, principle 1), but its inputs depend on benchmark v2. Benchmark v2 currently covers only reentrancy and access control. Before extending to arithmetic, denial_of_service, front_running, time_manipulation, and unchecked_low_level_calls, complete the following steps in order.
1. **DFG graphs**. Follow scripts/DFG/dfg_v2/EXTENDING.md to register the classes, seal the inputs, and build and verify the F1–F3 graph stores.
2. **Three inputs for benchmark v2** (EXTENDING.md predates 8D and does not cover these).
   - Grouped folds as in 8D (assign exact and near-duplicate source files to the same group).
   - The N-anon-s renaming view and leakage probes as in 8G (P2/P3, keyword baseline). Renaming all identifiers will also remove SolidiFI marker names in these classes (e.g., `_intou`, `_TOD`, `_tmstmp`, `_unchk`), but the probes must pass again.
   - The L-audit label view. The 8B/8C label audit used the SolidiFI bug logs for reentrancy and access control. Repeat the truncation, overflow-label, and C1/C2 audits for the remaining classes.
3. **NodeSem**. Rerun NS-P2 for the new classes (text_view falls back to full text for unrecognized node types and counts the fallbacks. Check these counts during extension), then NS-P3a/P3b (facts and features), and seal the plan as in NS-P5.
Define this work in a separate Prompt and include it in both the DFG and NodeSem plans. The current smoke test (NS-P3a Section 3) verifies only that fact extraction can run on source code from these classes.

**DFG review addendum (2026-11-02).** See Section 4.10j of `scripts/DFG/dfg_v2/PROMPTS.md` on branch dfg-v2. Two points directly concern NodeSem.
- **The semantics of SolidiFI injection fragments do not fully correspond to the class names.**
  - The injection marker for denial_of_service is `_unchk`, and the fragment is `if (!addr.send(10 ether) || 1==1) {revert();}`.
  - The injection marker for unchecked_low_level_calls is `bug_unchk_send`, and the fragment is `msg.sender.transfer(1 ether);`. A failed transfer reverts, so this is not an “unchecked low-level call”.
  - During extension, report and interpret the SolidiFI and non-SolidiFI strata separately for these two classes. Do not adjust the M3a field design to fit these fragments.
- **Anonymization removes the SafeMath name in the arithmetic class.** N-anon-s renames SafeMath and its add/sub/mul methods to vN. M3a/M2 must represent “checked library operations” structurally. For example, group L (function summaries) could summarize one level of calls to library or internal functions in the same file and record whether their bodies guard operation results with require/assert/if. Otherwise, the primary view for arithmetic will systematically lose this legitimate semantic information. Decide this before implementing facts in NS-P3a, independently of all results.

## 5F. NS-P3a review record (2026-11-02, Claude)

**Verified findings**
- DFG interface. The function facts_io.check_layer_edge reproduces the checks in dfg_v2/pipeline._evidence individually (index bounds and uniqueness, matching endpoints, non-self facts for L1, mandatory projection for L2/L3, and consistency between relations and environment keys). For L1 symbols, reconstruct the frozen SymbolTable/ExtendedSymbolTable using the sealed route and perform exact lookups by full ID, raising an error on mismatch. All 24681 lookups passed. Verify the SHA digests of graphs, evidence, and source code before use.
- Row counts and identities. The four tasks contained 18610/12223/13693/7892 rows, matching the complete F3 sets in text_v1.
- Real data confirmed the key distinction between guards. The condition in `require(tx.origin == owner)` in phishable.sol and mycontract.sol compares an environment value with state. The SolidiFI template `require(tx.origin == owner_txoriginN)` compares an environment value with a parameter. The subsequent transfer statement carries a rule 1 guard.
- Correct handling was confirmed for the semantics of an uninvoked `.call.value(x)` (334 occurrences in each access control task), one-level operation checks for library/internal functions in the same file (independent of the SafeMath name, addressing the DFG concern that anonymization removes SafeMath), exclusion of using-for library calls from external calls, and classification of unresolved modifiers as unknown.
- The five user-approved details are reasonable (guaranteed polarity, a single level of operation checking, sealed symbol identity, unknown for amounts and mixed return values, and authorization summaries for shared base-class declarations).

**Issues requiring correction (NS-P3a2)**
1. **Unknown state propagated across the entire function (implementation error)**. See items 1 and 2 in the background to NS-P3a2. Most of the 66%–81% of cases with state unknown arose from state_name_missing triggered by built-in names, with little genuine uncertainty about state.
2. **Disjunctive sender guards (design error)**. The rule in Section 4.6 that “|| does not count” is incorrect for common expressions such as `msg.sender == owner || msg.sender == admin`. NS-P3a2 corrects it.
3. **Name independence was not tested**. With only the original-name view, the planned test for “bitwise identity between the two views” is no longer performed. M3a relies on name independence and requires at least fixture-level renaming tests.

**Conflict with the design requiring a user decision: EXPERIMENT_POLICY.md (original-name view only).**
Written under user instructions during NS-P3a, EXPERIMENT_POLICY.md specifies that subsequent experiments use only original names and that facts reject the anonymized view. This supersedes the agreement with the user on 2026-10-31 that “the anonymized view is the sole primary endpoint and the original-name view is a secondary endpoint”. If the original-name view remains primary, the following consequences must be understood, and subsequent Prompts must be rewritten before NS-P4.
- **Name leakage**. Results from 8B–8D demonstrated that under original naming, SolidiFI injection names (e.g., `owner_txorigin12`, `userBalance_re_ent19`) almost directly reveal the labels. On the access control node task, an identifier rule without learning (8B) achieved 98.97, exceeding every GNN. In 8D, even in the view replacing only injection markers with idN, a rule without learning achieved 99.98 on the SolidiFI C2 subset. Injected names in the remaining 5 classes also contain markers (`_intou`, `_TOD`, `_tmstmp`, `_unchk`, `bug_unchk_send`). Pretrained code encoders (M1/M2) and the LLM (M3b) read these names directly. Under original naming, gains for S2–S7 cannot be distinguished from “recognition of injection markers”. M3a is designed to be name-independent (with one exception) and is less affected.
- **Baseline**. S0 in 8H uses anonymized features and cannot serve as a paired baseline for original-name experiments. Rerun S0 × {G0, G3R} for 60 fits with original names, grouped folds, and L-audit.
- **Comparability**. The primary DFG results (8H) use the anonymized view. Switching NodeSem to original names puts the results for the two methodological contributions on different views.
Options: (A) Restore anonymized names as primary and original names as secondary (original plan). (B) Use original names as primary but preregister mandatory controls: the original-name S0 baseline, the non-SolidiFI stratum, identifier-rule baselines by class, and S0/S4 on the anonymized view as leakage controls. (C) Treat both views as primary endpoints, apply Holm adjustment jointly, and stipulate in advance that conclusions hold only when both views agree. All three options can use facts and M3a directly (only the names field depends on the view).

Conclusion: Most of the NS-P3a implementation is correct, and the DFG interface is correct. Complete NS-P3a2 and obtain user confirmation of the view policy before proceeding to NS-P3b.

## 5G. NS-P3a2 review record (2026-11-02, Claude)

**Review procedure**. Recompile the grammar library in an independent environment from the repository’s tree-sitter-solidity source and run all facts tests (350 passed). Check the direction of changes in each field of revision_comparison.json row by row. Use the locations flagged in the audit to verify remaining unknowns against the original source. Construct control cases for guard logic.

**Verified findings**
- The frozen DFG, HGT, tokenizer, label, and graph code remained unchanged (empty git diff). The accepted_attempt2 record was preserved.
- Unknown state counts fell from 6627/4350/5947/3774 to 78/32/75/29. Remaining causes include name ambiguity (e.g., mappings and identically named balanceOf/allowance/totalSupply functions in ERC20), unresolved aliases, unprojected state effects, assembly, and the throw issue below.
- Classification of built-in names, bare callees, event names, and type names is correct. Arguments to emit/revert are wrapped in call_argument and cannot be mistaken for event names.
- All guard changes were false→true (disjunctive sender guards), with no guard lost. Only the auth bits changed in read/write entries.
- The payable_fallback value changed from false to true in 31/20/51/34 contract rows. The previous implementation inspected only functions with HCG nodes and missed `function () external payable` (verified individually in buggy_18/19/25 and other source files). The full-AST aggregation in this round corrected this residual NS-P3a error.
- The three user-approved adjustments are reasonable. Per-field unknown_fields is more precise than a group-wide status. Adding order.status to the comparison list corrects my omission when writing NS-P3a2. Restricted Boolean adaptation is necessary (the frozen grammar does misparse expressions, as detailed below).

**Corrections required (NS-P3a3)**
1. The frozen grammar parses `a && msg.sender == owner` as `(a && msg).sender == owner`. Boolean adaptation is enabled only when `||` is present or polarity is negative. Positive conjunctions still go undetected. In buggy_2/buggy_3, `assert(msg.sender==owner && msg.sender!=newOwner)` is not recognized as a sender guard, and `owner=newOwner` is counted as an unprotected write.
2. The keyword `throw` is treated as an unresolved state value (10/10/32/8 occurrences), including in etherbank.sol and reentrancy_simple.sol.
3. Unknowns in summary fields do not follow three-valued logic. Fields already known to be true or "many" are still marked unknown.
4. Unknowns in group K affect too broad a set of targets (targets=None affects all declarations in the entire contract).
5. The dominators implementation depends on the behavior of networkx 2.6.3.
Items 3 and 4 affect only the amount of information masked, leaving the correctness of known values unchanged. Items 1 and 2 are factual errors, but they affect few rows.

**View policy**. The user did not select A/B/C from Section 5F and continued under EXPERIMENT_POLICY (original names). This document has been rewritten for original names from NS-P3b onward. I still consider controls for name leakage necessary. Therefore, NS-P3b will also generate CTX without variable names (ctx_masked). The original-name S0 baseline and non-SolidiFI stratification will be registered in the NS-P5 plan.

Conclusion: The main implementation of NS-P3a2 is correct. Complete NS-P3a3 before proceeding to NS-P3b. NS-P4 (fusion and smoke tests) follows NS-P3b.

## 5H. NS-P3a3 review record (2026-11-02, Claude)

**Conclusion: Passed.** Next is NS-P3b (M2/CTX and M3a/STATIC), followed by NS-P4.

**Review**
- All 413 facts tests passed in an independent environment with a recompiled grammar library. They also passed under networkx 3.7 after removal of my compatibility patch, confirming the effectiveness of the dominators correction.
- Guards. Individual checks of 15 constructed conditions (positive/negative conjunctions, disjunctions, De Morgan’s laws, msg.sender in mapping subscripts, ternary expressions, and mixed terms) all matched the definition. The changeOwner writes in buggy_2/buggy_3 are now protected by sender guards, with unguarded_write_functions decreasing from 2→1.
- Both adjustments proposed by Codex were correct. My wording in NS-P3a3 that “conjunctions retain only sender equality combinations” would have discarded existing combinations such as state_param. This was a drafting error on my part. It was also necessary to extend the misparse criterion to array bases spanning Boolean operations (buggy_21).
- Row-by-row comparison of attempt3→attempt4 found zero changes across all four tasks in calls, environment, arithmetic, syntax, DFG, variables read and written, or shapes. No field changed from known to unknown. The only changes in known values were guard-related transitions of sender_guard from false→true (3 per task) and reductions in unguarded counts. Spot checks of unmasked fields whose values were neither true nor many attributed all such changes to narrower targeting. For example, ambiguity in balanceOf now affects only balanceOf. Assembly containing only mload/extcodesize/mstore (buggy_30/31/43/44, spank_chain_payment, etc.) no longer makes the function’s state_write unknown.
- Unknowns: state 68/22/43/21, K 105/85/33/15 (approximately 4%), L 52/18/52/18, M 13/8/15/8.

**Known limitation (nonblocking, conservative).** In alias target identification, PRIMITIVE cannot fully match `address payable`, which is consequently treated as a possible reference type. This includes `address payable lastPlayer_*` in SolidiFI files among the targets of alias issues, masking a few additional K fields. Record this limitation without changing the implementation.

**View policy (my recommendation).** Use the anonymized view (N-anon-s) as the primary endpoint and original names as the secondary endpoint. Reasons: (1) Across the four tasks, SolidiFI files account for 40/142, 40/71, 40/114, and 40/57, constituting the majority in the node-level tasks. Results from 8B–8D show that names in the original-name view directly reveal labels in these files. The view replacing only injection markers also exhibits leakage (99.98), so partial renaming cannot substitute for a file-wide bijection. (2) The primary DFG results (8H) use the anonymized view. NodeSem gains should be measured on the same view and against the same S0 baseline. The S0 results from 8H can be reused directly, avoiding 60 new fits. (3) M3a/STATIC is name-independent and identical in both views. Only TOKEN/CODE/CTX/LLM are affected. The value of original names (pretrained encoders and LLMs can use meaningful names, more closely reflecting actual use) is captured by the secondary endpoint and non-SolidiFI stratification. If the user still chooses original names as primary, preregister the original-name S0 baseline, non-SolidiFI stratification, the ctx_masked control, and verification of key configurations on the anonymized view. Once the user decides, adjust EXPERIMENT_POLICY.md and NS-P3b accordingly.

## 5I. NS-P3b review record (2026-11-03, Claude)

**Verified as correct**
- Ran test_ctx_static and test_p3_acceptance in an independent environment (77 passed). Recomputed STATIC for all rows of accepted_attempt4 using static_profile.encode. The proportions equal to 1 matched stats.json column by column (maximum difference 0). No row had more than one active bit in any one-hot group.
- Masked CTX. A full scan of 8 encoded_text files identified SolidiFI markers (re_ent, txorigin, intou, tmstmp, TOD, unchk, bug_) in 0 masked rows. Apart from placeholders, the remaining words were keywords, types, built-in names and enumerated field values. Filenames occur only in metadata and are excluded from encoded text.
- The four user-approved adjustments were reasonable. They comprised a separate encode_ctx.py (protecting SHA bindings in the M1 manifest), read-only auxiliary AST information, level 8 truncation (only in masked text for buggy_35) and reuse of the first successful result after interruption (two bitwise-identical encoding passes per item, with SHA digests bound by the manifest).
- Checks on operations performed one call level down were not encoded. Codex correctly reported this, retained unconsumed_facts.json and avoided adding dimensions independently. The omission was in my tables in sections 4.5/4.6.

**Corrections needed (NS-P3b2).** Include operations checked one call level down in STATIC. Preserve confirmed true bits when groups B/C/D are unknown. Record parameter provenance as "entry" instead of "unknown". See section 5.5b2.

**Measured extent of name leakage.** In original-name CTX, rows containing SolidiFI marker substrings totaled reentrancy_node 5961/12223 (48.8%), reentrancy_contract 5961/18610, access_control_node 3054/7892 (38.7%) and access_control_contract 3054/13693. The masked count was 0. These observations provide direct evidence for the view recommendation in section 5H. The user retained original names as the primary view in NS-P3b. Accordingly, NS-P4 also registers S3m/S4m controls (masked CTX). CODE (M1) still contains original names. Masked CTX cannot remove names from CODE. The NS-P5 plan must address this through an original-name S0 baseline, non-SolidiFI stratification or verification of key configurations under an anonymized view.

## 5J. NS-P3b2 review record (2026-11-03, Claude)

**Conclusion. Passed.** NS-P4 is next.

**Verification**
- STATIC. Used static_profile (v2, 245 dimensions) to recompute all rows of accepted_attempt4. Results matched attempt_b2 statistics column by column (maximum difference 0). Counts of rows with checked_by_helper=1 were 271/105/214/103, matching the unused counts recorded in NS-P3b. No row had both checked_by_helper=1 and unknown.checked_call=1. No row set the group D none bit when guard status was unknown. Counts of rows retaining confirmed C bits despite unknown ordering were 39/35/35/35 (including ext_call_in_loop).
- CTX. I independently compared the 8 new and previous field files. Changed rows totaled 3671/1942/4602/3118 (identical counts for original names and masked text). Replacing entry with unknown in the new text restored exact character-level agreement with the previous text. There were no other differences. The only remaining FROM unknown cases were rows unsupported by L1 and loop update expressions (++i, i++, etc., for which facts defines no relative distance). All parameters now have entry provenance.
- All 96 new tests passed in an independent environment. Carrier dimensions were S3=514 and S4=760.
- Codex correctly addressed fixture issues by using the actual function category from facts for constructor/fallback and asserting unknown for the modifier fixture because L1 lacks support. Production assertions were not relaxed.

**Documented limitations (nonblocking)**
- The checked_call status becomes unknown when any call in a statement cannot be uniquely resolved (35–115 rows per task). Only 7/4/6/4 of these rows contain confirmed checked operations. Under my NS-P3b2 specification, checked_by_helper is 0 for these rows. Strict three-valued logic would retain 1, but the effect is too small to justify separate rework. Address it with the next STATIC revision.
- Source distance for loop update expressions remains unknown (about 30 rows per task) because the frozen facts define no relative distances for them.

## 5K. NS-P4 review record (2026-11-03, Claude)

**Verified as correct**
- The fusion implementation (adapter.py) matches the plan. Continuous modalities use LayerNorm → bias-free projection. STATIC remains unnormalized. The fusion sums according to presence bits and adds a shared bias. The gated variant masks missing modalities and outputs the bias without NaNs when all are missing (replace the entire row before softmax to ensure safe forward and backward passes). Dropout uses a local CPU Generator only in training mode. Legacy S1 parameter names and the p=0 arithmetic path are preserved.
- model.validate checks registration of each modality projection, normalization, gate and shared embedding individually. Only G0 permits layers=0. HGT and the trainer remain unchanged.
- Using a float64 reference and tolerance for linear equivalence (maximum difference 3.8e-05, output scale 114) was correct. Different GEMM accumulation orders preclude guaranteed bitwise identity in float32. My original bitwise equality requirement was infeasible. Repeated runs through the same path remain bitwise identical.
- FeatureSpec reasonably permits p=1 solely for testing all modalities missing. The production setting is 0.1.
- All 7 CPU smoke configurations passed (finite loss, nonzero gradients for every modality projection, common initial values matching 8H and consistent reloads). S0o carriers matched original graph tokens bitwise (8 cases), and parameter digests matched 8H S0. Relative to 8H, construction time increased by a factor of at most 3.

**Corrections needed (NS-P4b)**
1. **The GPU memory threshold was my mistake.** In 8H, S0 on reentrancy_contract/G3R had minimum free memory of 44–74 MiB (resources.csv) and would also have failed the 100 MiB threshold. For S1o, peak allocated/reserved memory (1853/2074 MiB) did not exceed 8H S0 (1895/2094 MiB), indicating no memory regression. Codex correctly stopped under the rule, preserved the state and avoided retries. Consequently, S4 received no GPU acceptance testing, leaving the GPU path (device conversion, gating and dropout mask transfer) unverified.
2. **The dropout seed omits node type**, producing identical mask sequences across types (an omission in my seed definition).

**Resource prerequisite for NS-P5.** S4 on reentrancy_contract/G3R is likely to exceed the local 4 GiB card’s capacity. If formal N-A includes S4 for that task, execute it on the server or specify separate execution by device in the NS-P5 plan.

## 5L. NS-P4b review record (2026-11-03, Claude)

**Conclusion. Passed.** NS-P5 is next (rewritten for the original-name view, see sections 4.12 and 5.7).

**Verification**
- Added ntype to the dropout seed (one line in adapter.py). New tests cover distinct masks across types, reproducibility within a type and no counter advance during evaluation.
- I compared GPU memory measurements individually against the resources directory and 8H resources.csv. On reentrancy_node, the 6 peak reserved memory measurements relative to 8H ranged from 0.94–1.00 (S4-noG 0.22). On reentrancy_contract/G3R, S1o used 2074 MiB (0.99), S4 used 2194 MiB (1.048) and minimum free memory was 44 MiB, comparable to the 8H minimum free memory across the task’s 5 folds of 44–74 MiB. S4 can run locally but has no headroom.
- **TF32**. The GPU/CPU agreement threshold I specified in NS-P4b (1e-4) overlooked the default use of TF32 on Ampere cards (in torch 1.8.1, allow_tf32 defaults to true for matmul and cudnn). Under defaults, the S4 difference was 1.07e-3. After Codex stopped, diagnosis confirmed bitwise-identical repeated runs on the same GPU under default settings. Disabling TF32 reduced the difference to 8.3e-7. It was correct to compare GPU eval with CPU while temporarily disabling TF32, restoring the setting in finally and retaining defaults for training. This tests implementation equivalence while preserving the numerical settings of 8H for training. The difference under default TF32 was reported separately and was never classified as a pass. This introduces a requirement that all configurations within a comparison run under identical TF32 settings and on the same device type (documented in section 4.12 and NS-P5).
- Both resumptions, following the logging integration failure (before training, with no optimization steps) and the user’s correction of an accidental “Stop” selection, sealed new plans and retained earlier failure states. Reused results had receipts. Both resumptions were handled correctly.

**View definition.** In NS-P3b, NS-P3b2, NS-P4 and NS-P4b, the user retained original names as the primary view and did not select the anonymized primary endpoint I recommended in section 5H. Beginning with this revision, section 4.12 and NS-P5/5A/P6 therefore use the original-name view. Replace S0 with a new original-name S0o run. Preregister SolidiFI/non-SolidiFI stratification and S4−S4m as descriptive items. Anonymized verification (N-D) remains an option awaiting user decision.

## 5M. NS-P5 review record (2026-11-03, Claude)

**Conclusion. Passed.** NS-P5A is next (training requires the user to complete authorization).

**Verification**
- The 240 jobs cover {S0o,S1o,S2,S4} × {G0,G3R} × 30 folds (5 folds each for reentrancy and access control contracts, 10 each for nodes). In each of the 8 (task, graph configuration) combinations, the 4 configurations use the same graph file. Graph SHA digests match the 8H plan’s corresponding G0/G3R entries exactly (G0 uses the authors’ E0 graph and G3R uses the graphs_v2_r1 version of F3).
- Training configurations come from 8H separately for each task (for example, reentrancy_contract uses lr 5e-4, OneCycle max 0.01, 50 epochs, patience 7 and best selection by minimum inner_val loss). No uniform override was applied.
- Preregistration agrees with section 4.12. It specifies the primary endpoint, four Holm comparisons (two-sided Wilcoxon, zsplit, as in 8H), descriptive interaction terms only and S* selection solely by inner_val among S1o/S2/S4×G3R without replacing S4. SolidiFI stratification uses only filename prefixes without reading labels. A node-by-node table covers the 32/20 non-SolidiFI positives. Anonymized 8H serves only as a historical reference.
- Under local_dev_v1, the “minimum runtime free memory of 100 MiB” triggers only a memory_tight warning (local_dev.py). It does not halt reentrancy_contract/G3R/S4 (NS-P4b measured 44 MiB). Only OOM and CUDA errors trigger a halt.
- Codex independently noted that “On G0, S4 still contains DFG-generated CTX/STATIC and cannot serve as a control without DFG” and included this in the interaction interpretation. This is a correct and important addition.

**Two points to clarify before NS-P5A (documented in section 5.8).** The formal worker remains unbound. The NS-P4 acceptance entry point contains a maximum_training_epochs=1 override. Demonstrate that the formal path contains no training configuration overrides. Authorization and reporting must explicitly describe the relationship between the two batches approved by the user, a local pilot and a separate server batch.

## 5N. NS-P5A (N-A) review record (2026-11-04, Claude)

**Conclusion. Execution and data passed. Proceed to NS-P6.** No corrective Prompt is required.

**Verification**
- The resources.csv files for all 240 fits are complete (60 per configuration). Total actual wall time was 10.48 hours (my r18 estimate of 8–9.5 hours was optimistic, with S4 still incurring 40–85 seconds of overhead outside training per fit). Minimum free memory across the GPU was 34 MiB (reentrancy_contract/S1o), triggering only a memory_tight warning. There were no failures, external interruptions or retries. Power checks (AC power, sleep and hibernation set to “Never”) and background execution in tmux were documented.
- The formal worker leaves the training configuration unchanged, using maximum_training_epochs only for integrity checks. The best/last epochs are plausible (mean best epochs of 8–23, with last occurring 5–7 epochs after best, consistent with patience 7).
- I independently recomputed the four Wilcoxon comparisons for reentrancy nodes under G3R using scipy. S4−S0o p=0.0371 and S2−S0o p=0.0098 matched the report exactly. S1o−S0o and S4−S2 contained zero differences. The report used scipy 1.7.3 with a normal approximation, yielding 0.0144 and 0.2213 (the newer scipy in my environment yielded 0.0117 and 0.2539 due to version differences in handling zeros, without changing the conclusions). After Holm correction, S2−S0o yielded 0.039 and S1o−S0o 0.043 (both <0.05), while S4−S0o yielded 0.074 and S4−S2 0.221. NS_P5A_REPORT provided the Holm value only for the primary endpoint and omitted the two other comparisons that passed correction. A supplementary statement is warranted (see below).
- The equal fold means for access_control_contract under G0/S4 and G3R/S4 (92.2245) arose coincidentally from a permutation of values across folds. Individual fold results differed. There was no duplicate execution or graph reference error.

**Interpretation of results (my independent assessment)**
1. The primary endpoint failed to meet the criterion. S4−S0o = +0.147 percentage points, Holm-adjusted p=0.074.
2. The gain over S0o arises mainly from moving away from direct linear input of integer token IDs. Both S1o, which learns only token embeddings, and S2, which uses only CODE, passed Holm correction. S4 and S1o were nearly identical (99.772 vs 99.789), and S4 scored below S2 (−0.054, 6 declines and 3 improvements). Current evidence does not support an incremental benefit of CTX+STATIC over CODE.
3. SolidiFI performance is saturated under original names. Among reentrancy nodes under G3R, all 6751 positive SolidiFI cases were detected by S1o/S2/S4 (FN=0), leaving only 11–24 false positives to differentiate results. SolidiFI almost entirely determines overall BF1 (99.5% of positives). For the same task in anonymized 8H, S0 yielded SolidiFI TP 6705/FP 44/FN 46. Original names effectively turned this part into name recognition. This confirms the concern in section 5H that the original-name primary endpoint leaves almost no measurable scope for semantic enhancement.
4. The informative subset is non-SolidiFI (32 positive reentrancy nodes). TP/FP/FN counts were S0o 20/11/12, S1o 22/1/10, S2 25/5/7 and S4 25/7/7. Anonymized 8H S0 yielded 21/19/11. CODE added approximately 5 TP, with no further increase from CTX+STATIC. Of the 20 positive non-SolidiFI access control nodes, each configuration detected only 0–2. These are small-sample descriptions only.
5. Completing N-B as preregistered remains worthwhile (approximately 5–6 hours). S4g tests whether concat dilutes the CODE signal, S4m tests names in CTX and S4-noG tests whether CTX/STATIC can replace DFG edges. In NS-P6, I added S2/S1o and node-by-node comparisons explicitly labeled as post hoc descriptive analyses.

**Documentation addendum (no rework by Codex required).** Section 5N serves as the addendum. In the Holm family, S2−S0o and S1o−S0o passed at 0.05. S4−S0o and S4−S2 did not.

## 5O. NS-P6 (N-B) review record (2026-11-05, Claude)

**Execution and data passed.** I independently recomputed N-B fold means and key differences from fold_metrics, matching the report (for example, reentrancy nodes S4−S4-noG = +1.598 percentage points, improvements in all 10 folds). The identical S4m scores across all five reentrancy_contract folds were genuine (exactly 1 error per fold). The S4m fold8 failure arose from a failed GPU memory sample reading, with no OOM. Rerunning from the same zero-step initial state after user authorization was appropriate. Codex accurately documented the limitations (S2 modality dropout is 0 versus 0.1 for multimodal configurations, S4-noG CTX/STATIC still contains DFG-derived facts, S4m CODE still uses original names and all results are descriptive only).

**Results.** Neither adding CTX and STATIC to CODE nor replacing concat with gating improved any of the four tasks. Differences corresponded to approximately 6–14 nodes or 1 contract file per task. S2 remained best on non-SolidiFI reentrancy nodes. Removing message passing (S4-noG) substantially worsened reentrancy node performance.

**Is gating ineffective?** Existing evidence does not support the claim that gating malfunctioned. Gate weights moved away from their uniform initialization and varied by node type (CODE approximately 0.36–0.50, CTX approximately 0.25–0.44, STATIC approximately 0.13–0.27), without collapse. More plausible explanations are (1) CTX/STATIC information overlaps with CODE and graph message passing (CTX describes the same data flow as G3R DFG edges, and most STATIC facts are visible in the code text) and (2) SolidiFI performance is saturated under original names, preventing detection of small gains. Gate weight alone does not measure contribution. Effective contribution equals gate weight × projection norm. NS-P6c uses the existing N-B checkpoints for read-only diagnostics to distinguish these explanations.

**N-A weights.** The user explained that they personally deleted these weights to save space. Results are unaffected (see NS-P6c section 1).

**NS-P7 deferred.** S5–S8 would face the same saturated evaluation. I recommend establishing the evaluation criteria (view, non-SolidiFI endpoint, seed count and categories) before deciding whether to pursue LLM descriptions.

## 5P. NS-P6c review record (2026-11-08, Claude)

**Verified as correct**
- Inference-time removal. I recomputed fold-mean BF1 and change counts from removal_folds.csv for four tasks under four conditions (for example, reentrancy nodes code_only 97.5653 with 323/11806 changes, no_static 99.7155 with 10 changes), matching the report. Under full, predictions matched the sealed predictions for every identity (maximum probability error 0). Parameters were unchanged before and after inference. Setting presence bits to 0 instead of supplying zero vectors matches training-time modality dropout.
- Evaluating only S4g and separately listing S4 as missing was correct. S4 belongs to N-A, whose models were deleted. In NS-P6c, my inclusion of S4 was a wording error.
- The duplicate keyword error in report assembly occurred before writing. The v2 entry point checks equal sample counts on both sides before merging, and only reporting was repeated. This was appropriate. Parallel scheduling of CPU probes, preservation of the first run’s state and proof of item-by-item output equality were also appropriate.
- Codex’s interpretive caveats are accurate. Removal differs from ablation with retraining, gate weights alone do not measure contributions and probes give conditional descriptions.

**Correction required (NS-P6c2).** Computing redundancy probes over all nodes confounded results with node type recognition (K applies only to state declarations, L only to functions, etc.). CTX→STATIC follows by construction. See section 5.9c2.

**Conclusions currently supported (my assessment)**
1. Gating operates as intended mechanistically. The model uses CTX functionally. Removing CTX changes many predictions (115 reentrancy nodes). STATIC sees little use. Removing STATIC changes only 3–10 nodes or contracts. Its projection norm is only approximately 1/10–1/20 that of CODE (0.47–0.94 vs 7.0–10.6), accounting for 10%–18% of the norm.
2. Use does not imply incremental value. Removing CTX and STATIC together substantially worsens performance (reentrancy nodes 99.77→97.57), but S2 trained on CODE alone already achieves 99.83. This is characteristic of redundancy and substitutability. The model relied on CTX during training, yet training with CODE alone can achieve the same level.
3. A notable positive signal emerged in linear probes trained separately on non-SolidiFI nodes. STATIC outperformed CODE (reentrancy nodes AUC 0.973 vs 0.934, BF1 89.2 vs 87.1, access control nodes AUC 0.722 vs 0.580). Where names cannot directly reveal the answer, STATIC contains useful signal that the HGT model failed to exploit. Possible explanations are (a) 99.5% of training positives come from SolidiFI, for which original names and templates suffice for fitting, giving the model little incentive to use STATIC, and (b) STATIC is unnormalized by my design, producing projection norms far below those of CODE/CTX with LayerNorm. Both concern design choices, with no implementation error implied. The NS-P6c2 sensitivity analysis checks whether node type accounts for this signal.
4. NS-P7 (LLM descriptions) would add another text modality similar to CODE/CTX, which current evidence suggests would likely also be redundant. After NS-P6c2, I recommend first deciding on evaluation and training signals (anonymized view or non-SolidiFI endpoint, and scaling of STATIC), then reconsidering NS-P7.

## 5Q. NS-P6c2 review record (2026-11-08, Claude)

**Conclusion. Passed without need for correction.**

**Verification.** Populations were filtered by behavior_schema.applicable and facts.node_kind (aligned by row_key, file and code SHA). Proportions equal to 1 were computed within each population. The control contained only one-hot node types and syntax fields. Probe algorithms, folds, C grid and seed were unchanged. The signal_summary.csv file agreed with the report table.

**Conclusions from the diagnostic phase (NS-P6c + NS-P6c2)**
1. Restricting calculations to applicable nodes yielded a proportion of STATIC bits linearly predictable from CODE at AUC≥0.95 of 49%–63%, versus the NS-P6c estimate of 68%–78%. CODE exceeded the “node type + syntax” control by about 0.16 AUC on average. The groups hardest to predict from CODE were H (loops), D (guards), C (ordering), I, M and N. These facts depend on context outside the statement (preceding require, modifiers, CFG order, loop boundaries and contract summaries), precisely the information STATIC was designed to supply.
2. Restricting non-SolidiFI reentrancy nodes to statements/conditions strengthened the linear signal from STATIC (AUC 0.994 vs CODE 0.926, BF1 88.2 vs 86.1, CODE+STATIC 90.2). Note that these STATIC bits (external calls and state writes following calls) closely approximate the definition of reentrancy. Part of the strong signal directly encodes domain knowledge.
3. Access control. Across all nodes STATIC outperformed CODE (AUC 0.722 vs 0.580), but of 20 positive cases, 8 were function nodes. Restricting the analysis to statements/conditions (12 positives) brought all three inputs close to chance (AUC 0.52–0.59). Usable access control signal resides primarily in function-level summaries (group L), and the sample is very small.
4. Combined with N-A/N-B/NS-P6c, the findings indicate that STATIC contains information unavailable in CODE and associated with non-SolidiFI labels. The trained HGT makes little use of it (removal changes only 3–10 predictions, with projection norms approximately 1/8–1/19 of CODE’s). Two explanations require testing, the scale difference caused by unnormalized STATIC and the fact that 99.5% of training positives come from SolidiFI, which can be fitted through names/templates under original names.

**Next steps (pending user decision)**
- First option. Proceed as planned to NS-P7 (LLM descriptions, local pilot). Current evidence suggests that the added text modality will likely be as redundant as CODE/CTX.
- Second option (my recommendation). First run a small batch targeting STATIC, S2+STATIC (add LayerNorm or a learnable scale before STATIC projection) × G3R × 30 folds, approximately 1.5–2 hours. Preregister the non-SolidiFI stratum (32 positive reentrancy nodes) as a co-primary endpoint and also report overall BF1. If the user agrees to an anonymized view, add anonymized CODE + STATIC (STATIC is view-independent, anonymized CODE was encoded in NS-P2 and S0 can reuse 8H) to test whether STATIC contributes after removing the name shortcut.

## 5R. NS-P7 pilot review record (2026-11-08, Claude)

**Correct handling.** Generated outputs for all 50 functions (JSON retries 0, OOM 0, mean 4.8 seconds/function). The pilot failed the thresholds sealed in advance and stopped without lowering thresholds or rerunning with another model. Unknown facts were included in denominators without treating them as empty sets. The role criterion used a fixed denominator and disclosed recall. Backend CUDA libraries were installed in a separate directory without changing the original environment. The model and cache were excluded from Git. Codex correctly identified the access_check provenance error (guards should be self_condition). I checked the pilot_report threshold values against the code (llm_post.fact_sets, jaccard, role_agreement) and found them consistent with the report.

**Deficiencies in my design (preventing full attribution of pilot results to the model).** Subscript paths were not normalized (jaccard handled only “.”). The value_transfer and external_call categories overlapped, and the criterion omitted the external Boolean field. The template omitted definitions for reads/writes and the role of local assignment. The prompt omitted the contract name, obscuring errors in legacy constructor names. The judge_v1 specification contradicted itself and teacher text lacked security_note. Genuine model errors also occurred (local computations labeled state_update and summaries aligned with incorrect lines).

**Resolution.** Preserve the first pilot’s failure outcome. In NS-P7b, first seal the corrected metrics and template, then conduct a second pilot on a new, nonoverlapping sample under unchanged numerical thresholds. Recomputing the first pilot with corrected metrics serves only as a post hoc diagnostic. If the second pilot also fails, stop adjusting locally and move evaluation of the LLM approach to a server with a larger model (section 5.10, proposed and unimplemented item 8).

## 5S. NS-P7b review record (2026-11-08, Claude)

**Execution and code were correct.**
- llm_post_v2 normalizes subscript and member paths to root identifiers. Identifiers and environmental quantities within subscripts count as reads. Environmental values such as msg.sender and msg.value remain distinct, consistent with frozen L3 aliases (now→block.timestamp, etc.). Both sides use identical normalization. Unknown or malformed paths retain their original text without guessing. The primary external-call metric uses the external Boolean, with the union of roles as an auxiliary measure. The access_check source changed to the current statement’s self_condition (reusing llm_role_review.own_sender_condition). The gates retain the v1 thresholds and the rule including unknown cases in denominators, consistent with the plan.
- Post hoc recomputation of the first pilot produced both increases and decreases (buggy_48 declined from 0.667 to 0.5), showing that the correction did not uniformly inflate scores. The second sample had no overlap with the first by SHA of function bytes after comment removal. The template, metrics and plan were sealed before execution.
- I independently recomputed results using node_scores.csv. Of 150 statement targets, 114 were verifiable. Median fidelity was 1.0. The proportion scoring ≥0.5 was 105/114 = 92.1% among verifiable nodes and 105/150 = 70.0% among all targets, matching the report.

**Reasons the second pilot failed**
1. The criterion “proportion of all targets scoring ≥0.5 must be ≥80%” was unattainable in this sample. Static references were unknown for 35 targets (32 unsupported by DFG and 3 with node type other), and 1 line was missing. Even perfect performance on the remainder would yield at most 76.7%. This threshold design conflated static analysis coverage and LLM description quality in a single proportion. The user approved this conservative rule in NS-P7. When setting the threshold, I overlooked the upper bound imposed by coverage. Read/write fidelity was already high on nodes with references (92.1%).
2. Role classification is a genuine model weakness. External-call precision was 66.7% (the model classified the uninvoked `to.call.value(amount);` and `throw` as external calls). State-write precision was 70% (it labeled `return true`, `return a - b` and `uint free = 1` as state_update despite explicit instructions in template item 7).
3. For 1 declaration-only interface function, both outputs reached the 2048-token limit. This was recorded as a parsing failure. In future, skip units with neither statement targets nor a function body.
4. Template item 8, “calls to functions in the same contract are not external calls”, is inaccurate for `this.f()`, which is an external message call. This case was absent from the sample.

**Future threshold rules (seal before the next pilot).** Register coverage (proportion of verifiable targets) and quality (proportion of verifiable targets scoring ≥0.5) separately, with individual thresholds. Retain role precision ≥80%.

**Implications for NS-P8.** Student distillation in NS-P8 and N-C require teacher vectors for the full dataset, but full generation has not cleared acceptance. The user may choose among the following options.
- A. The user explicitly accepts the current quality. Run describe_v2 locally on the full dataset (approximately 6–10 hours), remove the role field from teacher text (use only summary and intent) and proceed to NS-P8. The report must disclose the pilot failure and its causes.
- B. Move the LLM approach to a server and repeat the pilot with a 7B-class or larger code model under the revised threshold rules above. Defer NS-P8.
- C (my recommendation). Suspend the LLM approach and first run the small STATIC batch in section 5.10, proposed and unimplemented items 1 and 2 (approximately 1.5–2 hours). STATIC is currently the only input showing nonredundant signal on non-SolidiFI data. By design, the LLM student can learn only from CTX+STATIC.

## 5T. NS-P7c review record (2026-11-08, Claude)

**Conclusion. Passed.** NS-P8a is next.

**Verification**
- The code agrees with the plan. teacher_text uses only summary and function_intent (intent alone for function nodes), excluding role. Presence requires successful parsing, a nonempty summary, no blacklist match (including the function intent blacklist) and no verified score <0.5. Cases with unknown static references remain present and are marked unverified. Function intent is always marked unverified. For each row, scatter checks the text SHA, agreement between the presence bit and text, and vector normalization. Row identities and order are checked individually against the complete text_v1 F3 population.
- Diagnostics. Ridge regression standardization, fitting and same-type means use only inner_train. The inner_val split selects alpha, and outer_test serves only for scoring. Signal probes retain the NS-P6c2 populations and logistic_probe. Missing teacher vectors are represented by a zero vector plus a presence bit, retaining difficult nodes.
- Execution. Of 4,485 unique prompts, 4,197 were ok, 4 parse_failed and 284 skipped_no_body. Generation took 7.45 hours of wall time. Reuse of second-pilot responses with identical templates, models and parameters (matching cache_key) was correct. Function body detection for constructor/modifier fragments added only a syntactic container, preserving prompt bytes. This was appropriate.

**Full-dataset quality (finalization/quality.json, read by stratum).** Among verifiable statements, the proportion with fidelity ≥0.5 was 86%–93%. However, role quality was substantially below the pilot level. Precision for state_update ranged from 0.54–0.78, and external precision in the non-SolidiFI portion of access_control_contract was only 0.28. This supports excluding role from teacher text for the 3B model. Similar errors may also appear in summary.

**Interpretation of diagnostics (my assessment)**
- Reconstructability. Ridge regression cosine similarity was 0.877–0.885, versus 0.816–0.830 for the same-node-type mean baseline. The bge embeddings have a strong common direction, inflating cosine similarity. Measured as “1 − cosine similarity”, CTX+STATIC eliminated only about one-third of the residual relative to the type mean. A substantial portion of teacher vectors is therefore not linearly predictable from CTX+STATIC. This is encouraging for S6 but also means that the student, designed to learn solely from CTX+STATIC, can capture at most the predictable portion.
- Non-SolidiFI signal. For reentrancy nodes, BF1 increased by +2.7 percentage points while AUC changed by −0.02. For access control nodes, AUC increased by +0.07 but BF1 was only about 6–7. The inconsistent directions and very small samples preclude treating these results as evidence of improvement. The NS-P8a contrast S6 − S4 will determine utility.

## 5U. NS-P8a (N-C1) review record (2026-11-09, Claude)

**Conclusion. Execution and data passed. Proceed to NS-P8b under the preregistered rules.**

**Verification**
- From N-A and N-C1 fold_metrics, I independently recomputed S4 and S6 fold means, paired differences, counts of improved/tied/declining folds across all four tasks, and pooled non-SolidiFI TP/FP/FN. All matched the report (reentrancy nodes S6−S4 = −0.0490 percentage points, 4/3/3, non-SolidiFI 25/7/7 → 26/8/6). The Wilcoxon statistic matched at 27. In the reporting environment, scipy 1.7.3 yielded p=0.959 (normal approximation for zero differences). The newer scipy in my environment yielded 1.0, with the same conclusion.
- nc1_init.merge_common requires the S6 state to strictly contain the complete S4 state. Only TEACHER norm/proj parameters under adapt_ws may be added. Shared tensors come bitwise from S4 initialization. When N-A initial state files are missing, reconstruct them according to init and verify the sealed digest. The batch_nc1 check requires S6 to add only the TEACHER modality to S4, derives dropout seeds by ntype and matches the device family and TF32 settings of N-A.
- Codex correctly narrowed my statement “the student cannot perform better” to “stop if the teacher provides no gain, without claiming a proof of impossibility”. Teacher performance does not strictly bound student performance.

**Interpretation of results (my assessment)**
- No gain on the primary task. Reentrancy nodes yielded S6 − S4 = −0.05 percentage points, p ≈ 0.96. Condition b triggered continuation, but it reflects only one corrected false negative accompanied by one additional false positive. At the last checkpoint, the direction reversed in the same subset (−2.44 percentage points). This is a very weak rationale for continuing.
- The only notable change occurred among non-SolidiFI access control nodes, with TP 2→5 and FP 10→4. The 3 newly detected positives came from incorrect_constructor_name1/2/3.sol, respectively. These files are near duplicates of the same pattern and should be treated as a single phenomenon rather than three independent observations. False negatives still account for 15/20.
- Each S6 model adds 848,640 parameters and has a different dropout random stream from S4. Consequently, S6 − S4 does not isolate the causal effect of teacher semantics.

**Next step.** Execute NS-P8b as preregistered (student + S5, only if S5 improves reentrancy nodes should S8 run). Expectations are low because the student receives only CTX+STATIC, and S6 provided no gain on the primary task. Focus on whether the student retains the changes in non-SolidiFI access control cases.

## 5V. NS-P8b (N-C2) review record (2026-11-09, Claude)

**Conclusion. Execution and data passed without need for correction. Proceed to NS-P9 (read-only aggregation).**

**Verification**
- From N-A, N-C1 and N-C2 fold_metrics, I independently recomputed best/last fold means for S4/S5/S6/S8 across all four tasks, three sets of paired differences and counts of improved/tied/declining folds. All results matched. Historical S4 (60 records) and S6 (60 records) entries were bitwise identical to the original batches.
- The primary reentrancy node comparison yielded S5 − S4 = +0.008145 percentage points (4/3/3), Wilcoxon zsplit p = 0.6456. S5 − S8 = +0.0605 (5/4/1), p = 0.1368. Holm-adjusted values were 0.6456 and 0.2737. The S8 criterion +0.0081 > 0 was met under the rule.
- Non-SolidiFI pooled TP/FP/FN and per-file counts of corrected/new errors (reentrancy nodes 6/5, access control nodes 11/0) matched the report. On reentrancy contracts, S5 achieved BF1 of 96.5517 in all five folds because each fold had exactly 1 misclassified contract (28/29). This was unrelated to model degradation.
- Code
  - student.py complies with section 4.8. Standardization and fitting use only nodes with a teacher present in inner_train. Early stopping uses only inner_val. Outer teacher data are used only to compute diagnostics after export. Permutation is restricted to nodes of the same type.
  - Most student runs completed all 30 epochs. Over the last 6 epochs, inner_val loss declined by only about 0.0005, indicating no material constraint from the cap.
  - nc2_init requires S5 to extend S4 strictly, permitting only STUDENT norm/proj as new parameters. S8 copies the entire S5 zero-step initial state and sets the adapter’s dropout identity to that of S5. Registration validation precedes replacement. Dropout masks depend only on seed and dimensions, so S5 and S8 differ only in student row ordering.
  - All 60 S5/S8 runs had effective_config identical to S6 for the same task and fold (S6 had already been checked in N-C1 against S4).
- All three user-approved adjustments were correct. Because 2 files cannot form three nonempty disjoint partitions, the test used 3 files. S8 and S5 shared initial values and starting random states so S5 − S8 reflects only permutation. Reuse of S4 carriers was verified bitwise.

**Explanation of results (my assessment, with evidence)**
1. **The student supplies no new information.** The student is a deterministic function of CTX+STATIC, both already inputs to S4. S5 can at most change how that information is represented, making S5 ≈ S4 an expected result. For reentrancy nodes, about 1 node per fold changed classification. The other 11,791 changes affected only probabilities.
2. **The student failed to learn precisely the teacher’s unique gains.** Cases detected uniquely by S6 (incorrect_constructor_name1/2/3, simple_dao) had S5 probabilities of 0.001, 0.002, 0.474 and 0.03. STATIC already includes is_constructor and name_case_only_differs_from_contract, yet S4 also missed these cases, indicating insufficient samples. The student trains on mean cosine similarity across all nodes, so these rare nodes contribute negligibly to the loss. Student cosine similarity was 0.896, only slightly above the node type mean (about 0.82).
3. **The task is saturated.** SolidiFI accounts for 91% of reentrancy nodes and 99.5% of positives. Every configuration had 0 FN on SolidiFI. The remaining differences involve only a dozen or so false positives and 7 non-SolidiFI false negatives. Of these, 6 were missed by S4/S5/S6/S8 with probabilities near 0 (etherbank, modifier_reentrancy, reentrancy_bonus, reentrancy_dao, spank_chain_payment ×2). These are systematic misses that changes to node features cannot remedy.
4. **A positive S5 − S8 does not establish student utility.** S8 effectively adds misaligned vectors from nodes of the same type (structured noise) to S4. The pattern S5 ≈ S4 > S8 shows only that misaligned vectors cause slight harm.
5. **The sole consistent change was in access control nodes.** Non-SolidiFI false positives fell from 10 to 0 for best and from 6 to 0 for last across 7 files. S8 had 7. TP remained 2/20, so this is not a recall gain and can only motivate a hypothesis.
6. **Contract-level results are difficult to interpret.** With approximately 28 contracts per fold, one contract corresponds to about 3.4 percentage points. Both −0.95 and −0.05 reflect changes involving individual contracts.

**Next step.** Revise NS-P9 to cover read-only aggregation and analysis of persistent false negatives (section 5.12, r29). The systematic misses in point 3 provide key evidence for choosing the next stage (edge semantics or labels).

## 5W. NS-P9 review record (2026-11-09, Claude)

**Conclusion. Execution and data passed without need for correction. I recommend running read-only NS-P9b before selecting the next stage.**

**Verification**
- Using fold_metrics from N-A, N-B, N-C1 and N-C2, I independently recomputed all cells in report sections 2 and 3 (240 best and 60 last). Equally weighted means ± sample SD matched the report character for character. Repeated records across batches showed no conflicts.
- The Holm table matched p_raw/p_adjusted in N-A report.json. The N-C1 and N-C2 figures matched my earlier verification.
- Non-SolidiFI pooled counts (S0o 20/11/12 and 0/3/20, S2 25/5/7 and 2/9/18) matched N-A pooled_oof. In the wide table of individual positives, S4/S5/S6/S8 probabilities were bitwise identical to the N-C2 paired table.
- I recomputed the set of nodes missed by all six configurations, identifying 6 for reentrancy and 15 for access control. The lists matched the report.
- Code. The summary_cases module aligns identities exactly through the AST, checks graph fingerprints before and after processing and computes training support from frozen labels and folds. The summary_edges module uses frozen materialize to distinguish original forward edges from G3R message directions. Node pairs for path queries were selected manually. I spot-checked the source code of the 6 reentrancy cases and found the selections reasonable.
- All three development failures (an extra field in auxiliary records, duplicate n field and auxiliary node row_key) concerned only integration of the aggregation code. Corrections were appropriate. Failure directories were retained, and model outputs remained untouched.

**I accept Codex’s corrections to my earlier inaccurate statements.**
- “All configurations have 0 FN on SolidiFI” is incorrect. For reentrancy, S0o had 4 in both best and last, and S6 had 2 in last. I checked only the N-C2 best results for S4/S5/S6/S8 and should not have generalized to all configurations.
- “One contract corresponds to about 3.4 percentage points” is approximately true only for accuracy. The BF1 change depends on whether the contract is an FP or FN.
- In NS-P9 I included S3m, but N-B never ran it. Codex correctly marked it as unexecuted without adding a training run.

**My additional assessment of persistent false negatives (with evidence)**
- Access control. Only phishable and mycontract were detected. Both involve `require(tx.origin == owner)`, resembling the injected SolidiFI tx.origin pattern (in 8B the non-learning identifier rule achieved 98.97 on this task). None of the 15 persistent false negatives had tx.origin in the STATIC bits. They involved unguarded owner writes, incorrect constructor names, unguarded selfdestruct and delegatecall. The report’s category (c), “relevant inputs present but few positives of the same type”, counts by node type (5–9 cases), underestimating the problem by failing to count by vulnerability pattern. A more likely mechanism is that almost all training positives exhibit the tx.origin pattern, so the model learns that pattern rather than unguarded authorization writes. Confirmation requires NS-P9b counts.
- Reentrancy. The etherbank 15759 case is a `throw;` on the same line, a by-product of projecting line-level labels. The call node itself was detected, so this false negative does not represent a missed attack. In reentrancy_dao 8315, the classic `call.value` pattern was missed despite call_then_write=true in facts. It occurs on a new_variable node, a rare type among positives. This agrees with NS-P6c, which found that the model barely uses STATIC. The spank_chain 12958 case is an ETH `.transfer` (2300 gas). Under the usual interpretation, reentrancy is difficult in this case, so the label itself merits scrutiny (record only, leave the label unchanged).
- Category (b) (missing relations, candidates for the edge semantics stage) comprises 5 cases. Reentrancy accounts for 2 (modifier execution and cross-function call effects) and access control for 3 (delegatecall storage context and array write aliasing). Even if edge semantics fully resolved these 5 cases, that would cover only about one-quarter of the 21 persistent false negatives.

**Next step.** Execute NS-P9b (section 5.12b, read-only, CPU). The user then selects the node baseline for the next stage.

## 5X. Comprehensive review of the NodeSem design (2026-11-09, Claude, at the user’s request)

**Scope.** The design in section 4 and completed N-A through N-C2 runs, code (adapter, init, carrier/FeatureSpec, text_view, encode/encode_ctx, ctx_fields, student, nc1/nc2_init and invocation of the benchmark_v2 trainer) and relevant records from DFG stages 8B–8H.

**Implementation. No errors identified.** Fusion operates as designed (concat equals the sum of modality projections plus one bias, gating uses presence bits and dropout seeds are deterministic). We verified new parameter initialization and pairing, adherence to student split rules and configuration consistency individually. Figures for each batch had already been independently recomputed from the source records. The issues concern the design.

**Issue 1 (critical). Under the original-name primary view, the primary endpoint chiefly measures recognition of SolidiFI injection names.**
- Evidence. In 8D, renaming injected identifiers only at test time while preserving token length reduced the original token model’s reentrancy node BF1 from about 96 to 60–68. Original-name CTX rows containing injection marker substrings accounted for 48.8% of reentrancy nodes and 38.7% of access control nodes (section 5I). The CTX [FUNC] field inserts the enclosing function signature (for example, `withdrawBalance_re_ent12()`) into every statement in the function, spreading the name signal to nodes whose own statements lack markers. Under the same graph and protocol, original-name S0o scored 99.62 on reentrancy nodes (10 folds totaling 51 errors), while anonymized 8H S0 scored 99.12 (120 errors).
- Consequence. The significant gains of S1o/S2 over S0o cannot be distinguished from improved extraction of injection names. Within approximately 16 steps, training loss fell to about 0.005, leaving little opportunity for name-independent signals such as STATIC. The current design also cannot exclude the possibility that some improvement on non-SolidiFI data (reentrancy S0o 20/11/12 → S2 25/5/7) arose from lexical similarities between real contracts and injected names.
- The original-name leakage control registered in section 4.12 was incomplete. The report cited only the semantic keyword baselines from 8H (tx.origin, .call.value, etc.) without recomputing the identifier rule baseline under the NodeSem protocol. I canceled the anonymized N-D verification in r29 because original names were already the primary view. This was my error. N-D was a leakage control in its own right, beyond its role as a secondary view.

**Issue 2 (important, inherited from the 8H protocol). Training performs only 10–30 parameter updates and stops near the learning rate peak.**
- Each epoch performs a single full-graph optimizer step. OneCycle schedules 50 steps, peaking near step 15. A patience of 7 combined with an absolute delta of 0.001 stops node tasks at epochs 18–37 (best usually at 12–28). Contract tasks often select best during warm-up (for example, epochs 7–10, with substantial validation loss fluctuations). The annealing phase is almost never executed.
- CrossEntropy is unweighted. Of 6,783 positive reentrancy nodes, only 32 are non-SolidiFI (0.47%). Their gradient contribution is negligible. Training gives the model no incentive to use features helpful for these nodes (NS-P6c2 found that STATIC achieved a linear AUC of 0.994 on non-SolidiFI reentrancy statements, above CODE’s 0.926, yet the model barely uses it).
- These conditions are identical across configurations, preserving fairness of comparisons. However, they limit the opportunity for any semantic feature to produce a detectable difference.

**Issue 3 (moderate). Feature redundancy and scale.**
- CTX, STATIC and the LLM teacher all draw content from the same facts, while G3R already supplies DFG information through edges. The describe_v2 procedure additionally asks the LLM to restate reads/writes/external.
- STATIC lacks LayerNorm (my rule) and scale compensation. Based on initialization, estimated standard deviations of modality projection outputs are about 1.15 for CODE and CTX and 0.30 for STATIC (mean of 17 active bits, 245-dimensional Xavier initialization). The gap largely persists over 10–30 updates, consistent with the NS-P6c post-training projection norm ratio of 1/8–1/19. This is a secondary factor.

**Issue 4 (moderate). The assumptions underlying the LLM and student designs were unmet.**
- The student is a function of CTX+STATIC. S5 contains no information beyond S4. Distillation is worthwhile only if the teacher (S6) first yields a gain. Because describe_v2 prohibits judgments and merely restates facts obtainable from static analysis, S6 itself was expected to provide little benefit.

**Implications for existing conclusions**
- Supported conclusions include implementation correctness and “Under original names, SolidiFI dominance and the current training protocol, CTX/STATIC/LLM provide no measurable gain.” The DFG conclusions from 8H (anonymized view) are unaffected.
- Unsupported claims include attributing S2/S1o gains to pretrained semantic knowledge or declaring node enhancement effective or ineffective on real vulnerabilities.

**Recommendations (pending user decision, not yet formulated as a Prompt)**
1. **Neutralize only injection markers and preserve all other original names.** Use the existing 8E/8G real-name substitution procedure to rewrite only identifiers generated by SolidiFI (including _re_ent, _txorigin, _intou, _TOD, _tmstmp and _unchk), leaving other original names unchanged. This respects the choice to use real names while removing tool-induced label signals. Under this view, rerun S0o/S2/S4 (G3R) as leakage controls and recompute the identifier rule baseline under the NodeSem protocol.
2. **Preregister a revised training protocol and apply it equally to all configurations on the server.** Use a complete OneCycle schedule (fixed epoch count, or relative delta and longer patience) and a source-weighted or stratified loss (increase weights for non-SolidiFI nodes). Comparing configurations after changing the protocol on the current local data constitutes post hoc selection and is exploratory only.
3. **Switch the primary endpoint to a cross-source endpoint with room for improvement** (non-SolidiFI or an external real-world dataset), preregistered for the server phase. The current 32/20 real positives have already been examined and are exploratory only.
4. **Features.** Add learnable scaling or group normalization to STATIC. Revise the LLM template to ask about information unavailable through static analysis (function intent and expected caller), or run the registered S7 as a leakage control.

## 6. Milestones

| Milestone | Includes | Output | When a user decision is needed |
|---|---|---|---|
| M1 | NS-P0 | RECON.md and empirical findings on the carrier integration point | If the integration point proves unsuitable |
| M2 | NS-P1–P4 | Feature pipeline, proof of S0 equivalence and CPU smoke tests | Prepare the nodesem environment and models (NS-P2 section 0) |
| M3 | NS-P5/5A | N-A results (primary endpoint) | Authorize N-A |
| M4 | NS-P6 | N-B ablations | Authorize N-B |
| M5 | NS-P7–P8 | LLM pilot and N-C | Prepare the LLM, confirm full execution after the pilot and authorize N-C |
| M6 | NS-P9 | Local phase summary and persistent false negative analysis (read-only) | Select the node baseline for the next stage |
| Later | Server | Formal multi-seed results | When to migrate |

Even if the LLM component is blocked, M3 and M4 (entirely independent of LLMs) suffice to support a complete methodological contribution to node enhancement. This includes ablations at four levels, learnable embeddings, pretrained code vectors, DFG context and static profiles, together with an analysis of complementarity with DFG.
