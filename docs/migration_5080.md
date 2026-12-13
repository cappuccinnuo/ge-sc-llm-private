# RTX 5080 branch integrating all research extensions

The user requested this branch on 2026-11-14 to retrieve all existing research extensions from GitHub in a new environment and subsequently rebuild the graphs from source, generate features and train the model weights.

## Current status

**Update of 2026-11-16.** Branch integration, removal of dependencies on historical paths and the entry points for running from scratch are complete. The hcg → dfg → nodesem → edgesem pipeline depends only on regenerated outputs. Continuous integration (CI) has verified all seven categories. The repository now has a layered structure, described in the root README. The RTX 5080 environment (Docker and pinned dependencies), full regeneration and training on the 5080 remain pending. The following sections record each stage chronologically. The initial description of 2026-11-14 is preserved in "Included branches" and the subsequent sections.
The original main, ddg-v1.1-correctness, dfg-v2, node-sem, edge-sem and compile-repair branches and the original working directory have been retained.
The scope includes all Git-tracked content through the commits listed below. Creating the branch does not automatically add untracked local models, graphs, caches or environments to Git.

## Included branches

| Source branch | Last included commit |
| --- | --- |
| main | e76285a67a79dc5664c98309a8f2f32cd7342779 |
| ddg-v1.1-correctness | e7bcb8496d265c61e4d27566f78d26baa9e37594 |
| dfg-v2 | 1447c271a930edb26350f004ba8c63be70f1d2b7 |
| node-sem | 306c135b8a4f0c79b092e2690b0f0d10962f5290 |
| edge-sem | 88cc13a77538d327c54057f74ed42bc8d73fa298 |
| compile-repair | 0e6830edc00976e7df618e4d0b6ab28afd60cc26 |

All listed commits are ancestors of this branch. The [branch manifest](history/rtx5080_branch_manifest.json) records the verification.

- `scripts/DFG/` contains DFG v1.1, state and control dependencies, and the full DFG v2 implementation.
- `scripts/node_sem/` contains the CODE, CTX and STATIC node enhancements, the teacher and student modules, and the tracked results.
- `scripts/edge_sem/` contains edge relations, edge attributes, the edge-enhanced HGT and the EP9 results.
- `compile_repair/` contains compilation repair, graph facts extracted with Slither and the CP2.2 acceptance checks. Work has reached CP2.2. CP3 has yet to run. The existing review scope of this module applies.
- The historical handover and archival commits from main have been merged. The initial part of the newer EdgeSem document already includes the handover text.

The merge left the algorithms unchanged. Among all files tracked at the EdgeSem starting point, only the DFG PROMPTS document was updated to the latest design on that branch. The Git object for every file in the compile_repair subtree matches the corresponding object at its last included commit. This page, the manifest and the additions to the handover document the integration.
The resolution of the README conflict with main retained the integrated entry point in the current repository. The copy of `auto_version_solc.py` on main differed only by three additional leading blank lines. The original code bytes were retained.

## Retrieval on another machine

    git clone --branch rtx5080-rebuild https://github.com/cappuccinnuo/ge-sc-llm-private.git
    cd ge-sc-llm-private
    git branch --show-current
    git rev-parse HEAD

For access to a private repository, use the GitHub authorization configured on the new machine. The command retrieves code and Git-tracked results. Local conda environments and uncommitted weights remain on the original machine.

## Scope of the subsequent migration

1. Create an environment that supports the RTX 5080 and verify the combination of PyTorch, CUDA and DGL. The existing `requirements.txt` records the old reference environment and provides no evidence that installation in the new environment is complete.
2. Reuse the existing compile_repair and tree-sitter tools to assess integration with graph construction. Specify node granularity, source anchors and separate label projection rules. Do not assume that Slither IR nodes correspond directly to the original statement nodes.
3. Replace dependencies on historical tasks, absolute paths and the 8H plan with a new dataset manifest. Retain the old plans, seals and results as historical evidence.
4. Regenerate DFG evidence, CODE/CTX/STATIC features, edge attributes, initial parameters and trained weights for the new graphs. Reusing algorithm implementations does not establish that the previous per-node arrays are reusable.
5. Download external pretrained models at pinned revisions. Retrain the project models. Prepare `Pre-trained-model`, compiled parser artifacts, some of the original annotations and external dependencies separately.
6. The planned primary experiments use the original identifiers. Retain the historical implementation and comparison interface for the anonymized view. The view choices documented for earlier batches describe those batches and do not automatically supersede the new plan.
7. Reestablish the comparison between the baseline and enhanced configurations on the new graphs with identical labels and splits. Integrating all extensions into one branch does not establish that the model combining all three modules has passed joint acceptance testing.
8. Complete end-to-end acceptance testing on a clean clone before starting formal runs. Register the final server experiments separately. GPU memory limitations on the old local machine do not impose fixed constraints on the new environment.

This integration did not start training, install dependencies, rebuild graphs or modify historical experiment configurations.

## 2026-11-15 | Graph construction from source (item 2)

`python -m hcg build` now constructs HGT input graphs from source for all seven categories. The resulting structures match the authors' graphs exactly. See `hcg/README.md`. Adapting DFG v2, NodeSem and EdgeSem to read the new graphs and registering the other five categories remain pending.

## 2026-11-15 | DFG integration with the new graphs and project restructuring (items 3 and 4)

- The DFG implementation moved into the top-level `dfg/` package (schema, analysis, graph, model, inputs, store and train). It reads the output of `python -m hcg build` directly. All seven categories are registered for `python -m dfg build`, `python -m dfg train` and `python -m dfg report`. See `dfg/README.md`.
- Equivalence checks showed bitwise agreement between the graph content fingerprints from the new package and the previous `scripts/DFG` code across seven categories, two tasks and F0–F3. For the four reentrancy and access control tasks, the edge counts by relation for each profile, fold 0 initial parameter digests for five profiles, anonymized code for every node, 30 nested folds and duplicate-group assignments all matched the sealed Prompt 8 evidence (`tests/dfg/`).
- CI had installed pydot 4.x because its version was unpinned. DFG projection called `quote_if_necessary`, removed in pydot 3, causing DFG to fail in the new environment. The `dfg` package now uses the hcg quoting function, which matched pydot 1.4.2 on 226,898 strings across all seven categories. CI pins pydot==1.4.2. The fix also resolved 19 previously failing NodeSem tests.
- Training uses hcg labels (the public annotation policy of October 10) and features based on original identifiers by default. `--features anonymous` retains the anonymized 8H view. The L-audit diagnostic labels, G0P placebo and sealing, receipt and revision layers are outside the main development branch and remain on `archive/pre-restructure-2026-11-15`.
- `scripts/DFG` retains only the 131 legacy modules still imported by NodeSem or EdgeSem, pending removal when those modules are integrated. The import mapping in `scripts/DFG/__init__.py` redirects migrated modules to the same module objects in `dfg`. DFG artifacts (approximately 5 GB) and `scripts/verify_{e23,h1,h2}_archive.py` have been removed from the main development branch. New training results go to the untracked `runs/` directory.
- EdgeSem now checks the SHA digest of the HGT layer source in a test (`tests/dfg/test_units.py`) instead of checking it at import time. The inherited layer code is unchanged.

## 2026-11-16 | NodeSem integration with the new graphs, including the LLM, and restructuring

- Review identified two issues in `dfg.train`. It did not verify that the DFG was built from the current HCG, and resumed runs could mix results from different configurations in the same directory. Both conditions now cause rejection. The port also used a OneCycle `div_factor` of 20 for the node task in error. The actual 8H value was 25 for node tasks and 20 for contract tasks. This has been corrected and tests now enforce both configurations.
- NodeSem moved to the top-level `nodesem/` package (inputs, text, facts/, context, static, pipeline, store, encode, llm/, student, features, model, init and train). It reads `data/hcg` and `data/dfg`. All seven categories are supported by `python -m nodesem analyze|encode|describe|train|report`. See `nodesem/README.md`. As requested, all configurations are included (S0o/S1o/S2/S3/S3m/S4/S4g/S4m/S4-noG/S5/S6/S8), including the LLM teacher and the student.
- The analysis stage (code text, facts, CTX and STATIC) matched the original NodeSem implementation bit for bit across seven categories and two tasks. Reentrancy and access control matched the archived artifacts file by file, subject to a difference in the order of state reads for six access control nodes caused by graph edge order. The list contents were identical. LLM prompts on the new graphs yielded 4,485 cache keys, identical to the archived llm_v3 keys. The response cache from the original machine can therefore be copied to `data/nodesem/llm_cache` and reused. The fold 0 initial weights for S0o/S2/S4 × G0/G3R matched the archived N-A digests. On synthetic responses, the teacher text processing path matched the original code line by line.
- `scripts/node_sem` retains only the 15 modules and test fixtures still imported by EdgeSem, pending removal when EdgeSem is integrated. The other 5,014 files, including approximately 6 GB of artifacts, have been removed from the main development branch and preserved on the archive branch. EdgeSem test results matched those before cleanup item by item.
- The encoder and LLM run on the GPU in FP16, as in the original experiments. The vectors agree with the previous results within FP16 precision. Bitwise equality is not guaranteed.

## 2026-11-16 | EdgeSem integration with the new graphs, restructuring and removal of legacy directories

- EdgeSem moved to the top-level `edgesem/` package. It contains schema, graph/ (F4 = F3 + MOD_APPLY/CALL_SITE/GUARDS), attributes/ (74-bit edge attributes), pipeline, store, model/ (relation materialization, type-specific initialization, edge-aware HGT, placebo, construction and validation) and train. It reads `data/hcg` and `data/dfg`. The `nodesem.facts` module recomputes facts from the same inputs independently of the NodeSem store. Both tasks for all seven categories are supported by `python -m edgesem build|train|report`. See `edgesem/README.md`.
- Training follows the frozen P2 protocol with DFG task configurations, patience 51 (a fixed 50 epochs) and strict minimization of inner validation loss for checkpoint selection. Each fold derives all profiles from a fresh G3R anchor initialized with the construction seed for that fold (G3R, G3R-T, G4R, G4R-P, G3R-TA, G4R-A, G4R-Api and G4R-AC). Folds, labels and node tokens match those used by `dfg.train` for the same task. Labels come from hcg. `--features anonymous` replaces only the tokens. Edge attributes always use the original identifiers. EdgeSem uses its own G3R baseline, whereas `dfg.train` initializes G3R from the G0 family.
- F4 edges on the new graphs matched the previous EdgeSem implementation edge by edge and the four archived f4_v2 tasks (reentrancy/access control × node/contract) exactly by source anchor and evidence. Edge attributes for the reentrancy and access control node tasks (31,372 and 21,830 rows, respectively) matched the archived ep6 artifacts bit for bit. Initial parameter digests for the seven trained profiles matched the archived EP7–EP9 digests (all 140 combinations of two tasks, seven profiles and ten folds were checked individually locally, and CI checked folds 0 and 9). For all 14 tasks across seven categories, the new package outputs matched the previous code on the new graphs (`tests/edgesem/reference/old_code.json`).
- In NetworkX ≥ 3.5, `immediate_dominators` omits the start node. In a new environment, the previous EdgeSem implementation raised a `KeyError` when computing dominance bits or treated the entry as failing to dominate itself. The root mapping has been restored to match the archived NetworkX 2.6.3 semantics. A unit test simulates the new behavior.
- The previous DFG restructuring removed `scripts/DFG/dfg_v2/validate_slither.py`, although compile_repair still imported its compiler inventory functions lazily. The five required functions moved unchanged to `compile_repair/toolchain/inventory.py`. Instead of using legacy aliases, compile_repair now imports frontend/ir directly from `dfg.analysis` (the same module objects). Registry constants read by `metadata_refs` have been inlined with their values unchanged.
- `scripts/edge_sem` (including approximately 6 GB of sealed artifacts), `scripts/node_sem` and `scripts/DFG` (including alias mappings and dfg_v2) have been removed. All remain on `archive/pre-restructure-2026-11-15`. The new main development pipeline, hcg → dfg → nodesem → edgesem, depends only on regenerated outputs.

## 2026-11-16 | Repository root cleanup excluding compile_repair

- The `mando/` package now contains the MANDO-LLM baseline. `sco_models` moved to `mando/models` and `process_graphs` to `mando/graphs`. Files in both directories remain byte-for-byte identical, preserving the pinned SHA digest for CFG_solidity.py. `graph_classifier.py` and `node_classifier.py` moved to `mando/`, and `infer_smart_contract.py` became `mando/infer.py`. Use module commands such as `python -m mando.graph_classifier`. Baseline tests moved from the root to `tests/mando/`. The tree-sitter tests use the hcg platform grammar directory, eliminating their dependency on the macOS binary in the repository. Imports in hcg, dfg and edgesem were updated accordingly. Only the import lines in `dfg/model/hgt.py` changed, and EdgeSem's pinned SHA digest for that file was updated.
- The restricted graph reader from `scripts/labeling_v2/safe_graph.py` moved unchanged to `hcg/store/io.py` as `read_audited_graph`, which dfg now uses. `Test_code/label_pipeline/artifacts/public_endpoints_verified_v1` (reference output for the labeling policy) moved to `tests/hcg/reference/`. For comparison with the old encoding script, hcg unit tests now include the original function inline.
- `scripts/`, the remaining contents of `Test_code/`, `t_test.py` and four upstream experiment scripts under `experiments/` were removed and preserved on `archive/pre-root-tidy-2026-11-16`.
- The new root README covers the project, directory structure, environment and end-to-end commands. The upstream README and classifier quick start were merged into `mando/README.md`. This document moved to `docs/migration_5080.md`. HANDOVER, the Prompt 8 archives and the training change log of 2026-10-07 moved to `docs/history/`.
- `compile_repair/` (still under development), the root-level `auto_version_solc.py` and `experiments/ge-sc-data/` are unchanged. The latter two paths are required by compile_repair.

## 2026-11-17 | RTX 5080 environment (`docker/`)

- `docker/` contains a Dockerfile based on the NVIDIA DGL container. The default is 25.05 with CUDA 12.9, DGL 2.5 and Python 3.12. Use `--build-arg BASE=nvcr.io/nvidia/dgl:25.08-py3` for 25.08 with CUDA 13.0. The image includes llama-cpp-python 0.3.19 compiled for sm_120. The `run.sh` script mounts the repository and caches, enables GPU access and runs as the current user. The `check_env.py` script checks GPU availability and compute capability, PyTorch support for sm_120, agreement of DGL GPU kernels with CPU results, compilation of tree-sitter grammars and GPU support in llama.cpp. For one category, `smoke.sh` checks the environment, runs unit tests and Dataset A equivalence tests for that category, then runs each stage for two epochs on fold 0. It times each step and writes outputs to `runs/smoke/`. See `docker/README.md`.
- The rewritten `requirements.txt` lists all dependencies beyond PyTorch and DGL for both CI and the GPU image. CI now installs from this file.
- Compatibility fixes for NumPy 2, Python 3.12 and NetworkX 3 include replacing the removed `np.Inf` with `np.inf` in `mando/models/tools.py`. The restricted graph reader now allows the read-only views cached on graphs by NetworkX 3 and the reconstruction functions in NumPy 2's `numpy._core`. Previously, the reader would reject newly constructed graphs. The dependencies now include setuptools because tree-sitter requires its distutils implementation to compile grammars on Python 3.12.
- The `models/` rule in `.gitignore` now matches only the root directory. The previous rule had excluded `mando/models/__init__.py` from commits. The file has now been added.
- Verification on the 5080 is pending. NVIDIA's documentation for the DGL container targets Hopper and Ampere. The DGL check in `check_env.py` determines whether the image includes sm_120 kernels. If it does not, change the base image or build DGL from source.
- The NVIDIA container forces TF32 matrix multiplication by default (`TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=1`). On the 5080, a 1024×1024 matrix multiplication differed from the CPU result by up to 0.05. The image now sets `NVIDIA_TF32_OVERRIDE=0` and `TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0` for full FP32 training, consistent with CPU, CI and the archived experiments. The `check_env.py` script explicitly verifies that TF32 is disabled.
- To control CI costs, each PR now automatically runs only the unit job (about 7 minutes). At the time, private repositories were billed by the minute and the November 2026 quota was exhausted. The seven category jobs (about 2.5 hours each) run on manual dispatch (Actions → pipeline → Run workflow) or when the PR has the `full-ci` label. Commits changing only documentation or `docker/` do not trigger CI. Full Dataset A equivalence tests now run on the 5080 via `docker/smoke.sh`.

## 2026-11-18 | Unified Hugging Face download layer (`hcg/sources/models.py`)

- The TLS proxy on the 5080 network returned `Content-Length: 0` for `HEAD` requests. The huggingface_hub client treated files as complete, cached zero-byte copies of files such as `config.json` and raised `JSONDecodeError: Expecting value` on loading. Large weight files usually remained unaffected because their sizes were reported through `X-Linked-Size`.
- The new download layer registers all four models in `PINNED` (the CodeT5+ 770M tokenizer, CodeT5+ 110M embeddings, BGE and Qwen2.5-Coder GGUF). Model IDs, pinned revisions and the Transformers, PyTorch and DGL versions are unchanged. Expected sizes and hashes come from the Hub file list at the pinned commit (SHA-256 for LFS files and Git blob SHA-1 for regular files). If `HEAD` reports zero bytes, the downloader uses the total length in `Content-Range` from a `Range: bytes=0-0` request or, if necessary, the length of a full `GET`. The ETag must match the expected hash. The downloader streams content to a temporary file and moves it into the cache only after verifying size and hash. Any unverifiable item raises an error. No unverified download remains in the cache. The standard Hub cache layout is retained. Files that pass verification, such as existing weights, remain unchanged. Files that fail, such as zero-byte configurations, are repaired individually. A verification record allows subsequent offline use without network access or repeated hashing.
- The hcg tokenizer, the CodeT5+ and BGE encoders in nodesem, and the Qwen GGUF model now load from verified local snapshots. `python -m hcg fetch` downloads and verifies all four models. The `--no-models` option skips this step in CI. To identify whether a proxy, CDN or other intermediary rewrites the length, `--diagnose-hub` compares response headers for proxied and direct `HEAD`, Range GET and GET requests.
- Regression tests in `tests/hcg/test_models.py` simulate the Hub without network access. They cover zero `HEAD` length with and without Range support, normal downloads and offline reuse, targeted repair of zero-byte cached configurations without requesting or modifying weights, network failure, interrupted downloads, incorrect content, missing or incorrect ETags, file selection rules, registration and consistent IDs and revisions for all loaded models, and loading from verified snapshots with transformers.
- The NVIDIA container includes Apex. When Apex is importable, transformers replaces T5's `T5LayerNorm` with Apex's `FusedRMSNorm`. This raised `expected scalar type Float but found Half` for the FP16 CodeT5+ encoder on the 5080. Its computation also differs from the original feature extraction, in which T5LayerNorm accumulates in FP32. Apex has been removed from the image because the pipeline does not use it. After loading CodeT5+, `nodesem.encode` verifies that all normalization layers use the native transformers implementation and refuses to encode otherwise. An Apex check was added to `check_env.py`, along with new unit tests.

## 2026-11-18 | Faster model construction before training and timing measurements

- In smoke tests on the 5080, a two-epoch fit took 16–243 seconds, predominantly for model construction. CPU profiling showed that `mando.models.graph_utils.get_node_token` concatenated tokens one node at a time with `torch.cat`. Runtime grew quadratically with graph size (3 seconds per invocation for the access control contract graph, with 8 invocations per fit). The `get_node_label` function repeatedly parsed label strings with `ast.literal_eval` for each node.
- The updated `get_node_token` collects tokens by node type and calls `torch.stack` once per type, preserving each row and its dtype. The updated `get_node_label` parses each distinct label string once. Both functions matched the original implementation tensor by tensor and item by item on four real graphs. Regression tests were added. For identical fits (fold 0, two epochs, CPU) in DFG, NodeSem and EdgeSem, initial weight digests, loss curves, predictions and scores were unchanged. Runtimes fell from 41/47/47 seconds to 16/28/18 seconds, respectively.
- All three trainers now record `timing` in `result.json` (fold_setup, build, fit, score and per_epoch). Synchronization at each stage boundary includes GPU work in the elapsed time. Each run logs the measurements to identify remaining overhead on the 5080.

