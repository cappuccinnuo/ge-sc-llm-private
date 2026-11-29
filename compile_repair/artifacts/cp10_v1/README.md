# CP10 证据：全量评估与消融（不调用模型的部分；修改 AI：Claude，2026-11-29）

规格见 PROMPTS r2.41 §4.10，记录见 docs/CHANGE_LOG.md §87，计划文件与消融开关的写法见 docs/AGENT_INTERFACE.md 第 6、7 节。没有真实 LLM 调用，费用 0。

## 实现

- `evaluation/report.py`：`run_evaluation`（读计划，在同一批单元上运行每个变体，核对输入未变，写 report.json、report.md 与逐单元 rows.jsonl）；`contribution`（成功单元最后起作用的阶段：环境、确定性、第一阶段、第二阶段，以及参与的步骤）；`evaluation_row`；`contribution_table`（按语料、按失败类别）、`corpus_table`（修复率、改动等级、调用、令牌、费用、每次成功的费用）、`benchmark_table`（修复、exact、graph_equal、屏蔽元数据哈希后的 exact、恢复原字节）、`ablation_table`（相对基线的多修复与少修复、调用、费用、停止原因）；报告记录计划与配置的 SHA-256、代码提交号与是否有未提交改动、种子、单元列表哈希、基准样本。
- `evaluation/benchmark.py`：`single_file_run`、`damage_repair_sample`（CP6 mini-benchmark 的破坏-修复-评分，接受代理，供每个变体使用）。
- 消融开关（agents/）：知识来源选择（`sources`，`[]` 为无 RAG）、嵌入检索（`embedding`，agents/llm.py `EmbeddingClient` + rag/retrieve.py）、审查代理（`reviewer`，D9）、注释可见（`view.comments`，D10）；候选数、单模型与异构、无分析、无交流、同等预算对照沿用 CP9 的配置项。
- `cli.py`：`evaluate --plan <计划> --output <新目录>`。
- CP9 的两处更正（计票按规范化格式；分析读全部被拒补丁），见 CP9_REPORT.md 末尾。
- 非测试文件仍为 29 个；测试 `tests/test_cp10.py` 18 项（含经本地模拟的 OpenAI 兼容服务走通真实 HTTP 客户端的端到端评估）。

## 云端核验

| 核对 | 结果 |
|---|---|
| 生产测试 | 1,364 passed / 6 skipped（production_tests_cloud.json；CP9 为 1,346 / 6） |
| MANDO（不传代理） | passed=true：843 个图不变（mando_check_cloud.json） |
| 评估运行（evaluation_report_cloud.json / .md） | 计划 evaluation_plan_cloud.json：CP6.5 目标中按种子取 120 个真实单元，加 17 种单文件算子各 3 个破坏样本（共 51 个，每种内容一次；closure_version_conflict 在单文件基础上没有位置）；两个变体 `rules`（只用规则）与 `agents_placeholder`（CP9 配置模板、预算 0） |

两个变体的全部表逐项相同（171 个单元中 54 个成功，多修复 0、少修复 0），`agents_placeholder` 的 117 个失败单元都在发送前因预算为 0 停止（`stage1:budget_exhausted, stage2:skipped:budget_exhausted`），没有发出任何请求：配置占位可以直接用于真实运行，只需填写模型、单价与预算并设置密钥环境变量。

只用规则时的结果（同一报告）：
- 真实单元按语料：DAppSCAN 25 个成功 7（环境 3、确定性 4）、SOChecker 88 个成功 16（确定性 16）、Trace_repo 6 个成功 4、Trace_on_chain 1 个成功 0。
- 破坏-修复基准（每种 3 个）：docstring_error、duplicate_definition、pragma_missing_semicolon_candidate、syntax_error、unbalanced_structure、unterminated_pragma 均 3/3 且 exact；undeclared_identifier 2/3 exact；unsupported_disjunction 2/3 exact；missing_base_contract 1/3（graph_equal 但不 exact）；codegen_only 3/3 经 AST-only 成功但都不 exact；encoding 1/3（未改动即编译）；declaration_error、multiple_license_or_pragma、parser_error_other、type_error_other、unimplemented_feature、unsupported_expression 为 0/3（交代理）。

这次运行在 da05961c 之上带着 CP10 尚未提交的改动进行（报告当时还没有记录未提交状态，之后加入了 `code_dirty`）。

## 接入模型后（D12）

- `ablations/`：PROMPTS 3.9 每个消融一份配置模板（full、no_k1、no_k2、no_k3、no_rag、embedding_retrieval、candidates_1、candidates_5、single_model、stage1_equal_budget、no_analysis、no_exchange、reviewer、comments_visible），全部可加载、预算为 0。
- `ablation_plan.example.json`：用这些模板加只用规则的变体组成的计划；填写语料路径、模型与预算后运行 `evaluate`。`stage1_equal_budget` 的 `budget.max_calls` 应设为 full 实际用掉的调用数。
- 首次授权运行的总费用上限为 US$10（D12）；所有变体共用 `cache_dir` 时，相同请求只计费一次。
- 下游检测按改动等级的报告在 D13 之后。

## 文件

`evaluation_plan_cloud.json`、`placeholder_agents_cloud.json`、`evaluation_report_cloud.json`、`evaluation_report_cloud.md`、`rows_rules_cloud.jsonl.gz`、`rows_agents_placeholder_cloud.jsonl.gz`、`mando_check_cloud.json`、`production_tests_cloud.json`（路径中的 `<scratch>` 为云端语料副本的根）。
