# Validation record

These checks cover the adapter, data boundaries and scoring pipeline.
The short training exercises below do not establish benchmark accuracy.

## Inputs and test isolation

The registered inputs produced the following counts. Purges count removed
training observations over the folds **once** per category and protocol,
before repeating the same roles for the two gradient modes.

| Dataset | Test pairs per protocol | Primary duplicate groups spanning folds | Primary purges | Author purges |
| --- | ---: | ---: | ---: | ---: |
| A | 846 | 7 | 14 | 14 |
| B2R | 3,818 | 14 | 29 | 26 |

Verified the frozen test membership, disjoint training/test origin IDs
and SHA-256 values, and complete held-out coverage for every category.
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
- Verified the pinned source material for all B2R pairs. Exercised real
  B2R parsing and both training arms. A large input exceeded an initial
  120-second trial limit and parsed in approximately 243 seconds on retry.
  The default is now 600 seconds per file. Use `check B2R` and inspect
  the per-category counts before interpreting the results.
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
- Checked a clean sparse file selection using local Git objects and
  the launcher probe. Setup, both complete plans, the real A subset and
  the four probe fits succeeded. The launcher rejects an invalid revision
  and concurrent use of its work root.

## Repeatable tests

Run `bash baselines/deep_learning/contract/mv_scvd/run.sh test` after
preparing the small A index as shown in [README.md](README.md). The
compiler-backed case needs the prepared A compiler. The suite has 21 cases.

| Test module | What it checks |
| --- | --- |
| `test_graphs` | Anonymous AST construction, modifiers, direct calls, stable ordering, cache tampering, real compiler probe |
| `test_encoder` | Sparse and dense forward/gradient agreement, streamed projections, identical initial predictions, held-out isolation |
| `test_training` | Gate order, both gradient modes, empty call graphs, failed rows and feature perturbation |
| `test_protocol` | All real split memberships, exact duplicate purging, score equivalence, invalid probabilities |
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
