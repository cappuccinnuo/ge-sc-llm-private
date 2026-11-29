# CompileRepair CP10 报告：全量评估与消融（修改 AI：Claude，2026-11-29）

规格：PROMPTS r2.41 §4.10；记录：docs/CHANGE_LOG.md §87；证据：artifacts/cp10_v1/；接口说明：docs/AGENT_INTERFACE.md 第 6、7 节。

## 开始前对 CP9 的核对
工作树与 GitHub 一致（da05961ca）；逐条对照 PROMPTS 3.6 发现计票未按规范化格式、失败分析只读最近 8 个被拒补丁，两处已修正并加测试（CP9_REPORT.md 更正节）。其余条目与验收项（交流轮只在全部失败时出现）成立；同等预算对照与真实修复率仍待接入模型。

## 实现
- `evaluation/report.py`：评估运行器与 3.9 节全部表（贡献、语料、基准、消融），报告记录可复现所需的哈希与提交号。
- `evaluation/benchmark.py`：可接受代理的破坏-修复样本函数。
- `agents/`：知识来源选择、嵌入检索、审查代理、注释可见四个消融开关；`agents/llm.py EmbeddingClient`；`rag/retrieve.py` 嵌入排序。
- `cli.py`：`evaluate`。
- 测试 `tests/test_cp10.py` 18 项；非测试文件 29 个，未新增。
- 与 PROMPTS 的差异：无。审查代理（D9）只作为消融开关实现，不进入主配置。

## 真实验收

| 项 | 预期 | 实际 | 来源 |
|---|---|---|---|
| 每一步贡献、语料、基准、消融、费用的表 | 生成且可复现 | 两个变体在 171 个单元上生成全部表；报告含计划、配置、单元哈希与提交号 | artifacts/cp10_v1/evaluation_report_cloud.json |
| 占位配置 | 不调用、不改结果 | 0 次调用，表与只用规则逐项相同 | 同上 |
| 生产测试 | 全部通过 | 1,364 passed / 6 skipped | artifacts/cp10_v1/production_tests_cloud.json |
| MANDO | 843 个图不变 | passed=true | artifacts/cp10_v1/mando_check_cloud.json |
| 代理各变体的修复率与费用、消融结论 | 报告 | 未运行（等 D12 接入模型） | — |

## 测试与开发记录
新测试起初三处写错（目录未建、被选中的试验标记为已接受、嵌入示例的相似度为 0），改正测试。评估报告起初不记录工作树是否有未提交改动，加 `code_dirty`。

## 归档与复现
`compile_repair evaluate --plan artifacts/cp10_v1/evaluation_plan_cloud.json --output <新目录>`（路径换成本机语料）；消融模板与示例计划在 artifacts/cp10_v1/ablations/ 与 ablation_plan.example.json。

## 停止位置与后续边界
不调用模型的部分完成。需要用户：D12 接入模型（首次上限 US$10）后运行 ablation_plan；D13（下游检测）之后补按改动等级的检测结果。
