# Validation record

These checks cover the adapter, data boundaries and scoring pipeline.
The short training exercises below do not establish benchmark accuracy.

## Inputs and test isolation

The registered inputs produced the following counts. Duplicates count training
observations that are byte-identical to a test file of the same fold, summed
over the folds **once** per category and protocol. They stay in training, as
in the other baselines. Training probes recorded below were run at earlier
revisions that removed them. The graphs are unaffected.

| Dataset | Test pairs per protocol | Primary duplicate groups spanning folds | Primary duplicates kept | Author duplicates kept |
| --- | ---: | ---: | ---: | ---: |
| A | 846 | 7 | 14 | 14 |
| B2R | 3,818 | 14 | 29 | 26 |

Verified the frozen training and test membership, disjoint origin IDs,
and complete held-out coverage for every category. Each primary training
list equals the `train` list of the shared split.
Both protocols together have 210 distinct sets of train/test roles.
The two arms use identical roles. Primary test sizes, A and B2R split
hashes, and zero-based fold IDs come from the shared benchmark.

For each real partition, simulated probabilities included ties and
parser failures. An independent scikit-learn calculation checked positive
P/R/F1, two-class macro P/R/F1, accuracy, fold means and pooled scores.
A separate exercise passed simulated probabilities through the full
420-fold packaging and replay path. These simulations check accounting.
They do not measure the trained model.

## Model checks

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

## Verified graph coverage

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

## Additional category probes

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
compiler-backed case needs the prepared A compiler. The suite has 21 cases.

| Test module | What it checks |
| --- | --- |
| `test_graphs` | Anonymous AST construction, modifiers, direct calls, stable ordering, cache tampering, real compiler probe |
| `test_encoder` | Sparse and dense forward/gradient agreement, streamed projections, identical initial predictions, held-out isolation |
| `test_training` | Gate order, both gradient modes, empty call graphs, failed rows and feature perturbation |
| `test_protocol` | All real split memberships, shared training lists, listed duplicates, score equivalence, invalid probabilities |
| `test_pipeline` | Training-only targets, resume, configuration changes, incomplete runs, damaged archives and independent replay |
| `test_parallel` | Capacity, retained warm-up results, ordering, simulated out-of-memory recovery and non-memory errors |

The perturbation test replaces one held-out graph with an unseen relation
and reverses held-out order. Fitted parameter hashes, both normalization
stages, LR and the unaffected prediction remain stable within the asserted
tolerance. The shared baseline suite ran 132 tests with 125 passes and
seven skips for unrelated tool or source prerequisites.

## Remaining deployment checks

No CUDA device was available for these checks. Worker limits and CUDA
out-of-memory recovery were tested with simulated resource readings.
Measure actual peak GPU and host memory on the target machine. Run the
full 50/20-epoch matrix and retain both verified archives before reporting
any comparison. The historical paper scores and exact training order have
not been independently reproduced.
