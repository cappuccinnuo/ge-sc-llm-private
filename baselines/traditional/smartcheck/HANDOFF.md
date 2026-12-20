# SmartCheck handoff

**Planned** · RHDA Table 3 · contract detection · [Registry](../../registry.csv)

## Work recorded

The [SmartCheck runtime](../../envs/tool-smartcheck/README.md) is reserved. The parser version,
rule set and category mapping are still open. This directory contains no modified upstream code
or measured results.

## Next verification

1. Record the upstream release, license and parser dependencies. Verify parsing on the
   Solidity versions represented in each registered dataset. Keep parser errors distinct from
   successful files with zero matching reports.
2. Define supported categories from the selected rule set. Confirm that multiple matching
   reports in one file produce one decision. Report parse coverage per category before
   interpreting file F1.

Use [Benchmark.test_inputs](../../common/README.md) for the held-out contract files, including
negatives. Join category decisions to the [binary scorer](../../evaluation/README.md) and retain
failures in coverage.
