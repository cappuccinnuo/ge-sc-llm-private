# CompileRepair CP9 report on the second-stage multi-agent system (modified by Claude on 2026-11-27)

See PROMPTS r2.40 §4.9 for the specification, docs/CHANGE_LOG.md §86 for the record, artifacts/cp9_v1/ for evidence and docs/AGENT_INTERFACE.md for the interface.

## Implementation
- Added `agents/stage2.py` (Stage2, AgentChain and agents_from_config). Changes to `agents/prompt.py` cover analysis, context expansion and exchange. Other changes include step labels in `agents/patch.py`, shared budgeting and logging in `agents/llm.py`, attributes and feedback formatting in `agents/stage1.py` with configuration construction moved to stage2.py, and vote ranking plus `agent_round` / `agent_end` in `pipeline.py`.
- Added `tests/test_cp9.py` with 11 tests. Updated `tests/test_cp8.py` for the new configuration format and step names and `tests/test_cp1_1.py` for a file count of 29.
- Added `docs/AGENT_INTERFACE.md` for model API requirements, configuration, execution and logging.
- Deviation from PROMPTS §3.6 item 2. The context agent is a deterministic tool step driven by failure analysis, requiring no additional model call. See the CP9 table in DECISIONS for the rationale.

## Empirical checks

| Check | Expected | Observed | Source |
|---|---|---|---|
| Exchange only after all candidates fail | Yes | Tests test_exchange_round… and test_failed_exchange… | tests/test_cp9.py |
| Production tests | All pass | 1,346 passed / 6 skipped | artifacts/cp9_v1/production_tests_cloud.json |
| MANDO without an agent | 843 unchanged graphs | passed=true | artifacts/cp9_v1/mando_check_cloud.json |
| Two-stage simulation on 40 real units | 0 leaks | 0 leaks, longest prompt 34,300 characters | artifacts/cp9_v1/dry_run_cloud.json |
| Comparison with an equal additional budget for stage one | Report repair rate and cost | Pending model integration under D12 | — |

## Testing and development
The context expansion test initially expected the wrong result. The procedure skipped a declaration file that exceeded the character limit and selected another file. The revised test reflects priority for declaration files within the limit. The file count test increased from 28 to 29.

## Archiving and reproduction
See `artifacts/cp9_v1/`. Run the simulation with `python -B compile_repair/artifacts/cp8_v1/dry_run.py <targets.json> <knowledge_directory> <output_directory> <summary.json> [unit_count]`.

## Status and next step
Implementation and simulation checks are complete. Empirical runs and comparisons await model integration. CP10 covers evaluation and ablation. Configuration already supports analysis, exchange, a single-model proposer, candidates and knowledge sources.

## Corrections from the pre-CP10 review on 2026-11-29

Itemized comparison with PROMPTS §3.6 identified two discrepancies. The CP10 commit corrected both and added tests in tests/test_cp10.py.
- Item 4 defines identical patches after format normalization. Earlier voting combined proposals only if the resulting files were byte-identical, splitting votes when only whitespace or comments differed. Voting now uses the lexical token sequence of the resulting files, excluding whitespace and comments while preserving strings verbatim (`agents/stage2.py normalized_key`).
- Item 1 requires reading all rejected first-stage patches. The analysis agent originally received only the latest 8. It now receives all patches unless the total exceeds 24,000 characters. In that case, the earliest patches are omitted as needed and the prompt specifies how many were omitted.
