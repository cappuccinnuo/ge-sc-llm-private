# CP10 evidence for full evaluation and ablation without model calls (modified by Claude, 2026-11-29)

See PROMPTS r2.41 §4.10 for the specification, docs/CHANGE_LOG.md §87 for the record and sections 6 and 7 of docs/AGENT_INTERFACE.md for plans and ablation switches. No live LLM calls were made. Cost was 0.

## Implementation

- In `evaluation/report.py`, `run_evaluation` reads the plan, runs each variant on the same units, checks that inputs remain unchanged and writes report.json, report.md and per-unit rows.jsonl. The `contribution` function records contributing steps and the last effective stage for each success (environment, deterministic, first stage or second stage). The module provides `evaluation_row`, `contribution_table` by corpus and failure category, `corpus_table` for repair rates, modification levels, calls, tokens, costs and cost per success, `benchmark_table` for repair, exact, graph_equal, exact after metadata hash masking and restoration of original bytes, and `ablation_table` for repairs gained or lost relative to baseline, calls, costs and stopping reasons. Reports include SHA-256 digests for plans and configurations, code commit, uncommitted change status, seed, unit list digest and benchmark samples.
- `evaluation/benchmark.py` provides `single_file_run` and `damage_repair_sample` for damage, repair and scoring on the CP6 mini-benchmark. These support agents for each variant.
- Ablation switches in agents/ cover knowledge sources (`sources`, with `[]` disabling RAG), embedding retrieval (`embedding`, agents/llm.py `EmbeddingClient` and rag/retrieve.py), the review agent (`reviewer`, D9) and visible comments (`view.comments`, D10). CP9 configuration options remain available for candidate counts, single versus heterogeneous models, disabling analysis or exchange, and the equal-budget control.
- `cli.py` provides `evaluate --plan <plan> --output <new_directory>`.
- See the end of CP9_REPORT.md for corrections to voting after normalization and analysis of all rejected patches.
- The non-test file count remains 29. The 18 tests in `tests/test_cp10.py` include end-to-end evaluation of the real HTTP client against a locally simulated OpenAI-compatible service.

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,364 passed / 6 skipped (production_tests_cloud.json, compared with 1,346 / 6 in CP9) |
| MANDO without an agent | passed=true with 843 unchanged graphs (mando_check_cloud.json) |
| Evaluation (evaluation_report_cloud.json / .md) | The plan evaluation_plan_cloud.json selected 120 actual units from CP6.5 targets by seed and 3 damaged examples for each of 17 single-file operators, totaling 51 examples with each content instance used once. No single-file site was available for closure_version_conflict. The variants were `rules` (rules alone) and `agents_placeholder` (CP9 configuration template, budget 0). |

All table entries matched between variants. Of 171 units, 54 succeeded, with 0 repairs gained and 0 lost. For all 117 failed units under `agents_placeholder`, the budget of 0 stopped execution before transmission (`stage1:budget_exhausted, stage2:skipped:budget_exhausted`). No requests were sent. To use the template for live runs, provide the models, unit prices and budget and set the key environment variables.

The same report gives the following rules-only results.
- For real units, DAppSCAN had 7 successes among 25 (3 environment, 4 deterministic), SOChecker had 16 among 88 (16 deterministic), Trace_repo had 4 among 6 and Trace_on_chain had 0 among 1.
- In the damage–repair benchmark with 3 examples each, docstring_error, duplicate_definition, pragma_missing_semicolon_candidate, syntax_error, unbalanced_structure and unterminated_pragma each achieved 3/3 exact. Results were 2/3 exact for undeclared_identifier and 2/3 exact for unsupported_disjunction. The missing_base_contract result was 1/3 (graph_equal without exact recovery). All 3/3 codegen_only cases succeeded via AST-only processing without exact recovery. For encoding, 1/3 compiled without modification. The remaining categories declaration_error, multiple_license_or_pragma, parser_error_other, type_error_other, unimplemented_feature and unsupported_expression each scored 0/3 and were referred to agents.

This run used uncommitted CP10 changes on top of da05961c. The report did not yet capture uncommitted changes. The `code_dirty` field was added later.

## After model integration (D12)

- `ablations/` contains one configuration template for each PROMPTS §3.9 ablation (full, no_k1, no_k2, no_k3, no_rag, embedding_retrieval, candidates_1, candidates_5, single_model, stage1_equal_budget, no_analysis, no_exchange, reviewer, comments_visible). All load successfully with a budget of 0.
- `ablation_plan.example.json` combines these templates and the rules-only variant. Provide corpus paths, models and budgets before running `evaluate`. Set `budget.max_calls` for `stage1_equal_budget` to the actual number of calls used by full.
- D12 caps total cost for the first authorized run at US$10. Sharing `cache_dir` across all variants charges identical requests only once.
- Downstream detection results by modification level follow D13.

## Files

`evaluation_plan_cloud.json`, `placeholder_agents_cloud.json`, `evaluation_report_cloud.json`, `evaluation_report_cloud.md`, `rows_rules_cloud.jsonl.gz`, `rows_agents_placeholder_cloud.jsonl.gz`, `mando_check_cloud.json`, `production_tests_cloud.json`. In these paths `<scratch>` denotes the root of the cloud corpus copy.
