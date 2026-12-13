# NS-P8b — Student distillation by fold and N-C2 preparation report

Edited and executed by Codex on 2026-11-09 under PROMPTS.md r28 §§4.8, 5.1 and 5.11b.

**All 30/30 CPU students were trained, exported and accepted. Carriers and initial states at step zero are ready for 30 S5 and 30 conditional S8 jobs. The plan is sealed. Formal HGT training runs total 0, pending separate authorization for this batch.** Preparation is complete. The S5/S8 detection experiments are still pending.

## 1. Rationale for proceeding and scope of this round

N-C1 met preregistered continuation criterion (b). Pooled BF1 for non-SolidiFI reentrancy nodes increased by 0.6629 pp, although the overall mean difference across folds at the best checkpoint was −0.0490 pp, with p=0.9592 for the primary comparison. We retain this resource allocation decision. The limited evidence for continuing cannot establish that the teacher is consistently effective.

The primary input retains original names. The graph remains the frozen G3R (CG/CFG and incremental DFG information on the authors' HCG). No graphs were rebuilt, relations added, or labels or folds changed. The existing 256-dimensional CTX and 245-dimensional STATIC yield 501 student input dimensions. All 245 dimensions come from the sealed modality, with no new static bits. For HGT, S5 adds a 384-dimensional STUDENT vector and one presence bit to S4, increasing carrier width from 760 to 1145. S8 applies a fixed permutation to STUDENT alone. Neither LLM descriptions nor teacher vectors were regenerated.

Each task and outer fold has a separate CPU student. Dimension-wise standardized CTX is concatenated with STATIC. The network uses 501→512→384 dimensions, GELU and Dropout 0.1. AdamW uses lr=0.001, weight_decay=0.0001, batch size 1024, at most 30 epochs and patience 5. The best student is saved at the strict minimum of inner_val cosine loss. The sole loss is 1−cos. No role head, class labels or vulnerability predictions are used.

Training and early stopping use only nodes with teacher vectors in their respective file partitions. CTX means and population variances are estimated and saved using only eligible inner_train nodes, with scale set to 1 for zero variance. The student exports every node, including auxiliary nodes and nodes without teachers. All STUDENT presence bits are 1. The outer_test teacher vectors are used exclusively for diagnostics after best-student selection and vector export. They never inform fitting, early stopping or hyperparameter selection.

## 2. Student diagnostics and their distinction from vulnerability detection scores

|Task|Folds|Nodes exported per fold|Student outer cosine similarity, mean ± sample SD|Original ridge regression mean|Epoch range|
|---|---:|---:|---:|---:|---:|
|Access control contracts|5|13693|0.890789 ± 0.007542|0.878952|27–30|
|Access control nodes|10|7892|0.890985 ± 0.015278|0.877167|30–30|
|Reentrancy contracts|5|18610|0.888804 ± 0.009710|0.878424|30–30|
|Reentrancy nodes|10|12223|0.895862 ± 0.018435|0.885437|30–30|

The table reports equally weighted means and sample standard deviations across outer folds. The original ridge regression and student have identical node identity digests for inner_train, inner_val and outer_test in each fold. Ridge regression was neither rerun nor retuned for alpha. Eligible node counts refer to nodes with teacher vectors and do not measure positive vulnerability cases. For teacher node counts in training, early stopping and outer evaluation, best epochs, cosine similarities and timings by fold, see student_diagnostics.csv and each fold's diagnostics.json.

Students approximated the teacher more closely than ridge regression across all four tasks, gaining about 0.010–0.014 in cosine similarity. The embeddings also have high cosine similarity to their same-type means. A value of 0.89 cannot imply retention of 89% of vulnerability knowledge. This measure represents neither BF1 nor accuracy nor a detection gain on an independent test set.

Teacher vectors cover only nodes with valid descriptions, whereas student vectors cover all nodes. The subsequent S5−S6 contrast therefore includes differences in coverage and cannot isolate compression loss. S6 provides an empirical reference without defining a mathematical performance ceiling. We report a descriptive retention ratio only if S6−S4 is positive. For zero or negative differences, we report the percentage-point difference directly without interpreting the ratio.

## 3. Initialization, controls and execution rules

All 30 N-A S4 initial states at step zero remain verifiable. Shared S4 parameters are copied bit for bit. Deterministic reconstruction and the original digest criterion remain in place for missing states. Initialization from trained S4 or S6 is prohibited. S5 adds only STUDENT projection and normalization parameters generated from semantic seeds. S8 copies all initial parameters at step zero from the same fold of S5. Each payload binds its actual spec, and the tensor digests are identical.

S5/S8 share fit seeds and modality dropout randomization identifiers. The frozen run_core resets dropout on each invocation. Thus, after constructing S8, N-C2 sets only the adapter randomization identifier to that of S5 in the same fold. The actual S8 spec, vectors, carrier and checkpoint identity remain unchanged. Repeat forward passes and random-stream consistency tests passed. S5 and historical S4 still differ in modality count and random streams, so S5−S4 cannot isolate the causal contribution of teacher semantics.

The S8 permutation stays within task, fold and node type but can cross file partitions within the fold. This preserves the template definition without using labels. A full mapping is saved per fold, with no resampling to obtain favorable permutations.

The fixed order is reentrancy nodes (10 folds), access control nodes (10 folds), access control contracts (5 folds) and reentrancy contracts (5 folds). Once all 30 S5 jobs pass acceptance, the sole decision criterion is the equally weighted mean across folds of S5−S4 in outer BF1 at the best checkpoint for reentrancy nodes. Run all 30 S8 jobs only if this value strictly exceeds 0. Otherwise skip all of them. Neither a favorable fold nor the non-SolidiFI subset can trigger S8. Both the controller and direct worker enforce this criterion, with no unlimited automatic retries.

The primary two-sided Wilcoxon comparison is S5−S4 for reentrancy nodes. If S8 runs, apply Holm adjustment jointly to S5−S8 and S5−S4. Triggering S8 based on results remains exploratory selection, which Holm adjustment cannot remove. Report best and last, original labels and L-audit, fold means and pooled results, both vulnerabilities and both granularities separately. The requirement to align the 32/20 non-SolidiFI positives node by node remains unchanged.

## 4. Three user-approved adjustments

1. The template's 2 files cannot form three disjoint, nonempty partitions. Approval covered 3 files and 2 toy outer folds while retaining tests of all-node export, leakage prevention and bitwise determinism.
2. The feature manifest contributes to the original initialization seed. Independent initialization after permuting S8 would also change its parameters. The approved approach copies the full initial state at step zero and starting random state for training from S5 to S8, so only the ordering of student vectors changes in this control.
3. The user approved reuse of sealed S4 carriers and untrained model structures to reduce repeated parsing. Across four tasks, 8 bitwise checks compared full S5/S8 assembly with the fast path. In fold 1 of each task, 4 bitwise checks in total compared initial states of fresh models and reused structures. Each fold retains its own spec, carrier, initial state and proof. Each formal fit still uses a separate process.

The original student_plan and decisions remain unchanged. A separate preparation_decisions.json records the third adjustment. All sources and choices are retained without overwriting earlier N-A/N-C1 or 8H plans.

## 5. Costs and resources

|Item|New this round?|Recorded cost|
|---|---|---:|
|NS-P7c 3B generation across 4485 units, with 4197 successes, 4 parse failures and 284 skips for missing function bodies|No, existing results reused|7.4479 hours|
|BGE teacher encoding of 7960 distinct texts with bitwise agreement verified across two passes|No|30.69 seconds|
|Fitting 30 CPU students and diagnostics before export|Yes|289.23 seconds in total|
|Formal S5/S8 HGT fits|Pending authorization|0 runs|

Cumulative student time excludes most input SHA reads, carrier assembly and sealing of HGT initial states. It therefore understates total elapsed time for this round. Reuse does not erase historical LLM costs. This round incurred 0 LLM calls and teacher re-encodings.

HGT retains the local RTX3050 device family and the N-A/N-C1 TF32 settings. Rules for local_dev_v1 and stopping on OOM remain unchanged. Final experiments will use a separate batch on a server with sufficient GPU memory. The current 4 GiB limit applies only to local development. Results across devices will remain separate, with no automatic migration of just one side of a comparison.

## 6. Acceptance and stopping point

All 57 targeted tests passed. The full regression suite yielded 1320 NodeSem, 2653 DFG v2 and 223 legacy module passes, totaling 4196. Read-only 8H loading succeeded and 354 source files matched the effective revision. The original 375 N-C1 runtime source files remained unchanged. Tests passed for the label-free student input allowlist, invariance of training parameters under outer teacher/feature perturbations, rejection of outer-node injection, bitwise repeatability at the same seed, within-type permutations and the sole S8 criterion.

A separate read of 30 S5/S8 NPZ pairs and permutation maps confirmed unchanged node identities and presence bits throughout and strictly within-type vector permutations. All 60 prepared HGT initial states passed strict loading and tensor digest checks. Consistency checks passed for shared S4 parameters and full S5/S8 parameters across 30 pairs. Fixed inputs, schema and support counts matched S4. The original graph remained unchanged. Preparation/student failures totaled 0 and automatic retries totaled 0. There were no formal HGT fits or GPU initialization.

The new plan has SHA256 c5777ad85298f966d5127fc0667bb9175886cf49078348938776a6eda9a089ef. Runtime source bindings cover 388 files. The authorization template remains false. Neither execution_revision nor authorization exists. Work stopped here as required by §5.11b after planning, sealing and writing the authorization template. No new results yet establish whether S5 improves detection, whether S8 must run or how large the S5−S6 difference is.

See NS_P8B_README.md for commands. Full weights, vectors, carriers and evidence remain in WSL. Git includes only code, tests, documentation, compact diagnostics, plans and SHA indices, excluding large weights and feature caches. Detailed implementation records were synchronized with HANDOVER.md, training_changes_2026-10-07.md and PROGRESS.md.
