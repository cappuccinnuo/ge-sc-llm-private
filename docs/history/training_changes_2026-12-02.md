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


**10. 2026-12-03 code review of all experimental code related to migration**

The review covered batching, the paired path in training, splits, analysis, crosscheck, compat, the semgraph CLI and docker/semgraph.sh, one module at a time.

The review confirmed the following points.
- The batching equivalence argument and loss weighting are consistent with the upstream full-graph mean.
- Each repetition sets the seed before constructing the model.
- Results are appended by repetition index without misalignment.
- The upstream `get_classification_report` transfers data to the CPU internally and works with GPU training.
- Recorded splits are byte-for-byte identical across Python 3.8, 3.12 and 3.13. This permits pairing the 3050 and 5080 splits.
- The Holm, sign-flip and Wilcoxon procedures are implemented correctly.
- The 5080 image disables TF32. The Dockerfile sets `NVIDIA_TF32_OVERRIDE=0` and `TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0`, and G1 rejects TF32. The intended precision is FP32, as on the 3050.

The review identified and corrected the following issues.

| Issue | Consequence | Correction |
| --- | --- | --- |
| `analysis.compare` paired only repetitions present on both sides (`min`) and skipped categories with missing results. | G5 and the final comparison could draw conclusions from partial data when the 3050 results branch was incomplete or a run was interrupted. | By default, both sides must have equal repetition counts for each category or `IncompleteComparison` is raised. Use `--allow-partial` only to inspect runs in progress. |
| `splits._curated_names` returned an empty set if the curated directory was missing. | The Dataset A line-level split silently lost stratification. | The function now raises an error and requests `mandohgt fetch` first. |
| Acceptance markers in `docker/semgraph.sh` remained valid after code changes. | After `git pull`, g5 / final could execute unverified code. | Each marker records the commit that passed. Changes, including uncommitted edits, to training-related code (excluding `*.md`) require rerunning the relevant stage. |
| The final stage used reentrancy for timing and GPU memory checks. | The largest datasets are front_running at the line level and unchecked_low_level_calls at the contract level. Full-graph training might run for hours before exhausting memory. | Run a two-epoch trial on the largest dataset at each level. |
| Publication branch names included the date only. | A second push on the same day would fail. | Branch names now include the hour and minute. |
| Minor issues included a KeyError in logs and comparisons if sklearn omitted the buggy class, and a call to `int.backward()` for batches with no scored nodes. | Rare interruptions | Treat missing buggy F1 as 0 and skip empty batches. |
| Minor issue with run.json omitting TF32 status | Incomplete provenance | Record `tf32` (the matmul flag and two environment variables) on the GPU. |

The 5080 final runs now use one batch per graph (`--batch-files 0`). CPU measurements of additional memory over one training epoch on the largest datasets yielded the following results.
- V3 line-level front_running required 3.7 GB, or 2.0 GB with batches of 16 files.
- V3 contract-level unchecked_low_level_calls with the authors' pooling required 1.3 GB.

These figures are well below 16 GB. The final stage first checks both largest datasets in trial runs and falls back to 16 files per batch if necessary. G5 retains batches of 16 for paired comparisons with the same 3050 configuration. G4 establishes equivalence between the two batch settings.

After the changes, 52 tests passed on the old Python version and 4 requiring torch were skipped. All 56/56 passed on the new stack. G3 and batching equivalence passed again on the new stack.

**11. 2026-12-03 verification and correction of issues raised in external review (Claude)**

The three issues raised for 061f4e24 were reproduced individually on that commit and checked again at the then-current head f090a8e5. All three persisted, although f090a8e5 partially corrected issue 1.

| Issue | Reproduction | Impact | Correction |
| --- | --- | --- | --- |
| G5 could pass on incomplete or mismatched results. | With one pair per level (reentrancy), the 3050 had `repeat=0` and F1 1.0, the 5080 had `repeat=17` and F1 0.0, and both lacked `split_sha256`. At 061f4e24, both levels yielded p = 1.000 and G5 passed. At f090a8e5, this incomplete example was rejected, but all 7 categories × 5 repetitions still passed with 5080 repetition indices 17–21 and no digests. | G5 could not ensure correct pairing. A value of p ≥ 0.05 indicates only that no difference was detected. With one pair p always equals 1, and noisier results make passing easier. | `compare` verifies that both r-th results correspond to repetition r and have matching, nonmissing split digests. G5 now uses `semgraph equivalence` (two one-sided tests). At each level, the 90% t intervals for both the 35 paired differences and the 7 category mean differences must fall within ±`G5_MARGIN`. Each category requires exactly 5 pairs, and the 5080 results must record the same GPU stack. |
| The DFG recorded reading `a.length` as writing to `a`. | In the probe and in access_control `buggy_43.sol` (`Post.initialize`), `multihash.length != 0` had `lwrites` equal to `[['multihash', False]]`. It became the source of two `param` edges to `_setProofHash` and two `ddep` edges. In controls, `a[i] = n` and the 0.4.24 storage pointer operation `a.length = n` remained partial writes. `who.balance` was unaffected. | This affected 491 statements in 210 of 1,269 Dataset A files. Of 48,011 `ddep` edges, 881 were spurious. Another 117 `param` edges had incorrect sources, of which 106 changed to the call statement. The `retval` edges were unchanged. Partial writes preserve old definitions, so the error added edges without omitting any. Only DFG variants (V3 and P) were affected. | `_locals` skips `Index`, `Member`, `Length` and `Balance`, consistent with Slither's `state_variables_written`. A later assignment through the reference constitutes the write. Slither expands `a.push(x)` into these operations, so it remains a partial write. Local variables are numbered by source location. Slither returns a set, so earlier numbering varied across runs, affecting cache contents only and leaving edges unchanged. The fact format is v5. |
| Old 3050 results could be attributed to the 5080 stack without training. | Training on the old stack at e0a52ff5 (before stack logging) yielded a run without `stacks`. After copying and resuming it on the new stack at 061f4e24, 5 existing repetitions caused 0 new fits while `run.json` recorded the new stack. With 2 existing repetitions, 3 new fits ran and all 5 results were attributed to the new stack. The control using a fresh working directory with old results read via `--baseline-work` behaved correctly. | Copying 3050 results into the 5080 working directory could misattribute them to the 5080 or mix results from the two machines. | Each result stores its own `stack`. Mismatched stacks prevent resumption. Results without records are rejected and may be adopted via `train --adopt-stack` only on their original training machine and environment, with `stack_adopted` recorded. The `compare` output includes both stacks. The `stacks` field of `run.json` is no longer written. |

In addition, `training.report` no longer raises KeyError when the buggy class is absent. It records 0, consistent with the comparison procedure.

**Choice of G5 margin.** The `G5_MARGIN` parameter has no default. It represents the largest platform difference acceptable for the study, in Buggy-F1 percentage points. The researcher must specify it before running G5 and report it with the results. The code does not choose it automatically.

**Regeneration and verification in the cloud**
- Dataset A was rebuilt with fact format v5. All audits passed. All 28 V3 and P graphs changed, and V0 remained unchanged. The 42 G2 references were regenerated.
- The two V3 G3 fingerprints were re-exported on the old stack (Python 3.8 and torch 1.8.1). The V0 fingerprints retained the original files, since re-export produced only floating-point differences on the order of 1e-8 and the previous references still passed.
- For G3, all 4/4 checks passed on the old stack. On the new CPU stack (Python 3.12, PyTorch 2.2.1 and DGL 2.1.0), logit differences were ≤ 1.7e-6 and relative gradient differences were ≤ 1.2e-6.
- V3 line-level batching equivalence for reentrancy with 16 files per batch on the CPU yielded 6.6e-7 / 1.5e-6.
- On system Python 3.13, 58 tests passed and 4 requiring torch were skipped. All 62/62 passed on the new stack. The `length` regression test failed on facts extracted before the correction.
- The original reproduction scripts for the three issues raised errors or were rejected by the new code for mismatched repetition indices, absent digests or missing stack records.

**Implications for ongoing 3050 development runs.** V3 and P results used incorrect graphs and must be rerun after rebuilding. The new `bind_graph` rejects resumption when graph contents change. Follow the prompt to remove that category's `test_report.json` and its record in `run.json`. V0 is unaffected and remains usable as the G5 baseline. Resuming legacy V0 runs with the new code on the 3050 requires `--adopt-stack`.

**12. 2026-12-04 G5 results and final repetition count (Claude)**

**G5 passed on the 5080 at 3beaa0ed with `G5_MARGIN` = 1.0.** The 5080 repeated acceptance testing at 3beaa0ed and passed G1–G4 (G2 42/42, 62 tests, G3 ≤ 2.4e-6 and G4 ≤ 1e-6). Five V0 repetitions per category with 16 files per batch were then paired with the 3050 results on branch `results/semgraph-dev-3050-20261204-0009`. Claude's independent recalculation from the raw results on both branches agreed with the script.

| Level | Mean difference (5080 − 3050, Buggy-F1) | 90% interval for 35 pairs | 90% interval for category means |
| --- | --- | --- | --- |
| Line | +0.03 | [−0.01, +0.07] | [−0.01, +0.07] |
| Contract | −0.11 | [−0.38, +0.17] | [−0.30, +0.09] |

- All 35 pairs had matching repetition indices and split digests. All 5080 results recorded the same GPU stack (Python 3.12, torch 2.8.0 nv25.05, DGL 2.5, CUDA 12.9 and TF32 disabled).
- The 3050 results recorded Python 3.7, torch 1.8.1+cu111 and DGL 0.6.1, with TF32 matrix multiplication enabled (the old PyTorch default on Ampere). G5 indicated no practically meaningful effect of this difference under the chosen margin. Some resumed V0 results on the 3050 were adopted with `--adopt-stack` on the same machine and environment, as intended.
- Mean line-level Buggy-F1 was 91.34 on the 3050 and 91.37 on the 5080. At the contract level, 18 of 35 pairs matched exactly. Individual differences ranged from −3.0 to +3.7, attributable to a single contract changing predicted class in a small test set.
- Five V0 repetitions on the 5080 took 8822 s in total (mean 176 s per line-level run and 74 s per contract-level run). With batches of 16 files, the 5080 was only about 1.3 times as fast as the 3050 (210–230 s vs. 272–292 s for reentrancy). The GPU was underutilized.

**The user selected 10 final repetitions.** The new `REPEATS` setting in `docker/semgraph.sh final` defaults to 10. Increasing it later, for example to 20, and rerunning `final` retains completed repetitions. The decision was based on the following considerations.
- The minimum two-sided Wilcoxon p-value per category is 2/2^n. For 6 repetitions it is 0.031 (0.22 after Holm correction across 7 categories, precluding significance in any individual category). For 10 it is 0.002 (0.014 after Holm correction), and for 20 it is about 2e-6. The original rationale identified 10 as the minimum repetition count permitting significance for an individual category and noted that almost all differences would have to point in the same direction.
- With 16 files per batch, one V0 repetition (7 categories × 2 levels) was estimated at 29 minutes. V3 and P took 3.1–3.3 times as long as V0 on CPU (reentrancy, 3 epochs). Assuming a factor of 2–3 on GPU, 10 repetitions would take about 25–34 hours (15–21 hours for 6 and 49–69 for 20). One batch per graph should be faster. Trial runs in `final` will provide measurements.

**Stage markers now exclude `docker/semgraph.sh`.** Markers record the graph construction and training code verified at each stage. Changes to the driver for later stages, such as `REPEATS`, leave the contents verified by accept and g5 unchanged and therefore require no rerun. All other code remains unchanged since 3beaa0ed. The 5080 g5 marker remains valid.

**13. 2026-12-04 task-level parallel training (Claude)**

**Motivation.** A single training process on the 5080 used about one CPU core (Docker CPU 95.9%), approximately 23% GPU utilization, 2.4/16 GB GPU memory and 38/360 W. A V3 line-level access_control run of 100 epochs took about 193 s. Python execution and numerous small GPU kernel launches limited throughput. The machine has a Core Ultra 9 285 (24 cores, 8 P + 16 E). WSL2 had access to 24 cores and 47 GiB of memory, and Docker imposed no CPU limit.

**Design (`mandohgt/schedule.py`, `semgraph train --workers N`, `WORKERS`, default 4)**
- Each missing (variant, level, category, repetition) tuple defines a task. The main process completes all shared steps first, including run directory setup, graph and software stack binding, and identification of missing repetitions. Workers only train and write results.
- Each repetition is written immediately after training under a file lock. Results are sorted by repetition index. The format read by `report` and `compare` remains unchanged.
- After an interruption, rerunning fills only the missing repetitions, including gaps in sequences such as 0, 1, 3. In-progress repetitions restart from scratch. Each run takes 1–5 minutes. Epoch-level recovery would require restoring the optimizer, learning rate schedule and all random states, introducing an additional risk to reproducibility. Epoch-level checkpoints are therefore omitted.
- For repetition r, the seed is set from (seed, r) before model construction. Batches follow file order without further randomization. Thus repetition order, previous tasks in the same process and concurrent GPU tasks are excluded from the computation of a repetition's result. Sequential and parallel execution share the single implementation `training.train_repeat`.
- CPU threads per worker equal the number of cores divided by N (6 each with 4 workers). The GPU memory limit per worker is 80% / N (3.2 GB each with 4 workers, reserving the remainder for CUDA contexts). Oversized runs fail immediately, avoiding unpredictable failures when other workers reach peak memory use. With one process using about 23% of the GPU, the initial choice of N = 4 aimed for near-full utilization with spare CPU and memory capacity.
- When the scheduler terminates through Ctrl-C, `kill` or forced termination, workers exit with it via Linux `PR_SET_PDEATHSIG`, preventing orphaned processes from continuing to write results. Only one training job can run in a working directory at a time (`runs/.training.lock`). Duplicate writes for one repetition are rejected. Split files are now written atomically as complete files.

**G6 (`semgraph check-parallel`).** Before the first training run with N workers, `final` trains V0 line-level reentrancy repetitions 0–3 (16 files per batch) once sequentially and once in parallel on the 5080, then compares both with the sequential G5 results. If sequential retraining matches G5 exactly, parallel training must also match exactly. Otherwise, the difference between parallel and sequential retraining must not exceed the difference between sequential retraining and G5. One successful check suffices for each code version and worker count.

**Batch size selection in `final`.** The full-graph feasibility check now uses one worker's GPU memory allowance (V3, two epochs, largest dataset). A change in worker count triggers a new check. If the selection differs from a previous one, such as a full-graph selection made for one process, previous results are retained but excluded from the new analysis.

**Cloud verification on CPU**
- For V0 line-level and V3 contract-level reentrancy (3 epochs, 4 repetitions and 2–3 processes), parallel and sequential results matched exactly. Every reported numerical difference was 0.
- In a six-repetition V3 contract-level run, SIGTERM interrupted parallel training after repetitions 0 and 1. Restarting completed 2–5, matching uninterrupted sequential training exactly.
- After SIGKILL terminated the scheduler, the workers exited and no results were written.
- Launching a second training job in the same working directory was rejected.
- Parallel execution on the old stack (Python 3.8 and torch 1.8.1) yielded the same results as the new stack.
- All 66/66 tests passed on the new stack. On system Python 3.13, 62 passed and 4 were skipped.

**Implications for the 5080.** After training code changes, accept and g5 must pass again on the new commit. The accept stage takes about 14 minutes. Since V0 results already exist, g5 only repeats the comparison (about 1 minute) without retraining. The `final` stage then runs G6 (about 20 minutes) before parallel training. The estimated runtime for 10 repetitions falls from about 25–34 hours to 8–12 hours, subject to G6 and actual measurements.

**14. 2026-12-05 verification of final results and supplementary experiments (Claude)**

**Final results on the 5080 (`results/semgraph-final-5080-20261205-1334`, 10 repetitions per category, 3 processes, one batch per graph).** Independent checks of the raw results confirmed repetitions 0–9 for every category and variant, with matching split digests across the three variants at each repetition. All results came from the same 5080 stack (Python 3.12, torch 2.8.0 nv25.05, DGL 2.5 and TF32 disabled). None were adopted. G6 yielded exact numerical agreement with sequential training for both 3 and 4 processes. Some repetitions preceded the parallel training changes and others followed them within the same run. G6 showed exact numerical agreement between the two code versions.

| Level | V3 − P | P − V0 | V3 − V0 |
| --- | --- | --- | --- |
| Line (7 categories combined) | +0.85 (10/10 wins in 6 categories and 9/10 in 1 category, Holm-adjusted p = 0.014 for each category) | +4.95 | +5.80 |
| Contract | 0 for all 70 pairs | −0.45 | −0.45 (sign-flip p = 0.22) |

**Comparison of the design with the implementation**
- Across all 14 graph datasets, V3 and P preserved all V0 nodes, labels and edges, adding one REVERT node per file and new edges. The failure-edge counts in P matched V3 for each type (for example, 3,935 abort and 6,666 cdep_abort edges for line-level reentrancy). All other added edges were identical. The `cdep` relation represents classical control dependence, and `cdep_abort` includes only dependencies introduced by failure modeling. REVERT nodes are excluded from line-level losses and metrics. Splits are recorded and shared. Training uses 100 epochs at the line level and 50 at the contract level. The report uses the mean of all runs. Statistical tests comprise per-category Wilcoxon tests with Holm correction and an aggregate sign-flip test. The batch setting differed from the plan (one batch per graph instead of 16 files per batch). G4 and G6 showed agreement in the results.
- Three gaps remain. (1) The planned primary test was V3 vs. V2, but V2 was omitted from the reduced experiment. V3 vs. P can only rule out an explanation based on edge count alone. P adds randomly connected failure edges to V2. If random edges are detrimental, V3 > P can hold even when V3 = V2. (2) The ablation indexing relation parameters by edge type remains unimplemented. (3) Dataset B has yet to run.

**Reasons for the contract-level tie and the low access control scores**
- The published contract-level classifier (`authors` pooling) interrupts gradient flow with `.tolist()`. Only the final linear layer trains (258 of 3,465,222 parameters), and the HGT retains its random initialization. The contract representation averages the node embeddings from that randomly initialized HGT. Rewiring a small number of failure edges barely changes it. For reentrancy, the maximum difference between V3 and P contract embeddings was 2e-4 at an embedding magnitude of 0.4, yielding identical predictions. The analysis attributed the V0–V3 difference solely to different node sets. The plan had explicitly defined the contract-level differences as measuring the ability of the untrained HGT to distinguish contracts on each graph and specified that they be reported accordingly.
- For contract-level access control, the final V0 score was 74.87. The faithful reproduction with the authors' labels and splits yielded 74.46, and trainable pooling under the same settings yielded 89.41. The paper reported 82.86, and the upstream best-half statistic was 78.89. The analysis attributed the low score to the published classifier itself, independently of the new graph. Each repetition had only 35 test contracts (13–20 vulnerable). Changing one contract's prediction moved F1 by about 3 points. Scores ranged from 64.5 to 80.0, with the largest standard deviation across categories (5.8 for V0 and 7.2 for V3).

**Supplementary experiments (`docker/semgraph.sh supplement`, user-selected default of 6 for `SUPPLEMENT_REPEATS`)**
- Line-level V2 uses the batch settings and process count from final. It is paired by repetition with V3 and P from final (`compare --repeats 6`, comparing repetitions 0–5).
- Contract-level trainable pooling for V0, V3 and P is a secondary analysis. The published classifier remains the baseline. After 10 training epochs on a cloud CPU, V3 and P differed by 0.12 in contract embeddings and 0.24 in logits, indicating that the graph layers were learning. Backpropagating through the HGT requires more GPU memory. First check whether a full graph fits within one worker's allowance. If necessary, use batches of 16 files.
- Six repetitions preclude Holm-adjusted significance in any individual category (minimum p of 0.031, or 0.22 after Holm correction). Conclusions therefore depend on the pooled test of 42 pairs at each level.

**Correction to enable training for V1 and V2.** Running V2 raised `KeyError: 't'` in the upstream HGT. Both V1 and V2 had added one REVERT node per file without any incident edges. The upstream HGT fails on node types that receive no messages. Earlier training covered only V0, V3 and P, leaving the problem undetected. Only variants with failure edges (V3, V3noDFG and P) now add REVERT nodes. REVERT nodes are never scored, and isolated nodes do not affect other nodes' embeddings. The scored nodes therefore remain the same across variants, and the comparison of V2 and V3 still isolates failure edges. The V0, V3 and P graphs remain unchanged (G2 still passes 42/42). All audits passed. V2 trains on CPU and can be paired with V3.

**Other changes.** For variants with different repetition counts, `semgraph compare --repeats N` compares only repetitions 0..N-1. The default `WORKERS` value now comes from the process count used by final for batch size selection (`fit_workers`). This prevents inadvertently using 4 processes, invalidating the full-graph selection and retraining all results.

**Execution order on the 5080.** After the code changes, repeat the following sequence. Run `accept` (about 14 minutes, including rebuilding V1 and V2 under the new rule) → `G5_MARGIN=1.0 g5` (about 1 minute with existing results) → `final` (about 25 minutes for G6, skipping all training and regenerating reports only) → `supplement` → `publish supplement`.

**15. 2026-12-05 scheduling for contract-level trainable pooling (Claude)**

**Problem.** With three processes sharing 80% of GPU memory on the 5080 (4.25 GiB per process), full-graph training on the largest V3 contract-level graph ran out of memory at the Q projection in the HGT forward pass. The GPU still had 10.31 GiB free. The per-process limit caused this failure. For each relation type, the upstream HGTLayer computes K and V over all nodes of the source type and Q over all nodes of the target type. Training must retain these activations for backpropagation. The original description reports 354–384 relation types for contract-level V3 (126 for V0). Estimates of retained activations from the actual graphs are given below.

| Graph (contract level) | Relation types | Activations retained during the forward pass (2 layers) |
| --- | --- | --- |
| V0 unchecked_low_level_calls | 126 | About 1.1 GiB |
| V3 front_running | 332 | About 3.5 GiB |
| V3 reentrancy | 354 | About 3.8 GiB |
| V3 unchecked_low_level_calls | 384 | About 3.9 GiB |

The forward pass reaches approximately 3.9 GiB at the second-layer Q projection, consistent with the observed error location. The backward pass has a higher estimated peak of 5–6.5 GiB, pending measurement.

**Reason for retaining the 80% memory fraction.** Raising it to 90% would allow 4.78 GiB per process with 3 processes, probably still below the backward-pass peak. Moreover, 3 × 4.78 GiB plus 4 CUDA contexts totals about 16 GiB, exceeding the roughly 14.6 GiB available to WSL2. The limit would no longer prevent overallocation. This could lead to intermittent out-of-memory errors or a substantial slowdown if WDDM moves data to system memory.

**Design.** Only `docker/semgraph.sh` and the documentation change. Training code, models, graph construction, splits, seeds and training parameters remain unchanged.
- `supplement [line|contract]` allows separate execution of the two parts. Existing repetitions are always skipped, and rerunning completed experiments only recalculates the reports. Line-level V2 uses `LINE_REPEATS` (default 10, matching the 10 completed repetitions), the final batch setting (one batch per graph) and its process count (3). The `compare --repeats` option pairs it with V3 and P from final. Contract-level training uses `CONTRACT_REPEATS` (default 6, configurable at runtime).
- The `contract_configuration` benchmark evaluates two default candidates, 2 processes with one batch per graph (`CONTRACT_WORKERS`) and 3 processes with 16 files per batch. Alternatively, `CONTRACT_BATCH` fixes the batch setting and tests only that configuration. For each candidate, a temporary working directory (`data/stress`) hosts concurrent V3 training runs on the largest contract-level dataset, one copy per process, for 2 epochs each. The benchmark samples GPU memory and utilization every second. It records feasibility, time per two-epoch run, projected 50-epoch runs per hour, peak GPU memory use and mean utilization. Among feasible candidates, it selects the one with the most runs per hour. This stress test covers concurrent execution of the two largest tasks.
- Record names encode all relevant factors (level, pooling, dataset, process count, batch setting, GPU memory fraction per process and code version). Records reside in `runs/semgraph-5080/fit/` and are reused only for exact matches. The old `batch_files_differentiable` and `fit_workers_differentiable` settings are no longer used.
- If the selected batch setting differs from that of existing 50-epoch trainable pooling results, the earlier results are retained and listed in the log but excluded from the new results. Batch settings form part of the run name. Both settings yield equivalent results under G4.
- Before first using the new process count (2), run G6 once (about 20 minutes).

**Expected performance.** Full-graph training requires a single forward and backward pass per epoch. With 16 files per batch, the largest dataset requires about 18 batches per epoch. Each batch traverses all relation types, increasing kernel launch and Python overhead roughly in proportion to batch count. Two full-graph processes are therefore expected to be substantially faster than three batched processes. The script makes the selection from actual measurements.

**Cloud verification.** Tests used a substitute image and a simulated `nvidia-smi`. Each candidate was benchmarked once, its record was written, and selection used runs per hour. A second invocation reused the records and skipped the previously passed G6. Existing results from other batch settings were listed. Invalid inputs for `WORKERS`, `CONTRACT_REPEATS` and the part name were rejected. Only the driver script changed, outside the code covered by the acceptance checks, so the markers for accept, g5, final and G6 (3 processes) remain valid.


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
- `docker/B2R-export4090.py`
- `docs/history/github_archive_prompt8a_2026-10-27.md`
- `docs/history/github_archive_prompt8b_2026-10-28.md`
- `docs/history/github_archive_prompt8d_2026-10-29.md`
- `docs/history/github_archive_prompt8e_2026-10-29.md`
- `docs/history/github_archive_prompt8f_2026-10-29.md`
- `docs/history/github_archive_prompt8g_2026-10-30.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.


## 2026-12-13 | English methods and research records

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`a8f09533e359`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/a8f09533e359788012ccc2a4752cf8b124aa0c84). No model was trained during this revision.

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
