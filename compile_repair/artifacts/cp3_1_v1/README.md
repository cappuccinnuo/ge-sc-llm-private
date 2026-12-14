# CP3.1 verification guide

Modified by Codex on 2026-11-21. The baseline was `compile-repair@61c94e00` under PROMPTS r2.14 §4.5b. Five production files changed across a total of 16 production modules. The local commit includes code, statistics and documentation. Raw run records reside outside the repository in `compile-repair-local/cp3_1_v1/`.

| Claim to verify | Evidence in this directory |
|---|---|
| D21, syntax rejections in the matrix and accounting for missing ASTs | d21_request / authorization, pragma_syntax_request / pragma_authorization, ast_coverage_request / ast_coverage_authorization |
| Original 31,071 CP3 results and both classifications | baseline_survey.py, baseline_classification.json |
| Wrapper forms and original categories across 31,307 inputs | wrapper_scan.json and three additional unwrapping probes in wrapper_premises.json |
| AST counts and indeterminate units | ast_census.json, linked by hash to ast_invocations.jsonl outside the repository |
| 92 versions × 82 expressions | matrix_invocations.jsonl.gz, pragma_oracle.json, pragma_matrix_check.json |
| Bidirectional plan equivalence for earlier expressions and 846 inputs | pragma_equivalence.json |
| Individual replacements with 510 new results | replacement_provenance.json, including old and new result paths and SHA digests |
| Primary causes, categories observed in any candidate and result selection for each unit | unit_attributions.jsonl.gz, one row per eligible unit |
| Two classification tables, version combinations and subsequent priorities | failure_summary.json, taxonomy.json, d6_cp4_final.json |
| Final independent MANDO regression, tests and integrity checks | mando_regression_final.json, production_tests_final.json, mando_tests_final.json, dfg_tests.json, scope_audit.json |
| Document and delivery file hashes | doc_check.json, acceptance.json, delivery_inventory.json |

Primary causes are assigned in order of precedence. Input format, planning and project assembly come first, followed by Slither failures on versions that compiled successfully and then categories present across all candidates. If the final intersection is empty, the record retains the categories for each version and assigns the unit to `version_dependent`. Both tables use the 9,848 remaining failed units as their denominator. Each unit counts once per category and may have multiple labels.

The AST survey covered 24,549 project compilation units. Among 18,389 classifiable units, 12 had confirmed name collisions. The other 6,160 lacked sufficient AST evidence and were all previously unrepaired. Formal replacement covered only the 12 confirmed collisions, 88 previously unevaluable inputs and 410 wrapped inputs. Samples of unwrapped source served only to check the prerequisites for CP5.

The initial matrix script counted 4 historical controls as supported versions and stopped before invoking the compiler. After verification of the supported range, the matrix encountered an actual syntax rejection on invocation 3,681. The user explicitly approved separate reporting. The resumed segment covered only the remaining 3,863 combinations. Both stages used handwritten empty contracts. Invocation logs are available here. The MANDO driver initially treated an unpacked external seal as a Git object. Before the formal run, verification switched to the SHA recorded in the historical README. Initial tests in two environments identified a legacy assertion requiring rejection of `0.5`. The revised test checks both the frozen historical result and the approved new result. The final production code can also read definition evidence retained by CryticCompile after Slither construction fails. The MANDO audit and tests in both environments were repeated in new directories, preserving the original records. Scope checks read DFG references in mando and attributed changed lines in Python 3.10. The records explain the initial environment import failure.

Each formal experiment uses an exclusively created directory. Reviewers can inspect receipts and SHA digests directly. This batch cost USD 0 and involved no external corpus downloads, software installation or model calls.
