# Claude MANDO-HGT 五次重复实验交接

- 源码仓库：cappuccinnuo/ge-sc-llm-private，mandohgt 分支。
- 固定提交：8acd68606d09ada10081fcd80ace28c7904545d8。
- 独立工作目录：/home/zhao/SmartContract/ge-sc-llm-mandohgt。
- 环境：现有 /home/zhao/miniconda3/envs/mando；用户要求沿用 MANDO-LLM 环境。
- 范围：仅源码；七类 × 节点/合约两级 × 每类五次，共 70 次。
- 参数：node 100 epoch，contract 50 epoch，--repeat 5，--seed 1（默认），--labels authors（默认）。
- 每次模型重新初始化；repeat=5 不表示逐次显式使用种子 1～5。
- 原始作者代码和 Claude 封装不作修改。
- 基线：b_paper_range_seed1_20261129_v1，七类两级共 14 次、seed=1；指标及输入哈希见 baseline_comparison_input.json。

## 当前进展

1. 已拉取并固定分支，独立 worktree 创建成功。
2. 已安装系统 Graphviz 开发库及 uv。
3. 按用户后续要求停止新 Python 3.8 环境安装；未删除其已下载文件。
4. 已在原 mando 环境补齐两个直接依赖及一个传递依赖；原有包版本未变。
5. 作者构图模块、节点/合约训练入口均导入成功，CUDA 识别 RTX 3050 Laptop 4GB。
6. 正在执行 python -m mandohgt fetch；构图、verify、正式训练尚未开始。

## 执行约定

联网阶段全部完成且 verify 输出 all checks passed 后，才启动 tmux 内的离线训练。模型训练及报告生成只读取本地文件；GitHub 发布需要联网。Windows AC/DC 自动睡眠和休眠超时均已核验为 0。任一步骤失败即保存原始日志并停止；仅按用户预先指定的 CUDA 故障/OOM 处理 CPU 回退。

日志与状态：execution.json、各阶段 .log/.exit 文件；正式结果使用 Claude 原生 report.json、run.json、test_report.json。

已建立 tmux 会话 mandohgt-repeat5-20261129：等待 fetch 成功后依次 build → verify → node/contract 各 --repeat 5 → report → 与旧结果对照。任一步骤失败即停；仅 CUDA OOM 按原指令回退 CPU。完成后发布结果分支需要联网。

联网准备完成：fetch 退出码 0，作者提交一致，vendored 文件无差异，20 个编译器 SHA256 全部通过。剩余构图、验收、训练和报告可离线执行；当前处于构图阶段。离线就绪记录见 offline_readiness.json。

正式训练及报告生成完成：14 组各 5 次，共 70 次；report.json、comparison.json、COMPARISON.md 已生成，结果分支发布待联网执行。

补充验收：70/70 完成，全程 RTX3050；重新读取 14 份原始 test_report.json，各有 5 次记录，重算均值/样本标准差均与 report.json 一致；全部阶段退出码为 0，源码无修改。训练约 62 分钟，构图约 19分43秒。未声称逐次检查点独立复算；原作者仅覆盖保存最终权重。
