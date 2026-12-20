# MVD-HG handoff

**Planned** · RHDA Tables 3 and 5 · contract detection and line localization · [Registry](../../../registry.csv)

## Work recorded

The [method note](README.md) records separate checks for file classification and localization.
No graph builder, model or source mapping has been imported or changed here.

## Next verification

1. Verify the upstream revision, graph schema and prediction units. Determine how the graph
   builder treats several contract definitions inside one source file and how the classifier
   joins them.
2. Trace a multi-line statement and a file with several definitions through the builder.
   Count each file once for detection, deduplicate original-line keys for localization and
   record labels that cannot be projected.

Use one [Benchmark](../../../common/README.md) assignment for both tasks. The [evaluation
policy](../../../evaluation/README.md) uses all eligible files for detection and line-eligible
positives for localization.
