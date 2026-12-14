# DDG graph entry points and direction constraints

Codex, 2026-10-19. Step 1 documents the entry points without changing the original loader or frozen experiments.

## 1. Graph support by entry point

| Entry point (supplementary validation argument) | Implementation | Supported graphs |
|---|---|---|
| `legacy` | Original training entry via `sco_models/graph_utils.py:426–445 reflect_graph` | Original CFG/CG and E1/E2 augmented only by DATA_DEF_USE |
| `stage_f` | `scripts/DFG/state/stage_f/model_adapter.py:4–21` | Original graph, E2, E3a and E3b. Adapts graph direction only and provides no complete trainer |
| `e23_pilot` | `scripts/DFG/experiments/e23_pilot/model.py:19,49–51,97–103` | Current formal E2/E3a/E3b model assembly. H1/H2 reuse this model and fit procedure |

The earlier Stage E implementation in `scripts/DFG/state/model_adapter.py` is excluded from validation as a Stage F entry supporting all ordering relations.

At line 432 the original `reflect_graph` preserves the forward direction only for `DATA_DEF_USE` and reflects other relations as usual. Passing E3a/E3b directly to legacy training scripts may therefore add reverse messages under the same state relation names. Stage F first separates the four added relations, applies the original reflection only to base edges and then restores the forward augmentation relations unchanged.

The four relations are defined in `scripts/DFG/state/stage_f/__init__.py:3`.
- DATA_DEF_USE
- STATE_DEF_USE
- STATE_ACCESS_ORDER
- EXTERNAL_CALL_BEFORE_STATE_WRITE

## 2. New supplementary API

```python
from scripts.DFG.experiments.stage_i_diagnostics.entry_validation import validate_entry
audit = validate_entry(graph, "e23_pilot")
```

The validator checks the following properties.
1. The input is a directed multigraph with node_type on each node and edge_type on each edge.
2. Ordinary CFG/CG relations are preserved without requiring a fixed allowlist of base relations or removing edges.
3. Unsupported relations using reserved prefixes (DATA_/STATE_/REV_/EXTERNAL_CALL_) are rejected.
4. The legacy entry rejects graphs with state relations. Unknown entry points are rejected.
5. The output includes JSON-serializable relation counts, canonical relations and direction policy. The original graph remains unchanged.

**The caller must invoke this supplementary API explicitly.** Running the original training scripts directly bypasses the check. This revision leaves those scripts unchanged, so compatibility cannot be guaranteed for every legacy command.

The function checks only compatibility of relation directions. Existing checks of label, feature and source SHA digests, dictionaries, model inputs, checkpoints and receipts remain necessary. The function accepts ordinary relation names from the original graph without independently certifying their semantics.

## 3. Frozen experiments and current diagnostic entry points

- Historical Stage G uses `scripts.DFG.experiments.e23_pilot`.
- Historical H1 uses `scripts.DFG.experiments.e23_cv.control` and H2 uses `scripts.DFG.experiments.e23_h2.control`.
- All 90 results are complete. These diagnostics permit neither resealing nor retraining.
- Current diagnostics reside only in `scripts/DFG/experiments/stage_i_diagnostics/`. See its README for commands.
- Use only existing checkpoints and restore the original canonical dictionaries. Do not create model parameters during scoring.
- Zeroing messages retains relation registration and the aggregation denominator. This intervention differs from edge removal and cannot transform E3b into a retrained E3a.

## 4. Validation tests

```bash
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
conda activate mando
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/stage_i_diagnostics/tests/test_entry_validation.py
```

Tests compare the actual Stage F implementation against legacy reflect_graph. Ordinary edges retain the original reflection policy and DATA_DEF_USE remains forward. Stage F keeps the three state and ordering relations forward while the legacy loader reflects them. Further checks cover unknown entry points and augmentation relations, missing metadata, directed multigraphs, parallel edges, original graph preservation and JSON-safe output.

2026-10-19 executable test result: **25 passed, 0 failed, 0 skipped**; 4 existing DGL distutils deprecation warnings. The test does not modify model/training files.
