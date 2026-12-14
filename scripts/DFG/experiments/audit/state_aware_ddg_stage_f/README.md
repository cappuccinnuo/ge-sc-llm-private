# Stage F. State DDG coverage and validation of state access ordering

2026-10-14. Conducted by Codex. Version `state-aware-ddg-stage-f-v1`.

This stage completed F0–F3. F4 covered only synthetic compatibility checks and interface preparation. There was no training and no new F1 score.
The code resides in the separate worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.
Only the training change log and handover were extended in the original `ge-sc-llm` worktree.

Start with the [implementation report](IMPLEMENTATION_REPORT.md), then consult the following documents as needed.
- [Full corpus inventory](F0_SUMMARY.md)
- [Binding and version changes](F1_BINDING_CHANGELOG.md)
- [Source review of oracle cases](ORACLE_SOURCE_REVIEW.md)
- [Relation definitions](F2_RELATION_SPEC.md) and [limitations](F2_LIMITATIONS.md)
- [Candidate graph acceptance](F3_E3_READINESS.md)
- [HGT interface and follow-up plan](F4_MODEL_INTEGRATION.md)
- [Test results](REGRESSION_RESULTS.json) and [asset preservation](protected_after.json)

The accepted results are F0_attempt_001, F1_attempt_002 and F3_attempt_002.
Earlier attempt_001 results and pre-correction failure logs were preserved. No training scores were selected.
The graph manifest is in F3_attempt_002/GRAPH_MANIFEST.json. The 8 gpickle files are separate candidate assets.
The previous formal commands cannot start training on them directly.

Run the verification commands in the existing mando environment without installing dependencies.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export OMP_NUM_THREADS=2
export MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/state/stage_f/tests
python -B scripts/DFG/experiments/audit/state_aware_ddg_stage_f/verify_delivery.py --validate-only
```

See IMPLEMENTATION_REPORT for full regression commands. The F0/F1/F3 generation scripts require fresh output directories.
The current auxiliary workflow binds explicitly to the accepted upstream attempts in this batch. It is not a general controller for arbitrary experiment versions.
