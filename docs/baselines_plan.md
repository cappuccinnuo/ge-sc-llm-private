# SemGraph baseline comparison plan

The [baseline workspace](../baselines/README.md) branches from
`stage2-4090` at `92992daaf2f62cf881a838bd55ae71f5a9fcf0e0`. Existing
SemGraph, MANDO and benchmark modules are read-only dependencies here.

## Scope

Follow the task grouping in Qu et al., [Fortifying smart contracts through rich
heterogeneous graph semantics and dual attention guards](https://doi.org/10.1016/j.engappai.2026.116074),
section 4.2 and Tables 3 and 5. The [registry](../baselines/registry.csv) separates
the paper's 12 comparators from additional candidates. The paper's scores
apply only to that paper's experimental setup. Select the final comparison set after checking upstream
code, licensing, input requirements, supported categories and result granularity.

## Shared comparison protocol

| Setting | Policy |
| --- | --- |
| Corpus | Select A, B or B2R via the shared input interface. Each has its own metadata and frozen folds. |
| Outer split | `file_kfold5`, shuffled over sorted unique origins, seed 42, no stratification or project grouping |
| Contract | All eligible positive and negative files for the category |
| Localization | Line-eligible positive files for the category, with node and source-line units reported separately |
| Training | One repeat with seed 1 per outer fold for trainable methods |
| Hyperparameters | Start from published settings. Record adaptations and any training-only search budget before scoring |
| Static tools | Reuse identical tool outputs across fold reports. Preserve failures and coverage |
| Hardware | One logical method ID across hosts. Check the environment and record numerical settings per run |

Use the [dataset provider](../baselines/common/README.md) for both families and
tasks. The common protocol introduces new splits for A and B, while B2R keeps
its original 14 split documents. Compare predictions on the same dataset,
revision, population and folds. Earlier scores under different protocols require
a new run. Inspect cross-fold duplicate content before interpreting results.

For [traditional tools](../baselines/traditional/README.md), follow RHDA's
contract comparison and add a separate source-line table where coordinates
and class mappings are defensible. Report graph-node evaluation separately.

## Implementation sequence

1. **Scaffold, complete.** Registry, task and method directories, runtime plans,
   split verification and CPU catalogue tests. No baseline has been trained by this step.
2. **Select the pilot.** Review one upstream paper and implementation. Record
   the commit, license, official task, adaptations and known limits. Define its
   [environment](../baselines/envs/README.md) and validate a small example.
3. **Exercise one category.** Export predictions, check the [evaluation contract](../baselines/evaluation/README.md),
   verify keys and coverage, and compare the scorer against a small known result.
   Keep raw results outside tracked source directories.
4. **Verify the method.** Compare ported code against the upstream implementation
   where possible. Label a paper-based reimplementation and report missing validation.
   Do not infer equivalence from an existing model name or a previous graph variant.
5. **Expand after review.** Record timing and resource use before allocating the
   other categories and methods. Attach reproducible manifests to final reports.
