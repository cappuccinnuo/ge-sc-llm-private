## 84. 2026-11-03 NodeSem NS-P5 N-A original plan (Codex)

This phase covered preparation and verification only, with **0 formal training runs**. The 240 new fits are planned pending subsequent authorization. See training_changes §84 for all decisions, implementation details and commands.

### 84.1 Plan and artifacts

The input revision was node-sem@042c3c77347f83347a057d074af2421e39f53739. PROMPTS r16 had SHA bab1c93501f47a03ef054e99f67de81977944fcddb354e1b3b9e35e4fb310ed6. The latest original-name requirements in r16 and EXPERIMENT_POLICY supersede residual anonymization wording in earlier shared sections.

| Task | Folds | Graph | Features | Planned new fits |
|---|---:|---|---|---:|
| reentrancy_contract | 5 | G0/G3R | S0o/S1o/S2/S4 | 40 |
| access_control_contract | 5 | G0/G3R | S0o/S1o/S2/S4 | 40 |
| reentrancy_node | 10 | G0/G3R | S0o/S1o/S2/S4 | 80 |
| access_control_node | 10 | G0/G3R | S0o/S1o/S2/S4 | 80 |

Each of the four configurations has 60 jobs with seed1. S0o feeds original-name token IDs through the original linear layer. S1o uses learnable embeddings of original-name tokens. S2 uses original-name CODE, and S4 uses original-name CODE+CTX+STATIC. Input widths are 512/513/257/760, including applicable availability bits. STATIC has 245 dimensions.

The dedicated directory is `scripts/node_sem/artifacts/batch_NA_v1/`. Additions include batch_na.py, p5_prepare.py and tests/test_batch_na.py. Existing executors and frozen algorithms are unchanged.

- For 32 input representations and manifests, source SHA and row identities were verified.
- All 240 independent step-zero initializations passed strict CPU reload, file SHA and tensor digest checks with optimizer_steps=0.
- An additional 32 fresh fold1 model comparisons established bitwise equality of all parameters between reused untrained structures and newly constructed models.
- Original tokens matched bitwise in 16 S0o/S1o comparisons. All S0o parameters matched the corresponding 8H step-zero states. Shared gcs/classify parameters matched for the other configurations.
- The schema, canonical relations and train/val support in all folds matched the fixed graphs. Dropout identity includes ntype.
- Preparation and in-depth verification took approximately @@MIN@@ minutes without CUDA initialization or forward passes.

The plan SHA is `@@SHA@@`. Verification records are verification.json, preparation_audit.json and ns_p5/final_check.json. The 240 PT and 32 NPZ files remain in WSL, referenced by SHA. Large files are neither committed nor separately copied to drive C.

### 84.2 Frozen protocol and interpretation

The batch retains the 8H dfg-v2-grouped-nested-v1 protocol, 8D grouped folds, L-audit, complete fixed task graph forward pass and original supervision. Early stopping uses inner_val, with best selected by strictly minimum loss. Only post-training scoring uses outer_test. Report best and last separately and score nodes at the HCG node level. This internal outer-fold evaluation differs from both independent external testing and the earlier paper_kfold protocol that used the same validation data for selection and scoring.

Each task reads its historical configuration from the manifest without a uniform learning-rate override. The primary endpoint is the S4−S0o difference in L-audit best outer BF1 for reentrancy nodes on G3R. The four Holm comparisons are S4−S0o, S1o−S0o, S2−S0o and S4−S2. Select S* only among G3R candidates S1o/S2/S4 using inner_val BF1 at the minimum inner_val loss checkpoint. Average folds within each task and then weight all four tasks equally. Resolve ties in favor of the narrower input. Do not use outer_test for selection or replace preregistered S4.

Stratify by the buggy_ filename prefix without using labels for membership. Scoring uses frozen labels. Read-only verification counted 32 non-SolidiFI positive nodes for reentrancy and 20 for access control. The subsequent node probability table and all non-SolidiFI reentrancy false positives are preregistered. Use Wilson intervals for P/R and point estimates for BF1. Disclose limitations from node dependence, fold overlap and a single seed.

**G0+S4 retains DFG-derived CTX/STATIC and therefore cannot serve as an entirely DFG-free control.** The interaction describes the combined effects of feature and graph-edge inputs without isolating a causal effect of semantics. Original-name CODE/CTX may retain injection name cues. Earlier anonymized 8H scores provide historical context only and cannot serve as paired original-name baselines for this batch.

### 84.3 Approvals and resources

The user approved registration of a local RTX3050 pilot with a separate final server batch. Reuse of 32 untrained structures was approved after demonstrating bitwise equality. All 240 initializations remain independently sealed. See decisions.json for the selections.

Every fold, graph and configuration within a task uses the same device, torch, CUDA and TF32 settings. The current GPU is an RTX3050 Laptop 4096 MiB with torch1.8.1+cu111/CUDA11.1. Both matmul and cudnn TF32 are true. P4b disabled TF32 temporarily only for evaluation parity checks. Formal training defaults remain unchanged.

The nominal estimate of @@LOW@@–@@HIGH@@ hours for 240 fits uses measurements for the corresponding 60 fits in 8H, construction times in this phase and an assumed S4 factor of 1.1–1.5. **This is neither a measured ETA nor an upper bound.** Original names may alter early stopping, complete S2 timing remains unavailable, and system load or GPU memory fallback could cause substantial delays.

Existing P4b single-epoch measurements give S4 nodes reserved 1434/minfree 321 MiB, S4 contracts 2194/44 and S1o contracts 2074/81 MiB. Success over one epoch cannot guarantee full training stability. local_dev_v1 requires ≥3000 MiB free at startup. Low free memory during execution triggers only a warning. OOM, CUDA, nonfinite value, input or checkpoint errors still halt the batch without automatic retry or downscaling. Server migration requires a new comparison batch with every configuration of the task. Never migrate only failed configurations and mix results.

The user plans final experiments on a server with sufficient GPU memory. The current 4 GiB limit applies only to local development. This phase included no server deployment or measurement.

### 84.4 Verification and commands

The 846 NodeSem, 2653 DFG v2 and 223 original regression checks yielded **3722 passes, 0 failures and 0 skips**, with 42 existing deprecation warnings. The initial targeted run passed 38 checks. The additional 3 checks already count toward the full NodeSem suite. Coverage includes the matrix, tampering, input SHA, runtime, mixed devices/TF32 settings, views and unauthorized launch attempts.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p5_prepare verify
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

The prepare command has run. See ns_p5/run_prepare.py and prepare_exit.json for the command and exit record. The exclusive directory rejects overwrites. Do not repeat prepare. Expected rejection by check-launch verifies the safeguard. Read-only 8H load, the 354 active source files, 274 historical P4 files, byte prefixes of three documents and UTF8/CJK checks passed.

authorization.template.json remains false, with 0 training runs and no new F1 scores. The prior execution.py supports only anonymized S0/S1. Its allowlist remains unchanged. NS-P5A will bind the formal worker and user authorization separately, preserving the current seal. The explicit NS-P1b runtime manifest covers 364 archived source files and binds feature producers through manifests. No model downloads, re-encoding, compilation, server startup or next-stage work occurred. NS-P5 is committed locally without automatic push.

### 84.5 Implementation choices and legacy interfaces

This phase froze the feature combinations verified in NS-P4b as an immutable plan without adding model capabilities. S0o/S1o tokens came directly from the sealed original-name view of the original graph. No reconstruction from anonymized features was used. S2/S4 use the accepted attempt_b2 identified by ns_p3/CURRENT, with the 245-dimensional STATIC representation in place of the earlier 243-dimensional artifacts. An immutable snapshot of CURRENT preserves provenance if the pointer moves. The original bytes of PROMPTS and EXPERIMENT_POLICY were also archived.

The user selected “Register the local pilot batch and create a separate server batch (recommended)” and “Demonstrate bitwise equivalence before reusing untrained structures (recommended).” The first choice resolved the execution location. The second avoided 240 repeated graph assemblies while preserving initialization. Additional fresh fold1 constructors used the same semantic seed and corresponding 8H step-zero anchors. Each parameter was compared with torch.equal. After verification, each fold still generated and saved a separate state_dict and reloaded it strictly on CPU. No earlier trained model supplied initial values. Low support in a fold did not trigger seed reselection.

Model construction, supervision and training algorithms retain the original implementation. This stage performed no optimizer steps. Constructor timings within each group estimate assembly time per future fit. Reusing structures during preparation does not imply shared memory during future GPU training.

NS-P1b explicitly revised the earlier requirement to traverse all Python files. RUNTIME_MODULES lists only actual training modules. Modality manifests bind producers. This phase retains the approved scope and adds batch_na and p5_prepare for a total of 364 archived sources, leaving the 354 frozen entries unchanged. Read-only mode verifies archive SHA digests. Launch mode requires a matching current runtime. Earlier seals are never modified to accommodate differences.

The legacy anonymized runner does not allow the new configurations. This stage therefore delivers only preparation and verification entry points. The formal worker is deferred to NS-P5A. Existing arguments cannot yet execute the plan. A new worker will require its own runtime version binding and authorization. Reuse of successful results, preservation of failed attempts and restoration of initializations still require verification in the formal runner.

Following the approved 8C rule, Wilson intervals apply only to P/R. They are inappropriate for F1 and are not applied to BF1. Original positive counts were checked against frozen label_views in read-only mode without reading predictions or modifying features. Although S* is described as inner_val best BF1, its frozen definition uses BF1 at the checkpoint with minimum inner_val loss. It does not separately select the epoch with the highest BF1.

### 84.6 Execution records and work outside this phase

See ns_p5/{nodesem,dfg_v2,legacy}.json/.log for complete test commands, exit codes, warnings and durations. The first targeted run passed 38 checks. The three expanded suites passed 3722 checks in total. The pre-preparation snapshot before.json recorded byte counts and SHA digests for three documents. Subsequent verification confirmed byte-identical prefixes. All new Chinese text passed doc_check --expect-cjk.

Final addendum. Preparation took @@MIN@@ minutes. The plan SHA was @@SHA@@ and the nominal runtime estimate was @@LOW@@–@@HIGH@@ hours. All large artifacts remained in WSL with SHA references and no copies on drive C. Windows command-length limits and restrictions on direct UNC writes initially prevented documentation helpers from starting or writing files. Short ASCII scripts and Unicode escapes then produced UTF8 templates without affecting preparation, graphs, initializations, tests or the seal.

The 240 training runs, GPU forward passes, server deployment, NS-P5A, further model downloads, encoding, compilation, new relations and additional seeds were outside this phase. A complete plan does not establish a completed experiment. The new authorization template sets execution_authorized=false and prepopulates L-audit/seed[1]/original/local_dev_v1. The fields run_location/user_request await execution authorization. In line with the user’s server plan and shared context, NS-P5 was committed locally without a push.
