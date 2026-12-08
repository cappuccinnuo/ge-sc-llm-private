# LLMAV MANDO-HGT exclusion recheck

This isolated audit retains the LLMAV v1 manifest and original Dataset A/B composition. It rechecks the 135 R6, 14 R7, 10 R8 and 134 R2 records (293 distinct manifest records) at the pinned LLMAV revision. R6's legacy Tree-sitter gate is not used. The actual baseline is Slither 0.8.0, crytic-compile 0.2.0 and the unchanged MANDO-HGT CFG/CG generators in the Python 3.8 environment.

Run evidence: every input hash and original CSV label is checked; every attempted compiler is recorded; the upstream graph checker runs separately for each file. A successful result requires nonempty CFG and CG; all target label coordinates are compared with CFG source lines. Original lines and annotations remain unchanged except recorded non-label compiler pragmas or the specifically justified NatSpec-only repair. Outside-pragma compilation remains a semantic-review candidate. The original repair module is reused, including its bounded version search. No new Slither version, generator patch, or unverified source rewrite is silently adopted.

R2's coordinate and contextual evidence is generated separately from the technical verdict. A successful graph does not prove a vulnerability label correct. All R2 cases remain pending independent semantic adjudication; neither a lexical cue nor a graph hit is sufficient. Duplicate/source failures R1/R3/R4/R5 are not admitted. Final merging, cross-dataset overlap revalidation, near-duplicate regrouping, and full SemGraph validation are outside this per-file audit.

The workflow writes per-contract JSON, an aggregate JSON/Markdown report, and repaired overlays to an Actions artifact; the tracked manifest and source branch are unchanged. The run is not a training job. Errors or timeouts are not counted as successes.
