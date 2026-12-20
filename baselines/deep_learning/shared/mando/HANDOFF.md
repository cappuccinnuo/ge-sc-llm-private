# MANDO handoff

**Planned** · Additional candidate · contract detection and line localization · [Registry](../../../registry.csv)

## Work recorded

This candidate tracks original MANDO. The existing root [mando
package](../../../../mando/README.md) identifies itself as MANDO-LLM. The [MANDO-HGT
reproduction](../../../../mandohgt/README.md) also belongs to a separate method. No original
MANDO adapter or results have been added here.

## Next verification

1. Identify the original release and license. Establish its graph construction, features,
   message passing, readout and prediction units independently of the later variants.
2. Document any reused utilities and verify equivalence on a small example. Trace one file
   decision and one original line label separately before reporting either task.

Use one [Benchmark](../../../common/README.md) assignment for both tasks. The [evaluation
policy](../../../evaluation/README.md) uses all eligible files for detection and line-eligible
positives for localization.
