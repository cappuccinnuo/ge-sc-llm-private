# B2R baseline comparisons

This branch organizes the SemGraph comparison by **method family** and **evaluation task**.
It includes the catalogue, method directories and split checks. All new adapters are at
the planning stage. The [implementation plan](../docs/baselines_plan.md) describes the next steps.

## Find a method

| Method family | Contract detection | Line localization |
| --- | --- | --- |
| [Traditional analysis](traditional/README.md) | Slither, SmartCheck | No traditional rows in RHDA Table 5 |
| [Deep learning](deep_learning/README.md) | [SaferSC, ReGVD, EA-RGCN, MRN-GCN](deep_learning/contract/README.md) and [MANDO-HGT, MVD-HG](deep_learning/shared/README.md) | [GCN, GAT, GraphSAGE, GGNN](deep_learning/line/README.md) and [MANDO-HGT, MVD-HG](deep_learning/shared/README.md) |

The [registry](registry.csv) follows [RHDA](https://doi.org/10.1016/j.engappai.2026.116074),
section 4.2 and Tables 3 and 5. The tables have 8 and 6 comparator rows with 2 methods
in common, giving 12 distinct comparison methods. The paper's own model and four additional
B2R candidates have a separate scope. See the [task definitions](evaluation/README.md)
before interpreting a paper's use of the term "line-level".

## Inspect the catalogue

Run these commands from the repository root with Python 3.8 or later.
Listing, the structural check and the unit tests use the standard library only.

```bash
python3 -m baselines list --scope rhda --task contract
python3 -m baselines list --scope rhda --task line
python3 -m baselines list --family deep_learning --task contract
python3 -m baselines list --scope candidate
python3 -m baselines check
python3 -m unittest discover -s baselines/tests -v
```

For an input check, use an environment with scikit-learn and the two checked-in B2R manifests.

```bash
python3 -m baselines check --b2r
```

The check reads the existing [split provider](../mandohgt/b2r_folds.py) and verifies all
14 category/task documents against the [frozen digests](common/b2r_splits.csv).
It requires no source downloads, CUDA, Docker or installed detectors.

## Register a method

1. Add one row to [registry.csv](registry.csv). Use `traditional` or `deep_learning`.
   The `contract` and `line` flags specify comparison slots. A `no` records an omitted slot,
   without making a claim about other capabilities of the tool.
2. Set `scope=rhda` only for the paper's comparator rows. Use `candidate` for additions.
   Keep the ID stable and give a dual-task model a single directory under `deep_learning/shared/`.
3. Add the method README with the upstream reference, scope and adaptation checks.
   Point to [environment profiles](envs/README.md) for preparation and execution as appropriate.
   A blank field leaves that stage unassigned. Profiles are provisional until tested.
4. Run the checks above. Update `planned` to `in_progress`, `blocked` or `verified`
   as evidence becomes available. Document task-specific coverage even for a verified method.

See [shared inputs](common/README.md) and [evaluation](evaluation/README.md) for the boundary
between methods and the benchmark.
