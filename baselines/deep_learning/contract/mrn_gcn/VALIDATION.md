# MRN-GCN validation record

## What was exercised

These checks used Linux x86-64, CPython 3.12.16 and PyTorch 2.8.0+cpu. They establish graph coverage, training and scoring behavior on the registered corpora. The full 70 fits at 100 epochs, actual CUDA throughput and physical GPU memory recovery remain unmeasured.

| Check | Observation |
| --- | --- |
| Provenance | Matched the 16 files in [upstream.sha256](upstream.sha256) to Git blobs at the [pinned release](https://github.com/coder644/MRN-GCN/tree/bd58475575858d8e238ac8c3ed3e1db5b5f7b256). Audited the published article and the three model and training entry points. |
| Standalone checkout | Tested the standalone launcher against a local Git mirror with the sparse path list, package downloads disabled and the existing CPU Torch installation exposed to a fresh venv. The probe verified setup, tests and split plans. Live GitHub downloads, package mirrors and an AutoDL GPU image still require a connected host. |
| Source and compiler verification | All 4,664 source records passed SHA-256 checks. The pinned compiler sets contain 20 releases for A and 56 for B2R, available locally. |
| Graph preparation | Prepared every registered category. For the full sweep we staged compact solc ASTs locally, then built the same graph caches and reran the public prepare command. Independent cold runs of the A and B2R front-running category exercised the direct compiler path. The fresh B2R index matched the staged index byte for byte. |
| Unit and integration tests | 26 CPU tests passed. These include graph fixtures, dense versus sparse propagation, checkpoint gradients, disjoint batches, held-out label flips, OOV behavior, failure scoring, altered caches, resume and portable replay. Scheduler tests simulate changing GPU memory and CUDA OOM. |
| All 14 dataset/category combinations | For each fold-0 smoke test, six actual training files and three actual held-out files with small graphs passed a training step and inference. Separately, six A reentrancy training files completed 100 optimization steps over 100 epochs and yielded three test probabilities. |
| Real five-fold diagnostic | The entire A denial-of-service category used one epoch per fold on CPU, with two concurrent workers after the first fold. All 92 held-out files were scored once. The run passed check, export and archive verification. This short diagnostic does not estimate paper-budget performance. |
| Full reporting matrix | A temporary test harness substituted deterministic probabilities for training on all 70 folds. Independently recomputed positive F1 from per-file decisions and verified two 35-fold archives. These simulated outputs were discarded. |

Reproduce the commands via [HANDOFF.md](HANDOFF.md). The launcher uses one small smoke test before training. Run `bash "$m/run.sh" smoke` after preparing both datasets for all 14 checks.

## Overlaps

Run `bash "$m/run.sh" audit` after preparing both datasets. Each count is a **held-out category/file pair** with at least one match in the training partition of its own fold and category. The graph hash includes the ordered functions, node symbols, typed and positioned edges and call adjacency, before fold-specific integer encoding. It excludes source hashes and labels. Matching here requires identical serialized graphs. Isomorphic graphs with different vertex order may go undetected.

| Category | A files | Same source | Same graph | Opposite label on same graph | B2R files | Same source | Same graph | Opposite label on same graph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AC | 114 | 2 | 8 | 0 | 304 | 4 | 28 | 0 |
| AR | 120 | 2 | 10 | 0 | 1,464 | 4 | 406 | 191 |
| DoS | 92 | 2 | 8 | 0 | 508 | 9 | 20 | 0 |
| FR | 88 | 2 | 12 | 0 | 242 | 6 | 11 | 0 |
| RE | 142 | 2 | 23 | 0 | 378 | 4 | 13 | 0 |
| TM | 100 | 2 | 12 | 0 | 504 | 2 | 31 | 2 |
| UL | 190 | 2 | 38 | 0 | 418 | 0 | 17 | 0 |
| **Total** | **846** | **14** | **111** | **0** | **3,818** | **29** | **526** | **193** |

All files had graphs. A used 743 distinct source/compiler keys and B2R used 2,545. There were zero conflicting labels for identical source bytes within the checked category/fold comparisons. Different sources can map to identical typed graphs when identifier names, literals or other details are normalized away. In particular, two identical inputs with opposing targets cannot both be classified correctly by one deterministic model. A collision does not establish that the ground truth is wrong. Counts overlap and must not be added together.

Shared folds keep the same origin on one side of a split, but separate origins can represent identical bytes. The 14 and 29 source matches remain in the benchmark to keep membership consistent with the comparison methods. Do not describe the benchmark as clone-disjoint. A content-grouped split would require a separately registered comparison for all methods.

## Training boundary

Graph preparation uses source metadata and verified bytes. Each worker receives training targets and held-out input IDs. The scorer joins test labels only after predictions have been saved. The separate overlap audit can read labels for conflict counting and has no training output. [The label-flip regression](tests/test_pipeline.py) uses the real A access-control fold 0 with small synthetic graphs. It inverts every held-out label and requires the entire fit audit and every probability to remain exactly equal on CPU. This test covers the supervision boundary. It cannot exclude every possible source artifact or near duplicate.
