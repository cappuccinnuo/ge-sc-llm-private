# GraphSAGE handoff

**Planned** · RHDA Table 5 · line localization · [Registry](../../../registry.csv)

## Work recorded

The [control plan](../README.md) identifies neighbor sampling as the main audit point. This
directory contains no sampler, aggregator or training run.

## Next verification

1. Document the aggregator, fanout, sampling seed and inference policy. Share the graph
   conversion, features and scored nodes with the other controls.
2. Check that local batch indices map back to unique original nodes. Exclude context-only
   neighbors from the count of scored nodes and verify complete held-out coverage across
   batches before line projection.

Use the [line folds](../../../common/README.md) for eligible positive files. Keep node
diagnostics separate from [one-based source-line scores](../../../evaluation/README.md). Record
the shared graph and split digests.
