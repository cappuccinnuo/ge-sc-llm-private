# CompileRepair 代理接口：如何接入一个模型（修改 AI：Claude，2026-11-27；CP10 补充于 2026-11-29）

本文说明 LLM 代理（第一阶段 agents/stage1.py、第二阶段 agents/stage2.py）需要什么样的模型 API、配置文件怎么写、运行后留下什么记录。模型尚未选定（D12）：选定后只需按第 3 节填写一个 JSON 文件，不需要改代码。设计依据见 PROMPTS 3.5、3.6 与 4.8、4.9 节。

## 1. 代理在流程中的位置

`compile_repair repair <路径> --output <目录> --agent-config <配置.json>`

- 不给 `--agent-config` 时不调用任何 LLM，流程与 CP7 完全相同（MANDO 回归核对）。
- 给出时：确定性规则不再改动后进入第一阶段（单模型、N 个候选、编译择优）；第一阶段停止后进入第二阶段（失败分析 → 扩展上下文 → 2–3 个模型独立提议 → 编译器裁决 → 至多一轮交流）。任何一个被接受的改动都让单元回到规则循环。
- 模型只看到 D10 视图：文件名换成 F1、F2…，注释换成等长空格，编译器消息中的路径换成编号。模型的回答只能是 REPLACE / INSERT 补丁块（格式写在提示里，见 agents/prompt.py `FORMAT`），由 agents/patch.py 逐行核对原文后才会被编译。输入文件永远不被修改。

## 2. 对模型 API 的要求

| 要求 | 说明 |
|---|---|
| 文本输入、文本输出 | 一个 system 提示加一条 user 消息，回答为纯文本；不需要工具调用、函数调用或 JSON 模式 |
| 上下文长度 | 云端模拟运行中最长的提示约 34,300 字符（第二阶段带整份项目文件时），约 1 万令牌；加上回答上限 2,048 令牌，模型上下文至少约 16k 令牌 |
| 采样参数 | 支持 temperature（默认 0.8，用于让 N 个候选不同） |
| 用量返回 | 每次响应必须返回输入与输出令牌数（用于记账；见下表字段） |
| 认证 | 密钥放在一个环境变量中；配置文件只写该变量的名字 |
| 网络 | 运行机器能访问该 API 地址（云端会话的网络有白名单，真实调用通常在本机运行） |

已实现的两种协议（agents/llm.py `HttpClient`）：

| `api` | 默认地址 | 请求 | 读取的响应字段 |
|---|---|---|---|
| `anthropic` | `https://api.anthropic.com/v1/messages` | 头：`x-api-key`、`anthropic-version: 2023-06-01`；体：`model`、`max_tokens`、`temperature`、`system`、`messages=[{role:user}]`。N 个候选发 N 次请求 | `content[].text`（type 为 text 的块）、`usage.input_tokens`、`usage.output_tokens` |
| `openai` | `https://api.openai.com/v1/chat/completions` | 头：`authorization: Bearer <key>`；体：`model`、`n`、`max_tokens`、`temperature`、`messages=[system, user]` | `choices[].message.content`、`usage.prompt_tokens`、`usage.completion_tokens` |

OpenAI 兼容协议也适用于提供同样接口的其他服务或本地服务（如 vLLM、Ollama 的兼容端点）：把 `base_url` 设成它的地址即可。若服务不支持 `n`，只会返回一个候选；这时把第一阶段的 `candidates` 设为 1，或改用 anthropic 协议的逐次请求方式。

接入第三种协议：在 agents/llm.py 中给 `HttpClient._send` 加一个分支（或写一个 `Client` 子类），实现 `_send(system, prompt, n) -> (texts, input_tokens, output_tokens)`，并把新名字加入 `api` 的允许值。预算、缓存与记录由基类 `Client.complete` 统一处理，子类不需要关心。

## 3. 配置文件

示例：`artifacts/cp9_v1/agent_config.example.json`（预算为 0，任何调用都会在发送前被拒）。字段（未知字段一律报错；任何形如 `sk-…` 的值被当作密钥而拒绝整个配置）：

```json
{
 "budget": {"max_calls": 200, "max_tokens": 2000000, "max_cost_usd": 10.0},
 "cache_dir": "/path/outside/the/repo/llm-cache",
 "knowledge": "/path/to/sealed/knowledge",
 "models": {
  "primary": {"model": "<模型 id>", "api": "anthropic", "key_env": "ANTHROPIC_API_KEY",
              "pricing": {"input_per_million": 0.0, "output_per_million": 0.0},
              "temperature": 0.8, "max_output_tokens": 2048, "timeout": 120},
  "second":  {"model": "<另一模型 id>", "api": "openai", "key_env": "OPENAI_API_KEY",
              "base_url": "https://api.openai.com/v1/chat/completions",
              "pricing": {"input_per_million": 0.0, "output_per_million": 0.0}}
 },
 "stage1": {"model": "primary", "candidates": 3, "rounds": 4, "stall_rounds": 2, "window": 10, "k": 5},
 "stage2": {"analyst": "primary", "proposers": ["primary", "second"], "rounds": 2, "window": 20, "k": 5,
            "context_limit": 12000, "analysis": true, "exchange": true}
}
```

| 字段 | 含义 |
|---|---|
| `budget` | 全部模型共用的上限：调用次数、令牌总数、美元。每次调用发送前按估算检查，超出即停止该阶段（记为 `budget_exhausted`）。用户定的第一次授权运行上限为 US$10（D12） |
| `cache_dir` | 响应缓存（按请求 SHA-256）。相同请求再次运行不计费、结果可复现。放在仓库之外 |
| `knowledge` | `artifacts/cp8_v1/build_knowledge.py` 生成的封存知识目录（K1 文档、K2 库索引、K3 修复记忆）；省略则不做检索 |
| `models.<名>.pricing` | 每百万输入与输出令牌的美元单价，按服务商价目表填写；为 0 时费用记为 0、只有调用数与令牌数限制有效 |
| `stage1` | `model` 指向 `models` 中的名字；`candidates`（N）、`rounds`、`stall_rounds`（连续多少轮未接受即停止）、`window`（错误前后行数）、`k`（每个知识来源的条数） |
| `stage2` | 省略则只运行第一阶段。`analyst` 做失败分析；`proposers` 为 1–3 个模型名（D8 要求 2–3 个不同模型；1 个只用于消融）；`context_limit` 为整份文件上下文的字符上限；`analysis`、`exchange` 为消融开关 |
| `stage1.sources`、`stage2.sources` | 使用的知识来源，默认 `["K1","K2","K3"]`；`[]` 为无 RAG（消融，第 6 节） |
| `reviewer` | 审查代理使用的模型名（D9，只用于消融；第 6 节） |
| `view` | `{"comments": true}` 让模型看到注释（D10 的消融；文件名仍匿名） |
| `embedding` | 嵌入检索的模型（3.4 节的消融；第 6 节）；省略则用 BM25 |

`window`、`candidates`、`rounds` 目前是暂定值，由第一次授权运行在 CP4 基准 dev 划分上确定（PROMPTS 4.8）。

## 4. 运行与费用控制

1. 构建知识目录：`python -B compile_repair/artifacts/cp8_v1/build_knowledge.py <K1 文档根> <输出目录> --index <CP5 离线索引> [--memory <targets.json> <运行目录>]...`（K1 文档由 `artifacts/cp7_v1/fetch_docs.py` 获取）。
2. 在环境变量中放入密钥（例如 `export ANTHROPIC_API_KEY=...`），复制示例配置并填写模型、单价与预算。
3. 先用 `artifacts/cp8_v1/dry_run.py` 在真实单元上做零费用的模拟运行，确认提示构造与泄露检查无误。
4. 运行 `repair ... --agent-config <配置>`。预算用尽时流程照常结束，未修复的单元记为未修复。
5. 第二阶段与“给第一阶段同等额外预算”的对照（CP9 验收、CP10 消融）：同一批单元跑两份配置，A 为 stage1 + stage2，B 为只有 stage1 且 `rounds` 增加到使 `budget.max_calls` 与 A 实际用量相同；比较修复率与费用。

## 5. 运行后留下的记录

| 位置 | 内容 |
|---|---|
| `units/<id>/llm_calls.json` | 本单元的每次调用：用途（language_check、stage1_repair、stage2_analysis、stage2_propose、stage2_exchange）、模型、请求 SHA-256、是否命中缓存、输入输出令牌、费用、耗时、错误；本单元结束时的预算快照与停止原因 |
| `units/<id>/repair_steps.json` | `agent_round`：阶段、轮次、知识条目 id、被拒补丁及原因、有效候选数、第二阶段的失败分析与扩展上下文标题、票数；每个候选的试编译结果（`agent` 字段）；`agent_end` 的停止原因 |
| `result.json` 的 provenance | 被接受的代理改动，步骤为 `stage1` 或 `stage2`，等级为 rewrite（改写错误行）或 addition（插入） |
| `summary.json` | `llm_calls`、`cost_usd` 累计 |
| `seal.json` 的 `tools.agent` | 配置中的模型、阶段参数与预算（不含密钥；只有环境变量名） |

密钥从不进入请求记录、缓存文件、日志或任何产物；测试 `test_http_client_reads_the_key_from_the_environment_only` 核对这一点。

## 6. 消融开关（CP10，PROMPTS 3.9）

每个消融就是一份配置文件；同一批单元上跑多份配置，由 `evaluate`（第 7 节）对照。全部模板在 `artifacts/cp10_v1/ablations/`（预算为 0），示例计划为 `artifacts/cp10_v1/ablation_plan.example.json`。

| 消融 | 配置写法 |
|---|---|
| 无 RAG / 去掉某个知识来源 | `stage1.sources`、`stage2.sources` 设为 `[]` 或去掉其中的 K1、K2、K3 |
| 嵌入检索代替 BM25 | 加 `embedding` 段（下表）；精确键仍先取，其余按余弦相似度 |
| 候选数 N | `stage1.candidates` |
| 单模型与异构模型 | `stage2.proposers` 只写一个模型名，或写 2–3 个不同模型 |
| 第二阶段与“第一阶段同等额外预算”的对照 | A：stage1 + stage2；B：去掉 `stage2`，把 `stage1.rounds` 加大，使 B 的调用上限与 A 的实际调用数相同 |
| 无失败分析 / 无交流轮 | `stage2.analysis: false` / `stage2.exchange: false` |
| 加入审查代理（D9） | `reviewer: "<模型名>"`：通过编译、本应被接受的候选先问审查模型是否保持行为，答 KEEP 才接受，否则试下一个候选 |
| LLM 视图中注释可见（D10） | `view: {"comments": true}` |

嵌入模型的要求与写法（agents/llm.py `EmbeddingClient`）：OpenAI 兼容的 `/v1/embeddings` 接口，请求 `{"model", "input": [文本…]}`，读取 `data[].embedding`（按 `index` 排序）与 `usage.prompt_tokens`；每批 `batch` 条（默认 64），与对话模型共用预算、缓存与记录（用途 `embedding`）。

```json
"embedding": {"model": "<嵌入模型 id>", "api": "openai", "key_env": "OPENAI_API_KEY",
              "base_url": "https://api.openai.com/v1/embeddings", "pricing": {"input_per_million": 0.0}, "batch": 64}
```

## 7. 评估计划与报告（CP10）

`compile_repair evaluate --plan <计划.json> --output <新目录>`：每个变体在同一批单元上运行，写出 `report.json`（记录）与 `report.md`（摘要），以及每个变体的逐单元 `rows.jsonl` 与运行目录。

```json
{
 "seed": 20261129,
 "baseline": "full",
 "real": [{"name": "DAppSCAN failures", "targets": "<CP6 格式的 targets.json>", "limit": 120}],
 "benchmark": {"bases": "compile_repair/artifacts/cp4_v1/bases.jsonl.gz", "corpus_root": "<DAppSCAN-source 目录>",
               "recorded_prefix": "DAppSCAN@66a56619c44770e05c2db600fa6468115ff0dcd5/DAppSCAN-source/",
               "operators": ["missing_base_contract", "syntax_error"], "per_operator": 5},
 "variants": {"rules": null, "full": "<配置.json>", "no_rag": "<配置.json>", "single_model": "<配置.json>"}
}
```

- `real`：真实失败单元（字段 unit_id、corpus、primary、path、sha、project_root）；`limit` 按 SHA-256(seed:unit_id) 排序后取前若干个，可复现。每个单元运行后核对输入文件未变，变了即停止。
- `benchmark`（可选）：单文件 CP4 基础按算子破坏、修复后与原图比较（evaluation/benchmark.py `damage_repair_sample`，即 CP6 mini-benchmark 的评分）；每种内容只用一次。
- `variants`：`null` 为只用确定性规则；其余为第 3 节的配置文件。`baseline` 是消融表比较的对象。
- 报告的表（PROMPTS 3.9）：每一步的贡献（按语料、按失败类别：环境、确定性、第一阶段、第二阶段，以及参与的各步骤）；外部语料的修复率、改动等级分布、调用、令牌、费用与每次成功的费用；破坏-修复基准（修复、exact、graph_equal、屏蔽元数据哈希后的 exact、恢复原字节）；消融表（相对基线的成功数、多修复、少修复、调用、费用、停止原因）。下游检测按改动等级的报告在 D13 之后。
- 可复现性：报告记录计划文件与每份配置的 SHA-256、代码提交号与是否有未提交改动（`code_dirty`）、种子、单元列表及其哈希、基准样本；LLM 响应缓存（`cache_dir`）使重跑不再计费。

