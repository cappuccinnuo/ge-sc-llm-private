# Validation record

These checks cover the adapter, data boundaries and scoring pipeline.
The short training exercises below do not establish benchmark accuracy.

## Optional source checkout at 94a2f034

- Compared the 20 Python files and `requirements.txt` with the Git tree at
  `2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb`. The paths, object IDs and
  file modes matched. All 21 entries in `upstream.sha256` passed.
- Tested the sparse checkout with the submodule uninitialized. Both datasets
  produced 70 planned fits each. The offline source check rejected the missing
  checkout. With cached Git objects, `run.sh upstream` restored the pinned
  version. Editing a temporary copy of `TrainAttention.py`
  triggered a checksum failure. Restoring the file cleared the failure.
- All 24 CPU tests passed with the source present. Replaying a saved A
  denial-of-service archive verified all five detached folds. The test used
  the GitHub connector for source retrieval and a local Git cache for submodule
  initialization. A fresh network clone was not tested.

## Inputs and test isolation

The registered inputs produced the following counts. Duplicates count training
observations that are byte-identical to a test file of the same fold, summed
over the folds **once** per category and protocol. This table uses the
default `shared` training assignment. The supplementary `purge-exact` policy
excludes each listed training copy and retains all original test files.

| Dataset | Test pairs per protocol | Primary duplicate groups spanning folds | Primary duplicates kept | Author duplicates kept |
| --- | ---: | ---: | ---: | ---: |
| A | 846 | 7 | 14 | 14 |
| B2R | 3,818 | 14 | 29 | 26 |

Verified the frozen training and test membership, disjoint origin IDs,
and complete held-out coverage for every category. Each shared primary training
list equals the `train` list of the shared split.
The default uses 70 distinct train/test partitions, each evaluated with
both gradient arms. Primary test sizes, A and B2R split
hashes, and zero-based fold IDs come from the shared benchmark.

For each real partition, simulated probabilities included ties and
parser failures. An independent scikit-learn calculation checked positive
P/R/F1, two-class macro P/R/F1, accuracy, fold means and pooled scores.
Using simulated probabilities, exported and independently replayed the
default 140 fits and a separate 140-fit grid with `purge-exact`. For each
policy, both datasets passed `MV_VERIFY_OK` with 14 runs and 70 folds each.
These simulations check accounting only.

## Rechecks after the overlap and call graph changes

- Re-read and verified the registered bytes for 846 A and 3,818 B2R pairs.
  Checked the dataset hash, split hash and five test sizes against all 28
  archived MANDO-LLM contract specifications and 14 SS-GLAN specifications.
  Every comparison matched. Removing exact training copies changes 14
  A and 21 B2R category/fold partitions. All 70 test lists are unchanged
  and all purged train/test source hash intersections are empty.
- On the frozen A access-control fold zero, ran a CPU check using tiny
  synthetic graphs and real optimizers. Flipping every held-out target
  left the full fit audit and the predicted probabilities unchanged.
  Separate tests reject a training ID digest mismatch and an extra fold
  even after the corresponding checksums are recalculated.
- Repeatedly permuted the Slither function collection for four B2R
  access-control examples. At the previous revision, 12 permutations per
  file produced four distinct call graph payloads for `CoinMama.sol` and
  two each for `AMOCoinSale.sol`, `Pool.sol` and the LLMAV file starting
  with `llmav_sbr_0x34623cc4`. After preferring the declaration's offset,
  each file produced one payload across its 12 permutations. The cache
  revision includes the graph module, so the old index fails validation.
- Tested the standalone launcher against a local Git mirror in a new
  directory, using a sparse fetch with the same filters as the GitHub
  command. Installed both environments from cached packages. Both
  70-fit plans, all 30 tests and both A access-control probes passed.
  The launcher printed `MV_SCVD_PROBE_OK`. Direct GitHub transport was
  unavailable for this checkout test. The launcher also rejected a
  work root shared with a previous baseline before creating any files.
- Verified all 20 A and 56 B2R compiler releases. The new A index covered
  all 846 pairs and 743 unique graphs. All 20 A access-control graph
  records in the separate launcher checkout matched the full index.
  The new B2R smoke index covered 20 files per category, 140 pairs and
  137 unique graphs. Every selected file passed graph loading and checksum
  validation. Full B2R extraction after this ordering change remains a
  deployment check.
- Compared the rebuilt A graphs with the previous index. The AST and CFG
  matched in every record. Call graph numbering changed for 100 pairs
  representing 79 unique sources. A directed graph isomorphism check
  preserved node types and edge labels, with separate counts for isolated
  node types. Every changed graph passed. A different ordering can still
  assign the same random draws to different nodes, so earlier probabilities
  must stay with the revision that produced them.
- Ran `smoke` with ten files per class for both datasets and all seven
  categories. All 28 CPU fits returned probabilities for every selected
  test file, with 768 fused coordinates. All three view encoders changed
  in every connected fit and stayed fixed in every detached fit.
  These probes used one epoch per stage and produced no benchmark table.

### Paired CPU check on A denial of service

Used all 92 files, training seed 1 and the detached arm with the default
50-step graph schedule, one actual head update per view and 20 fusion
epochs. Both five-fold archives passed independent `verify`. A second
calculation read the probabilities and original contract labels directly
and reproduced both positive F1 aggregates. Scores below are fractions.

| Training policy | Removed training records | Test files scored | Mean5 F1 | Pooled F1 | Mean5 macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `shared` | 0 | 92 | 0.658654 | 0.666667 | 0.654613 |
| `purge-exact` | 2 | 92 | 0.637060 | 0.645161 | 0.612363 |

Folds 0–2 had identical training membership, fit audits and probabilities.
Folds 3 and 4 each lost one training record. Positive F1 increased from
0.58333 to 0.60870 on fold 3 and fell from 0.80000 to 0.66667 on fold 4.
This example checks that the sensitivity analysis can change predictions
while preserving every test ID. It gives no estimate for the connected
model, other categories or B2R.

To repeat the check from the repository root after preparing A, run

```bash
set -euo pipefail
m=baselines/deep_learning/contract/mv_scvd
export DEVICE=cpu OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for policy in shared purge-exact; do
    args=(A --category denial_of_service --gradient detached --train-policy "$policy")
    bash "$m/run.sh" run "${args[@]}"
    log=$(bash "$m/run.sh" export "${args[@]}")
    printf '%s\n' "$log"
    archive=$(sed -n 's/^MV_EXPORT \(.*\) folds 5 sha256 .*$/\1/p' <<<"$log")
    bash "$m/run.sh" verify "$archive"
done
```

## Source and graph comparison

The following graph counts describe the **earlier** graph index, before
the deterministic call ordering fix. Comparisons of exact source bytes
are independent of that ordering. Recompute graph matches before drawing
conclusions about the new graph index.

For each category, grouped the registered files by source SHA-256 and
checked for contradictory targets. Then compared the ordered node types
and sorted, typed edges of **all three** views. For each file in a primary
test fold, counted one match if any training file had the same key.
An opposite target counts once even if several peers match. These are
diagnostics on the frozen folds. They never select or remove training rows.

| Dataset | Test files across tasks | Same bytes, opposite target | Same three views | Same three views, any opposite target |
| --- | ---: | ---: | ---: | ---: |
| A | 846 | 0 | 114 | 0 |
| B2R | 3,818 | 0 | 510 | 162 |

No category contained opposite targets on identical bytes, including
within a fold. The same held for the cleaned source lines used before
SS-GLAN tokenization. The 162 observations came from 15 distinct graph
signatures. Of these, 160 observations were in arithmetic and two in time
manipulation. In 143 cases the training matches had both targets, and
19 had only the opposite target. Graph equality alone cannot determine
whether a target is correct.

- Checked 158 arithmetic and two time records against LLMAV's
  `csvs/sample_of_interest.csv` at `da079440bf2cf4fd803c864ef29aeea8a3da50c3`.
  All 160 agreed with the original tags. None belonged to the specific
  [time family reviewed for B2R](../../../../hcg/datasets/DATASET_B2R_DESIGN.md).
- The other two records were different DAppSCAN versions of
  `FixedRateSwap.sol`. One had an arithmetic annotation and the other was
  drawn from the benchmark clean pool. The source hashes differ. For this
  pair, the AST, CFG and call views had 3,746, 762 and 96 nodes respectively.
  At seed 1 the new initialization gave different node tensors and different
  pooled vectors for each of the three views. Independent draws cannot
  restore source semantics discarded by graph construction.
- Cross-checked the archived [MANDO-LLM](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/d0165bd3f63bad6e195b5638da89539b338674b4)
  and [SS-GLAN](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/9a8d13fc2b3d8bd2ce2f823995ff6a29eff3ec9a)
  results. The dataset and contract split hashes matched for every category
  and both datasets. All 162 observations were already in their held-out
  scoring populations. SS-GLAN stored per-file probabilities. MANDO-LLM
  recorded aggregate scores and included parse failures in the denominator.
  These checks establish shared test membership only. Each method builds
  its own inputs.

## Training checks at 82b160ee

Used CPU, the shared folds and `per_file_v2` throughout these checks.

- Ran 28 small real-graph probes covering both datasets, all seven
  categories and both arms. Each used one epoch per stage. The B2R
  arithmetic probe included two extra training files with call edges
  from the diagnostic below. The fused dimension was 768. All three
  encoders changed in the 14 connected fits and stayed fixed in the
  14 detached fits.
- Compared one detached update per view with a test-only reference that
  completed all 50 updates. Both used the same independent node draws,
  50-step schedule and 20 fusion epochs. The A reentrancy subset had
  eight training and two test files. The B2R unchecked-call subset had
  seven training and three test files. The largest absolute difference
  in test probability was zero in both comparisons. Encoder, fusion and
  logistic-regression parameter hashes also matched.
- Ran 50 connected graph epochs and 20 fusion epochs on small A
  unchecked-call and B2R time subsets. All three encoders updated.
- Completed the five full A denial-of-service folds in detached mode
  with 20 fusion epochs. All 92 test files received scores. Export and
  independent replay passed. The full two-dataset training run is pending.

## Historical model and environment checks

The following earlier training probes used topology-based draws and
excluded exact test copies from training. Their numerical diagnostics
apply to those revisions only. These checks predate the stable ordering
of inherited call targets.

Ran the two Python environments on Linux x86-64 CPU. A clean setup
installed the Python 3.8.20 reference interpreter, PyTorch 2.8.0 CPU
training stack and scikit-learn 1.5.0. Verified the compiler hashes
for 20 A releases and 56 B2R releases. Common compilers are reused.

- A full graph build and check covered 846 category/file pairs and
  743 distinct graph cache keys. All A files parsed.
- Verified source bytes for all 3,818 B2R pairs. The first pass built
  2,541 of 2,545 distinct graphs. Four inputs exceeded the initial
  120-second timeout and accounted for nine category/file pairs. All
  four succeeded on a separate run of the committed parser with its
  600-second limit. Their parsing times were approximately 104, 320,
  324 and 224 seconds. The first pass and retries together covered the
  entire population. These were two builds with separate cache identities.
  The only change in the graph module was the timeout policy.
- Checked the graph payload hashes, the three view keys and all edge
  endpoints against node counts for both datasets. Confirmed identical
  extraction routines across the two builds. Retained the original
  statuses in the initial index. Use `prepare` followed by `check` in
  the committed checkout to generate and inspect a fresh index.
- On 10 positive and 10 negative access-control files from each dataset,
  trained a one-epoch probe under each protocol and gradient combination.
  In all eight cases the fused width was 768 and every gate had a nonzero
  first-step gradient. All three graph encoders changed in each connected
  fit. The detached encoders had no gradients and unchanged parameter
  hashes. The following are diagnostic first-step encoder gradient norms
  from the connected arm, rounded to three decimals.

| Dataset | Protocol | HAST | HCFG | HFCG |
| --- | --- | ---: | ---: | ---: |
| A | Primary | 3.328 | 1.768 | 0.141 |
| A | Author | 3.424 | 1.529 | 0.136 |
| B2R | Primary | 3.951 | 1.605 | 0.089 |
| B2R | Author | 2.719 | 1.637 | 0.105 |

- Ran all five A denial-of-service test folds with real graphs, the
  detached arm and one epoch per neural stage. All 92 test files were
  scored. Export and independent replay agreed. This was a pipeline
  check with shortened training.
- After pushing [the implementation](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/22481cffb7727b3a8ccc54d1049337f5bc3458bb),
  fetched its launcher from the raw GitHub URL and compared it with the
  staged file. The launcher performed a separate sparse checkout from
  GitHub into an empty work root. Reusing the verified compilers and
  explicit interpreters, it passed setup, both plans, all 21 tests and
  the four A access-control probe fits, ending in `MV_SCVD_PROBE_OK`.
  Clean installation was tested separately. The launcher also rejects
  an invalid revision and concurrent use of its work root.
- Executed two independent CPU training jobs both serially and in two
  spawned processes. Their per-file probabilities and audit dictionaries
  matched exactly. Elapsed times were excluded from this comparison.

## Historical graph coverage

| Task | A pairs | B2R first pass | B2R successful retries | B2R total |
| --- | ---: | ---: | ---: | ---: |
| Access control | 114 | 303 | 1 | 304 |
| Arithmetic | 120 | 1,461 | 3 | 1,464 |
| Denial of service | 92 | 506 | 2 | 508 |
| Front running | 88 | 242 | 0 | 242 |
| Reentrancy | 142 | 377 | 1 | 378 |
| Time manipulation | 100 | 504 | 0 | 504 |
| Unchecked low-level calls | 190 | 416 | 2 | 418 |
| **All** | **846** | **3,809** | **9** | **3,818** |

## Historical category probes

A separate smoke exercise covered 2 datasets × 7 categories × 2 protocols
× 2 gradient modes, for **56 real short fits**. Within each category we
selected small verified files from fold zero of each protocol (three per
class for training and one per class for testing, ordered by source size
and name). We took the union of the two probe cohorts, then intersected
it with each protocol's own retained training and test lists. All fits
used one epoch per neural stage. This deliberately small cohort has no
performance interpretation.

| Observation | Fits |
| --- | ---: |
| Detached, all encoders unchanged | 28 / 28 |
| Connected, HAST and HCFG changed | 28 / 28 |
| Connected, HFCG changed with training call edges present | 26 / 26 |
| Connected, no call edges in the training subset | 2 / 28 |

Both edge-free cases were B2R arithmetic. Keeping those results, we ran
a separate diagnostic that added two files from the intersection of
the two **training** lists. They supplied three call edges in total.
With two epochs per stage and unchanged test files, the first-step call
encoder gradient norms were 0.10099 (primary) and 0.08058 (author).
Each connected run changed all three encoders. Both detached runs kept
all three fixed. An empty call graph requires no evaluation exclusion.

## Repeatable tests

Run `bash baselines/deep_learning/contract/mv_scvd/run.sh test` after
preparing the small A index as shown in [README.md](README.md). The
compiler-backed case needs the prepared A compiler. The current suite has 30 cases.

| Test module | What it checks |
| --- | --- |
| `test_graphs` | Anonymous AST construction, modifiers, direct calls, overrides and super calls, stable ordering, cache tampering, real compiler probe |
| `test_encoder` | Sparse and dense forward/gradient agreement, streamed projections, per-file draws, initial arm agreement, held-out isolation |
| `test_training` | Gate order, both gradients, one versus 50 detached updates, empty call graphs, failed rows and feature perturbation |
| `test_protocol` | CLI defaults, all split memberships, exact-copy removal, unchanged test IDs, score equivalence, invalid probabilities |
| `test_pipeline` | Training-only targets, held-out label reversal, fit digests, policy isolation, resume, extra or missing files and archive replay |
| `test_parallel` | Capacity, retained warm-up results, ordering, simulated out-of-memory recovery and non-memory errors |

The perturbation test replaces one held-out graph with an unseen relation
and reverses held-out order. Fitted parameter hashes, both normalization
stages, LR and the unaffected prediction remain stable within the asserted
tolerance. An earlier run of the shared baseline suite had 125 passes
and seven skips for unrelated tool or source prerequisites.

## Remaining deployment checks

No CUDA device was available for these checks. Worker limits and CUDA
out-of-memory recovery were tested with simulated resource readings.
Measure actual peak GPU and host memory on the target machine. Run the
default 140 fits and retain both verified archives before reporting any
comparison. The historical paper scores and exact training order have
not been independently reproduced.
