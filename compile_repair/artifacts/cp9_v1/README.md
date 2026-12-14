# CP9 evidence. Second-stage multi-agent system with simulated models (modified by Claude, 2026-11-27)

See PROMPTS r2.40 §4.9 for the specification, docs/CHANGE_LOG.md §86 for the record and docs/AGENT_INTERFACE.md for model integration. No real LLM calls occurred. Cost was 0.

## Implementation

- The new `agents/stage2.py` implements `Stage2`, which analyzes failures and expands the context accordingly. Each of 1–3 proposal models independently writes one patch without seeing the others. The pipeline adjudicates. If no proposal is accepted, the models exchange information for one round and stop on another failure. The `AgentChain` starts the second stage from the best intermediate state after the first stage stops, carrying forward all patches attempted during the first stage. A negative language check or exhausted budget prevents second-stage execution. The `agents_from_config` function loads a multimodel configuration with one shared budget and call log.
- `agents/prompt.py` implements failure analysis prompts and parsing (CAUSE / NEED / SYMBOLS), context expansion (complete project files prioritizing declarations of named symbols, K2, K1 at twice k, and a character limit) and an exchange section.
- `agents/patch.py` labels patches by step (stage1 / stage2).
- `agents/llm.py` allows clients to share a budget and log. Scripted clients can specify model names.
- `pipeline.py` adds votes to candidate ranking after error count and before changed bytes, following the Agentless rule. Rounds are recorded as `agent_round` with a stage, and termination as `agent_end`.
- Configuration now uses `models` / `stage1` / `stage2`. The previous single-model template was removed. See the correction in cp8_v1/README.md.
- Non-test files increased from 28 to 29 (agents/stage2.py was already listed in PROMPTS 3.10). The suite `tests/test_cp9.py` contains 11 cases.

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,346 passed / 6 skipped (production_tests_cloud.json, compared with 1,335 / 6 in CP8) |
| MANDO without an agent | passed=true. All 843 graphs remained unchanged (mando_check_cloud.json). |
| Two-stage simulation on 40 real failed units (dry_run_cloud.json) | All 40 entered the second stage and ended with `stage1:stalled, stage2:exchange_failed`. The 280 prompts had a median length of 18,198 characters and a maximum of 34,300. Filenames, directory paths or comments were exposed for 0 units. Inputs were unchanged. |

Tests covered successful second-stage takeover after a first-stage stall (provenance step stage2), access to rejected first-stage patches during analysis, mutual isolation of proposals and voting that favors identical patches over a shorter single-vote patch. The exchange round shows each proposer its own and others' patches and errors and can succeed. After a failed exchange the procedure stops, allowing each proposer only one revision. Separate ablations without analysis or exchange remove the corresponding calls. Further checks covered stopping on shared budget exhaustion, no second-stage call after a negative language check, analysis parsing and context expansion (declaration files first, character limit, comments still masked), and configuration (heterogeneity flag, shared budget and log, 1–3 proposers and rejection of unknown fields).

## Pending runs requiring model integration under D12

- Actual repair rates and costs, and a comparison of the second stage with an equal additional budget for the first stage (see docs/AGENT_INTERFACE.md, Section 4, item 5).
- Provisional second-stage settings are rounds 2, window 20, context_limit 12,000 characters and k 5.

## Files

- `agent_config.example.json` is the multimodel configuration template with a budget of 0.
- `dry_run_cloud.json`, `mando_check_cloud.json` and `production_tests_cloud.json` provide evidence for the table above. The simulation script `artifacts/cp8_v1/dry_run.py` now covers both stages. The `--stage1-only` option runs only the first stage.

## Correction (2026-11-29)

CP10 corrected two discrepancies with PROMPTS 3.6 involving voting and failure analysis. See the correction at the end of CP9_REPORT.md and docs/CHANGE_LOG.md §87.
