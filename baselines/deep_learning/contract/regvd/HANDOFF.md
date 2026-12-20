# ReGVD handoff

**Planned** · RHDA Table 3 · contract detection · [Registry](../../../registry.csv)

## Work recorded

The [method note](README.md) reserves a file classifier and flags the input limits for review.
No upstream graph builder or classifier has been imported or modified here.

## Next verification

1. Identify the exact source representation and graph construction in the reference
   implementation. Document any Solidity-specific preprocessing, graph size limits and
   discarded tokens.
2. Trace one long input from its original file through every derived example and back to one
   file score. Count a graph construction failure separately from a negative decision.

Use [Benchmark](../../../common/README.md) with task `contract` for both training and held-out
inputs. Preserve the split digest and report [file metrics](../../../evaluation/README.md) over
positives and negatives.
