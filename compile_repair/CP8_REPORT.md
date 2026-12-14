# CompileRepair CP8 report on the first-stage agent (modified by Claude on 2026-11-27 and documented during the review that day)

See PROMPTS r2.38–r2.39 §4.8 for the specification, docs/CHANGE_LOG.md §85 for the record, artifacts/cp8_v1/ for evidence and docs/AGENT_INTERFACE.md for the interface.

## Implementation
- New `agents/llm.py` checks the budget before sending requests, caches by request hash and records individual calls. It provides Anthropic and OpenAI-compatible HTTP clients and a scripted test client.
- New `agents/prompt.py` covers the D10 view, error windows, declaration locations, K1–K3, a single template and the language verification prompt.
- New `agents/patch.py` handles REPLACE / INSERT blocks, source verification, D7 checks and byte-level patch application.
- New `agents/stage1.py` covers N candidates, language verification, feedback on rejected candidates and stopping criteria.
- `pipeline.py` and `cli.py` run agent rounds only when an agent is supplied. They support `--agent-config` and `llm_calls.json`.
- The 22 tests in `tests/test_cp8.py` accompany an increase in file count from 23 to 28.
- User decision on 2026-11-27 confirmed D10. D12 deferred model and API selection while retaining the interface and a US$10 cap for the first authorized run.

## Empirical checks

| Check | Observation | Source |
|---|---|---|
| Patch source verification, D7, anonymization and comment masking | All tests passed | tests/test_cp8.py |
| Production tests | 1,335 passed / 6 skipped | artifacts/cp8_v1/production_tests_cloud.json |
| MANDO without an agent | 843 graphs unchanged | artifacts/cp8_v1/mando_check_cloud.json |
| Simulated agent on 40 actual failing units | All prompts constructed, 0 leaks | artifacts/cp8_v1/dry_run_cloud.json |
| Repair rate and cost on benchmark and external corpora | Pending model integration under D12 | — |

## Testing and development
Revisions corrected relative paths at the entry point, aligned language verification with the D27 stage table, removed the direct dependency of cli on agents and used path-shaped secrets for leakage checks.

## Archiving and reproduction
`artifacts/cp8_v1/` contains build_knowledge.py, dry_run.py and cloud results. CP9 moved the configuration template to `artifacts/cp9_v1/agent_config.example.json`.

## Status and next step
Implementation and simulation checks are complete. After model integration, a small empirical run will determine window size, N and the number of rounds and report repair rate and cost.
