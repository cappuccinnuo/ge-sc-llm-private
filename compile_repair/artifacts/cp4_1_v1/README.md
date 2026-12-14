# CP4.1 empirical checks and migration scoring checkpoint

Modified by Codex on 2026-11-22. Input commit `e8ec530d81908b5f9cd592d3f1ecae89aa3e63a6` followed PROMPTS r2.17 §4.6b. See [CP4_REPORT.md](../../CP4_REPORT.md) for the full report. This directory preserves the initial run, evidence at the stopping points, user authorization and receipts for subsequent independent batches.

| Review target | Verifiable evidence |
|---|---|
| Diagnostic templates and classification | `old_other_templates.json`, `standard_json_observations.jsonl.gz` and `diagnostic_mapping.json` match each original template to evidence strength and remaining causes. |
| Limits of struct array support | `struct_support.json` contains 92 production bytecode invocations. `struct_codegen_crosscheck.json` contains ABI and production outputs for the same 0.8.38 binary and review fixture. |
| CP3 attribution and D6 | `cp3_before_after.json` provides full comparisons for primary cause, any candidate and former other templates. `d6_routes.json` uses the existing D6 vocabulary for classification routes and takes frequency rankings from `d6_priority.json`. |
| CP4 samples | `original_reclassified.jsonl.gz` preserves the original seed, edit and two-stage observation receipts for each item. `new_plan.jsonl.gz` covers the initial batch. `package_union_plan.jsonl.gz` and `supplement_plan.jsonl.gz` cover the full user-approved sampling of genuine packages and its supplement. |
| Counts and strata | [operators.tsv](operators.tsv), [strata.tsv](strata.tsv) and `population.json` document prior inclusions, reclassification changes, additions, corpus, version family and split for 22 operators. Sample identity includes batch, operator, unit and edit receipt. |
| Creation code scoring | `creation_archived_and_fresh.json` and `creation_manual.json` include raw and normalized scores. The embedded_bytecode field in `new_sampling.json` distinguishes creationCode, runtimeCode and verified trailers. |
| Exact restoration | `retained_scores.jsonl.gz` and `promoted_scores.jsonl.gz` record full graph comparisons and any metadata normalization for each sample. `new_scores.jsonl.gz` and `supplement_scores.jsonl.gz` preserve results until the first discrepancy in each batch. |
| Two scoring discrepancies | `new_restoration_stop.json` and `supplement_restoration_stop.json` preserve original scores. Corresponding `*_migration_difference.json` files independently compare saved graphs. `migration_stop_inventory.json` and its compressed inventory also record parallel tasks completed at the stop. |
| Environment and code | `baseline.json`, `migration_stop_scope.json`, `final_tests/` and `runtime_recovery.json` record tools, lines added and removed per modified function, three test suites and actual WSL command launch checks. |

## Verification sequence

Use production Python 3.10, Slither 0.11.6 and crytic-compile 0.4.2 from the worktree root. Compatibility and DFG regressions use mando Python 3.7. Commands take the form `$CP41_PY -B compile_repair/artifacts/cp4_1_v1/<script>.py`. Execution scripts create outputs exclusively. Use new `CP41_OUTPUT` and `CP41_SCRATCH` directories for replication. Large original receipts and third-party repositories reside outside the worktree.

1. Verify compiler identities and sealed CP4 inputs in `baseline.json`. Run diagnostics in order using `inventory_diagnostics.py`, `oracle.py`, `map_diagnostics.py` and `reaggregate_cp3.py`. The 95 handwritten source files reside in the test fixture directory. Generic internal exceptions use historical diagnostics.
2. Use `probe_compilers.py`, `struct_codegen_crosscheck.py` and `creation_validation.py` to check compiler output differences and creation code comparisons. Reclassify original receipts with `replay.py`. Use `new_plan.py` and `new_samples.py` for new candidates. The `package_supplement.py` script handles supplementary sampling, triggering and restoration of genuine packages.
3. The `restore_scores.py retained` command recalculates each score from previously successful restoration graphs. The `promoted` and `new` modes compile restored bytes for newly included samples. Missing-package projects also run Slither with package paths and remappings. Each compilation and graph receipt retains a path and SHA256.
4. The `population.py` script independently verifies duplicate handling, original splits, all trigger counts and the original 200 controls. The `inspect_migration.py` and `index_migration_stop.py` scripts read saved receipts only. Approval evidence for the two numbering discrepancies appears in `migration_counter_review.json`.
5. Both module suites use `python -B -m pytest -x -q -p no:cacheprovider compile_repair/tests`. For DFG use mando at the repository root and run `python -B -m pytest -x -q -p no:cacheprovider scripts/DFG/dfg_v2/tests`. Preserve separate temporary directories for each round.
