# SaferSC handoff

**Planned** · RHDA Table 3 · contract detection · [Registry](../../../registry.csv)

## Work recorded

The [method note](README.md) identifies tokenization and label granularity as open questions. No
tokenizer, weights, sequence adapter or run has been added to this directory.

## Next verification

1. Check the reference tokenizer, token limit and label unit. Record how a long file produces
   one or more sequences, including how truncation affects input coverage.
2. Split by origin before creating sequences. Check that every sequence in a multi-window
   example stays in the same fold and that its windows yield a single file decision under a
   documented aggregation rule.

Use [Benchmark](../../../common/README.md) with task `contract` for both training and held-out
inputs. Preserve the split digest and report [file metrics](../../../evaluation/README.md) over
positives and negatives.
