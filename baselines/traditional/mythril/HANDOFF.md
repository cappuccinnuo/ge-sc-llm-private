# Mythril handoff

**Planned** · Additional candidate · contract detection · [Registry](../../registry.csv)

## Work recorded

The [Mythril runtime](../../envs/tool-mythril/README.md) is reserved. No analyzer, compiler or
solver combination has been selected here. No tool changes or benchmark runs are recorded.

## Next verification

1. Pin the analyzer, solver and compiler versions together. Document the resource budget and
   supported category mapping before measuring the registered corpora.
2. Verify that a timeout, a compiler rejection and a completed negative each have distinct
   statuses. Preserve the denominator of eligible files when reporting coverage. Record any
   limits on evaluating multiple definitions in one source file.

Use [Benchmark.test_inputs](../../common/README.md) for the held-out contract files, including
negatives. Join category decisions to the [binary scorer](../../evaluation/README.md) and retain
failures in coverage.
