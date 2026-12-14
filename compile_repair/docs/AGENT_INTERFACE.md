# CompileRepair agent interface and model integration (modified by Claude on 2026-11-27, with CP10 additions on 2026-11-29)

This document describes the model API requirements of the LLM agents (agents/stage1.py for the first stage and agents/stage2.py for the second), the configuration file and the records generated during execution. Model selection remains open (D12). Once a model is selected, fill in the JSON file described in Section 3 without changing the code. See PROMPTS Sections 3.5, 3.6, 4.8 and 4.9 for the design rationale.

## 1. Role of the agents in the workflow

`compile_repair repair <path> --output <directory> --agent-config <config.json>`

- Omitting `--agent-config` disables all LLM calls and preserves the CP7 workflow exactly, as verified by MANDO regression checks.
- With this option enabled, the first stage begins when deterministic rules cease to produce changes. One model generates N candidates and compilation determines the preferred candidate. Once the first stage stops, the second stage proceeds through failure analysis → context expansion → independent proposals by 2–3 models → compiler adjudication → at most one round of exchange. Any accepted change returns the unit to the rule loop.
- Models see only the D10 view. Filenames become F1, F2 and so on, comments become equal-length runs of spaces and compiler messages use identifiers in place of paths. Model responses must consist solely of REPLACE / INSERT patch blocks. The prompt specifies their format in agents/prompt.py `FORMAT`. Before compilation, agents/patch.py checks the original text line by line. Input files always remain unchanged.

## 2. Model API requirements

| Requirement | Description |
|---|---|
| Text input and output | One system prompt and one user message with a plain-text response. No tool calls, function calls or JSON mode are required |
| Context length | The longest prompt in cloud simulations was approximately 34,300 characters when the second stage included complete project files, or roughly 10,000 tokens. Including up to 2,048 response tokens, the recommended minimum context is approximately 16k tokens |
| Sampling parameters | Support temperature, default 0.8, to diversify the N candidates |
| Usage data | Each response must include input and output token counts for accounting. See the fields below |
| Authentication | Store the key in an environment variable and specify only its name in the configuration |
| Network | The execution host must reach the API endpoint. Cloud sessions have a network allowlist, so live calls generally run locally |

The `HttpClient` implementation in agents/llm.py supports two protocols.

| `api` | Default endpoint | Request | Response fields read |
|---|---|---|---|
| `anthropic` | `https://api.anthropic.com/v1/messages` | Headers include `x-api-key` and `anthropic-version: 2023-06-01`. The body contains `model`, `max_tokens`, `temperature`, `system` and `messages=[{role:user}]`. N candidates require N requests | `content[].text` for text blocks, `usage.input_tokens`, `usage.output_tokens` |
| `openai` | `https://api.openai.com/v1/chat/completions` | Use the header `authorization: Bearer <key>`. The body contains `model`, `n`, `max_tokens`, `temperature` and `messages=[system, user]` | `choices[].message.content`, `usage.prompt_tokens`, `usage.completion_tokens` |

The OpenAI-compatible protocol also works with other providers or local services exposing the same interface, such as compatible vLLM and Ollama endpoints. Set `base_url` to the appropriate endpoint. A service without support for `n` returns only one candidate. Set first-stage `candidates` to 1 or use individual requests through the anthropic protocol.

To add a third protocol, extend `HttpClient._send` in agents/llm.py or implement a `Client` subclass. Implement `_send(system, prompt, n) -> (texts, input_tokens, output_tokens)` and add the protocol name to the permitted `api` values. The base method `Client.complete` handles budgets, caching and logging for all subclasses.

## 3. Configuration file

See `artifacts/cp9_v1/agent_config.example.json` for an example with a budget of 0, which rejects all calls before transmission. Unknown fields raise errors. A value resembling `sk-…` is treated as a key and causes rejection of the entire configuration.

```json
{
 "budget": {"max_calls": 200, "max_tokens": 2000000, "max_cost_usd": 10.0},
 "cache_dir": "/path/outside/the/repo/llm-cache",
 "knowledge": "/path/to/sealed/knowledge",
 "models": {
  "primary": {"model": "<model id>", "api": "anthropic", "key_env": "ANTHROPIC_API_KEY",
              "pricing": {"input_per_million": 0.0, "output_per_million": 0.0},
              "temperature": 0.8, "max_output_tokens": 2048, "timeout": 120},
  "second":  {"model": "<another model id>", "api": "openai", "key_env": "OPENAI_API_KEY",
              "base_url": "https://api.openai.com/v1/chat/completions",
              "pricing": {"input_per_million": 0.0, "output_per_million": 0.0}}
 },
 "stage1": {"model": "primary", "candidates": 3, "rounds": 4, "stall_rounds": 2, "window": 10, "k": 5},
 "stage2": {"analyst": "primary", "proposers": ["primary", "second"], "rounds": 2, "window": 20, "k": 5,
            "context_limit": 12000, "analysis": true, "exchange": true}
}
```

| Field | Meaning |
|---|---|
| `budget` | Shared limits on calls, total tokens and US dollars across all models. Each request is checked against estimated usage before transmission. Exceeding a limit ends the stage with `budget_exhausted`. The user set a US$10 cap for the first authorized run (D12) |
| `cache_dir` | Response cache keyed by request SHA-256. Repeating an identical request reproduces the result without a new charge. Store outside the repository |
| `knowledge` | Sealed knowledge directory generated by `artifacts/cp8_v1/build_knowledge.py`, containing K1 documentation, the K2 library index and K3 repair memory. Omit to disable retrieval |
| `models.<name>.pricing` | Enter the provider’s USD rates per million input and output tokens. With prices of 0, recorded cost is 0 and only call and token limits apply |
| `stage1` | `model` references a name in `models`. Set `candidates` (N), `rounds`, `stall_rounds` (consecutive rounds without acceptance before stopping), `window` (lines before and after the error) and `k` (items per knowledge source) |
| `stage2` | Omit to run only the first stage. The `analyst` analyzes failures. The `proposers` list holds 1–3 model names. D8 requires 2–3 distinct models, with 1 reserved for ablation. The `context_limit` caps full-file context in characters. The `analysis` and `exchange` switches control ablations |
| `stage1.sources`, `stage2.sources` | Knowledge sources default to `["K1","K2","K3"]`. Set `[]` to disable RAG for ablation (Section 6) |
| `reviewer` | Model name for the review agent (D9, ablation only, Section 6) |
| `view` | `{"comments": true}` exposes comments to the model while retaining anonymized filenames (D10 ablation) |
| `embedding` | Embedding retrieval model (ablation of Section 3.4, see Section 6). Omission selects BM25 |

The current `window`, `candidates` and `rounds` values are provisional. The first authorized run will determine them on the CP4 benchmark dev split (PROMPTS 4.8).

## 4. Execution and cost control

1. Build the knowledge directory with `python -B compile_repair/artifacts/cp8_v1/build_knowledge.py <K1_document_root> <output_directory> --index <CP5_offline_index> [--memory <targets.json> <run_directory>]...`. Obtain K1 documents using `artifacts/cp7_v1/fetch_docs.py`.
2. Store the key in an environment variable, for example `export ANTHROPIC_API_KEY=...`. Copy the example configuration and fill in models, prices and budget.
3. First use `artifacts/cp8_v1/dry_run.py` for a zero-cost simulation on real units to verify prompt construction and leakage checks.
4. Run `repair ... --agent-config <config>`. Budget exhaustion permits normal termination. Unrepaired units retain that status.
5. To compare the second stage against additional first-stage work on an equal budget (CP9 acceptance, CP10 ablation), run two configurations on the same units. A uses stage1 + stage2. B runs stage1 alone with additional `rounds` and a `budget.max_calls` equal to A’s actual call count. Compare repair rates and costs.

## 5. Execution records

| Location | Contents |
|---|---|
| `units/<id>/llm_calls.json` | Each call for the unit, including purpose (language_check, stage1_repair, stage2_analysis, stage2_propose, stage2_exchange), model, request SHA-256, cache hit status, input and output tokens, cost, elapsed time and errors. Also includes the final unit budget snapshot and stopping reason |
| `units/<id>/repair_steps.json` | `agent_round` records stage, round, knowledge item IDs, rejected patches and reasons, valid candidate count, second-stage failure analysis and extended-context headings, and vote counts. The `agent` field gives each candidate’s trial compilation result. The `agent_end` entry gives the stopping reason |
| provenance in `result.json` | Accepted agent edits with step `stage1` or `stage2` and grade rewrite (rewriting an erroneous line) or addition (insertion) |
| `summary.json` | Cumulative `llm_calls` and `cost_usd` |
| `tools.agent` in `seal.json` | Configured models, stage parameters and budget. Only environment variable names are recorded and keys are excluded |

Keys never enter request records, cache files, logs or artifacts. The test `test_http_client_reads_the_key_from_the_environment_only` checks this property.

## 6. Ablation switches (CP10, PROMPTS 3.9)

Each ablation has its own configuration file. Run multiple configurations on the same units and compare them with `evaluate` (Section 7). All templates reside in `artifacts/cp10_v1/ablations/` with a budget of 0. See `artifacts/cp10_v1/ablation_plan.example.json` for an example plan.

| Ablation | Configuration |
|---|---|
| No RAG or removal of a knowledge source | Set `stage1.sources` and `stage2.sources` to `[]` or remove the selected K1, K2 or K3 entry |
| Embedding retrieval in place of BM25 | Add the `embedding` section below. Exact keys still take precedence, followed by cosine similarity |
| Candidate count N | `stage1.candidates` |
| Single model versus heterogeneous models | Give `stage2.proposers` one model name or 2–3 distinct models |
| Second stage versus equal additional first-stage budget | A uses stage1 + stage2. For B, omit `stage2` and increase `stage1.rounds`, setting the call limit to A’s actual call count |
| No failure analysis or no exchange round | `stage2.analysis: false` / `stage2.exchange: false` |
| Add a review agent (D9) | `reviewer: "<model_name>"` asks the reviewer whether a compilable candidate otherwise eligible for acceptance preserves behavior. Accept only on KEEP. Otherwise try the next candidate |
| Expose comments in the LLM view (D10) | `view: {"comments": true}` |

The `EmbeddingClient` in agents/llm.py requires an OpenAI-compatible `/v1/embeddings` endpoint. It sends `{"model", "input": [texts…]}` and reads `data[].embedding` sorted by `index`, plus `usage.prompt_tokens`. The `batch` parameter defaults to 64 items. Embeddings share budget, cache and logging with chat models under the purpose `embedding`.

```json
"embedding": {"model": "<embedding model id>", "api": "openai", "key_env": "OPENAI_API_KEY",
              "base_url": "https://api.openai.com/v1/embeddings", "pricing": {"input_per_million": 0.0}, "batch": 64}
```

## 7. Evaluation plans and reports (CP10)

Run `compile_repair evaluate --plan <plan.json> --output <new_directory>` to apply all variants to the same batch of units. Outputs include `report.json` (records), `report.md` (summary) and a run directory with per-unit `rows.jsonl` for each variant.

```json
{
 "seed": 20261129,
 "baseline": "full",
 "real": [{"name": "DAppSCAN failures", "targets": "<CP6-format targets.json>", "limit": 120}],
 "benchmark": {"bases": "compile_repair/artifacts/cp4_v1/bases.jsonl.gz", "corpus_root": "<DAppSCAN-source directory>",
               "recorded_prefix": "DAppSCAN@66a56619c44770e05c2db600fa6468115ff0dcd5/DAppSCAN-source/",
               "operators": ["missing_base_contract", "syntax_error"], "per_operator": 5},
 "variants": {"rules": null, "full": "<config.json>", "no_rag": "<config.json>", "single_model": "<config.json>"}
}
```

- `real` specifies actual failed units using unit_id, corpus, primary, path, sha and project_root. The `limit` parameter selects the first units after sorting by SHA-256(seed:unit_id) for reproducibility. After each unit, check that input files are unchanged and stop on any change.
- Optional `benchmark` damages single-file CP4 bases by operator and compares repaired graphs with the originals using `damage_repair_sample` in evaluation/benchmark.py, the CP6 mini-benchmark scoring procedure. Each distinct content item is used once.
- In `variants`, `null` selects deterministic rules only. Other entries refer to Section 3 configuration files. The `baseline` is the reference for the ablation table.
- Report tables (PROMPTS 3.9) cover step contributions by corpus and failure category (environment, deterministic rules, first stage, second stage and all contributing steps), external corpus repair rates, edit grade distributions, calls, tokens, cost and cost per success. The damage–repair benchmark reports repair, exact, graph_equal, exact after masking metadata hashes and original byte recovery. The ablation table compares successes, additional and lost repairs, calls, costs and stopping reasons against baseline. Downstream detection by edit grade follows D13.
- For reproducibility the report records SHA-256 digests for the plan and each configuration, code commit, uncommitted changes (`code_dirty`), seed, unit list and its hash, and benchmark samples. The LLM response cache (`cache_dir`) avoids charges on replay.

