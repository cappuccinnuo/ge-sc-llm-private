# DDG v1.1 correctness fixes, context review and state-dependence design

Modified by Codex on 2026-10-13. Version `ddg-v1.1-correctness-fix`.

## Directories and revisions

- Original archived repository, `/home/zhao/SmartContract/ge-sc-llm`.
- Isolated development worktree, `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.
- Both started at HEAD `359a7f13d94fb2c7d8d5d4656d76a94a967e10e4`.
- The archived model training revision remains `646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc`.
- No commits, pushes, dependency updates or compiler downloads occurred. The original application source was never switched to v1.1.
- In the original repository, we appended records only to HANDOVER and training_changes as requested, preserving the original byte prefixes. Code fixes were confined to the isolated worktree. Previous graphs, checkpoints, plans, seals and diagnostic reports remained unchanged.

## Reader’s guide

| Deliverable | Contents |
|---|---|
| D1_FIX_REPORT.md | Two defect corrections, coverage recovery, regression testing and limitations |
| D1_CHANGED_FILES.md | Locations of core and test changes |
| D1_COVERAGE_BEFORE_AFTER.csv | Before-and-after statistics for four tasks |
| D1_REGRESSION_RESULTS.json | Acceptance record confirming that D1 passed and D2 could proceed |
| D1_PROVENANCE.json | New graphs, original inputs, code versions and SHA digests |
| D1_RECOVERY_ATTRIBUTION.json | Fact-level explanation for the recovery of each new edge |
| D1_FUNCTION_CHANGES.json | Changes in function analysis and projection status |
| context_design/D2_CONTEXT_REVIEW.md | Context of actual functions and limits of semantic interpretation |
| context_design/D2_LABEL_AMBIGUITY.md | Author labels, public annotations and ambiguities in repeated local snippets |
| context_design/results/D2_CASE_AUDIT.csv | Exact identities and review records for individual cases |
| context_design/results/D2_CASE_EVIDENCE.json | Full functions, original nodes and original label evidence |
| context_design/results/D2_TRAIN_DUPLICATES.json | Files, original IDs and source code for training matches |
| context_design/D3_STATE_AWARE_DDG_DESIGN.md | Specifications for state locations, events, aliasing and relation semantics |
| context_design/D3_ORACLE_SPEC.md | Positive and negative examples awaiting independent manual review, without vulnerability certification |
| context_design/D3_IMPLEMENTATION_PLAN.md | Proposed modules, tests and experiments deferred to future work |
| protected_before.json / protected_after.json | Verification of original asset preservation and authorized documentation additions |

## Completed and deferred work

D1 implemented the fixes and regenerated four enhanced graphs. D2 reviewed cases without relabeling them. D3 covered only the design, interfaces and oracle specifications. There was no Dataset A model training, no new F1 score and no state-aware implementation. The original E0/E1 remain unchanged. E2 denotes the new graphs. No E2 results are claimed.

New graph locations
`after/reentrancy_author/E2_contract.gpickle`, `E2_node.gpickle`.
`after/access_control_author/E2_contract.gpickle`, `E2_node.gpickle`.

E0 directly references the fixed inputs in the original manifest without reserialization. The DDG metadata version and evidence indices in E2 may differ, while the existing endpoints, canonical tuples and semantic facts are preserved. Additional canonical tuples in the node graphs may change the number of model parameters in future runs. Never present previous checkpoints as results of training on new graphs or modify the previous seal for this purpose.

## Runtime environment and test commands

The Python executable was `/home/zhao/miniconda3/envs/mando/bin/python`. The environment retained Python 3.7, PyTorch 1.8 and DGL 0.6.1. The grammar library was a copy of the original local library with the same SHA digest. No solc compilation took place.

Commands run from the isolated worktree
~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export OMP_NUM_THREADS=2
export MKL_NUM_THREADS=2

python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests scripts/DFG/experiments/tests tests \
  scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/test_context_audit.py \
  -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'

python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/audit/ddg_v11_correctness/test_audit_guards.py
~~~

The assertion tied to resources at the original absolute path must run in the original directory. The test and formal implementation remain unchanged.
~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/tests/test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs
~~~

After D2 added 3 integrity tests, the first test command above would exceed the initial count of 389 by 3. Refer to the corresponding JSON/log records for the exact commands and outputs of each run. All tests and expectations were retained when addressing the absolute-path dependency.

## Graph construction audit and D2 execution record

`coverage_rebuild.py --repo <original-directory> --stage before` replayed the archived version.
`--repo <new-worktree> --stage after` generated the corrected graphs.
Next, `finalize_d1.py` verified the results and produced the D1 acceptance record.
`context_design/context_audit.py --d1-gate <D1_REGRESSION_RESULTS.json>` executed D2.

These commands refuse to overwrite existing output. Preserve the current evidence. For future regeneration, use a new versioned audit directory and retain the current input and code digests. Records include failed D1 attempts, explanations of test environment corrections and logs from before and after the changes.

## Necessary adjustments to the template

1. An isolated worktree protected the original code and archived assets. In the original root, only the two historical documents explicitly requested by the user received additions.
2. In addition to exact pydot matching, the fix rejects ambiguous multiline strings to prevent acceptance of spurious matches.
3. Local asset tests and absolute-path tests ran separately. Historical resource paths and seals remain unchanged.
4. Function support rates, extracted facts, projected facts and final edges are reported separately. Correcting defects establishes no claim of complete data-dependence support.
5. D2 distinguishes the state variable `owner` from the parameter `owner_txorigin` and the array `map` from actual mappings. Neither filenames nor variable names suffice to infer semantics.
6. D3 must handle unknown entry state and external-call invalidation from the first minimal prototype. Modifier control dependence requires a separate design. A balance read followed by a call and a reset may produce no concrete intraprocedural state DEF→USE edge. Never connect a later write backward merely to increase the edge count.
7. A new E2/E3 training plan is warranted only after the oracle, supported scope and actual projection counts meet their acceptance criteria. This phase ends with the report.
