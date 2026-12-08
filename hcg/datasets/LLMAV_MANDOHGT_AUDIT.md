# LLMAV MANDO-HGT consolidated audit

This audit freezes the original LLMAV vetting manifest and uses the two successful Actions runs (47979797534 and 47981342928). All 293 prior R2/R6/R7/R8 exclusions are reconciled, with 162 exact first-pass failures used in the repair run. No original labels or source are changed. Review notes address the original 157 disputed label entries using original source context. They are not full semantic verification.

Repaired files remain separate from the 12 first-pass technical candidates. Syntax repairs are not sufficient to prove historical semantics. Neither the original dataset nor semgraph is merged or modified.

The final workflow validates pinned report hashes, per-contract JSON, immutable source identities and labels, CFG/CG existence, overlay hashes and labelled-line preservation. The output records technical status separately from admission, retaining all R2 contracts on hold.

Before final dataset expansion: perform full semantic adjudication of disputed and historically repaired files, duplicate/label conflict and split-group checks against the current corpus, plus SemGraph graph/line mapping and training smoke tests.
