# MVD-HG engineering handoff

**Implementation status** — the closed-corpus adapter covers the A and B2R
file and localization tasks. Full study results require all 140 fits. See
[the launcher](README.md) for the independent checkout and
[the reference audit](REFERENCE.md) for the 14 category-level populations.

## Scope and upstream boundary

The [paper by Xu et al.](https://doi.org/10.1186/s42400-024-00245-5)
compares seven vulnerabilities on its own original and enhanced corpora.
This implementation uses the architecture with the project datasets and
evaluation protocol. It does not claim to regenerate Tables 2 and 3 of
the original paper.

The source pin is [Astronaut-diode/MVD-HG at 262149f](https://github.com/Astronaut-diode/MVD-HG/tree/262149f5e1ada1694338424fcd3a2242388efb38).
The [file digests](upstream.sha256) cover the upstream node class, graph
passes, tokenization helpers, AST reader and both model definitions.
All eight [original files](upstream/) are present in this branch. See
[UPSTREAM.md](UPSTREAM.md) for file identities and attribution. The launcher
checks the local sources before installing dependencies. It stages verified
copies in `$MVD_WORK/upstream` for compatibility with existing runs. There
is no HTTP fallback. Keep the adapter outside the snapshot. The benchmark
uses its own A and B2R inputs and excludes upstream datasets and checkpoints.
The [loader](upstream.py) isolates the upstream modules from their global
command-line configuration. The legacy `torch_sparse.SparseTensor`
annotation occurs only on unused message-passing stubs. The active layers
use dense features and COO edges in PyG.

| Operation | Implementation and contract |
| --- | --- |
| Corpus | The [shared Benchmark](../../../common/inputs.py) and [SourceView](../../../common/sources.py) resolve fixed identities and check bytes. A and B2R are the only accepted datasets. |
| Graph construction | [graphs.py](graphs.py) reads the compact solc AST, creates the parent-linked nodes and calls the three pinned method, control-flow and data-flow passes. Edges are directed and identified as AST 0, CFG 1 or DFG 2. Synthetic data-flow nodes have no line owner. |
| Features | Train a 300-dimensional skip-gram Word2Vec vocabulary using the training files of the current task, category and fold. Use breadth-first and stack depth-first sequences, min count 1, five Word2Vec epochs and one worker. Node features sum type and attribute subword vectors. An unknown token contributes zero. |
| File prediction | The upstream RGCN stack has widths 300, 64, 32, 16 and 8. Pool nodes by their named contract definition, average definition vectors with equal weight, then apply the binary head once per file. Obtain the file target from the benchmark. |
| Row prediction | The upstream RGCN stack has widths 300, 256, 128, 64 and 32. Average the embeddings of nodes starting on the same physical row. An empty row has a zero pooled embedding before the binary head. |
| Scoring | [evaluation.py](evaluation.py) applies one prediction per test file or one per eligible V0 reference node. The [shared scoring module](../../../evaluation/scoring.py) supplies the fold metrics and arithmetic means. |

All seven categories are separate binary tasks with their own training
labels. No detector-to-category rules or untyped alert sharing are used.
Model inputs never include benchmark filenames, fold assignments or targets.
The raw Solidity text retains its identifiers, including any benchmark
injection artifacts. Origin-based folds can still contain exact duplicate
source contents on opposite sides. The provider reports seven such
category/content groups in A and 14 in B2R.

## Coordinates and compatibility decisions

1. Preserve the registered bytes. B2R uses the provider's compiled view
   and its normalization rules. No comment removal, whitespace compaction
   or line renumbering is applied by the adapter.
2. Read compact ASTs with `--combined-json ast,compact-format`. During
   validation `solc 0.5.0 --ast-compact-json` crashed for some files.
   Switching the output interface kept the compiler and inputs fixed.
   The reader indexes LF positions in bytes. Solc gives UTF-8 byte offsets.
   The first line is 1. A final newline adds no extra physical prediction.
3. The upstream [reader](https://github.com/Astronaut-diode/MVD-HG/blob/262149f5e1ada1694338424fcd3a2242388efb38/read_compile.py#L92-L122)
   produces one-based owner lines. Its [line loop](https://github.com/Astronaut-diode/MVD-HG/blob/262149f5e1ada1694338424fcd3a2242388efb38/line_classification/line_classification_model.py#L39-L64)
   compares them to zero-based indices. Here a physical line L uses slot
   L−1 in both supervision and pooling. The scorer converts a flagged slot
   i to row i+1 once. Do not shift already exported one-based line lists.
4. The public repository exposes a neighbor coefficient without a universal
   value for these datasets. This adapter uses same-row pooling with
   weights [0, 1, 0], matching the paper's line aggregation definition.
   Row supervision retains all original lines even when no node starts on one.
5. Project a positive row to every eligible reference node whose full
   source-row set intersects it. Count coincident nodes separately. Empty
   spans stay negative. The reference-node labels remain independent of
   model outputs. A single A UL disagreement, the end-of-file sentinel
   and unrepresented source labels are documented in [REFERENCE.md](REFERENCE.md).
   A function can overlap distinct true and predicted lines. The projected
   metric may hide a row error or amplify false positives.

## Training and reporting

Use the shared shuffled origin assignment `file_kfold5`, seed 42, with
one training seed of 1. Files in an outer test fold never enter its training
vocabulary, supervision or threshold calibration. The original 70/30 repeated
experiments, corpus-wide vocabulary, source mutations and selective retries
are excluded from this protocol. Each modality has its own fit.

- Apply dropout 0.1 and ReLU after each of four relation-aware layers.
  Optimize binary cross-entropy. File training uses SGD, weight decay 0.005
  and one file per step. Localization uses Adam, up to 32 files per step
  and a loss denominator equal to their total row count. The gradients
  accumulate one graph at a time to bound activation memory.
- Run 50 epochs with learning rate 0.005 and decay by 0.75 every ten epochs.
  The training order is shuffled once using seed 1. As in the public code,
  threshold candidates come from the last training pass with dropout active,
  before each optimizer update. Holdout predictions use evaluation mode.
- Use ascending unique probabilities, keep every fourth value starting with
  the first, and maximize precision + recall + accuracy + positive F1.
  The first maximum wins. The cumulative implementation avoids allocating
  the candidates-by-rows matrix. The dense formulation is covered by tests.
- Each fold pools TP, FP and FN within that category and computes
  `2 TP / (2 TP + FP + FN)`. The headline result is the equal mean of the
  five fold F1 values. Summed counts, negative F1 and two-label macro F1
  are diagnostics. Do not infer the main score from summed counts.
- A model graph failure omits that file from fitting and keeps it in the
  test population with an empty prediction. Success-only metrics and coverage
  accompany the main metric. A missing V0 reference, wrong source hash,
  wrong task membership or inconsistent geometry stops evaluation. There
  is no physical-line fallback in a node table.
- A fold is saved only after its aggregate evaluation succeeds. The result
  path binds the graph index, code, training environment, split and population
  digests. Resume by repeating the command. The current interrupted fold
  starts from scratch. Never merge smoke runs with full runs.

## CPU verification record

The checks used the common inputs from
[baselines at a1976c9](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/a1976c90182d241ee2444a857de92cfd97d8975e).
The A and B2R metadata passed all 28 split digests. Independent byte reads
covered every file-category entry, including excluded localization rows.
The two input views contained 52,136 and 68,481 distinct positive
file-category-line annotations. All coordinates were within the source.

| Category | A files built / eligible | A localization built / eligible | B2R files built / eligible | B2R localization built / eligible |
| --- | ---: | ---: | ---: | ---: |
| AC | 114 / 114 | 57 / 57 | 297 / 304 | 144 / 149 |
| AR | 120 / 120 | 60 / 60 | 1,448 / 1,464 | 727 / 730 |
| DoS | 92 / 92 | 46 / 46 | 502 / 508 | 249 / 251 |
| FR | 88 / 88 | 44 / 44 | 233 / 242 | 113 / 120 |
| RE | 142 / 142 | 71 / 71 | 371 / 378 | 181 / 186 |
| TM | 100 / 100 | 50 / 50 | 503 / 504 | 250 / 250 |
| UL | 190 / 190 | 95 / 95 | 412 / 418 | 204 / 205 |
| Total | 846 / 846 | 423 / 423 | 3,766 / 3,818 | 1,868 / 1,891 |

The table describes MVD-HG model-graph availability, independent of the
V0 reference population. A used 743 distinct source/compiler keys. In B2R
2,525 of 2,545 distinct keys succeeded. Nine timed out. The upstream data-flow
pass raised five TypeErrors and three KeyErrors. The method metadata pass
raised three ValueErrors. Independent replay confirmed the exception sites.
The 20 keys affect 52 contract pairs and 23 localization pairs. CPU load
can change timeouts. This is one observed build with successful cached
graphs reused during preparation. Preserve the graph index from the run
being reported. The V0 comparison covers all eligible localization files.

## Validation and maintenance

The CPU checks used a new managed environment for each interpreter. They
verified the eight upstream file hashes and the compiler hashes. The Git
sparse paths were exercised using a local clone of the GitHub inputs.
The corpus files for this check were fetched at pinned revisions and
validated independently, with `MVD_FETCH=0` on the local source view.
A remote Git transport failure in the validation environment prevented a
live end-to-end clone from that host. The actual branch and file contents
are managed through GitHub.

Run `MVD_REFERENCE_AUDIT=1 bash "$method/run.sh" test` after preparation.
The original suite included 21 method tests with both sets of reference
nodes available. The shared catalogue, scoring and input suites passed
20 tests. Three additional setup tests cover local staging and reuse,
missing or damaged source files and preservation of user edits. All 24
tests passed with both datasets available and no skips.

For the source packaging change, a fresh CPU environment was created with
`UV_OFFLINE=1` and a populated dependency cache. A fresh local sparse
clone included the eight original Git blobs. Verification, setup, both
dataset plans, both graph checks and the complete test suite succeeded
with curl, wget and git blocked after checkout. These checks reused
verified dataset inputs, compiler binaries, model graphs and V0 reference
nodes. They do not establish that first-time provisioning of an empty
machine works without network access. A separate fast-forward test reused
the previous staged sources without changing their modification times.
A checkout with `core.autocrlf=true` also passed the eight source checks.

- All successfully cached model graphs were checked for the source
  digest, compiler choice, node counts, row ranges, owner groups and
  the three directed edge arrays. On one eligible source per category
  and dataset, the byte-indexed reader reproduced the original reader's
  token lists, owner arrays and edges.
- Numerical tests exercised both pinned upstream forwards using their
  expected coordinates. Raw one-based owners in the upstream zero-based
  loop failed the offset control as expected. Twenty seeded fixtures
  matched the dense threshold selection formula.
- Synthetic identity decisions were replayed over 140 held-out partitions.
  These are alignment fixtures only. They give no information about model
  accuracy. Shifting the labels in either direction changed thousands of
  node targets. With the registered coordinates there were zero disagreements
  across 853,034 nodes. See [REFERENCE.md](REFERENCE.md) for the counts.

## End-to-end validation

One-epoch fold 0 runs completed for all 14 task and category combinations
on A. On B2R the AC preflight covered 54 of 56 contract entries and 26 of
28 localization entries in fold 0. The remaining two entries in each task
counted as empty predictions. These runs check execution only.

The full 50-epoch CPU verification covered the five A denial-of-service
contract folds. Repeating the command reused all five saved results.
An independent recomputation from the counts reproduced the summary.

| Fold | Files | TP | FP | FN | TN | Training threshold | Buggy-F1 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 16 | 6 | 10 | 0 | 0 | 0.000000 | 54.55% |
| 1 | 13 | 8 | 0 | 0 | 5 | 0.132435 | 100.00% |
| 2 | 25 | 10 | 0 | 0 | 15 | 0.500684 | 100.00% |
| 3 | 23 | 13 | 0 | 0 | 10 | 0.663742 | 100.00% |
| 4 | 15 | 8 | 1 | 1 | 5 | 0.569975 | 88.89% |

Coverage was 92/92. The mean of unrounded fold scores was **88.69%**.
Pooling counts across folds would give 88.24%. Fold 0 had a zero cutoff
from the final training pass. The inclusive comparison classified all
16 held-out files as positive, including all ten clean files. The fold
stays in the mean with its original threshold. No holdout information
was used to revise it. The remaining 135 full fits and GPU execution
have not been verified.

## Troubleshooting

Run `bash "$method/run.sh" verify` to distinguish a checkout problem from
a dependency failure. This check reads only the tracked sources and their
SHA-256 manifest. An incomplete checkout needs the whole method directory
from the same commit as the launcher. A failed work-copy check reports
the conflicting path and leaves the file in place. Preserve any edits
before moving a conflicting copy aside and running setup again. No original
MVD-HG source download is required. Python packages, compiler binaries
and the first B2R data checkout may still need network access.

Run `plan` first if a dataset or split check fails. A missing metadata file
usually means the checkout lacks one of the two sparse path lists. If
a file SHA changes, check line-ending conversion and the source revision.
Do not modify the expected digests. If graph creation was interrupted,
repeat `prepare` for the dataset. Successful graph files can be reused and
failed items are attempted again. A changed failure pattern creates a new
settings digest. Keep the old index with the old reports.

On a CPU with limited memory, set `WORKERS=1 MVD_REF_WORKERS=1` and reduce
`--cache-mb`. For GPU startup errors, check the installed Torch wheel and
the driver. Use `DEVICE=cpu` to reproduce the validation backend. Keep
the reference parser isolated. Installing the legacy Slither version in
the training environment may change imports for other tools.

Recheck both digest sets and the numerical tests after an upstream change.
Keep any future native source-line scores outside the projected node table.
