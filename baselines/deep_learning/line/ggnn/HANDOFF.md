# GGNN handoff

**Planned** · RHDA Table 5 · line localization · [Registry](../../../registry.csv)

## Work recorded

The [control plan](../README.md) identifies recurrent propagation as the main audit point. This
directory contains no implemented propagation loop or trained model.

## Next verification

1. Record the propagation step count, initial node state and handling of relation types after
   graph conversion. Use the same evaluation population as the other controls.
2. Check a one-step update against a small graph with known node order. Verify that
   processing one file cannot carry hidden state into the next and that each scored node
   retains its source reference.

Use the [line folds](../../../common/README.md) for eligible positive files. Keep node
diagnostics separate from [one-based source-line scores](../../../evaluation/README.md). Record
the shared graph and split digests.
