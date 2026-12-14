
# D2/D3 context audit and state-dependence design

Modified by Codex on 2026-10-13 in the worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.

Once `D1_REGRESSION_RESULTS.json` recorded a status of `passed`, D2 ran in this directory. We accessed the archived author graphs, predictions, labels and training splits in read-only mode. The v1.1 exact Projector verified source identity. We excluded the repaired E2 edges from the archived E1 coverage and scores. We performed no training or Solidity compilation and did not implement the state DDG.

The audit covered 12 cases and 480 exact matches in the fixed training files. We mapped 447 matches to full functions and conservatively recorded 33 as unmapped because of multiple pragma directives. All 918 original byte-span checks and 121 input digest checks passed. The audit tools passed 13 tests.

- `D2_CONTEXT_REVIEW.md` presents the findings, full functions and evidence grades.
- `D2_LABEL_AMBIGUITY.md` documents discrepancies between public CSV/SmartBugs annotations and author graph labels. Automatic relabeling is prohibited.
- `results/D2_CASE_AUDIT.csv` covers state reads and writes, permissions and modifiers, missing semantics and manual review requirements.
- `results/D2_TRAIN_DUPLICATES.json` records matching training files, original node IDs, source SHA digests, labels and full functions.
- `results/D2_CASE_EVIDENCE.json` and `D3_SOURCE_CONTEXTS.json` provide the complete evidence for exact matches.
- `D2_FINAL_VALIDATION.json` records final verification of original inputs, byte spans and tests.
- `D3_STATE_AWARE_DDG_DESIGN.md` gives recommendations and interfaces for locations, aliasing, strong and weak KILL behavior, unknown entry state and call-induced invalidation.
- `D3_ORACLE_SPEC.md` and `D3_ORACLE_CANDIDATES.json` contain 9 candidates from real source code and 5 synthetic specifications, with 0 independent approvals and 0 compilation checks.
- `D3_IMPLEMENTATION_PLAN.md` specifies future acceptance criteria by stage and the E0/E1/E2/E3/E4 ablation design. These experiments were not run in this phase.

Execution record

1. python -B -m scripts.DFG.experiments.audit.ddg_v11_correctness.context_design.context_audit --d1-gate scripts/DFG/experiments/audit/ddg_v11_correctness/D1_REGRESSION_RESULTS.json
2. python -B -m scripts.DFG.experiments.audit.ddg_v11_correctness.context_design.render_context
3. python -B -m scripts.DFG.experiments.audit.ddg_v11_correctness.context_design.render_oracles
4. python -B -m scripts.DFG.experiments.audit.ddg_v11_correctness.context_design.finalize_context

We used the existing `mando` Python environment with `TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64` and `PYTHONDONTWRITEBYTECODE=1`. These generators refuse to overwrite existing primary results. Use a new isolated output version for any rerun and retain previous records. The D2/D3 documents at the root are delivery copies of the final documents here, with links adjusted.

The audit establishes neither labeling errors nor a guaranteed F1 improvement from state augmentation. It also does not establish a complete Solidity DDG or exact EVM storage slots. Before deciding whether to implement or train, manually review the oracle candidates and assess how much additional information can be projected on a small sample.
