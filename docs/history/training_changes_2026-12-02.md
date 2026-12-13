**Training change log for MANDO-HGT reproduction and the failure-aware semantic layer (2026-11-29 to 2026-12-02)**

This separate document leaves `training_changes_2026-10-07.md` and `handover.md` intact. It records all of Claude's changes to training on two branches.
- `mandohgt` covers faithful reproduction of MANDO-HGT.
- `semgraph` covers the failure-aware semantic layer and paired training.

The log distinguishes implemented and verified changes, changes implemented but not yet run on a GPU, and proposals awaiting implementation.

All times use America/New_York (EST, UTC−05:00) and come from commit timestamps (`git log --date=iso`). Line numbers refer to the files at commit 89d71bc4 on the `semgraph` branch when the log was written.

The unmodified upstream code from `MANDO-Project/ge-sc-transformer`, pinned at f791a855, resides in `mandohgt/upstream/`. Each Git blob ID was verified. All changes described below are external to the upstream code. Every line of the upstream files remains unchanged.

**1. Attribution and chronology**

| Event | Time (EST) | Commit | Branch |
| --- | --- | --- | --- |
| Faithful reproduction, including reconstruction of source-code graphs, all 135 `verify` checks passing and unmodified invocation of the upstream line-level training script | 2026-11-29 07:46 | 2f0d3b7b | mandohgt |
| Training under the paper's protocol (100 line-level epochs, contract-level Adam 0.0005 and OneCycle up to 0.01), with `report` comparing the results with Tables II and III of the paper | 2026-11-29 07:59 | c0bd61f2 | mandohgt |
| `--labels category` for category-specific label filtering and one run directory per training configuration | 2026-11-29 08:40 | 8acd6860 | mandohgt |
| Portable sparse checkout compatible with Git 2.34 and instructions for reusing an existing CUDA 11.1 environment | 2026-11-29 09:05 | c0ea9cd6 | mandohgt |
| Default environment changed to a clone of the MANDO-LLM conda environment `mando` | 2026-11-29 09:33 | 8add3c89 | mandohgt |
| Corrected contract-level model with `--pooling differentiable` and logging of the effective learning rate schedule | 2026-11-29 22:46 | 3a7dd07c | mandohgt |
| Baseline choice to evaluate the proposed method with the authors' contract-level model (`--pooling authors`) | 2026-11-30 00:58 | 7ce8034c | mandohgt |
| Semgraph semantic layer, paired training (fixed splits, file-based batching and direction-preserving reflection) and paired statistical analysis | 2026-12-02 07:38 | 966948ac | semgraph |
| Execution instructions for the 3050 (README) | 2026-12-02 08:01 | 41c8aa18 | semgraph |
| Extension of interprocedural CDG and DFG dependencies and reduction of the experiment to V0, V3 and P | 2026-12-02 20:57 | 89d71bc4 | semgraph |
| Reaching definitions analysis replaces Slither SSA for local data dependencies (fact format v4). Named return values flow back to the caller. | 2026-12-03 01:40 | 690e6c1c | semgraph |

The `mandohgt` branch was subsequently fast-forwarded to `dataset-b-compile` (ed124a65), incorporating four Dataset B commits from another session. The fast-forward preserves history, including every commit in the table. The `semgraph` branch was created from ed124a65.

**2. Paper protocol and effective parameters (mandohgt, `mandohgt/config.py`)**

| Parameter | Line level (node) | Contract level (contract) | Rationale and notes |
| --- | --- | --- | --- |
| Epochs | 100 | 50 | Section IV.D of the paper. The upstream README command uses 50 for the line level. Here the value is 100, following the paper. |
| Adam lr | 0.0002 | 0.0005 | Upstream `experiments/graph_classification.py` reused the line-level schedule of 0.0002 → 0.005. This implementation uses 0.0005 → 0.01, following the paper and upstream `graph_classifier.py`. |
| OneCycle max_lr | 0.005 | 0.01 | Same rationale as above. |
| Effective schedule (initial → peak → final) | 0.0002 → 0.005 → 2e-8 | 0.0004 → 0.01 → 4e-8 | OneCycleLR overrides the Adam setting (div_factor 25, final_div_factor 1e4), as measured on torch 1.8.1. The identical upstream calls yield the authors' effective schedule. The initial value in the paper's range of 0.0005 to 0.01 refers to the Adam parameter. `config.effective_schedule` (config.py:156) only records this information. Calls are unchanged. |
| Split | 70/30, stratified (curated / SolidiFI) | 70/30, upstream unseeded `train_test_split` | Upstream behavior |
| Repetitions | 20 by default (config.py:147), 5 during development | Same as line level | 20 in the paper |
| Reported statistic | Mean of all runs, with the upstream mean of the better half labeled separately | Same as line level | Upstream `get_avg_results` averages only the better half. The paper does not describe this practice. |

**3. Locations of changes in mandohgt**

| Location | Current behavior | Differences from upstream |
| --- | --- | --- |
| mandohgt/config.py:86–87 | `LABEL_POLICIES = ("authors", "category")`, default `authors` | Upstream `get_vulnerabilities` uses the last matching filename without filtering by category. Only one contract, `0x627fa62c…`, was affected. In the two reentrancy datasets, 5 nodes were mislabeled and 6 missed (11,238 labeled nodes in total). The `category` policy uses every vulnerability in the target category and excludes other categories. Both policies passed `verify`. |
| mandohgt/training.py:56–101 | `run_config` / `run_id` assign one `runs/<id>/` directory per configuration. The ID encodes level, labels, epochs, learning rates, seed and fixed protocol constants. The `run.json` file records graph SHA-256 digests by category and rejects resumption after graph changes. | The single upstream `test_report.json` per category allows smoke tests or runs with other settings to count toward a new configuration. |
| mandohgt/config.py:166–167 and mandohgt/models.py:17–30 | `--pooling authors` (default, the published model) or `differentiable` | Upstream `HGTVulGraphClassifier.forward` pools with `.tolist()` and `torch.tensor(...)`, interrupting gradient flow. Of 406 parameter tensors, 404 receive no gradients. Only the final linear layer trains (258 / 3,465,222 parameters). The `differentiable` subclass changes only pooling to `torch.stack`. Outputs match upstream exactly for identical weights, and gradients reach 306 / 406 tensors. |
| mandohgt/training.py:232–275 | The contract-level loop is reproduced for source-code datasets using upstream `nodetype()` and `train()` with the paper's learning rates. | The published upstream `graph_classification.py` is configured for bytecode. |
| mandohgt/setup.sh and requirements-extras.txt | By default, clone `mando` into `mandohgt`, leaving the original environment unchanged. Add packages subject to existing version constraints (only pygraphviz and py-solc were added in practice). Reject environments that cannot reproduce the authors' graphs. | — |

The baseline decision at 7ce8034c was to evaluate the proposed method consistently with `--pooling authors`, following the paper. The `differentiable` option remains available.

The comparison of five contract-level runs recorded at the time (see `mandohgt/README.md`) gave mean Buggy-F1 values of 86.26 for authors and 91.93 for differentiable. A baseline using only node type counts, without graph structure, scored 86.61. The primary comparison is therefore at the line level.

**4. Paired training on the semgraph branch, implemented in mandohgt**

Comparing graph construction methods requires evaluating each variant on identical test files. The upstream implementation resamples the split for each run (`torch.randperm` at the line level and an unseeded split at the contract level), precluding paired comparisons.

The new training path changes only splitting, batching and reflection. It retains the upstream model, optimizer, learning rate schedule and loss.

| Location | Current behavior | Notes |
| --- | --- | --- |
| mandohgt/splits.py:30–32, 45, 96, 129 | `--split fixed\|grouped` draws one split per (dataset, protocol, level, category, repetition) and saves it under `<work>/splits/`. The SHA-256 of these keys determines the seed. Each result records the split file digest. | `fixed` follows the upstream rules of stratified 70/30 at the line level and 70/30 at the contract level. For Dataset B, `grouped` keeps files from the same DAppSCAN project together and places files with identical content on the same side of the split. Projects share 65–74% of nodes through referenced code. |
| mandohgt/batching.py:54–92, 113–137, 167–186 | `--batch-files N` batches complete files for training and evaluation. | Files have no inter-file edges, HGT normalizes by node (`edge_softmax(norm_by='dst')`, per-node LayerNorm), and `dgl.node_subgraph` preserves every relation type. Batching therefore agrees with full-graph computation. Batch loss equals the sum of losses for training nodes (or contracts) in the batch divided by the total number of training nodes. Gradients accumulate across batches, with one Adam and one OneCycle step per epoch as in upstream full-graph training. |
| mandohgt/batching.py:29–51 | `--reflect directional` stores reverse edges as `rev_<type>`. | Upstream `reflect_graph` uses the same type name for reverse edges. When source and target node types coincide, both directions merge and directionality is lost. The upstream approach remains the default. |
| mandohgt/batching.py:205 onward and mandohgt/training.py:353 | `check-batching` disables dropout and compares full-graph and batched logits and gradients. | The threshold is 1e-4. A new stack, such as the 5080 environment, must pass this check first. |
| mandohgt/training.py:51–53, 88–101 | The new keys `variant`, `split`, `batch_files` and `reflect` enter the run ID only for departures from upstream behavior. Batching, directional reflection and graph variants require fixed splits. | Legacy run IDs are unchanged, as verified by tests. |
| mandohgt/training.py:278–350 | `_paired_model` / `_train_paired` derive the seed for each repetition as sha256(seed:repetition_index). Line-level metrics exclude REVERT nodes. Results are appended to the configuration's `test_report.json` with `repeat`, `split_protocol` and `split_sha256`. | A mismatch between result count and repetition index raises an error, preventing overwrites. |
| semgraph/analysis.py:20–90 | `semgraph compare` performs two-sided Wilcoxon signed-rank tests by category with Holm correction, a sign-flip permutation test over all category × repetition pairs (100,000 permutations with a fixed seed) and a Wilcoxon test on the seven category means. | Different split digests preclude comparison. With 5 repetitions, the minimum two-sided Wilcoxon p-value is 0.0625. Development examines direction only. Conclusions use 20 repetitions. |

**5. Defaults and current experimental configuration (semgraph)**

| Item | Value |
| --- | --- |
| Variants | V0 (original mandohgt graph), V3 (proposed method) and P (placebo). V1, V2 and V3noDFG can be built but are excluded from these runs. |
| Tests | V3 vs. P (primary) and V3 vs. V0 (secondary) |
| Labels | `--labels category` |
| Split | `--split fixed` for Dataset A and `grouped` for Dataset B |
| Batching | `--batch-files 16` for all variants (compare requires matching settings) |
| Reflection | `upstream` (directional is a separate factor, excluded from the current runs) |
| Contract-level pooling | `authors` |
| Repetitions | 5 for development (the `semgraph train` default) and 20 for final runs |

**6. Verification in the cloud on CPU**

| Item | Result |
| --- | --- |
| mandohgt `verify` | Node embedding row counts for 7 categories × {line level, contract level} × {cfg, cg, cfg_cg} and an item-by-item comparison of the line-level denial_of_service graphs. All 135/135 checks passed. All 423/423 and 846/846 contracts compiled. |
| Batching equivalence after rebuilding | For V3 line-level reentrancy, the maximum logit difference was 4.8e-7 and the gradient difference was ≤ 7.2e-7 times the maximum gradient. The corresponding bounds for V3 and P at the contract level (50 files, 148 relation triplets) were ≤ 6e-8 / 4e-7. For V0 at both levels with both pooling methods, the bounds were ≤ 5e-7 / 2e-6. |
| End-to-end | V0 contract-level differentiable pooling on denial_of_service, 50 epochs and fixed splits, yielded 96.55 in two repetitions with different test sets, each misclassifying one clean contract. V3 contract-level repetition 0 yielded 92.86. |
| Unit tests | tests/mandohgt + tests/semgraph, 38 passed and 3 skipped |

The time estimates below scale measured per-epoch CPU times using the 3050's own faithful reproduction times of 82 seconds per line-level run and 24 seconds per contract-level run.

| Variant | Time per line-level run | Time per contract-level run |
| --- | --- | --- |
| V0 | About 1.4 minutes | About 0.4 minutes |
| V3 | About 4.6 minutes | About 1.4 minutes |
| P | About 4.6 minutes | About 1.4 minutes |

The totals are approximately 8 hours for 5 repetitions and 33 hours for 20 repetitions. V3 has 302–384 relation types after the 2026-12-03 rebuild. Timing used earlier graphs with 328–400 relation types. V0 has 104–126. GPU runtime could reach 1.5 times the estimate.

**7. Recommendations awaiting implementation**

- The RTX 5080 requires CUDA 12.8 or later and PyTorch 2.7 or later. At the time, DGL had no official 50-series build, requiring an NGC container or a source build. Adoption of the new stack requires reproducing the faithful Dataset A results and passing `check-batching`. It would then be used for the 20 final repetitions and Dataset B.
- Semgraph graphs for Dataset B have yet to be built. The `grouped` split has been tested only on synthetic data.
- Storage dependencies across transactions remain the sole dependency excluded by design. Whether to add these edges is undecided.
- `--reflect directional` is implemented but excluded from the current experiment.

**8. 2026-12-03 addendum on the impact of graph changes on training**

Removing the dependency on Slither SSA for local data dependencies changed the `ddep`, `param` and `retval` edges of V3 and P (as well as V1, V2 and V3noDFG). V0 is unchanged. Since `run.json` records graph content digests, `train` rejects attempts to resume V3/P runs from old graphs on the new ones. These results are invalid and the runs must be repeated on the new graphs. V0 runs remain valid.


**9. 2026-12-03 addendum on training changes for the 5080 migration**

| Location | Current behavior | Notes |
| --- | --- | --- |
| mandohgt/compat.py | `install()` supplies `read_gpickle` / `write_gpickle` only when absent in NetworkX 3. The `applied()` function lists installed patches. | Called by `graphs._upstream_cwd`. No action on the old stack. Upstream code is unchanged. |
| mandohgt/training.py `software_stack` / `bind_stack` | The `stacks` field of `run.json` records Python, PyTorch, DGL, device, CUDA and compatibility patches by category. Resuming a category that has repetitions on a different stack raises an error. | For existing categories without records, the current stack is written to avoid interrupting ongoing 3050 runs. |
| mandohgt/batching.py `_gradients` | Parameters with no gradient are treated as having zero gradients. | The new stack returns all zeros and the old stack returns None. They are equivalent under Adam in this setting. |
| mandohgt/crosscheck.py | Graph digests (G2) and model fingerprints (G3) use deterministic parameters seeded by name. The fingerprints include logits and, for each gradient, the sum, sum of absolute values and projection onto a random direction. | References are exported on the old stack and compared on the new stack at a tolerance of 1e-4. |
| mandohgt/graphs.py `_relink` | Working-directory links use relative paths. | Resolution is consistent on the host and in the container (`/work/repo`). |
| semgraph/__main__.py | `crosscheck graphs\|export\|compare` and `compare --baseline-work` | G5 pairs results across working directories and rejects mismatched split digests. |
| semgraph/reference/ | graphs-A-category.json (42 digests) and fingerprint-*.json.gz (4 cases totaling about 150 KB) | Exports omit timestamps and filenames. Repeated exports are byte-for-byte identical. |

The training computation itself (model, optimizer, learning rate schedule, loss, splits and batching) is unchanged. All checks passed again on the old stack, including batching equivalence and byte-for-byte agreement of reference exports.

| Location | Current behavior | Notes |
| --- | --- | --- |
| mandohgt/crosscheck.py `fingerprint` | Line-level logits are sorted by node content (`_node_key`), and the ordering digest `node_order` is recorded in format v2. | Upstream numbering varies with each build. Sorting by number would cause false G3 failures on rebuilt graphs. |
| docker/semgraph.sh | Host execution in stages, accept / g5 / final / publish | Replaces Codex on the 5080 without changing training computations. |


## 2026-12-13 | English translation and terminology review

Modified by Codex. This revision translates the following files or updates their references. The original text and historical file hashes remain available in the parent commit. No training was performed. The model architecture, split definitions, labels and reported metrics are unchanged.

- `compile_repair/REPORT_TEMPLATE.md`
- `compile_repair/artifacts/cp2_6c_v1/README.md`
- `compile_repair/artifacts/cp2_6c_v2/README.md`
- `compile_repair/artifacts/cp2_6c_v3/README.md`
- `compile_repair/artifacts/cp2_desc_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v2/README.md`
- `compile_repair/artifacts/cr_store_mando_v3/README.md`
- `compile_repair/artifacts/cr_store_mando_v4/README.md`
- `compile_repair/docs/README.md`
- `compile_repair/pipeline.py`
- `compile_repair/tests/test_core.py`
- `compile_repair/tests/test_environment.py`
- `compile_repair/tests/test_pipeline.py`
- `docs/history/github_archive_prompt8a_2026-10-27.md`
- `docs/history/github_archive_prompt8b_2026-10-28.md`
- `docs/history/github_archive_prompt8d_2026-10-29.md`
- `docs/history/github_archive_prompt8e_2026-10-29.md`
- `docs/history/github_archive_prompt8f_2026-10-29.md`
- `docs/history/github_archive_prompt8g_2026-10-30.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.


## 2026-12-13 | English methods and research records

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`7891512aa4bb`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/7891512aa4bb912c67dfb3e4010682d50653e88a). No model was trained during this revision.

- `compile_repair/CP0_1_REPORT.md`
- `compile_repair/CP0_REPORT.md`
- `compile_repair/CP1_REPORT.md`
- `compile_repair/CP2_REPORT.md`
- `compile_repair/PROGRESS.md`
- `compile_repair/RECON.md`
- `compile_repair/artifacts/cp0_1_compilers_v1/README.md`
- `compile_repair/artifacts/cp0_1_compilers_v1/authorization.json`
- `compile_repair/artifacts/cp0_1_compilers_v2/README.md`
- `compile_repair/artifacts/cp0_1_development_v1/README.md`
- `compile_repair/artifacts/cp0_1_env_v1/README.md`
- `compile_repair/artifacts/cp0_1_env_v1/authorization.json`
- `compile_repair/artifacts/cp0_1_env_v1/baseline.json`
- `compile_repair/artifacts/cp0_1_env_v1/environment_installation_request.json`
- `compile_repair/artifacts/cp0_1_env_v2/README.md`
- `compile_repair/artifacts/cp0_1_env_v2/baseline.json`
- `compile_repair/artifacts/cp0_1_review_v1/README.md`
- `compile_repair/artifacts/cp0_1bc_review_v1/README.md`
- `compile_repair/artifacts/cp0_1c2_review_v1/README.md`
- `compile_repair/artifacts/cp0_compatibility_install_v1/authorization.json`
- `compile_repair/artifacts/cp0_compiler_install_v1/authorization.json`
- `compile_repair/artifacts/cp0_continue_v1/README.md`
- `compile_repair/artifacts/cp0_development_v1/authorization.json`
- `compile_repair/artifacts/cp0_development_v1/metadata_read_authorization.json`
- `compile_repair/artifacts/cp0_review_v1/README.md`
- `compile_repair/artifacts/cp1_1_review_v1/README.md`
- `compile_repair/artifacts/cp1_1_v1/README.md`
- `compile_repair/artifacts/cp1_1_v1/baseline.json`
- `compile_repair/artifacts/cp1_development_v1/README.md`
- `compile_repair/artifacts/cp1_development_v1/baseline.json`
- `compile_repair/artifacts/cp1_historical_v1/README.md`
- `compile_repair/artifacts/cp1_review_v1/README.md`
- `compile_repair/artifacts/cp1_review_v1/verify_cp1_cases.json`
- `compile_repair/artifacts/cp1_sample_v1/README.md`
- `compile_repair/artifacts/cp1_sample_v1/acceptance.jsonl`
- `compile_repair/artifacts/cp1_sample_v1/acceptance_summary.json`
- `compile_repair/artifacts/cp2_1_review_v1/README.md`
- `compile_repair/artifacts/cp2_1_v1/README.md`
- `compile_repair/artifacts/cp2_1_v1/ascending1_acceptance.jsonl`
- `compile_repair/artifacts/cp2_1_v1/ascending2_acceptance.jsonl`
- `compile_repair/artifacts/cp2_1_v1/authorization.json`
- `compile_repair/artifacts/cp2_1_v1/baseline.json`
- `compile_repair/artifacts/cp2_2_v1/README.md`
- `compile_repair/artifacts/cp2_2_v1/authorization.json`
- `compile_repair/artifacts/cp2_2_v1/baseline.json`
- `compile_repair/artifacts/cp2_2_v1/descending_acceptance.jsonl`
- `compile_repair/artifacts/cp2_2_v1/descending_comparison.json`
- `compile_repair/artifacts/cp2_development_v1/README.md`
- `compile_repair/artifacts/cp2_development_v1/ascending1_acceptance.jsonl`
- `compile_repair/artifacts/cp2_development_v1/ascending2_acceptance.jsonl`
- `compile_repair/artifacts/cp2_development_v1/attribution_authorization.json`
- `compile_repair/artifacts/cp2_development_v1/baseline.json`
- `compile_repair/artifacts/cp2_development_v1/cp2_summary.json`
- `compile_repair/artifacts/cp2_review_v1/README.md`
- `compile_repair/artifacts/cr_pre_v1/README.md`
- `compile_repair/artifacts/cr_pre_v2/README.md`
- `compile_repair/artifacts/cr_pre_v2/dappscan_stats.json`
- `compile_repair/docs/DECISIONS.md`
- `compile_repair/docs/HANDOVER.md`
- `docs/history/training_changes_2026-12-02.md`
- `docs/migration_5080.md`


## 2026-12-13 | English research histories and specifications

Modified by Codex. This revision translates the following files or shared sections, preserving the sequence of proposals, corrections, acceptance checks and reported results. The histories describe the original experiments. Earlier hashes and byte offsets refer to the source versions. The pip metadata examples use fullwidth Latin letters to retain two-cell display widths where applicable. Translated audit commands and local paths describe past runs and require the corresponding source environment for exact replay. No training was rerun for this documentation update.

- `compile_repair/PROMPTS.md`
- `compile_repair/artifacts/cp0_1_env_v1/pip_install_report.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution_isolated.json`
- `compile_repair/artifacts/cp0_1_env_v2/final_audit_command.txt`
- `compile_repair/docs/CHANGE_LOG.md`
- `docs/history/handover.md` (shared sections only)
- `docs/history/training_changes_2026-10-07.md` (shared sections only)
