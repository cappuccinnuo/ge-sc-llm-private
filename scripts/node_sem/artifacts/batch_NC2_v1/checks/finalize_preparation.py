from pathlib import Path
import csv,hashlib,json,re,statistics
root=Path('scripts/node_sem/artifacts/batch_NC2_v1')
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
reference=lambda p:dict(path=str(Path(p).resolve()),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
verification=load(root/'verification.json')
reg=load(root/'regressions.json')
audit=load(root/'checks/frozen_audit.json')
assert verification['passed'] and reg['passed'] and audit['passed']
assert load(root/'checks/student_export_audit.json')['passed']
assert verification['HGT_fits']==0 and not (root/'authorization.json').exists()
plan=load(root/'plan.json')
summary=load(root/'student_summary.json')
counts={}
for suite in reg['suites']:
 text=(root/'checks'/(suite['suite']+'.log')).read_text()
 counts[suite['suite']]=int(re.findall(r'(\d+) passed',text)[-1])
total=sum(counts.values())
labels={'reentrancy_node':'Reentrancy nodes','access_control_node':'Access control nodes','access_control_contract':'Access control contracts','reentrancy_contract':'Reentrancy contracts'}
table='|Task|Folds|Nodes exported per fold|Student outer cosine similarity, mean ± sample SD|Original ridge regression mean|Epoch range|\n|---|---:|---:|---:|---:|---:|\n'
for g in summary['groups']:
 table+='|{}|{}|{}|{:.6f} ± {:.6f}|{:.6f}|{}–{}|\n'.format(labels[g['task_id']],g['folds'],g['all_nodes'],
 g['student_outer_cosine_mean'],g['student_outer_cosine_sample_sd'],g['ridge_outer_cosine_mean'],*g['epochs_range'])
cost=summary['cost']
report=f"""# NS-P8b — Student distillation by fold and N-C2 preparation report

Edited and executed by Codex on 2026-11-09 under PROMPTS.md r28 §§4.8, 5.1 and 5.11b.

**All 30/30 CPU students were trained, exported and accepted. Carriers and initial states at step zero are ready for 30 S5 and 30 conditional S8 jobs. The plan is sealed. Formal HGT training runs total 0, pending separate authorization for this batch.** Preparation is complete. The S5/S8 detection experiments are still pending.

## 1. Rationale for proceeding and scope of this round

N-C1 met preregistered continuation criterion (b). Pooled BF1 for non-SolidiFI reentrancy nodes increased by 0.6629 pp, although the overall mean difference across folds at the best checkpoint was −0.0490 pp, with p=0.9592 for the primary comparison. We retain this resource allocation decision. The limited evidence for continuing cannot establish that the teacher is consistently effective.

The primary input retains original names. The graph remains the frozen G3R (CG/CFG and incremental DFG information on the authors' HCG). No graphs were rebuilt, relations added, or labels or folds changed. The existing 256-dimensional CTX and 245-dimensional STATIC yield 501 student input dimensions. All 245 dimensions come from the sealed modality, with no new static bits. For HGT, S5 adds a 384-dimensional STUDENT vector and one presence bit to S4, increasing carrier width from 760 to 1145. S8 applies a fixed permutation to STUDENT alone. Neither LLM descriptions nor teacher vectors were regenerated.

Each task and outer fold has a separate CPU student. Dimension-wise standardized CTX is concatenated with STATIC. The network uses 501→512→384 dimensions, GELU and Dropout 0.1. AdamW uses lr=0.001, weight_decay=0.0001, batch size 1024, at most 30 epochs and patience 5. The best student is saved at the strict minimum of inner_val cosine loss. The sole loss is 1−cos. No role head, class labels or vulnerability predictions are used.

Training and early stopping use only nodes with teacher vectors in their respective file partitions. CTX means and population variances are estimated and saved using only eligible inner_train nodes, with scale set to 1 for zero variance. The student exports every node, including auxiliary nodes and nodes without teachers. All STUDENT presence bits are 1. The outer_test teacher vectors are used exclusively for diagnostics after best-student selection and vector export. They never inform fitting, early stopping or hyperparameter selection.

## 2. Student diagnostics and their distinction from vulnerability detection scores

{table}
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
|NS-P7c 3B generation across 4485 units, with 4197 successes, 4 parse failures and 284 skips for missing function bodies|No, existing results reused|{cost['LLM_generation_seconds']/3600:.4f} hours|
|BGE teacher encoding of 7960 distinct texts with bitwise agreement verified across two passes|No|{cost['teacher_encoding_seconds']:.2f} seconds|
|Fitting 30 CPU students and diagnostics before export|Yes|{cost['student_fit_diagnostic_seconds']:.2f} seconds in total|
|Formal S5/S8 HGT fits|Pending authorization|0 runs|

Cumulative student time excludes most input SHA reads, carrier assembly and sealing of HGT initial states. It therefore understates total elapsed time for this round. Reuse does not erase historical LLM costs. This round incurred 0 LLM calls and teacher re-encodings.

HGT retains the local RTX3050 device family and the N-A/N-C1 TF32 settings. Rules for local_dev_v1 and stopping on OOM remain unchanged. Final experiments will use a separate batch on a server with sufficient GPU memory. The current 4 GiB limit applies only to local development. Results across devices will remain separate, with no automatic migration of just one side of a comparison.

## 6. Acceptance and stopping point

All 57 targeted tests passed. The full regression suite yielded {counts['nodesem']} NodeSem, {counts['dfg_v2']} DFG v2 and {counts['legacy']} legacy module passes, totaling {total}. Read-only 8H loading succeeded and 354 source files matched the effective revision. The original 375 N-C1 runtime source files remained unchanged. Tests passed for the label-free student input allowlist, invariance of training parameters under outer teacher/feature perturbations, rejection of outer-node injection, bitwise repeatability at the same seed, within-type permutations and the sole S8 criterion.

A separate read of 30 S5/S8 NPZ pairs and permutation maps confirmed unchanged node identities and presence bits throughout and strictly within-type vector permutations. All 60 prepared HGT initial states passed strict loading and tensor digest checks. Consistency checks passed for shared S4 parameters and full S5/S8 parameters across 30 pairs. Fixed inputs, schema and support counts matched S4. The original graph remained unchanged. Preparation/student failures totaled 0 and automatic retries totaled 0. There were no formal HGT fits or GPU initialization.

The new plan has SHA256 {reference(root/'plan.json')['sha256']}. Runtime source bindings cover {len(plan['runtime'])} files. The authorization template remains false. Neither execution_revision nor authorization exists. Work stopped here as required by §5.11b after planning, sealing and writing the authorization template. No new results yet establish whether S5 improves detection, whether S8 must run or how large the S5−S6 difference is.

See NS_P8B_README.md for commands. Full weights, vectors, carriers and evidence remain in WSL. Git includes only code, tests, documentation, compact diagnostics, plans and SHA indices, excluding large weights and feature caches. Detailed implementation records were synchronized with HANDOVER.md, training_changes_2026-10-07.md and PROGRESS.md.
"""
Path('scripts/node_sem/NS_P8B_REPORT.md').write_text(report,encoding='utf8')
brief=f"""
## 2026-11-09 NS-P8b N-C2 student and plan preparation complete (edited by Codex)

Distillation, all-node export and diagnostics are complete for 30/30 CPU students. Per-fold carriers, initial states at step zero and the plan/seal are sealed for 30 S5 and 30 conditional S8 jobs. Formal HGT training runs total 0. The authorization template is false, pending separate training authorization under PROMPTS §5.11b. The original-name view, S4/G3R and frozen labels, splits and configurations remain unchanged.

Mean outer cosine similarities between student and teacher were 0.895862 for reentrancy nodes, 0.890985 for access control nodes, 0.890789 for access control contracts and 0.888804 for reentrancy contracts. Each slightly exceeded the original ridge regression value. These diagnostics measure vector fit and cannot establish a detection gain. Student vectors cover all nodes, whereas teacher vectors cover only nodes with valid descriptions. Subsequent S5/S6 differences include this change in coverage.

The user approved the 3-file, two-fold leakage test, identical initialization and starting random states for S5/S8, and reuse of frozen S4 carriers and untrained structures after full acceptance. Regression tests yielded {total} passes. All 354 frozen 8H and 375 original N-C1 source files remain unchanged, with 0 failures and 0 retries. All S8 jobs run only if the equally weighted mean S5−S4 difference across folds for reentrancy nodes at the best checkpoint is >0. Otherwise all are skipped. See scripts/node_sem/NS_P8B_REPORT.md, NS_P8B_README.md and batch_NC2_v1.

The final server experiment will use a separate batch with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development. This round does not start the next stage or push automatically.
"""
before=load(root/'checks/documentation_before.json')
for name in ['HANDOVER.md','scripts/node_sem/PROGRESS.md']:
 p=Path(name);raw=p.read_bytes()
 assert len(raw)==before[name]['bytes'] and hashlib.sha256(raw).hexdigest()==before[name]['sha256']
 with p.open('a',encoding='utf8') as f:
  f.write('\n'+brief)
  if name.endswith('PROGRESS.md'):
   f.write('\nNew files include student.py, student_artifacts.py, p8b_students.py, nc2_init.py, nc2_carrier.py, batch_nc2.py, p8b_prepare.py, batch_nc2_worker.py, batch_nc2_controller.py, nc2_gate.py, test_student.py/test_batch_nc2.py and the NS_P8B report and README. CPU tests in mando used python -B -m pytest -q -p no:cacheprovider with scripts/node_sem/tests, scripts/DFG/dfg_v2/tests and scripts/DFG/tests tests/test_graph_utils.py in separate invocations. Logs are in batch_NC2_v1/checks.\n')
p=Path('docs/training_changes_2026-10-07.md');raw=p.read_bytes()
assert len(raw)==before[str(p)]['bytes'] and hashlib.sha256(raw).hexdigest()==before[str(p)]['sha256']
with p.open('a',encoding='utf8') as f:
 f.write('\n\n## 95. NS-P8b students by fold and N-C2 preparation (2026-11-09, Codex)\n\n'+report)
 f.write("""
Implementation details follow. The student.py module provides a label-free CPU-only MLP and strict split checks. The student_artifacts.py module loads sealed CTX/STATIC/TEACHER identities and exports state/scaler/manifest. The p8b_students.py module seals the plan for 30 students. The nc2_carrier.py module reuses S4 matrices and compares them with full carry. The nc2_init.py module strictly copies shared parameters and binds S5/S8 randomization identifiers. The batch_nc2.py module verifies the separate plan, previous receipts and inputs. The p8b_prepare.py module saves carriers and initial states at step zero separately for 60 jobs. The batch_nc2_worker/controller reuse the frozen training core. The nc2_gate.py module recomputes the sole S8 endpoint from accepted predictions and frozen labels. The training algorithm was never duplicated and the existing runtime entry points were unchanged.

Once the CPU students passed acceptance, task graphs served only as inputs to HGT assembly and integrity checks. The student core receives only vectors, teacher presence bits, file partitions and derived seeds, excluding labels and predictions. Full-graph assembly still checks label metadata under the frozen implementation, so the entire preparation process cannot be described as label-free. All new code resides in node_sem. The original artifacts and sealed student plan remain read-only.

The S8 spec_digest adjustment changes only the adapter identifier used by reset_dropout during construction. The model.nodesem_spec, nodesem_spec_sha256 and carrier contents still correspond to the actual S8. The regular S5 path calls the frozen construct/run_core unchanged. Tests confirmed that the computation matched the accepted worker except for purpose and that stochastic forward passes for S5/S8 were bitwise identical given identical inputs and weights. Formal HGT runs and checkpoint round-trip checks remain pending authorization. Preparation checks cannot establish successful formal fitting.

The 30 students use the original folds with distinct derived seeds in a single fixed-seed cross-validation design. They do not represent 30 independent seed replications. S8 saves each fixed within-type permutation map, with no metric-based reselection or removal of difficult nodes. Large weights and NPZ files remain in WSL. Historical models are retained.
""")
(root/'preparation_summary.json').write_text(json.dumps(dict(passed=True,stage='prepared_waiting_HGT_authorization',
 students=30,HGT_fits=0,S5_jobs=30,conditional_S8_jobs=30,tests=counts,total_tests=total,
 plan=reference(root/'plan.json'),report=reference('scripts/node_sem/NS_P8B_REPORT.md'),
 frozen_audit=reference(root/'checks/frozen_audit.json'),diagnostics=reference(root/'student_summary.json')),indent=2))
print('documents appended; tests',total)
