

**12. Phase I of the intraprocedural forward DDG (Codex, 2026-10-12)**

**12.1 Timing, attribution and authorization**

Modified by **Codex**. Dates follow America/New_York time. Acceptance digests were verified at 02:03 EDT / 06:03 UTC on 2026-10-12. This timestamp records verification and differs in purpose from the Git commit timestamp. The user explicitly authorized implementation of Phases 1–10 and updates to this training document and `HANDOVER.md`.

All new DDG core modules, tests, analyses, examples and audits reside under `scripts/DFG/`. The only change to existing production code was one branch in `reflect_graph` in `sco_models/graph_utils.py`. The tokenizer, HGT core, classification tasks, gradient fix, early stopping, learning rate, splits and saving mechanism remain unchanged.

Pre-existing changes in the workspace must be excluded when attributing work to this iteration. See [IMPLEMENTATION_NOTES.md](../scripts/DFG/IMPLEMENTATION_NOTES.md) for the full implementation record and [README.md](../scripts/DFG/README.md) for entry points.

**12.2 Relationship to the previous analysis**

On 2026-10-11, Codex added only `DDG_INTEGRATION_ANALYSIS_2026-10-11.md` and `audit/review_manifest_2026-10-11.json`. The algorithm and training were unchanged. That review demonstrated in memory that the existing CFG could connect a `return` to a following statement. It also checked alignment between the authors' and local nodes for two categories and examined HGT reflection behavior. These were analytical checks preceding DDG implementation.

The user's latest requirements took precedence. The implementation covers only intraprocedural definition–use analysis and adds only `DATA_DEF_USE`. It introduces no variable nodes and defers REV. The full ablation runner, per-fold alignment of shared parameters, REV and the cascade for arbitrary source inputs in the preceding report remain outside the completed work. The earlier HANDOVER recommendations to use `Test_code` and require mapping support in the first release are historical. Explicit authorization for the present iteration determined its scope.

**12.3 Files, logic and tests by phase**

The table gives cumulative test counts at the end of each phase. Subsequent corrections are recorded separately. The final suite had 140 passing tests.

| Phase | New files under `scripts/DFG` | Changes, rationale and core logic | Tests and limitations |
| --- | --- | --- | --- |
| 1 | `__init__.py`, `models.py`, `tests/test_models.py` | Immutable source, symbol and event identities and internal CFG structures. No model variable nodes | 2 passed. Data structures alone do not implement language semantics |
| 2 | `frontend.py`, `symbol_table.py`, `tests/test_frontend.py`, `tests/test_symbols.py` | Raw and compatibility ASTs, UTF-8 spans, version-specific scoping and unique declaration IDs | 26 passed. Complex types, ambiguous versions and same-name references in modern initializers trigger fallback |
| 3 | `access_extractor.py`, `tests/test_access.py` | USE precedes DEF within events. Supports assignment, compound assignment, increment, `delete` and tuples. Even an unknown RHS kills the assigned scalar's previous definition | 46 passed. Uncertain side effects trigger fallback. Storage is kept distinct from local variables |
| 4 | `semantic_cfg.py`, `reaching_definitions.py` and two tests | Independent control flow, static defID, GEN/KILL, worklist convergence and extraction of facts after convergence. Unreachable blocks are excluded | 70 passed. Modifiers, assembly and `try` trigger fallback. Existing HCG defects were left unchanged |
| 5 | `ddg_builder.py`, `tests/test_ddg_builder.py` | Aggregate direct facts, deduplicate identical relations with identical endpoints and retain evidence for multiple symbols | 79 passed. No closure. Self-loop facts are retained without emitting edges |
| 6 | `projection.py`, `tests/test_projection.py` | Verify unique matches by file, AST ID, type, code and coordinates. Avoid nearest-line guesses for missing nodes | 88 passed. Missing nodes, including some `emit` statements, reduce coverage |
| 7 | `pipeline.py`, `graph_audit.py`, `tests/test_pipeline.py`, initial `test_model_integration.py` | Add edges to a deep copy and check invariants. Preserve `DATA_DEF_USE` direction in the original `reflect_graph` | 102 passed, including existing graph utilities. Only `inside_token` has been validated |
| 8 | `model_validation.py` and extended model tests | Forward and backward passes for node and contract models, DDG gradients, updates, schema and input digests and reloading | 115 passed, including 20 integration tests. The original trainer does not invoke the new validator automatically |
| 9 | `configuration.py`, `cli.py`, `tests/test_configuration.py` | `use_ddg` defaults to `false`. Derive E0/E1 from the same original graph. Require a new directory, prevent overwrites, record input digests and read outputs back | 121 passed. No token generation or label changes. Retain and report samples with missing sources |
| 10 | `demo.py`, `tests/fixtures/minimal.sol`, `tests/test_end_to_end.py` | Original generator, actual cached tokenizer, existing `encode_ids`, DDG and one update and reload for each model | 121 DDG tests + 19 original tests = 140 passed. No formal K-fold or F1 results |

Test logs are in `scripts/DFG/audit/phase*.log`. Other records include `README.md`, `IMPLEMENTATION_NOTES.md`, this section, the appended HANDOVER entry, digests before and after execution and rollback snapshots. The two original DFG proposals were unchanged during implementation.

**12.4 Sole integration point in the original production code**

In `sco_models/graph_utils.py`, `reflect_graph` originally began at line 426. The new branch sits inside the `for metapath, value` loop before the original reflection conditional.

~~~python
# DDG FORWARD FIX (Codex, 2026-10-12): only the new relation is directed.
# Original behavior below reflected every relation, including DDG.
# Removing this branch restores the original behavior; no base edge changes.
if metapath[1] == "DATA_DEF_USE":
    symmetrical_data[metapath] = value
    continue
~~~

All remaining reflection branches have been retained unchanged. The existing code and explanatory comments preserve the original behavior without duplicating the full function. The snapshot is in `scripts/DFG/audit/graph_utils_before_2026-10-12.py.txt`.

The existing `generate_hetero_graph_data` automatically constructs meta-relations by `(src.node_type, edge_type, dst.node_type)` and required no changes. Both HGT models instantiate new relation parameters directly from the augmented graph without changes to `HGTLayer`. Additional edge types increase the number of canonical relations and parameters, precluding a claim of identical model parameter counts.

**12.5 Review findings and targeted corrections**

1. The front end initially omitted string contents when comparing leaf nodes. It now compares complete literal tokens. A new test requires rejection when preprocessing changes a string. Multiple pragmas currently trigger fallback so that `experimental` cannot conceal conflicting versions.
2. Pytest interpreted the test helper named `setup` as a lifecycle function, causing 18 setup errors on the first run. Renaming only the test helper resolved the issue without changing the algorithm.
3. Comments are filtered first to preserve the semantics of bare `return`, `throw` and `for` conditions. The actual AST of ordinary `revert` arguments can include `parenthesized_expression` in addition to `revert_arguments`. Extraction was corrected accordingly.
4. Potential shadowing of a terminating built-in by a same-name user function, import or inheritance triggers conservative fallback to avoid misclassifying subsequent code as unreachable.
5. The original HCG contains a separate `i++` node for the update in a `for` loop. Mapping it to the entire loop header was incorrect. Acceptance testing was paused and the issue documented. The correction uses the update's own span and adds a real-graph oracle test. The corrected suite reached 103 passing tests. A `for` initializer without an independent node still maps to the loop header. This is a projection granularity limitation.
6. The contract model accepts node features without storing a `node_feature` attribute. The new validator initially assumed that this attribute existed, causing two test failures. Only the external check was changed to compare the actual `inp` with tokens. No model attribute was added. All 20 model integration tests ultimately passed.
7. HGT already handled isolated types through a zero-message branch. This iteration verified that behavior. The original implementation retains credit for the fix.

**12.6 Invariants and empirical checks**

- The input graph remains unchanged. The augmented graph is checked field by field for node order, IDs, types, `code`, token bytes, shape and dtype, vulnerability annotations, source fields, file assignments and the types, endpoints, keys and multiplicities of existing edges.
- DDG decisions are independent of vulnerability labels. Shuffling those labels leaves dependency edges unchanged. The projector's `label` is an AST identifier string distinct from `node_info_vulnerabilities`.
- Unsupported functions remain in the output HCG without unverified data edges. Certain storage expressions may read known local indices. This does not imply support for dependencies on storage contents.
- Both same-type and cross-type `DATA_DEF_USE` edges in DGL preserve the input direction exactly. No reverse edges with the same name or REV relations are generated automatically.
- With identical seeds, the frozen previous and new reflection functions yielded E0 models with bitwise-identical weights and evaluation logits.
- The audit covers current source SHA digests and consistency between actual code and anchors. Because the original graphs generally lack generation-time source SHA digests, the exact historical provenance of the authors' source cannot be fully reconstructed.

Real single-file audit (`audit/real_projection_probe.json`)

| Category | Matching nodes in the authors' and local graphs | Supported functions | Facts / projected facts | Added edges |
| --- | --- | --- | --- | --- |
| Reentrancy `buggy_18.sol` | 383 ordinary + 41 synthetic | 45/69 | 96/86 | 74 |
| Access control `buggy_18.sol` | 273 ordinary + 11 synthetic | 60/67 | 156/146 | 114 |

The added edges matched across versions after alignment by original source span. In each category, 10 unprojected facts corresponded to 5 `emit` statements with no original HCG nodes. Support and projection rates apply only to the current analysis scope. They do not establish completeness of data dependencies across the Solidity program.

Minimal example using the actual tokenizer (`artifacts/minimal_20261012_v1/result.json`)

| Item | Result |
| --- | --- |
| Tokenizer | Locally cached `Salesforce/codet5p-770m` without a full LLM forward pass |
| Features | Original `encode_ids`, `float32[512]` |
| Original → augmented graph | 11 nodes / 12 edges → 11 nodes / 19 edges |
| Added relation | 7 `DATA_DEF_USE` edges, no REV |
| Node / contract output | `[11,2]` / `[1,2]` |
| DDG `relation_msg` gradient L1 norm | 3.91129184 / 5.12457860 |
| Update and reload | Both models passed. Reloaded logits were bitwise identical |

The uniformly clean labels in the example serve only to check interfaces. The example does not evaluate vulnerability annotations. Neither its loss nor its predictions support claims about detection performance. Occasional jumps in the host clock caused anomalous pytest durations, so logged times were excluded from performance comparisons.

**12.7 Terminal commands and artifacts**

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
export TREE_SITTER_LIB_DIR="$PWD/build/linux-x86_64"

PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests \
  tests/test_graph_utils.py tests/test_model_imports.py \
  tests/test_classifier_cli.py tests/test_early_stopping.py

python -B -m scripts.DFG.demo \
  --output scripts/DFG/artifacts/minimal_manual_v1
~~~

The output directory must be new. Choose a different name on subsequent runs. The minimal example performs a single update without formal fold training.

The following entry point adds edges to an existing narrow graph. The complete corpus was not processed automatically in this iteration.

~~~bash
python -B -m scripts.DFG.cli \
  --graph experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  --source_dir experiments/ge-sc-data/source_code/reentrancy/source_files \
  --output scripts/DFG/artifacts/reentrancy_narrow_forward_v1 \
  --use_ddg
~~~

For the control, supply the same original graph with `--no_ddg` and a new output directory. For the line-level task, use the original subgraph of vulnerable files as input. The existing training script accepts the new `hcg.gpickle`. The original pipeline continues to supply the label JSON. See the DFG README for detailed arguments and examples of integration with formal training.

**12.8 Outstanding issues and rollback**

- No tests remain in a failed state for this iteration. Outstanding features include complete storage, mapping and reference dependencies, interprocedural summaries, modifier execution, complex side effects, complete projection of implicit returns and a cascade for arbitrary source code.
- Formal K-fold training and F1 comparisons were not performed. The next complete E0/E1 experiment must fix labels, graphs, tokens, folds, seeds and checkpoint selection, and align shared parameter initialization during model construction for each fold. A common seed alone is insufficient.
- The new checkpoint validator runs separately. The original trainer does not invoke it automatically. Formal experiments must bind checkpoints to contract label and fold digests in addition to the graph.
- Preserving node labels cannot establish ground-truth correctness. The benefit of DDG augmentation and possible effects of template memorization remain empirical questions.
- The simplest rollback uses the original graph or `--no_ddg`. Equivalence of existing relation behavior has been verified. Do not load weights for augmented graph relations into the original graph model.
- To undo the original integration, verify the digests and remove only the `DDG FORWARD FIX` branch. Avoid restoring the entire file with `git restore` and overwriting historical work.

| File | SHA256 before implementation | SHA256 after implementation |
| --- | --- | --- |
| `sco_models/graph_utils.py` | 1bdedc8f72ae3e1abd7cfa26cd5c5c071f590ea3456af225064e13ad850bcc48 | 5da9afc69f4528b63e4acf9595588b20b06d15cf3d508a49d56f10e33116015d |

The complete manifests are `scripts/DFG/audit/implementation_before_2026-10-12.json` and `implementation_after_2026-10-12.json`. The same audit directory contains pre-edit snapshots of both documents. This section was appended with earlier records intact.
