# Label context and contract readout diagnostics for existing experiments

Implemented by Codex on 2026-10-20 (US Eastern time). This module reads existing results and best checkpoints only. It performs no training, makes no changes to graphs, labels, the tokenizer or HGT and introduces no new pooling training parameters.

## Three entry points

- `label_context.py` aligns existing node predictions by cohort, file, source SHA and original node ID while retaining the authors’ targets. It assigns REFERENCE_AGREED, DISPUTED or UNREVIEWED. Only the five files selected for targeted review can receive the first two classifications. Label correctness cannot be assumed for unaudited nodes.
- `contract_readout.py` verifies archived batches, the current candidate plan, inputs and checkpoints. It loads 30 best checkpoints sequentially across three configurations, two tasks and five folds per task. During the original full-graph forward pass, hooks capture final HGT representations and actual classifier inputs to verify the original predictions.
- `summarize.py` verifies the receipt and hash of each diagnostic table and the identity of each merged table before aggregating TP/TN/FP/FN, file-level transitions across the three configurations and local contributions in misclassified contracts. It neither searches for new thresholds nor assigns formal scores to untrained aggregation methods.

## Interpretation of contributions

The original contract readout applies a binary linear classifier to mean(H). With d=w1−w0 and b=b1−b0, the reference margin is `mean(d·h_i)+b`. Each node contributes `(d·h_i)/N`, with the bias tracked separately.

This quantity describes internal evidence from contextualized representations in the current contract classifier. It estimates neither a node-level vulnerability probability nor a causal contribution to a real vulnerability. Node targets enter descriptive grouping only after the forward pass and are excluded from graph construction, hidden representations, contribution calculation and new model training.

After converting captured float32 vectors to float64, the linear reference identity is checked at a tolerance of 1e-10. Residuals from GPU pooling and classification remain separate from node contributions. Replaying `F.linear` on the original device with the original dtype, batch, weights and precision settings must reproduce actual logits bit for bit. Predicted classes must match the originals and absolute discrepancies from historical probabilities must remain below 1e-5. Agreement between reference and actual classes is recorded per file. Where they disagree, reference contributions cannot explain the direction of the actual prediction.

The first diagnostic run, attempt_001, failed because the check directly compared high-precision references with actual GPU margins. The failure, runtime source snapshot and float32_probe.json are preserved. Outputs from attempt_002 are separate. Actual logits were approximately ±1, providing no support for cancellation of a large common logit component. TF32 permission flags were recorded, but without a controlled precision comparison the evidence cannot isolate TF32 as the cause.

## Commands used

Run in the development worktree using the mando environment under WSL.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
python -B -m unittest discover -s scripts/DFG/experiments/readout_diagnostics/tests -v
```

The results reside in `scripts/DFG/experiments/artifacts/readout_diagnostics_v1/`. The commands below document this run. Once artifacts exist, use a new independent output directory for verification rather than rerunning in place.

```bash
python -B -m scripts.DFG.experiments.readout_diagnostics.label_context \
  --output scripts/DFG/experiments/artifacts/readout_diagnostics_v1/label_context
python -u -B -m scripts.DFG.experiments.readout_diagnostics.contract_readout \
  --output scripts/DFG/experiments/artifacts/readout_diagnostics_v1/contract_best/attempt_002
python -B -m scripts.DFG.experiments.readout_diagnostics.summarize \
  --source scripts/DFG/experiments/artifacts/readout_diagnostics_v1/contract_best/attempt_002 \
  --label-context scripts/DFG/experiments/artifacts/readout_diagnostics_v1/label_context \
  --output scripts/DFG/experiments/artifacts/readout_diagnostics_v1/analysis
```

Contract diagnostics require CUDA and process one model at a time without automatic CPU fallback. All metrics remain CV validation metrics and the node unit remains the HCG node. Agreement between existing labels and the public endpoint projection does not establish semantic ground truth. See DIAGNOSTIC_REPORT.md and NEXT_STAGE_DESIGN.md for this batch.