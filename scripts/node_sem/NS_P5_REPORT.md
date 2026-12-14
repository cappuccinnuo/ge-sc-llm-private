# NS-P5 — sealing the N-A original-name plan (2026-11-03, Codex)

This phase covered preparation and verification only, with **0 formal training runs**. The 240 new fits are planned pending subsequent authorization. See training_changes §84 for all decisions, implementation details and commands.

## Plan and artifacts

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
- Preparation and in-depth verification took approximately 52.6 minutes without CUDA initialization or forward passes.

The plan SHA is `fa880ce2a7d97187c4805adb35189e323b4332e7cb8e9a77b21d2271bebf8cb2`. Verification records are verification.json, preparation_audit.json and ns_p5/final_check.json. The 240 PT and 32 NPZ files remain in WSL, referenced by SHA. Large files are neither committed nor separately copied to drive C.

## Frozen protocol and interpretation

The batch retains the 8H dfg-v2-grouped-nested-v1 protocol, 8D grouped folds, L-audit, complete fixed task graph forward pass and original supervision. Early stopping uses inner_val, with best selected by strictly minimum loss. Only post-training scoring uses outer_test. Report best and last separately and score nodes at the HCG node level. This internal outer-fold evaluation differs from both independent external testing and the earlier paper_kfold protocol that used the same validation data for selection and scoring.

Each task reads its historical configuration from the manifest without a uniform learning-rate override. The primary endpoint is the S4−S0o difference in L-audit best outer BF1 for reentrancy nodes on G3R. The four Holm comparisons are S4−S0o, S1o−S0o, S2−S0o and S4−S2. Select S* only among G3R candidates S1o/S2/S4 using inner_val BF1 at the minimum inner_val loss checkpoint. Average folds within each task and then weight all four tasks equally. Resolve ties in favor of the narrower input. Do not use outer_test for selection or replace preregistered S4.

Stratify by the buggy_ filename prefix without using labels for membership. Scoring uses frozen labels. Read-only verification counted 32 non-SolidiFI positive nodes for reentrancy and 20 for access control. The subsequent node probability table and all non-SolidiFI reentrancy false positives are preregistered. Use Wilson intervals for P/R and point estimates for BF1. Disclose limitations from node dependence, fold overlap and a single seed.

**G0+S4 retains DFG-derived CTX/STATIC and therefore cannot serve as an entirely DFG-free control.** The interaction describes the combined effects of feature and graph-edge inputs without isolating a causal effect of semantics. Original-name CODE/CTX may retain injection name cues. Earlier anonymized 8H scores provide historical context only and cannot serve as paired original-name baselines for this batch.

## Approvals and resources

The user approved registration of a local RTX3050 pilot with a separate final server batch. Reuse of 32 untrained structures was approved after demonstrating bitwise equality. All 240 initializations remain independently sealed. See decisions.json for the selections.

Every fold, graph and configuration within a task uses the same device, torch, CUDA and TF32 settings. The current GPU is an RTX3050 Laptop 4096 MiB with torch1.8.1+cu111/CUDA11.1. Both matmul and cudnn TF32 are true. P4b disabled TF32 temporarily only for evaluation parity checks. Formal training defaults remain unchanged.

The nominal estimate of 8.03–8.68 hours for 240 fits uses measurements for the corresponding 60 fits in 8H, construction times in this phase and an assumed S4 factor of 1.1–1.5. **This is neither a measured ETA nor an upper bound.** Original names may alter early stopping, complete S2 timing remains unavailable, and system load or GPU memory fallback could cause substantial delays.

Existing P4b single-epoch measurements give S4 nodes reserved 1434/minfree 321 MiB, S4 contracts 2194/44 and S1o contracts 2074/81 MiB. Success over one epoch cannot guarantee full training stability. local_dev_v1 requires ≥3000 MiB free at startup. Low free memory during execution triggers only a warning. OOM, CUDA, nonfinite value, input or checkpoint errors still halt the batch without automatic retry or downscaling. Server migration requires a new comparison batch with every configuration of the task. Never migrate only failed configurations and mix results.

The user plans final experiments on a server with sufficient GPU memory. The current 4 GiB limit applies only to local development. This phase included no server deployment or measurement.

## Verification and commands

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
