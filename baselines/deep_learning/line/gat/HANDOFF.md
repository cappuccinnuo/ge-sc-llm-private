# GAT handoff

**Planned** · RHDA Table 5 · line localization · [Registry](../../../registry.csv)

## Work recorded

The [control plan](../README.md) calls for documenting graph direction and attention. No
attention implementation or training run has been added here.

## Next verification

1. Use the same converted graph, features and label mapping as the other controls. Record the
   number of heads, head merge rule, incoming edge convention and self-loop policy.
2. Check a small graph with asymmetric edges. Verify attention is aggregated at the intended
   destination and that the final output has one prediction per scored node before line
   projection.

Use the [line folds](../../../common/README.md) for eligible positive files. Keep node
diagnostics separate from [one-based source-line scores](../../../evaluation/README.md). Record
the shared graph and split digests.
