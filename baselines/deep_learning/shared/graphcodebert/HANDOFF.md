# GraphCodeBERT handoff

**Planned** · Additional candidate · contract detection and line localization · [Registry](../../../registry.csv)

## Work recorded

The [candidate plan](../README.md) reserves a standalone encoder comparison. Neither task head
has been implemented here. A run using GraphCodeBERT as a feature source for another model would
answer a different question.

## Next verification

1. Pin the encoder and tokenizer revisions. Describe the file and line heads as project
   adaptations. Record the input representation, token limit, window overlap and pooling
   rules.
2. Verify offsets against a source containing multi-line tokens and a long input with
   overlapping windows. Record uncovered lines and prevent duplicated windows from increasing
   a file's weight.

Use one [Benchmark](../../../common/README.md) assignment for both tasks. The [evaluation
policy](../../../evaluation/README.md) uses all eligible files for detection and line-eligible
positives for localization.
