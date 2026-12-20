# RHDA handoff

**Planned** · Additional candidate · contract detection and line localization · [Registry](../../../registry.csv)

## Work recorded

The [comparison plan](../../../../docs/baselines_plan.md) uses RHDA Tables 3 and 5 to organize
the other methods. RHDA's own model has a separate candidate entry. No runtime has been assigned
and no upstream code has been adapted here.

## Next verification

1. Establish which upstream code, model settings and data artifacts are available. Record the
   exact source or the paper sections used for reconstruction, including any assumptions
   about graph relations and attention.
2. Compare the published split, negative sampling and prediction units with the selected
   benchmark. Document differences for each task and label any paper-based reconstruction
   explicitly.

Use one [Benchmark](../../../common/README.md) assignment for both tasks. The [evaluation
policy](../../../evaluation/README.md) uses all eligible files for detection and line-eligible
positives for localization.
