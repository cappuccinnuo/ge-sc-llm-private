# CP5.2 verification evidence

This batch follows PROMPTS r2.24 §4.6i and uses commit `fba94f1d6a0c556202bfa7dd48672eaba8f55973` on `compile-repair` as its baseline. Modified by Codex. Complete compilation workspaces, generated Solidity inputs and raw tool logs are stored outside the repository at `/home/zhao/SmartContract/compile-repair-local/cp5_2_v1/`. See the module’s `CP5_REPORT.md` for final acceptance and status.

## Step 4 diagnostics

The file `diagnosis.jsonl` records candidates, filtering, receipt hashes and new errors for each round across 211 legacy move failures and 102 real failures. The file `diagnosis_details.jsonl` identifies relative imports explicitly pointing outside the project root and retains the strict subset eligible for continued rewriting. The file `filter_breakdown.json` reports counts by unit and by import, distinguishing case matching, symbols, pragma and equally ranked candidates. Imports within a unit can have different filtering outcomes.

## File and graph scoring

The file `wrapper_graph_pairs.jsonl` records identities, hashes and raw differences by graph fact type for 550 graph pairs by unit. The file `wrapper_representation_review.json` documents the sole example involving creation bytecode and its metadata boundary. The file `benchmark_scores.jsonl` records both old and new scores for 950 wrappers, 400 legacy moves and 114 missing-package cases. These scores use existing CP5.1 repair outputs. The continuation batch independently measures repairs produced by the new toolchain.

## Tools, environment and continuation

The files `production_tests.log` and `production_suite_stop.json` preserve the initial source integrity test failure. The directory `frozen_suites/` records SHA256 digests for 18 modules, the commands and output for each regression suite and source comparisons before and after execution. The file `code_audit.json` checks changes within module boundaries and 354 DFG references. The directory `mando/` contains individual results for 846 inputs, including 843 graphs identical to v5 and their partial IR flags.

The initial development measurement stopped during project path comparison, as recorded in `measurement_stop.json`. Import manifests from earlier working copies retained source paths. The file `ir_manifest_preflight.jsonl` checks 3,371 units individually. The file `ir_argument_differences.jsonl` lists original and current arguments for 711 CP3 projects. The file `continuation/authorization.json` records the user’s words and the manifest hash. Files matching `*_start.json` and `*_exit.json` and individual records establish actual execution boundaries. Measurement scopes that share unit identifiers retain separate denominators.

The file `baseline.json` records initial document boundaries and input hashes. The production profile processed working copies with the original 92 supported solc versions. Dependency selection retained oldest and K=21. Compatibility and DFG tests ran in the mando environment. CPU evaluation cost USD 0 and involved 0 LLM calls.

## Final results

The file `acceptance.json` consolidates four measurement scopes, real corpus denominators, per-operator regressions and v2 full-graph metrics. The file `record_archives.json` lists SHA256 digests and line counts for original per-item tables and their gzip copies. Portable Git copies reside in `packed/`. In a fresh checkout, extract each gzip archive to its original relative path according to the manifest and verify the original SHA256. Full handwritten fixtures, compiler outputs, graphs and tool logs remain local. See `final_doc_check.json` for document checks.
