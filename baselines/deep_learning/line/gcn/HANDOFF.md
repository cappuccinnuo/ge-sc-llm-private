# GCN handoff

**Planned** · RHDA Table 5 · line localization · [Registry](../../../registry.csv)

## Work recorded

The [control plan](../README.md) identifies adjacency normalization as the GCN-specific check.
No conversion code, convolution layer or training results are present here.

## Next verification

1. Agree on a homogeneous graph conversion with the other three controls. Document whether
   parallel edges are merged, when self-loops are added and which degree convention defines
   the normalized adjacency.
2. Check a small directed graph with an isolated node. Verify node order, normalized weights
   and source references before projecting predictions. Keep unlabeled graph nodes distinct
   from unrepresented annotated lines.

Use the [line folds](../../../common/README.md) for eligible positive files. Keep node
diagnostics separate from [one-based source-line scores](../../../evaluation/README.md). Record
the shared graph and split digests.
