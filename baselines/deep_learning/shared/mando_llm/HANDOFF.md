# MANDO-LLM handoff

**Planned** · Additional candidate · contract detection and line localization · [Registry](../../../registry.csv)

## Work recorded

The [existing MANDO-LLM package](../../../../mando/README.md) contains graph construction,
models and separate graph and node training entry points. Its documentation records the earlier
moves from `sco_models` to `models` and from `process_graphs` to `graphs`. This directory has
not altered those modules or integrated them with the shared scorer.

## Next verification

1. Identify the upstream revision and record the existing code differences. Check source
   hashes, graph inputs, feature settings and fold assignments before deciding whether any
   prior artifacts can be reused.
2. Verify the graph classifier's file keys and the node classifier's original-line mapping.
   Rerun any comparison whose training and held-out membership differ from the selected
   assignment.

Use one [Benchmark](../../../common/README.md) assignment for both tasks. The [evaluation
policy](../../../evaluation/README.md) uses all eligible files for detection and line-eligible
positives for localization.
