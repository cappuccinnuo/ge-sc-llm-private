# CompileRepair CP10 report on full evaluation and ablation (modified by Claude, 2026-11-29)

The specification is in PROMPTS r2.41 §4.10. See docs/CHANGE_LOG.md §87 for the record, artifacts/cp10_v1/ for evidence and Sections 6 and 7 of docs/AGENT_INTERFACE.md for the interface.

## Review of CP9 before implementation

The working tree matched GitHub (`da05961ca`). An itemized comparison against PROMPTS 3.6 identified two discrepancies. Vote counting did not use normalized formatting, and failure analysis read only the most recent 8 rejected patches. Both were corrected and covered by tests (see the corrections section of CP9_REPORT.md). The remaining requirements and acceptance criteria were met, including the requirement that a communication round occur only if all attempts fail. Equal-budget comparisons and observed repair rates still require model integration.

## Implementation

- `evaluation/report.py` implements the evaluation runner and all tables in Section 3.9 (contributions, corpus, benchmark and ablation). The report includes the hashes and commit identifier needed for reproduction.
- `evaluation/benchmark.py` provides a function for generating break-and-repair samples that accepts an agent.
- `agents/` provides four ablation switches for knowledge-source selection, embedding retrieval, a review agent and comment visibility. The implementation also includes `EmbeddingClient` in `agents/llm.py` and embedding-based ranking in `rag/retrieve.py`.
- `cli.py` provides `evaluate`.
- The 18 tests are in `tests/test_cp10.py`. The count of non-test files remained at 29, with no additions.
- No deviations from PROMPTS were recorded. The review agent (D9) is available only as an ablation switch and is excluded from the primary configuration.

## Empirical acceptance checks

| Item | Expected | Observed | Source |
|---|---|---|---|
| Tables of per-step contributions, corpus, benchmark, ablations and costs | Reproducible generation | Both variants produced all tables over 171 units. The report includes hashes for the plan, configuration and units, plus the commit identifier. | artifacts/cp10_v1/evaluation_report_cloud.json |
| Placeholder configuration | No calls or changes to results | 0 calls. All table entries matched the rules-only configuration. | Same as above |
| Production tests | All pass | 1,364 passed / 6 skipped | artifacts/cp10_v1/production_tests_cloud.json |
| MANDO | 843 unchanged graphs | passed=true | artifacts/cp10_v1/mando_check_cloud.json |
| Repair rates and costs by agent variant, and ablation conclusions | Report results | Pending model integration under D12. No run performed. | — |

## Testing and development record

Three errors in the new tests were corrected. A directory had not been created, the selected trial had been marked as accepted, and the embedding example had a similarity of 0. The evaluation report initially omitted the working tree's uncommitted-change status. The `code_dirty` field was added.

## Archive and reproduction

Use `compile_repair evaluate --plan artifacts/cp10_v1/evaluation_plan_cloud.json --output <new-directory>` after adapting paths to the local corpus. The ablation templates and example plan are in artifacts/cp10_v1/ablations/ and ablation_plan.example.json.

## Stopping point and subsequent work

Work requiring no model calls is complete. The user must connect the model under D12 (initial limit US$10) before running ablation_plan. After D13 (downstream detection), add detection results stratified by the extent of changes.
