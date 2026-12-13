

#### 2026-10-13 DDG diagnostic addendum and completed v1.1 correctness fixes (modified by Codex)

This entry follows the sealed experiment and diagnostic archive records. Earlier results remain unchanged. For detailed changes, rationale, validation and limitations, see
Sections 16 and 17 of docs/training_changes_2026-10-07.md.

- The previous frozen-weight diagnostics were complete, with 97 tests passed, best checkpoints for 30 paired folds and initial/last states for 7 pilots.
  Zeroing DDG messages flipped 1, 0, 13 and 1 classifications across the four tasks, confirming that DDG messages contribute to the computation.
  These findings cannot establish a consistent net gain. Repeated snippets and annotation context, scalar coverage and redundancy in graph information require separate consideration.
  The old diagnostic directory, historical input_audit/final_drift records and archived data were preserved without rewriting them to match the current HEAD.
- This phase created an isolated working tree at `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` from 359a7f1.
  Changes to existing files were confined to scripts/DFG/projection.py, semantic_cfg.py and __init__.py in that working tree,
  supplemented by targeted tests and audit code. The original application source was unchanged. No commits, pushes or overwrites of the original graphs, weights, plan or seal occurred.
  In the original repository only this handover and training_changes received append-only updates preserving the original byte prefixes.
- Version v1.1 corrected exact comparison of DOT-serialized source and the erroneous selection of direct comment children as if/else bodies.
  Strict AST identity, branching, GEN/KILL and fallback behavior were preserved. Ambiguous serialized strings spanning physical lines are also rejected.
  HGT, the tokenizer, labels, training configuration and the scope of scalar DDG support remained unchanged.
- The four corrected graph sets were saved separately as E2. The original E0/E1 sets remain sealed.

| Task | Original E1 DDG edges | E2 DDG edges | Recovered edges | New canonical relations |
|---|---:|---:|---:|---:|
| Reentrancy / contract | 3363 | 3561 | 198 | 0 |
| Reentrancy / node | 1711 | 1894 | 183 | 2 |
| Access control / contract | 3765 | 4032 | 267 | 0 |
| Access control / node | 2632 | 2836 | 204 | 1 |

- Original nodes, IDs, types, labels, tokens, source mappings and CFG/CG multiedges were identical.
  All original DDG endpoints, canonical relations and semantic facts were retained. Recovery from projection fallback and newly extracted semantic facts were counted separately.
  The comment fix recovered two clean functions. In the node tasks, most of the recovery restored projection of existing facts. Recovered edge counts cannot establish an F1 increase.
- D2 checked 12 cases and 480 sources of training duplicates. Exact mapping to complete functions succeeded for 447. Multiple pragmas explicitly prevented mapping for 33.
  All 918 source byte-span checks and 121 original input SHA checks passed, with explicit bindings among labels, predictions and graph identities.
  In reentrancy (R), the authors labeled buggy_18 node 2706 negative, the public CSV covered it, and all 37 identical training snippets were positive. The authors' rule remains underdetermined.
  In access control (AC), some owner_txorigin cases involve parameters already covered by the DDG. Pure arithmetic misclassifications also have DDG coverage. Missing state dependencies cannot explain all of them.
  The variable map in mapping_write is an array. The link from a permission guard to a sensitive operation represents control dependence and must be distinguished from def–use.
- D3 delivered only a design covering state locations, read/write events, aliases, unknown entry state, call HAVOC, strong and weak updates, and projection interfaces.
  It specified 9 real-function oracle candidates and 5 synthetic cases. Independent human approvals and solc compilation validations both totaled 0.
  A balance read at entry followed by a call and a reset to zero may lack a concrete intraprocedural state def–use relation. Assess its representational value first,
  then decide how to model state, control and access order as separate relations. No state module was implemented and E2/E3 training had not begun.
- In total, 399 distinct tests passed. Logs of the first 18 environment or absolute resource path failures were retained.
  A copy of the existing grammar library with a matching SHA was used. Tests with absolute paths ran in the original directory without relaxing any assertions.
  The original formal archive's read-only reporter confirmed four completed tasks and none pending. For checks of 6217 original assets and new files,
  and the authorized append-only updates to two documents, see protected_before/after and documentation_update in the new directory.
- The new directory in the isolated working tree is
  `scripts/DFG/experiments/audit/ddg_v11_correctness/`.
  Start with the README. Deliverables include D1_FIX_REPORT and the coverage CSV, D2_CONTEXT_REVIEW/CASE_AUDIT,
  and D3_STATE_AWARE_DDG_DESIGN/ORACLE_SPEC/IMPLEMENTATION_PLAN.
  New graphs are stored as E2_contract/E2_node.gpickle under after/reentrancy_author/ and after/access_control_author/.
- Remaining limitations include fallback for unsupported semantics, incomplete label history, pending independent human approval of the oracles and no compilation validation.
  New canonical relations in the node tasks may also increase parameter counts. Validate a small state prototype and actual projection evidence before developing a separate training plan.
  This phase ended with correctness fixes, audits and design. No claim is made of a complete Solidity DDG or improved detection performance.
