# Stage J integrated DDG construction interface

Updated on 2026-10-19. Implemented and verified by Codex in the `ge-sc-llm-ddg-v11` worktree.

This directory combines the existing scalar DDG, state analysis, ordering relations and exact projection in a configurable graph construction interface. It adds restricted recovery for same-source inheritance and prefix modifiers. The interface reuses original model nodes and adds only typed relations. No separately trained trio of encoders or vector concatenation is involved. Previous Stage F and Stage G/H results remain intact.

## Graph construction workflow

```mermaid
flowchart LR
  S[Original Solidity source and version evidence] --> A[Scope and call binding]
  A --> C[Independent semantic CFG]
  C --> D[Scalar and state DEF/USE and reaching definitions]
  D --> O[State access order and writes after calls]
  H[Fixed CFG+CG heterogeneous graph] --> P[Exact projection via AST and source anchors]
  D --> P
  O --> P
  P --> M[Multiple relations fused over the same nodes]
  M --> V[Invariants for nodes, labels, features and base edges]
  V --> R[DGL schema preserving four forward augmentation relations]
  R --> T[Compatibility check for the original HGT interface]
```

The semantic CFG is used only for analysis and leaves the model CFG/CG intact. Treating dependency facts as a separate DFG edge set before projection and fusion with the HCG implements parallel graph construction and subsequent fusion when nodes are shared. There are no variable nodes, new labels or additional tokens.

## Four relations

| Relation | Meaning |
|---|---|
| DATA_DEF_USE | Reaching definition → use of a local scalar, reusing the existing implementation |
| STATE_DEF_USE | Reaching write → read at a verified common state location |
| STATE_ACCESS_ORDER | Access order at the same state location, distinct from def–use |
| EXTERNAL_CALL_BEFORE_STATE_WRITE | External call → subsequent state write along a CFG path |

All edges are forward. No reverse relations, control dependencies or interprocedural summaries are added. A CFG path witness alone cannot establish executability through satisfaction of all path conditions.

## File responsibilities

| File | Responsibility |
|---|---|
| configuration.py | DDG disabling, state relation subsets and recovery scope |
| binding.py | Unique base binding within one source, rightmost-first C3 checks and member declaration identity |
| modifiers.py | Validation of uniquely bound parameterless prefix modifiers with a single final placeholder |
| analyzer.py | Retry only original Stage F fallback cases, reuse successful results and discard partial state facts on failure |
| pipeline.py | Unified analysis, projection, materialization, evidence provenance and invariant checks |
| cli.py | Input SHA verification, independent outputs, canonical schema and direction checks |
| tests/ | 54 new regression tests for semantics, fusion and interfaces |

See [DESIGN_AND_ACCEPTANCE.md](DESIGN_AND_ACCEPTANCE.md) for detailed limits.

## Python interface

```python
from scripts.DFG.state.stage_j.configuration import DDGConfig
from scripts.DFG.state.stage_j.pipeline import prepare_graph

enhanced, audit = prepare_graph(
    hcg,
    sources={"example.sol": original_source_text},
    metadata={"example.sol": verified_version_metadata},
    config=DDGConfig(add_scalar=True, state_mode="orders", recovery="modifiers"),
)
```

- For an original HCG, `add_scalar=True` first reuses the existing scalar module without expanding its support.
- For an existing frozen E2 graph, `add_scalar=False` preserves existing DATA_DEF_USE edges.
- `state_mode="def_use"` materializes only STATE_DEF_USE. The `"orders"` setting also materializes both state ordering relations. The `"off"` setting adds no state edges.
- `recovery="frozen"` reproduces Stage F. The `"inheritance"` setting enables restricted inheritance and `"modifiers"` additionally enables restricted modifiers.
- `use_ddg=False` copies the input graph exactly without parsing source code. **It never removes DDG relations from an already augmented graph.** Supply the original baseline graph to recover that baseline.
- With state analysis enabled, inputs already containing state relations are rejected to avoid mixing two versions of facts in one graph.
- Unsupported states or calls in the source follow existing fallback rules, retaining the sample. Unmapped writes still perform KILL during analysis. No nodes are inferred from the nearest line number.

## Command-line interface

Run from the development worktree in the existing mando environment.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
```

The generic CLI accepts only trusted local pickle files. Supply the actual graph path and SHA digest and use a fresh output directory.

```bash
python -B -m scripts.DFG.state.stage_j.cli \
  --graph /absolute/path/to/hcg.gpickle \
  --graph-sha256 ACTUAL_SHA256 \
  --sources /absolute/path/to/sources.json \
  --output /absolute/path/to/new_output \
  --add-scalar --state-mode orders --recovery modifiers
```

The keys in `sources.json` correspond to source_file values in the graph.

```json
{
  "sources": {
    "example.sol": {
      "path": "/absolute/path/to/example.sol",
      "sha256": "ACTUAL_SOURCE_SHA256",
      "metadata": null
    }
  }
}
```

Metadata may be null when the pragma provides sufficient evidence. Use existing verified version metadata where available. A broad pragma range cannot justify assuming a single version. The CLI verifies the graph and source manifest even with `--disable-ddg`. The disabled Python interface requires no source files.

The outputs `enhanced.gpickle`, `audit.json` and `manifest.json` include graph and source identities, configuration, fact tables, fallback reasons, graph fingerprints, schema and relation counts. Existing outputs cannot be overwritten.

For graph construction on the four real tasks, see the [stage_j_coverage README](../../experiments/stage_j_coverage/README.md). Results appear in `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/STAGE_J_RESULT_REPORT.md`.

## Model interface constraints

The interface calls the original Stage F direction adapter. The original CFG/CG follows its existing policy while all four augmentation relations remain forward. Synthetic forward, backward gradient and checkpoint reload tests passed on the actual HGTLayer with optimizer_steps=0.

**Do not pass new state graphs directly to the old train_node.sh/train_contractlevel.sh scripts.** The generic loader cannot guarantee the directions of all four relations. The existing e23_pilot has the correct adapter, but its historical plans freeze graph SHA digests. Replacing those graphs would invalidate the original batch identity. This stage produced only candidate graphs and acceptance records. New formal training requires separate bindings for graphs, schemas, shared initializations and plans. Neither HGT nor the original training scripts changed. No new training was run.
