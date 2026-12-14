# DFG v2 implementation log

## 2026-10-23 · Prompt 0 · Codex

Scope: initial inspection, input verification and reproduction of the original scalar-layer baseline only. Prompt 1 has not begun. No new DFG algorithm was implemented and no model was trained.

### New files

- `recon_graphs.py` verifies source identities, exact AST projection, graph/schema counts and the original and supported views separately.
- `recon_tokens.py` handles frozen offline sampling, elementwise comparison of 800 re-encoded token vectors and provenance verification.
- `recon_protocol.py` verifies actual configurations, frozen inner and outer splits and resource records for 90 historical fits.
- `recon_scalar.py` invokes the unmodified legacy scalar profile, retaining file-level failure denominators and fallback reasons.
- `recon_report.py` renders existing evidence as a report and rejects attempts to overwrite earlier reports. It contains no analysis algorithm.
- `RECON.md` and `recon.json` provide human-readable and machine-readable acceptance results.
- `PROGRESS.md` is this record. The complete audit and new baseline graphs are in `scripts/DFG/experiments/artifacts/dfg_v2/recon/`.

### Approved adjustment

AC contract anchor coverage under the original SourceView was only 804/922=87.20%, triggering the prescribed pause for consultation. The user approved reuse of the existing SupportedSourceView and bound version metadata. Coverage then reached 872/922=94.58%. R contracts reached 2360/2369=99.62%, R nodes 1788/1788 and AC nodes 403/403. Unknown versions still trigger fallback. No state nodes were added. The original failure evidence remains available. The legacy scalar control does not use this change.

### Acceptance results

- Tokens: 200 per task, with 800/800 matching elementwise. These are locally added CodeT5p-770m tokenizer IDs in float32[512]. No encoder was loaded.
- The original scalar layer added 3561/4032/1894/2836 edges across the four tasks. Supported function counts were 2035/3404, 2128/3148, 1210/2045 and 1550/1958.
- Regression: `python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py`, 223 passed, 29 existing deprecation warnings, 0 failed.
- The existing algorithm exactly reproduced 4/4 original nested splits in memory without rewriting the frozen lists.
- SHA digests of 11063 protected tracked files and PROMPTS.md remained unchanged. All 15 earlier untracked paths were retained. Documentation explicitly specifies the new artifact paths. The previous workspace was left intact.

### Procedures and limitations

- The current branch was already dfg-v2 and required no checkout. DNS failure prevented fetching, so the latest remote state could not be verified. There was no push, reset or migration.
- Prompt 0 required no changes to existing files, conflicting with the shared instruction to append to HANDOVER/training_changes. Under the more specific Prompt 0 restriction, this phase created new records only. Existing documents were preserved.
- No solc compilation, model training or v2 model construction occurred. Successful parsing does not establish successful compilation.
- Recovery of missing emit/revert projections is not guaranteed. No new conclusion is drawn about the semantic correctness of the authors’ labels.
- RECON details proposed protocol changes concerning G* selection using outer-test and nested checkpoint adaptation. These await user consultation and remain unimplemented.

### Next step

Prompt 0 data and regression checks passed. Prompt 1 will cover the implementation framework and model input. This phase ends here without automatically starting subsequent work.

## 2026-10-23 · Prompt 0 documentation completed across three files and GitHub synchronization deferred · Codex

### Authorization and current status

After P0 acceptance, the user explicitly requested updates to HANDOVER, the detailed training_changes log, this PROGRESS file and GitHub. When WSL could not resolve GitHub, the user explicitly deferred pushing until network recovery. Network troubleshooting stopped. Only documentation and local commits were completed in this phase.

The previous section’s statements about unchanged documents and no push describe the scope of the initial P0 execution. Subsequent explicit authorization permitted append-only updates to earlier documents, retaining all historical paragraphs. The P0 code commit is `085eb86e14f9d13f19a4f6ba937fb3fce279e13b` on branch `dfg-v2`. Prompt 1 has not started. Neither analysis algorithms nor training rules changed.

### Purpose of the three documents

- `HANDOVER.md` adds “2026-10-23 DFG v2 Prompt 0 completion and three-document addendum”, summarizing the version, approved choices, acceptance results, limitations and next steps.
- Section 38 of `docs/training_changes_2026-10-07.md` follows the existing format with 12 detailed subsections covering the roles of 8 new files, design choices in tabular form, the pause and approval process, numerical differences between source views, input graph identity, token encoding, actual learning rates and early stopping, frozen splits, scalar controls, tests, historical resource use and reasons for deferring synchronization.
- This `PROGRESS.md` updates the implementation status and points to those detailed records. All three documents received append-only updates with original byte prefixes verified. The text uses UTF-8.

### Alignment of decisions and values

The only approved adjustment remains reuse of the existing SupportedSourceView with recorded version metadata and fallback for unknown cases. AC contract coverage rose from 804/922=87.20% under SourceView to 872/922=94.58% under the approved view. R contracts reached 2360/2369=99.62%, R nodes 1788/1788 and AC nodes 403/403. Original failure evidence remains intact and the original scalar control retains the old pipeline. Tokens matched in 800/800 cases and 223 legacy regressions passed. G* selection on the outer test set and nested checkpoint adaptation remain proposals awaiting confirmation.

Only documentation consistency and protection checks were performed here. The 223 completed code regressions were not repeated and prior test timings are not reported as new measurements. Detailed sources remain RECON.md, recon.json and artifacts/dfg_v2/recon/. New documentation receipts are in `documentation_update_20261023_v1/` within the same batch. The original protection snapshot still describes the state before these documentation changes.

### Pending push and next step

The WSL fetch failed because of DNS. A read-only Windows connection attempt failed because the credential helper was unavailable. Neither verified the live remote. There was no push, force update, migration or overwriting of previous experiments. No remote access continued after the user requested a pause. The local commit remains pending push. Agreement with the remote is unverified. On resumption, fetch and check the remote first, then push dfg-v2 and verify matching commit SHA values. Only this development branch was updated. No documents in other worktrees changed and no merge into main occurred.

Prompt 1 remains the next implementation phase. This documentation update does not authorize automatically starting subsequent algorithms or full training. AI responsible for changes, review and documentation: Codex.

## 2026-10-23 · GitHub push resumed · Codex

Following renewed authorization, Prompt 0 commit 085eb86 and three-document commit e76eec1 were pushed normally to origin/dfg-v2. This entry supersedes the earlier deferred/pending status. See training_changes §38.13.

Cause: WSL still could not resolve github.com. Windows Git had network access but required explicit invocation of the existing WSL gh credential helper. Temporary per-command Git configuration enabled authentication and successful fetch/push. There was no branch protection or approval policy rejection. Local commits had succeeded. Global settings, DNS and proxy configuration were unchanged, and no credentials were printed.

This addendum was also committed and pushed on dfg-v2. Acceptance required local HEAD to match the live remote SHA. No other branch was merged and no untracked experimental assets were uploaded. Prompt 1 had not started. Code, graphs, labels and training rules remained unchanged. AI editor and verifier: Codex.


## 2026-10-23 · Prompt 1 framework, model input and model construction complete · Codex

### Version, scope and approval record

This phase started from remote revision 1f2a3088d3f5299a89e18b4f8e203412cf2faaaa. Shared context §4.1 and Prompt 1 were reviewed first. Using the existing Windows Git installation on the same WSL worktree, pull --ff-only origin dfg-v2 returned Already up to date. Neither checkout/reset nor global configuration changes occurred. Only Prompt 1 was undertaken. Prompt 2, program analysis and training were not started.

The sole design deviation concerned a requested test asserting that the original reflect operation made same-type DATA_DEF_USE bidirectional. The current graph_utils already preserves one direction. After consultation, the user explicitly selected “Agree to correct the test to reflect current code behavior (recommended).” The revised test fixes the observed behavior: DATA_DEF_USE is unidirectional, ordinary next_line is reflected and G3R separately generates explicit REV_DATA_DEF_USE. Existing code and the PROMPTS text remained unchanged.

The revised PROMPTS specifies SupportedSourceView, ProjectionView, G* selection using only inner validation and nested checkpoint wrapping. P0’s pending proposals describe an earlier status. This phase followed the new document but has yet to implement those subsequent prompts.

### Files and core logic

Added 8 files under dfg_v2:

- __init__.py defines VERSION, 4 forward relations, 4 REV relations, env_source and G0–G3R constants.
- model_input.py retains original reflection for existing edges and leaves new forward edges unreflected. G3R generates REV only at model input. It rejects disallowed profiles/relations, REV inputs, conflicts and misaligned rows within a type.
- model.py inherits the original node/contract forward methods and creates adapt_ws→gcs→classify in the original order. It supports inside_token/nodetype, reuses existing schema checks and additionally verifies v2 endpoints, features, labels and auxiliary masks.
- supervision.py handles file-based supervision on fixed graphs. Node masks and contract pooling exclude env_source. The internal auxiliary row value -1 serves only as an ignore sentinel. It is never written to the graph or represented as a clean label.
- hgt_layer.py adds an optional nonempty_mean diagnostic. It retains the original constructor and forward logic except for cross-relation aggregation. DGL canonical IDs align the stack and per-node in-degree masks. Default mean still uses the original HGTLayer.
- tests/test_model_input.py, test_model.py and test_hgt_layer.py contain 32, 28 and 5 tests, respectively.

Every copied source has a recorded path and full SHA. No FunctionType rebinding was used. The original HGT already handles missing incoming relations with zero messages, so env_source required no change to the frozen core.

### Test coverage and results

| Test group | Passed | Properties covered |
| --- | --- | --- |
| model_input | 32 | G0 key order/tensors match the original reflect and Stage F. Same- and cross-type DDG edges remain forward. The 4 REV types swap endpoints. Invalid inputs are rejected. Isolated nodes, parallel edges and graph fingerprints are preserved. Tests reflect the approved historical behavior |
| model | 28 | G0 state_dict/RNG, evaluation and training forward passes and supervision manifests match for both tasks. nodetype matches original production construction. G1–G3R forward/backward passes and new relation gradients are checked. Auxiliary nodes avoid supervision/pooling, have separate adapt_ws and retain row alignment. Invalid dictionaries/features/labels are rejected. Diagnostics require explicit activation |
| hgt_layer | 5 | Dense outputs under both norm settings have error ≤1e-6 and backward results agree. Initialization and RNG match. Tests cover sparse denominators, empty relations, zero in-degree, environment nodes without incoming edges and local_scope |
| Original DDG+graph_utils | 223 | Existing regressions remain passing |

The original generator built a small HCG from minimal.sol with 512-dimensional float32 zero tokens. Manually supplied edges tested interfaces only. Combined v2 results were 65 passed, 0 failed/skipped and 8 deprecation warnings. Earlier regressions yielded 223 passed, 0 failed/skipped and 29 existing warnings. The 288 passes do not constitute a repository-wide test run.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

Evidence under scripts/DFG/experiments/artifacts/dfg_v2/prompt1_v1/ includes before.json, both complete log/JUnit sets and validation.json. SHA digests of 11060 protected tracked files and PROMPTS remained unchanged. Three records received append-only changes with original byte prefixes verified. See training_changes §39.

### Limitations and next step

Integration covered only existing relations→DGL→original HGT→supervision/backpropagation. L1/L2/L3 semantic analysis, new env token encoding, real graph coverage, nested training/checkpoints, GPU memory acceptance and inference on new graphs remain outside this step. The inherited extend_forward is not an accepted v2 inference entry point. Prompt 9 will address inference separately. Diagnostic aggregation leaves primary mean unchanged.

No blocker was identified in this step. Passing tests on small graphs establishes neither a complete DFG nor performance improvement. Under the shared context, Prompt 1 was committed locally without pushing. Work stopped at Prompt 1. AI responsible for implementation, review and documentation: Codex.


## 2026-10-23 · Prompt 1b bidirectional primary profiles complete · Codex

### Choice and version

The user explicitly chose bidirectionality and requested Prompt 1b. This phase started from 0449355cb1b644869a45b747ad76198250783ef1. The shared context and latest prompt were read first. The command pull --ff-only origin dfg-v2 confirmed Already up to date. No checkout/reset or overwriting of earlier batches occurred. P1’s G1/G2 configurations and explicit reverse relations only for G3R describe historical behavior. This entry updates the current implementation while preserving earlier records.

The defaults are now G0, G1R, G2R, G3R and G3. The primary augmentation sequence is G1R→G2R→G3R. G3 retains the complete forward-only configuration as a direction control. Default G1/G2 were removed without silent aliases. Temporarily registering forward-only G1 required no model code changes. On both tasks, initialization and forward results matched the frozen Stage G model exactly.

### Files and rules

- Updated __init__.py with new PROFILES, forward_relations and has_reverse. Both import and dynamic access require each REV relation to have a forward counterpart.
- Updated model_input.py to generate reverse relations individually according to configuration. Eligibility for env_source follows the ENV_FLOW declaration. NetworkX stores forward edges only. REV arises solely at model input.
- Updated tests/test_model_input.py with 43 tests covering new configurations, G3/G3R on the same graph, potential confusion with same- and cross-type reflection of original WRITES_STATE edges, rejection of invalid configurations/inputs and preservation of nodes and base edges.
- Updated tests/test_model.py with 38 tests covering relation gradients for both tasks, bidirectional auxiliary node exclusion from supervision/pooling, temporary G1 and environment-context interventions under identical initialization.
- test_hgt_layer.py had no G1/G2 references. Its original 5 tests were retained and rerun. model.py, supervision.py, hgt_layer.py and the original DDG/HGT/tokenizer/training code remained unchanged.

G3/G3R on the same NX graph differ only in REV canonical relations. New reverse and forward parameters are registered under distinct canonical relations. The original DATA_DEF_USE forward-only exception and ordinary CFG/CG reflection remain unchanged. All tests for invalid inputs, cross-file connections, misaligned features/labels/dictionaries and G0 baseline equivalence were retained.

### Acceptance results and evidence

| Suite | Passed | Failed/skipped | Warnings |
| --- | --- | --- | --- |
| Full v2 suite: 43 input + 38 model + 5 diagnostic tests | 86 | 0/0 | 8 |
| Original DDG + graph_utils | 223 | 0/0 | 29 |

The 309 total excludes repeated targeted runs and does not cover the entire repository. Warnings concern only existing DGL/NetworkX deprecations. The mando environment, CPU, 2 threads and existing grammar were retained:

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

New evidence directory artifacts/dfg_v2/prompt1b_v1/ contains before.json, both log/XML sets, environment_context_probe.json and validation.json. SHA digests of 11072 protected tracked files remained unchanged. Three documents received append-only updates with original byte prefixes verified. See training_changes §40 for detailed changes and decisions.

For each profile, the environment test kept weights fixed, changed only the use-site vector in second.sol and read actual two-layer HGT outputs. On both tasks, G3 yielded an env difference of 0 for the same key across files, and perturbing the use site left env unchanged. G3R yielded an env difference of 0.22999882698 after two layers. The perturbed file’s env changed by 0.23695075512 and the unperturbed file’s by 0. File and within-type row identified each observation, verifying actual information flow beyond edge presence.

### Interpretation limits and stopping point

Only the input token is fixed. Even without incoming edges, env retains learnable projection, bias, residual and normalization components. Its representation need not equal the original token at each layer. Forward direction restricts only message paths for the corresponding relations. Original nodes may still receive other context through CFG/CG. Neither the claim that ENV_FLOW offers the largest benefit nor any F1 improvement has been verified. Sharing an environment node within a file cannot establish a common transaction or caller. These clarifications leave the approved design unchanged.

No fit, optimizer.step, GPU preflight, solc execution, actual v2 semantic graph generation or new scores occurred. Small graphs with manual features test routing only and cannot establish analyzer completeness. Prompt 2 has not begun. Work stopped after a local Prompt 1b commit under the shared context, without pushing. AI responsible for implementation, review and documentation: Codex.


## 2026-10-24 · Prompt 2 L1 extension and acceptance across four tasks complete · Codex

### Version and scope

Starting point: 55260099dc53603d5cc6f5a7a803d77fd5d77f98. The shared context/P2 and existing modules were read first. The command pull --ff-only confirmed the current version. Prompt 1b was already pushed. This phase added only 11 code/test files within v2 and appended three records. The original DDG, HGT, tokenizer, labels, fixed folds and existing model input code remained unchanged. No training, solc execution or Prompt 3 implementation occurred.

### Implementation and choices

- l1_symbols.py, l1_models.py and l1_access.py implement frozen V2Event, supplementary aggregate symbol information, declaration and scope identities, strong whole-object writes and weak member/index/push/pop/delete writes.
- l1_cfg.py replaces only the Stage J table/access components, inheriting the original CFG and restricted handling of modifiers, inheritance and terminating calls. The copied constructor source has a recorded SHA.
- l1_rd.py copies the original solver with its SHA. Weak writes only GEN, while strong writes KILL. Ordered replay within blocks remains consistent and the older IR is supported.
- l1.py directly reuses previously successful functions and retries only failed ones. Overall failure leaves no residual facts. Each fact is projected through its originating view. Duplicates and shared modifier anchors are filtered with supporting evidence retained.
- l1_build.py binds frozen inputs/P0, checks previous results by function and edge and verifies the solver and Projector. It registers the new G1R CPU model and prevents output replacement.
- tests/test_l1_access.py, test_l1_rd.py, test_l1.py and test_l1_build.py ultimately contain 38/30/19/9 tests, respectively.

No alternative design was proposed or implemented. A compatibility adjustment was necessary because the grammar parses delete a[i] as array_access(base=unary(delete,a), index=i). The v2 implementation adapts only the top-level AST target chain and retains anchors. Nested writes and writes within index expressions still trigger fallback. The original parser remains unchanged. Aggregate arguments to ordinary calls are recorded only as reads, an explicitly documented approximation excluding reference side effects and interprocedural aliasing.

### Acceptance on actual data

| Task | Previously supported→currently supported/all functions | Support before→after | Scalar edges→L1 edges |
| --- | --- | --- | --- |
| Reentrancy, contract | 2035→3128 / 3404 | 59.78%→91.89% | 3561→5659 |
| Access control, contract | 2128→2791 / 3148 | 67.60%→88.66% | 4032→5713 |
| Reentrancy, node | 1210→1960 / 2045 | 59.17%→95.84% | 1894→3419 |
| Access control, node | 1550→1856 / 1958 | 79.16%→94.79% | 2836→3889 |

P0 denominators and input identities matched all SHA references. Original nodes, attributes, labels, tokens and CFG/CG edges remained entirely unchanged. The complete RDResult matched for all 6923 previously successful task-specific function instances. Earlier projected facts and edges matched individually. These included 569/286/382/159 functions with no projected facts. The two views had matching by_ast values for 136/102/69/55 file instances. All modifier anchor fact discard counts were 0.

All four G1R CPU model schemas passed, with inside_token width 512. DATA_DEF_USE forward canonical counts were 21/22/21/22 with equal explicit REV counts, totaling 42/44/42/44. See model_schema.json for the new relations and respective edge counts. No forward passes, training or F1 calculation on actual graphs occurred.

### Audit correction, final paths and tests

The initial recovery route omitted unnamed aggregate parameters and returns because they lacked Symbol IDs. It now checks accepted declaration types and records v2_access_shape for prefix AST compatibility. Two regressions (2) were added. Only audit routes changed. Facts and model computation remained intact.

The initial artifacts/dfg_v2/l1_build/ was preserved. Final artifacts occupy its final_route_audit/ subdirectory. All four tasks passed acceptance again. Initial and final computation_fingerprint values and projected fact identities matched exactly, ruling out selection of a more favorable result.

Final results: v2 182 passed, original DDG+graph_utils 223 passed, total 405, with 0 failures/skips and 8/29 existing deprecation warnings. Evidence in artifacts/dfg_v2/prompt2_v1/ includes complete logs/XML, both graph construction logs, route_correction_comparison.json and validation.json. SHA digests of 11077 protected files remained unchanged. Three documents received append-only updates. See training_changes §41 for code details, decisions, the route cross-tabulation, Top 10 explanations and commands.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l1_build --output scripts/DFG/experiments/artifacts/dfg_v2/l1_build/final_route_audit
~~~

The commands above were executed. Outputs exist, so reruns require new paths. The final audit and summary JSON files contain full per-function records and mappings from earlier reasons to new routes or persistent fallback reasons.

### Limitations and next step

Fallback still affects 276/357/85/102 functions. Original samples and HCGs are retained. Main causes include complex modifiers, unreliable version evidence, assembly, new, inline arrays and nested writes. var tuples still trigger fallback. Aggregate base variables combine fields and elements without precise aliasing or comprehensive Solidity data flow. Expanding coverage does not guarantee an F1 gain. None of this phase’s Solidity tests were independently compiled.

Prompt 2 is complete. The L2 state anchors planned for Prompt 3 have not begun. Neither L3 nor training has started. Work stopped after a local commit under the shared convention without pushing. AI responsible for implementation, review and documentation: Codex.


## 2026-10-24 Prompt 3: L2 relations mediated by state declarations complete

Starting point: dfg-v2@80afa66681ba46f848472895eae6871957a3c7ec, matching the remote HEAD. Under the latest §4.1, the authors’ original code, frozen DDG, HGT, tokenizer, training rules, labels, folds and existing artifacts remained unchanged. AI responsible for implementation, review and documentation: Codex.

### Implementation and approved adjustment

Added projection_view.py, units.py, access_shape.py, state_binding.py, state_access.py, l2.py, l2_projection_audit.py, l2_build.py and 8 corresponding test files. The only change to existing code extracted prefix delete/update form recognition in l1_access.py into a shared pure function. Matching fingerprints after rebuilding L1 on the four tasks verified unchanged behavior. The three documents received append-only updates. See training_changes §42 for file-by-file descriptions and decisions.

ProjectionView preserves the original SourceView’s token consistency and raw/compat mappings, omitting only lexical scope mode inference. L1 does not use it. Units analyze only each node’s own expression region. For if/while, only the condition is analyzed. Separate child nodes handle their own for components. Unmapped emit/revert occurrences are never attached to parent nodes. StateBinder applies conservative callable-wide shadowing and unique C3 state binding. When Unsupported occurs, it falls back to a unique declaration in the current contract. Constants are excluded by default. Storage aliases support only direct state roots and limited unions of multiple targets.

The user approved (call_813c0a5a2e4e40c890a79d25c61b0f9a) avoiding classification of all push/pop calls as state writes by name alone. Actual receiver type is checked. Only dynamic arrays/bytes yield writes. Contract objects, fixed arrays, unknown types and related cases preserve verifiable reads and log the reason for skipping. Field/element/alias access uses the type at the selected location rather than just the root state variable. Legacy implicit storage applies only to local references with version evidence and excludes parameters/returns. Read traversal now handles the actual AST wrapper for revert_arguments. Missing HCG nodes remain unmapped.

Before correction, 2 push/pop regressions failed. All 72 related tests passed afterward. Later corpus processing overwrote the top-level source field in the first push_pop_review. That record was preserved. The corrected record supplies the right counterexample SHA, earlier events and post-fix probes and rechecks 70 corpus occurrences. This corrected the audit description without changing graphs or labels.

### Acceptance on actual data

| Task | Files/original nodes | Earlier Supported anchors→current anchors | WRITES | READS | L1 fallback functions with L2/total | Edges contributed by fallback functions |
| --- | --- | --- | ---: | ---: | --- | ---: |
| Reentrancy, contract | 142 / 18312 | 2360/2369→2369/2369 | 3108 | 4314 | 182/276 | 480 |
| Access control, contract | 114 / 13432 | 872/922→922/922 | 1609 | 2208 | 224/357 | 707 |
| Reentrancy, node | 71 / 12036 | 1788/1788→1788/1788 | 2254 | 3070 | 51/85 | 195 |
| Access control, node | 57 / 7710 | 403/403→403/403 | 767 | 1091 | 72/102 | 284 |

Where SourceView was available, mapping/compat_ids/compat_nodes matched for 136/102/69/55 file instances, totaling 362. ProjectionView recovered 59 anchors in 8 files with 0 file failures. Anchor coverage of 100% does not guarantee projection of every access. Unmapped occurrence counts were 219/228/101/93. All anchor_missing counts were 0. Original graph nodes, keys, attributes, labels, tokens, original CFG/CG and 5659/5713/3419/3889 L1 edges were all preserved.

| Task | Cross-callable write/read pairs | Alias edges/proportion | L2 canonical count including REV | G2R parameters |
| --- | ---: | --- | ---: | ---: |
| Reentrancy, contract | 10667 | 231 / 3.1124% | 16 | 5003026 |
| Access control, contract | 7009 | 148 / 3.8774% | 18 | 5019442 |
| Reentrancy, node | 7692 | 223 / 4.1886% | 16 | 4847074 |
| Access control, node | 3974 | 148 / 7.9656% | 18 | 4937362 |

Cross-callable pairs represent only write/read context shared through a declaration, excluding initializers. They do not guarantee feasible execution paths. Each task’s summary.json gives the Top 10 declarations by read out-degree and write in-degree and the full unresolved distribution. See model_schema.json for all canonical relations and edge counts. High-degree locations are not truncated. REV counts equal forward counts for each relation. Construction and schema checks passed for all four CPU G2R models. Features remained 512-dimensional. No forward pass or training on actual graphs occurred.

### Tests, safeguards and artifacts

Added 162 regressions. The full v2 suite had 344 passes and legacy DDG+graph_utils had 223, totaling 567, with 0 failures/skips and 8/29 existing deprecation warnings. See artifacts/dfg_v2/prompt3_v1/ for logs/XML and before/after evidence. Both full and computational fingerprints for the four L1 graphs matched the final P2 graphs. An independent read-only review verified 355 runtime SHA digests and chained input/graph/source digests for all four tasks.

Final artifacts are in artifacts/dfg_v2/l2_build/. Each task includes hcg.gpickle, audit, inputs, acceptance, model_schema, edge_sample, manifest and summary. A batch receipt binds the runtime and all tasks. The ProjectionView census is in prompt3_v1/projection_audit/. Inputs from P2’s l1_build/final_route_audit/ were retained intact. Final validation also verified 11087 protected tracked files and the original byte prefixes of the three documents. A separate commit_receipt records the commit SHA.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_projection_audit --output scripts/DFG/experiments/artifacts/dfg_v2/prompt3_v1/projection_audit
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_build --l1-directory scripts/DFG/experiments/artifacts/dfg_v2/l1_build/final_route_audit --output scripts/DFG/experiments/artifacts/dfg_v2/l2_build
~~~

The command outputs already exist. Reruns require new directories. No solc compilation occurred. These tests cannot establish language validity. L2 does not provide precise field, alias or callee summaries or interprocedural RD. Facts lacking original HCG nodes are discarded and counted. No detection performance conclusions are available. Prompt 3 was committed locally without pushing. Prompt 4/L3 and training have yet to begin.

### Source endpoints for a fixed sample (20 edges)

Each task sampled 20 unique L2 edges using seed=0, totaling 80. An independent Codex review of source and evidence for 80 edges/85 occurrences (5 alias edges) identified no specific error. The following displays complete source for both endpoints of the first 5 predetermined samples per task in fixed task order, totaling 20. Examples were not selected by result. The complete 80 samples and review identities remain in edge_sample.json and manual_edge_review.json. The AI-assisted review still awaits domain expert confirmation.

Source was extracted from files bound by inputs using exact AST byte spans from the audit. An if node’s text may include fragments of the function body, but READ/WRITE derives exclusively from its condition region. Displaying the full AST text does not include child statements in the analysis. Source/target IDs identify existing HCG nodes.

#### P3 sample 1: reentrancy_author_contract / buggy_20.sol / WRITES_STATE

- HCG: 7386 -> 7381; via_alias=False; source SHA256=76d607594dc5be00d665f8948c880d9823ae65efe29e27cedb811d3abb670af5

Source (raw lines 479-479, bytes 16780-16823):

~~~solidity
jackpot_re_ent2    = address(this).balance;
~~~

Target (raw lines 474-474, bytes 16601-16622):

~~~solidity
uint jackpot_re_ent2;
~~~

#### P3 sample 2: reentrancy_author_contract / buggy_23.sol / READS_STATE

- HCG: 5677 -> 5680; via_alias=False; source SHA256=0ea2e8d84a5c1f18db073809e603c2c5743af4f0f139dd613c168982b339fa56

Source (raw lines 368-368, bytes 13439-13475):

~~~solidity
address payable lastPlayer_re_ent30;
~~~

Target (raw lines 371-372, bytes 13551-13619):

~~~solidity
if (!(lastPlayer_re_ent30.send(jackpot_re_ent30)))
        revert();
~~~

#### P3 sample 3: reentrancy_author_contract / 0x634446285f22aa660b36424ecd27455ab9bde51c.sol / WRITES_STATE

- HCG: 3780 -> 3776; via_alias=False; source SHA256=147024d9c713ee84dfb8fc252636d3ecabebb61708af7d8471b917f9d0e0f255

Source (raw lines 435-435, bytes 11304-11321):

~~~solidity
symbol = _symbol;
~~~

Target (raw lines 430-430, bytes 11164-11185):

~~~solidity
string public symbol;
~~~

#### P3 sample 4: reentrancy_author_contract / buggy_19.sol / WRITES_STATE

- HCG: 94 -> 80; via_alias=False; source SHA256=20ff5ab2123fdff3afefefc8e3c7abd3b292fe329badcd552b4c08fc10018d08

Source (raw lines 94-94, bytes 2324-2341):

~~~solidity
owner = newOwner;
~~~

Target (raw lines 64-64, bytes 1511-1532):

~~~solidity
address public owner;
~~~

#### P3 sample 5: reentrancy_author_contract / buggy_34.sol / READS_STATE

- HCG: 6880 -> 7134; via_alias=False; source SHA256=2182dadd5be822e13020b02e918d2d0eddaf942f26fc11ca9c5af2104b3d6dc4

Source (raw lines 161-161, bytes 4768-4823):

~~~solidity
mapping (address => transferMapping) private _balances;
~~~

Target (raw lines 669-669, bytes 22249-22314):

~~~solidity
_balances[account].amount = _balances[account].amount.sub(value);
~~~

#### P3 sample 6: access_control_author_contract / buggy_24.sol / WRITES_STATE

- HCG: 728 -> 490; via_alias=True; source SHA256=1c5ac378add0c2d531237ca87366e49101a7002528c81a90f8355d9bc66c2a4b

Source (raw lines 596-596, bytes 22563-22610):

~~~solidity
user.currentStaticCommissionWithdrawAmount = 0;
~~~

Target (raw lines 272-272, bytes 9083-9129):

~~~solidity
mapping (address => User) private userMapping;
~~~

#### P3 sample 7: access_control_author_contract / 0x0e5632feb2c2619dba9c7e2dc5a7ed3fd14969da.sol / READS_STATE

- HCG: 6329 -> 6358; via_alias=False; source SHA256=20bb5bcde2e3db6ac2d2ba1a76d9fcda049716f273324f9e437ec09377c723f5

Source (raw lines 146-146, bytes 4611-4663):

~~~solidity
mapping(address => uint256[]) private ownedAuctions;
~~~

Target (raw lines 216-216, bytes 7345-7386):

~~~solidity
ownedAuctions[_from].push(lastAuctionId);
~~~

#### P3 sample 8: access_control_author_contract / 0x1b6ab9d402d37e99e453b0eca8254075922e289d.sol / WRITES_STATE

- HCG: 4902 -> 4886; via_alias=False; source SHA256=ee88135813a8224b7c9455c79f335d64116c772850184403b8bc1734e9e396ef

Source (raw lines 172-172, bytes 6039-6106):

~~~solidity
_allowed[from][msg.sender] = _allowed[from][msg.sender].sub(value);
~~~

Target (raw lines 106-106, bytes 3274-3341):

~~~solidity
mapping (address => mapping (address => uint256)) private _allowed;
~~~

#### P3 sample 9: access_control_author_contract / 0x0c7b8eedd028f3730e7b0f3dc032e916302f09b4.sol / WRITES_STATE

- HCG: 8880 -> 8856; via_alias=False; source SHA256=9338961d1813f14219e9c09d12788804f5f5a8ef6ace1b884ff104d363104a05

Source (raw lines 49-49, bytes 987-1000):

~~~solidity
locked=false;
~~~

Target (raw lines 7-7, bytes 280-306):

~~~solidity
bool public locked = true;
~~~

#### P3 sample 10: access_control_author_contract / buggy_50.sol / READS_STATE

- HCG: 7154 -> 7224; via_alias=False; source SHA256=c90006c8a348d37e9fca70098a17e57bcccf6e314a4f6cc640d2e32d887dcf26

Source (raw lines 14-14, bytes 324-356):

~~~solidity
address payable private manager;
~~~

Target (raw lines 147-147, bytes 4305-4320):

~~~solidity
return manager;
~~~

#### P3 sample 11: reentrancy_author_node / buggy_40.sol / WRITES_STATE

- HCG: 10821 -> 10732; via_alias=False; source SHA256=f530b30562180ec1150773025b7f45856c96a44121c5bc3bcdbf25be4cc03f64

Source (raw lines 429-429, bytes 15018-15068):

~~~solidity
_balances[sender] = _balances[sender].sub(amount);
~~~

Target (raw lines 224-224, bytes 7893-7940):

~~~solidity
mapping (address => uint256) private _balances;
~~~

#### P3 sample 12: reentrancy_author_node / buggy_48.sol / WRITES_STATE

- HCG: 13903 -> 13883; via_alias=False; source SHA256=1eacdda7fa2de58517083454d8de92932b7a0dec0eccfa1ac3a3081c085bf887

Source (raw lines 195-195, bytes 7634-7655):

~~~solidity
newOwner = _newOwner;
~~~

Target (raw lines 164-164, bytes 6770-6794):

~~~solidity
address public newOwner;
~~~

#### P3 sample 13: reentrancy_author_node / spank_chain_payment.sol / READS_STATE

- HCG: 12933 -> 12982; via_alias=False; source SHA256=15724a9aecd227749e4e3441bf408892ead6639d7c2830b116014183fb537d09

Source (raw lines 378-378, bytes 14625-14669):

~~~solidity
mapping(bytes32 => Channel) public Channels;
~~~

Target (raw lines 471-479, bytes 18908-19377):

~~~solidity
if (Channels[_lcID].partyAddresses[0] == recipient) {
             if(isToken) {
                 require(Channels[_lcID].token.transferFrom(msg.sender, this, _balance),"deposit: token transfer failure");
                 Channels[_lcID].erc20Balances[2] += _balance;
             } else {
                 require(msg.value == _balance, "state balance does not match sent value");
                 Channels[_lcID].ethBalances[2] += msg.value;
             }
         }
~~~

#### P3 sample 14: reentrancy_author_node / buggy_23.sol / READS_STATE

- HCG: 5619 -> 5622; via_alias=False; source SHA256=0ea2e8d84a5c1f18db073809e603c2c5743af4f0f139dd613c168982b339fa56

Source (raw lines 234-234, bytes 7931-7981):

~~~solidity
mapping(address => uint) redeemableEther_re_ent32;
~~~

Target (raw lines 238-238, bytes 8142-8209):

~~~solidity
uint transferValue_re_ent32 = redeemableEther_re_ent32[msg.sender];
~~~

#### P3 sample 15: reentrancy_author_node / buggy_18.sol / WRITES_STATE

- HCG: 2893 -> 2774; via_alias=False; source SHA256=b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec

Source (raw lines 406-406, bytes 14895-14921):

~~~solidity
rewardEra = rewardEra + 1;
~~~

Target (raw lines 244-244, bytes 8337-8359):

~~~solidity
uint public rewardEra;
~~~

#### P3 sample 16: access_control_author_node / buggy_50.sol / WRITES_STATE

- HCG: 7230 -> 7154; via_alias=False; source SHA256=c90006c8a348d37e9fca70098a17e57bcccf6e314a4f6cc640d2e32d887dcf26

Source (raw lines 157-157, bytes 4613-4631):

~~~solidity
manager = newmngr;
~~~

Target (raw lines 14-14, bytes 324-356):

~~~solidity
address payable private manager;
~~~

#### P3 sample 17: access_control_author_node / buggy_21.sol / READS_STATE

- HCG: 5105 -> 5153; via_alias=False; source SHA256=a56027eab5cd86b394c4af105aa36f7fc91f24aefa636eaa2b640eb164a0402f

Source (raw lines 142-142, bytes 4542-4587):

~~~solidity
mapping(address=>uint256) public withdrawfee;
~~~

Target (raw lines 212-212, bytes 7457-7558):

~~~solidity
require(amount>0 && amount <= userDetails[msg.sender][address(0)] && withdrawfee[address(0)]<amount);
~~~

#### P3 sample 18: access_control_author_node / buggy_34.sol / WRITES_STATE

- HCG: 4544 -> 4518; via_alias=False; source SHA256=afe641e5e3e75ae90778bb8e27ca9b0af76c4d3f30ec4615b051a718f4646eb2

Source (raw lines 200-200, bytes 6394-6434):

~~~solidity
_maxTotalSupply = 1000000000 * 10 ** 18;
~~~

Target (raw lines 159-159, bytes 4939-4970):

~~~solidity
uint256 public _maxTotalSupply;
~~~

#### P3 sample 19: access_control_author_node / parity_wallet_bug_2.sol / WRITES_STATE

- HCG: 9516 -> 9610; via_alias=False; source SHA256=3026bd9ff80d0a4b7d166c0d4d2aad07063d05a67e3df9267d9580933d1a529e

Source (raw lines 259-259, bytes 9473-9502):

~~~solidity
m_txs[o_hash].value = _value;
~~~

Target (raw lines 405-405, bytes 14314-14353):

~~~solidity
mapping (bytes32 => Transaction) m_txs;
~~~

#### P3 sample 20: access_control_author_node / buggy_4.sol / READS_STATE

- HCG: 5571 -> 5607; via_alias=False; source SHA256=1c963c08a66e6516d74a296676631091f82a275d88a8a1539eb7de6ba119114e

Source (raw lines 86-86, bytes 2766-2786):

~~~solidity
address public team;
~~~

Target (raw lines 141-149, bytes 4617-5136):

~~~solidity
if(msg.sender == team) {
            require(now >= 1589036400);     // 800M lock to 2020-05-10
            if(balances[msg.sender] - value < toWei(600000000))
                require(now >= 1620572400);     // 10M lock to 2021-05-10
            if(balances[msg.sender] - value < toWei(400000000))
                require(now >= 1652108400);     // 10M lock to 2022-05-10
            if(balances[msg.sender] - value < toWei(200000000))
                require(now >= 1683644400);     // 10M lock to 2023-05-10
        }
~~~


Pre-commit addendum: a staged formatting check found one extra terminal blank line each in l2.py, projection_view.py and tests/test_l2.py. No other formatting issue was detected. These files were left intact to preserve SHA bindings between accepted code and four-task artifacts. The final formatting command alone disabled the blank-at-eof warning. Git configuration was unchanged and other whitespace checks remained enabled. The default output and this handling were recorded in staging_validation.json. The formatting warning has no bearing on computation or test results.


## 2026-10-24 Prompt 4.0: three L2 correctness revisions and independent reconstruction (Codex)

Under the updated PROMPTS.md (47f3f2c), Prompt 4 part 0 was completed first, preserving the design and deferring L3 files. In state_access.py, struct_field_assignment now visits only the value field to avoid interpreting call option names value/gas as state. In state_binding.py, exact string/bytes types count as legacy local storage references with version evidence. bytes1…bytes32 are excluded. In units.py, try_statement gains an attempt region. Missing HCG nodes count as unmapped without attachment to a function node. Only redundant trailing blank lines were removed from l2.py/projection_view.py/tests/test_l2.py.

The 20 new tests in test_prompt4_zero.py followed verification of the actual grammar. The same tests produced 10 failures/10 passes before correction. Afterward, 126 passed including related existing tests. The final full v2 suite yielded 364 passes and legacy DDG+graph_utils 223, totaling 587, with 0 failures/skips and 8/29 existing deprecation warnings. Coverage includes uncertain versions, explicit memory/calldata, var string/byte references, name fields and receiver reads, separate ownership of try and graph invariants. These were parser/semantic tests only, without solc execution.

All four tasks were rebuilt under artifacts/dfg_v2/l2_build_r1/, preserving the original l2_build/ read-only. Each task had 0 added/deleted edges and 0 changes to edge attributes. Full graph fingerprints matched exactly. Unmapped counts remained 219/228/101/93, alias bindings 45/29/42/29 and WRITES/READS 3108/4314, 1609/2208, 2254/3070 and 767/1091. Regression tests demonstrate coverage of these counterexamples. The actual graphs in this batch encountered no cases changing projection results. Identical graphs alone do not invalidate the fixes.

Subsequent L3 and G2R work will use l2_build_r1/. L1 was not rerun because the modified units/state_binding/state_access modules fall outside the L1 import path. SHA digests of l1*.py and earlier dependencies remained unchanged and EOF cleanup had no computational effect. Only the manifest and SHA of the final P2 L1 inputs were verified, preserving them without overwriting. Original labels/tokens, CFG/CG, HGT and training logic remained intact.

Executed commands (environment as in §4.1):
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_build --output scripts/DFG/experiments/artifacts/dfg_v2/l2_build_r1
~~~
Outputs already exist and must not be overwritten. Evidence in artifacts/dfg_v2/prompt4_v1/p4zero/ includes grammar_probe, before/after, full regression logs/XML, rebuild.log and per-task comparison.json files with empty edge-difference evidence lists. This phase received a separate local “Prompt 4.0” commit before implementation of parts 1–5. No push or training occurred. AI responsible for implementation, review and documentation: Codex.


## 2026-10-24 Prompt 4 L3 implementation in progress: decision pending on a verified AST adaptation need (Codex)

Phase 4.0 was committed as 71f19dc. Subsequent implementation remains uncommitted and formal L3 outputs are unsealed. Added env.py/tokens.py/l3.py/l3_build.py/l3_forward.py and test_env.py/test_tokens.py/test_l3.py/test_l3_build.py. Completed 14 keys/18 spellings, lexical shadowing and explicit import aliases, separate auxiliary-node augmentation, frozen offline token encoding, chained L2 binding and an isolated CPU forward acceptance entry point. HGT, original tokenizer logic, training scripts and original graph labels remain unchanged.

Independent targeted tests passed for env (63), tokens (42) and archive/forward guards (24). L3 integration had 23 passes excluding the pending counterexample below (1 explicitly deselected, precluding a full-suite pass). Offline token samples from the original reentrancy contract graph matched bitwise in 20/20 cases. Another 5 initial integration tests failed because the shared synthetic positive fixture lacked category. Only the new fixture schema was completed. Actual labels, models and assertion strength were preserved. Four-task graph construction for real L3 inputs and 8 CPU forward passes remain pending. No training occurred.

Blocking counterexample: the actual grammar parses msg.gas + gasleft() as call_expression(function=binary_expression(...,gasleft)). The outermost member object in this.balance + address(this).balance can also be a binary_expression. Restricting recognition to a bare function/direct object as documented misses valid forms. The complete 20-case probe is in prompt4_v1/env/call_precedence_probe.json. The failing assertion in test_spellings_merge_per_file_and_edge_not_per_occurrence was preserved without rewriting source or deleting tests.

An asynchronous question requested user approval for restricted AST suffix adaptation. Recover known ENV calls/members only via confirmed unparenthesized binary right operands or unary arguments, retaining shadowing checks. Never cross explicit computation parentheses or change the grammar, source, HCG or model. This exceeds the literal AST matching rules and awaits the user’s required approval for alternatives. The alternative is to keep those rules and document the missed forms. After a reply, continue tests, real graph acceptance, detailed documentation and the second Prompt 4 commit. See prompt4_v1/pending_decision.json for status. AI responsible for implementation and documentation: Codex.


## 2026-10-24 Prompt 4 acceptance complete (Codex, following the pending approval entry)

The user approved restricted AST suffix adaptation in call_a73e5a2e373d45e8984d39d0f0d288e0. The pending_decision record remains as history, with approved_decision stored separately. This entry documents completion of the previously unfinished steps. P4.0 was committed as 71f19dc. Parts 1–5 receive a separate local commit without pushing.

New files: env.py, tokens.py, l3.py, l3_build.py, l3_forward.py and tests/test_env.py, test_tokens.py, test_l3.py, test_l3_build.py. Existing computational files underwent no further changes. See training_changes §45 for full implementation decisions, function responsibilities, reasons for fixes and limitations.

Key conventions: 14 keys/18 spellings. Create one env_source per file and key with projected uses. Retain the original 9 attributes and add only dfg_v2_aux. The fixed offline tokenizer fully encodes each token before truncation or right-padding with 0 to produce a float32 ndarray[512]. Original heterogeneous node row order, labels, tokens and base/L1/L2 edges remain unchanged. Exclude env_source from node supervision and contract pooling. The actual training input path invokes no function requiring source_path. Empty method and source lines comply with the current ten-attribute schema. REV is generated only at model input. G3/G3R share a forward NetworkX graph.

Tests: of 84 approved suffix tests, 13 failed before the fix and all passed afterward. Strong integration assertions were retained. Final v2 results were 538 passed/8 warnings and legacy DDG+graph_utils 223 passed/29 warnings, with 0 failures/skips. All warnings concerned existing DGL/NetworkX deprecations. Sampling 20 tokens per task yielded 80/80 bitwise matches. All graph invariants and independent provenance checks passed. The 8 CPU eval/no_grad passes on actual graphs involved no loss, backward pass or optimizer. See §45.8 for complete commands and paths. Test entry points appear again below.

~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l3_build --l2-directory scripts/DFG/experiments/artifacts/dfg_v2/l2_build_r1 --output scripts/DFG/experiments/artifacts/dfg_v2/l3_build
~~~

Graph construction commands completed. Existing outputs reject overwrites. Environment settings follow §4.1 for mando/TREE_SITTER_LIB_DIR/PYTHONDONTWRITEBYTECODE/OMP_NUM_THREADS/MKL_NUM_THREADS.
| Task | Files | Original nodes | env nodes | ENV_FLOW | Unmapped occurrences | L1 fallback functions with ENV/total fallbacks | ENV edges from fallbacks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reentrancy, contract | 142 | 18312 | 298 | 3857 | 288 | 56/276 | 108 |
| Access control, contract | 114 | 13432 | 261 | 2536 | 314 | 97/357 | 160 |
| Reentrancy, node | 71 | 12036 | 187 | 3200 | 126 | 26/85 | 42 |
| Access control, node | 57 | 7710 | 182 | 1948 | 121 | 37/102 | 58 |

| Task | Profile | Parameters | Output shape | Forward seconds (including hooks) | Peak process RSS MiB | Maximum cross-file difference for identical keys at each of two layers |
| --- | --- | ---: | --- | ---: | ---: | --- |
| Reentrancy, contract | G3 | 5004308 | [142, 2] | 3.2534 | 2034.66 | 0.00000000 / 0.00000000 |
| Reentrancy, contract | G3R | 5283380 | [142, 2] | 4.2754 | 2167.25 | 0.49534172 / 0.49247390 |
| Access control, contract | G3 | 5004308 | [114, 2] | 2.4988 | 1806.25 | 0.00000000 / 0.00000000 |
| Access control, contract | G3R | 5299796 | [114, 2] | 3.1733 | 1899.18 | 0.43592823 / 0.42361152 |
| Reentrancy, node | G3 | 4840148 | [12223, 2] | 2.3031 | 1734.73 | 0.00000000 / 0.00000000 |
| Reentrancy, node | G3R | 5111012 | [12223, 2] | 2.7119 | 1835.71 | 0.44532990 / 0.43481565 |
| Access control, node | G3 | 4922228 | [7892, 2] | 1.8451 | 1561.85 | 0.00000000 / 0.00000000 |
| Access control, node | G3R | 5217716 | [7892, 2] | 1.9676 | 1610.03 | 0.36489880 / 0.36927533 |

**Prompt 4 static addendum on file pairs with zero or within-tolerance differences (no additional forward passes)**

Of 1,970 unresolved task × layer × key × file pairs from the original forward report, 900 met a parameter-independent sufficient condition on tokens and canonical-normalized neighborhoods. This explains representation equivalence under exact arithmetic. The other 1,070 pairs remain unresolved. These counts represent neither independent experiments nor all zero-difference pairs. Each pair and the original forward SHA are preserved in zero_pair_static_review/. The original forward JSON remains unchanged.

| Task | First layer: static sufficient condition / unresolved | Second layer: static sufficient condition / unresolved |
| --- | ---: | ---: |
| Reentrancy, contract | 0 / 68 | 7 / 4 |
| Access control, contract | 435 / 44 | 11 / 435 |
| Reentrancy, node | 0 / 65 | 4 / 4 |
| Access control, node | 435 / 105 | 8 / 345 |

For example, in access control buggy_11 and buggy_14, this.balance connects to 7 and 4 instances, respectively, of _recipient.transfer(address(this).balance); with identical tokens. Messages within the same canonical relation have identical values. Repetition alone cannot change their softmax-weighted sum. This applies to the first layer without automatically extending to the second. Other cases with distinct inputs but output differences ≤1e-6 might involve attention concentration, aggregation or numerical cancellation. Attention weights were not saved here, so these possibilities remain unconfirmed. The static sufficient condition for 900 pairs also falls short of a bitwise causal proof under floating-point computation.

Data limitations: all 288/314/126/121 unmapped occurrences were emit reads. No hub is created without a projectable use and no mapping is guessed. Assembly skips totaled 15/14/12/9. Both shadow and unknown had 0 instances in the actual corpus but remain covered by synthetic tests. Absence of 6 keys in this batch does not imply lack of implementation. Grammar recovery occurred 20/22/14/14 times, each with recorded provenance. Neither expert Oracle nor solc verification occurred. No training or F1 benefit has been established. Prompt 5 has not started.

### Prompt 4 fixed ENV_FLOW sample (20 per task, seed=0, 80 total)

The target code below is displayed exactly as stored in the original graph, retaining quotation marks and encoding. See each task’s audit.json/inputs.json for complete occurrence byte spans, Unit ranges and source SHA. All 80 edges/84 occurrences passed independent checks of exact AST ownership and projection onto original nodes. This review was AI-assisted.

#### Reentrancy, contract / reentrancy_author_contract

**1 / buggy_47.sol / 18578 -> 9136 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: e883200a181e6df6fb29e78558d591c539fc59d55d766c97b9174576fe67b37a; evidence: [4087]

~~~solidity
"jackpot_re_ent37    = address(this).balance;"
~~~

**2 / buggy_20.sol / 18507 -> 7395 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: 76d607594dc5be00d665f8948c880d9823ae65efe29e27cedb811d3abb670af5; evidence: [1952]

~~~solidity
"jackpot_re_ent30    = address(this).balance;"
~~~

**3 / buggy_42.sol / 18565 -> 12268 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: a9fd9daea7ecd533097b164b791977b949d9a00ffc2190675df56becb4050095; evidence: [3784]

~~~solidity
"balances_re_ent3[msg.sender] -= _weiToWithdraw;"
~~~

**4 / buggy_6.sol / 18587 -> 5190 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 3dc08fe3140eee0e3f9d85d00a917678e30eedbcef6708a4bb10c8ec408e96e7; evidence: [4421]

~~~solidity
"balances_re_ent36[msg.sender] = 0;"
~~~

**5 / buggy_22.sol / 18511 -> 6466 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb; evidence: [2138]

~~~solidity
"require(redeemableEther_re_ent4[msg.sender] > 0);"
~~~

**6 / 0x4927643162fe6d18c7f046b3d155d8da0eee80e8.sol / 18343 -> 18245 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 72f2f65fabb1882b877cd469def4062297f1127c0e99ea355a34d5fd57f053ef; evidence: [212]

~~~solidity
"_transfer(msg.sender, to, value);"
~~~

**7 / buggy_16.sol / 18490 -> 15913 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 52d8e426ad01e71771b316b6635c0116efacb7b38c19d25c7ac5d4eae561d4ea; evidence: [1378]

~~~solidity
"if( ! (msg.sender.send(1 ether) ) ){\n            revert();\n        }"
~~~

**8 / buggy_27.sol / 18526 -> 4840 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: e47d29695de23df62ebfb68db99311a6b01b28f3844f78a37936277f3efc8043; evidence: [2568]

~~~solidity
"uint transferValue_re_ent25 = redeemableEther_re_ent25[msg.sender];"
~~~

**9 / buggy_26.sol / 18524 -> 3860 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: c3f36ced6b7f8b8481716b60acf85e3e77f2f579e65cbb67a3255b0822025182; evidence: [2441, 2442]

~~~solidity
"(bool success,)= msg.sender.call.value(userBalance_re_ent26[msg.sender])(\"\");"
~~~

**10 / buggy_22.sol / 18511 -> 6211 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb; evidence: [2061]

~~~solidity
"balances_re_ent15[msg.sender] = 0;"
~~~

**11 / buggy_7.sol / 18589 -> 6756 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 4745c8d488084c7e7004857903e3b82e68753a5bf6379bc97061277bc0f2f6ec; evidence: [4552]

~~~solidity
"require(balances_re_ent31[msg.sender] >= _weiToWithdraw);"
~~~

**12 / buggy_43.sol / 18568 -> 11649 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 1c5706bcd9dee3ac66c4ce60a2f396906ad830191d52fb9db7cccdf6a6c30584; evidence: [3917]

~~~solidity
"require(Operated.isActiveOperator(msg.sender), \"only active operator\");"
~~~

**13 / buggy_47.sol / 18575 -> 9240 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: e883200a181e6df6fb29e78558d591c539fc59d55d766c97b9174576fe67b37a; evidence: [4123]

~~~solidity
"uint transferValue_re_ent32 = redeemableEther_re_ent32[msg.sender];"
~~~

**14 / buggy_18.sol / 18497 -> 2753 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec; evidence: [1581]

~~~solidity
"require(msg.sender == newOwner);"
~~~

**15 / buggy_25.sol / 18520 -> 573 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: f6f9402e91da66253215c19f8603252a7de8b5006e38367007b82789e0f2b337; evidence: [2397]

~~~solidity
"redeemableEther_re_ent32[msg.sender] = 0;"
~~~

**16 / buggy_2.sol / 18503 -> 5040 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: b6401bf3a4be6e2ce35cb53091fc04a306a57983e8b7e24488d619be13c27f9f; evidence: [1835]

~~~solidity
"msg.sender.transfer(transferValue_re_ent32);"
~~~

**17 / buggy_30.sol / 18536 -> 2508 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: e980c9dc84521ae5f3b610bd5eb94b6114a2cddc6b77ea9b4c498582caf23464; evidence: [2926]

~~~solidity
"userBalance_re_ent19[msg.sender] = 0;"
~~~

**18 / buggy_6.sol / 18587 -> 5211 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 3dc08fe3140eee0e3f9d85d00a917678e30eedbcef6708a4bb10c8ec408e96e7; evidence: [4429]

~~~solidity
"_owner = msg.sender;"
~~~

**19 / buggy_7.sol / 18589 -> 6599 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 4745c8d488084c7e7004857903e3b82e68753a5bf6379bc97061277bc0f2f6ec; evidence: [4503]

~~~solidity
"userBalance_re_ent40[msg.sender] = 0;"
~~~

**20 / buggy_11.sol / 18484 -> 15390 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: ecad8ee7cc70794da610ae66c76de0fd8f7befe9c606a2c8a33106f9bdd3cba1; evidence: [1186]

~~~solidity
"redeemableEther_re_ent4[msg.sender] = 0;"
~~~

#### Access control, contract / access_control_author_contract

**1 / buggy_30.sol / 13586 -> 1156 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: afbb76650f23d7e9fc5ba07e735c08c4ff6a80ca914ae5fc33491a4f47ef05a9; evidence: [1965]

~~~solidity
"require(tx.origin == owner_txorigin35);"
~~~

**2 / buggy_34.sol / 13599 -> 4462 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: afe641e5e3e75ae90778bb8e27ca9b0af76c4d3f30ec4615b051a718f4646eb2; evidence: [2114]

~~~solidity
"require(tx.origin == owner_txorigin24);"
~~~

**3 / 0x0a7073207bac23865e0e3b204615364b5a9d3783.sol / 13451 -> 3108 / msg.value**

- spellings: ["msg.value"]; source SHA256: ad119b2bfe3abf641327a053947f8834b4ff83e3bded59444f63736c1990aa24; evidence: [200]

~~~solidity
"uint256 amount = msg.value;"
~~~

**4 / buggy_20.sol / 13545 -> 4841 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 05c8e66580eea0f1c776a153e2ca3cbda486d4e70d5b8ed5689ba3479940ffc9; evidence: [1397]

~~~solidity
"require(tx.origin == owner_txorigin39);"
~~~

**5 / buggy_43.sol / 13629 -> 8355 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 7e0232977cf6d105598c2b137ffa185bd4bac95da9cf4e40925957c4744f77f2; evidence: [2577]

~~~solidity
"require(tx.origin == owner_txorigin36);"
~~~

**6 / buggy_40.sol / 13622 -> 7758 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 41b0d0180a5e0d00a61616c6cf79c387f0fd5aa685d44b87bc3c455eb007d7d3; evidence: [2448]

~~~solidity
"require (tx.origin == owner_txorigin37);"
~~~

**7 / buggy_33.sol / 13594 -> 2700 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 5df3b24de3ddded0edafe8a337916892b86f0d87ab78ffa15fd0618588594bc0; evidence: [2085]

~~~solidity
"require(token.balanceOf(msg.sender) >= stakeTokens + findOnePercent(stakeTokens));"
~~~

**8 / buggy_24.sol / 13562 -> 777 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: 1c5ac378add0c2d531237ca87366e49101a7002528c81a90f8355d9bc66c2a4b; evidence: [1625]

~~~solidity
"_recipient.transfer(address(this).balance);"
~~~

**9 / buggy_4.sol / 13617 -> 5616 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 1c963c08a66e6516d74a296676631091f82a275d88a8a1539eb7de6ba119114e; evidence: [2437]

~~~solidity
"if(balances[msg.sender] - value < toWei(200000000))\n                require(now >= 1683644400);"
~~~

**10 / buggy_29.sol / 13577 -> 12567 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: ca020711c077a3052a10499a2f49209f52e39384409016f57d06e767020fbdb8; evidence: [1874]

~~~solidity
"require(raffleContract.allowance(msg.sender, address(this)) >= initialAmount, \"Allowance is to small (increase allowance)!\");"
~~~

**11 / buggy_6.sol / 13655 -> 3366 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 42ff356fd98fd142cec6d65382226a716f579e5465ad72b78b295e1cee0ec948; evidence: [2894]

~~~solidity
"require(tx.origin == owner_txorigin19);"
~~~

**12 / buggy_19.sol / 13537 -> 139 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 4acf0d793c74383045ccc83d6b8da68992a1fe3a9970975f4ef5601686d2fa43; evidence: [1289]

~~~solidity
"require(msg.sender == owner, \"only owner can use this method\");"
~~~

**13 / buggy_43.sol / 13630 -> 8328 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: 7e0232977cf6d105598c2b137ffa185bd4bac95da9cf4e40925957c4744f77f2; evidence: [2571]

~~~solidity
"_recipient.transfer(address(this).balance);"
~~~

**14 / 0x1b5d56bfe749e492ae226cf9aa23c1426f828b7b.sol / 13507 -> 2111 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 5ba33ed867cf8870b8eaeddd07d9db1ed26d95acd09c3376ca4aa57665a9c456; evidence: [867]

~~~solidity
"if (msg.sender != upgradeMaster) throw;"
~~~

**15 / buggy_22.sol / 13552 -> 4109 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: fe9c3fddfc9d98c90437e2fba629dd60d1f3c7216c0f8986a638676bfd9771b4; evidence: [1494]

~~~solidity
"require(tx.origin == owner_txorigin40);"
~~~

**16 / 0x1b5d56bfe749e492ae226cf9aa23c1426f828b7b.sol / 13507 -> 2147 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 5ba33ed867cf8870b8eaeddd07d9db1ed26d95acd09c3376ca4aa57665a9c456; evidence: [869]

~~~solidity
"owner = msg.sender;"
~~~

**17 / 0x0e5632feb2c2619dba9c7e2dc5a7ed3fd14969da.sol / 13483 -> 6396 / block.timestamp**

- spellings: ["now"]; source SHA256: 20bb5bcde2e3db6ac2d2ba1a76d9fcda049716f273324f9e437ec09377c723f5; evidence: [582]

~~~solidity
"auctions[_auctionId].stopTime = now + (_duration * 1 minutes);"
~~~

**18 / wallet_04_confused_sign.sol / 13690 -> 9869 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 5ec3d85c76b1f1a15ec1295085087f1d969742bdc2aaf9c6fb1a79bfffa8735d; evidence: [3048]

~~~solidity
"require(creator == msg.sender);"
~~~

**19 / buggy_20.sol / 13546 -> 4777 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: 05c8e66580eea0f1c776a153e2ca3cbda486d4e70d5b8ed5689ba3479940ffc9; evidence: [1380]

~~~solidity
"_recipient.transfer(address(this).balance);"
~~~

**20 / buggy_45.sol / 13636 -> 7077 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 20a5500adf14cb8eeeb3edb432413408ede4b46cba01d459f1ca6ef24cd25382; evidence: [2664]

~~~solidity
"require(tx.origin == owner_txorigin14);"
~~~

#### Reentrancy, node / reentrancy_author_node

**1 / buggy_29.sol / 18419 -> 17224 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 118efce476d6db982437b4440bfa9dd7e7bd210c252a46c2d9c80f35f8c47bfe; evidence: [1804]

~~~solidity
"redeemableEther_re_ent4[msg.sender] = 0;"
~~~

**2 / buggy_7.sol / 18478 -> 6756 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 4745c8d488084c7e7004857903e3b82e68753a5bf6379bc97061277bc0f2f6ec; evidence: [3618]

~~~solidity
"require(balances_re_ent31[msg.sender] >= _weiToWithdraw);"
~~~

**3 / buggy_30.sol / 18425 -> 2480 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: e980c9dc84521ae5f3b610bd5eb94b6114a2cddc6b77ea9b4c498582caf23464; evidence: [1980]

~~~solidity
"require(balances_re_ent3[msg.sender] >= _weiToWithdraw);"
~~~

**4 / 0xbaf51e761510c1a11bf48dd87c0307ac8a8c8a4f.sol / 18362 -> 3103 / msg.value**

- spellings: ["msg.value"]; source SHA256: 59ebd4fa5520fb501e02a072751299037ef827a8efef1ca06dcb23ce1e862510; evidence: [166]

~~~solidity
"if(msg.value > MinDeposit)\n        {\n            balances[msg.sender]+=msg.value;\n            TransferLog.AddMessage(msg.sender,msg.value,\"Deposit\");\n        }"
~~~

**5 / buggy_22.sol / 18400 -> 6439 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb; evidence: [1199]

~~~solidity
"msg.sender.transfer(transferValue_re_ent32);"
~~~

**6 / buggy_35.sol / 18438 -> 8117 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: ef0be568a9870bd223f6a8665f09384d4458d3f0c41c716b6062219a131cc2a0; evidence: [2426]

~~~solidity
"msg.sender.transfer(transferValue_re_ent4);"
~~~

**7 / buggy_34.sol / 18435 -> 7053 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 2182dadd5be822e13020b02e918d2d0eddaf942f26fc11ca9c5af2104b3d6dc4; evidence: [2293]

~~~solidity
"require(balances_re_ent38[msg.sender] >= _weiToWithdraw);"
~~~

**8 / buggy_3.sol / 18423 -> 3539 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 9eaa874f037cc6ee0f642d250d199a4722d3f8265e1654d9a33565a1237ca21a; evidence: [1904]

~~~solidity
"userBalance_re_ent40[msg.sender] = 0;"
~~~

**9 / buggy_24.sol / 18405 -> 1990 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 56a65952a6be4eaf4f21d09d2e2c10d99dfebfb0cf85bf16b7e085af76197bdb; evidence: [1407]

~~~solidity
"balances_re_ent8[msg.sender] = 0;"
~~~

**10 / buggy_34.sol / 18435 -> 6899 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 2182dadd5be822e13020b02e918d2d0eddaf942f26fc11ca9c5af2104b3d6dc4; evidence: [2242]

~~~solidity
"balances_re_ent10[msg.sender] -= _weiToWithdraw;"
~~~

**11 / buggy_27.sol / 18415 -> 4946 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: e47d29695de23df62ebfb68db99311a6b01b28f3844f78a37936277f3efc8043; evidence: [1675]

~~~solidity
"if( ! (msg.sender.send(10 ether) ) ){\n            revert();\n        }"
~~~

**12 / buggy_40.sol / 18452 -> 10815 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: f530b30562180ec1150773025b7f45856c96a44121c5bc3bcdbf25be4cc03f64; evidence: [2786]

~~~solidity
"if( ! (msg.sender.send(10 ether) ) ){\n            revert();\n        }"
~~~

**13 / buggy_20.sol / 18394 -> 7330 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 76d607594dc5be00d665f8948c880d9823ae65efe29e27cedb811d3abb670af5; evidence: [1004]

~~~solidity
"require(msg.sender.send(_weiToWithdraw));"
~~~

**14 / buggy_35.sol / 18438 -> 8043 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: ef0be568a9870bd223f6a8665f09384d4458d3f0c41c716b6062219a131cc2a0; evidence: [2382]

~~~solidity
"balances_re_ent3[msg.sender] -= _weiToWithdraw;"
~~~

**15 / buggy_18.sol / 18386 -> 2695 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec; evidence: [629]

~~~solidity
"msg.sender.transfer(transferValue_re_ent11);"
~~~

**16 / buggy_24.sol / 18407 -> 1884 / block.timestamp**

- spellings: ["now"]; source SHA256: 56a65952a6be4eaf4f21d09d2e2c10d99dfebfb0cf85bf16b7e085af76197bdb; evidence: [1382]

~~~solidity
"addInvestRecord(msg.sender, now, investAmount, investCycle);"
~~~

**17 / buggy_18.sol / 18386 -> 2700 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec; evidence: [631, 632]

~~~solidity
"(bool success,) =msg.sender.call.value(balances_re_ent1[msg.sender ])(\"\");"
~~~

**18 / buggy_7.sol / 18478 -> 6721 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 4745c8d488084c7e7004857903e3b82e68753a5bf6379bc97061277bc0f2f6ec; evidence: [3608]

~~~solidity
"require(redeemableEther_re_ent4[msg.sender] > 0);"
~~~

**19 / buggy_16.sol / 18379 -> 15860 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 52d8e426ad01e71771b316b6635c0116efacb7b38c19d25c7ac5d4eae561d4ea; evidence: [426]

~~~solidity
"if( ! (msg.sender.send(10 ether) ) ){\n            revert();\n        }"
~~~

**20 / buggy_43.sol / 18457 -> 11548 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 1c5706bcd9dee3ac66c4ce60a2f396906ad830191d52fb9db7cccdf6a6c30584; evidence: [2956]

~~~solidity
"require(balances_re_ent31[msg.sender] >= _weiToWithdraw);"
~~~

#### Access control, node / access_control_author_node

**1 / buggy_49.sol / 13251 -> 9889 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 00fdccd8d219a6a854ccee41e813bff6c8a1a8aaf98177c9be40a3036400e23d; evidence: [1918]

~~~solidity
"require(tx.origin == owner_txorigin31);"
~~~

**2 / buggy_27.sol / 13176 -> 2778 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 9303069fc1046277df405eae6053f9a09e8bd536e2859702de1edce333c76e23; evidence: [816]

~~~solidity
"require(tx.origin == owner_txorigin34);"
~~~

**3 / buggy_45.sol / 13238 -> 7015 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 20a5500adf14cb8eeeb3edb432413408ede4b46cba01d459f1ca6ef24cd25382; evidence: [1748]

~~~solidity
"require(msg.sender == owner);"
~~~

**4 / buggy_7.sol / 13263 -> 4264 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: 0a5d21c387405e2a5ad6ac20dfa11099fc3eaf41c87cc3e35c9e73d3a08b0b9e; evidence: [2029]

~~~solidity
"_recipient.transfer(address(this).balance);"
~~~

**5 / buggy_28.sol / 13179 -> 12865 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 491b8f8cc3f11bdea6b745a5e878ac6ea9f84cc61739456456a031a339b7af44; evidence: [915]

~~~solidity
"require(tx.origin == owner_txorigin23);"
~~~

**6 / buggy_15.sol / 13124 -> 12389 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 5b114255f8da2572ff28770d772ba9f6b7404f2e1544ea45ce89d71c51869520; evidence: [98]

~~~solidity
"balanceOf[msg.sender] = totalSupply;"
~~~

**7 / buggy_22.sol / 13155 -> 4128 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: fe9c3fddfc9d98c90437e2fba629dd60d1f3c7216c0f8986a638676bfd9771b4; evidence: [602]

~~~solidity
"require(msg.sender == chairmanAddress);"
~~~

**8 / buggy_32.sol / 13196 -> 2520 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 850f1b2de2a4bea0030726cee6cc81eeba108af2b53f129d5b7f4755ba15e674; evidence: [1132]

~~~solidity
"require(tx.origin == owner_txorigin14);"
~~~

**9 / buggy_30.sol / 13190 -> 1187 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: afbb76650f23d7e9fc5ba07e735c08c4ff6a80ca914ae5fc33491a4f47ef05a9; evidence: [1076]

~~~solidity
"require (tx.origin == owner_txorigin25);"
~~~

**10 / buggy_28.sol / 13178 -> 12879 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 491b8f8cc3f11bdea6b745a5e878ac6ea9f84cc61739456456a031a339b7af44; evidence: [919, 920]

~~~solidity
"_balances[msg.sender] = _balances[msg.sender].sub(value);"
~~~

**11 / parity_wallet_bug_2.sol / 13279 -> 9588 / block.timestamp**

- spellings: ["now"]; source SHA256: 3026bd9ff80d0a4b7d166c0d4d2aad07063d05a67e3df9267d9580933d1a529e; evidence: [2101]

~~~solidity
"return now / 1 days;"
~~~

**12 / buggy_47.sol / 13242 -> 6536 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: eac2fdbab5e24c8d8e6889afc0e4d8d9c1dfb6b8181c6ffd9c0e84dfe5d4d348; evidence: [1802]

~~~solidity
"require(balances[msg.sender] >= tokens && tokens > 0);"
~~~

**13 / buggy_48.sol / 13248 -> 10304 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: f59bf750df27f14f4657dce4b7876fd4308f5d6202974962c6bd55393bea07e1; evidence: [1869]

~~~solidity
"require(tx.origin == owner_txorigin38);"
~~~

**14 / buggy_24.sol / 13165 -> 680 / block.timestamp**

- spellings: ["now"]; source SHA256: 1c5ac378add0c2d531237ca87366e49101a7002528c81a90f8355d9bc66c2a4b; evidence: [706]

~~~solidity
"user.currentInvestTime = now;"
~~~

**15 / buggy_30.sol / 13190 -> 1054 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: afbb76650f23d7e9fc5ba07e735c08c4ff6a80ca914ae5fc33491a4f47ef05a9; evidence: [1044]

~~~solidity
"require(tx.origin == owner_txorigin16);"
~~~

**16 / buggy_26.sol / 13172 -> 2470 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74; evidence: [805, 806]

~~~solidity
"_approve(msg.sender, spender, _allowances[msg.sender][spender].add(addedValue));"
~~~

**17 / buggy_35.sol / 13210 -> 5368 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: cbceb18bb70b1400dee01790610b829e7eae7b6be8588d39b75b16aefbb6d209; evidence: [1296]

~~~solidity
"_recipient.transfer(address(this).balance);"
~~~

**18 / buggy_7.sol / 13263 -> 4359 / this.balance**

- spellings: ["address(this).balance"]; source SHA256: 0a5d21c387405e2a5ad6ac20dfa11099fc3eaf41c87cc3e35c9e73d3a08b0b9e; evidence: [2053]

~~~solidity
"_recipient.transfer(address(this).balance);"
~~~

**19 / incorrect_constructor_name1.sol / 13264 -> 7884 / msg.sender**

- spellings: ["msg.sender"]; source SHA256: d918731cebddf34ad385dd799691237e0ec1aab09f34ce7eb6bbe83ec86cd8c8; evidence: [2058]

~~~solidity
"require(msg.sender==owner);"
~~~

**20 / buggy_20.sol / 13149 -> 4704 / tx.origin**

- spellings: ["tx.origin"]; source SHA256: 05c8e66580eea0f1c776a153e2ca3cbda486d4e70d5b8ed5689ba3479940ffc9; evidence: [465]

~~~solidity
"require (tx.origin == owner_txorigin37);"
~~~


## 2026-10-25 Prompt 5.0: diagnostics complete (Codex)

Files added: attention_probe.py, grammar_shape_audit.py, tests/test_attention_probe.py and tests/test_grammar_shape_audit.py. Existing implementations remain unchanged.

One CPU eval/no_grad pass per task reproduced 1070/1070 pairs with exact recalculation error 0 across eight layers. First-layer proportions of multi-neighbor ENV heads with max>=.99 were 85.82%/62.04%/76.48%/54.68%, respectively. READS_STATE ranged from 98.62–99.77% and next_line from 96.35–98.91%. All second-layer proportions were 0%. For 70 pairs, messages and residual inputs were identical. In 269 pairs, the highest-ranked value matched without sufficient evidence for full attribution. The remaining 731 pairs had small nonzero second-layer differences within tolerance. No model integration error was identified. G0 was not measured separately, so conjectures remain unverified. See training_changes §46 and prompt5_v1/attention_probe/ for full tables and interpretation limits.

The grammar scan covered 384 instances/256 unique source identities across four tasks. Direct binary/unary suffix slots occurred 363/296/218/164 times. Counts of absorbed push/pop and expression-level user_defined_type were both 0. The final grammar_shape_audit_r1 adds whitespace prefix and external metadata asset checks to the new audit tool without changing the analyzer. Earlier audit artifacts were preserved.

Two minimal adjustments approved in call_5b82ed0af4c443a8ad73d74579bde566 are recorded in approved_interface_adjustments.json. Load and verify the source manifest once and invoke each layer once, reusing intermediate graphs. Generality tests use 20 synthetic identities to satisfy the original 5/10 folds. Actual splits and frozen analyzers will remain intact.

Commands: python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests and the same command targeting scripts/DFG/tests tests/test_graph_utils.py. Actual diagnostic commands and artifact paths are in training_changes §46. See the addendum below for final counts. No training, GPU measurement, solc execution or push occurred. This phase received its own local commit first.


Final verification: v2 597 passed (8 existing warnings), legacy DDG/graph_utils 223 passed (29 existing warnings); 820 passed, 0 failed/skipped. Grammar targeted 42 passed, attention targeted 17 passed. Logs: prompt5_v1/phase0_final_v2.log and phase0_final_legacy.log. All 11114 protected tracked file SHAs and all three original document prefixes verified unchanged. Grammar r1 task JSON SHAs equal the prior scan; only audit input guards improved.


## 2026-10-25 Prompt 5 parts 1–5 complete (Codex)

Added pipeline.py, tasks.py, inputs.py, store.py, cli.py, EXTENDING.md, test_pipeline.py, test_tasks.py, task_fixtures.py and test_cli.py. Only existing layers are combined. F0 references original files. F1/F2/F3 derive from forward relation sets and G3/G3R share F3. The approved distinction between loading source once per task and independent parsing inside each layer is documented. The 20 synthetic identities support the actual 5/10-fold functions. Separate version metadata references are retained. The registry contains no category-specific branches.

Targeted tests yielded 43+31+28 passes. Final counts: full v2 699 + legacy DDG/graph_utils 223 = 922 passed, with 0 failures/skips and 8/29 existing deprecation warnings. See training_changes §47 for commands and failures, and phase1_final_v2/phase1_final_legacy for logs. Every actual nested fold matched its original file field by field.

The source manifests cover 384 instances (142/71/114/57) across four tasks with no missing source. Inputs and store were sealed independently. All four F0 entries directly reference the original paths and file SHA digests. No new F0 hcg file was created. The default build produced 12 new graphs + 4 F0 references for 16 entries and recorded 20 CPU model schemas. No forward pass, loss or training on actual graphs occurred. Runtime identities matched at the start and end of construction. Independent reading of the 12 new graphs showed that both fingerprints matched historical P2/P3/P4 references. After removing auxiliary nodes, 4/4 F3 graphs matched F2 exactly. Original nodes and edges and earlier layer attributes were preserved item by item. Historical bundle, receipt and graph SHA digests were verified again without overwriting existing artifacts.

Actual task durations include loading, analysis, serialization and schema construction. RSS is the cumulative high-water mark of the same process through each task’s completion, rather than an independent peak per task.

| Task | Total seconds | Cumulative process peak MiB |
| --- | ---: | ---: |
| reentrancy_contract | 280.51 | 2293.73 |
| reentrancy_node | 175.84 | 2293.73 |
| access_control_contract | 200.96 | 2293.73 |
| access_control_node | 99.88 | 2293.73 |

Acceptance bindings and artifacts:

- `inputs/manifest.json`: `a5d7f7a080a617dcda1ffc56804e581fa5b6ce2850c8d82f62ee47be75d23edf`
- `inputs/manifest.seal.json`: `81d36660f044ebc71921aaf98f165104a880bb2e3eced14354f2b4afe4d5c786`
- `graphs_v1/store.json`: `43e45227f7ccd9ebcbb034cb9e64b2cf430acf2c81dfb458b6ceadc344c67d5b`
- `graphs_v1/store.seal.json`: `ca6c7ea13cc7304a2de863c14ed9e6fbbac31ec554350894d61a5839197d46fb`
- `prompt5_v1/independent_graph_comparison.json`: `a5ed87cfd41d72cab51a05d55cf8f395e904aae9cdc636ceba980305e0145513`

Complete build_summary.csv (identical to the sealed file). The cumulative_seconds field measures elapsed time from the start of a task through a given layer. The new_canonical field gives the maximum number added across the corresponding profiles. See new_canonical_by_profile for differences by direction.

~~~csv
task_id,graph_key,profiles,nodes,edges,DATA_DEF_USE,WRITES_STATE,READS_STATE,ENV_FLOW,env_nodes,new_canonical,new_canonical_by_profile,L1_functions,L1_supported,L1_support_fraction,state_declarations,anchored_state_declarations,state_anchor_fraction,cumulative_seconds
reentrancy_contract,F0,G0,18312,19267,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,44.49224733401206
reentrancy_contract,F1,G1R,18312,24926,5659,0,0,0,0,42,"{""G1R"": 42}",3404,3128,0.918918918918919,0,0,,110.59969158700551
reentrancy_contract,F2,G2R,18312,32348,5659,3108,4314,0,0,58,"{""G2R"": 58}",3404,3128,0.918918918918919,2369,2369,1.0,177.51898770302068
reentrancy_contract,F3,"G3R,G3",18610,36205,5659,3108,4314,3857,298,68,"{""G3"": 34, ""G3R"": 68}",3404,3128,0.918918918918919,2369,2369,1.0,278.6237832000188
reentrancy_node,F0,G0,12036,11710,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,24.43905459198868
reentrancy_node,F1,G1R,12036,15129,3419,0,0,0,0,42,"{""G1R"": 42}",2045,1960,0.9584352078239609,0,0,,65.26113055300084
reentrancy_node,F2,G2R,12036,20453,3419,2254,3070,0,0,58,"{""G2R"": 58}",2045,1960,0.9584352078239609,1788,1788,1.0,109.0333901779959
reentrancy_node,F3,"G3R,G3",12223,23653,3419,2254,3070,3200,187,66,"{""G3"": 33, ""G3R"": 66}",2045,1960,0.9584352078239609,1788,1788,1.0,174.89089208998485
access_control_contract,F0,G0,13432,15538,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,30.342772722011432
access_control_contract,F1,G1R,13432,21251,5713,0,0,0,0,44,"{""G1R"": 44}",3148,2791,0.886594663278272,0,0,,79.46025053001358
access_control_contract,F2,G2R,13432,25068,5713,1609,2208,0,0,62,"{""G2R"": 62}",3148,2791,0.886594663278272,922,922,1.0,127.71584202800295
access_control_contract,F3,"G3R,G3",13693,27604,5713,1609,2208,2536,261,72,"{""G3"": 36, ""G3R"": 72}",3148,2791,0.886594663278272,922,922,1.0,199.33407922001788
access_control_node,F0,G0,7710,8840,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,14.905203856003936
access_control_node,F1,G1R,7710,12729,3889,0,0,0,0,44,"{""G1R"": 44}",1958,1856,0.947906026557712,0,0,,38.528895382012706
access_control_node,F2,G2R,7710,14587,3889,767,1091,0,0,62,"{""G2R"": 62}",1958,1856,0.947906026557712,403,403,1.0,62.25203139000223
access_control_node,F3,"G3R,G3",7892,16535,3889,767,1091,1948,182,72,"{""G3"": 36, ""G3R"": 72}",1958,1856,0.947906026557712,403,403,1.0,99.24081490701064
~~~

SHA digests for 11114 previously protected files and the historical prefixes of three documents were preserved. See phase1_code_inventory.json for new code digests and independent_graph_comparison.json for independent acceptance checks. The prompt5_v1/ directory contains input, graph construction and verify command logs. Full schemas and parameter counts are in graphs_v1/store.json.

Arguments used for cli build: `--manifest scripts/DFG/experiments/artifacts/dfg_v2/inputs/manifest.json --tasks reentrancy_contract,reentrancy_node,access_control_contract,access_control_node --graph-keys F1,F2,F3 --output scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1`. Do not overwrite existing directories. Repeatable read-only verification: `python -B -m scripts.DFG.dfg_v2.cli verify --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1/store.json`.

Earlier code, data, graphs, labels, features and models were unchanged. Training on actual graphs and Prompts 6–8 had not begun. No solc execution or GPU preflight occurred. This phase delivered unified graph storage and equivalence verification only, without evidence of an F1 gain. The two local commits remained separate as requested. No push occurred. AI responsible for implementation and documentation: Codex.


Final acceptance: cli build exited 0; independent cli verify exited 0 (16 graph entries, 20 recorded schemas, 0 verification HGT constructions/forwards). Actual runtime SHA map still matches build-time; original 11114 protected files and historical document prefixes verified unchanged. Proof: prompt5_v1/final_acceptance.json.


## 2026-10-25 Prompt 6: sealed Oracle, optional external comparison and manual sampling (Codex)

### Implementation and sequence

Starting point: f5e1260, branch dfg-v2. The initial pull --ff-only confirmed synchronization. First, 20 .sol/.expected.json pairs were independently written and committed as aded5023a0adb759cb458b2e238ccdc480be1d35. The SEAL and comparator followed. Commit f80073f34d6747a9e94fa67c0a1fefa93e231bc9 records tools, tests and classifications. Observed results did not alter original expectations.

Added oracle_check.py, validate_slither.py, review_sheet.py, score_review.py, tests test_oracle_check.py, test_validate_slither.py and test_review_sheet.py, plus oracle/SEAL.json and CLASSIFICATIONS.json. This verification-only step left the analyzer, pipeline, HGT, tokenizer, labels and existing graphs unchanged.

User-approved adjustment: tuples correspond to single statement nodes in the original HCG. Verify x/y definitions→tuple and tuple→a/b uses, including declaration identity and forbidden edges. Elementwise value flow within tuples is explicitly excluded. No nodes were added and the analyzer was unchanged. The Slither L1 comparison is also marked partial. The frozen audit contains only projected endpoints and cannot represent the complete set of def/use occurrences.

### Oracle acceptance and input to Prompt 6b

Final report: scripts/DFG/experiments/artifacts/dfg_v2/prompt6_v1/oracle_run_v2/summary.json. Of 20 cases executed, 17 matched exactly and 3 showed discrepancies. There were 85 expected relation facts, 32 prohibitions and 0 forbidden-edge violations. The 24 intentional approximations were marked separately. None of the examples underwent compilation verification. Successful Tree-sitter parsing does not establish successful compilation.

| Relation | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| DATA_DEF_USE | 47 | 4 | 3 | 92.16% | 94.00% |
| WRITES_STATE | 8 | 0 | 0 | 100% | 100% |
| READS_STATE | 15 | 0 | 0 | 100% | 100% |
| ENV_FLOW | 12 | 0 | 0 | 100% | 100% |

The figures above compare against the original sealed expectations and include errors in those expectations. They cannot estimate true correctness across the entire dataset. All 8 discrepancies have classifications and evidence:

- 04_for_update had 6 incorrect expectations. The original CFG_solidity.py creates and connects a separate update node at lines 621–627 and 654–656, so i++ cannot be projected onto the entire for statement. The original expectations were retained with supporting evidence from the code and the language’s loop execution order.
- 18_environment_synonyms had 1 spelling error in the expectations. The expected gasleft attribute must be distinguished from gasleft() in the source. Both actual msg.gas and gasleft() were recognized and mapped to the same environment key. Neither expectations nor analyzer were changed.
- 16_call_option_fields revealed 1 implementation coverage gap. L1 failed to recognize the struct_expression in call{value: x}. Function-level fallback omitted the edge from the definition of x to its read at the call. The relevant methods are scripts/DFG/access_extractor.py::AccessExtractor.reads and dfg_v2/l1_access.py::V2AccessExtractor.reads. The original HCG and function were retained without publishing partial facts. L2 still reads target correctly and excludes the field names value/gas/salt as variables. Prompt 6b should correct this issue, create separate graphs_v2 and repeat verification. This stage involved no fix or graph rebuild.

Beyond edge sets, the comparator checks spellings/via_alias attributes, environment counts, forbidden edges, encoder independence and execution errors. Failed executions do not count as successful empty examples. The original v1 report is retained. The strengthened v2 checks provide the final reference. The classification file binds the final report SHA.

### External comparison and outstanding human review

Slither 0.8.0/crytic_compile 0.2.4 were installed. Neither solc-select nor approved offline compilers were available. All 142 reentrancy files (27 with exact versions, 115 without) and 114 access control files (16 with exact versions, 98 without) were skipped. There were 0 compilations and 0 comparisons, with null P/R. See prompt6_v1/slither/report.json. No online installation or new compiler execution occurred.

The blank spreadsheet for the user is scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv (UTF-8 BOM). With seed=0 and 15 files each for R/AC, the 512 edges comprise 132 DATA_DEF_USE, 122 WRITES_STATE, 129 READS_STATE and 129 ENV_FLOW. Fill only verdict (correct/wrong/unsure) and note. Preserve all other columns, row order and count. The AI entered no judgments. The original blank sheet, byte-level provenance and SHA digests are sealed. For each relation report correct/(correct+wrong) and a Wilson 95% interval, listing unsure and blank entries separately. An entirely blank sheet returns null and cannot yield a spurious 100%.

~~~bash
python -B -m scripts.DFG.dfg_v2.score_review \
  --csv scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv \
  --seal scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.seal.json
~~~

### Tests, invariants and stopping point

In the mando environment with the shared context variables
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

Final results were 765 + 223 = 988 passes, 0 failures or skips and 8/29 existing DGL distutils and NetworkX gpickle deprecation warnings. Targeted passes included 19 Oracle, 19 Slither and 28 review checks. SHA digests for 11128 protected files and prefixes of three historical documents were preserved. The store.json SHA remains 43e45227f7ccd9ebcbb034cb9e64b2cf430acf2c81dfb458b6ceadc344c67d5b. See prompt6_v1/final_acceptance.json.

Verification establishes that all discrepancies were classified. It does not establish universal Oracle success or complete Solidity verification. Human assessments and external compiler comparisons remain pending. The Prompt 6b fix requires new graphs and reports without overwriting graphs_v1. Pipeline encoding of the new Chinese passages was corrected while preserving historical prefixes. Work stopped after the requested three local commits without pushing, training or beginning Prompt 6b/7/8. See training_changes §48 and PROMPT6_REPORT.md for implementation details.


## 2026-10-25 Prompt 6b — L1 correction, rebuild and evidence identity verification complete

Modified by Codex (AI). ExtendedAccessExtractor is the actual class name. V2AccessExtractor in the documentation is descriptive. Only reads changed in L1. A struct_expression reads the callee/type and each value, excluding field names. The user approved handling type_name in new_expression without reading type names as values. Unknown shapes retain fallback.

Added store_diff.py, tests/test_store_diff.py and oracle/CLASSIFICATIONS_v2.json. Modified l1_access.py, score_review.py, test_l1.py, test_l1_access.py and test_review_sheet.py. Existing DDG, HGT, features, labels, folds and training were unchanged.

|Task|Recovered functions|New DATA_DEF_USE edges per F1/F2/F3|Edges with renumbered prior references|Changed reasons among remaining fallbacks|
|---|---:|---:|---:|---:|
|reentrancy_contract|7|51|2709|3|
|reentrancy_node|4|50|1294|3|
|access_control_contract|6|60|2231|0|
|access_control_node|3|34|1147|0|

The 20 instances count functions across tasks without collapsing identical source functions. The cumulative graphs count 585 edge additions including repetitions, so the figure cannot represent 585 independent new facts. Recovery was due to new_expression. All 16 graph entries and 20 schemas were complete. Prior nodes, attributes and base edges remained unchanged, and L2/L3 semantics and edge attributes matched individually. Only recovered functions contributed new edges.

The user approved two verification adjustments. Original failures remain documented. After evidence index renumbering, references must resolve to facts identical in all fields with unchanged order and multiplicity. Export the old→new mapping. For functions still in fallback, only the diagnostic reason may advance. Facts must remain empty with partial=false and unchanged identity and other metadata. Negative cases cover misdirected, tampered or repeated references, changes to existing facts and residual facts after fallback.

All 512 original human review entries passed semantic binding checks. Only references changed in 76 rows. The 111 new edges from the two contract tasks lie outside the original sample. There was no resampling or proxy entry of verdict/note. Actual scoring with --equivalence passed. The blank sheet had 0 completed entries and null proportions.

Oracle passed 18/20, with 7 expectation_error entries and 16_call_option_fields fixed. The original 20 expectation sets and classifications remain unchanged. Fix commit f270ed6 and audit commit c09bbbc. Targeted tests went from 9 failures to 9 passes. The new branch went from 7 failures/9 passes to 16 passes. The 2 index failures and 1 reason failure subsequently passed. Final targeted results were 90 passes. The combined suite with 6c recorded 886 v2 + 223 legacy = 1109 passes, 0 failures or skips and 8/29 existing warnings.

The initial graphs_v2 build failed its final runtime digest check because the full-tree scan included a temporary candidate .py file. The failed directory was preserved. The candidate was renamed .py.txt without changing the scanner. A separate graphs_v2_r1 rebuild took 891.38 seconds, with 387 runtime SHA digests unchanged. cli verify took 80.29 seconds, final diff 267.02 seconds and equivalence scoring 281.39 seconds. Earlier verification logs separately retain literal index differences and changed fallback reasons. The original seal is unchanged.

Subsequent Prompt 7/8 work uses graphs_v2_r1/store.json. graphs_v1 is historical only and the first graphs_v2 is unusable. See training_changes §49 and prompt6b_v1/store_diff_r2 for SHA digests and commands. No model forward pass, training or additional categories were run.


## 2026-10-25 Prompt 6c — full L1 events and version-bound Slither verification complete

Modified by Codex (AI). The user directly authorized compiler installation and downloads in this phase, allowing the external verification preparation described in the template. Existing analysis semantics remain unchanged. Added l1_occurrences.py, tests/test_l1_occurrences.py and tests/test_validate_slither6c.py and modified validate_slither.py. Formal commit 7918427. See training_changes §50 for the full decisions and evidence.

The version manifest covers 256 files and 26 versions, with 43 metadata, 207 pragma_derived and 6 fallback_default assignments. The user approved retaining auto_version_solc default 0.4.25 for six files without pragmas and reporting that provenance separately. No pragma-derived or default versions were presented as exact SupportedSourceView metadata. Installed solc-select 1.0.4 and pycryptodome 3.20.0 while retaining Slither 0.8.0/crytic_compile 0.2.4 and all other package versions. Compiler dual hashes and --version checks passed without changing the global version. Each file ran once under its preselected version without switching after failure.

|Task|Total|Compared|solc failures|Incomparable mappings|L1 P/R (%)|L2 P/R (%)|
|---|---:|---:|---:|---:|---|---|
|reentrancy_contract|142|131|8|3|72.9465 / 88.9611|98.9022 / 86.9463|
|access_control_contract|114|108|3|3|60.5259 / 87.8706|98.2994 / 85.4167|

Slither analysis failures, unknown exceptions and missing-tool skips all totaled 0. The 6 incomparable files lacked CFG filenames and involved versions 0.4.0/0.4.2/0.4.9. These included simple_dao and parity_wallet_bug_2. No mapping was inferred by guesswork. All 11 compilation failures involved pragma_derived versions. Details and source SHA digests were retained. Graphs still include every original model sample.

“Full L1” denotes the unprojected IR event–symbol set for currently supported functions, distinct from token counts or DDG edges. Supported functions follow the actual legacy/v2 route with read-only collection of reads/writes/weak_writes. Fallback retains no partial results. The union across Slither multiple-inheritance contexts preserves provenance. Primary matching still uses original line/name/access triples, with declaration identity audited separately. Excluded alias/modifier counts are visible. Inheritance remains included. Missing CFG provenance excludes the entire file from comparison. Compilation exceptions are classified by their chains without guessing from the top-level SlitherError.

Entry initializations account for 98.59% of L1 extras in reentrancy and 93.16% in access control. Fallback accounts for 96.54%/97.43% of missing events. Recall of 99.5727%/99.6461% on supported functions is diagnostic only. Overall recall remains 88.9611%/87.8706%. L2 confirmed one scope difference involving state declaration initialization. Two further cases merely differ between the Slither statement start and the actual L2 read line, with projected edges present. Remaining differences await human assessment. first20 uses stable order without random sampling or automatic error judgments.

Final results were 886 v2 passes (8 existing warnings) and 223 legacy DDG/graph_utils passes (29 existing warnings), totaling 1109 with 0 failures or skips. Targeted tests passed 58 checks. Exception-chain tests passed 6 with 25 deselected. The initial candidate NameError and correction history are preserved. Commands follow.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.validate_slither \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full
~~~

The formal outputs above already exist. Use a fresh directory for any rerun. Execution took 219.89 seconds. The approximately 152 MB report.json, event-level evidence and seal remain local. See results_compact.json for the readable summary, result_review.json for independent review and final_acceptance.json for final invariants and tests. Source and F3/audit/store input digests were rechecked after execution.

Continue using graphs_v2_r1/store.json. Prior seals and human review sheets were unchanged. No modern Oracle examples were compiled. Prompt 7/8, training and push remained pending. External event agreement cannot replace human edge judgments or final model experiments.


## 2026-10-25 Prompt 6d completed (Codex)

Reviewed updated §4.1 and 6d. git pull --ff-only confirmed the branch was current. Prior 6b/6c approvals remained in effect. This phase added verification tools only without repeating 6b.

Files added include slither_align.py, slither_mapping.py, slither_review.py, review_supplement.py and 4 test files. Existing changes were limited to the direct call_argument branch of new_expression in l1_access.py and test_l1_access.py. Added PROMPT6D_REPORT.md and PROMPT6D_CATEGORY_EXAMPLES.md and appended to HANDOVER and training_changes §51 while preserving historical text.

Final input remains graphs_v2_r1/store.json. Direct call_argument counts were 0/0/0/0 across the four source corpora. Both fingerprints matched for all 12 temporarily rebuilt F1–F3 graphs. All 16 graph entry SHA digests were identical. F0 references and 20 model schemas remained unchanged. Temporary graphs served only to verify invariants, without forward passes, training or optimization. Only the 31 temporary duplicate files created here were removed after success, preserving the comparison record.

One-to-one span comparison corrected IR event merging, scope renaming, premature matching by entry events at equal starts and delete operand classification. Earlier alignment_v1/v2 outputs remain intact. Original 6c metrics are preserved. New candidate/reference/match counts follow.
- Reentrancy L1 had 12345/10215/8974, P/R 72.6934/87.8512%.
- Reentrancy L2 had 7658/8563/7368, 96.2131/86.0446%.
- Access control L1 had 14359/10024/8719, 60.7215/86.9812%.
- Access control L2 had 3994/4425/3802, 95.1928/85.9209%.

All 13,857 differences received mutually exclusive categories. Fixed rules selected 172 of 773 other events for individual AI-assisted review. No v2_defect was confirmed. Earlier judgments were reused for 165 events only after full evidence equality checks. Another 7 were newly reviewed. Conservative limits on version, alias and modifier coverage remain unresolved functionality. Unsampled events and human edge precision have not been verified. The original Oracle 18/20 stands.

Strict all-node mapping still failed for the six earlier files. Of 254 nodes, 76 matched exactly, 98 lacked expressions and 80 differed. All files remain incomparable. The blank review_v1b sheet for 111 new edges is sealed with verdict/note unfilled. The 3 extra out-of-scope read-only Slither probes on 2 files were stopped and reported separately, excluded from official metrics and explicitly identified as unauthorized deviations. The earlier misreading of 5 modifier events was corrected in the record. The original seal and selection remain unchanged.

Verification used python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests (970 passes, 8 existing warnings) and the same command with scripts/DFG/tests tests/test_graph_utils.py (223 passes, 29 existing warnings). Total 1193 with 0 failures or skips. Targeted checks passed for comparator 34, mapping 23, sampling 16 and combined L1/supplementary table 92 without double counting. See PROMPT6D_REPORT.md for the actual CLI and outputs.

Artifacts reside in artifacts/dfg_v2/prompt6d_v1/ (alignment_v3, review_other_v3, mapping, tests, temporary_rebuild_comparison, final_acceptance) and review_v1b/. Production augmentation relations, HGT, tokenizer, labels, folds and prior training code are unchanged. Work stopped after a local commit without pushing or starting Prompt 7/8.


## 2026-10-25 Prompt 6d.1 verification tools and required review complete

- Reviewed updated §4.1/6d.1 and confirmed the latest revision via pull --ff-only. Reused 6b. Only verification tools changed. The analyzer, pipeline, HGT, tokenizer, graphs, labels, splits and training remained unchanged. Added slither_units, slither_patterns, slither_conventions and six handwritten examples/tests. Extended slither_align and slither_review.
- L2 now counts (Unit, variable, READ/WRITE). R candidates fell from 7658→7485 and FP from 290→117. AC candidates fell from 3994→3863 and FP from 192→61. Matches and FN were unchanged. Removing duplicate FP in already matched Units eliminated 135/120 cases, totaling 255. The net reduction of 304 FP also includes consolidation of 49 duplicates within unmatched alias Units. L1 is unchanged. Metrics measure event agreement rather than vulnerability F1.
- The original 773 other events comprised 255 resolved duplicates, 517 covered by new predicates and 1 unexplained rubixi state loop. All predicate checks passed for 5 examples in each of five categories. Reclassification of the previous 172 plus the remaining 1 and 25 new cases yielded 198 review records, comprising 60 artifact, 50 scope, 72 convention and 16 unclear with 0 confirmed v2_defect. The 16 unclear entries correspond to 15 identities. All 76 additional binding differences mapped from state_name_ambiguous to scope_limit. None involved actual state loss through inheritance fallback.
- Existing trusted solc 0.5.11 ran 6 handwritten files, with 6/6 successful. No Slither reruns on the actual corpus or downloads occurred. Evidence for local scalar loop Phi differs from that for L2 state loops. Memory probes cannot establish storage/reference behavior. The 241 state member-chain write_base_read cases still lack corresponding minimal mechanism evidence and cannot all be classified as convention.
- Final results were 1075 v2 + 223 legacy = 1298 passes, 0 failures or skips and 8/29 existing warnings. Logs preserve intermediate escaping/integration errors, Unit span classification revisions and input SHA binding revisions. Prior reports remain intact. Final alignment_v4_r2, review_r2, binding_review and final_acceptance reside under prompt6d1_v1/.
- Graphs remain graphs_v2_r1. Of 13553 differences, 203 received individual review and 13350 lack individual semantic assessment. Of 517 cases covered by new predicates, 391 were not individually reviewed. Having 0 unexamined other events does not establish correctness across all differences. The review gate remains unresolved_analyst_findings. Original human review sheets for 512/111 edges are blank. No training or progression to 6e, 7 or 8 occurred. See training_changes §52 and PROMPT6D1_REPORT.md. Implementation, review and documentation by Codex (AI).

See PROMPT6D1_REPORT.md for final commands and detailed tables. Prior v3 and 6c reports and graphs_v2_r1/store SHA are unchanged. Review evidence was referenced only after exact equality of all r1/r2 differences. No design change required replacing the user’s plan. Empirically unresolved cases remain unclear without forcing definitive conclusions merely to reduce other counts. Retain these limitations in subsequent work. Event agreement cannot serve as Buggy-F1 or human edge accuracy.


## 2026-10-25 DFG v2 Prompt 6d.2 — category checks passed with bounded residuals (Codex)

Revised and reviewed by Codex (AI). pull --ff-only advanced to 95775d3. Added only 7 verification tools, 5 tests, 9 fixtures and reports. The original analyzer, pipeline, HGT, tokens, graphs, labels, folds and training remained unchanged. See training_changes §53 and PROMPT6D2_REPORT.md.

- For each of 28 nonempty strata, seed0 selected 10 random examples or all if fewer. Individual review of 242 cases found 129 convention, 110 scope and 3 unclear. All mechanical predicates held. Group decisions comprised 25 accepted and 3 accepted_with_residual.
- The full residual comprises 10 FN (9 aggregate loops + 1 rubixi), exceeding the 3 sampled cases. Under the approved stricter criteria, individual checks of definitions, KILL and effects on existing facts passed within the current weak-definition abstraction. The mechanism remains unclear, with no confirmed v2_defect.
- Final gate status is passed_with_bounded_FN_residuals. **graphs_v2_r1/store.json is the final graph store for Prompt 7/8** (SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4). Carry forward the residuals and scope limitations without claiming all differences were eliminated.
- All 178 alias FP were single-root READ events, with 0 missing WRITE and 0 multi-root FP. The 4 FN arose from conservative callable rejection triggered by user identifiers with the same name in different blocks, independent of language ambiguity. Full identity and shape checks covered bare 342, initializer 771, fallback 2402 and aggregate 25.
- Four user approvals covered additional FN impact checks, original fixture declaration controls, supplementary READ evidence for aliases and one run per version of the extra shape fixture. The actual 16 attempts yielded 13 successes and 3 syntax failures, with 13 distinct successful identities. The indexed/byte conversion failures were preserved. Only failures were retried. No corpus recompilation or installation occurred.
- Of the previous 15 unique unresolved cases, 9 storage subscript writes were explained. The 5 loops and rubixi remained, with 4 further loops of the same type in the full population. Prior classifications and judgments are unchanged.
- The 84 new tests are included in 1159 v2 + 223 legacy = 1382 passes, 0 failures or skips and 8/29 existing warnings. Read-only verification passed for 16 graphs and 20 schemas. All 11208 existing nondocument files and the original prefixes of three documents remained unchanged.
- Automated approval rejected an additional pickle read. The restriction was respected, using frozen JSON and graph SHA instead. A previous independent cli verify was archived separately without implying the denied read occurred.
- Artifacts under prompt6d2_v1 include categories/validation.json and summary.csv, both impact analyses, all probes/retries, followup, test XML/logs and final_acceptance. Selection SHA 94e545c3a56c41b9fa1d3bc967af6b928c79a2c2edd5bd0126a801420255c678.
- See Section 8 of the report for actual commands. Output generation refuses overwrites. Code and reports were committed locally. Original runtime artifacts remain in WSL. No push, training or Prompt 7 work occurred. No proxy judgments were entered in the original human edge sheet.


## 2026-10-26 Prompt 7 — training integration complete, stopped at GPU memory verification (Codex)

Implementation, testing and documentation by Codex (AI). Reviewed updated §4.1/P7, RECON §5 and dependencies first. pull --ff-only confirmed 44f714c was current. Added experiment/ entry points for training, protocols, initialization, checkpoints, resources, execution and equivalence, a README and 5 test files. Prior DDG, HGT, tokenizer, graphs, labels, folds and training scripts are unchanged. See PROMPT7_REPORT.md and training_changes §54.

Two user approvals applied. Shared G0 parameters must match exactly. Added relations use the full Xavier range of each profile, without guaranteeing equal values for identically named added rows across augmented profiles. Three 3-epoch equivalence checks are separate from the 8 pilots. The G3R memory gate precedes other GPU runs. Full-graph forward propagation retains three partitions. inner_train updates parameters, inner_val selects best and outer_test supplies supervised scoring only after fitting. This supersedes the paper CV validation convention. capture_model_input handles env/REV with additional profile/reducer bindings. Checkpoints retain the generic ddg-controlled-v1 format.

- Store verification passed for 4 tasks, 16 graphs and 20 schemas. graphs_v2_r1 remains the final input subject to 6d.2 limitations.
- The 113 new tests are included in 1272 v2 + 223 legacy = 1495 passes, with 0 failures or skips and 8/29 existing warnings. CPU small-graph and 20-file end-to-end checks passed.
- For actual R contract fold0, the old and new CPU implementations each ran 3 epochs using the same historical 113/29 split, initialization and fit seed. Maximum train/val loss difference per epoch was 0.0. CPU reload was bitwise identical. These are separate from nested results.
- The sealed pilot plan comprises 8 fold0 jobs across 4 tasks and G0/G3R. Nested file counts are R contracts 90/23/29, R nodes 50/13/8, AC contracts 72/19/23 and AC nodes 40/11/6. New initializations use semantic bindings without reusing trained weights.
- The first R contract G3R run completed only epoch 1. Minimum free GPU memory was 12 MiB <100, with 3299.8477 MiB allocated and 3536 MiB reserved. All 76 samples were error-free. The program stopped proactively with MemoryGateError without OOM. Partial best, history and failure records remain. There is no last, result or success receipt. Totals stand at 0/8 complete, 1 failure and 0 retries.
- The historical 3-epoch GPU comparison, other 7 jobs, full GPU gradient checks and reload verification remain unexecuted. There is no F1 conclusion from the 8 pilots or reliable timing estimate for 150 runs. Prompt 8 cannot begin.
- The template allocator option string was absent from the older local torch library. Support for max_split_size_mb is uncertain. No setting or upgrade was applied. The probe already runs in a dedicated process. Explicit retry awaits the user’s choice among freeing external GPU memory, checking the allocator, using a compatible GPU with more memory or another option. No automatic downscaling.

Artifacts are at O=artifacts/dfg_v2/prompt7_v1. See the report for actual commands and failure paths. Three existing documents received append-only updates. Existing code and artifacts remain unchanged. Local commit without automatic push. This phase stopped at the memory gate.


## 2026-10-26 DFG v2 Prompt 7b — integration complete, CPU numerical verification failed (Codex)

Implementation, review and documentation by Codex (AI). Starting at 60aa23e, added a shared K/Q/V layer and nonempty_mean variant. The default remains original. The model, plan, initialization, checkpoint/result now carry layer_impl. Cross-implementation restores are rejected. Prior HGT, DDG, tokenizer, graphs, labels, folds and numerical optimizer rules are unchanged.

The user approved tensor-scale relative gradients with additional elementwise reporting. After the purely relative criterion failed on near-zero small-graph gradients, an absolute tolerance of 1e-8 was added. Bitwise forward agreement and the 1e-6 CPU three-epoch loss threshold remain unchanged. The 94 new tests are included in 1366 v2 + 223 legacy = 1589 passes, 0 failures or skips and 8/29 existing warnings.

Four actual mean CPU groups passed forward and gradient checks. All three-epoch loss differences exceeded 1e-6. R/G0/nonempty_mean matched in the forward pass, but one query weight gradient differed by 1.593e-8, exceeding the allowed 1.023e-8 and halting execution. In total, 5 static groups and 4 pairs/8 three-epoch CPU diagnostics ran (24 epochs). The final group and nonempty trajectories remained pending. CPU best/last reloads matched. These diagnostics do not count toward the 8 GPU pilots.

No mixing of AC/G0 initializations, supervision or optimizer settings was found. The evidence is consistent with backward accumulation and Adam amplification, but without stepwise trajectories the sole cause remains unconfirmed. GPU diagnostics totaled 0 and pilots 0/8. No new pilot plan was sealed. The previous P7 failure remains unchanged. GPU memory issues remain unresolved and Prompt 8 has not started.

See PROMPT7B_REPORT.md and training_changes §55. Artifacts under prompt7b_v1 remain in WSL. The 11061 tracked files outside the frozen scope matched by SHA. Checks passed on 4 fixed tasks and 16 graphs. Three historical documents received append-only updates. Code and reports were committed locally without automatic push.

| Task | Profile | reducer | Maximum absolute loss difference over three epochs | Outcome |
|---|---|---|---:|---|
| reentrancy_contract | G0 | mean | 2.92062759e-06 | Trajectory check failed |
| reentrancy_contract | G3R | mean | 7.03334808e-06 | Trajectory check failed |
| access_control_node | G0 | mean | 8.82148743e-06 | Trajectory check failed |
| access_control_node | G3R | mean | 2.31862068e-05 | Trajectory check failed |
| reentrancy_contract | G0 | nonempty_mean | — | Gradient check failed before training |
| reentrancy_contract | G3R | nonempty_mean | — | Skipped after a prior check failed |

Verification status is implementation_tests_passed_cpu_numerical_gate_failed. See the report for the full file list, commands, approvals and outstanding items.


## 2026-10-26 Prompt 7b.1 — strict float64 small-graph verification failed before training (Codex)

Baseline c079e3a. Reviewed §4.1 and P7b.1 after pull --ff-only. Added only experiment/precision_validation.py, tests/test_precision_validation.py and PROMPT7B1_REPORT.md, with append-only updates to three records. HGT, trainer, optimizer, DDG, tokenizer, graphs, labels and folds remain unchanged.

Required DGL CPU float64 operations are supported. Standard small-graph forward results were bitwise identical. Only k_linears.0.bias failed the formal mean/norm preflight, with absolute difference 2.7647e-18, reference gradient 2.0762e-17 and relative difference 0.13316 >1e-10. Maximum absolute difference across all parameters was 1.5266e-16. Execution stopped per template without increasing atol or excluding bias. Near-zero cancellation can violate a purely relative threshold without establishing a logical implementation error.

A negative control omitted one canonical message in a temporary graph. Forward differences were 0.06952/0.10319 for mean/nonempty_mean. Each failed 9 non-bias gradient checks. The initial injection removed a stack slot, resulting in 23 passes and 1 failure. Only diagnostic injection was corrected. Assertions and previous logs were retained. All 27 new checks passed. Full results were 1393 v2 + 223 legacy = 1616 passes, 0 failures or skips and 8/29 existing warnings. Passing tests alone does not satisfy numerical verification.

SHA digests remained unchanged for 11251 existing tracked files, 164 prior artifacts and the fixed store. Original prefixes of three documents were preserved. Real graph float64 runs=0, optimizer fits=0, GPU runs=0 and pilots=0/8. Prior P7b failures were not reclassified. No new pilot plan or P8 execution began. Actual float64 processing still requires diagnostic dtype and initialization digest adaptations. Verification rules were left intact.

See the report, training_changes §56 and prompt7b1_v1 artifacts. The proposed mixed float64 tolerance awaits user confirmation and was not adopted here. Local code and documentation commit without automatic push.


## 2026-10-26 Prompt 7b.2 — new verification rules registered before execution (Codex)

Reviewed updated §4.1 and P7b.2. git pull --ff-only confirmed baseline a2957d6 was current. The user requested execution of the new document, authorizing these thresholds and the isolated float64 diagnostic path. Registration precedes execution on real graphs. This entry records the plan only. Results will be appended after completion.

For each case, G=max over parameters of maxabs(g_original). Each tensor must satisfy maxabs(Δg)<=1e-12*G+1e-10*maxabs(g_original). Pure relative differences are reported only. List each reference tensor with maxabs(g)<=1e-12*G and check that its candidate counterpart also satisfies <=1e-12*G. Explain each zero gradient outside key biases individually. The tensor’s own residual is no longer the sole criterion. Forward tolerance 1e-12 and three-epoch float64 trajectory tolerance 1e-9 remain unchanged.

Implementation adds only diagnostic modules, preserving production HGT/model/trainer/model_validation/optimizer. Retain 7b and 7b.1 failure records. Order of execution is small-graph and negative-control reassessment → six real static groups → six three-epoch trajectories → AC node GPU noise and historical comparison → R contract G3R memory probe → remaining pilots. Stop on any failed gate. The GPU 100 MiB threshold remains unchanged without automatic downscaling. New artifacts reside under prompt7b2_v1. Never overwrite earlier artifacts.


## 2026-10-26 Prompt 7b.2 — static numerical checks passed, CPU float64 trajectory halted by OOM (Codex)

Added precision_gate/precision_real/precision_gpu, three tests and PROMPT7B2_REPORT. No existing Python computation files changed. See training_changes §57. The global-scale mixed tolerance authorized in the updated template was registered before execution. Earlier 7b/7b.1 failures remain intact.

The small-graph reassessment passed and the missing-message negative control was still rejected. Both layers and logits matched bitwise in six real static cases, with maximum gradient difference 4.22853e-16. All passed. Near-zero lists agreed on both sides. Beyond key biases, cases involved single-source attention, unsupervised final-layer targets and initial saturation. Evidence was collected for the additional 14/22 entries in R/G0 and AC/G0. Dynamic explanations remain incomplete for additional entries in the other 4 cases, so some zeros lack a structural explanation.

R/G0/mean passed with a three-epoch difference of 1.55431e-15 across 2 complete diagnostic fits/6 epochs. The WSL kernel killed the original R/G3R/mean implementation for OOM (-9, anon-rss 7595332 KiB) under WSL 7865 MiB + swap 2048 MiB. This was a host-memory failure. The original partial record remains unchanged, and resource_failure.json records termination. The other 4 pairs, all GPU work, memory probes and 8 pilots remained unexecuted. No new pilot plan or successful CPU seal exists. Prompt 8 remains pending.

New GPU verification checks actual checkpoint SHA, sidecars and bindings. No real GPU run occurred. The 138 new checks are included in 1531 v2 + 223 legacy = 1754 passes, 0 failures or skips and 8/29 existing warnings. SHA digests matched for 11,254 existing tracked nondocument files, 184 prior artifacts and 34 store references. The 16 graphs and 20 schemas were unchanged. Three documents received append-only updates.
Artifacts under prompt7b2_v1 include kernel records, partial results, static checks, tests and zero-gradient evidence (3 complete no-grad forward passes, 1 resource termination, no optimizer). No automatic retry, WSL change or threshold relaxation occurred. A new attempt requires confirmation of the resource plan. Local commit without automatic push.


## 2026-10-26 Prompt 7b.3 — preregistration (Codex)

Baseline 07a0846. Reviewed updated §4.1/P7b.3 and confirmed currency using pull --ff-only. The updated template authorizes narrower trajectory coverage before execution without relaxing numerical thresholds afterward. Retain the 6 prior static groups and successful R/G0/mean trajectory. Run AC/G0/mean → AC/G3R/mean → R/G0/nonempty_mean serially in separate processes. Sample child RSS every 2 seconds. Above 6.5 GiB, terminate by script and record skipped_cpu_memory without retry. Both R/G3R groups are explicitly skipped by policy. The mean case cites the previous OOM and nonempty remains unexecuted without invented samples.

Seal a separate release policy requiring six static passes, documented passes or permitted skips for all prescribed trajectories and success in at least one of AC/G3R/mean or R/G0/nonempty. Never reclassify an actual numerical failure as a memory skip. The former strict six-group policy remains verifiable. Only after passage of the new policy run 3 noise diagnostics per GPU profile for two profiles, 1 historical comparison, a full shared-projection R contract G3R memory probe and 8 pilots including the probe. Memory and numerical thresholds and original HGT/model/trainer/optimizer remain unchanged.

Supplement zero-gradient classification by structure and parameter name only without further forward passes. Retain near-zero status where permanent zeros are unproven. Saturation is a possible explanation only. A finite set of initialization cases provides numerical evidence without proving equivalence for arbitrary inputs. New artifacts go to prompt7b3_v1 without overwriting old files. System memory, WSL and swap configuration remain unchanged. No Prompt 8 launch.


## 2026-10-26 Prompt 7b.3 — CPU/GPU numerical checks passed, full memory probe halted (Codex)

- Baseline 07a0846. Reviewed §4.1 and updated 7b.3 first. pull --ff-only confirmed the latest revision. Added precision_guard/precision_policy/precision_zero and 130 tests. Only 6 lines in precision_gpu explicitly dispatch the new schema. The previous six-trajectory policy remains. HGT, shared layer, model, trainer, model_validation, optimizer, DDG, tokens, graphs, labels and folds remained unchanged.
- The updated template directly authorized three RSS-guarded trajectories, two R/G3R policy skips and passage only after completing at least one additional dimension. Registration preceded execution without post hoc numerical changes. The prior 6 static groups, successful R/G0 mean trajectory and OOM records were reused read-only.
- AC/G0 mean had a three-epoch difference of 1.110223e-16 and peak RSS of 4.105 GiB. AC/G3R mean differed by 2.586820e-14 with a peak of 5.850 GiB. Both passed 1e-9. At 58.07 s, sampled RSS for R/G0 nonempty reached 6.953 GiB >6.5. The script issued SIGTERM (-15) without retry. Two-second sampling does not enforce a hard quota. AC/G3R met the coverage criterion. A new CPU manifest and seal were archived separately.
- The six static near-zero classifications comprised 463 tensor observations, including (a) 198 key biases, (b) 180 with a single distinct source, (c) 18 unsupervised final-layer targets and (d) 67 numerically near zero only. No extra model forward passes occurred. These are not 463 independent experiments. Saturation is unproven for group d. Near-zero supervised gradients do not rule out weight-decay updates.
- GPU G0/G3R each passed 2 original and 1 shared three-epoch runs. Repeated original runs differed by 0. Shared differences were 7.629395e-6/3.576279e-7 <1e-4. An additional 1 historical original-implementation replay had loss difference 0. All 7 diagnostic fits/21 epochs passed best/last and reload checks. None counted as pilots.
- The new pilot plan contains 8 jobs in a separate directory. Actual tensor digests for all 8 initialization sets matched the previous preparation. Configurations, graphs, support, seeds and splits agreed. Only layer_impl changed to shared. The first R contract G3R job stopped after 1 epoch at minimum device-wide free memory 66 MiB <100, with 1824.086 MiB allocated, 2048 MiB reserved and 44.33 s elapsed. No CUDA OOM occurred. The earlier original-implementation probe remains recorded at allocated 3299.848/reserved 3536/free 12. Memory use declined but still failed the gate. The layer implementation alone cannot explain every device-wide difference.
- Complete pilots=0/8. The other 7 remained unstarted. Partial best was retained without last, result or success receipt. First-epoch canonical gradients were not finalized on disk, so no pass is claimed. Complete task timings are unavailable. Estimation of total duration for the 150 Prompt 8 fits awaits pilot completion. No extrapolation from a single epoch or Prompt 8 launch occurred.
- The 130 new tests are included in 1661 v2 + 223 legacy = 1884 passes, 0 failures or skips and 8/29 existing warnings. Only 4 changes were permitted among 11264 earlier tracked files. All 246 existing artifacts, 16 fixed graphs, 20 schemas and original prefixes of three documents remained unchanged.
- See PROMPT7B3_REPORT.md and training_changes §58. Artifacts under prompt7b3_v1 include cpu, zero_classification, gpu_noise/history, a separate pilot plan and failure receipt. Final status cpu_policy_gpu_numeric_passed_pilot_memory_stopped. Local commit without automatic push.
- An explicit new attempt awaits the user’s resource choice among checking nonessential GPU usage, an independent allocator experiment or a device with more GPU memory. This phase already used separate sequential processes. No unilateral changes to WSL, the model or numerical rules and no automatic retries.


## 2026-10-26 Prompt 7b.4 — preregistration and clarification of resource statistics (Codex)

Starting HEAD=54f21b5. Following the template, pull --ff-only advanced to c97d737. Reviewed updated §4.1/7b.4. New artifacts reside under prompt7b4_v1. SHA digests for 538 earlier series 7 artifacts were sealed first. Previously successful numerical equivalence checks were not repeated. Original HGT, shared layer, model, trainer, DDG, graphs, tokens, labels, folds, initialization, optimizer and early stopping remain unchanged.

The user explicitly approved two adjustments. (1) Rename “out-of-process usage” to “estimated unattributed usage outside the PyTorch allocator,” retaining the original formula and raw before/after readings and adding near-simultaneous sampling. (2) Under the new policy, each invocation requires --only for a single task in its own process. Schedule all 8 jobs serially from outside. The old plan behaves as before. The actual historical resources record lacks total. An independent device query supplied 4096 MiB. Peak reserved and minimum free were measured at different times. CUDA/DGL/driver usage in this process and subsequent lazy library allocations can also contribute to the gap. The roughly 2 GiB cannot all be attributed to other programs.

P7b3 recorded used 464/free 3512 MiB before launch, providing no support for “2 GiB was already occupied before the first job.” This phase’s read-only query returned used 457/free 3519 MiB (total 4096, preserving the observed 120 MiB discrepancy). WSL listed no CUDA compute processes. Windows dedicated GPU memory counters and process names were saved separately without adding incompatible measures. No programs were terminated or modified.

New thresholds require baseline free>=3000 MiB and minimum runtime free>=100 MiB. Stop on failure without lowering thresholds. First verify the new integration, then run the complete R contract G3R probe from the same prior frozen initialization. Proceed to the other 7 only after verification. The new plan references existing prepared/initial files without regenerating random initializations. It adds provenance and resource policy bindings. Unless all 8 finish, do not issue a falsely precise time estimate for 150 fits or start Prompt 8.

The user specified that final experiments will use a server with sufficient GPU memory. The current 4 GiB RTX3050 limit applies only to local development verification and does not cap the final research model. Specific server hardware and environment remain unknown. Migration requires verification of the environment, input, initialization and configuration identities and actual resource records.


## 2026-10-26 Prompt 7b.4 — resource integration passed, probe again triggered the threshold (Codex)

Added preflight/resource_plan and 64 tests with minimal integration into run.py. The user approved the terminology for unattributed usage and a fresh process per task. Existing plan behavior was retained. The 8 actual initialization files were reused directly. Provenance comparisons differed only in runtime/git_head/resource_policy/resource_origin. Other settings and inputs matched. New plan SHA e0ff577cd73f7fa1da841cf2f1fdd1e890ebc2ede27ac047cf369ff2db5c8344.

The R contract G3R baseline of 4096/450/3526 MiB passed the 3000 threshold. After minimal CUDA/DGL initialization, readings were 4096/1742/2234, a change of 1292 with Torch reserved=0. Training allocated 1824.086/reserved 2048, with minfree 76<100. Execution stopped after epoch 1 without CUDA OOM. There were 60 samples and 0 errors. The original formula yielded a difference of 1972, or 680 after subtracting the initial context observation. Neither establishes attribution to other processes. Free memory after exit was 3503. There is no evidence for “approximately 2 GiB of external usage before launch.” The earlier table is valid only as arithmetic.

Guard time was 43.00 s, full subprocess time 119.56 s and completed epoch time 19.17 s. Partial best was retained without last, result or success receipt. Full new-relation gradients, reloading and final predictions remain unverified. Pilots completed 0/8, with 1 failure, 7 unstarted and no retries. Full-matrix verification explicitly rejected the run. The partial inventory only lists missing items. Passed numerical comparisons were not repeated. Prompt 8 and its 150 fits were not launched. No complete time estimate is available.

All 1725 v2 + 223 legacy = 1948 tests passed, with 0 failures or skips and 8/29 existing warnings. These counts include the 64 new tests. Among 11,271 existing tracked files only run.py and three documents changed. SHA digests for 538 prior artifacts and original text prefixes remained unchanged. HGT, shared layer, model, trainer, DDG, tokens, graphs, labels, folds and optimizer are unchanged. See PROMPT7B4_REPORT.md and training_changes §59. New artifacts under prompt7b4_v1 remain in WSL.

The user plans final experiments on a server with sufficient GPU memory. The current local 4 GiB limit should not force further model changes. The server requires separate verification of environment, paths, inputs and initialization identity. This phase stopped at the resource gate with status baseline_passed_pilot_memory_stopped. Local commit without automatic push.


## 2026-10-26 Prompt 7c — local_dev_v1 preregistration on the local machine (Codex)

Server details were requested when reviewing the migration version at 26ea4cc. During synchronization, documentation advanced to 3aac85f. The latest §4.9g explicitly switched to 8 local pilots and deferred migration to §4.9h. This stage follows the updated document. There is no separate 7c.4 heading. Test records for part 4 of this prompt are included. Direct WSL pull failed on DNS resolution. Fetch used the user’s existing Windows proxy, followed by verification via WSL git merge --ff-only. Current HEAD is 3aac85f. No server migration tools were implemented.

The user explicitly stated “Leave the server aside for now. The current experiment is local, using the previous configuration” and approved “I agree to complete the 8 local pilots under local_dev_v1 (recommended).” The new policy applies only to the new prompt7c_v1 plan. Baseline free>=3000 MiB remains required. Runtime free<100 only records memory_tight without stopping. OOM, nonfinite losses and other execution or identity errors still stop the run without automatic retry. local_policy_approval.json records the full approval text, scope, 8 jobs and direct source plan SHA for later reference by the plan. The prior 7b4 hard stop at 100 MiB and failure artifacts retain their historical status.

First complete minimal integration and regression testing for the resource policy, plan provenance chain and verification. Then clone the 8 actual prior initializations and run R contract G3R first. Only after full gradient, reload and prediction identity checks pass should the remaining 7 run serially in separate processes. Do not repeat numerical equivalence diagnostics or change HGT, shared layer, model, trainer, DDG, tokens, graphs, labels, folds, optimizer or early stopping.
Review corrected a conjecture in the documentation. Adding prior reserved memory to a context measurement taken at another time cannot prove GPU memory paging. Completion of the first epoch cannot rule out later OOM. possible_memory_spill flags a timing anomaly only. Checkpoint writes or system load can also cause it. Fix the median once the first 3 epochs are complete. From epoch 4 onward, check for durations >2 times that value without changing training or automatically interrupting execution.

SHA digests for 11,277 prior tracked files and 582 historical series 7 artifacts were recorded, and original byte prefixes of three documents were sealed. New artifacts go only to prompt7c_v1 in the existing WSL environment. Final formal experiments are expected on a server with sufficient GPU memory. This phase covers local development pilots only, keeping local and future server results separate. Once all 8 jobs finish, estimate only local times for 60/90/150 fits without automatically starting Prompt 8.


## 2026-10-26 Prompt 7c completed — local_dev_v1 and 8 pilots

Implemented by Codex (AI). User approval was registered before execution in this section. The approval JSON binds the new plan.
- Added experiment/local_dev.py, inheriting the existing resource observer and changing only the runtime low-memory response to a warning. It reads the frozen trainer’s history.jsonl directly and requires valid seconds and consecutive epoch identities. The median of the first 3 epochs is fixed. From epoch 4, only durations strictly exceeding 2 times that median trigger possible_memory_spill. Fewer than 3 epochs explicitly provide insufficient baseline data.
- Modified experiment/preflight.py to register local_dev_v1 separately. Startup requires ≥3000 MiB free. The runtime 100 MiB field is a warning threshold in this version. The old DEFAULT policy and default behavior remain unchanged. The factory creates LocalResources only when the new policy is explicitly specified.
- Modified experiment/resource_plan.py to add the prompt7c-local-resource-plan-v1 provenance protocol. It verifies P7c→P7b4→P7b3 read-only at each level, binding the user approval JSON, earlier plan/seal and 8 job identities. Each earlier initial file is checked for SHA, tensor digest, optimizer_steps=0 and fit_seed. Changes are limited to 5 resource orchestration runtime files.
- Modified experiment/run.py to add --resource-policy local_dev_v1 and --approval-record. The observer receives policy/history. Results and receipts bind warning flags, with independent recalculation from original samples and history during verification. A failed job blocks subsequent processes from skipping it and continuing the batch. Only explicit --retry of that job following user confirmation can restart from the original untrained initialization.
- Modified experiment/precision_gpu.py so audit_pilot_result switches resource verification only when explicitly given the new policy. New canonical gradients, held-out support and bitwise checkpoint reload requirements remain unchanged. Default calls retain the historical 100 MiB threshold.
- Added tests/test_local_dev.py and extended test_resource_plan.py and test_preflight_integration.py. Coverage includes continuation under low GPU memory versus stopping under the original policy, baseline checks, OOM preservation and batch termination, timing spikes, rejection of altered evidence, successful reuse and rejection of initialization or provenance mismatches.
- No changes were made to hgt_layer.py, model.py, experiment/trainer.py, experiment/resources.py, original sco_models, the DDG analyzer, graphs, labels, tokens, folds or numerical training rules.

All 8/8 runs passed with 0 failures or retries for G0/G3R across four tasks at fold0 with seed1. Checks passed for all new canonical gradients, held-out support, env_source exclusion, prediction/label identity and best/last reloads. Original 50-epoch limit, early stopping, learning rates and initializations were retained. The dfg-v2-nested-v1 protocol uses full fixed-graph forward propagation and must remain distinct from historical paper_kfold results. Plan SHA 363814c88c3dd9e22aa61a9bf6e2f5ee5f59b7dfc7262d6685e671e287aa94e5.

| Task/profile | Best/last epoch | Free at startup | Peak allocated/reserved | Minimum free | Process seconds |
| --- | --- | --- | --- | --- | --- |
| Reentrancy (contract)/G0 | 8/15 | 3725 | 1229.7/1484 | 707 | 448.75 |
| Reentrancy (contract)/G3R | 8/15 | 3538 | 1893.5/2148 | 81 | 415.64 |
| Reentrancy (node)/G0 | 17/24 | 3712 | 807.8/1002 | 1189 | 382.70 |
| Reentrancy (node)/G3R | 18/25 | 3709 | 1258.0/1494 | 662 | 455.54 |
| Access control (contract)/G0 | 9/16 | 3645 | 919.6/1118 | 976 | 316.81 |
| Access control (contract)/G3R | 9/16 | 3607 | 1401.1/1610 | 478 | 344.87 |
| Access control (node)/G0 | 13/20 | 3611 | 561.4/640 | 1447 | 210.46 |
| Access control (node)/G3R | 16/23 | 3601 | 850.4/946 | 1049 | 288.45 |

GPU memory is in MiB and epochs start at 1. Only R contract G3R triggered memory_tight, at minimum free 81. All possible_memory_spill=false. No OOM, nonfinite values or sampling errors occurred. This does not prove absence of paging. After a background session interruption, all 8 jobs were confirmed complete without reruns.

Targeted checks recorded 184 passes/4 warnings. Full results were 1792 v2/8 warnings + 223 legacy/29 warnings = 2015 passes, 0 failures or skips, including 67 new tests. See PROMPT7C_REPORT and training_changes §60 for commands. Test argv, logs and JUnit records reside in the new batch.
Verified 11,277 original files and 582 previous artifacts. Three documents received append-only updates. Added PROMPT7C_REPORT.md. Runtime artifacts under prompt7c_v1 remain in WSL on drive E. No historical cleanup occurred.

Prompt 8 timing estimates only. The 150 fits would take approximately 14.79 h, with 60 in Stage A taking approximately 5.83 h and 90 in B approximately 8.95 h. G1R/G2R/G3 estimates use linear interpolation by canonical relation count. Counts for 20 schemas matched the store. Actual early stopping and workload in other folds may differ substantially. These 8 runs do not support comparative F1 conclusions. Prompt 8 was not executed.
The user intends to migrate final experiments to a server with sufficient VRAM. Local limitations apply to current development only. This phase runs locally first. Actual server conditions still require verification. Stop after completion and await user confirmation. Commit locally under shared rules without automatic push.


## 2026-10-26 Prompt 8 preregistration (Codex)

Synchronized to 4f537d9 and reviewed shared §4.1 and the latest Prompt 8 first. The user approved retaining the earlier 8-job approval and creating separate provenance authorization for the 150-job batch. The user also approved descriptive reporting only for 5-fold contracts, node zsplit, raw p-values in Stage A and deferral of Holm adjustment until B. Current authorization covers plan preparation only. Under the template, Stage A requires confirmation once the plan, disk requirements and duration are available for review. Stage B still requires separate confirmation after the interim report.

All existing 16 graphs, 20 schemas and 8 pilots passed verification. Pilot F1 was not consulted for design choices. The new batch is prompt8_v1. report_spec freezes 6 disputed files with category and source SHA. The 1/2-hop analysis follows actual model message direction and requires paths containing the specified added relation. Human review follows the existing sheets. Statistical details are sealed with the plan. The 150 fits exclude pilot reuse. Scheduling estimates of about 5.8 h for 60 Stage A jobs and 9.0 h for 90 Stage B jobs use single-fold interpolation.

The local RTX3050 4 GiB configuration applies to current development only. The user plans to repeat the complete final batch on a server with sufficient GPU memory without mixing local results. The server environment remains unverified.


## 2026-10-26 Prompt 8 — 150-job plan sealed and pretraining checks complete (Codex)

Added batch_plan, batch, stats, reporting and four test groups with minimal integration into run.py and commands appended to the README. The original DDG, HGT/shared layer, model/trainer, tokenizer, input graphs, labels, tokens, folds, learning rates, optimizer, early stopping and initialization algorithm remain unchanged. Approval scope and statistical interpretation follow the two user decisions in the previous section. Primary endpoints and selection rules remain unchanged.

Plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de and seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8. New batch prompt8_v1/batch1 completed 150 fresh initializations in 30 families of 5 profiles. Independent read-only verification passed 150/150 for optimizer_steps=0, task/fold/profile/fit_seed, file/tensor SHA and elementwise equality of semantically shared G0 parameters. Formal fits=0/150, A=0/60 and B=0/90. Preparation took 2172.81 seconds and initialization verification 20.82 seconds. New relations retain the approved profile-specific Xavier range without a claim of identical values across profiles for all added relations.

Retained shared_projection/mean/inside_token/seed1, hidden 128, 2 layers and 8 heads. Contract LR 0.0005→maximum 0.01, node LR 0.0002→maximum 0.005, 50 epochs, patience 7 and delta 0.001 remain. The dfg-v2-nested-v1 protocol uses inner_train supervision, inner_val selection of best and early stopping, followed by outer_test. Full fixed-graph forward propagation precludes fully inductive testing or direct comparison with historical paper_kfold F1. The relation support CSV is ready. Actual gradients, reload checks and F1 await formal training.

Estimated space was 23.42 GiB for checkpoints + 2.93 GiB for initializations = 26.35 GiB, requiring 52.70 GiB. At preparation, WSL internal free space was 825.96 GiB and Windows drive E had 248.15 GiB available, both sufficient. WSL resides at E:/Smartcontract/Ubuntu-22.04. Actual initializations totaled 2.73 GiB. No large artifacts were written to C and no prior files were removed. Estimates of 5.83 h for A and 8.95 h for B are for scheduling based on earlier pilots only. The new 150 fits do not reuse the 8 pilots or consult their F1 for selection.

Final tests comprised 175 targeted checks (included in the full suite) and 1967 v2 + 223 legacy = 2190 passes, 0 failures or skips and 4/8/29 existing deprecation warnings. Logs, JUnit and argv reside in the new batch. Integration corrected interim result wrapping and full summarize dispatch and added actual call-chain regression coverage. Tests covered failed preflight, interruption records, explicit retry and direct entry point order. Of 11280 prior tracked files, only 5 permitted changes occurred. The 817 historical artifacts and three document prefixes were unchanged.

See PROMPT8_REPORT.md and training_changes §61 for the full report and file-level implementation. Stage A still requires confirmation under §4.10 part 1. Its interim report fixes G3R/G0 without selecting G*. Holm adjustment awaits Stage B. Stop after the interim report for confirmation of B. Unauthorized execution records must never be marked approved. No GPU training, extra seeds, diagnostic groups or other five categories were launched. Local commit without automatic push.

Follow EXTENDING for the five future categories. Register tasks → verify source anchors/tokens → generate sealed folds → cli build → run plan (G0 and G* selected from R/AC inner results). Do not repeat model selection on new categories. Only the generic interface is reserved at this point. The user plans to run the complete final batch on a server with sufficient GPU memory. The current 4 GiB limit concerns local development only. Server environment and input migration remain unverified, and local scores must stay separate.


## 2026-10-26 Prompt 8A — Stage A launch and execution record (Codex)

We read the revised §4.1/8A and pulled revision 6dd5d986bf6fa1fade1bc8b247a9fd3035712385. This entry documents launch and verification preparations only. Completion of all 60 jobs remains unconfirmed. Final results or reasons for interruption will be appended later. We made no production code changes. The earlier DDG/HGT/shared layer/tokenizer/trainer, fixed graphs, labels and folds, initializations and numerical training rules remain intact.

We retained the original prompt8_v1/batch1 plan with plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de and seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8. The user's original 8A instructions were written to stage_A_authorization.json using exclusive creation. The authorization covers only the 60 G0/G3R jobs in A, with B=false. We preserved the previous preparation authorization, plan and seal. No previous pilot scores were reused.

The preliminary CLI store verification passed. The initial specification expected batch verify to report 0/150. The existing CLI requires a complete stage, so we used the existing run.verify(require_complete=False) for read-only inventory, obtaining 0/150 at preflight. Final acceptance still strictly requires batch verify --stage A for all 60 jobs. Value-by-value checks passed for 150 saved initializations across 30 families, with optimizer_steps=0 and matching fit_seed, file SHA and tensor SHA. There was no reinitialization. See preflight_acceptance.json for evidence. The runtime matched exactly.

The existing 175 targeted tests passed and are included in v2. The full v2 suite yielded 1967 passes plus 223 legacy passes, totaling 2190 passed and 0 failures/errors/skips. The new prompt8a_v1 directory contains actual commands, logs and JUnit output. See training_changes §62. The new preflight.py, validate.py, execute_stage.py and progress_only.py helpers reside only in that run's artifact directory. They neither integrate with nor change the sealed computation code.

Stage A launched in the original plan order, running separate subprocesses serially. During execution we monitored only epochs, timing and resource fields, without viewing or aggregating F1. The interim report requires all 60 jobs to pass first. The frozen trainer writes logs as usual. We do not tail full logs containing F1. OOM, nonfinite values or verification errors stop the entire batch without automatic retry. Successful jobs are reused after verification, with no score-based fold selection. Runtime free memory below 100 MiB triggers only a memory_tight record. The startup requirement remains free memory ≥3000 MiB. Preflight GPU free memory was 3524 MiB. We recorded physical free space on drive E of 264104554496 bytes separately from WSL virtual free space of 883910905856 bytes. Artifacts remain in WSL hosted on drive E. Earlier data was retained.

The final steps are batch verify --stage A followed by batch interim --stage A. The batch receipt binds REPORT_INTERIM_A.md, CSV files and file SHA digests. Only G3R−G0 is compared, with best as primary and last as secondary. Node tasks report raw p-values, contract tasks use descriptive statistics, and Holm adjustment awaits B. Stop without computing G*. This entry makes no claim of completed training, full gradient/reload verification or demonstrated DDG gains.

**The user plans to rerun the entire final experiment on a server with sufficient GPU memory. The RTX 3050 with 4 GiB limits only the local machine.** The server has yet to be deployed or verified. Future reporting must keep local and server results separate. This phase covers neither server migration nor Stage B. Codex implemented, verified and documented the work, preserving the original contents of all three documents through append-only updates.


## 2026-10-27 Prompt 8A completed — 60 Stage A jobs and interim report (Codex)

The launch entry and historical text were preserved. Production Python was unchanged. We reused the frozen runtime for 6dd5d98. The prompt8_v1/batch1 plan SHA remained 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de and the seal remained 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8. We retained all 150 saved initializations without regeneration. All 60 Stage A jobs completed with 0 failures/retries, each on attempt_001. Stage B executions=0. Execute, independent verify and interim all exited with code 0. Only after all 60 passed did we view F1.

Primary results at best (Buggy-F1 percentages, equally weighted fold mean ± sample SD, differences in pp)

| Task | G0 Buggy-F1 | G3R Buggy-F1 | G3R−G0 (pp) | Improved/tied/declined folds |
| --- | --- | --- | --- | --- |
| Reentrancy contracts | 92.7326 ± 5.4566 | 94.1612 ± 6.3579 | +1.4286 | 1/4/0 |
| Reentrancy nodes | 96.4276 ± 6.5918 | 96.9344 ± 6.6127 | +0.5068 | 10/0/0 |
| Access control contracts | 94.6066 ± 1.6532 | 95.4075 ± 3.2189 | +0.8009 | 1/3/1 |
| Access control nodes | 96.1753 ± 6.2062 | 95.9716 ± 6.1255 | -0.2037 | 2/5/3 |

Secondary results at last

| Task | G0 Buggy-F1 | G3R Buggy-F1 | G3R−G0 (pp) | Improved/tied/declined folds |
| --- | --- | --- | --- | --- |
| Reentrancy contracts | 92.1620 ± 3.0510 | 95.7037 ± 4.7257 | +3.5417 | 3/1/1 |
| Reentrancy nodes | 97.0827 ± 6.6227 | 97.1568 ± 6.4290 | +0.0741 | 8/0/2 |
| Access control contracts | 86.6580 ± 6.9124 | 84.9255 ± 5.7693 | -1.7325 | 0/3/2 |
| Access control nodes | 93.9087 ± 5.7938 | 94.7086 ± 5.9949 | +0.7999 | 3/2/5 |

Under dfg-v2-nested-v1, inner_train supplied supervision, inner_val governed early stopping and best selection, and outer_test scoring followed training. Full fixed-graph forward passes preclude a fully inductive interpretation and direct comparison with earlier paper_kfold results. Scoring covers original HCG nodes and excludes env_source. For reentrancy nodes, best improved on all 10 folds with a mean gain of +0.506835 pp, bootstrap 95% interval [0.251500,0.841574] and raw p=0.001953125. Last gained only +0.074054 pp with p=0.322265625. Access control nodes yielded −0.203717 pp at best, p=0.6055766163. Gains for both contract tasks were concentrated in individual folds, providing no basis for a claim of consistent overall improvement. The interim report contains complete BF1/MF1/P/R, pooled OOF and sensitivity tables for all four tasks. Holm adjustment awaits B. G* was not computed.

Verification passed for all 60 jobs, covering bindings, checkpoints, prediction identities, env exclusion and training-time evidence of bitwise-consistent best/last reloads. Among canonical relations by task and fold, 1986 training-supported records had first-epoch message gradients >0. We retained 94 heldout-only records with zero gradients. Tests yielded 1967 v2 + 223 legacy = 2190 distinct passes, 0 failures/skips. The 175 targeted checks were already included in v2. See prompt8a_v1 for test and final command logs.

Resources and timing. Execute took 33548.08 seconds (9.32 h). Time within fits totaled 16202.67 seconds (4.50 h including validation, saving, reloading and export). Separate verify and interim calls took 208.23 and 432.69 seconds. Before each new job, two full checks of all earlier jobs incurred CPU/I/O orchestration costs. For 60 jobs this meant 3540 checks of existing results. A read-only timing audit of the first 31 jobs measured 4310.60 seconds in prelaunch intervals and 15966.28 seconds in subprocesses. These data do not isolate verification time for the whole batch. We retained the controller and distinguished these checks from log printing. Peak allocated/reserved memory reached 1893.47/2148 MiB, with a minimum of 18 MiB free. There were 5 memory_tight and 1 possible_memory_spill flags. The latter is a timing warning without proof of GPU memory paging. No OOM, numerical or acceptance failure occurred.

The report prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md has SHA 55933fa880ef9e4f26c6c1d502f4f959d469d0a8fc7aba734403d8a589443b51. The report_receipt and batch_records/interim_A.json bind report.json and 15 CSV files. See training_changes §62.7–62.10 and PROMPT8A_REPORT.md for details. Manual edge review tables with 512/111 entries remain blank. Complete semantic coverage, generalization and causal contributions remain unproven. No B, G*, additional seeds or remaining five classes were undertaken.

The user plans a full rerun of the final experiment on a server with sufficient GPU memory. The 4 GiB constraint is local, and the server environment awaits verification. Local and server results must remain separate. Work stopped after delivery of the Stage A interim report. The next stage requires separate authorization. Implementation, review and documentation by Codex.

## 2026-10-27 Prompt 8A — GitHub results archive (Codex)

Following user authorization to push, we archived 1721 additional Prompt 8/8A text results, predictions and validation records. See docs/github_archive_prompt8a_2026-10-27.json and the corresponding .md for scope and SHA digests. Under the ignore rules, 270 model/initialization .pt files remain local with SHA digests recorded. Original inputs must be supplied separately. There was no additional training, change to computation files or modification of historical seals. B remained unexecuted.


## 2026-10-27 Prompt 8B.0 — Executor performance revision and exact equivalence (Codex)

We read the revised §4.1/8B.0 and synchronized from dfg-v2 @ 2d826c2 using pull --ff-only. We added experiment/acceptance_cache.py, input_guard.py, amendment.py and proof_performance.py, modified batch/run/checkpoint and integrated arguments at two points in reporting. We added 5 test groups and adapted 4 earlier groups. SHA digests remained unchanged for 17 designated computation files. Allowlist checks protected all other prior runtime files. The original plan 07f1dbc9… and seal 55aebf92… remained intact.

The user approved and we recorded torch.equal checks against copies of DGL edge indices. After initial full verification, the cache seal is created exclusively and the parent process binds a trusted SHA. A new failed attempt prevents reuse of an earlier success. Historical PROMPTS serve only as provenance, while actual interim dependencies remain subject to verification. The guard applies three full boundary checks and fast checks on every save and reload. Targets are recorded lazily at their original call sites. Statistical content is unchanged. Full validation in select is separate from inner_val selection. Single-pass hashing applies only within the guard scope. The report specifies limitations concerning fast metadata checks and .data. Final SHA checks remain mandatory.

Real-data verification covered only AC nodes, fold0 seed1 G0/G3R, with 20/23 epochs, best indices 12/15 and last indices 19/22. Train/inner loss differences were 0 at each epoch. Best/last state digests and inner_val/outer_test predictions matched exactly. No additional legacy fit ran. The two new processes took 100.263/136.503 seconds versus 537.595/582.927 seconds previously. Differences in startup checks preclude a fixed speedup claim. New best saves averaged 0.443/0.549 seconds. Each run had 3 deep checks and 46 fast checks, with minimum free memory of 1202/864 MiB. No resource or numerical errors occurred. The separate cache check took 1.861 s for full verification and approximately 0.0022 s for a hit.

Final commands used `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` (2108 passed) and `scripts/DFG/tests tests/test_graph_utils.py` (223 passed), with 0 failures/errors/skips and 8/29 existing deprecation warnings. We retained records of development fixes to mocks and dependency scope and the failure logs. Tests covered 20 synthetic files/20 jobs, tampering, failures and final full verification. Stage A final verification passed 60/60 in 200.22 seconds. Formal results remained at 60, B=0.

New artifacts in prompt8b0_v1/ include equivalence_result, performance_summary, complete outputs for both proofs, stage_B_amendment.json/.seal.json, final Stage A verification and test evidence. Amendment SHA d2c255fb50636f91066cd2a7503715619f5bdb422af3c884727557d261631c8f, proof SHA a220362634e3a238e04017d4b42bd880265535544c2d14e4341704a0e6462b43, execution_authorized=false. We used the original 150-job plan without random reinitialization or overwriting previous artifacts.

The preliminary budget for 90 Stage B jobs is 3–6 hours plus 15–30 minutes for verification/reporting, with a conservative allowance of 6–8 hours. This engineering estimate uses only two AC node cases and cannot guarantee durations for other tasks. Pending separate authorization, we did not execute B, select G*, add seeds or cover the remaining five classes. Sampling remained at 0.5 seconds. See PROMPT8B0_REPORT.md for commands and files and training_changes §63 for implementation details and user choices. HANDOVER credits Codex as editor. The user plans final runs on a server with sufficient GPU memory. The local 4 GiB limit applies only here. The server awaits verification and the complete rerun will remain separate from local results. Local commit only, without automatic push.


## 2026-10-28 Prompt 8B — Authorization and launch preparation (Codex)

We read the revised §4.1/4.10c and synchronized to 220d258f284dacd52374ba95c7284f461005a23e without changing production code. The new stage_B_authorization.json, SHA 5437695492ebacfde65f111275cb4d5ad0e60e7a86c3f609fb8f7fbbd8558f41, binds the original 150-job plan/seal, amendment d2c255fb…, the interim report receipt and the user's original instructions for this phase. It permits only the 90 B jobs in frozen order. Preflight passed. Amendment and input identities matched, B had no attempts, the previous failure latch was clear, the GPU met the original startup threshold and drive E had approximately 219 GiB free. New artifacts are in prompt8b_v1. Full regression precedes serial training. Actual startup argv and logs are retained. F1 is neither viewed nor summarized during execution.

This entry does not establish completion of the 90 jobs. Results and final tests will follow. Closing checks include full Stage B/150 verification, G* selection using inner_val, complete summarization and consistency checks against A. No additional training starts automatically. Code, original graphs, labels, folds, initializations, hyperparameters and best checkpoint rules remain frozen during training. The user plans to run the entire final experiment on a server with sufficient GPU memory. The local 4 GiB constraint applies to development only. The server awaits verification. Results must remain separate. See training_changes §64 and the Codex attribution in HANDOVER.


## 2026-10-28 Prompt 8B — Verification completed for 90 Stage B jobs and the full 150-job matrix (Codex)

B=90/90 plus 60 Stage A jobs reused read-only gave 150 total, all on attempt_001, with 0 failures/0 retries. Batch verify B, run verify for 150 jobs, select and summarize all exited with code 0. SHA digests of 298 production runtime source files were unchanged. Original plan, seal, initializations, graphs, tokens, labels, folds, hyperparameters and training rules were retained. G*=G2R selected by inner_val (relative to G0, +0.831863 pp), outer_test_used=false. The additional seed threshold was met but execution authorization was false, so no further runs started.

Under dfg-v2-nested-v1, inner_train updates parameters, inner_val selects best and global G*, and outer_test is used solely for final scoring. Forward passes use the complete fixed task graph. Node scoring covers original HCG nodes and excludes env_source. This protocol differs from earlier paper_kfold CV validation and includes no new independent external test. G0 is the baseline trained on the downloaded author graph under the local frozen protocol. Its figures came from local training. They differ in provenance from the published table.

Best BF1 (percentages, equally weighted fold means ± sample SD)

| Task | G0 | G1R | G2R | G3R | G3 |
| --- | --- | --- | --- | --- | --- |
| Reentrancy contracts | 92.7326 ± 5.4566 | 94.8490 ± 6.3676 | 94.8490 ± 6.3676 | 94.1612 ± 6.3579 | 94.8490 ± 6.3676 |
| Reentrancy nodes | 96.4276 ± 6.5918 | 96.4492 ± 6.6020 | 96.9420 ± 6.6318 | 96.9344 ± 6.6127 | 96.8842 ± 6.6348 |
| Access control contracts | 94.6066 ± 1.6532 | 95.4037 ± 0.2268 | 95.4075 ± 3.2189 | 95.4075 ± 3.2189 | 95.4733 ± 0.3447 |
| Access control nodes | 96.1753 ± 6.2062 | 96.0510 ± 6.0462 | 95.6227 ± 5.9501 | 95.9716 ± 6.1255 | 95.9405 ± 6.0831 |

The preregistered primary comparison remains G3R−G0 for best BF1 (+1.4286/+0.5068/+0.8009/−0.2037 pp for the four tasks). G* selection leaves this endpoint intact. G2R improved node-level reentrancy in 10/10 folds but mean node-level access control declined. Reentrancy errors changed from 353 to 292 and AC errors from 207 to 243. Major errors in difficult AC files buggy_18/26 persisted. Last showed the opposite direction on some tasks. See PROMPT8B_REPORT.md and the formal report for separate tables. Last cannot replace best. Participation of added relations in message passing does not establish universal gains or isolate causal effects of semantics.

Final tests yielded 2108 v2 + 223 legacy = 2331 passes, 0 failures/skips and 8/29 existing deprecation warnings. All 150 checkpoint reloads matched. No parameters were created at scoring and no outer supervision entered optimization. There were 5923 fit×canonical records with training support and nonzero message gradients. Another 287 without training support were retained. The B controller took 16611.18 seconds, with 8743.10 seconds within fits. Peak allocated/reserved memory reached 1829.03/2026 MiB, minimum free memory was 53 MiB and 7 jobs flagged memory_tight. No OOM or failures occurred.

We completed reports/final/REPORT.md, JSON/15 CSV files, selection/seal, an independent audit confirming A remained unchanged and metric recomputation. The original G3R−G0 findings for A matched exactly. Holm adjustments, direction ablations and G* mechanism tables followed the specified rules. Manual tables for 512/111 records remain blank. Limitations include one seed and full fixed-graph forward passes. See training_changes §64.4–64.9 and PROMPT8B_REPORT.md. The user plans a full final batch on a server with sufficient GPU memory. The RTX 3050 with 4 GiB limits the local system only. The server has yet to be deployed or verified. Future results must remain separate. Local commit only, no push or automatic launch of batches 2/3.


### 2026-10-28 Prompt 8B — Git archive of results (Codex)

Following the results report at 22a57fc, we added the complete results text archive at the user's request to push. The 90 B fits and 60 existing A fits comprise 150 results. The archive includes G* selection, the final 15 tables, independent verification and test evidence. Previously untracked 8B.0 text was also included. We did not change production code, training or sealed artifacts. Lossless gzip copies of summary.json and stage_A_final_full_verification.json were verified by SHA after decompression. No .pt files were uploaded. See docs/github_archive_prompt8b_2026-10-28.{md,json} for the archive manifest and scope.


## 2026-10-28/29 Prompt 8C — Full diagnostic acceptance (Codex)


We added ten diagnostics8c modules, a README, 8 test groups and PROMPT8C_REPORT.md. The production DDG/HGT/tokenizer/trainer, frozen graphs, labels, folds, 150 results, plan/seal and selection were unchanged. Three approved decisions applied. We separated 100 node results under orig/C1/C2 from 50 contract results under orig, used Wilson intervals only for P/R and retained G0 nodes in G0P while limiting the denominator proof to individual layers.

Verification and independent rescoring passed for all 150 results. All 80 CSV files matched pinned Git objects. We verified 128 source files and 19746 node identities. Suspected missing positives for R buggy18 totaled 214 and for AC buggy18/26 totaled 93/42. High line numbers persist in attached author annotations. We cannot infer that the authors stopped at overlapping CSV records. Of 424 comparisons with the reference script, 422 agreed. Both buggy35 discrepancies were explained by the comment regex count. C1/C2 are diagnostic hypotheses only. Ground truth remains unchanged.

Key finding. Under C1, a nonlearned name rule already attained approximately 99% BF1. All 100/100 best-checkpoint forward passes with identifier substitutions completed. An additional 1 unchanged-name verification pass matched the archive bitwise. Training runs=0. For R, G0 BF1 changed from 96.43 to 35.61 and G3R from 96.93 to 38.49. For AC, G0 changed from 96.18 to 10.70 and G3R from 95.97 to 10.53, predominantly through additional false negatives. Test-time substitution introduces distribution shift, limiting causal interpretation and claims about deployment performance. All non-SolidiFI classes and probabilities remained unchanged. The 80 original metrics from D matched B exactly.

Both classes contain exact duplicates buggy22/36 spanning folds. There were 38 near-duplicate pairs and 22 connected clusters. Actual graphs lack separate modifier invocation nodes. An absent node cannot be classified as isolated, and a structural two-hop path cannot establish guard execution. G0P has a 20-fit plan, seal, authorization template and CPU denominator proof, with execution_authorized=false. No training occurred and G0P was not integrated into the training CLI. Current folds remain fixed. Grouped folds for future use remain a proposal.

Final results yielded 2455 tests passed (2232 v2 + 223 legacy, 0 failures/skips) with 8/29 existing deprecation warnings. SHA checks matched for 3480 protected references and 298 historical computation files. Time within 100 workers totaled 2324.03 s. Peak allocated/reserved memory reached 572.07/588 MiB, with 0 formal failures/retries. See training_changes §65 for development fixes to diagnostic interfaces and verification records. Artifacts are in scripts/DFG/experiments/artifacts/dfg_v2/prompt8c_v1/.

The user plans a complete final batch on a server with sufficient GPU memory. The RTX 3050 with 4 GiB limits local work only. The server awaits deployment and measurement, and results must remain separate. Manual dependency review of 512/111 entries remains incomplete. Local commit only, no push. We stopped at authorization for E without automatically adding seeds, the remaining five classes or new relations.


## 2026-10-29 Prompt 8D completed (Codex)

We added auxiliary diagnostics8d/benchmark_v2 modules, 7 test groups, two READMEs and a report. The original DDG/HGT/tokenizer/trainer, graphs, labels, prior folds, 150 results and 8C remained unchanged. With user approval, we completed 100 each of B full, B matched markers and C matched ordinary names, totaling 300 best-checkpoint diagnostic inference runs. An additional 1 GPU identity check matched bitwise. The table reports equally weighted fold means for orig node BF1 without retraining.

|Task|Profile|Original features|8C idN|B full length-matched|B matched markers|C matched ordinary names|
|---|---|---:|---:|---:|---:|---:|
|Reentrancy nodes|G0|96.4276|35.6136|60.1317|95.3652|96.3192|
|Reentrancy nodes|G3R|96.9344|38.4866|67.7559|95.8106|96.9344|
|Access control nodes|G0|96.1753|10.7029|90.1299|95.9495|96.1753|
|Access control nodes|G3R|95.9716|10.5259|93.3903|95.7184|95.9526|

**These results warrant revising the initial interpretation of 8C.** Renaming while preserving length and position resulted in markedly higher scores than the original idN intervention. Reentrancy G0/G3R increased from 35.61/38.49 to 60.13/67.76, respectively, and access control increased from 10.70/10.53 to 90.13/93.39. Removing injection-name cues cannot account for the entire sharp decline under idN. Replacement token values also differed between interventions, so the causal effect of positional shifts was not isolated.

**Reentrancy performance still declined substantially with all other token positions held fixed.** Relative to unmodified BF1, B_full reduced reentrancy G0/G3R by 36.30/29.18 percentage points and access control by 6.05/2.58 points. These results establish that the frozen model is sensitive to identifier values. They do not establish exclusive reliance on names or an absence of semantic learning.

|Task/profile|B_full BF1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|Reentrancy G0|60.1317|67.6627|92.9512|45.7557|
|Reentrancy G3R|67.7559|72.8595|94.4532|53.9605|
|Access control G0|90.1299|92.2052|94.8041|87.8965|
|Access control G3R|93.3903|94.8194|95.1568|92.9752|

In this small subset, renaming matched markers had more impact than renaming matched ordinary names. For reentrancy, G0 scored 95.3652 versus 96.3192 and G3R scored 95.8106 versus 96.9344. For access control, G0 scored 95.9495 versus 96.1753 and G3R scored 95.7184 versus 95.9526. Matched markers accounted for only R 100/2585 (3.87%) and AC 146/2222 (6.57%) of marked names. C also modified more nodes and lexical occurrences. These results cannot establish robustness to all ordinary names or a causal comparison at equal exposure.

For pooled errors under orig labels, for reentrancy G0/G3R, B_full corrected 123/111 existing errors and introduced 3538/3032 errors, respectively. The corresponding AC counts were 0/3 corrected and 316/149 introduced. Under C_matched, reentrancy G3R and AC G0 retained identical F1 scores and classifications, yet positive-class probabilities changed for 6047 and 2453 nodes, respectively. Unchanged scores imply neither unused inputs nor unchanged latent representations or probabilities.

G3R outperformed G0 under B_full, consistent with greater robustness under this fixed intervention. This was not an external test after retraining. The result cannot establish a causal gain exclusively attributable to DDG semantics or justify reselection of G*.

**Blocker before formal training. Replacing only injected names with idN leaves an identifiable marker.** The original text contained 0 idN identifiers. After renaming, the nonlearned idN rule on SolidiFI C2 yielded AC 99.983625 and R 99.977786 BF1. We recorded the evidence without silently changing the design or the F seal. Consult the user first on alternatives such as treating ordinary and injected names consistently. C1/C2 are themselves diagnostic hypotheses only.


A verified membership for 19746 nodes. D did not establish that the disputed list was copied from buggy24. E showed that simple keywords remained highly predictive after renaming. Matching controls name counts and lengths only, leaving replacement counts and node exposure unmatched. Time within 300 workers totaled 6563.23 seconds (109.39 minutes including loading, validation and forward passes). Subprocess wall times totaled 7577.46 seconds. Peak allocated/reserved memory reached 572.06/588.00 MiB. There were 0 failures, 0 retries and 0 formal training runs.

Final checks yielded 2643 passes (2420 v2 + 223 legacy), 0 failures/errors/skips and 8/29 existing deprecation warnings. SHA checks matched for 4071 historical references and 298 computation files. The three documents retained their original contents as prefixes. We prepared the F plan for 170 jobs, 30 grouped nested folds, verification of 51490 feature rows and an identity-view demonstration. execution_authorized=false. Each branch ran 1 CPU epoch for 2 verification optimizer updates in total. Formal fits=0. We retained the initial scheduler address comparison failure. Numerical rechecking required no retraining. See PROMPT8D_REPORT.md, training_changes §66 and the README for results, decisions and commands.
The user plans a full final batch on a server with sufficient GPU memory. The RTX 3050 with 4 GiB limits only the local system. The server awaits deployment and testing. Keep results separate. Work stopped at F without executing the 170 fits, adding seeds or expanding to the remaining five classes. Manual dependency verification of 512/111 records remains incomplete. Local commit only, no push.


Actual test commands in the existing mando environment (PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2, existing TREE_SITTER_LIB_DIR):

    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py


### 2026-10-29 Prompt 8D — GitHub results archive (Codex)

At the user's request to push, following code/report commit 5f31a66 we archived 1176 Prompt 8D text results and evidence files (approximately 431.50 MiB), covering 300 inference runs, summaries, audits, tests, a candidate grouped plan and idN naming risks. The manifest is docs/github_archive_prompt8d_2026-10-29.json, with scope documented in the corresponding .md. All original bytes were preserved. The 4 CPU verification checkpoints and 14 feature NPZ files remained local. We left earlier seals, graphs and labels unchanged and did not rerun the model. Three documents received append-only updates. WSL Git connected directly to GitHub successfully. We used a normal push to dfg-v2, with completion verified by matching local and remote SHA digests. The 170 F jobs remain unauthorized pending discussion of alternative naming strategies. The plan for final experiments on a server with sufficient GPU memory stands. Local constraints and server results remain separate.


## 2026-10-29 Prompt 8E — N-real implementation and fact verification complete, naming criterion failed (Codex)

We read the latest shared context and 8E, added 5 benchmark_v2 modules and 2 test groups to the existing implementation, and supplied a separate README and report. Updates to 3 records were append-only. The user approved in-memory code copies solely for verification, reusing the original analyzer and retaining original nodes, edges, labels and features. Neither the design nor thresholds were replaced.

Across 80/80 files, 4807 marked names received frequency-weighted substitutions within the same role, fixed by source SHA. The 7 name pools contained 414/34/95/231/372/141/112 names. All 872 replacement spellings had evidence of ordinary-name provenance (100%). The 128 originals and 80 renamed files were free of grammar errors. In 160 task×file combinations, L1/L2/L3 facts, evidence and endpoints agreed with the archive.

|N-real SolidiFI P2|BF1 (%)|Difference from all-positive baseline (pp)|Outcome|
|---|---:|---:|---|
|Reentrancy/orig|64.7050|−10.3122|Passed|
|Reentrancy/C1|67.8373|−8.6960|Passed|
|Access control/orig|67.7445|+9.4670|Failed|
|Access control/C1|69.4994|+9.3613|Failed|

P3 failed with an overall AUC of 0.643159, above 0.60. The original-name/idN values were 0.999430/0.998474. This was a naming probe, without new GNN training results. P2 used only inner-train and P3 separated files and frozen duplicate groups. Independent recomputation matched all 12 P2 aggregate tables, 120 fold tables and 3 AUC results. The keyword baseline agreed with 8D. AC node results remain descriptive.

Status blocked_by_preregistered_leakage_gate. We retained the failed mapping without tuning and retesting. The acceptance_decision/seal and authorization template set to false were saved. No new token NPZ, view assembly identity checks, executable plan/seal for 170 jobs or N-anon work proceeded. Formal HGT training runs=0. P3 involved 15 CPU diagnostic LR fits. A new separate record marks the old 8D/F as superseded while preserving earlier files.

Distinct tests passed totaled 2678 = 2447 full v2 + 8 additional acceptance + 223 legacy, with 0 failures/skips and 8/29 existing deprecation warnings. SHA checks agreed for 337 prior bound references and the 8B.0 run’s 298 actual runtime files. See PROMPT8E_REPORT.md, benchmark_v2/PROMPT8E_README.md and training_changes §67. The user plans final experiments on a server with sufficient GPU memory. The local 4 GiB limit applies to development only. The server awaits verification. Local commit only, no push.


### 2026-10-29 Prompt 8E — GitHub results archive (modified by Codex)

At the user's request to push, following code/report commit 96aa7420 we archived all 64 Prompt 8E JSON/log results (97.11 MiB), including name mappings, 160 semantic checks, probes, the acceptance decision and test evidence. See docs/github_archive_prompt8e_2026-10-29.{json,md} for the manifest and documentation. Original results and seal bytes remained unchanged. Development failures, corrections and historical pre-push receipts were retained. The naming criterion remains unmet. Formal HGT training runs=0. No new plan starts automatically. We pushed normally to origin/dfg-v2 using WSL Git and verified local/remote SHA agreement. The final server experiment plan is unchanged.


## 2026-10-29 Prompt 8F — Corpus-wide binding and projection checks completed, stopping decision sealed (Codex)

Following the latest §4.1/§4.10g, we reviewed the documentation and started from dfg-v2@a204ba16. A pull --ff-only confirmed that the branch was current. We added benchmark_v2/{anon_binding,anon_parity,prepare_anon}.py, tests/test_prompt8f_{anon_binding,anon_parity}.py, benchmark_v2/PROMPT8F_README.md and PROMPT8F_REPORT.md. We appended to three records and left the frozen algorithms, model and training code unchanged.

The user approved sharing the anonymized contract name with legacy constructors (51 instances) and blocking the full plan in the presence of 159 fallbacks. Complete the evidence first. Do not fill N-anon gaps with original names, delete samples or substitute partial-corpus probes for full verification. The policy/manifest records a fixed preservation list, source-SHA-based random permutation, a shared v prefix for names in the same role, byte-level binding of declarations and scopes, and whole-file fallback without residual edits.

|Scope|Source identities|Successful bindings|Binding fallbacks|Final dependence/projection passes|Projection blocks|
|---|---:|---:|---:|---:|---:|
|Reentrancy|142|56|86|47|9|
|Access control|114|41|73|40|1|
|Total|256|97|159|87|10|

The 97 successfully bound files contained 4025 declaration-level anonymization mappings (unique within files) and 9594 byte-level substitutions. Original and renamed files passed grammar and AST topology checks and retained keyword substring counts. Across 384 references for four tasks, 132 passed, 233 fell back at binding and 19 were blocked at projection. For successful cases, archived, original and renamed L1/L2/L3 counts, normalized evidence and edge endpoints matched. Original HCG fingerprints remained unchanged. Across 10 distinct files, 36 synthetic nodes lacked a unique source. Identical text belonged to different declarations. No location was inferred from line numbers.

Checker correction during development. The generic inverse substitution from 8E would incorrectly restore the fixed analysis_path=v2. The new logic restores only L1 symbol/definition names and explicit declaration name fields for L2/L3. We retained semantic_parity/semantic_verified from the first two rounds and their exact source snapshots. The final record is semantic_final. We made no changes to the frozen analyzer or the endpoint/fact equality requirements.

All 35 new targeted tests passed. The full v2 suite had 2490 passes (8 warnings) and legacy regression had 223 passes (29 warnings), totaling 2713 distinct tests with 0 failures/errors/skips. The first full run encountered setup errors because the --basetemp parent directory was absent. We created it and repeated the full run, retaining the initial log. See README and *.command.json for actual commands. Key commands follow.

    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/_test_tmp/v2_final scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/_test_tmp/legacy_final scripts/DFG/tests tests/test_graph_utils.py

We used mando with the original TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1 and OMP/MKL=2. The temporary tree requires a parent directory before execution. We removed the temporary tree after testing. Use a new output path for reruns.

Stopping status blocked_by_binding_or_semantic_gate. The flags ready_for_probes/ready_for_training/execution_authorized were all false. Work did not proceed to P2/P3 or role-specific AUC, the keyword baseline, new token NPZ files, model assembly or a new executable 170-fit plan. Formal HGT training runs=0, diagnostic classifier fits=0 and compilation checks=0. The earlier 170 jobs, grouped folds, labels and 8.2791-hour local estimate are historical references only. They establish no new plan or measurement.

SHA digests matched for 683 initially tracked source/documentation files before appending. All 64 earlier 8E archive files remained unchanged. We removed only dedicated test files, links and redundant development summaries from this phase totaling 214989868 bytes (205.03 MiB). Formal evidence, important logs and existing artifacts were retained. cleanup.json defines the scope. Other user files remained intact. See training_changes §68.

HANDOVER records the plan to use a server with sufficient GPU memory for final experiments. The current 4 GiB limit applies only to local development. The server awaits verification. Binding and projection correctness blocked this phase independently of resources. Local commit only, no automatic push. Discuss reliable joint binding of overriding declarations and provenance evidence for synthetic nodes before further work. Do not automatically launch 170 training jobs or change labels.


### 2026-10-29 Prompt 8F — GitHub code and results archive (modified by Codex)

At the user's request to “push to GitHub,” following code/report commit 9ab9080a we archived 322 Prompt 8F JSON files, logs and implementation snapshots (18097340 bytes, approximately 17.26 MiB). They include full naming, projection and dependence checks, development failures and corrections, tests, cleanup, final stopping decision and local commit receipt. The manifest and scope appear in docs/github_archive_prompt8f_2026-10-29.{json,md}. Original results and seals were retained byte for byte. The archive excludes untracked data from other phases. There were no new weights or NPZ files. Historical pushed=false records reflect the absence of a push at that time and remain unchanged.

UTF-8/JSON checks, common credential-pattern scans, source/final implementation SHA verification and checks of previous 8E files passed. Compare the staging scope and each blob with the manifest. The implementation phase passed 2713 tests, which we did not repeat here. Status remains blocked_by_binding_or_semantic_gate (87 passes, 159 binding fallbacks, 10 projection blocks). We neither launched the 170 fits nor lifted the prerequisite. We appended to three documents, pushed normally to origin/dfg-v2 and verified that the local SHA matched the live remote SHA. The final experiment plan for a server with sufficient GPU memory is unchanged.


## 2026-10-29/30 Prompt 8G — Full N-anon-s verification passed, features and preparatory plan for 170 jobs sealed (Codex)

Following the latest shared context and 8G, we started from dfg-v2@62b73866. We added benchmark_v2/{spelling_names,spelling_parity,prepare_spelling,spelling_probes,spelling_features,spelling_plan}.py, six test_prompt8g_* groups with 83 tests, PROMPT8G_REPORT.md and benchmark_v2/PROMPT8G_README.md. We appended to HANDOVER and training_changes §69 without modifying the previous analyzer, model, tokenizer, trainer or data.

This phase explicitly revised the specification to use a within-file bijection based on AST identifier spellings, a fixed preservation list, randomized numbering based on source SHA and a v prefix across all roles. We make no declaration-binding claim. Across all 256 source identities, 17159 mappings produced 66213 substitutions and 0 fallbacks. All 384 task×file semantic evidence and projection checks passed. All 36/36 previous synthetic ambiguities were resolved. Candidate AST identities and the original HCG remained unchanged.

|P2 SolidiFI|BF1 (%)|Difference from all-positive baseline (pp)|
|---|---:|---:|
|Reentrancyorig|22.6488|−52.3684|
|ReentrancyC1|27.4663|−49.0670|
|AC orig|23.3663|−34.9112|
|AC C1|24.2863|−35.8518|

All four passed the original ≤5 pp criterion. P3 overall AUC was 0.52610144≤.60. Role-specific results were retained, with single-class roles marked undefined. P2/3 evaluate naming cues. They provide no new HGT results. There were 5 CPU LR diagnostics and 0 formal HGT fits. Keyword predictions matched the original text node by node. AC SolidiFI orig/C1 BF1 remained 95.6238/97.8431%. We do not claim that all shortcuts were eliminated.

Across four tasks, re-encoding 51490 original node token rows reproduced them bitwise. Anonymization actually changed 48527 rows across 8 NPZ files. env_source remained unchanged. All 20 final profile assemblies and 28 CPU evaluations passed. The four G0 identity views yielded bitwise-identical logits, and step-zero initialization state digests matched before and after verification. The original model_proof session ended before generating an aggregate receipt. We retained records for 3 completed tasks, 15 profiles and 21 documented forward passes. The new model_proof_attempt2 repeated the complete procedure. Rechecking the three earlier task records confirmed agreement. The count of 28 refers to the final run alone.

We sealed the new plan/plan.json, seal, verification, acceptance and authorization_template. The plan inherits the original 8D grouped-nested folds, configuration, initialization, label options, statistical/selection rules and 170 jobs, with execution_authorized=false. Plan SHA be66792cbd43978588761393f354f1df89f1a181104bbee5d567252aae57536a. The old CLI has no automatic support for the new features, label masks, grouped folds or G0P. Once the user selects labels, seeds and execution location, create execution bindings and new initializations, then verify before training. This phase produced neither the 170 training runs nor new HGT F1 results.

The final v2 suite had 2573 passes (9 warnings) and the legacy suite 223 passes (29 warnings), totaling 2796 distinct tests with 0 failures/errors/skips. The 83 new tests are already included. See *.command.json for commands. Main commands follow.

    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/_test_tmp/v2_final
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/_test_tmp/legacy_final

We used mando with the original TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1 and OMP/MKL=2. The temporary parent directory must exist first. After execution we cleaned up 337.71 MiB without removing other files or formal artifacts. SHA digests matched for 690 existing Python files and 4 documents before appending. All 322 previous 8F archive files were unchanged. Independent final_review checks passed and three documents retained their original prefixes.

Limitations. The chosen grammar types exclude 39 enum_value and 75 yul_identifier instances. In 100 instances, an ordinary identifier shared the same spelling. There are no guarantees for strings, comments, external ABI or full language semantics. Verification establishes only that current L1–L3 outputs were unchanged. The strong keyword baseline and pending manual reviews of 512/111 records remain concerns. Interpretation of access control nodes remains descriptive.

The historical local budget of 8.2791 hours excludes orchestration. It provides no measurement for the new view. The user plans a complete final batch on a server with sufficient GPU memory. The local 4 GiB limit applies only to development. The server awaits measurements and results must remain separate. Work stopped at authorization, with a local commit and no automatic push. See training_changes §69, PROMPT8G_REPORT and README for procedures, decisions and recovery evidence.


### 2026-10-30 Prompt 8G — GitHub code and results archive (modified by Codex)

At the user's request to “push to GitHub,” following implementation commit 68e6ce12 we archived 349 Prompt 8G text artifacts totaling 118831490 bytes (approximately 113.33 MiB). These include full naming, semantic, probe and feature manifests, completed and interrupted validation records, the 170-job plan with authorization set to false, tests, cleanup and independent verification. Original files and seals remained byte-identical. As before, 8 NPZ files (approximately 2.84 MiB) remain local. See docs/github_archive_prompt8g_2026-10-30.json for paths and SHA digests and the corresponding .md for scope.

Before archiving, we rechecked all sources, plan and semantic prerequisites, code SHA digests, 322 previous 8F files, UTF-8/JSON and common credential patterns. We compared each staged blob with the manifest. We did not repeat the 2796 tests or rerun models. Formal HGT fits remain at 0. The 170-job plan remains unauthorized. Archiving did not start training. Historical pushed=false receipts retain their original temporal meaning.

Direct WSL access failed during DNS resolution. A normal connection succeeded using Windows Git, the existing Windows proxy and WSL gh credential helper. Remote 62b73866 was an ancestor of local HEAD. We made no persistent configuration changes, encountered no branch protection rejection and did not force-push. The sole target was origin/dfg-v2. Completion was verified by matching the live remote SHA to local HEAD. The final experiment plan for a server with sufficient GPU memory stands.


## 2026-10-30 Prompt 8H execution integrated and gates passed, formal batch in preparation (Codex)

Source commit 39801a87. The user authorized L-audit, seed1 and local execution under local_dev_v1 for this round. The separate prompt8h_v1/authorization.json binds the 8G plan SHA be66792cbd43978588761393f354f1df89f1a181104bbee5d567252aae57536a and seal. The historical 8G authorization value remains false.

Added benchmark_v2/{protocol,audit_supervision,runtime_model,support,checkpoint,input_guard,trainer,archive,acceptance_worker,acceptance,real_acceptance,execution,reporting}.py. The numerical loop uses an adapted copy of the legacy fit routine with its source SHA documented. Original files remain unchanged. Dispatch explicitly distinguishes the new and legacy protocols. spelling_features.assemble loads new graph features by identity and SHA. Labels are supplied in a separate tensor, preserving the originals. G0P adds only empty canonical edge types and adds no env_source nodes. Shared parameters are aligned by their original semantics. Each new relation uses its own Xavier bounds. Formal fitting restores the corresponding fit seed.

The user agreed to read-only archive verification in place of the legacy full-directory runtime manifest check that rejected added files. All 150 historical results passed verification. Historical seals and legacy execution permissions remain unchanged. On CPU with the original inputs, both paths yielded bitwise-identical losses, parameters and optimizer states over 2 epochs each. A complete GPU reproduction of the historical reentrancy node run for fold0 G0 matched the best epoch and all best/last classifications. With actual masks, direct logit gradients at masked positions were 0 in all three partitions. Flipping masked labels left the loss, selection and metrics unchanged. These nodes may still participate in message passing. In a one-epoch G0P CPU smoke test, gradients for empty relations were 0 and parameters for those relations remained unchanged. The numerical demonstration concerns only the denominator of a single-layer mean with identical inputs. It establishes no constant ratio between final logits.

All 29 targeted tests passed. Full regression testing and preparation of formal initial states are underway. This interim entry does not establish completion of 170 fits. The full matrix can start only after acceptance of both formal pilots. Successful pilots will be reused. Any failure will be preserved and execution will stop without automatic retries. HANDOVER records plans for future experiments on a server with sufficient GPU memory. The user explicitly authorized local execution for this batch.


### 2026-10-30 Prompt 8H additional notes on initialization (Codex)

The user approved reuse of untrained model structures after proof of bitwise identity. initial_preparation.py serves only for CPU preparation. Each fold constructs a fresh G0. Augmented profiles reuse the structure while the original semantic initializer overwrites every parameter. Formal training uses fresh structures. Verification compares every tensor against the zero-step states newly constructed for each fold in the first round. Upon success, prepared_attempt3 will hold the sealed states, preserving prepared/ and prepared_attempt2/. The reasons for both preparation stops and partial outputs remain available. Formal fit count remains 0.

The new worker now uses the same .training.lock as the legacy worker. The added regression test passed. Synthetic structure reuse tests cover node/contract tasks across four profiles, different fold seeds and reinitialization after deliberate corruption of all parameters. Models with gradients or optimizer steps are rejected. All 41 targeted tests passed (11 new). Bitwise verification on real graphs is underway. The 8 failures in the first test run arose because the fixture violated a shared HCG invariant. We switched to an existing fixture from the same family and retained the key assertions. The previous full suite passed with v2 2602 + legacy 223 tests. The final server plan stands and does not automatically change this round’s local authorization.


Prompt 8H empirical verification of structure reuse passed (Codex). All 15 actual initial states, 5562 tensors and 74068122 elements matched bitwise. Final CPU preparation under prepared_attempt3 has begun as approved. Formal fits remain at 0 pending plan sealing and pilots.


Prompt 8H post-optimization regression (Codex). All 2614 v2 + 223 legacy regression tests = 2837 passed, including the 41 targeted tests. All 703 legacy Python file SHA digests matched. Two cleanups of temporary test files from this batch freed a total of 444.72 MiB. Historical data and important logs were retained. Final preparation of prepared_attempt3 is underway. Formal results have yet to be aggregated.


Prompt 8H formal pilots launched (Codex). All 170 zero-step initial states were generated. The new plan SHA is cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c. All six gates passed. The serial scheduler entered pilots, starting with reentrancy_contract/fold0/G0. F1 statistics will be computed only after acceptance of the full matrix. Execution stops on failure without automatic retries. This entry does not establish completion of all 170 jobs.


### 2026-10-30 Prompt 8H cache failure after pilot execution (edited by Codex)

The first reentrancy contract pilot, fold0 G0, completed 19 epochs, with best at epoch 12 and last at epoch 19. Checkpoint and prediction reloads passed, as did a full rerun of verify_one. Formal completion stands at 1/170. The second pilot is among the 169 jobs yet to start. The controller stopped after a cache failure. The legacy cache read the resource SHA from result.json while sampling was still in progress. The new executor’s final_result.json matched the SHA of the complete sampling log. The fault lay in the new interface. Neither the DDG nor the model was implicated, and no OOM occurred. Minimum free memory was 400 MiB, peak allocated memory was 1230.84 MiB and reserved memory was 1410 MiB.

The execution state and cache_failure_diagnosis.json have been preserved. Sealed code and the prior seal remain unchanged. No automatic retraining occurred. Approval was requested to adapt caching solely for the 8H final_result interface, record a new runtime revision, add regression coverage and then reuse the first fit and continue the remaining 169 jobs. Confirmation is pending. Full 8H completion cannot be claimed. PROMPT8H_REPORT documents the status and testing gaps. The plan to use a server with sufficient GPU memory for the final experiments stands. Local GPU memory capacity did not cause this stop.


### 2026-10-30 Prompt 8H cache fix approved (AI editor: Codex)

The user approved correcting only cache integration and continuing the remaining 169 fits. The new 8H-specific acceptance_cache/runtime_amendment modules read final_result without modifying the intermediate result or legacy cache. Strict SHA verification of raw samples and cache inventory checks remain. Only the cache import and amendment metadata changed in execution. Numerical training was unchanged. The earlier plan/seal and first successful fit remain intact. The first result will be reused after sealing the independent amendment. Verification of the 35 actual dependency SHA digests and the unchanged directory passed. All 96 targeted/related tests and 223 earlier regressions passed. Full v2 regression testing is in progress. Approval and implementation evidence is in cache_fix_v1, with details in training_changes §70.11. Formal resumption awaits these checks. The final server arrangement is unchanged.


### 2026-10-30 Prompt 8H cache correction accepted and resumption authorized (AI editor: Codex)

The user explicitly authorized “fix cache integration and continue the remaining 169 fits.” The 96 targeted/related tests passed and are included in the full suite. Full v2 had 2632 passes and the original project 223, totaling 2855 distinct tests with 0 failures/skips. The corresponding 4/9/29 warnings were existing dependency or deprecation warnings. Complete logs and SHA digests are preserved in cache_fix_v1/equivalence_proof.json. Full verify_one on the first actual fit, creation of the final_result dependency cache and a subsequent cache hit all passed, with new_fits=0. The result was neither retrained nor modified.

Separate runtime_cache_fix_v1.json amendment SHA: 7a1e4ed3a280a40b881332ba0abbd01a5c9e5e3813c1c89c2b6660f4b37c0b22. The original plan SHA remains cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c. The original seal, cache and stopped state were preserved. The amendment permits only five integration/audit adjustments in execution.py and two new modules. The numerical loop, original model, data and initializations remain unchanged. Only the first listed successful receipt may omit the new amendment fields. Every subsequent fit must bind the amendment.

The next steps are pilots, then all, then reporting, run sequentially. Reuse the first reentrancy contract fold0 G0 result. Proceed to the remaining matrix after the second pilot, reentrancy node fold0 G3R, passes. The target is 170, of which 1 was complete at resumption. Resumption does not imply completion of 169 fits. New controller logs and status use resume_v1, preserving the old stop record. Stop on failure without automatic retry. Record progress only until full acceptance, without aggregating F1. Freeze Python files during execution. Do not push automatically.

The user’s final experiments remain scheduled for a server with sufficient GPU memory. This explicitly authorized batch runs locally under local_dev_v1. Keep results from the two environments separate.


Prompt 8H formal resumption progress (Codex, 2026-10-30): the independent amendment and code commit 00c731e6 are active. The first successful fit was reused in full, the second reentrancy node fold0 G3R pilot passed and acceptance/pilots.json was sealed. The controller entered the serial matrix of 170 jobs with 2 complete. This entry records startup progress only. The original orchestration_status preserves the failure history. New status is in orchestration_resume_v1_status.json. Cleanup also removed the reproducible temporary cache_fix_v1/_test_tmp tree for this batch, totaling 211615457 bytes (approximately 201.81 MiB), without following 600 symbolic links or deleting formal artifacts. See cleanup_test_tmp.json. Computational code remained unchanged during execution and no push occurred.


### 2026-10-30 Prompt 8H: preparing explicitly authorized recovery after external interruption (AI editor: Codex)

After learning that training was interrupted, the user explicitly requested “continue training.” All 71/170 completed fits (25 reentrancy contracts and 46 reentrancy nodes) passed full verify_one again. For job 72, reentrancy node fold7/G3, attempt_001 stopped at epoch 32 without a successful receipt. Windows recorded about 80 minutes of sleep. The last sample still showed 984 MiB free. No OOM event, Python exception or definite exit code was found. The cause of termination remains uncertain. Neither sleep nor GPU memory can be identified as the confirmed cause.

The current executor hardcodes attempt_001 and rejects any unfinished attempt. To implement the explicit resumption request, retry.py was added with minimal changes to attempt selection in execution, unique success receipt location in reporting, acceptance_cache dependencies and the runtime_amendment revision chain. The ASTs of the original numerical training try body and construct/binding_parts/prepared remain identical. The original trainer, DDG, HGT, tokenizer, features, labels, folds and initializations remain unchanged. The original attempt_001 and all paths remain in place without migration or overwriting. Only the designated failed job may restart from the sealed step-zero initialization as attempt_002. Reuse 71 successful results, leaving 99 formal results to generate. This neither resumes at epoch 32 nor introduces a new seed.

resume_v2 retains user authorization, 71 success receipts, all interrupted file SHA digests, 4 pre-change source files and the exact edit list. A separate runtime_resume_v2.json and seal will reference the original plan and the earlier cache amendment without resealing earlier files. If the new attempt fails, stop immediately without an automatic third attempt. All 80 targeted tests passed. Full regression testing continues. This entry does not establish that training has resumed. The final server arrangement with sufficient GPU memory stands. The current batch retains its local authorization.


Prompt 8H explicit recovery acceptance complete (Codex, 2026-10-30): the 80 targeted tests are included in 2653 full v2 tests. Together with 223 original regressions, 2876 distinct tests passed with 0 failures/skips. Existing dependency warnings numbered 4/9/29, respectively. All 71 previous successes passed full verification. Retry initialization SHA and tensor digest matched, optimizer_steps=0 and original fit_seed=1010007. Creation and reuse of the revised cache for actual prior results passed. runtime_resume_v2.json was sealed separately with SHA f18dd07d04d4cc00e5a232818a65febe6ea4d413e4e8e81d044504ae2e1d96b4. The original plan, cache amendment and seals are unchanged. The 21 new tests ensure only authorized attempt 002 can rerun and preserve the ASTs of the numerical training try body and construction/supervision binding functions. An independent session controller will reuse 71 results before rerunning job 72 and subsequent jobs. This entry does not imply that 99 fits have completed. See orchestration_resume_v2_status.json and full_matrix_resume_v2.log for progress.


Prompt 8H recovery controller addendum (Codex, 2026-10-30): after local commit 02db061c, the first recovery controller exited during read-only verification at 16/170. No new fit had started and attempt_002.start was absent. I concurrently cleaned the temporary tree of a completed pytest run. Legacy _code_refs uses rglob to traverse artifacts before filtering, so it encountered a removed directory and raised FileNotFoundError. This operational race was unrelated to numerical training or cache errors. The full_matrix_resume_v2.log and resume_v2/controller_scan_race.json records were preserved. Reverification confirmed that the 71 success receipts and all interrupted file SHA digests were unchanged. Runtime version verification passed.

Cleanup affected only resume_v2/_test_tmp, totaling 211184809 bytes (approximately 201.40 MiB). Only the 599 links were removed, without following their targets. Formal evidence and user files were preserved. Cleanup is complete and no directories will be removed during subsequent execution. The original runtime_resume_v2 amendment, plan and computational code are entirely unchanged. Under the “continue training” authorization, rerun read-only verification and proceed with the one unused attempt_002. Do not automatically retry any newly failed fit. New status and logs for the independent background process are orchestration_resume_v3_status.json and full_matrix_resume_v3.log. The previous v2 stop record remains intact. Here v3 identifies only the controller launch. Training still uses runtime_resume_v2.


Prompt 8H training resumed (Codex, 2026-10-30): the orchestration_resume_v3 controller accepted 71 historical results for reuse and then started job 72, reentrancy_node/fold7/seed1/G3, worker PID 1333914, output attempt_002. Its start record binds runtime_resume_v2 with the original fit_seed=1010007. The original attempt_001, its 32 epochs of history, best.pt and logs remain at their original paths. Background supervisor PID 1333862 runs in a separate session. The 99 remaining jobs run serially in the original matrix order, each in an independent process, stopping on failure. The revised computational integration was committed locally as 02db061c without a push. Neither code changes nor directory cleanup will occur during training. This entry confirms resumption only. Completion of all 170 jobs and final statistics require full acceptance.


### 2026-10-31 Prompt 8H completed 170/170 jobs (edited by Codex)

Prompt 8H completed 170/170 jobs in this batch and generated a full report. Reentrancy and access control each accounted for 25 contract jobs and 60 node jobs. SHA reverification passed for all success receipts and 16 aggregate files. No training process is active. We reused 71 successful historical results and subsequently completed 99 jobs. The approved fold7/G3 attempt_002 succeeded. The interrupted attempt was preserved. The training computations and original sealed plan remain unchanged.

Under the primary L-audit evaluation, the equally weighted fold mean of best-checkpoint BF1 changed from G0 to G3R as follows. Reentrancy contracts 93.6807→95.0159, access control contracts 91.0199→93.0075, reentrancy nodes 98.0885→99.1246 and access control nodes 97.7105→98.3536. Node performance improved in 10/10 folds for reentrancy and improved in 9 with 1 tie for access control. The preregistered primary endpoint, reentrancy node performance, increased by +1.0361 percentage points, Holm-adjusted p=0.0078125. Only a single seed was used, and fold statistics are correlated. Inner validation selected G* as G3. Outer results were excluded from model selection. The access control keyword baseline still achieved a pooled BF1 of 99.5114, exceeding G3R at 98.3736. For nonSolidiFI, 18/20 positives were still missed. These results do not establish that dataset shortcuts or issues with real-world samples have been resolved.

These results use anonymized features, grouped nested CV and the L-audit diagnostic view. They neither reproduce the paper’s evaluation protocol nor constitute independent external testing. Node scores still use HCG nodes as the unit of evaluation. Best/last results, auxiliary evaluations with original labels and pooled results are stored separately. See scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/reports/REPORT.md and the detailed record in training_changes §70.14. The completion verification record is final_review_2026-10-31.json. No additional training or push was initiated.

Final experiments are still planned on a server with sufficient GPU memory. This batch ran locally on an RTX3050 with 4 GiB. The GPU memory constraint applies to local development. Before resumption, 2876 distinct tests passed. After completion, only documentation updates and SHA checks were performed. The full training procedure was not repeated.


### 2026-10-31 Prompt 8H GitHub archive (Codex)

User authorized pushing the completed work. Archive all 4959 text result
and evidence files, including 170 successful fits, together with the three
implementation/fix commits. Two oversized reports have verified lossless
gzip copies; 542 .pt files and one runtime lock remain local. Original
artifacts and seals are unchanged. Scope, SHA inventory and binary
limitations: docs/github_archive_prompt8h_2026-10-31.md and adjacent JSON.
Use existing Windows Git/proxy plus WSL credentials for a normal push to
origin/dfg-v2, then verify remote HEAD. No extra training, deletion or model
changes. Final sufficient-VRAM server plans remain; this batch is local.
