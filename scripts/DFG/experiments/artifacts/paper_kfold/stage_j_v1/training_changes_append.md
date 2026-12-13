

## 24. 2026-10-19 Stage J integrated DDG construction entry point and coverage recovery (Codex)

**24.1 Authorization, design choices and version**

The user requested completion of the integrated DDG component based on prior recommendations. Given the inheritance fallback and error coverage evidence from Stage I, the separate implementation proceeded from restricted inheritance to restricted modifiers, exact projection, fusion and audit. Semantic validation preceded any consideration of retraining. An end-to-end workflow cannot establish complete Solidity analysis. Reverse relations, control dependence and interprocedural summaries still require separate designs.

The development tree ge-sc-llm-ddg-v11 remained at HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. The original tree remained at HEAD `f3dfc17908029355c5fc45d6d3932f203068fcf5`. The implementation version was ddg-stage-j-coverage-v1 and the batch was stage_j_v1. The original DDG/Stage F, HGT, tokenizer, trainer, authors' labels and earlier experiments remained unchanged. No pull, checkout, reset, commit or push occurred. Modifications, execution and analysis by Codex, completed 2026-10-19 UTC.

**24.2 New files, rationale and main logic**

The main new directory is `scripts/DFG/state/stage_j/`. Earlier implementations remain in place.

- binding.py supports uniquely resolved base contracts within a source, rightmost-first C3 linearization, diamond deduplication, parameterless base contracts and limited interface declarations. It records declaration spans and owner identities. Name conflicts, imports, cycles, ambiguous base resolution, libraries and base arguments trigger fallback. The implementation never guesses overload dispatch.
- modifiers.py supports a single parameterless modifier with exactly one top-level placeholder at the end. The straight-line prefix supports existing expressions. Calls to require/assert must have verified built-in binding and version support. Multiple modifiers, arguments, suffixes, multiple or conditional placeholders, local declarations in the prefix and calls with unknown side effects are rejected.
- analyzer.py runs the previous Stage F first, reuses successful results and retries only functions that fell back. The separate semantic CFG follows parameter entry → modifier prefix → function body, preserving the model CFG/CG. It reuses earlier state-location, extraction and reaching-definitions logic. No partial facts survive a failed function. Legacy constructors and runtime functions are recorded separately to avoid counting constructor recovery as improved runtime coverage.
- configuration.py specifies use_ddg, add_scalar, state_mode (off/def_use/orders), recovery (frozen/inheritance/modifiers) and an iteration limit. Disabling augmentation copies the input graph exactly without removing pre-existing DDG edges. Restoring the baseline requires supplying the original baseline input.
- pipeline.py coordinates the scalar module, version and source-file analysis, original exact Projector and materializer. New facts include coverage provenance and materializer/producer versions. Fingerprints are rechecked at completion. A second augmentation of an existing state graph is prohibited. Node IDs, tokens, labels and base edges remain unchanged. Missing projections retain the original graph without inferring nearest lines.
- cli.py requires explicit local graph and source SHA digests, rejects overwrites and exports enhanced.gpickle, audit and manifest. It reuses the Stage F DGL adapter for four forward relation types and checks actual canonical edge counts. It leaves training scripts unchanged.
- tests/__init__.py, test_semantics.py and test_pipeline.py add 54 tests for inheritance, binding, modifiers, fallback, projection, KILL, independence from labels and features, multiple relations at identical endpoints, configuration and the original HGT interface.
- README.md and DESIGN_AND_ACCEPTANCE.md document overall architecture, implementation limits, references to official language rules, actual entry points and commands.
- scripts/DFG/experiments/stage_j_coverage/run.py and its README cover graphs derived from frozen manifests for four tasks in three modes, source SHA, separate plans, seals, receipts and incremental coverage statistics. No training code is included.

Most recovery occurred in state analysis. The original scalar DATA_DEF_USE rules were unchanged. This batch used frozen E2 inputs, preserving scalar edges directly. The general entry point can invoke add_scalar on the original HCG to reuse the existing module. Data dependence facts are projected onto the same statement nodes and fused with CFG/CG relations without creating variable nodes or a separate graph encoder.

**24.3 Fallback, direction and invariants**

Successful Stage F functions retain their original interpretations. Unknown or unsupported cases trigger function-level fallback without leaving provisional DDG facts. All original graph samples remain. Unprojected writes still perform KILL and unprojected control structures remain in the analysis IR. When original HCG anchors are missing, only unprojectable facts are discarded. No nodes are added and no nearest lines are inferred.

DATA_DEF_USE, STATE_DEF_USE, STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE are all forward relations. Augmentations are materialized before schema extraction. Distinct relations at the same endpoints are retained. Repeated evidence for a relation is merged into one edge and saved in a side table. State order is distinct from def–use. A modifier permission check alone does not establish control dependence. Existing semantics for terminating built-ins and state HAVOC are preserved.

The new semantics use neither labels nor token values. Corresponding perturbation tests passed. The original uncertainty about label semantics persists in the new graphs. No relabeling was performed, and this work cannot resolve the provenance of the authors' annotations.

**24.4 Real graph generation and results**

The separate batch is `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build`. Inputs came from e23_pilot_v1/input_manifest. The accepted Stage F sidecar was verified against the delivery digest. Its observed identity was bound to this batch and cannot be retroactively certified by the old H2 seal.

Each of the four tasks used frozen/inheritance/modifiers modes, yielding 12 graphs. The frozen mode reproduced the original E3b set of state relations. The other two modes retained relations monotonically. All original graph fingerprint checks and actual DGL direction counts passed.

| Task | Files / nodes | Analyzable before → after recovery | Recovered functions / runtime subset | Added state relations | Targets gaining upstream context |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 142/18312 | 1316→2033 | 717/700 | 863 | 464 |
| Access control / contract | 114/13432 | 1299→2045 | 746/738 | 70 | 123 |
| Reentrancy / node | 71/12036 | 899→1372 | 473/470 | 806 | 415 |
| Access control / node | 57/7710 | 965→1482 | 517/514 | 40 | 89 |

Final counts of STATE_DEF_USE/STATE_ACCESS_ORDER/EXTERNAL_CALL_BEFORE_STATE_WRITE were 9/1388/866 for reentrancy contracts, 14/100/0 for access control contracts, 4/1322/859 for reentrancy nodes and 5/55/0 for access control nodes. Each node task gained 1 STATE_DEF_USE edge, again from a buggy_16 constructor. Sparse runtime DU coverage remains unresolved.

The function totals of 3388/3043/2045/1958 matched the accepted F1 results file by file. The additional 16/105 contract function records in the old Stage I static tables were all file_fallback records from 2/6 files with insufficient version evidence or versions crossing scope regimes. The original graphs for these files were retained in this batch without function analysis. See function_population_note.json.

**24.5 Postprocessing, difficult files and semantic evidence from real cases**

New artifact-level audit_coverage.py/v2.py scripts align earlier E2/E3b best predictions by task/file/sourceSHA/nodeID and original target. These diagnostics operate only after graph construction. Error labels are excluded from analysis inputs.

Of 425 earlier reentrancy E3b errors, 39 entered the local two-layer region of new edges and 6 gained new upstream nodes. All 196 prior access control errors remained outside the region. The corresponding earlier E2 counts were 439/39/8 and 206/0/0. The local region cannot bound causal effects of new training. Shared parameters and canonical aggregation may affect nodes beyond it. New edges alone cannot establish gains.

Reentrancy file buggy_18 gained 17 relations and recovered 18 functions. Of 275 earlier errors, 37 came within the local region and 6 gained new context. The 12 new relations in buggy_36 left all 58 earlier errors uncovered. Access control files buggy_18/26 recovered 33/30 functions with 0 new model edges. Their 94/42 previous errors remained uncovered.

Codex checked the source evidence. In reentrancy buggy_18, a read on line 249 followed by a reset to zero on line 251 in claimReward_re_ent18 produced STATE_ACCESS_ORDER without inventing a reverse def–use edge. In access control buggy_17, onlyOwner reading owner on line 63 followed by a write to owner on line 68 yielded state access order without creating a permission control edge. Complete SHA digests, original node IDs, byte anchors and source appear in opportunity_v2/new_edge_cases.json. This is neither an independent human oracle nor compilation validation.

Postprocessing v1 failed while writing the table because the contract and node CSV fields differed. The failed script and logs were retained. Version v2 writes the union of columns to opportunity_v2, preserving graph construction code, graphs and statistical definitions. A test_pipeline module name collision during initial collection of the full DDG pytest suite was resolved by adding __init__.py to the new tests directory. No tests were removed or weakened.

**24.6 Tests, acceptance commands and observations**

Commands ran in the mando environment in the development tree with TREE_SITTER_LIB_DIR pointing to the original project's existing build/linux-x86_64 directory.

~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests scripts/DFG/state/tests scripts/DFG/state/stage_f/tests scripts/DFG/state/stage_j/tests
python -B -m pytest -q -p no:cacheprovider tests
python -B -m scripts.verify_h1_archive
python -B -m scripts.verify_h2_archive
~~~

The DDG suite recorded 377 passes (including 54 new tests), 0 failures or skips and 28 existing DGL/NetworkX deprecation warnings. The original project recorded 25 passes, 0 failures or skips and 7 existing TensorBoard/DGL/NetworkX warnings. Synthetic HGTLayer forward passes, finite nonzero relation gradients and checkpoint reloading passed with optimizer_steps=0. Invariants, SHA and schema checks passed for 12 real graphs. Read-only archive verification passed for H1 with 52+8=60 and H2 with 26+4=30.

The following command generated the actual graphs.
~~~bash
python -B -m scripts.DFG.experiments.stage_j_coverage.run \
  --input-manifest scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/input_manifest.json \
  --output scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build
~~~
The directory already exists, so repeating the command will result in rejection of the overwrite. See state/stage_j/README for the general entry point and source manifest format. Output includes enhanced.gpickle/audit.json/manifest.json for each mode and a batch plan/seal/receipt. New graphs cannot directly replace the inputs in a frozen training plan. Graph, schema and initialization require separate bindings.

**24.7 Work outside this phase, remaining limits and protection**

There was no new formal training, short GPU check, extension to the other five categories, reverse DDG, control dependence or interprocedural summary. No new solc version was downloaded or run. New examples are parsing and static semantics fixtures without compilation checks. Successful parsing cannot establish validity.

First verify the recovered facts and remaining gaps in error coverage. Create a separate experimental plan for the new candidate graphs before running short checks. Uncovered permission semantics in access control require a separate small control dependence oracle. They cannot be counted as state DU.

SHA digests for 183 previous code and user files were unchanged. The 4 documents in both working trees received only append-only updates. Original graphs, labels, tokens, plans, seals and weights remained unchanged. The user's original auto_version_solc.py retained SHA `bf3365c32f65f4c51932478eb54687a53c6aaad932f8f56a4d58687aaa493f31`. See stage_j_v1/protected_after.json and delivery_manifest.json for the protection and complete delivery inventories. The main report is STAGE_J_RESULT_REPORT.md. Work stopped at completion without automatic training. Modifications and analysis by Codex.
