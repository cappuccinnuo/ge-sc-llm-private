# CP8 evidence. First-stage agent with a simulated LLM (modified by Claude, 2026-11-27)

See PROMPTS r2.38 §4.8 for the specification and docs/CHANGE_LOG.md §85 for the record. This directory contains only simulated LLM results. On 2026-11-27 the user confirmed D10 and deferred selection of the D12 model and API, for which interfaces are available. The first authorized run has a total cost limit of US$10. No actual LLM calls occurred and the cost was 0.

## Implementation

- `agents/llm.py` provides a client base class responsible for budgets (calls, tokens and dollars, checked before transmission), request caching by SHA-256 (reproducible cache hits at no charge) and per-call logging. The `HttpClient` supports the Anthropic Messages API and OpenAI-compatible APIs, reading keys from environment variables only at call time. The `ScriptedClient` supports testing and runs without authorization for real calls.
- `agents/prompt.py` constructs the D10 view. Files receive IDs F1 onward, with F1 as the entry file. Import strings display IDs. Equal-length spaces mask comments while preserving newlines. IDs replace paths and filenames in compiler messages. The prompt includes `window` numbered lines before and after each error, declaration sites named by the error, K1–K3 retrieval results (CP7, k=5), a single repair template and a language verification prompt.
- `agents/patch.py` supports REPLACE / INSERT blocks. Original lines, including line numbers, are compared individually with the view. Any mismatch rejects the entire candidate. Rewrites are restricted to lines containing errors (D7). Insertions are permitted anywhere. The validator rejects comments in new code, edits to protected files (library release files from Step 3), overlapping blocks and proposals with no changes. IDs in import strings are restored to actual relative paths.
- `agents/stage1.py` produces N candidates per round. If the language is unknown and all errors occur during parsing, it first performs a single language check (r2.16). Rejected candidates and their compiler errors enter the next round. The stage stops at the round or budget limit or after two consecutive rounds without acceptance, with handoff to the second stage (CP9). The `agent_from_config` function constructs an agent from JSON configuration. Only the environment variable name for the key is permitted. Suspected embedded keys cause immediate rejection.
- In `pipeline.py`, agent rounds run only when an agent is supplied and the rules yield no further changes. Each valid candidate is compiled on a copy. Ranking considers success, error count, changed bytes and candidate index in that order. The best candidate then undergoes the existing acceptance checks (success, fewer errors without phase regression, or D27 phase advancement). After acceptance the rule loop resumes. Each unit writes `llm_calls.json`. Behavior without an agent remains unchanged. The command is `cli repair --agent-config <json>`.
- Non-test files increased from 23 to 28 (5 in agents/, listed in PROMPTS 3.10, with stage2.py reserved for CP9). The suite `tests/test_cp8.py` contains 22 cases.

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,335 passed / 6 skipped (production_tests_cloud.json, compared with 1,313 / 6 in CP7) |
| MANDO regression without an agent | passed=true. The 843 graphs remained unchanged and the 3 new CP6.5 successes were preserved (mando_check_cloud.json). |
| Simulated agent on 40 real failed units randomly drawn from unrepaired CP6.5 targets (dry_run_cloud.json) | Prompts were constructed for all 40 units, with a median of 8,620 characters and a maximum of 12,551. Of these, 39 included retrieved content. Prompts for 0 units contained real filenames, `directory/` fragments, full paths or comment text. All stopped after 2 rounds without acceptance. Input files were unchanged. |

Tests verified that the view excludes filenames, directories and comments. Patch rejection covered original-text mismatches, rewrites outside error lines, added comments, unknown files, unterminated blocks, overlaps and protected files. Budgets were checked before transmission. Cache hits incurred no charge and keys were absent from logs and caches. The pipeline excluded rejected and inferior candidates, accepted the correct candidate with change class rewrite, included rejected candidates in the next prompt and sent no request at budget 0. Further checks covered language verification, exclusion of the current project's repairs from K3 and unchanged behavior without an agent.

## Use in real runs

- `agent_config.example.json` is a configuration template with all budgets set to 0, rejecting any call before transmission. Supply the model, API and unit prices when connecting a model. The first run must set `max_cost_usd` to at most 10.
- `build_knowledge.py <docs> <out> [--index <index>] [--memory <targets> <run>]...` builds the sealed knowledge directory. The cloud example contains K1 3,791, K2 75 and K3 72 records.
- `dry_run.py` performs the simulation described above.
- Parameters to determine on the dev split of the authorized small-sample run include the number of context lines `window` (PROMPTS 3.5 item 1 requires benchmark-based selection), the candidate count N and the number of rounds. Current defaults are window 10, N 3, 4 rounds and a stall limit of 2 rounds.

## Correction (CP9, 2026-11-27)

CP9 introduced a multimodel configuration (`models`, `stage1`, `stage2`, constructor `agents.stage2.agents_from_config`). The previous single-model `agent_config.example.json` could no longer be loaded and was removed. The new template is `artifacts/cp9_v1/agent_config.example.json`. See `docs/AGENT_INTERFACE.md` for instructions. This correction supersedes the description of the previous template in “Use in real runs” above.
