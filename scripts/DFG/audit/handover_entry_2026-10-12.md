

#### 2026-10-12 | Phase I of the DDG implemented (modified by Codex)

This entry documents the current implementation. It supersedes earlier descriptions of the DDG as unimplemented and recommendations to use `Test_code` or require mapping support in the first release. The earlier entries remain in the record. For this iteration, the user requested intraprocedural forward definition–use analysis with only one new edge type, `DATA_DEF_USE`. Reverse relations (REV) were deferred. No variable nodes were to be added.

- All new logic, tests, examples and audits are under `scripts/DFG/`. The only change to production code was in `sco_models/graph_utils.py::reflect_graph`. It preserves the direction of the exact relation name `DATA_DEF_USE` and retains the previous reflection behavior for existing relations.
- The implementation includes two AST views with UTF-8 coordinates, version-specific scoping, scalar DEF/USE extraction, a separate semantic CFG, fixed-point reaching definitions, strict projection onto the original HCG, checks of graph invariants after edge insertion, a `use_ddg` switch and separate checkpoint input and schema validation.
- The tokenizer, HGT core, two-stage detection procedure, labels, early stopping, learning rate and gradient fix are unchanged. All nodes and original edges are retained. In complex or uncertain cases, the graph is preserved and a fallback is reported.
- **140 tests passed (121 DDG tests and 19 original tests).** With `inside_token`, both HGT models passed checks for forward and backward propagation, DDG relation gradients, parameter updates and checkpoint reloading. For E0, weights and evaluation outputs matched those obtained with the original reflection function bit for bit.
- The minimal example used the actual cached CodeT5p-770m tokenizer and the original `encode_ids`. Adding 7 `DATA_DEF_USE` edges changed the graph from 11 nodes and 12 edges to 11 nodes and 19 edges. The node and contract models each ran one optimization step and reproduced their outputs exactly after reloading. **There are no new formal F1 results.**
- In single-file tests on real `buggy_18` graphs, both the authors' and local graphs gained 74 edges for reentrancy and 114 for access control. Edges matched when aligned by original source span. Base attributes were unchanged. For each category, 10 unmapped facts arose from 5 `emit` statements without HCG nodes. No nearest-line heuristic was used.
- Review identified a granularity error in the projection of the `for` update. The corrected projection maps `i++` to its own original node instead of the entire loop header. The HCG and CFG are unchanged. Modifiers, reference types and complex side effects still trigger fallback.
- The source SHA at original graph generation is generally unknown. This audit records the supplied source digest and checks node text and anchors for consistency. It cannot establish that the authors' entire historical generation process was reproduced.
- Coverage applies only to supported scalar facts. Full state and mapping analysis, interprocedural analysis, localization of implicit returns, a cascade for arbitrary input source code and a complete ablation runner remain unimplemented. Preserving labels controls one experimental variable. It establishes neither absolute label correctness nor a guaranteed benefit from the DDG.
- A full E0/E1 experiment still requires fixed folds, labels, tokens, best/last checkpoint conventions and seeds, with shared parameters initialized consistently in each fold. The original trainer does not invoke the new schema validator automatically.

Documentation and artifacts

- `scripts/DFG/IMPLEMENTATION_NOTES.md` records files, rationale, logic, tests and outstanding issues for all ten phases.
- **Section 12** of `docs/training_changes_2026-10-07.md` describes the changes and rollback procedure.
- `scripts/DFG/README.md` provides commands for verification, enabling or disabling augmentation, adding edges and integrating with training.
- `scripts/DFG/artifacts/minimal_20261012_v1/result.json` contains the minimal end-to-end results. The phase logs are in `audit/phase*.log`.
- `scripts/DFG/audit/real_projection_probe.json` documents the single-file audit of the authors' and local graphs for both categories.
- `scripts/DFG/audit/implementation_before_2026-10-12.json` and `implementation_after_2026-10-12.json` record checks of scope and digests. Snapshots of the original code and documents are in the same directory.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
export TREE_SITTER_LIB_DIR="$PWD/build/linux-x86_64"
PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests tests/test_graph_utils.py tests/test_model_imports.py \
  tests/test_classifier_cli.py tests/test_early_stopping.py
~~~

The simplest rollback is to use the original graph or `--no_ddg`. The reflection function can remain in place. If the code integration must be undone, verify the file digest and remove only the exact `DDG FORWARD FIX` branch. Avoid restoring the entire file with `git restore`. At the time of this implementation, the two original proposals and the analysis report of 2026-10-11 remained unchanged.
