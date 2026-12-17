"""SemGraph Stage 2: dependency-aware semantic features, a corrected joint student and
training-only teacher supervision (``docs/semgraph_stage2_plan.md``).

Layers, each in its own module:

* ``extract``  (build environment, Python 3.8 + Slither 0.8.0): one strict parse per source
  file; Stage 1 facts plus what the graphs do not keep (byte spans, SlithIR operation kinds,
  local variable types, declared names). Cached per file content.
* ``n1``, ``edges`` (any Python): the deterministic operation bits of a node (N1,
  ``ir-bits-v1``) and the attributes of an existing edge (R, ``edge-attrs-v2``).
* ``normalize``, ``units`` (any Python): identifier normalisation with a byte-offset map, and
  the text unit (function, modifier or declaration) and span of every node, for N2.
* ``store``: the versioned feature store of one graph (aligned with its node order).
* ``n2`` (training environment): frozen GraphCodeBERT states pooled over statement spans.
* ``model``, ``local``, ``losses``, ``train``: the student and its training.
* ``metrics``: source-specific, threshold-free and per-file evaluation, baselines, statistics.
* ``teacher``: the supervision schema, candidate uses, visibility, rule and LLM teachers.

Nothing here changes a Stage 1 graph, run id or result.
"""
