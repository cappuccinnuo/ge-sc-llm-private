# EA-RGCN handoff

**Planned** · RHDA Table 3 · contract detection · [Registry](../../../registry.csv)

## Work recorded

The [method note](README.md) flags edge definitions and graph readout for verification. This
directory has no vendored operator, graph conversion or reported training result.

## Next verification

1. Recover the edge vocabulary, direction and multiplicity from the selected reference.
   Record which relations survive any conversion to the local graph format.
2. Compare the edge counts and readout on a small hand-checked graph. Verify how multiple
   graph components contribute to one file decision. List every deviation from the reference
   architecture.

Use [Benchmark](../../../common/README.md) with task `contract` for both training and held-out
inputs. Preserve the split digest and report [file metrics](../../../evaluation/README.md) over
positives and negatives.
