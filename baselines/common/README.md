# Shared benchmark inputs

Choose a dataset once. Traditional tools and learning methods share one interface.
Run these commands at the repository root in an environment with scikit-learn.

```bash
python3 -m baselines check --dataset A
python3 -m baselines check --dataset B
python3 -m baselines check --dataset B2R
python3 -m baselines check --dataset all
python3 -m baselines inputs --dataset A --category reentrancy --task line --fold 0
```

The last command prints a JSON document with the held-out file list, source
identities, optional compiler versions and assignment digest. It never exports
the test targets. The localization population is conditional on a positive
contract label. Use the contract population to estimate false alarms on clean files.

## Python interface

```python
from baselines.common.inputs import Benchmark

def prepare(dataset, category, task, fold):
    bench = Benchmark(dataset)
    document = bench.split(category, task)
    train = bench.training_examples(category, task, fold)
    test = bench.test_inputs(category, task, fold)
    return document, train, test

document, train, test = prepare("A", "reentrancy", "line", 0)
```

Use the same calls for any registered dataset. Reuse one `Benchmark` across folds.
Training examples pair a source with a binary target or a tuple of distinct,
one-based source lines. Fixed tools only need the input files. The scorer can join
`bench.data.labels[category, source.name]` after predictions are saved. Keep
`dataset`, category, task, fold, source identity and split digest with each run.
Never pass the complete label store to inference. Use names, paths and origins
for retrieval and joins only. They can reveal dataset provenance or class membership
and must stay out of the model features.

The compatibility forms `split(category, task)` and `check --b2r` select B2R.
Use `split(category, task, dataset="A")` or an explicit `Benchmark` for new code.
The five entries under `repeats` are outer folds. The historical internal level
`node` selects the localization file set. Report the actual evaluation unit
separately as described in [evaluation](../evaluation/README.md).

## Populations and paths

Counts are file-category pairs. Localization counts describe eligible positive
files, independent of the number of annotated lines.

| Dataset | Contract | Positive | Eligible for localization | Excluded before evaluation | Snapshot |
| --- | ---: | ---: | ---: | ---: | --- |
| A | 846 | 423 | 423 | 0 | [A](a_splits.csv) |
| B | 1,760 | 881 | 881 | 134 | [B](b_splits.csv) |
| B2R | 3,818 | 1,909 | 1,891 | 0 | [B2R](b2r_splits.csv) |

- **A** uses [the registry](../../hcg/datasets/registry.py), the fixed graph
  labels and original annotations under the verified public reference. Paths
  are relative to the repository. The provider checks the recorded line ranges
  for changed copies. The same clean Wild filename must have the same source
  hash across categories. Category-specific injections keep distinct identities.
- **B and B2R** use [the compiled view](../../mandohgt/dataset_b.py) and its
  source hashes, labels and compiler pins. Paths are relative to an assembled
  view with one directory per category. B excludes the rows rejected by the
  existing compilation manifest before creating splits. B2R keeps 18 positive
  contract rows out of localization according to their eligibility flag.
  Treat tool failures after this point separately from dataset exclusions.

Checks validate repository metadata and splits. They do not assemble corpora
or read every source file. Verify the actual bytes against `source.sha256`
when a runner opens them. Keep each dataset's source view and output directory
separate. An absent compiler pin requires the runner to record its selection.

## Fold policy and extension

By default, use one shuffled five-fold assignment over sorted unique origin IDs in each dataset,
seed 42, without stratification, project grouping or content grouping. Project it
onto each category and task. Each eligible file is held out once. A and B have
new comparison splits. Rerun any model evaluated under an earlier protocol before
comparing scores. B2R retains the [original assignment](../../mandohgt/b2r_folds.py)
and all 14 original digests. The checks compare the complete documents.

`cross_fold_content_groups` counts (category, source SHA-256) pairs present in
multiple outer test folds. Distinct origins can share content. This diagnostic
flags potential train/test overlap and never changes membership.

All baseline families can opt into another global assignment. The protocol and
assignment digest identify a separate comparison. Only the default uses the
frozen CSVs and the B2R reference implementation.

| Protocol | Allocation |
| --- | --- |
| `file_kfold5` | Original random assignment by origin, seed 42 |
| `stratified_kfold5` | Stratify origins by whether any category has a positive label, seed 42 |
| `grouped_kfold5` | Shuffle distinct source SHA-256 groups, seed 42. Identical content stays together. |
| Custom name | Exact JSON mapping from every origin to one integer in 0 through 4 |

Global stratification does not guarantee a fixed positive ratio for each category.
Content grouping does not infer projects or near-duplicate families. For those
experiments, supply the independently prepared origin map. Empty category/task
partitions and missing or duplicate origins are rejected.

```bash
python -m baselines check --dataset all --protocol grouped_kfold5
python -m baselines.traditional.slither --dataset A --protocol stratified_kfold5 --plan
python -m baselines check --dataset A --protocol project_v1 --fold-map projects-a.json
```

In Python use `Benchmark("A", protocol="grouped_kfold5")`. The property
`bench.fold_by_origin` returns a copy of the mapping. For a custom protocol,
pass `Benchmark("A", protocol="project_v1", fold_by_origin=mapping)`.
The existing `split` function accepts the same keywords.

## Dataset providers

To add another dataset, implement one loader returning a
[`Dataset`](datasets.py) from (category, Source, Label) records and hashes of the
input manifests. Supply a stable origin per source and use `lines=None` for
unavailable localization labels. An entire category can be contract-only.
Pass the object to `Benchmark` directly or register the loader in `PROVIDERS`
for the CLI. For a published comparison, freeze category/task counts, fold
sizes and document digests in a reviewed CSV and register it in `SNAPSHOTS`.
Keep corpus paths and label parsing out of method code.
