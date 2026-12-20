# MANDO-HGT handoff

**Planned** · RHDA Tables 3 and 5 · contract detection and line localization · [Registry](../../../registry.csv)

## Work recorded

The [existing reproduction](../../../../mandohgt/README.md) already keeps the authors' code
under [upstream](../../../../mandohgt/upstream/UPSTREAM.md) at
`f791a855cd58b52420c7690200a90a415a449e1c`. Its wrappers pin compilers, rebuild graphs and
distinguish the authors' pooling from differentiable pooling. This directory adds no changes to
that code. The shared adapter has yet to be connected.

## Next verification

1. Reuse the pinned tree and its blob checks. Keep legacy graph construction in
   [build-legacy](../../../envs/build-legacy/README.md). Record the label mode, graph
   version, readout and pooling choice. Keep any SemGraph edge additions in separate
   experiments.
2. Compare the original and shared fold memberships before reusing artifacts. Audit released
   file pooling and projected statement coordinates separately. Report the native node
   diagnostic independently of source-line F1.

Use one [Benchmark](../../../common/README.md) assignment for both tasks. The [evaluation
policy](../../../evaluation/README.md) uses all eligible files for detection and line-eligible
positives for localization.
