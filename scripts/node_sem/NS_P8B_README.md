# NS-P8b / N-C2 operating guide

Revision and implementation by Codex on 2026-11-09.

This batch adds fold-specific STUDENT vectors to original-name S4 on the frozen G3R graph. Each task has one CPU student per outer fold, exporting vectors for all nodes. HGT includes 30 S5 jobs and 30 conditional S8 jobs. Work is paused after sealing the plan, initializations and verification records. Formal HGT fitting requires separate authorization.

## Environment and preparation commands already executed

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES='' python -B -u -m scripts.node_sem.p8b_students
CUDA_VISIBLE_DEVICES='' python -B -u -m scripts.node_sem.p8b_prepare
```

Both entry points refuse to overwrite existing directories. The first seals student training inputs and completes 30 CPU students. The second prepares only the input representations and step-zero HGT initializations without training HGT. Do not repeat these steps in place or report preparation as HGT training results. The rationale for approved preparation optimizations is recorded in preparation_decisions.json. The original student-stage decisions.json remains unchanged.

Read-only verification

```bash
CUDA_VISIBLE_DEVICES='' python -B -c "from scripts.node_sem.batch_nc2 import load,DEFAULT; load(DEFAULT/'plan.json',deep=True)"
```

## Subsequent authorization procedure (pending at this stage)

After user approval, create execution_decisions.json in batch_NC2_v1. Bind the plan.json path/SHA, jobs=60, view=original, verbatim user response, execution_authorized=true and a reference to the actual power check at that time. The setting jobs=60 covers 30 S5 jobs plus up to 30 conditional S8 jobs. It does not authorize 60 unconditional runs. Preserve the original authorization.template.json and earlier seal.

Before launch, check AC power, disabled sleep and hibernation, GPU device and TF32, GPU lock and resources under the original rules. Stop on error without automatic downscaling or retries. Each run requires a fresh execution_revision and authorization.

```bash
python -B -m scripts.node_sem.batch_nc2_controller seal
python -B -u -m scripts.node_sem.batch_nc2_controller run
python -B -m scripts.node_sem.batch_nc2_controller verify
```

Start background execution in a separate session and save stdout/stderr under the WSL artifacts directory. These commands alone grant no automatic execution authority. The S5 order is reentrancy nodes (10 folds), access control nodes (10 folds), access control contracts (5 folds) and reentrancy contracts (5 folds). Once all 30 S5 receipts pass, consult only the preregistered equally weighted mean outer-fold difference in best BF1 for reentrancy nodes. Run all 30 S8 jobs only if this difference strictly exceeds 0. Otherwise explicitly skip them. Never select favorable folds for additional runs.

S8 reuses the entire S5 initialization and training and modality dropout random identities for the same fold. The actual S8 spec, feature manifest and checkpoint bindings remain separate. Reusing random identities affects only random streams and preserves input identity. Student vectors are permuted within task, fold and node type, potentially across file partitions within the fold. Student fitting uses neither labels nor outer_test teacher data.

## Artifacts and scope

- student_plan.json / student_plan.seal.json record CPU student inputs and training protocol.
- students/<task>/fold_n/ contains state.npz, scaler.npz, epoch diagnostics, S5/S8 vectors and manifests, and permutation mappings. All remain local.
- plan.json / plan.seal.json define the fixed matrix of 30 S5 and 30 conditional S8 jobs.
- prepared/<task>/fold_n/{S5,S8}/ holds separate input representations, specs, step-zero HGT initial.pt files and verification records.
- checks/ and regressions.json document regression, documentation and frozen historical version checks.
- student_diagnostics.csv / preparation_summary.json provide student diagnostics and preparation results.
- NS_P8B_REPORT.md documents this phase. Formal results require a separate summary after authorized training and receipt verification.

HGT training reuses N-A construct/run_core/verify_attempt. S8 binds the S5 modality dropout seed identity only in a new adapter after construction. The earlier HGT, DFG, graphs, labels, splits, feature files, training configuration and plans are unchanged.

The primary comparison is S5−S4 for reentrancy nodes under the frozen L-audit and grouped inner/outer protocol. Best is primary and last supplementary. Also report S5−S6. The S6 model is an empirical reference without a mathematical upper-bound guarantee. Do not interpret a retention ratio when S6−S4 is zero or negative. If S8 runs, apply Holm adjustment jointly to S5−S8 and S5−S4, disclosing the exploratory outcome-dependent triggering of S8.

Final experiments require a separate batch on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development. Do not mix local and server results or automatically migrate or rerun jobs.


## Execution update (2026-11-09, Codex)

Following user authorization, all 60 S5/S8 fits were completed and verified, and the report was generated. Pending status above preserves the historical preparation record. The reporting entry point is python -B -m scripts.node_sem.nc2_reporting (CPU, read-only inputs, no overwriting of existing outputs). Machine-readable reports reside in batch_NC2_v1/reports. See NS_P8B_REPORT.md for details. All 4217 regression checks passed. The next stage was not launched.
