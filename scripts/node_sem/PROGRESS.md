# NodeSem implementation progress

## 2026-11-01 NS-P0 read-only investigation completed (modified by Codex)

**Inputs and scope.** The starting HEAD on node-sem was 489cebe29181bddbd9fa6170fc4498f082fc9ac7. The initial pull --ff-only origin node-sem returned Already up to date. Design Sections 1–4, shared context 5.1 and NS-P0 were read in full. Work covered investigation only, without prematurely creating NodeSemAdapter, feature or training modules or the NS-P1 test directory.

**Files added.** RECON.md, recon.json, recon/inputs.py, carrier_probe.py, text_ast.py, cfg.py and run.py. Appendices were added to the root HANDOVER and docs/training_changes_2026-10-07.md. The original DFG directory, HGT/tokenizer, graphs, features, labels, folds, initializations, plans and seals remain unchanged.

**Acceptance results**
- All 60/60 G0/G3R success receipts and SHA digests for 2137 distinct files covered the full 30 folds across four tasks. Each fold’s configuration, prepared initialization and receipt bindings agreed.
- The real reentrancy node G3R graph had 12223 nodes and 23703 edges. Changing dimensions from 512→600 increased construction time from 8.462→9.494 seconds and parameters from 5111012→5302500. Replacement, registration and temporary binding passed for 17 Linear(600,128) layers. A tampered manifest was correctly rejected.
- G0 with layers=0 passed node and contract forward, backward and gradient checks. Independent formulas agreed bitwise, with 0 optimizer updates and unchanged original graphs and parameters. A/B did not perform an actual 600-dimensional HGT forward pass. Full NodeSemAdapter verification remains outstanding.
- Anonymized text covered all original nodes across the four tasks (18312/12036/13432/7710). After comment removal, ERROR/MISSING remained 0 and executable tokens were unchanged. This establishes text and AST identity coverage only, without implying universal DDG support.
- The legacy→v2 CFG construction counts were 3135/3404, 1964/2045, 2797/3148 and 1859/1958. These measure CFG coverage rather than full RD support.

**Commands and results.** Runs used mando on CPU with PYTHONDONTWRITEBYTECODE=1, OMP/MKL thread counts of 2 and TREE_SITTER_LIB_DIR pointing to the existing linux-x86_64 library.
- python -B -m scripts.node_sem.recon.run passed all investigation assertions in 169.64 seconds. Detailed JSON includes code and input SHA digests and evidence by function and node.
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests yielded 2653 passes and 9 existing deprecation warnings in 171.91 seconds.
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py yielded 223 passes and 29 warnings in 4.16 seconds.
- The total was 2876 distinct tests with 0 failures or skips. All 5 new scripts passed Python 3.7 syntax checks. Regressions retained synthetic fixture training. No new fits on real data were launched.

**User approval and discrepancies.** The user explicitly approved investigation assertions and two existing regression suites for NS-P0, deferring the dedicated NodeSem tests directory to NS-P1. The original 8H plan.runtime differs from the effective runtime because of previously approved cache/resume revisions. Current _code_refs match runtime_resume_v2 and the original execution.load passed. All previous seals remain intact without additional exemptions. After automated review rejected torch.load for checkpoints, checks were limited to file SHA digests and nonexecuting ZIP/pickletools header inspection. No review was bypassed. Cross-references to state_sha256 agreed across JSON files. Tensor digests were not independently recalculated and the 60 models were not reloaded.

**Questions for the next stage, with no design changes yet**
1. Projector requires structural labels for AST identity while the feature allowlist excludes all labels. Clarify identity boundaries and perturbation checks.
2. No DATA_DEF_USE edge carries a variable name directly. M2 requires explicit binding to the existing L1 sidecar and 8G anonymization.
3. Dominance by an if/while condition does not establish that a guard passed. The current CFG lacks branch polarity and explicit require exceptional exits. NS-P3 should distinguish unknown cases.
Future configurations must also preserve layers=0 and avoid layers or default.

Resource projections for N-A/B/C/D were approximately 4.814/2.473/3.475/1.738 hours based solely on historical fit computation. They exclude feature encoding, LLM use, distillation, construction, acceptance and the new adapter and provide no runtime guarantee. Final experiments will use a server with sufficient GPU memory as arranged by the user. The RTX3050 4 GiB constraint applies only to local development.

Work ended after NS-P0 acceptance and a local NS-P0 commit. No automatic progression to NS-P1, formal training or GitHub push occurred.


## 2026-11-01 NS-P1 carrier and execution framework completed (modified by Codex)

Starting HEAD on node-sem was 27ea6617fd9fc81d9d60cf068122b8d8c996d930. The pull --ff-only operation found no new changes. Implementation followed a full reading of the r4 introduction and shared context. Additions included FeatureSpec, S0/S1 configurations, strict carriers, an adapter with one shared EmbeddingBag, model composition, deterministic initialization, SHA-restricted loading, an independent executor, CPU equivalence and revision entry points and tests. The original DFG, HGT, tokenizer, input graphs, anonymized features, labels, splits and 8H artifacts remained unchanged.

Under the r4 decisions, NS-Q1 permits only the frozen Projector to use structural labels for AST identity. NS-Q2 will obtain names from sealed L1 evidence and state and environment attributes through the 8G mapping. NS-Q3 will use lexical AST rules for guards. The latter two decisions were deferred. S0 retains its original 512-dimensional Linear layer. S1 uses a 513-dimensional carrier, one registered V×64 EmbeddingBag and per-type Linear(64,128) layers. Explicit layers=None/0 values are preserved.

User approvals
1. Use torch.load only for approved 8H initializations/checkpoints and sealed NodeSem files after checking SHA immediately before loading. Independent supplementary tensor_digest checks passed for 60/60 initializations in 7.25 seconds. The PyTorch 1.8 pickle risk was disclosed and the scope remained limited.
2. Separate input integrity from feature invariance in perturbation checks. The original manifest rejects a modified graph. Only the test manifest rebinds the graph fingerprint. Features, rows and source remain unchanged. Corrupted AST anchors still trigger rejection.
3. Because scheduler.anneal_func is a bound method, direct comparison across instances fails. Approval permitted verification of the same OneCycleLR class and function implementation while retaining bitwise checks elsewhere. The original failure, seal and 38 reentrancy CPU artifacts were preserved. Work resumed after separate acceptance_revision1 verification without retraining reentrancy.

Acceptance on actual inputs
- All 16 carrier combinations passed (four tasks × G0/G3R × S0/S1). The real reentrancy G3R S1 model used a vocabulary of 32100, 17 node types, 6190564 parameters and one embedding table with 2054400 parameters. The CPU forward pass produced finite outputs. No formal S1 training occurred.
- Full read-only acceptance passed for 60/60 historical S0 receipts in 76.90 seconds without retraining.
- The reentrancy node fold 0/G3R and access control contract fold 0/G0 checks ran for 2 epochs per entry point, totaling 4 short CPU fits. Initializations, inputs, dictionaries, nonfeature bindings, epoch losses, final and best/last parameters, Adam and scheduler numerical states and inner/outer predictions matched bitwise. Scheduler methods followed the approved identity check.
- Original/new construction times in seconds were 15.969/30.813 for reentrancy and 15.040/31.461 for access control. Only maximum_training_epochs changed to 2, with schedule_epochs still 50. Actual execution used CPU with no formal fits.
- Final results were 184 NodeSem, 2653 DFG v2 and 223 original regression passes, totaling 3060 distinct tests with 0 failures or skips. See NS_P1_REPORT and tests_revision1.json for commands and warnings. The final NodeSem suite had 4 warnings and the earlier suites had 9/29, all existing deprecations.

Engineering issues remain documented. Preparation failed because the specs directory was missing, with 0 sealed plans and 0 fits. The fix included regression coverage. Review also identified the need to create the fit parent directory explicitly, which was addressed before training. Numerical assertions remained strict and failure evidence was retained. All new production Python code remains within NodeSem. Read-only verification passed for the original 8H runtime_resume_v2.

Artifacts reside in artifacts/ns_p1_initial_digests, ns_p1_acceptance and ns_p1_equivalence. The final equivalence.json references acceptance_revision1/batch/plan.json. The initial batch/seal is archival only. See training_changes §72 for implementation and decisions and NS_P1_REPORT.md for an overview. Changes to the three records were append-only.

Scope limitations include pending M1/M2, teacher/student models, multimodal fusion, GPU validation and formal K-fold runs. Future use of F3 features with G0 requires an explicit profile row set. S0 equivalence provides no evidence of an S1 gain. The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. Artifacts remain in WSL. Work stopped after committing NS-P1 without automatically pushing or proceeding to NS-P2.


## 2026-11-01 NS-P1b runtime separation and S1 initial scale correction completed (modified by Codex)

The r5 shared context and review were read. Input was node-sem at 0b1152b. Fast-forward synchronization found no further changes. Additions included p1b_acceptance.py, test_runtime.py, test_p1b_acceptance.py and NS_P1B_REPORT. Changes affected __init__/execution/adapter/model/init and associated tests. Previous DFG/HGT/tokenizer, inputs and NS-P1/8H artifacts remained unchanged. See training_changes §73.

- RUNTIME_MODULES contains only 8 training modules. In the new nodesem-execution-v2 plan, execute strictly compares current code by default. The verify operation checks sealed bindings, the complete runtime in started, receipts and artifact SHA digests without requiring identical current NodeSem code. Version v1 supports verification only. S0 retains 8H verification. Version v2 adds an independent receipt seal for full receipt integrity.
- S1 adds a shared LayerNorm(64) for nonempty pooled rows only. Empty rows remain zero. Embeddings use N(0,1), pad 0, norm 1/0 and Linear still uses Xavier/0. The semantic random source remains unchanged. Initialization advances to v2. The original S0 512-dimensional Linear is unchanged.
- The user approved retaining label verification in frozen assembly. Diagnostic statistics, attention measures and the r5 threshold exclude labels and scores. In JSON, labels_read=false refers only to diagnostic computation. The full assembly call chain still includes label access. Approval was sealed before the scale check.
- On actual reentrancy node fold 0/G3R, global h0 standard deviations were S0 673.8923, r4 0.002196 and r5 0.459034. The r5 range across types was 0.433297–0.540383, meeting [0.05,5]. Multi-neighbor attention concentration was 88.8918%/0%/0%. The r4 first-layer standard deviation after normalization also approached 1, so scale alone cannot establish inability to learn. For r5, nonpadding embedding standard deviation was 0.999573 and the model had 6190692 parameters (r4 +128).
- Both S0 entry points ran 2 CPU epochs with bitwise equivalence, using the approved class and implementation comparison for scheduler methods. One S1 CPU epoch yielded finite losses. All 37 parameter tensors across the shared bag, normalization and 17 Linear types had finite nonzero gradients. Initial gcs/classify copying and best/last reload checks passed. Total execution comprised 3 fits, 5 epochs, 0 formal training runs and 0 GPU runs.
- Full read-only acceptance passed for 60 historical S0 results from acceptance_revision1. All 118 existing artifact SHA digests were unchanged. The interim progress_pending record remains available. See completed.json for final status.
- The tests yielded 198 NodeSem + 2653 DFG v2 + 223 original regression = 3074 passes with 0 failures or skips. The 4/9/29 warnings were existing deprecations. A new empty-row test initially failed because of rounding differences between batched and single-row Linear operations. The revised check uses identical shapes and retains bitwise assertions and failure evidence.

Commands used python -B -m pytest -q -p no:cacheprovider followed by each suite directory, and python -B -m scripts.node_sem.p1b_acceptance prepare/archive/scale/s0/smoke (run separately, all completed and protected against overwrite). See NS_P1B_REPORT.md and artifacts/ns_p1b for full commands and evidence.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. The server has yet to be deployed or tested. NS-P1b was committed locally without automatic push or progression to NS-P2. Formal S1 detection gains remain unevaluated.


## 2026-11-01 NS-P2 completed (corrected on 2026-11-02 in NS-P2b, modified by Codex)

This section replaces corrupted literal question marks. The original bytes were archived and surrounding text preserved verbatim. The figures below are historical NS-P2 acceptance results and do not represent NS-P2b reruns.

Additions include text_view.py, p2_acceptance.py, offline/asset_registry.py, offline/encode.py, offline/assets.json and its seal, the dependency lock and README, configs/S2.json, test_text_view.py, test_p2_acceptance.py and offline_checks.py. Changes covered carrier._aligned and the associated configuration tests. Model weights and NPZ files remain local and outside Git.

Text extraction uses compatible AST identities from frozen ProjectionView/Projector/node_code_view. The slices cover conditions for if/while, headers for for loops, signatures for functions/constructors/modifiers, headers for contracts/libraries/interfaces and full corresponding fragments for statements and structs. End nodes use placeholders and env_source uses environment keys. Whitespace is normalized. Corrupted anchors trigger rejection without guessing line numbers. Both original and anonymized views use the same slicing policy. Reversing renaming recovers identical original text.

carrier._aligned allows F0 and F3 to share a manifest covering the full F3 set. F0 omits only identity-verified auxiliary rows and preserves the exact original graph order otherwise. TOKEN_IDS/S0/S1 remain unchanged. CODE manifests include dtype/shape, row_key, file, source/code/vector SHA digests, presence, F0/F3 graph fingerprints and producer and asset references. Artifact or source digest mismatches trigger rejection. S2 registers only CODE/256/concat. Actual concat training is deferred to NS-P4.

Offline encoding uses frozen CodeT5 in eval/inference_mode, GPU fp16, float32 output, max_length=128 and batch_size=32. The model itself emits normalized 256-dimensional vectors. Distinct inputs are identified by model digest, length, pooling and text, then sorted by length for batching. GPU access uses the existing .training.lock to prevent overlap with training. DFG/HGT/tokenizer, graphs, labels, folds and training computations remain unchanged.

The user explicitly authorized Codex to create a separate nodesem environment and install dependencies, superseding the template’s requirement for user-managed setup. Model downloads were also authorized. Actual versions were Python 3.10.21, torch 2.6.0+cu118, CUDA runtime 11.8, transformers 4.46.3 and sentence-transformers 3.3.1. The local official snapshot was checked against individual file SHA digests. Installation and download records reside in artifacts/ns_p2/environment/. Large files reside in WSL on drive E. The mando environment remained unchanged.

During initial installation, pip detected the Python 3.10 user site and removed filelock 3.32.6, tqdm 4.70.1 and typing_extensions 4.16.0. Verified wheels restored all three original versions. Subsequent operations consistently used python -s/PYTHONNOUSERSITE=1. Activation of nodesem disables the user site, and the encoder refuses to run with it enabled. This side effect precludes claiming that the user environment was untouched. See installation_scope.json and restore_user_site2.log. When WSL networking was unstable, downloads used the existing Windows proxy. Truncation or incorrect digests precluded acceptance.

Cleanup removed only 8 duplicate installation or temporary files created during this work, totaling 161907029 bytes. The number of model or feature files removed was 0. No other user materials were deleted.

| model | revision |
| --- | --- |
| BAAI/bge-small-en-v1.5 | 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a |
| Salesforce/codet5p-110m-embedding | d9f3a534af4252f04b10cd9f78e05037542d10f6 |
| microsoft/unixcoder-base | 5604afdc964f6c53782a6813140ade5216b99006 |

Loading used local_files_only=True, with SHA verification also covering custom CodeT5 code files and weights loaded via weights_only=True. Only CodeT5 completed full encoding. UniXcoder masked mean pooling has unit tests but no full comparison. BGE is deferred to the teacher stage.

| task | F0 | env | F3 | header | full | signature | condition | placeholder | fallback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | 12036 | 187 | 12223 | 214 | 7614 | 2247 | 1089 | 1059 | 0 |
| access_control_node | 7710 | 182 | 7892 | 177 | 5074 | 2182 | 244 | 215 | 0 |
| reentrancy_contract | 18312 | 298 | 18610 | 543 | 11587 | 3981 | 1267 | 1232 | 0 |
| access_control_contract | 13432 | 261 | 13693 | 474 | 8730 | 3723 | 403 | 363 | 0 |

| task | view | rows | unique | dedup % | truncated | seconds | peak MiB | bitwise | max error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | original | 12223 | 2846 | 76.716 | 4 | 23.938 | 419.496 | True | 0.0 |
| reentrancy_node | anonymous | 12223 | 7223 | 40.906 | 3 | 28.778 | 392.980 | True | 0.0 |
| access_control_node | original | 7892 | 2567 | 67.473 | 4 | 16.761 | 380.050 | True | 0.0 |
| access_control_node | anonymous | 7892 | 5115 | 35.188 | 3 | 23.355 | 408.177 | True | 0.0 |
| reentrancy_contract | original | 18610 | 5636 | 69.715 | 4 | 28.952 | 418.792 | True | 0.0 |
| reentrancy_contract | anonymous | 18610 | 12014 | 35.443 | 3 | 40.036 | 372.825 | True | 0.0 |
| access_control_contract | original | 13693 | 4762 | 65.223 | 4 | 23.729 | 404.237 | True | 0.0 |
| access_control_contract | anonymous | 13693 | 9484 | 30.738 | 3 | 33.388 | 367.049 | True | 0.0 |

All 8 groups underwent two independent complete encodings with repeat_bitwise=true and maximum error 0. No optimizer update occurred. Rows exceeding max_length numbered 4/4/4/4 by task for the original-name view and 3/3/3/3 for the anonymized view. Truncation is a documented input limitation. Total wall time of 218.936 seconds covers the encoding workflow beyond kernel execution. PyTorch peak allocated memory of 367.049–419.496 MiB applies to offline encoding alone and cannot represent HGT memory requirements.

Historical tests totaled 3110 passes with 0 failures or skips. See validation.json for complete commands and warnings. Original NS-P2 carrier acceptance passed for 8 modality loads and 16 F0/F3 selection alignments. The 8H execution.load and _code_refs checks matched the approved runtime_resume_v2. Original commands, timings, warnings and log references appear in artifacts/ns_p2/validation.json as historical results. New tests and read-only verification are documented separately in the NS-P2B report, preserving the old JSON.

No HGT training occurred and no F1 or performance gain can be inferred. M2, concat, LLM and distillation remain unimplemented. Code node text derives from the existing AST and 8G file-level spelling bijection. This establishes neither Solidity semantic binding or compilation validity nor invariance to cross-file numbering.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB constraint applies only to local development. No server has been deployed or tested. See offline/README.md for reproduction commands. Existing inputs are read-only. New runs require fresh directories, and changes to a producer require feature regeneration. Do not modify an existing manifest to bypass verification.


## 2026-11-02 NS-P2 document encoding review and readable correction (modified by Codex)

In the preceding NS-P2 section dated 2026-11-01, ASCII question marks replaced the original Chinese. The historical paragraph was retained. This section and the readable NS_P2_REPORT.md revision supersede its wording. Corrupted sentences provide no evidence. Reproduction confirmed the mechanism. With PowerShell $OutputEncoding=us-ascii, the Chinese word meaning “Chinese” entered WSL through the pipe as 3f3f0d0a. The Git blob at f049d18e was also affected. Earlier checks confirmed byte identity but overlooked readability.

NS-P2 delivered text_view.py, p2_acceptance.py, offline assets and encoder, S2 configuration and tests. The carrier._aligned function supports selection of F0/F3 rows from the full F3 set. Four tasks × original/anonymized views produced 8 sets of text and float32/256 vectors, 52,418 rows per view and 104,836 rows in total. There were 0 extraction fallbacks, 24 producer perturbation checks and bitwise agreement across two encoding passes for all 8 groups. Total encoding wall time was 218.937 seconds. Maximum PyTorch peak allocated memory was 419.496 MiB. See the revised report and encoding_summary.csv for extraction distributions, deduplication rates and group timings.

The user had authorized creation of a separate nodesem environment. Versions, three model revisions, download SHA digests and restoration records for three user-site packages are preserved. The mando environment remained unchanged. Historical tests yielded 216 + 2653 + 223 + 18 = 3110 passes, 0 failures or skips and 42 warnings. The 8 modality, 16 alignment and 8H runtime checks passed. These figures describe earlier acceptance. Neither training nor the full test suite was rerun in this stage.

This review confirmed that 75 JSON/JSONL files parsed, 33 sealed reference SHA digests matched, 104,836 row identities and text SHA digests agreed and 8 vector file SHA digests matched. Anonymized numbering is fixed by file SHA, so identical text may differ across files. Identical text within the same source had 0 conflicts. The 19,746 groups of repeated node identities across tasks also had 0 conflicts. This limitation may affect numbering sensitivity and exact deduplication rates without establishing model degradation. The anonymization design was left intact.

Changes covered only the readable report, section 5.4 characters in the offline README, appendices to three documents and an independent audit in artifacts/ns_p2_review_20261102. Prior artifacts, plans, seals and code are intact. The original damaged report remains accessible at f049d18e. Writes used ASCII escapes and explicit UTF-8. Read-back checks covered Chinese content and unchanged files. See audit.json and correction_validation.json. NS-P2 included no HGT fit or F1 score. S2 concat is deferred to NS-P4. Final experiments will move to a server with sufficient GPU memory. The local 4 GiB limit applies only to development. This stage included no deployment, progression or automatic push.


## 2026-11-02 NS-P2b completed (modified by Codex)

The report in f049d18e contained 2,058 literal U+003F question marks and 0 Chinese characters. The NS-P2 sections of three historical records were also corrupted. A Windows PowerShell string script was piped through stdin to WSL Python using a command of the form `$s=@'…Python script…'@; $s | wsl.exe -d Ubuntu-22.04 -- python3 -`. The project did not retain the complete script, precluding verbatim reconstruction of the command. With the current $OutputEncoding=us-ascii, passing a string composed of U+4E2D/U+6587 to od through the same channel produced 3f3f0d0a, reproducing the substitution mechanism. Codex had previously checked only that local and Git bytes matched, overlooking readability of the Chinese text during acceptance.

This stage passed only ASCII payloads comprising JSON Unicode escapes or Base64 through the channel, decoded them in Python and wrote UTF-8 files. All revised Chinese text must also pass doc_check --expect-cjk. Decodability and matching hashes alone cannot verify content.

The user approved two recorded minimal adjustments. (1) A readable correction from the previous stage followed the corrupted section, so after archiving only that section was replaced, preserving both prefix and suffix verbatim. (2) English-only content cannot reveal whether a heading was intended to contain Chinese. The four Chinese documents in this stage therefore explicitly required --expect-cjk. Anonymization, model and feature designs remained unchanged.

Additions included doc_check.py, tests/test_doc_check.py, NS_P2B_REPORT.md and diagnostic, archival and acceptance records under artifacts/ns_p2b/. Production code and features remained frozen. RUNTIME_MODULES excludes doc_check. All 21 targeted tests passed. The four Chinese documents and newly written sections required --expect-cjk.

| task | split/shared | pairs | within mean | median | p05 | control mean | median | p05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | 735/841 | 75457 | 0.903835 | 0.912406 | 0.804697 | 0.601283 | 0.594306 | 0.381917 |
| access_control_node | 561/669 | 36939 | 0.922279 | 0.927494 | 0.848926 | 0.624942 | 0.635369 | 0.388834 |
| reentrancy_contract | 1155/1269 | 99042 | 0.902175 | 0.912087 | 0.799734 | 0.615706 | 0.612720 | 0.386796 |
| access_control_contract | 893/1005 | 60230 | 0.912641 | 0.921694 | 0.813855 | 0.637461 | 0.643771 | 0.405901 |

File-specific vN numbering broke vector identity, but mean similarity among variants of the same original statement remained higher than among controls with distinct original texts of the same type. This quantifies sensitivity to numbering without establishing any increase or decrease in detection F1 or justifying changes to the frozen r7 numbering decision. All original-name ceiling checks passed. Identical original texts yielded bitwise-identical vectors with cosine 1 up to floating-point rounding. No significance claim treats the many statement pairs as independent experiments.

Counts used the ASTs of frozen, fully anonymized source files and the original slice identities. Across all four tasks, 0 code names both lacked the vN form and fell outside the reserved list. Original re_ent/txorigin markers also yielded 0 matches. Ordinary words in string literals are reported separately. They are neither variable names nor anonymization failures and remain visible.

The documented examples data, number, min, max, sig, interfaceId and encodePacked do occur as identifiers in the actual grammar and satisfy reserved(name)=true. They retain their names because of the reserved list despite being identifiers. For example, data is preserved in parameter, call_argument and member_expression contexts, showing that spelling alone governs retention, even outside built-in bindings. This stage records the scope limitation of frozen 8G without changing it. See residual_names.json for task counts and grammar_type/parent_type.

| suite | passed | failed | skipped | warnings | seconds |
| --- | --- | --- | --- | --- | --- |
| node_sem | 237 | 0 | 0 | 4 | 6.313 |
| dfg_v2 | 2653 | 0 | 0 | 9 | 152.547 |
| legacy | 223 | 0 | 0 | 29 | 3.650 |

All 8 CODE manifests again passed source, implementation, asset and row-level vector checks via carrier.load_modality. Loading the 8H plan matched the effective runtime_resume_v2. No re-encoding, GPU use or access to score or prediction files occurred. See artifacts/ns_p2b/final_validation.json and doc_check.log for final integrity checks and document checks. Original archives and replacement byte boundaries appear in corrupted_docs/index.json and document_rewrite.json.

This stage included no training, GPU use or progression to NS-P3. Final experiments will use a server with sufficient GPU memory. The current 4 GiB limit applies only to local development. See NS_P2B_REPORT.md for the actual commands.


Precommit note. The generic `git diff --cached --check` flagged trailing spaces on blank context lines in the original `preexisting_document_edits.patch`. These spaces are part of the diff syntax. Only this historical archive was exempted from the trailing-space check to preserve the original bytes. Its SHA digest and staged bytes remained subject to strict checks. All other new code, readable documents and JSON passed staged formatting checks. The initial failure and restricted recheck are recorded in artifacts/ns_p2b/commit_validation.json. No algorithm or experimental output changed.


## 2026-11-02 NS-P3a original-name facts and semantic acceptance completed (modified by Codex)

Inputs were node-sem@e62d56e5 and PROMPTS r9. Following the user’s latest instructions, only original was used. The new extract function rejects anonymous. Historical 8H only locates fixed original graphs, source and evidence. Anonymized artifacts are retained read-only. Subsequent formal training must specify original-name configurations and an original-name S0 baseline without directly reusing anonymized 8H scores. See EXPERIMENT_POLICY.md for current policy. The old training entry point remains unchanged.

Additions included facts_schema/ast/guards/cfg/io/facts/acceptance/verify, 7 test groups, 38 handwritten Solidity fixtures and expectations, behavior_coverage.md and NS_P3A_REPORT. Implementation covered declaration identity binding, generic call, arithmetic, state, environment, guard and function context facts, exact projection, sealed evidence linking, semantic CFG ordering and K/L/M summaries. No graph nodes or edges were added and labels, features and HGT were unchanged. Absolute positions serve only internal identity checks and must remain outside features.

The user approved strict Boolean polarity, unique single-level arithmetic checks within a file, exact declaration table reconstruction from sealed full symbol IDs, unknown handling for amounts and mixed return processing, and authorization aggregation by verified identity for shared base declarations while preserving function and contract scopes. See training_changes §77 and decisions.json for choices and actual interfaces. Review corrected confirmed library calls misclassified as external, unknown modifiers counted as unprotected, unprojected state writes and inheritance completeness, and propagation of unknown ordering for ++/delete and unknown storage aliases. The frozen analyzer was not extended.

The final input directory is artifacts/facts_v1/accepted_attempt2/original, referenced by CURRENT.json. The former root original/ and initial smoke test remain as superseded. Fact counts for the four tasks were 18610/12223/13693/7892, totaling 52418 rows matching original-name text_v1 identities, order and source SHA digests. All 24681 full L1 identity lookups passed. Full CPU extraction took 183.048 seconds. Comparison against the initial draft found 1183 changed rows limited to authorization, completeness and unknown reasons. Nodes and actual dependencies remained unchanged.

The other five categories used 50 fixed source files, 2098 functions and 8016 rows, with 0 parsing failures or exceptions in 16.296 seconds. Source-only DFG/CFG facts remain unknown. This check excludes complete graph features for those categories and compiler validation. The high state unknown rate still reflects frozen L2 binding and alias limits and conservative function-wide propagation. Unknown cannot imply absence of vulnerabilities, reads, writes or protection.

Final tests yielded 496 NodeSem + 2653 DFG v2 + 223 original regressions = 3372 passes with 0 failures or skips and 42 existing deprecation warnings. See accepted_attempt2/final_tests.json for commands. Read-only verification passed for the effective 8H runtime and 22813 frozen files remained byte-identical. The runtime_closure/final_validation/verification.seal records bind inputs, full code dependencies and four outputs. See NS_P3A_REPORT for detailed coverage, denominators and remaining limitations.

No GPU use, training, encoding, solc compilation, CTX/STATIC generation or progression to NS-P3b occurred. The user plans final experiments on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development. The server has yet to be deployed. Changes were committed locally without automatic push. Three documents received append-only updates and UTF-8/CJK validation.

## 2026-11-02 NS-P3a2 refined state support and disjunctive guards completed (modified by Codex)

The original implementation propagated L2 nonstate name diagnostics such as require/assert/now to state unknown for an entire function. Gaps such as unprojected emit statements also propagated to entire K/L/M groups. This revision limits uncertainty by original AST role and position, uses the complete AST for nonstate summaries and includes all sealed L2 accesses in K, even unprojected accesses. Original graphs and read/write and DFG facts remain unchanged.

Additions included facts_state, facts_summary, facts_boolean and facts_revision_audit. Changes covered facts/schema/ast/guards, with new ii–nn oracle cases and precision/names tests. The schema advances to v1.1. Subsequent encoding must consume K/L/M unknown_fields individually. The user approved field-specific masking, adding order.status and diagnostic changes to permitted differences, and restricted Boolean token grouping. See training_changes §78, NS_P3A2_REPORT and decisions.json for decisions and rationale.

All 52,418 rows across four tasks in accepted_attempt3 passed row-level comparison, with 0 unauthorized changes. All 36 previous attempt2 files retained their SHA digests. State unknown counts for reentrancy contracts/nodes and access control contracts/nodes fell from 6627/4350/5947/3774 to 78/32/75/29 with denominators of 10067/6635/7858/4664 unchanged. Disjunctive guard counts were 14/14/23/16 and additional authorization declaration graph nodes numbered 2/2/4/4. Cross-task overlap precludes summing these counts as independent source samples. Previous per-row state diagnostic counts were retained, with refined causes recorded separately.

Final results were 587+2653+223=3463 passes, 0 failures or skips and 42 existing warnings. Name bijection checks passed for 44 oracle cases and sealed-layer comparisons passed for 6 cases. Smoke tests across the other five categories covered 50 sources, 2098 functions and 8016 rows with 0 exceptions. The facts_verify checks passed for 22813 frozen files and the effective 8H runtime. CURRENT points to attempt3. Earlier artifacts remain read-only. See the report for detailed tables, commands and limitations.

Production used original only, without reading anonymized features or scores or renaming the real corpus. No GPU use, training, compilation, M2/STATIC encoding or progression to NS-P3b occurred. There are no new F1 conclusions. Final experiments will use a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development and the server was not deployed during this stage. Three documents received append-only updates and UTF-8/CJK validation. Changes were committed locally without automatic push.

## 2026-11-02 NS-P3a3 conjunctions, throw, three-valued summaries and uncertainty targets completed (modified by Codex)

Inputs were node-sem@9c78d0e8 and PROMPTS r11. Review confirmed that positive-polarity && bypassed the adapter, throw entered state_name_missing, confirmed true/many values remained masked, unresolved names/aliases/assembly propagated excessively across contracts and dominator traversal assumed a root entry. This stage froze the original graphs, DFG/HGT/tokenizer, labels, folds and 8H, using original names on CPU.

Changes affected facts_boolean/guards/state/summary/cfg/schema, diagnostic integration in facts.py and strict stage-specific differences in facts_revision_audit. New files included facts_consistency, test_facts_corrections and eight oracle cases oo–vv for a total of 52. The user approved retaining valid existing equality pairs such as state_param/time_state_param to resolve an internal documentation conflict and extending the misparse criterion to array bases spanning Boolean operators. Under the initial criterion, 1 discrepancy per task in buggy_21 was archived. The extension yielded 0 differences for correctly grouped conditions. A msg.sender in a mapping index does not become a direct sender comparison.

In accepted_attempt4 the four tasks contained 18610/12223/13693/7892 rows, with 538/413/278/171 actual differences and 0 unauthorized differences. State unknown counts fell from 78/32/75/29 to 68/22/43/21, K from 410/299/139/86 to 105/85/33/15 and L from 68/29/65/26 to 52/18/52/18. M group counts were unchanged but some known bits were unmasked. See NS_P3A3_REPORT and precision_summary for denominators, field-level effects and source identity. In buggy_2/3, changeOwner was correctly identified as sender-guarded. The count of functions writing owner without protection fell from 2→1, leaving another unprotected function. No labels were corrected and no F1 conclusions were drawn.

Tests yielded 650 NodeSem + 2653 DFG v2 + 223 original regressions = 3526 passes, 0 failures or skips and 4+9+29 existing deprecation warnings. The three CPU pytest commands remained unchanged. Evidence from the first 26 targeted tests with 20 failures and 6 passes is preserved. The revised three-valued rules updated 3 earlier expectations and strengthened assertions for confirmed writes and fields remaining unknown. Source-only K unknowns were separated from sealed L2 checks to avoid fabricating evidence from source patterns. Smoke tests across five categories covered 50 files, 2098 functions and 8016 rows with 0 exceptions.

The facts_verify checks passed for 52,418 row identities, sources, text, SHA digests, implementations, schema, the effective 8H runtime and 22,813 frozen files. All 23 earlier attempt3 files retained their SHA digests. CURRENT was switched atomically after acceptance. The initial create-only refusal to overwrite CURRENT is preserved. Three documents received append-only updates and UTF-8/CJK checks. See training_changes §79 for implementation details and artifacts/ns_p3a3 for commands and failure and success receipts.

This remains a restricted static fact system. No GPU use, training, encoding, solc verification or progression to NS-P3b occurred. Final experiments will use a server with sufficient GPU memory arranged by the user. The local RTX3050 4 GiB limit applies only to development. No server was deployed during this stage. Changes were committed locally without automatic push.


## 2026-11-02 NS-P3b CTX/STATIC completed (modified by Codex)

Inputs were e77d42d3/PROMPTS r12. Shared §5.1 was read and the git pull DNS failure was recorded. Generation used original only, from accepted_attempt4 and text_v1. The user approved a separate encode_ctx, an exact temporary AST sidecar and level 8 length limiting that retains labels. The anonymous interface remains available without new anonymized artifacts. The masked view serves as a local CTX name control.

Additions included ctx_alignment/ctx_fields/static_profile/behavior_schema/p3_prepare/p3_acceptance, offline/encode_ctx/ctx_budget and 3 test groups. For K/L/M, unknown_fields controls field-level zeroing plus N, preserving confirmed information in unknown groups. Actual dimensions were STATIC 243, N 35 and S3/S4 514/758.

The four tasks contained 13693/7892/18610/12223 rows for AC contracts/nodes and reentrancy contracts/nodes. Each of 8 CTX datasets matched bitwise across two encodings with error 0, totaling 104836 vectors. The 4 STATIC datasets totaled 52418. Level 8 was needed only in the four masked sets, 1 occurrence each (261→256 after level seven, labels retained). The full masked scan found 0 residual identifiers. STATIC and text matched after renaming across 52 oracle cases. See stats.json and NS_P3B_REPORT for statistics, deduplication and timing.

The original encoding and regression processes disappeared without failure or completion evidence. The cause remains unknown. The user approved preserving the original state, reusing the first successful output and completing the remaining 7 in resume_attempt2. Testing was completed. The encoding_index links all 8 results without overwriting the original directory. Independent review corrected the named seal path. Corrections to the scanning vocabulary and temporary tampering fixtures are documented with strict assertions retained.

Tests yielded 727+2653+223+6=3609 passes, 0 failures or skips and 42 existing warnings. Verification covered 8 CTX, 4 STATIC and 4 previous CODE datasets. All 32 real assembly combinations passed. The effective 8H runtime/load and 22,813 frozen files matched. Original graphs, labels, folds, HGT, tokenizer, previous CODE and facts remain unchanged. CURRENT links the acceptance seal and index. See training_changes §80 for detailed choices, commands and failure records.

The checked_call summary was omitted from this stage’s table and remains unused. Local masking does not remove original-name CODE shortcuts. There was no HGT training, F1 evaluation, compilation or progression to NS-P4. Changes were committed locally without automatic push. The user plans final experiments on a server with sufficient GPU memory. The local RTX3050 4 GiB constraint applies only to development. No server was deployed during this stage.


## 2026-11-02 NodeSem NS-P3b2 completed (modified by Codex)

Following r13, two STATIC columns for checked operations and three-valued corrections for B/C/D increased dimensionality from 243→245. CTX function entries and parameter origins changed from unknown→entry. Original-name and locally masked views each had 52418 rows re-encoded. All 8 sets matched bitwise over two passes. Existing facts, graphs, labels, DFG, HGT, tokenizer and 8H remained unchanged. For the 4 tasks, helper counts were 214/103/271/105, with 0 unauthorized column or text differences.

Tests yielded 3628 passes and 42 existing warnings. All 32 real carrier combinations passed, with S3/S4=514/760. Previous CODE, the effective 8H runtime and 22813 frozen files passed verification. The new CURRENT points to ns_p3/attempt_b2 and prior artifacts remain intact. See training_changes §81 and NS_P3B2_REPORT for decisions, commands and failed fixtures. Of 468 remaining unknown FROM values for reentrancy, 439 reflected L1 fallback and 29 were loop updates without relative distances. None was arbitrarily labeled entry.

The primary view remains original. The masked view controls only CTX names. There was no HGT training, new F1 result or progression to NS-P4. Changes were committed locally without automatic push. Final experiments will use a server with sufficient GPU memory arranged by the user. The RTX3050 4 GiB limit is local only. The server remains untested.

Files included static_profile, behavior_schema, ctx_alignment, ctx_fields, p3_prepare and p3_acceptance. Additions included p3b2_acceptance and test_p3b2. Previous dimension and unknown-policy assertions were updated. Schema attributes govern keep_true/zero and exclusion of none. Entry values derive from exact projection metadata. The attempt_b2 directory contains source provenance, version SHA digests, fields, encodings, STATIC, column comparisons, truncation changes and checks of previous producer archives. No new design substitutions required approval. This stage incorporated checked_call only into STATIC and limited CTX strictly to entry replacements.


## 2026-11-03 NS-P4 fusion and single-epoch acceptance (modified by Codex)

Completed original-name fusion configurations S2/S3/S4/S4g/S4-noG, locally masked CTX controls S3m/S4m and registration of original-name S0o/S1o. Integration covers concat/gated fusion, missingness masks, modality dropout with local RNG and layers=0. Existing S0/S1 parameters and forward paths remain intact. STATIC retains the 245 dimensions from NS-P3b2. S3/S4 carriers have 514/760 dimensions.

The user approved separate acceptance checks for mathematical equivalence under floating-point arithmetic and bitwise determinism within the same implementation. Two single-epoch GPU probes were authorized after CPU acceptance. All 8 original-token bitwise checks passed across four tasks with G0/G3R. Reentrancy node S0o initializations matched 8H S0 bitwise. All 7 real reentrancy node fold 0 configurations passed single-epoch CPU checks with finite losses, nonzero projection gradients in each modality, matching shared initializations and matching predictions after best/last reload. Formal fits totaled 0.

GPU acceptance failed at this stage. S1o completed 1 training epoch and inner_val computation and saved best. The next resource check stopped execution when minimum free memory reached 88 MiB. Last checkpoint, final scoring and reload consistency checks remain pending. PyTorch peak allocated=1852.972 MiB and reserved=2074 MiB, with 3456 MiB free before launch. No OOM was recorded. S4 did not start under the rules and no retry occurred. The complete state and 111 samples are preserved. The gpu_stop_audit.json record verifies only that the stopping rule worked. GPU model acceptance remains outstanding.

Implementation and CPU acceptance are complete, while GPU resource constraints block full NS-P4 acceptance. Further verification requires explicit scheduling in an appropriate resource environment. This stage retained the thresholds and performed no automatic retries.


GPU resource probes accepted 0/2. S1o: min_free=88.0 MiB; stopped: MemoryGateError('Whole-card free memory below 100 MiB: 88.0 MiB'); S4: min_free=not run MiB;

Final tests yielded 784+2653+223=3660 passes, 0 failures or skips and 42 existing warnings. Failure records for the fixture list+tuple error and missing prepare directory were retained. The preparation error preceded fitting. A new attempt2 was created after correction. See NS_P4_REPORT and training_changes Section 82 for detailed files, approved choices, timings, memory, gradients, receipts and commands.

Original DFG/HGT/tokenizer, graphs, labels, splits and existing features remain unchanged. Single-epoch implementation checks provide no basis for claiming improvement. S4-noG disables only HGT message passing, while CTX/STATIC retain semantic information. S3m/S4m mask only local CTX and CODE retains original names. Formal original-name planning and baseline integration are deferred to NS-P5. Previous anonymized 8H results cannot serve as a paired original-name baseline. No automatic progression occurred.

Final experiments will use a server with sufficient GPU memory arranged by the user. The RTX3050 4 GiB limit applies only to local development. This stage included no server deployment or testing. Artifacts remain in the WSL worktree without extra copies on drive C. The three records received append-only updates, UTF-8/CJK checks and verification of prior prefix SHA digests. Changes were committed locally without automatic push.


## 2026-11-03 NS-P4b dropout correction and GPU acceptance (modified by Codex)

Execution followed PROMPTS r15 with input 48d83d1b. Adding ntype to the dropout seed preserved reproducibility within types, evaluation counters and the global RNG state. All 274 previous attempt2 files retained their SHA digests. The new entry point reuses the frozen fit procedure and step-zero initializations without changing DFG/HGT/tokenizer, original graphs, labels, features or splits. Only the new plan replaces the earlier 100 MiB stop threshold with a local_dev warning. Launch still requires ≥3000 MiB. Reserved memory above 1.25 times the corresponding 8H value triggers only a warning. Errors still halt execution.

The user approved a tensor-scale relative difference formula for logits, with elementwise differences separately reported. The first S3 attempt failed at step 0 before training because stage logging used create-only writes. JSONL appending was fixed and execution resumed in attempt3/resume2 with explicit approval. The original plan, failure and initializations remain intact. All 6 CPU and 6 node-level GPU single-epoch checks passed, covering shared initializations, modality gradients, best/last checkpoints and matching reloads on both scoring splits. S4/S4g passed both 1e-4 thresholds in GPU evaluation with TF32 temporarily disabled. The last_gates tensor resided on CPU and valid rows were normalized.

Contract GPU passed: 2; OOM: 0. Tests: 805+2653+223=3681 passed; 0 failed/skipped; 42 existing warnings.

See NS_P4B_REPORT.md, attempt3/resume2 and training_changes §83 for full resource differences, parameter counts, timings, raw records and commands. Historical resource CSV hashes matched original receipts. Read-only checks passed for 354 effective 8H source files and load. Free memory at launch cannot rule out other processes. Historical resource differences cannot isolate causal feature effects. These were informal 1-epoch functional checks only, without model selection or progression to NS-P5.

The primary view remains original. Local masking controls only CTX. Historical anonymized 8H scores cannot serve as paired original-name baselines. The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB constraint applies only to local development. This stage included no server deployment or testing. Three documents received append-only updates. WSL artifacts were not copied separately to drive C. Changes were committed locally without automatic push.


## TF32 diagnostics and second explicitly authorized resumption

During resumption 1, S1o/S2 GPU runs succeeded. S4 failed step-zero forward acceptance at default precision with maximum absolute difference 0.00106704235 and tensor-scale relative difference 0.000577034082. Training had not begun and the next five tasks remained unstarted. The user authorized independent diagnostics with 1 CPU and 3 GPU evaluations and no optimizer. Default GPU repetitions agreed bitwise. Disabling TF32 yielded absolute difference 8.34465027e-7 and relative difference 4.51261152e-7. Parameter digests remained unchanged and original TF32 settings were restored. Precision settings therefore appear to explain most of this discrepancy, without establishing bitwise equivalence for all CUDA operations.

The user initially selected “Stop” by mistake and then explicitly corrected the choice to “I clicked the wrong option. Proceed as you recommended.” Under this corrected authorization, the new resume2 plan preserved the earlier failure, plan/seal and exact previous driver sources. It reused 6 CPU and 2 GPU success receipts and continued only the remaining 6 GPU tasks. Both absolute and tensor-relative thresholds remained 1e-4, but acceptance now compared identical initializations during CPU evaluation and GPU evaluation with TF32 temporarily disabled. Default TF32 differences are reported separately. Default GPU precision did not pass this threshold. A finally block restored the original matmul/cudnn TF32 settings (both true) before training. The settings were rechecked after the complete fit. Training computations, parameters, seeds, model and data remained unchanged, with TF32 enabled for training.

The independent p4b_parity_diagnostic.py entry point never called the trainer. Parameters, the original plan and evidence remain available. Step-zero diagnostics and single-epoch fits were counted separately and excluded from new seed experiments. Diagnostic or fit errors still halt execution without automatic tolerance relaxation.


## 2026-11-03 NS-P5 completed and N-A original-name batch sealed (modified by Codex)

Inputs were node-sem@042c3c77/PROMPTS r16. Additions included batch_na.py, p5_prepare.py, test_batch_na.py and an independent batch_NA_v1. Original DFG/HGT/tokenizer, data, labels, folds, previous executor and features remained unchanged. The plan covered 240 tasks, 32 carrier sets and 240 independent step-zero initializations. All 32 fresh fold 1 groups matched parameter by parameter, 16 groups matched original tokens and CPU reload, SHA, schema and support checks all passed. Preparation took 52.6 minutes, with 0 training or GPU forward passes.

The user approved a local pilot, a separate server batch and verification before reusing untrained structures. S0o is the new original-name baseline. The 8H results serve only as step-zero anchors and historical references. S4 uses original-name CODE/CTX and STATIC 245. The explicit NS-P1b runtime boundary was retained, with 364 source files archived. The primary endpoint, Holm procedure, inner_val S* selection, 32/20 non-SolidiFI positives and mandatory error, OOF and resource reports were sealed. Wilson intervals apply to P/R, while BF1 is reported as a point estimate. G0+S4 includes DFG-derived features, precluding causal attribution exclusively to semantics.

Tests yielded 846+2653+223=3722 passes, 0 failures or skips and 42 existing deprecation warnings. The three shared CPU commands, exit codes and timings reside in ns_p5. Verification passed for the effective 354 8H sources and load, the previous 274 P4 files, original prefixes of three documents and doc_check. See NS_P5_REPORT and training_changes §84 for full decisions and commands.

The nominal fit estimate of 8.03–8.68 hours is an extrapolation rather than a measured ETA. The P4b contract S4 single-epoch run recorded a minimum of 44 MiB free. Errors still stop the entire batch. Final experiments will run on a server with sufficient GPU memory arranged by the user. The local 4 GiB limit applies only to development and the server remains untested. The authorization template is false. NS-P5A requires a separate formal worker binding. Restrictions on the legacy anonymized entry point remain intact. The local commit involved no automatic push or training. PT/NPZ files remain in WSL.


## 2026-11-03 NodeSem NS-P5A integration and pretraining checks in progress (modified by Codex, AI)

Under PROMPTS r18, additions include an original-name N-A worker, direct loading of sealed carriers, a serial controller with separate processes, and entry points for final statistics and attention analysis. Earlier plan/seal, initializations, graphs, features, DFG/HGT/tokenizer and trainer remain unchanged. The target is 240 jobs. Training remains incomplete.

The user approved running two formal pilots first and then completing the 40 primary comparison jobs. Only a confirmed external SIGTERM/SIGHUP permits one rerun from the same initialization after preserving the original state. Stop for any other error or interruption of unknown cause. decisions_P5A.json records the original decisions. See training_changes §85 for the implementation and commands. The formal configuration excludes the P4 override of 1 epoch.

Unit regression tests recorded 3759 passes, 0 failures/skips and 42 existing warnings. Verification of 32 carrier groups and 6 nonformal CPU fits continues. Formal GPU training has yet to start. The Windows machine is plugged in with automatic sleep and hibernation set to Never. Power settings were unchanged. Subsequent execution will run in the background under tmux, with status/progress records independent of the conversation and network.

The user plans to run final experiments on a server with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns development only. Local and server batches will remain separate without pooling or selection by performance. The server was neither deployed nor tested here. Original names are primary. Anonymized 8H provides only a step-zero anchor and historical reference, outside the paired comparison. Artifacts remain in WSL without additional copies on drive C.


## 2026-11-04 NS-P5A formal batch in progress (modified by Codex, AI)

All training prerequisites now pass. In 32/32 groups, sealed and freshly computed carriers matched bitwise, as did models initialized with the same seed. All 6/6 nonformal CPU equivalence fits passed. Unit regression tests recorded 3759 passes, 0 failures/skips and 42 existing warnings. This entry updates the earlier prelaunch status without altering the original text.

The formal run has a sealed execution_revision and separate authorization. The earlier plan/seal remains unchanged. Both formal pilots passed verification. Reentrancy node G3R/S4/fold0 took approximately 179.5 seconds over 22 epochs with at least 397 MiB free. Reentrancy contract G3R/S4/fold0 took approximately 218.2 seconds over 17 epochs with at least 74 MiB free. Reloading best/last reproduced both sets of predictions. Default TF32 remained enabled. Both pilots count toward the 240 fits. Under local_dev_v1, 74 MiB triggered memory_tight without an unauthorized configuration reduction or stop.

At this update, the controller has accepted 40/240 fits and is running reentrancy node G3R/S1o/fold9. See batch_NA_v1/controller_status.json for authoritative progress. The first 4 reentrancy node fits averaged about 162.66 seconds. Extrapolating to 10.84 hours for the batch provides only an early estimate, excluding 120 post-training attention evaluations. No completion time is guaranteed. No F1 aggregation occurs during training.

Training runs serially on one GPU in the nodesem-na-v1 tmux session, independently of the Codex session and network. The Windows machine is plugged in with AC sleep and hibernation set to Never. No settings were changed. Failures stop execution and preserve the current state. Only an approved, confirmed external SIGTERM/SIGHUP permits at most one rerun. No training failure has been recorded so far.

The new standalone finish_delivery.py writes NS_P5A_REPORT, appends three final records and commits an explicit list of small files locally only after controller completion and successful verification of 240 formal receipts, 120 attention results and all referenced SHA digests. It cannot initiate training, read interim F1 or push. delivery_revision separately records finalization source files and document prefixes. If the user subsequently changes documents, HEAD or the staging area, finalization refuses to commit automatically and retains results for review. The script operates outside formal computation and preserves the sealed runtime sources.

The final server experiment will use a separate batch on a device with sufficient GPU memory under the same preregistration. The RTX 3050 4 GiB constraint applies to current local development only. The two batches will remain separate without pooling or selective reporting. Original names are primary. Anonymous 8H serves only as historical reference and step-zero anchor. N-B, multiple seeds and server experiments are outside this stage. Artifacts remain in WSL with no additional copies on drive C.


## NS-P5A N-A complete (modified by Codex, AI)

<!-- NS-P5A_FINAL_DELIVERY_V1 -->

All 240/240 original-name formal fits and 120/120 G3R best-checkpoint attention evaluations passed verification. The two formal pilots counted toward the 240 without retraining. Bitwise comparisons of 32 carrier/model groups and 6 CPU equivalence fits passed. Unit regression tests recorded 3759 passes, 0 failures/skips and 42 existing warnings. Every formal configuration field matched the plan. All checkpoint/prediction reload and device/TF32 consistency checks passed.

For the primary endpoint, reentrancy node G3R, S4−S0o was +0.1474 percentage points, with 8/0/2 improved/tied/declined folds and Holm-adjusted p=0.0742188. Selection of S*=S2 used only inner_val. Reporting distinguishes best from last, fold means from OOF, and original labels from L-audit. See NS_P5A_REPORT.md and batch_NA_v1/reports for full tables, statistical limitations and commands.

The final server replication will use a separate batch under the same preregistration. The local 4 GiB constraint applies only to current development. Results will remain separate without pooling or selection by performance. No N-B run, multiple seeds, seven-category extension, server run or automatic push occurred.


## 2026-11-04 NS-P5A supplementary finalization checks (modified by Codex, AI)

All 240 formal fits and 120 attention evaluations completed with 0 failures, external interruptions or retries. The independent finalization script generated the report and final entries in three documents. The local commit stopped at git diff --cached --check because the frozen CSV uses standard CRLF and Git flags the final CR as trailing whitespace by default. The command-specific check git -c core.whitespace=cr-at-eol diff --cached --check passed. No CSV conversion, training or reporting code changes, changes to existing seals or result bytes, or retraining occurred. delivery_failure_295895.json and earlier logs were retained. delivery_recovery.json was written separately before the local commit was completed. There was no automatic push.

Interpretation. On G3R, S4 increased mean best BF1 relative to S0o by 1.6789/0.3284/0.1474/0.0076 percentage points for reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, respectively. The primary reentrancy node endpoint improved on 8 folds and declined on 2. Holm p=0.07421875 fails the adjusted significance criterion of 0.05. CODE-only S2 achieved 99.8265% on reentrancy nodes, exceeding the S4 score of 99.7721%. The reference S* selected by inner_val was also S2. The evidence therefore does not establish that joint CTX+STATIC augmentation outperforms CODE.

Pooled non-SolidiFI nodes are reported separately. For reentrancy, S0o→S4 changed TP 20→25, FP 11→7, FN 12→7 and BF1 63.49%→78.13%. Access control changed TP 0→2, FP 3→10, FN 20→18 and BF1 0%→12.5%, still missing 18/20 positives. Overall scores above 99% do not establish adequate performance on real-world source files. This stratum provides small-sample diagnostic evidence without independent replication. The preregistered primary best result stands even when last scores higher. At last, reentrancy node S4−S0o was -0.0326 percentage points, reversing the small positive change at best.


## 2026-11-04 NS-P6 preparation complete, 120 N-B jobs sealed (modified by Codex, AI)

Under PROMPTS r19 and the current original-name policy, additions comprise batch_nb.py, nb_history.py, p6_prepare.py, batch_nb_worker.py, batch_nb_controller.py and 42 targeted tests. The original N-A, DFG/HGT/tokenizer, graphs/labels/folds/features and training core remain unchanged. The user approved a separate N-B scheduler adapter. The overall S3−S2 comparison retains its historical descriptive status. New stratified and per-node analyses are labeled post hoc. The exact response is recorded.

S3/S4g/S4m on G3R and S4-noG on zero-layer G0 each cover 30 jobs, totaling 120. CPU reloads and SHA/digest checks passed for 16 carriers and 120 step-zero initializations. All 16 fresh-versus-reuse bitwise checks and 16 carrier fast-path equivalence checks passed. Preparation took 41.01 minutes. Read-only verification passed for 240 N-A receipts and artifacts and for the 354 frozen 8H sources and effective revision. The archive matched all 374 N-B source files.

Regression tests recorded 925+2653+223=3801 passes, 0 failures/skips and 42 existing warnings. See ns_p6_checks and NS_P6_REPORT for all three CPU commands and logs. S4m masks only CTX, retaining original CODE names. S4-noG disables message passing while retaining DFG-derived features, precluding interpretation as a fully DFG-free control. Initialization follows N-A, although new adapter parameters need not match numerically across specifications.

The separate plan/seal and authorization.template=false are saved. There have been 0 training runs and 0 GPU forward passes. PROMPTS §5.9 requires a pause for separate training authorization. Dedicated post-training aggregation, gating and attention integration belong to execution. N-B results remain pending. The estimated fit duration of approximately 4.93–9.25 hours derives solely from N-A and offers no measured guarantee.

The final experiment will use a separate server batch with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns development only. Keep results separate across devices. See training_changes §86 for decisions, commands and limitations and NS_P6_README for the entry point. The three documents received additions only. A local commit followed UTF-8 verification, without an automatic push. PT/NPZ files remain in WSL.


## 2026-11-05 Cleanup of earlier verification weights during authorized training (modified by Codex, AI)

The user explicitly requested selective removal of unneeded weights, limited to the previous N-A nonformal CPU checks. After checking completion of 6 short tests, 1/2-epoch histories, 12 checkpoint SHA digests and structured path references in N-A/N-B, individual unlink operations removed 984,787,764 bytes. No recursive directory deletion occurred. audit_before.json, deleted.jsonl and complete.json preserve the full inventory and deletion evidence.

All 240 formal N-A best checkpoints, the corresponding last checkpoints and 240 initializations were retained. N-B training, pretrained models and other artifacts were untouched. SHA digests for cpu_proof, all non-PT verification evidence, NA/NB plans and execution bindings remained unchanged. Removing the test weights precludes direct reload for the earlier short CPU checks. Historical verification outcomes and digests remain available.

Storage cleanup involved no algorithm changes, retraining or full regression run. Post-deletion checks covered file existence, retained file SHA digests and the active training heartbeat. doc_check ran after additions to three documents. After cleanup, N-B was running at 48/120 with no errors. Full fitting and dedicated reporting were still pending. This entry supplements the preparation record with the status following the user's earlier “train” authorization.


## 2026-11-05 Independent review of the N-A/N-B comparison design (modified by Codex, AI)

This review only evaluates and documents the design. It leaves the active N-B run, configuration, splits, training computations and earlier conclusions intact. Evidence includes completed N-A reports/report.json, NS_P5A_REPORT, both batches’ plan/spec and init.py/adapter.py. Selection used no interim N-B scores.

Assessment. The S0o original-input baseline, S1o simple learnable token baseline, S2 strong CODE-only baseline and S4 complete design each serve a distinct purpose. S3 separates conditional CTX and STATIC increments. S4g examines fusion. S4-noG tests the need for message passing. S4m diagnoses names locally within CTX. The main issues concern the roles and interpretation of comparisons more than the number of configurations. Crossing all variants with all graphs and tasks increases costs and need not be repeated mechanically. Retain every frozen fold and task in this batch.

Verified limitations. S2 has modality_dropout=0 and S3/S4 have 0.1. Thus S3−S2 changes both inputs and modality regularization and cannot isolate a causal effect of CTX. HGT and classifier initializations are shared, but seeds for new adapters include spec.digest. Common adapters need not match bitwise across configurations, warranting caution with small single-seed differences. S4-noG retains DFG-derived CTX/STATIC and removes only message passing. S4m masks only CTX and retains original CODE names, so it cannot establish name independence of the complete model. S4−S3 measures only the increment from adding STATIC with CTX already present. It tests neither STATIC alone nor its full interaction with CTX. There is no current need to add every combination automatically.

For N-A on G3R, differences in mean best BF1 for S4−S2 were −0.6371 percentage points for reentrancy contracts, −0.7333 for access control contracts, −0.0544 for reentrancy nodes and −0.0520 for access control nodes. These single-seed descriptions cannot establish that STATIC or CTX is harmful in itself. Reporting only S4 gains over S0o would overlook the strong S2 baseline. The primary endpoint S4−S0o had Holm p=0.07421875 and did not reach adjusted significance.

Complete the current 120 jobs and close further expansion. Focus on whether S2→S3→S4 and S4g yield consistent, interpretable benefits. Continue separating supplementary original-label metrics from L-audit, best from last and the two source strata. For server planning, distinguish primary results, component ablations and supplementary diagnostics first. Only if semantic attribution is required, request harmonization of the relevant regularization and shared adapter initializations, then seal a separate plan. Do not silently modify the current batch. Final selection must use inner_val. Iterative changes informed by the same outer results preclude claims of independent confirmation. Prioritize replication of a few key methods and more discriminating evaluation. New seeds, data or design changes require separate authorization.


## 2026-11-05 NS-P6 N-B completion report (modified by Codex, AI)

All 120/120 formal N-B results passed verification. Including 240 N-A references gives 360 results. New read-only best diagnostics totaled 90, including 30 S4g gating analyses. Additional training in this reporting stage totaled 0. All 3837 regression tests passed. The 354 frozen 8H sources remained unchanged. See scripts/node_sem/NS_P6_REPORT.md and batch_NB_v1/reports/ for detailed results, commands and limitations.

S3 gains over S2 were very small. S4 declined relative to S3 at best in all four tasks. Gating improvements were inconsistent. On reentrancy nodes, S4 improved by 1.5981 pp over the zero-layer version, with gains in all 10 folds. S4m showed small node-level gains and contract-level declines, which cannot establish superiority of full anonymization. Report best/last and the non-SolidiFI subset separately without reselection by outer scores. Retain the qualifications about dropout and adapter seed confounding. Further expansion is paused.

The sole formal failure involved GPU memory sampling on access control node S4m fold8. Separate authorization allowed one successful rerun from the same initialization. The original attempt and 115 preceding successes remain intact. Currently 480 formal N-A best/last checkpoints are missing for reasons yet to be determined. Receipts and non-weight artifact SHA checks passed. Metrics were recomputed from sealed predictions. N-A reloadability cannot currently be claimed. The earlier record of removing 12 CPU test weights cannot explain this absence. Verification passed for 240 formal N-B checkpoints.

The original plan, inputs and training computations remain intact. New analyses are sealed separately. The planned final server experiment retains a separate batch with sufficient GPU memory and no pooling with local results. This stage starts neither NS-P7 nor new training. There is no automatic push.

Added nb_finalize.py, nb_diagnostics.py, nb_reporting.py and tests/test_nb_analysis.py. After an additional historical weight audit failed, reporting followed the existing receipt SHA reference scope under §5.9. The old verify procedure was unchanged, no missing files were fabricated and the original failure was retained.

Supplement. Mean CODE gates for S4g ranged from 0.357 to 0.495, showing no general collapse to CODE-only. First-layer attention proportions for multiple neighbors were summarized consistently. The N-A portion uses historical summaries in read-only mode. Rechecking 360 training logs confirmed that best strictly minimized inner_val loss and checkpoint selection did not use outer F1. See item 12 in the completion section of NS_P6_REPORT for detailed tables.


## 2026-11-05 NS-P6c correction to weight provenance (modified by Codex, AI)

According to the user-provided explanation in PROMPTS.md r20 §5.9c, the user personally deleted the 480 formal N-A best.pt/last.pt files to save space. The earlier entry stating that the cause was unknown retains the facts available at that time. This entry documents the subsequently confirmed explanation without rewriting earlier text. The exact deletion time was not supplied and is left unspecified. N-A receipts, predictions and metrics retain SHA bindings. Weight deletion leaves the reported values unchanged. Attention diagnostics were completed and sealed before deletion. N-A models cannot currently be reloaded and require retraining in the server batch. batch_NB_v1/historical_weight_availability.json remains intact. The new explanation resides in artifacts/ns_p6c/na_checkpoint_note.json.


## 2026-11-08 NS-P6c complete (modified by Codex, AI)

The gating mechanism is active. Products of gate weights and projection norms were verified for each model. Joint removal of CTX and STATIC changed 476 outer predictions across four tasks, including 9 positive non-SolidiFI nodes. Decisions about using these inputs should consider task-specific intervention sensitivity in addition to gate weights. The figures below describe the linear predictability of STATIC from CODE/CTX and additional signals outside SolidiFI. They provide conditional descriptive evidence without establishing semantic causality. Counts of STATIC bits with mean fold AUC ≥0.95 relative to estimable bits were as follows. Reentrancy contracts had code 92/118, ctx 107/118. Access control contracts had code 84/119, ctx 99/119. Reentrancy nodes had code 89/115, ctx 103/115. Access control nodes had code 75/111, ctx 87/111. Outside SolidiFI, mean BF1 differences for CODE+STATIC relative to CODE were 2.1818 pp for reentrancy nodes (10/10 estimable folds) and -0.3968 pp for access control nodes (9/10 estimable folds). A small number of estimable folds cannot establish stable gains.

The 30 S4g best checkpoints completed 120 read-only forward passes. Full predictions were reproduced and SHA/state/binding and parameter consistency before and after execution were verified. Unavailable S4 weights were skipped as approved. Redundancy probes for four tasks and non-SolidiFI signal probes for both node tasks finished. Empty and single-class folds were explicitly marked without changing splits. Regression tests recorded 3853 passes with 42 existing warnings. The 354 frozen 8H sources were unchanged. See scripts/node_sem/NS_P6C_REPORT.md and artifacts/ns_p6c/ for new code, commands, fold-level results and limitations. Evidence records the three user-confirmed clarifications and the reason for deletion of N-A weights.

Additional HGT training totaled 0. NS-P7 did not start. No weights were deleted. The SHA index covers 120 successful N-B best checkpoints. The user plans a separate server batch with sufficient GPU memory. The local 4 GiB limit applies to development only. Results remain separate.


Report assembly revision (2026-11-08, Codex). The first reporting entry point raised a duplicate keyword error because metrics and prediction change statistics both included sample count n. The failure preceded summary output and did not affect evaluation or probes. The original entry point, plan/seal and finalization_binding remain intact. The v2 entry point checks equality of n before combining fields. New regression tests cover inconsistent sample sizes and unexpected field overlaps. Only report generation was repeated. No model or probe was rerun. See reporting_revision.json for the revision binding.


CPU scheduling revision. The user approved preserving the original attempt, reusing completed access control node fold0 and running the remaining 29 folds in parallel. The original plan/seal and p6c_core.logistic_probe remain unchanged. The feature cache matched bitwise, and tests confirmed item-by-item agreement between the scheduler entry point and original function. The earlier 4 serial CPU processes were terminated with explicit authorization. Results exclude incomplete intermediate computations. The table counts only completed C candidate fits included in the final report. See cpu_parallel_revision/ for the revision, original processes, file SHA digests and logs. This work involved neither repetition under a new seed nor resumed HGT training.


## 2026-11-08 NS-P6c2 complete (modified by Codex, AI)

Among applicable nodes, the counts of STATIC bits with CODE mean fold AUC ≥0.95 relative to estimable bits were 66/136 for access control contracts (48.53%, 136 eligible bits), 67/134 for access control nodes (50.00%, 137 eligible bits), 81/142 for reentrancy contracts (57.04%, 142 eligible bits) and 85/136 for reentrancy nodes (62.50%, 137 eligible bits). The three weakest semantic parent groups per task were ranked by the median of the mean fold AUCs of their bits. Reentrancy contracts had H=0.8214, D=0.8641, M=0.9001. Access control contracts had H=0.7761, I=0.8771, D=0.8787. Reentrancy nodes had H=0.8613, D=0.9023, I=0.9106. Access control nodes had H=0.8331, C=0.8678, D=0.8921. Low values cannot establish absence of this information in CODE. Nonestimable groups cannot be classified as unpredictable. Restricting the analysis to non-SolidiFI statement and condition nodes yielded the following contrasts. For reentrancy nodes, static minus code gave BF1 2.1429 pp and AUC 0.0681 (10/10 folds). For reentrancy nodes, code_static minus code gave BF1 4.1429 pp and AUC 0.0442 (10/10 folds). For access control nodes, static minus code gave BF1 -1.8519 pp and AUC 0.0485 (9/10 folds). For access control nodes, code_static minus code gave BF1 -1.0582 pp and AUC 0.0650 (9/10 folds). This small-sample, fixed-seed descriptive diagnostic cannot establish HGT gains or definitive causal effects.

Using schema.applicable corrected the node-type confounding of the earlier all-row probe. The CTX measure is now termed facts encoding fidelity. CPU diagnostics completed across 30 folds without loading or training HGT. Earlier graphs, features and NS-P6c results remain unchanged. All 3973 tests passed. See scripts/node_sem/NS_P6C2_REPORT.md and artifacts/ns_p6c2. Final experiments will use a separate server batch with sufficient GPU memory. Local GPU memory limits affect development only. NS-P7 remains deferred.


## 2026-11-08 NS-P7 pilot on 50 functions complete, acceptance threshold missed (modified by Codex, AI)

LLM prompt-layer a_k numbering was implemented over original-name sources. Graphs, CODE/CTX/STATIC, HGT, labels and splits remained unchanged. From 254 source SHA identities, 7,670 distinct functions yielded 4,485 distinct prompts. The fixed sample of 50 functions (26 outside SolidiFI, including 10 functions containing positives) ran locally on Qwen2.5-Coder-3B-Instruct Q4_K_M in approximately 242.35 seconds. JSON generation succeeded in 50/50 cases with 0 retries and 0 OOM events. Median faithfulness was 0.6667. The proportion ≥0.5 was 80/123=65.04%. Precision was 75% for external_call and 72.34% for state_update. The prespecified gate was missed. Full generation and subsequent teacher/student work stopped.

The user approved minimal backend installation, the role denominator and conservative handling of unknowns. Additions were confined to the nodesem backend and batch-specific CUDA libraries. Existing packages and mando remained unchanged. The original access_check diagnostic incorrectly used guards describing protected scope. The 0% result cannot be interpreted as recognition accuracy. See NS_P7_REPORT.md and the independent review record for the correction status. Final regressions recorded 3993 passes and 42 existing warnings. 8H and 354 frozen source files matched. See scripts/node_sem/NS_P7_REPORT.md and artifacts/llm_v1 for details. Final experiments still require a separate server batch with sufficient GPU memory. Local memory limits affect development only. NS-P8 did not start.


## 2026-11-08 NS-P7b second pilot on 50 functions (modified by Codex, AI)

The pilot missed the previously sealed threshold. Responses from the original 50 functions served only for post hoc diagnostics, preserving the first failure. The new seed=2 sample shared no source-function SHA identities with the first. Model, backend and inference settings were retained. Revised metrics address subscript reads, the external Boolean primary metric and self_condition. describe_v2 adds root variable conventions and contract headers. judge_v2 was registered only. See scripts/node_sem/NS_P7B_REPORT.md.

Final tests recorded 4033 passes. The earlier 256 artifacts and 354 frozen source files passed verification. No full generation, teacher encoding or training occurred. Final experiments still require a separate server batch with sufficient GPU memory. The local 4 GiB limit applies only to development.


## 2026-11-08 NS-P7c full run in progress (modified by Codex, AI)

Under PROMPTS r26 and the user's instruction to “continue the current training for now,” the existing NS-P7c batch is proceeding with the current grouped inner/outer splits, L-audit and original names as primary inputs. The GPU is performing describe_v2 inference with the frozen 3B LLM. No HGT or LLM parameter training is involved. Both pilot failures remain on record. The user elected to proceed with full execution after being informed.

Independent background generation runs under PID 718695. Follow-up controller PID 719581 waits for successful generation before serial postprocessing, BGE teacher vector encoding, CPU ridge and logistic regression diagnostics and reporting. Failure stops execution without automatic retry or entry into NS-P8a. Full results remain pending. No diagnostic scores are reported prematurely.

Regressions recorded 1190 NodeSem, 2653 DFG v2 and 223 earlier DDG/graph_utils passes, totaling 4066. Read-only 8H loading and verification of 354 frozen source files passed. The user approved the ridge alpha grid and integration of per-task teacher.npz/manifest files with an overall index. Final experiments will run as a separate server batch with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns current development only.


## 2026-11-08 NS-P7c complete (modified by Codex, AI)

Ridge regression cosine similarity versus the same-type mean was 0.8790 / 0.8181 for access_control_contract, 0.8772 / 0.8298 for access_control_node, 0.8784 / 0.8162 for reentrancy_contract and 0.8854 / 0.8254 for reentrancy_node. For access_control_node, STATIC+TEACHER−STATIC yielded BF1 1.4815 pp and AUC 0.0730. For reentrancy_node, STATIC+TEACHER−STATIC yielded BF1 2.7143 pp and AUC -0.0196.

Both pilot failures remain on record. Following the user's r26 decision, this stage completed full 3B describe_v2 generation, teacher vectors excluding role and the required CPU diagnostics. Neither HGT nor a student was trained. No judge ran and NS-P8a did not start. See scripts/node_sem/NS_P7C_REPORT.md. The user confirmed the ridge regression grid and per-task teacher artifact layout. Final experiments will use a separate server batch with sufficient GPU memory. The local 4 GiB limit applies to development only.


## 2026-11-08 NS-P8a N-C1 preparation and sealing complete (modified by Codex, AI)

Preparation covered 30 S6/G3R jobs (10 reentrancy node, 10 access control node, 5 access control contract and 5 reentrancy contract). The original-name S4 carrier gained a 384-dimensional TEACHER vector and a presence indicator, expanding from 760 to 1145 dimensions. All 30 N-A S4 step-zero initializations existed and passed SHA and digest checks. All shared parameters were copied and verified bitwise. Checks passed for 4 carrier groups, the fast path and freshly constructed structures. For the 60 deleted historical best/last checkpoints, only sealed predictions and receipts provide metric references. Reloadability cannot be claimed.

The user approved independent N-C1 integration reusing the frozen training core. Continuation conditions remain unchanged. Failure to meet them indicates only a preregistered resource stop, without establishing that a student could never perform better. All 4115 tests passed. 8H and 354 frozen sources remain unchanged. Formal training stands at 0/30 with authorization.template=false pending separate training authorization under PROMPTS §5.11. NS-P8b does not start automatically. See scripts/node_sem/NS_P8A_REPORT.md and NS_P8A_README.md for design details, decisions, limitations and commands.

The 30 historical S4 fits totaled approximately 1.60 hours. S6 remains unmeasured. Historical minimum free memory for reentrancy contracts was 44 MiB. Any OOM will halt execution under the original rules without computational adjustments. Final experiments will use a separate server batch with sufficient GPU memory. The local 4 GiB limitation applies only to current development. Results remain separate across devices. No automatic push occurs.

Added batch_nc1.py, nc1_history.py, nc1_init.py, p8a_prepare.py, batch_nc1_worker.py, batch_nc1_controller.py and tests/test_batch_nc1.py. The 49 new tests are included in the 1239 NodeSem tests, alongside 2653 DFG v2 tests and 223 legacy tests. The frozen HGT, DFG, labels, original plan and previous trainer remain unchanged.

Preparation artifacts include artifacts/batch_NC1_v1/plan.json, plan.seal.json, na_result_index.json, verification.json and its seal, preparation_audit.json, resource_estimate.json, regressions.json and local_artifact_index.json. Per-fold prepared directories contain 30 step-zero initializations and evidence for common parameters. All 30 used existing_NA_initial. Deterministic reconstruction was exercised only in regressions and never triggered on real data. Large carriers and weights remain in WSL outside Git.

Only NS-P8a preparation is complete. The 30 fits and final performance report remain pending. Further execution requires specific training authorization, a fresh power check and an independent execution_revision. Preserve the earlier false template. The report discloses the change in modality dropout seeds with the S6 spec, possible inaccuracies in teacher summaries and deletion of historical best/last weights.


## 2026-11-08 NS-P8a N-C1 authorized and launched in the background (modified by Codex, AI)

The user explicitly stated, “I authorize training. Running it in the background is fine.” The new execution_decisions, execution_revision and authorization bind the original 30-job plan/seal. The original authorization.template=false remains unchanged. Background controller PID 725002 runs serially in a separate WSL session with redirected logs and a single GPU lock. It has reached reentrancy node G3R/S6 fold0. This entry records launch status and establishes neither completion of the 30 jobs nor a performance conclusion.

Before launch, checks confirmed AC power, disabled sleep and hibernation, and approximately 3391 MiB free GPU memory. Windows power settings were unchanged. Training retains the frozen configuration and step-zero initialization. Errors such as OOM stop execution and preserve the attempt without automatic retry or NS-P8b launch. See scripts/node_sem/artifacts/batch_NC1_v1/controller_status.json for progress and runs/ for per-job logs and receipts. Formal server experiments still require a separate batch with adequate GPU memory. The local limit leaves this stage's computations unchanged.


## 2026-11-09 NS-P8a N-C1 complete (modified by Codex, AI)

All 30/30 S6 formal fits and receipts passed verification, with 0 failures and 0 retries. The 30 S4 references were read-only. All 60 S6 best/last checkpoints are intact. Total wall time was about 1 hour 46 minutes. Mean best BF1 differences across folds for S6−S4 were −0.0490 pp for reentrancy nodes (primary comparison p=0.9592), +0.1617 pp for access control nodes, −0.0638 pp for access control contracts and +0.6437 pp for reentrancy contracts.

A +0.6629 pp increase in pooled BF1 for non-SolidiFI reentrancy triggered the preregistered continuation condition. TP rose from 25 to 26 and FP from 7 to 8, while FN fell from 7 to 6. Total errors were unchanged. No stable gain can be claimed, and last declined by 2.4420 pp on this subset. Non-SolidiFI access control node BF1 rose from 12.50% to 34.48%, with TP 2→5 and FP 10→4, but 15/20 positives were still missed. All 32/20 positive examples were aligned individually by source SHA and node identity. The student stage did not start.

A read-only reporting entry point and 24 regression tests were added. The full suite recorded 4139 passes. All 375 runtime sources, earlier graphs, inputs and plans remain unchanged. UTF-8 checks of records continue. See scripts/node_sem/NS_P8A_REPORT.md and batch_NC1_v1/reports/ for full figures and limitations. Final experiments require a separate server batch with sufficient GPU memory and no pooling with local results. The original preparation report was archived intact. This stage used a local commit without automatically pushing or starting NS-P8b.


## 2026-11-09 NS-P8b N-C2 student and plan preparation complete (modified by Codex, AI)

All 30/30 CPU student distillations, all-node exports and diagnostics are complete. Per-fold carriers, step-zero initializations and plan/seal are frozen for 30 S5 and 30 conditional S8 jobs. Formal HGT fits total 0. The authorization template is false pending separate batch training authorization under PROMPTS §5.11b. The original-name view, S4/G3R and frozen labels, splits and configurations remain intact.

Mean outer student–teacher cosine similarities were 0.895862 for reentrancy nodes, 0.890985 for access control nodes, 0.890789 for access control contracts and 0.888804 for reentrancy contracts. Each was slightly higher than the original ridge regression value. These figures assess vector fit and cannot establish vulnerability detection gains. Student vectors exist for every node, whereas teacher vectors exist only where descriptions are valid. Subsequent S5/S6 differences therefore include a coverage change.

The user approved a 3-file, two-fold leakage prevention test, shared initial values and random starting states for S5/S8, and reuse of frozen S4 carriers and untrained structures after full verification. All 4196 regressions passed. The 354 frozen 8H and 375 original N-C1 source files remained unchanged. Failures totaled 0 and retries 0. Run all S8 jobs only if the equally weighted fold mean of S5−S4 at best for reentrancy nodes is >0. Otherwise skip all. See scripts/node_sem/NS_P8B_REPORT.md, NS_P8B_README.md and batch_NC2_v1.

Final experiments will use a separate server batch with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns development only. This stage initiates neither the next phase nor an automatic push.

Added student.py, student_artifacts.py, p8b_students.py, nc2_init.py, nc2_carrier.py, batch_nc2.py, p8b_prepare.py, batch_nc2_worker.py, batch_nc2_controller.py and nc2_gate.py, plus test_student.py/test_batch_nc2.py, the NS_P8B report and README. The test command was python -B -m pytest -q -p no:cacheprovider on CPU in mando, targeting scripts/node_sem/tests, scripts/DFG/dfg_v2/tests and scripts/DFG/tests tests/test_graph_utils.py separately. Logs reside in batch_NC2_v1/checks.


## 2026-11-09 NS-P8b N-C2 authorized and launched in the background (modified by Codex, AI)

The user explicitly replied, “I authorize execution.” New execution_decisions, execution_revision and authorization records bind the original plan/seal. The previous preparation authorization template remains false. Standalone WSL background controller PID 743872 starts with reentrancy node G3R/S5 fold0. This entry documents launch. Completion of the 30 jobs remains pending.

Run the 30 S5 jobs. After all pass verification, execute all 30 S8 jobs only if the equally weighted mean fold difference S5−S4 in reentrancy node best outer BF1 is strictly greater than 0. Otherwise skip all. Retain the original-name view, frozen initialization, graphs, splits and training configuration. Run serially on one GPU. Stop on error, preserve the state and do not retry automatically. See scripts/node_sem/artifacts/batch_NC2_v1/controller_status.json for status.

Before launch, checks confirmed AC power, disabled sleep and hibernation timeouts and 3514 MiB of free GPU memory. Windows settings were unchanged and no other programs were closed. Final experiments still require a separate server batch with sufficient GPU memory. The local 4 GiB limit applies to development only. Keep results separate across devices.


## 2026-11-09 NS-P8b N-C2 full training and aggregation complete (modified by Codex, AI)

All 60/60 formal fits passed verification (30 each for S5/S8), with 0 failures, 0 retries and approximately 3 hours 35 minutes of background wall time. The original-name G3R/L-audit comparison used 30 S4 and 30 S6 results as read-only references. Mean fold differences in best BF1 for S5−S4 were +0.008145 pp for reentrancy nodes, +0.177842 pp for access control nodes, −0.948617 pp for access control contracts and −0.045977 pp for reentrancy contracts. The primary comparison yielded Holm p=0.645603. The value for S5−S8 was 0.273677. There is no evidence of consistent improvement on the primary task.

At best on non-SolidiFI nodes, reentrancy TP remained at 25 while FP rose from 7 to 9, reducing BF1. Access control TP remained at 2/20 and FP fell from 10 to 0. The main benefit was fewer false positives, with 18/20 positives still missed. S5 did not retain the teacher's recall gain. Best and last differed in direction for some comparisons. See NS_P8B_REPORT.md and batch_NC2_v1/reports/ for complete tables, per-node changes and resources. The original preparation report was archived byte for byte.

Added read-only nc2_reporting.py and 21 reporting tests. All 4217 tests passed. Frozen 8H/N-C1/N-C2 source files and earlier plans remain intact. The 60 deleted historical S4 weights cannot be considered reloadable. Final experiments require a separate server batch with sufficient GPU memory. The local 4 GiB limit concerns development only. This stage stops without automatically starting another phase or pushing.


## 2026-11-09 NS-P9 local read-only NodeSem summary complete (modified by Codex, AI)

The summary covers 450 existing formal fits and 900 best/last fold records. The 660 repeated historical references matched source aggregates bitwise. No new training, formal inference, LLM execution or feature generation occurred. As approved by the user, S3m is marked as unrun and S4-noG retains its actual identity as G0 with zero HGT layers. See scripts/node_sem/NODESEM_REPORT.md for the report and scripts/node_sem/artifacts/summary_NS_v1/ for machine-readable tables and SHA digests.

All six configurations missed 6 positive HCG nodes for reentrancy and 15 for access control. Relative to S4, S5 removed 10 non-SolidiFI access control false positives while still missing 18/20 positives. Checks of all 21 cases covered source ASTs, STATIC/facts, label provenance, G3R message paths and training support by fold. Missing edges cannot explain every case. Some lack modifier or call effects, whereas others already include sensitive operations and state information. The preliminary classification establishes no causal conclusion and leaves labels intact.

For the original primary endpoint, S2 versus S0o had Holm p=0.03906, S4 versus S0o had p=0.07422 and S5 versus S4 had p=0.64560. Stable student gains remain unproven. The original family is retained without new tests. S0o/S2/S4/S5/S6 are candidates only for the next baseline, subject to user choice. Batch deliverables include records for three regression suites, frozen 8H/354 computation source files and UTF-8 checks.

Final experiments will run in a separate server batch with sufficient GPU memory. The current 4 GiB limit applies only to the local machine. N-A weights have been deleted, so only sealed predictions are referenced. This stage stops after a local commit without automatic push, training or relation extension.

Added summary.py, summary_cases.py, summary_edges.py, summary_report.py, tests/test_summary.py, NODESEM_REPORT.md and summary_NS_v1. The README lists formal commands and the artifact hierarchy. Tests comprised three CPU pytest suites in mando, doc_check and read-only execution.load/_code_refs verification. All three development failures integrating the new aggregator were retained. Successful sources were collection_attempt3/cases_attempt2. No SHA checks failed for earlier data. See training_changes Section 98 for detailed trade-offs, factual corrections, counts and costs.

Supplementary verification entry (Codex). Final regressions recorded 1353+2653+223=4229 passes, including 12 new NS-P9 tests. Independent summary_verify.py rechecked 899 sources (1,982,269,021 bytes), original node identities and folds, probabilities, earlier document prefixes and 354 frozen computation source files. The new verification entry point loaded no formal model. Forward passes in synthetic regressions do not count as additional formal experiments.
