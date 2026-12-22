# Shared baseline datasets

Every method can use [Benchmark](../common/inputs.py) to select examples and
[SourceView](../common/sources.py) to read the verified bytes. The dataset key
is the first directory under `baselines/datasets/`. Never write caches or
predictions into an input directory.

## Dataset A

The Git snapshot under [A/](A/) contains all seven categories. Each path in
`A/<category>/*.sol` corresponds to one registered category and file pair.
The 846 paths represent 750 origins and 743 distinct source byte sequences.
The contract task uses 423 positive and 423 negative examples. The localization
task uses the 423 positives. The shared [split table](../common/a_splits.csv)
retains the published five folds.

| Local input | Source within this repository |
| --- | --- |
| `A/<category>/<name>.sol` | `experiments/ge-sc-data/source_code/<category>/source_files/<name>.sol` at [6381161](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/638116176db44a8ad8e0c5f8d26b709ddfc9837f) |
| `A/metadata/<category>/graph_labels.json` | `data/upstream_mando_llm/graph_detection/<category>_graph_labels.json` at [9c700a1](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/9c700a110f6f18c30aad8483a7e9d8156a8265b2) |
| `A/metadata/<category>/{annotations_original,manifest}.json` | `tests/hcg/reference/public_endpoints_verified_v1/<category>/` at the same revision |

The original metadata paths remain the logical input IDs in report hashes.
The loader reads all 21 JSON files here. No separate checkout of the legacy
trees is needed. The English edition changed 22 source files. This snapshot
keeps the original bytes required by each manifest's `local_sha256`, including
line endings. The [provider](../common/datasets.py) uses the registry to check
category sizes and membership. It leaves the experiment tree intact.

Run this from the repository root in the existing baseline environment to
verify all source files, metadata and split digests without launching a tool.

```bash
python -m baselines.datasets.verify_a
```

## B, B2R and additional datasets

B and B2R still use the [compiled views](../../mandohgt/README.md). The
versioned overlay supplies edited sources. Pinned repositories in
`MANDO_DATA_DIR` supply the others after CRLF normalization. A first fetch
can be large. Keep optional local mirrors outside the tracked A snapshot.

An explicit `--data-root` points to a parent containing
`<dataset>/<category>/<name>`. Populate all required files before using a
mirror. Missing files never fall back to a different view. Every file must
match the registered SHA-256. To add a dataset, register its
[provider and splits](../common/README.md) before adding its snapshot.
