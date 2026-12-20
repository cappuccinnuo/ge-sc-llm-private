# MRN-GCN handoff

**Planned** · RHDA Table 3 · contract detection · [Registry](../../../registry.csv)

## Work recorded

The [method note](README.md) records the open questions about relation handling and file
aggregation. No relation encoder, readout or reproduction run has been added here.

## Next verification

1. Identify the relation types and how the reference model combines them. Record the label
   unit and whether the input can represent several contract definitions in one file.
2. Check one multi-definition example. Verify the mapping from definitions to the source
   identity and confirm each eligible file contributes exactly once after aggregation.

Use [Benchmark](../../../common/README.md) with task `contract` for both training and held-out
inputs. Preserve the split digest and report [file metrics](../../../evaluation/README.md) over
positives and negatives.
