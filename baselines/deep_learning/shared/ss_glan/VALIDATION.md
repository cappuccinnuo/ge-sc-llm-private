# Validation record

The checks below concern the adapter on the fixed benchmarks. Full 100-epoch
five-fold performance measurements require the separate `run` step. The
execution checks used Linux x86-64 and CPU. CUDA was not exercised here.

## Build and split checks

Installed the two managed environments with Python 3.8.20 and 3.12.16,
PyTorch 2.8.0+cpu and Transformers 4.41.2. Tested the sparse checkout
listed in [checkout.paths](checkout.paths). Both dataset plans match the
frozen splits for every category and both tasks. The repository catalogue
tests and `python -m baselines check --dataset all` also passed.

The existing split check reports 7 category/content groups in A and 14 in
B2R appearing across folds. The frozen protocol assigns by origin. All
memberships are preserved for comparison with the previous baselines.
The default PCA is fitted on the full category, as in the paper's main results,
so it also sees held-out rows. `--pca train` prevents that but cannot eliminate
identical content already present in the frozen partitions. The smoke and
five-fold checks recorded below predate the option and used training-only PCA.

## Structural coverage

| Check | A | B2R |
| --- | ---: | ---: |
| Verified compiler releases | 20 | 56 |
| File/category entries | 846 | 3,818 |
| Distinct source and compiler inputs | 743 | 2,545 |
| SS-GLAN nodes across distinct inputs | 186,099 | 825,533 |
| Directed edges before adding self-loops | 159,417 | 749,287 |
| Failed graph builds | 0 | 0 |
| Frozen V0 nodes across localization entries | 120,597 | 732,437 |
| V0 node labels requiring correction | 0 | 0 |

The SS-GLAN counts deduplicate graph construction. The V0 counts retain all
file/category entries and every repeated node in the localization population.
The two populations serve different purposes. Only the V0 nodes contribute
to the primary localization score.

The reference grid tests also place deterministic flags on the first and
last retained rows and a changing subset of interior rows, independently
of the annotations. For all 70 held-out localization partitions, direct
one-based enumeration matched the scorer's TP, FP, FN and TN for every
unit. This exercises positive decisions, interior matches and duplicate
nodes in addition to the all-negative replay performed by `graphs`.
The flags are synthetic and are never saved as model outputs.

## Line-coordinate audit

All counts use distinct one-based annotations within each file/category entry.
The tests read the SHA-checked benchmark bytes. They verify the inverse map
for every retained annotation. Every localization file has at least one
retained positive line.

| Localization population | A | B2R |
| --- | ---: | ---: |
| File/category entries | 423 | 1,891 |
| Physical rows | 140,265 | 601,032 |
| Retained native positions | 99,290 | 408,926 |
| Annotated physical rows | 52,136 | 68,481 |
| Native positive positions | 46,661 | 61,987 |
| Removed blank annotations | 4,801 | 5,684 |
| Removed standalone line-comment annotations | 674 | 810 |
| Files with removed annotations | 176 | 213 |

| Category | A removed | B2R removed | Shared source bytes with release, A | Shared source bytes with release, B2R |
| --- | ---: | ---: | ---: | ---: |
| AC | 52 | 52 | 108 | 34 |
| AR | 560 | 592 | 120 | 47 |
| DoS | 265 | 320 | 92 | 40 |
| FR | 3,918 | 4,708 | 88 | 40 |
| RE | 676 | 814 | 142 | 42 |
| TM | 2 | 4 | 100 | 45 |
| UL | 2 | 4 | 188 | 45 |
| **Total** | **5,475** | **6,494** | **838** | **293** |

The source intersection requires identical category, name and raw Git blob
identity. The totals in the last two columns include the contract population
and count shared sources in each dataset independently. Checked all 14 upstream
`all.json` and `preprocess_all.json` payloads against their Git LFS sizes and
SHA-256 values. Applying the adapter's mapping to the authors' original labels
recovered the released binary clean-line positions in all 838 and 293 matching
entries. The actual benchmark labels yielded the same file decisions for every
match. Native line target sets agreed on 835 of 838 A and 291 of 293 B2R entries.

| Benchmark difference from author labels | Physical positions | One-based retained positions |
| --- | --- | --- |
| A and B2R, AR `buggy_1.sol` | Add 43, 57, 81, 96, 121, 189 | Add 15, 23, 40, 53, 71, 133 |
| A and B2R, AR `buggy_17.sol` | Remove 261 | Remove 212 |
| A, UL `0xf70d589d76eebdd7c12cc5eec99f8f6fa4233b9e.sol` | Benchmark 44, release 45 | Benchmark 31, release 32 |

Keep the benchmark annotations. Reusing release labels or shifting every
file by one would alter correct cases. The original block-first regex can
misread `//***` and delimiters in strings. A token-aware pass changes the
physical row map on 7 A and 22 B2R file/category entries relative to that
regex, including a TM annotation at physical row 328 of
`llmav_sbr_0x1f9e3a06574cb24a0c447b07a0a2c84988a16a10.sol`.
Compare maps as well as lengths.

## Syntax, graph and numerical checks

- Checked all seven published `typeList.json` LFS payloads. Across A, 794 of
  846 files matched all row type multisets. Of the 845 files with equal row
  counts, 162,856 of 163,181 rows matched exactly. Alternative compatible
  compiler versions reproduced 313 of the 325 differences. The last 12
  came from JavaScript code-unit indexing on UTF-8 source in FR
  `0x31bf557a518aa5610bf89f68c29e4d51985cc370.sol`. The adapter uses the
  benchmark compiler and byte offsets throughout. The remaining AC file
  `buggy_17.sol` has 267 clean rows in A and 268 in the release. Benchmark
  row 170 spans the text of release rows 170 and 171.
- The A AC fixture `phishable.sol` matched the author's nine graph nodes,
  all six directed edges and the AST multiset hash. Checked B2R composed
  inputs, including six examples with 16–27 import-edit rows each. Tests cover
  CRLF, UTF-8, literals, repeated text, EOF, duplicate edges, foreign IDs,
  interior rows of V0 spans and multiple reference nodes on a single row.
- Verified the full FastText English binary hash. Reconstructed the table
  from the published vocabulary, subword IDs and memory-mapped input rows.
  A second export with FastText 0.9.3 C++ word-vector arithmetic and on-demand
  matrix reads matched all 56 serialized vectors byte for byte.
- Fitted the default full-category PCA on the authors' released line vectors for
  AC, DoS and TM and compared it with their released PCA files. Row counts
  matched (19,986, 20,637 and 20,942) and every projected value agreed within
  2e-11, signs included. One-epoch A/DoS contract fits ran with both `--pca`
  settings on 20,637 and 17,774 fitted rows.
- Recomputed 16 actual A rows individually via the upstream CodeBERT
  tokenization and hidden-state mean. Maximum absolute difference from the
  cached batched vectors was 3.34e-6. A 1,286-token row from A produced
  one finite 768-dimensional vector after windowing.
- Compared the local Torch GAT operations against DGL 2.1.0 on CPU with
  Torch 2.8.0, bypassing the unused GraphBolt import. The two-file fixture
  has padding, a parallel edge and an isolated node. Model initializations and
  evaluation logits matched exactly. Maximum absolute gradient differences
  for line and contract heads were 5.96e-7 and 1.04e-7 at width 600, and
  7.45e-7 and 1.04e-7 at width 640. The heads have 22,725,002 and 25,776,002
  trainable parameters respectively at widths 600 and 640.
- The real A access-control smoke used all 90 training and 24 held-out file
  examples and all 46 training and 11 held-out localization examples of fold
  zero. Both 600-wide models completed one epoch with batch size four on CPU.
  The second invocation replayed both folds and reproduced the saved metrics.
  Smoke outputs are deliberately excluded from comparison tables.
- Ran 28 additional one-epoch checks on small subsets of the actual first
  folds, covering both tasks in every category and dataset. For each
  localization probe, training files supplied at least 300 rows for PCA
  and a separate held-out file tested row counts. Each contract probe added
  one negative training and one negative test example. Verified fold
  membership, finite predictions and one output per file or retained row.
  These probes used the real mixed graphs, frozen CodeBERT, FastText and
  unmodified 600-wide classifier definitions.

## Five-fold report check

Ran all five A access-control localization folds for one epoch each using
the complete eligible set. Independently enumerated positives and negatives
from the saved test probabilities, row maps, annotations and V0 spans.
The 57 held-out entries covered 11,058 native rows, 15,732 physical rows and
13,014 reference nodes. All 15 fold confusion matrices and all six CSV rows
matched the independent calculation, including macro-F1, native accuracy,
equal-fold means and pooled metrics. A regression test checks byte-identical
CSV output when fold JSON is reloaded with sorted keys.

To repeat this short check after preparing A, run the following command
twice from the repository root. The second invocation should report five
`REPLAY_OK` lines. Keep this one-epoch report separate from the 100-epoch
comparison. Its configuration has a different digest.

```bash
bash baselines/deep_learning/shared/ss_glan/run.sh run A \
    --category access_control --task line --epochs 1
```

## One-GPU launcher checks on a CPU host

The standalone launcher fetched a pinned sparse checkout from a local Git
mirror, reused verified source and compiler caches, and completed `probe`
with the CPU interpreters and pinned CodeBERT files. Both dataset plans
passed. A access control prepared 113 distinct graphs and ran the first
fold for both tasks. A separate launch with an invalid concurrency value
stopped with an error. The workspace lock rejected a second writer.

Ran all five A access control line folds with two CPU processes, width 600,
batch size 4, full PCA and one epoch. Repeating with one process produced
five `REPLAY_OK` messages. The independent serial smoke test for fold zero
used a different CPU thread count. Its three sets of scores and its PCA
record agreed with the parallel fit. The maximum absolute difference in
probabilities was below 3.5e-7. A smaller fixed-thread test timed real
training with one and two workers and matched the serial predictions exactly.
Enable that test with `SS_GLAN_TEST_SPAWN=1` when running `run.sh test`.

The scheduler tests also check memory limits and a simulated worker memory
failure. The archive regression test combines real split membership with
synthetic predictions and scores. It checks the two CSVs and all 140 fold
records, then verifies rejection of a damaged prediction file. These tests
provide no full-run performance estimate. The PRO 6000 still needs the
on-device CUDA probes and the full training run.

## Repeating checks

Run `verify`, `setup`, `test` and both `plan` commands as documented in the
[README](README.md). Run `graphs` on each dataset, then `test` again to include
the downloaded B2R sources, A graph fixture and both full reference grids.
The DGL parity test is optional
and can be enabled with `SS_GLAN_DGL_PARITY=1` in a compatible DGL environment.
Tests also perturb held-out embeddings to verify training-only PCA, check that
the default PCA covers the whole category, keep both scopes in separate runs, reject
missing and foreign predictions, check masked means, corrupt a cache entry,
and validate single-fold resume and equal-fold versus pooled reporting.
