# Prompt 8H: executor integrated, first pilot complete, acceptance cache blocked (Codex)

Starting point: dfg-v2@39801a87. Batch: scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/. Authorization covers L-audit, N-anon-s, seed=[1], local execution under local_dev_v1 and 170 formal fits.

**Status at this entry: 1/170 formal fits complete. The first pilot passed full read-only verification, but the controller failed to create the acceptance cache. The entire batch stopped. No automatic retry occurred. The remaining 169 fits, including the second pilot, have not started. The complete matrix and final F1 statistics are unavailable.**

## 1. Implemented scope

Added a benchmark_v2 executor, protocol dispatch, L-audit supervision masks, checkpoint binding, three deep verification passes and fast input checks, G0P model adaptation, archive verification, acceptance tools, a complete matrix statistics entry point and tests. The original DDG/HGT/tokenizer and legacy training scripts remained unchanged. SHA digests matched all 703 original Python files. See training_changes §70 for a detailed file list and implementation choices.

Primary node supervision uses C1. A value of C2_include=false excludes nodes from direct loss, best selection and primary metrics, while retaining their participation in graph propagation. Auxiliary original-label results cover all original HCG nodes. Contract labels remain unchanged. G0P retains G0 nodes and features, adding only canonical relations with zero edges and no new env_source nodes.

## 2. Two approved adjustments

1. The old 8B.0 runtime manifest rejects any added Python file. The user approved read-only archive verification covering each historically bound source, input, amendment, seal and all 150 receipts. The new executor is sealed separately. The original entry point retains its strict checks.
2. Preparing initializations on the CPU was time-consuming. The user approved reuse of never-trained augmented profile structures after demonstrating bitwise agreement. G0 is created anew per fold. The unmodified initialize_family resets every parameter of the four augmented profiles. G0P is created anew per fold. Formal workers still run in independent processes and load their respective sealed initializations.

For actual reentrancy contract data, 3 folds × 5 profiles yielded 15 cases, with 5562 tensors and 74068122 parameter values matching the original fresh-per-fold reference bit for bit. Evidence is in acceptance/structure_reuse.json. Reference weights served only for comparison and were never loaded into the models being generated. The two interrupted CPU preparation attempts were preserved. Final output is in prepared_attempt3/.

## 3. Criteria and tests

- Archive verification passed for 150 earlier results.
- With original inputs, both old and new CPU paths ran for 2 epochs each. Loss, parameters, optimizer, scheduler and predictions matched bit for bit.
- The complete historical GPU run for reentrancy nodes on fold0 G0 reproduced the best epoch and every best/last classification.
- Numerical mask checks passed for all three splits of actual node data. The direct logit gradient at masked positions was 0. Changing their labels did not alter loss, selection or primary metrics.
- A one-epoch G0P CPU smoke test produced gradients of 0 for empty relations and unchanged parameters. The denominator result applies only to a single layer with identical inputs. It does not establish a fixed multiplier for final logits.
- The full v2 suite had 2614 passes and 9 existing warnings. Original regressions had 223 passes and 29 existing warnings. The total was 2837 distinct tests with 0 failures/skips. The 41 new targeted tests are included in the 2614.
- Regression checks confirmed that old and new training entry points share .training.lock to prevent concurrent GPU use across protocols.
- Records cover a missing CPU import during development and corrections involving temporary test directories and same-source fixtures. Key assertions were retained.

## 4. Formal plan and first pilot

A total of 170 step-zero initializations across 30 folds were generated. New plan SHA:

cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c

First formal fit: reentrancy_contract / fold0 / seed1 / G0. It completed 19 epochs, with best at epoch 12 (zero-based=11) and last at epoch 19 (zero-based=18). Reload checks matched for best/last on inner_val and outer_test. Neither OOM nor nonfinite values occurred. Full read-only verify_one passed again, as recorded in cache_failure_diagnosis.json.

Resources: peak allocated=1230.8384 MiB, peak reserved=1410 MiB, minimum device-wide free memory=400 MiB, memory_tight=false. The diagnostic JSON and final_result.json contain exact training times and raw resource evidence. No preliminary F1 aggregation is reported. A single pilot (1) cannot represent 170 results.

## 5. Cause and impact of the blocker

The new execution.fit_one retains the result.json written by the trainer while the resource sampler is still running. It writes final_result.json separately after the sampler exits. The legacy experiment/acceptance_cache.py::_dependencies always reads raw_samples_sha256 from result.json and also reads the adjacent completed memory_samples.jsonl. This produced two SHA digests for the same path, triggering Conflicting or changing dependency.

- Intermediate result record: b42367719a11c6dc88be383e0da78b7cd5cff6edbf0a5c35dbc0b64f4d44230a.
- Both final_result and the actual complete log: d37dcf6f805e1d4013f1dd25dde1f09d40dcc21707c6ae6f48a918e6d7c8bdd0.
- The defect concerns the new cache integration interface. DDG semantics, model gradients and numerical training behavior are unrelated.
- The worker wrote its success receipt and full acceptance passed. The controller failed before producing the overall pilots acceptance record or starting a second fit.
- Existing tests covered supervision, models, inputs and locking. The missing integration case was creation of the legacy cache after actual asynchronous resource sampling had finished.

The original plan/seal, result/final_result, sample logs, worker/controller logs, success receipt and stopped state were retained. Historical files were not overwritten. There was no independent rerun or change to frozen computational code.

## 6. Proposed correction awaiting approval

The following proposal was submitted to the user. Add only an 8H cache dependency adapter that reads final_result.json as the definitive resource record. Continue to verify all receipt files and the SHA of the original sample log. Preserve the legacy cache. Bind the old plan/seal and new adapter code through a separate runtime amendment, retaining the model, initial values, data and training rules. Add regression checks on the actual log interface and tests for rejection of tampering. After these pass, reuse the accepted first fit and continue with the remaining 169 jobs.

At the time of this entry, the correction and resumption await confirmation. No new runtime revision has been implemented, no earlier seal reissued and no first pilot retrained. Prompt 8H explicitly requires stopping after any failure and awaiting user confirmation.

## 7. Execution and outstanding work

Completed commands include acceptance archive/cpu/gpu, real_acceptance, initial_preparation, execution prepare and execution pilots. See benchmark_v2/PROMPT8H_README.md and orchestration.command.json for actual commands. The pilots command stopped at cache creation. Simply repeating the command cannot establish successful recovery.

Outstanding work includes the second formal pilot, the rest of the matrix, final 170/170 acceptance, G* selection, F1 and paired statistics, additional seeds, the five other categories and server training. L-audit remains a diagnostic label view without established ground truth. Existing limitations such as the incomplete 512/111 manual dependence checks remain.

Cleanup was confined to two reproducible temporary pytest trees from this batch, totaling 466323719 bytes (444.72 MiB). Important logs, weights, initializations and user files were preserved. Artifacts reside in WSL without an additional copy on drive C.

The user plans to run the final formal experiments on a server with sufficient GPU memory. The local RTX3050 with 4 GiB constrains development only. The cache consistency error caused the interruption. GPU memory was sufficient.


### 2026-10-30 Prompt 8H cache fix approved (AI editor: Codex)

The user approved correcting only cache integration and continuing the remaining 169 fits. The new 8H-specific acceptance_cache/runtime_amendment modules read final_result without modifying the intermediate result or legacy cache. Strict SHA verification of raw samples and cache inventory checks remain. Only the cache import and amendment metadata changed in execution. Numerical training was unchanged. The earlier plan/seal and first successful fit remain intact. The first result will be reused after sealing the independent amendment. Verification of the 35 actual dependency SHA digests and the unchanged directory passed. All 96 targeted/related tests and 223 earlier regressions passed. Full v2 regression testing is in progress. Approval and implementation evidence is in cache_fix_v1, with details in training_changes §70.11. Formal resumption awaits these checks. The final server arrangement is unchanged.


### 2026-10-30 Prompt 8H cache correction accepted and resumption authorized (AI editor: Codex)

The user explicitly authorized “fix cache integration and continue the remaining 169 fits.” The 96 targeted/related tests passed and are included in the full suite. Full v2 had 2632 passes and the original project 223, totaling 2855 distinct tests with 0 failures/skips. The corresponding 4/9/29 warnings were existing dependency or deprecation warnings. Complete logs and SHA digests are preserved in cache_fix_v1/equivalence_proof.json. Full verify_one on the first actual fit, creation of the final_result dependency cache and a subsequent cache hit all passed, with new_fits=0. The result was neither retrained nor modified.

Separate runtime_cache_fix_v1.json amendment SHA: 7a1e4ed3a280a40b881332ba0abbd01a5c9e5e3813c1c89c2b6660f4b37c0b22. The original plan SHA remains cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c. The original seal, cache and stopped state were preserved. The amendment permits only five integration/audit adjustments in execution.py and two new modules. The numerical loop, original model, data and initializations remain unchanged. Only the first listed successful receipt may omit the new amendment fields. Every subsequent fit must bind the amendment.

The next steps are pilots, then all, then reporting, run sequentially. Reuse the first reentrancy contract fold0 G0 result. Proceed to the remaining matrix after the second pilot, reentrancy node fold0 G3R, passes. The target is 170, of which 1 was complete at resumption. Resumption does not imply completion of 169 fits. New controller logs and status use resume_v1, preserving the old stop record. Stop on failure without automatic retry. Record progress only until full acceptance, without aggregating F1. Freeze Python files during execution. Do not push automatically.

The user’s final experiments remain scheduled for a server with sufficient GPU memory. This explicitly authorized batch runs locally under local_dev_v1. Keep results from the two environments separate.


Prompt 8H formal resumption progress (Codex, 2026-10-30): the independent amendment and code commit 00c731e6 are active. The first successful fit was reused in full, the second reentrancy node fold0 G3R pilot passed and acceptance/pilots.json was sealed. The controller entered the serial matrix of 170 jobs with 2 complete. This entry records startup progress only. The original orchestration_status preserves the failure history. New status is in orchestration_resume_v1_status.json. Cleanup also removed the reproducible temporary cache_fix_v1/_test_tmp tree for this batch, totaling 211615457 bytes (approximately 201.81 MiB), without following 600 symbolic links or deleting formal artifacts. See cleanup_test_tmp.json. Computational code remained unchanged during execution and no push occurred.


### 2026-10-30 Prompt 8H: preparing explicitly authorized recovery after external interruption (AI editor: Codex)

After learning that training was interrupted, the user explicitly requested “continue training.” All 71/170 completed fits (25 reentrancy contracts and 46 reentrancy nodes) passed full verify_one again. For job 72, reentrancy node fold7/G3, attempt_001 stopped at epoch 32 without a successful receipt. Windows recorded about 80 minutes of sleep. The last sample still showed 984 MiB free. No OOM event, Python exception or definite exit code was found. The cause of termination remains uncertain. Neither sleep nor GPU memory can be identified as the confirmed cause.

The current executor hardcodes attempt_001 and rejects any unfinished attempt. To implement the explicit resumption request, retry.py was added with minimal changes to attempt selection in execution, unique success receipt location in reporting, acceptance_cache dependencies and the runtime_amendment revision chain. The ASTs of the original numerical training try body and construct/binding_parts/prepared remain identical. The original trainer, DDG, HGT, tokenizer, features, labels, folds and initializations remain unchanged. The original attempt_001 and all paths remain in place without migration or overwriting. Only the designated failed job may restart from the sealed step-zero initialization as attempt_002. Reuse 71 successful results, leaving 99 formal results to generate. This neither resumes at epoch 32 nor introduces a new seed.

resume_v2 retains user authorization, 71 success receipts, all interrupted file SHA digests, 4 pre-change source files and the exact edit list. A separate runtime_resume_v2.json and seal will reference the original plan and the earlier cache amendment without resealing earlier files. If the new attempt fails, stop immediately without an automatic third attempt. All 80 targeted tests passed. Full regression testing continues. This entry does not establish that training has resumed. The final server arrangement with sufficient GPU memory stands. The current batch retains its local authorization.


Prompt 8H explicit recovery acceptance complete (Codex, 2026-10-30): the 80 targeted tests are included in 2653 full v2 tests. Together with 223 original regressions, 2876 distinct tests passed with 0 failures/skips. Existing dependency warnings numbered 4/9/29, respectively. All 71 previous successes passed full verification. Retry initialization SHA and tensor digest matched, optimizer_steps=0 and original fit_seed=1010007. Creation and reuse of the revised cache for actual prior results passed. runtime_resume_v2.json was sealed separately with SHA f18dd07d04d4cc00e5a232818a65febe6ea4d413e4e8e81d044504ae2e1d96b4. The original plan, cache amendment and seals are unchanged. The 21 new tests ensure only authorized attempt 002 can rerun and preserve the ASTs of the numerical training try body and construction/supervision binding functions. An independent session controller will reuse 71 results before rerunning job 72 and subsequent jobs. This entry does not imply that 99 fits have completed. See orchestration_resume_v2_status.json and full_matrix_resume_v2.log for progress.


Prompt 8H recovery controller addendum (Codex, 2026-10-30): after local commit 02db061c, the first recovery controller exited during read-only verification at 16/170. No new fit had started and attempt_002.start was absent. I concurrently cleaned the temporary tree of a completed pytest run. Legacy _code_refs uses rglob to traverse artifacts before filtering, so it encountered a removed directory and raised FileNotFoundError. This operational race was unrelated to numerical training or cache errors. The full_matrix_resume_v2.log and resume_v2/controller_scan_race.json records were preserved. Reverification confirmed that the 71 success receipts and all interrupted file SHA digests were unchanged. Runtime version verification passed.

Cleanup affected only resume_v2/_test_tmp, totaling 211184809 bytes (approximately 201.40 MiB). Only the 599 links were removed, without following their targets. Formal evidence and user files were preserved. Cleanup is complete and no directories will be removed during subsequent execution. The original runtime_resume_v2 amendment, plan and computational code are entirely unchanged. Under the “continue training” authorization, rerun read-only verification and proceed with the one unused attempt_002. Do not automatically retry any newly failed fit. New status and logs for the independent background process are orchestration_resume_v3_status.json and full_matrix_resume_v3.log. The previous v2 stop record remains intact. Here v3 identifies only the controller launch. Training still uses runtime_resume_v2.


Prompt 8H training resumed (Codex, 2026-10-30): after accepting 71 historical results for reuse, the orchestration_resume_v3 controller started job 72, reentrancy_node/fold7/seed1/G3, worker PID 1333914, output attempt_002. Its start record binds runtime_resume_v2 with the original fit_seed=1010007. The original attempt_001, its 32 epochs of history, best.pt and logs remain at their original paths. Background supervisor PID 1333862 runs in a separate session. The 99 remaining jobs run serially in the original matrix order, each in an independent process, stopping on failure. The revised computational integration was committed locally as 02db061c without a push. Neither code changes nor directory cleanup will occur during training. This entry confirms resumption only. Completion of all 170 jobs and final statistics require full acceptance.


## Final completion addendum: 2026-10-31 (Codex)

The following gives the final status of this batch. The preceding entries preserve the history of implementation, interruptions and recovery.

Completion: all 170/170 formal fits passed acceptance. The complete.json record has passed=true and orchestration_resume_v3_status.json has status=complete. Reporting finished. No benchmark_v2 / orchestration_resume processes were active at this check. Task totals were 25 reentrancy contract fits, 25 access control contract fits, 60 reentrancy node fits and 60 access control node fits. Node tasks included 10 G0P fits per category. The 71 earlier successes were reused read-only and 99 fits completed after resumption. Reentrancy node fold7/G3 used the authorized attempt_002 starting from the same sealed step-zero initialization, with the complete original attempt_001 preserved. Neither the 170 successful results nor the interrupted attempt should be counted as additional random-seed experiments.

Closeout added documentation and independent completion checks only. No changes were made to computational code, graphs, features, labels, splits, initializations, learning rates or early stopping. No retraining, seed substitution or result deletion occurred. The original plan/seal, runtime_cache_fix_v1 and runtime_resume_v2 are preserved. Training used 02db061c / runtime_resume_v2. The v3 designation concerns only the controller launch. Checks covered the SHA digests of all 170 success receipts and 16 summary artifacts, report bindings to plan/complete and every file digest from the earlier interruption. See prompt8h_v1/final_review_2026-10-31.json.

The primary protocol uses N-anon-s features, the L-audit node label view and frozen grouped nested splits. Inner training updates parameters, inner validation selects best and controls early stopping, and the outer partition is used only for scoring. Forward passes use the full fixed graph. Primary node metrics exclude C2_include=false and differ from F1 on distinct source lines. The orig-all results use original labels for all original HCG nodes and are reported separately. Contract labels remain unchanged. Outer evaluation is still cross-validation within the same dataset. Full-graph propagation is transductive. These results provide neither independent external testing nor proof of cross-project generalization. L-audit is diagnostic and does not establish a gold standard for actual vulnerabilities.

**Primary best results: equally weighted mean Buggy-F1 across folds (%)**

| Task | G0 | G1R | G2R | G3R | G3 | G0P |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy, contract | 93.6807 | 95.1111 | 95.0159 | 95.0159 | 95.1526 | — |
| Access control, contract | 91.0199 | 92.0589 | 92.0589 | 93.0075 | 93.0075 | — |
| Reentrancy, node | 98.0885 | 98.2683 | 99.1376 | 99.1246 | 98.9613 | 98.0312 |
| Access control, node | 97.7105 | 97.7369 | 98.2142 | 98.3536 | 98.1856 | 97.5643 |

G0 is the original HCG baseline from this batch under the same anonymized features, grouped splits and labeling protocol. These values were not copied from a paper. Selection of best strictly minimizes inner validation loss without maximizing outer F1.

Paired BF1 differences for G3R−G0 in percentage points: reentrancy contracts +1.3352 (2 improved/2 tied/1 declined), access control contracts +1.9876 (2 improved/3 tied/0 declined), reentrancy nodes +1.0361 (10 improved/0 tied/0 declined) and access control nodes +0.6431 (9 improved/1 tied/0 declined). Report the 5 contract folds descriptively without significance claims. The prespecified primary endpoint remains G3R−G0 for reentrancy nodes. Differences had a sample standard deviation of 0.6317 percentage points, fold bootstrap interval [0.6815,1.4253], two-sided Wilcoxon raw p=0.001953125 and Holm-adjusted p=0.0078125 across four comparisons. Only one seed was used and cross-validation folds share training data. These statistics cannot estimate independent-seed variance. Node counts cannot inflate the number of independent experiments.

The prespecified inner validation rule, weighting tasks and folds equally, selected G3 as G* (95.0935). No outer metrics informed selection. G* and the primary endpoint G3R serve different roles. The slightly higher mean for G2R on reentrancy nodes cannot justify retrospective substitution of the primary endpoint. G2R at 99.1376 and G3R at 99.1246 are close on reentrancy nodes. The results do not establish that each additional relation layer improves performance. For reentrancy nodes, G3R−G3 was only +0.1634 percentage points with two-sided p=0.193359375. This cannot establish consistent superiority of bidirectional over forward relations.

**Auxiliary last results (G0 → G3R, mean BF1 %)**: reentrancy contracts 91.8755→97.1921, access control contracts 79.1319→84.0331, reentrancy nodes 98.2460→99.3010 and access control nodes 97.9105→98.3999. The directions agree with best, but last never replaces the primary best results. Auxiliary orig-all best node results were 95.8174→97.0159 for reentrancy and 93.5150→94.5056 for access control. Report them separately from the L-audit primary table.

**Keywords and limits on extrapolation**: under the same pooled L-audit protocol, reentrancy keyword BF1=85.5696 and G3R=99.1158. For access control, keyword BF1=99.5114 and G3R=98.3736. Keywords alone still solve much of access control, leaving little headroom. A higher model mean cannot establish elimination of dataset shortcuts. The nonSolidiFI access control subset had only 20 positives, with G0 TP=0/FN=20 and G3R TP=2/FN=18. Difficult real-world cases remain unresolved. As preregistered, small subsets receive counts and descriptive Wilson intervals for precision/recall only, without F1 confidence intervals. Pooled scores and equally weighted fold means are reported separately. Graph relation parameters, message aggregation and optimization trajectories all changed. The entire difference cannot be causally attributed to dependence semantics alone.

Resources: training durations recorded for the 170 successful fits totaled 17329.67 seconds (approximately 4.81 hours), excluding preparation, full acceptance, the interrupted fit and time asleep. Peak allocated=1895.21 MiB, reserved=2094 MiB and minimum device-wide free memory=44 MiB. The memory_tight flag occurred 13 times, with possible_memory_spill=0 among successful fits. This indicates only that the sampling rule was not triggered and cannot rule out paging. The local_dev_v1 profile permits recording low memory without stopping. All checkpoint reload checks passed. The user still plans final experiments on a server with sufficient GPU memory. This batch used a local RTX3050 with 4 GiB. Its results will not be automatically pooled with future server results.

Testing relies on acceptance completed before formal resumption: v2 had 2653 passes plus 223 original regression passes for 2876 distinct tests with 0 failures/skips. The 80 targeted tests are included in the full suite. The corresponding 4/9/29 warnings came from existing dependencies and deprecations. Closeout involved only append-only documentation and read-only SHA verification. Neither training nor the full test suite was repeated. Records of the cache conflict correction, external interruption after 32 epochs and race between temporary directory cleanup and read-only scanning remain intact. See 70.11–70.13 for this failure history.

Delivery directory: scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/reports/. The 16 bound artifacts include REPORT.md, report.json, selection.json, fold-level results, means, paired differences, Holm adjustments, best/last, orig-all, pooled OOF, keywords, changes in error probabilities, relation support and gradients, resource records and descriptive historical naming comparisons. The reports/receipt.json file binds their SHA digests. Work stopped after completion and aggregation of the full 170 jobs. No further seeds, other five vulnerability categories or model extensions were launched. No automatic push occurred.
