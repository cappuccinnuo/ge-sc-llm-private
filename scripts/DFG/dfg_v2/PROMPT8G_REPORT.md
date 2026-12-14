# Prompt 8G: N-anon-s verification and preparation plan for 170 jobs

Work began on 2026-10-29. Acceptance checks were completed after interruption on 2026-10-30. Implementation and review by Codex. Branch: dfg-v2. Starting HEAD: 62b73866c2b8fa488a087cc1839255f2f232ed18.

**Preparation passed acceptance. Formal training remains unauthorized and has not run.** The original DDG, HGT, tokenizer, trainer, graphs, labels, historical folds and earlier results remain unchanged. The new view applies a within-file bijection to AST identifier spellings. It provides neither full Solidity name binding nor a guarantee of compilation equivalence.

## 1. Implementation and scope

Added benchmark_v2/{spelling_names,spelling_parity,prepare_spelling,spelling_probes,spelling_features,spelling_plan}.py and six test_prompt8g_* groups containing 83 tests. See [PROMPT8G_README.md](benchmark_v2/PROMPT8G_README.md) for operating instructions.

The latest PROMPTS.md §4.1 and §4.10h specify the following:
- Select only identifier nodes in the frozen grammar. Retain the 8F reserved-name table and fixed type rules. Leave strings, comments and other syntactic nodes intact.
- Determine a random permutation for each file from its source SHA. Within the file, every occurrence of a spelling receives the same vN. Distinct spellings remain distinct and existing vN spellings are avoided. Apply this rule across all roles and data sources.
- Rename even undeclared external members by spelling. The updated Prompt 8G explicitly specifies this rule. Complex binding was not independently extended.
- L1/L2/L3 reuse the original analyzers and corrected evidence normalization from 8F. Verification uses only in-memory code copies. Formal input graphs remain unchanged.
- Store new features separately. The new plan replaces only accepted feature references and inherits 8D grouped folds, labeling options, initialization, statistical methods and interpretation rules. The original 8F blocking result remains on record. This work does not constitute a fix to the 8F binder.

No alternative design was substituted, thresholds relaxed, seeds changed to select mappings or fallback samples removed. See training_changes §69 for implementation versions and approved historical decisions.

## 2. Corpus-wide renaming and dependence verification

| Category | Source identities | Distinct spelling mappings within files | Identifier replacements | Whole-file fallbacks |
|---|---:|---:|---:|---:|
| Reentrancy | 142 | 9,134 | 35,018 | 0 |
| Access control | 114 | 8,025 | 31,195 | 0 |
| Total | 256 | 17,159 | 66,213 | 0 |

All 256 originals and their renamed views had ERROR=0 and missing=0. AST types and topology matched. The set of byte replacements corresponded exactly to the selected identifiers. Reserved-name occurrence counts per file and substring counts for five keyword classes were unchanged.

| Task | Passing checks of archived/original/renamed L1–L3 facts, evidence and projections |
|---|---:|
| Reentrancy, contract | 142/142 |
| Reentrancy, node | 71/71 |
| Access control, contract | 114/114 |
| Access control, node | 57/57 |
| Total | 384/384 |

All 36 previously ambiguous synthetic nodes yielded unique rewritten text with unchanged exact AST candidate sets. This establishes consistent rewriting of identical text within one file. It neither identifies a unique originating declaration nor relies on nearest-line guessing.

Version metadata existed for 43 original source identities. Renamed copies relied solely on unchanged pragmas without borrowing compilation evidence bound to the original source SHA. All fact checks above still passed. No solc run occurred. Neither compilability of renamed code nor preservation of the external ABI is claimed.

## 3. Frozen naming probes

The table reports **pooled metrics for the P2 naming rule on SolidiFI nodes**, distinct from HGT training scores. The criterion remained a maximum of 5 percentage points above the all-positive baseline.

| Task/label | P2 Buggy-F1 (%) | All-positive BF1 (%) | Difference (pp) | Criterion |
|---|---:|---:|---:|---|
| Reentrancy/orig | 22.6488 | 75.0172 | −52.3684 | Passed |
| Reentrancy/C1 | 27.4663 | 76.5333 | −49.0670 | Passed |
| Access control/orig | 23.3663 | 58.2775 | −34.9112 | Passed |
| Access control/C1 | 24.2863 | 60.1381 | −35.8518 | Passed |

P3 achieved overall AUC **0.52610144 ≤ 0.60**. Task-specific AUCs were 0.53498158 for reentrancy and 0.51540331 for access control. The 10,347 name samples used frozen file and duplicate-group isolation with 5-fold logistic regression. Only 5 CPU diagnostic classifier fits were run. No formal HGT fit occurred.

| Role | Samples | Positives | Role-specific AUC within the same pooled OOF predictions |
|---|---:|---:|---:|
| function | 3,875 | 2,230 | 0.53023716 |
| local | 609 | 214 | 0.48257423 |
| parameter | 2,916 | 1,311 | 0.52364678 |
| state | 2,176 | 1,292 | 0.54144588 |
| event | 336 | 0 | Undefined, single class |
| field | 318 | 0 | Undefined, single class |
| modifier | 117 | 0 | Undefined, single class |

Role breakdowns required no additional classifier fits and used no role-specific thresholds. P2 prediction identities, fold memberships, confusion matrices and scores were independently verified and recomputed. Independent recalculation of P3 AUC using the Mann–Whitney rank formula agreed with the reported results.

Every node prediction from the keyword baseline matched the original view. SolidiFI orig/C1 BF1 was **85.0708/86.3672%** for reentrancy and **95.6238/97.8431%** for access control. Passing naming probes cannot rule out other shortcuts. Access control node results remain descriptive only. Keyword BF1 for non-SolidiFI original labels was 18.1269% for reentrancy and 14.2857% for access control.

## 4. Features and model interface

| Task | Original HCG nodes | Nodes with changed anonymized features |
|---|---:|---:|
| Reentrancy, contract | 18,312 | 17,101 |
| Reentrancy, node | 12,036 | 11,224 |
| Access control, contract | 13,432 | 12,766 |
| Access control, node | 7,710 | 7,436 |
| Total | 51,490 | 48,527 |

Re-encoding original code reproduced the original tokens bit for bit across all 51,490 rows. The two views produced 8 NPZ files containing 512-dimensional float32 tokenizer IDs from the frozen TokenEncoder. These are distinct from embeddings produced by a newly trained language model. env_source features remained unchanged. Checks passed for node, edge, label and source identities and row order.

The final complete model receipt is in model_proof_attempt2/. Four tasks × five profiles yielded 20 assembly checks and 28 CPU evaluation forward passes. For all four G0 instances, direct and identity-view logits were bitwise identical. All anonymized outputs were finite. Original untrained state_dict digests matched before and after. Formal HGT fits=0 and acceptance optimizer steps=0.

The first model_proof/ attempt lacked an overall receipt after session interruption. Records for three completed tasks (15 profiles, 21 documented forward passes) and the original logs were retained without overwriting or claiming completion. A full rerun used a new directory. Each earlier completed task record matched its new counterpart. The 28 passes refer only to the final complete receipt. They do not accumulate both attempts. No estimate was made for unrecorded work during interruption.

## 5. New plan and authorization limits

Artifact root: scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/.

- plan/plan.json, plan.seal.json, verification.json and acceptance_decision.json.
- plan/authorization_template.json records execution_authorized=false.
- Plan SHA256: be66792cbd43978588761393f354f1df89f1a181104bbee5d567252aae57536a.
- The formal workload remains five profiles × two vulnerability categories × (5 contract folds + 10 node folds) = 150, plus 20 G0P runs for the two node tasks, totaling 170. One proposed seed=1. The two labeling schemes are alternatives. The plan does not automatically run 170 fits for each.
- Protocol **dfg-v2-grouped-nested-v1** uses inner_train for updates, inner_val for early stopping and best selection, and outer_test for final scoring. Full fixed-graph forward passes are transductive. Node scores use the original HCG nodes. This protocol differs from legacy paper_kfold and provides no new external independent test.
- L-orig retains the authors’ labels. The default recommendation is L-audit, using C1 node labels and C2_include as the loss/metric mask. Nodes remain present and contract labels remain unchanged. Always report original-label results for all original nodes separately. The scheme is diagnostic and does not establish vulnerability ground truth.
- Shared parameter initialization, profile-specific Xavier scales, empty relations in G0P, statistical methods and the restriction of G* selection to inner_val are retained unchanged.

**This preparation plan is sealed. The legacy training CLI cannot run it directly.** The user must still choose the labeling scheme, seed count and execution environment. Then explicitly bind the anonymized features, label mask, grouped folds and G0P at runtime and create fresh step-zero initializations. Verify the executor before fitting. The old training code remained unchanged and no new command-line arguments were invented.

The sum of historical local median task durations was approximately **8.2791 hours**, excluding controller overhead. Anonymized features and grouped folds may change early stopping. This estimate neither measures nor guarantees new training duration. The user plans a full final experimental batch on a server with sufficient GPU memory. The local RTX3050 with 4 GiB limits development only. Server hardware and speed remain untested. Keep local and server results separate.

## 6. Tests, safeguards and cleanup

- The 83 additional tests were included in the full suite and counted once.
- Full v2: **2573 passed, 9 warnings**. Legacy DDG/graph utilities: **223 passed, 29 warnings**. Overall, **2796** distinct tests with 0 failures, errors or skips.
- Warnings arose from existing DGL distutils and NetworkX gpickle deprecations. The new probe test using frozen gpickle triggered one additional warning of the same type. Neither older code nor key assertions were changed to pass tests.
- Before additions, SHA digests matched for the 690 original tracked Python files and 4 documents. Three records received append-only changes and PROMPTS.md remained intact. All 322 earlier 8F archive files retained their SHA digests.
- final_review.py/.json/.log and individual *.command.json files preserve independent review, executed commands, environment, exit codes, durations and binding digests.
- Cleanup affected only this batch’s _test_tmp: 34,850 regular files and 1,090 temporary links totaling 354,114,729 bytes (337.71 MiB). Link targets were not followed for deletion. All formal features, logs, evidence of failures and interruptions, earlier artifacts and user files remain in the WSL project.

## 7. Outstanding work and interpretation limits

1. The 170 formal fits, executor integration, fresh runtime initializations and server acceptance checks remain outstanding. This phase stopped at authorization.
2. Fixed rules excluded 39 enum_value and 75 yul_identifier nodes. In 100 occurrences the same spelling also appeared in an ordinary identifier. These excluded nodes retained their original text, potentially differing from renamed references. The predefined syntactic scope does not cover all Solidity names.
3. Identical spellings in a file share anonymous names even across distinct declarations. This preserves spelling equality without recovering exact bindings. Strings, comments, reserved names, templates, node structure and file size may still provide cues.
4. Fact checks establish unchanged outputs only for the current restricted L1/L2/L3 analyzers. They establish neither full language semantics nor the correctness of vulnerability labels. Earlier 512/111 manual dependence reviews remain incomplete.
5. No new HGT F1 score exists for anonymized features. Naming probes cannot quantify a DFG improvement. Given the high access control keyword baseline, retain the preregistered descriptive interpretation.

This phase concluded with local commits under the shared context and no automatic push. See docs/training_changes_2026-10-07.md §69, HANDOVER.md and PROGRESS.md for detailed decisions and execution records.
