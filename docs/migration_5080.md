# RTX 5080 全创新整合分支

本分支由用户于 2026-11-14 要求创建，用于在新环境从 GitHub 获取全部已有创新，后续从源码重新构图、生成特征和训练权重。

## 当前状态

（2026-11-16 更新）分支整合、历史路径解耦与从零运行入口均已完成：hcg → dfg → nodesem → edgesem 只依赖重新生成的输出，七类均经 CI 验证；仓库已按分层结构整理（见根目录 README）。尚未完成：RTX 5080 环境（Docker 与固定依赖）及在 5080 上的完整重生成与训练。下文按时间记录各阶段；2026-11-14 时的初始说明保留在“纳入的分支”等节。
原 main、ddg-v1.1-correctness、dfg-v2、node-sem、edge-sem、compile-repair 分支及原工作目录保留。
这里“全部”指下表截止提交的 Git 已跟踪内容；本机未跟踪的模型、图、缓存和环境不因建分支自动加入 Git。

## 纳入的分支

| 来源 | 截止提交 |
| --- | --- |
| main | e76285a67a79dc5664c98309a8f2f32cd7342779 |
| ddg-v1.1-correctness | e7bcb8496d265c61e4d27566f78d26baa9e37594 |
| dfg-v2 | 1447c271a930edb26350f004ba8c63be70f1d2b7 |
| node-sem | 306c135b8a4f0c79b092e2690b0f0d10962f5290 |
| edge-sem | 88cc13a77538d327c54057f74ed42bc8d73fa298 |
| compile-repair | 0e6830edc00976e7df618e4d0b6ab28afd60cc26 |

所有列出的提交均为本分支祖先。核验记录见 [分支清单](docs/rtx5080_branch_manifest.json)。

- DFG v1.1、状态/控制依赖和完整 DFG v2：scripts/DFG/。
- 节点增强 CODE、CTX、STATIC、教师/学生模块及已跟踪结果：scripts/node_sem/。
- 边关系、边属性、边增强 HGT 及 EP9 结果：scripts/edge_sem/。
- 编译修复、Slither 图事实和 CP2.2 验收：compile_repair/。当前到 CP2.2，CP3 未执行；遵循该模块既有审查边界。
- main 的历史交接和归档提交已合入；其交接正文已包含在较新的 EdgeSem 文档前缀中。

合并没有修改算法：EdgeSem 起点的全部已跟踪文件仅 DFG PROMPTS 更新为该分支最新方案；compile_repair 子树与其截止提交逐文件 Git 对象一致。新加的本页、清单和交接追加属于本次整合说明。
main 的 README 冲突保留当前仓库内的集成入口；auto_version_solc.py 只在 main 多出三个前导空行，保留原代码字节。

## 在另一台机器获取

    git clone --branch rtx5080-rebuild https://github.com/cappuccinnuo/ge-sc-llm-private.git
    cd ge-sc-llm-private
    git branch --show-current
    git rev-parse HEAD

私有仓库访问使用新机器自己的 GitHub 授权。该命令获取代码与 Git 跟踪的结果记录，不会复制本机 conda 环境或未提交权重。

## 后续迁移边界

1. 新建支持 RTX 5080 的环境并验证 PyTorch、CUDA、DGL 的组合；现有 requirements.txt 记录的是旧参考环境，不能视为新环境安装完成。
2. 复用现有 compile_repair 和 tree-sitter 工具评估构图接入，明确节点粒度、源码锚点及独立的标签投影规则；不能直接把 Slither IR 节点当作原语句节点。
3. 将历史任务/绝对路径/8H plan 的接入改为新数据集清单；旧计划、seal 和结果作为历史证据保留。
4. 新图需要新生成 DFG 证据、CODE/CTX/STATIC、边属性及训练初值和权重。算法代码复用不代表旧逐节点数组可直接转用。
5. 外部预训练模型按固定 revision 下载；项目训练权重重新训练。Pre-trained-model、解析器编译产物、部分原始标注和外部依赖需要单独准备。
6. 原名视图作为后续主实验意图；匿名视图保留历史实现和对比接口。文档中更早批次的视图选择仍解释其历史批次，不自动覆盖新计划。
7. 在新图、同一标签和划分下重新建立基线与增强配置对照；全部创新代码同处一分支不代表三个模块叠加后的模型已经完成联合验收。
8. 先完成干净克隆的端到端验收，再开展正式批次。最终服务器实验另行登记；旧本机的显存限制不作为新环境的固定限制。

本次没有启动训练、安装依赖、重建图或改写历史实验配置。

## 2026-11-15：从源码构图（第 2 项）

`python -m hcg build` 已实现从源码构建七类 HGT 输入图，结果与作者图结构完全一致，详见 hcg/README.md。DFG v2、NodeSem、EdgeSem 改读新图并登记其余五类尚未进行。

## 2026-11-15：DFG 接入新图与项目重构（第 3、4 项）

- DFG 实现移入顶层 `dfg/` 包（schema / analysis / graph / model / inputs / store / train），直接读取 `python -m hcg build` 的输出，七类均已登记：`python -m dfg build`、`python -m dfg train`、`python -m dfg report`，详见 dfg/README.md。
- 等价性：新包对 7 类 × 2 任务 × F0–F3 的图内容指纹与重构前 `scripts/DFG` 代码逐位一致；重入/访问控制四任务的每个 profile 关系边数、fold0 五个 profile 初始参数摘要、全部节点匿名代码、30 个嵌套折、重复组划分均与封存的 Prompt 8 证据一致（tests/dfg/）。
- 发现并修复：CI 未固定 pydot（装到 4.x），而 DFG 投影调用了 pydot 3 起删除的 `quote_if_necessary`，新环境下 DFG 直接报错；`dfg` 改用 hcg 的 quote（七类 226,898 个字符串上与 pydot 1.4.2 结果一致），CI 固定 pydot==1.4.2。此修复也使 NodeSem 19 个原先失败的测试通过。
- 训练默认用 hcg 标签（10 月 10 日公开标注策略）与原名特征；`--features anonymous` 保留 8H 的匿名视图。L-audit 诊断标签、G0P 安慰剂、封存/收据/修订层不在主线，保存在归档分支 `archive/pre-restructure-2026-11-15`。
- `scripts/DFG` 只保留 NodeSem/EdgeSem 仍在导入的 131 个旧模块（集成这两个模块时再移除）；已迁移模块经 `scripts/DFG/__init__.py` 的导入映射指向 `dfg` 中同一模块对象。DFG 产物（约 5 GB）与 `scripts/verify_{e23,h1,h2}_archive.py` 已从主线移除；新训练结果写入不跟踪的 `runs/`。
- EdgeSem 对 HGT 层源码的导入时 SHA 检查改为测试（tests/dfg/test_units.py），所继承的层代码未变。

## 2026-11-16：NodeSem 接入新图（含 LLM）与重构

- 复查：发现并修复 `dfg.train` 两处问题——未检查 DFG 图是否由当前 HCG 构建；续跑时不同配置的结果可能混入同一目录（均已拒绝）。另发现移植时节点任务 OneCycle `div_factor` 误用 20，8H 实际为 25（合约任务 20），已修正并加测试固定两类任务配置。
- NodeSem 移入顶层 `nodesem/` 包（inputs、text、facts/、context、static、pipeline、store、encode、llm/、student、features、model、init、train），读取 `data/hcg` 与 `data/dfg`，七类均可运行：`python -m nodesem analyze|encode|describe|train|report`，详见 nodesem/README.md。按用户决定包含全部配置（S0o/S1o/S2/S3/S3m/S4/S4g/S4m/S4-noG/S5/S6/S8，含 LLM 教师与学生）。
- 等价性：分析阶段（代码文本、facts、CTX、STATIC）在七类 × 两任务上与原 NodeSem 代码逐位一致；重入/访问控制与封存产物逐文件一致（访问控制 6 个节点的状态读取列表顺序随图边顺序不同，内容相同）；新图上的 LLM 提示共 4,485 个缓存键，与封存 llm_v3 完全相同，因此原机器上的回复缓存可直接复制到 `data/nodesem/llm_cache` 复用；S0o/S2/S4 × G0/G3R 的 fold0 初始权重与封存 N-A 摘要一致；教师文本路径在合成回复上与原代码逐行一致。
- `scripts/node_sem` 只保留 EdgeSem 仍导入的 15 个模块与测试夹具（集成 EdgeSem 时移除），其余 5,014 个文件（含约 6 GB 产物）已从主线移除，保存在归档分支；EdgeSem 测试结果与清理前逐项相同。
- 编码器与 LLM 在 GPU 上以 fp16 运行（与原实验一致），向量与旧结果在 fp16 精度内一致而非逐位一致。

## 2026-11-16：EdgeSem 接入新图与重构；移除旧目录

- EdgeSem 移入顶层 `edgesem/` 包（schema、graph/（F4 = F3 + MOD_APPLY/CALL_SITE/GUARDS）、attributes/（74 位边属性）、pipeline、store、model/（关系物化、类型化初值、边感知 HGT、安慰剂、构建与校验）、train），读取 `data/hcg` 与 `data/dfg`，facts 由 `nodesem.facts` 从同一输入重算，不依赖 NodeSem 存储。七类两任务均可运行：`python -m edgesem build|train|report`，详见 edgesem/README.md。
- 训练沿用冻结的 P2：DFG 任务配置、patience 51（固定 50 轮）、严格最小内验证损失选 best；每折所有 profile 由该折构造种子下全新的 G3R 锚点派生（G3R、G3R-T、G4R、G4R-P、G3R-TA、G4R-A、G4R-Api、G4R-AC）。折、标签、节点 token 与 `dfg.train` 同一任务一致（hcg 标签；`--features anonymous` 仅替换 token，边属性始终原名视图）。EdgeSem 的 G3R 是其自身基线（`dfg.train` 的 G3R 由 G0 家族初始化）。
- 等价性：新图上 F4 边与旧 EdgeSem 代码逐条一致，并与封存 f4_v2 四个任务（重入/访问控制 × 节点/合约）按源码锚点与证据完全一致；重入/访问控制节点任务的边属性（31,372 / 21,830 行）与封存 ep6 逐位一致；7 个已训练 profile 的初始参数摘要与封存 EP7–EP9 一致（两任务 × 7 profile × 10 折共 140 个，本地逐一核对；CI 测试核对 fold 0 与 fold 9）。七类 14 个任务的新包输出与旧代码在新图上的输出一致（tests/edgesem/reference/old_code.json）。
- 发现并修复：networkx ≥ 3.5 的 `immediate_dominators` 不再包含起点，旧 EdgeSem 在新环境中计算支配位时会 KeyError（或把入口判为不自支配）；已补回根节点映射，与封存时的 networkx 2.6.3 语义一致，并加单元测试模拟新行为。
- 发现并修复（上一轮引入）：DFG 重构删除了 `scripts/DFG/dfg_v2/validate_slither.py`，但 compile_repair 仍延迟导入其中的编译器清点函数；所需 5 个函数已原样移至 `compile_repair/toolchain/inventory.py`。compile_repair 经旧别名导入的 frontend/ir 改为直接导入 `dfg.analysis`（同一模块对象）；`metadata_refs` 读取的注册表常量内联（数值不变）。
- 移除 `scripts/edge_sem`（含约 6 GB 封存产物）、`scripts/node_sem`、`scripts/DFG`（含别名映射与 dfg_v2）；全部保存在归档分支 `archive/pre-restructure-2026-11-15`。新主线的 hcg → dfg → nodesem → edgesem 只依赖重新生成的输出。

## 2026-11-16：仓库根目录整理（不含 compile_repair）

- MANDO-LLM 基线收入 `mando/` 包：`sco_models` → `mando/models`，`process_graphs` → `mando/graphs`（两者文件逐字节未变，CFG_solidity.py 的 SHA 固定仍成立），`graph_classifier.py`、`node_classifier.py` → `mando/`，`infer_smart_contract.py` → `mando/infer.py`；以 `python -m mando.graph_classifier` 等方式运行。根目录基线测试移至 `tests/mando/`（tree-sitter 测试改用 hcg 的平台语法目录，不再依赖仓库内的 macOS 二进制）。hcg、dfg、edgesem 的导入随之更新；`dfg/model/hgt.py` 仅改导入行，EdgeSem 对它的 SHA 固定值同步更新。
- `scripts/labeling_v2/safe_graph.py` 的受限读图函数原样移入 `hcg/store/io.py`（`read_audited_graph`），dfg 改用它；`Test_code/label_pipeline/artifacts/public_endpoints_verified_v1`（标签策略参考输出）移至 `tests/hcg/reference/`；hcg 单元测试中对旧编码脚本的比较改为内联原函数。
- 移除 `scripts/`、其余 `Test_code/`、`t_test.py` 与 `experiments/` 下 4 个上游实验脚本（保存在归档分支 `archive/pre-root-tidy-2026-11-16`）。
- 文档：新根目录 README（项目、目录结构、环境、端到端命令）；上游 README 与分类器快速入门合并为 `mando/README.md`；本文件移至 `docs/migration_5080.md`；HANDOVER、Prompt 8 归档与 2026-10-07 训练变更记录移至 `docs/history/`。
- 未改动：`compile_repair/`（仍在开发），以及它按路径依赖的根目录 `auto_version_solc.py` 和 `experiments/ge-sc-data/`。

## 2026-11-17：RTX 5080 环境（docker/）

- `docker/`：基于 NVIDIA DGL 容器（默认 25.05：CUDA 12.9、DGL 2.5、Python 3.12；可用 `--build-arg BASE=nvcr.io/nvidia/dgl:25.08-py3` 改用 CUDA 13.0 的 25.08）的镜像（Dockerfile，含为 sm_120 编译的 llama-cpp-python 0.3.19）、`run.sh`（挂载仓库与缓存、GPU、以当前用户运行）、`check_env.py`（GPU 与算力、PyTorch 是否含 sm_120、DGL GPU 内核与 CPU 结果一致、tree-sitter 语法编译、llama.cpp GPU）、`smoke.sh`（单类别：环境检查 → 单元测试 → 该类别 Dataset A 等价性测试 → 各阶段 fold 0、2 轮，逐步计时，输出在 runs/smoke/）。使用说明见 `docker/README.md`。
- `requirements.txt` 重写为 PyTorch + DGL 之上的全部依赖（CI 与 GPU 镜像共用）；CI 改为安装该文件。
- 为 NumPy 2 / Python 3.12 / networkx 3 所做的修正：`mando/models/tools.py` 的 `np.Inf` → `np.inf`（NumPy 2 已移除）；受限读图函数允许 networkx 3 缓存在图上的只读视图和 NumPy 2 的 `numpy._core` 重建函数（此前对新建图会拒绝）；setuptools 列入依赖（Python 3.12 下 tree-sitter 编译语法需要其 distutils）。
- `.gitignore` 的 `models/` 改为只匹配根目录，`mando/models/__init__.py` 此前因此未被提交，现已加入。
- 尚未在 5080 上验证：NVIDIA DGL 容器官方说明面向 Hopper/Ampere，其 DGL 是否含 sm_120 内核由 `check_env.py` 的 DGL 检查确认；若不含，需要换基础镜像或自行编译 DGL。
- 数值精度：NVIDIA 容器默认强制 TF32 矩阵乘（`TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=1`），在 5080 上 1024×1024 矩阵乘与 CPU 最大差 0.05；镜像改为 `NVIDIA_TF32_OVERRIDE=0`、`TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0`，训练使用完整 FP32（与 CPU/CI 和封存实验一致），`check_env.py` 显式检查 TF32 已关闭。
- CI 费用控制（私有仓库按分钟计费，2026-11 月额度已用完）：每个 PR 只自动运行 unit 作业（约 7 分钟）；七个类别作业（各约 2.5 小时）改为手动触发（Actions → pipeline → Run workflow）或给 PR 加 `full-ci` 标签时运行；只改文档或 docker/ 的提交不触发 CI。完整的 Dataset A 等价性测试改在 5080 上用 `docker/smoke.sh` 运行。

## 2026-11-18：统一的 Hugging Face 下载层（hcg/sources/models.py）

- 问题：5080 所在网络的 TLS 代理对 `HEAD` 返回 `Content-Length: 0`；huggingface_hub 据此认为文件已完整，把 0 字节的 `config.json` 等写入缓存，加载时报 `JSONDecodeError: Expecting value`。大权重文件经 `X-Linked-Size` 报告大小，因此通常不受影响。
- 新的下载层：`PINNED` 登记全部四个模型（CodeT5+ 770M 分词器、CodeT5+ 110M embedding、BGE、Qwen2.5-Coder GGUF；模型 ID 与固定修订版本不变，Transformers/PyTorch/DGL 版本不变）。期望大小与哈希取自 Hub 在固定提交下的文件列表（LFS 为 SHA-256，普通文件为 git blob SHA-1）；`HEAD` 大小为 0 时不采用，改用 `Range: bytes=0-0` 的 `Content-Range` 总长度，再不行用完整 `GET` 的长度；ETag 必须与期望哈希一致；内容先流式写入临时文件，大小与哈希通过后才移入缓存。任何一项无法核验即报错，缓存中不留未核验内容。缓存沿用 Hub 标准布局，已存在且可核验的文件（如权重）保持不动，核验失败的文件（如 0 字节配置）逐个修复；核验后写入记录，之后离线运行无需联网也不再重复计算哈希。
- hcg 分词器、nodesem 的 CodeT5+/BGE 编码器和 Qwen GGUF 均改为从核验后的本地快照目录加载。`python -m hcg fetch` 同时下载并核验四个模型（`--no-models` 跳过；CI 使用该选项），`--diagnose-hub` 对比经代理与直连时 `HEAD`、Range GET、GET 返回的头部，用于判断改写长度的是代理、CDN 还是其他中间层。
- 回归测试 `tests/hcg/test_models.py`（模拟 Hub，无需网络）：HEAD 长度为 0（支持/不支持 Range）、正常下载与离线复用、缓存中 0 字节配置的定点修复且权重不被重新请求或改动、网络失败、下载中断、内容错误、ETag 错误或缺失、文件选择规则、所有加载的模型均已登记且 ID/修订一致、transformers 从核验快照加载。
- NVIDIA 容器自带 Apex；只要 Apex 可导入，transformers 就把 T5 的 `T5LayerNorm` 换成 Apex 的 `FusedRMSNorm`，在 5080 上对 fp16 的 CodeT5+ 编码器报 `expected scalar type Float but found Half`，且其计算方式与原始特征（fp32 累加的 T5LayerNorm）不同。镜像中卸载 Apex（流程不使用它）；`nodesem.encode` 加载 CodeT5+ 后检查所有归一化层均为 transformers 自带实现，否则拒绝编码；`check_env.py` 增加 Apex 检查；新增单元测试。

## 2026-11-18：训练前模型构建提速与计时

- 5080 冒烟测试中，2 轮的单次拟合耗时 16–243 秒，主要花在构建模型而非训练。分析（CPU 性能剖析）发现：`mando.models.graph_utils.get_node_token` 逐节点 `torch.cat` 拼接节点 token，耗时随图规模二次增长（访问控制合约图一次 3 秒，每次拟合调用 8 次）；`get_node_label` 对每个节点重复 `ast.literal_eval` 解析标签字符串。
- 修正：`get_node_token` 改为每类节点收集后一次 `torch.stack`（逐行、dtype 完全相同）；`get_node_label` 对相同标签字符串只解析一次。两者在四张真实图上与原实现逐张量/逐项一致，并加回归测试。DFG、NodeSem、EdgeSem 三处同一拟合（fold 0、2 轮、CPU）前后初始权重摘要、损失曲线、预测与分数完全一致，耗时由 41/47/47 秒降至 16/28/18 秒。
- 三个训练器的 `result.json` 增加 `timing`（fold_setup、build、fit、score、per_epoch，GPU 工作在每个阶段结束时同步计入），日志逐次打印，用于定位 5080 上的剩余开销。


## 2026-11-29：MANDO-HGT 忠实复现（mandohgt/，分支 mandohgt）

- 目的：MANDO-HGT 迁移的基线。上游为 MANDO-Project/ge-sc-transformer（MSR 2023），固定在 `f791a855`；代码原样放在 `mandohgt/upstream/`（21 个文件，逐个核对 git blob id），数据按固定提交稀疏检出到 `data/mandohgt/upstream/`。
- 上游未发布源码轨道的图和 `graph_labels.json`（`.gitignore` 排除 `*.gpickle`、`*.json`），因此用上游自带的 Slither 0.8.0 生成器重建。核验依据为作者发布的节点嵌入矩阵（每行一个节点）和误提交的拒绝服务行级图（`*.gpickle copy`）：7 类 × 行级/合约级 × cfg/cg/cfg_cg 节点数全部一致，拒绝服务行级图的节点属性（含 7,339 个漏洞标签）与边逐项一致，共 135 项检查通过；423/423、846/846 个合约全部编译。
- 复现条件：作者的编译器目录中没有 0.4.10、0.4.11、0.4.13、0.4.16、0.4.18、0.4.20（这些 pragma 回退到 0.4.25）；装上任一版本，作者已编译的合约就会失败，0.4.10 还会使上游 CFG 生成器崩溃。标签使用各类别自己的 SolidiFI `vulnerabilities.json`（上游 `__main__` 写死为重入）。文件顺序无法恢复（上游用 `os.listdir`），改为排序，只影响节点编号。
- 训练：行级原样运行上游 `experiments/node_classification.py`；合约级的上游脚本是字节码配置，按源码集合复述其循环并调用上游的 `nodetype()`、`train()`，标签为 buggy_curated=1、clean=0。报告同时给出全部运行的均值和上游自己的统计量（最好一半运行的均值）。
- 环境：`mandohgt/env/setup.sh cpu|cu111`（Python 3.8；torch 1.8.1、DGL 0.6.1、PyG 2.0.1）。CUDA 11.1 不支持 RTX 5080，忠实基线在 CPU 或 RTX 3050 上运行。云端（CPU）已完成 fetch、build、verify 与两个层级的冒烟训练；单次训练行级（100 轮）约 4 分钟、合约级（50 轮）约 1 分钟，完整协议约 12 小时 CPU。
- 论文参数核对（Nguyen 等，MSR 2023，第 IV.D、V 节）：模型（2 层 HGT、8 头、128 维）、节点特征（节点类型 one-hot）、数据（表 I：846/423，1:1）、70/30 划分、20 次运行取平均、Buggy-F1 与代码一致。两处不一致按论文处理：行级训练 100 轮（上游 README 的检查命令为 50 轮）；合约级学习率 0.0005 → 0.01（与上游 `graph_classifier.py` 相同；`experiments/graph_classification.py` 用的是行级的 0.0002 → 0.005）。上游脚本的 `get_avg_results` 取最好一半运行的均值，与论文所述"平均"不同，报告以全部运行均值为准，并列出论文表 II、III 的数值。拒绝服务合约级 3 次运行 90.15 ± 3.19（论文 89.33）。未决：论文称行级也按 1:1 混入干净合约，而上游行级脚本、示例命令与发布的行级嵌入矩阵均只用 423 个有漏洞合约；目前按代码处理。
- 复核两项问题（2026-11-29）：（1）标签。上游 `get_vulnerabilities` 取文件名最后一次匹配的条目，且全流程不按类别过滤（`get_node_label` 对任意类别都记为 1）。在数据上只影响一个合约：SmartBugs 中唯一重名的 `0x627fa62c…`（重入第 94 行、未检查低级调用第 44 行），在重入的行级与合约级集合中被标为第 44 行，产生 5 个误标正例、漏掉第 94 行的 6 个节点（共 11,238 个正例节点）；其他集合无跨类别标签，干净合约无标签。新增 `--labels category`（每个合约只保留本类别的全部漏洞，不改上游代码）：仅重入两个集合内容变化（11,238 → 11,239），其余逐项相同，两种标签均通过 verify。`authors`（默认）保留作为论文基线；比较方法时基线与新方法统一用 `category`。（2）运行计数。原先每个类别只有一个 test_report.json，不区分轮数、学习率、标签或种子，冒烟测试会被计入正式配置。现每个配置一个目录 `runs/<id>/`（id 由层级、标签、轮数、学习率、种子及固定协议常量导出），`run.json` 记录每个类别所用图的内容摘要；已有运行后图内容改变则拒绝续跑。上游生成器每次构建的节点编号不同（按对象地址的集合迭代，固定 PYTHONHASHSEED 也不稳定），文件哈希因此不同而内容相同，故用与编号无关的内容摘要。云端端到端核对：冒烟运行未计入正式配置；拒绝服务合约级 2 次 89.29 ± 5.05（论文 89.33）。旧布局的 `run/` 目录不再使用。
- 环境改为默认复用 MANDO-LLM 的 conda 环境 `mando`（Python 3.7.12、torch 1.8.1+cu111、DGL 0.6.1、Slither 0.8.0、networkx 2.6.3、torch-geometric 1.7.2）：`mandohgt/env/setup.sh` 克隆为 `mandohgt`（不改动 `mando`），以现有版本为约束补装 `requirements-extras.txt`（实际只新增 pygraphviz、py-solc），并拒绝无法复现作者图的环境；`cpu|cu111` 新建 venv 作为备选。云端按 `mando` 的版本搭建同等环境（Python 3.8）：补装只新增 3 个包；7 类、两个层级全部重建，verify 135 项通过；两级训练冒烟通过。另发现：上游调用图按“文件_合约_函数签名”建节点，继承与重写的函数常同键，保留哪一个随构建而变，因此少数合约级集合的独立 `cg` 图在若干调用图节点的源码行上随构建不同（846 个合约中只有拒绝服务一个同键可能翻转标签）；训练用的 `cfg_cg` 节点与标签来自 CFG，四次构建（两种环境）内容完全相同。
- 2026-11-29（晚）：（1）OneCycle 核对。torch 的 `OneCycleLR` 会覆盖 Adam 的学习率，默认 div_factor=25、final_div_factor=1e4：合约级实际为 0.0004 → 0.01 → 4e-8，行级 0.0002 → 0.005 → 2e-8（torch 1.8.1 实测）。作者自己的合约训练器 `graph_classifier.py` 正是 Adam 0.0005 + OneCycle 0.01，即实际同为 0.0004 起步；论文的“0.0005 到 0.01”写的是 Adam 参数。保持作者的调用不变，仅更正文档并新增 `config.effective_schedule` 与对应测试。（2）合约级梯度修正。上游 `HGTVulGraphClassifier.forward` 经 `.tolist()`/`torch.tensor` 池化，只训练最后的线性层（258/3,465,222 个参数，406 个参数张量中 404 个无梯度）。新增 `--pooling differentiable`（`mandohgt/models.py`，子类覆盖 forward，用 `torch.stack`，不改上游代码）：同一权重下输出与原模型完全一致；梯度到达 306/406 个张量，50 轮内 75.7% 参数更新。原模型 `--pooling authors` 保留为默认，已上传的五次结果运行 id 不变。云端拒绝服务合约级修正版 3 次 93.91 ± 5.15（原模型 2 次 89.29 ± 5.05），次数太少，仅说明流程可用。

## 2026-12-02：失败感知语义层（semgraph/，分支 semgraph）

- 在 mandohgt 重建的 MANDO-HGT 图上加边。不改节点、标签和上游边；V1 起每个文件加一个 REVERT 节点。
  - 变体：V1（ICFG）、V2（+经典 CDG + DFG）、V3（+abort/catch/cdep_abort，失败感知）、V3noDFG、P（安慰剂，见下）。
  - P 把 V3 的失败边在文件内按源/目标节点类型随机重连，关系三元组与 V3 完全相同。
  - 设计与门槛见 `semgraph/README.md`。
- Dataset A（category 标签）7 类 × 2 层全部构建：语句匹配 100%，所有集合的 P 三元组都与 V3 相同。
- 训练侧（mandohgt）：
  - `--split fixed|grouped`：固定记录的划分，所有变体共用。
  - `--batch-files`：按文件分批、梯度精确累加；与整图一致，logits 差 ≤5e-7，梯度相对差 ≤2e-6。
  - `--reflect directional`：方向保留。
  - `semgraph compare`：逐类别 Wilcoxon + Holm 校正，加汇总的符号翻转检验。
- 显存：HGT 每层的开销 ∝ 关系三元组数 × 节点数。
  - V3（约 210 个三元组）在 CPU 上整图合约级前向加反向超过 8 GB。
  - 用 `--batch-files 16` 时峰值 2.6 GB（V0 为 1.2 GB）。
  - 在 3050 上跑 V1–P 都应加 `--batch-files`。
- 5080：新栈只有在 `check-batching` 通过、且复现 Dataset A 忠实基线后才采用（与 mandohgt 相同）。

## 2026-12-02（晚）：语义层补全过程间依赖，实验精简

- CDG：加入 Ferrante 的 ENTRY→END 扩充。函数中总会执行的语句控制依赖于入口；经 `call` 边，调用点 → 被调函数入口 → 被调函数语句，形成系统依赖图（SDG）的过程间控制依赖。
- DFG：状态变量不再用 Slither SSA（它不跨内部调用为状态变量编版本，会产生"跨过覆盖写的调用"的错误边），改为在拼接后的函数单元上做到达定义分析，并按调用图不动点计算被调函数摘要：
  - 调用方的写 → 被调函数读入口值（`param`）；
  - 被调函数出口留下的写 → 调用方之后的读（`retval`）。
  - 内部调用、库调用和 `this.f()` 共享存储。
  - 跨交易的存储流不建边（计划中唯一排除的依赖）。
- Dataset A 重建：匹配 100%，P 与 V3 三元组一致，分批等价门槛重新通过。
- 实验精简为 V0、V3、P 三个变体，两个配对检验：V3 vs P（主）、V3 vs V0（次）。
- 3050 估时：5 次重复约 8 小时（行级约 6.2 小时，合约级约 1.9 小时），20 次重复约 33 小时。

## 2026-12-03：Slither 0.8.0 不能放在 Python 3.12 环境里构图

- **能装但需绕过。** `pip install slither-analyzer==0.8.0` 在 Python 3.12 上失败：依赖 `pysha3`（C 扩展）在 3.11 及以上无法编译。用 `safe-pysha3` 替代，再 `--no-deps` 安装 slither-analyzer 0.8.0 与 crytic-compile 0.2.0，可以导入运行。上游生成器另需 `tqdm`、`py-solc`（不是 PyPI 上的 `solc`）。
- **结果不同。** 同一批 Dataset A 合约（7 类各抽取，共 60 个），分别在 Python 3.8.20 与 3.12.3 下抽取事实并建 semgraph 边：
  - 55 个文件完全相同；
  - 5 个不同，只差 `ddep`（函数内局部 def-use），每个文件少几条到十几条，共 35,371 条边中差 31 条；
  - 每个版本自身多次运行结果稳定（3.8 换内存布局、3.12 换 PYTHONHASHSEED），所以是版本差异，不是随机波动。
- **3.12 是错的。** 实例：arithmetic/buggy_43.sol 的 `Post._combineMultiHash`。3.8 在循环头为 `out` 放置 φ，`return out` 能看到循环内 `out[i + 2] = …` 的写入；3.12 漏了这个 φ，返回值只依赖循环前的值。根因在 Slither 0.8.0 与 Python 3.12 的某处行为变化，未进一步定位。
- **另一现象（与版本无关）。** Slither 的 SSA 编号本身会随运行变化（如 `y_2`/`y_3` 互换）。semgraph 的边按定义所在语句建立，与编号无关：多次运行、不同种子的边完全相同。
- **根因（同日补查）。** 这是 Slither 自身的缺陷，与 Python 3.12 无关：
  - `slithir/utils/ssa.py` 的 `is_used_later` 从一个 set 中取节点遍历 CFG，遇到第一个读或写该变量的语句就返回。循环内的元素写入（`out[i] = …`）若先被取到，就判定“之后不再使用”，循环头的 φ 被删。
  - 取出顺序取决于对象地址，因此随 Python 版本或构建而变。3.8 只是碰巧先走到了 `return out`。
  - 最新的 0.11.6 中这段代码相同。
  - 上游 MANDO-HGT 的图只用非 SSA 的 `node.irs`，不受影响（V0 不变）。
- **semgraph 已改为不依赖 SSA。** 局部变量改为按普通读写做到达定义分析（事实格式 v4）。修改后 60 个合约在 3.8 与 3.12、以及不同哈希种子下的边完全相同；该样本的边数由 35,371 变为 36,614。
- **结论。** 构图（Slither 0.8.0 + 上游生成器）必须留在 Python 3.7/3.8 环境（`mando` 克隆）。5080 上分两个环境：
  - 构图环境：Python 3.8，CPU 即可；
  - 训练环境：新的 PyTorch/DGL 栈。

  图以 pickle 交接。训练环境能否正确读取这些图，属于 5080 验收（复现 Dataset A 忠实结果、`check-batching` 通过）的一部分。升级到新版 Slither 会改变 MANDO-HGT 的图，不再是忠实复现。
- **Slither 0.11.6 对图的影响（实测，denial_of_service 行级，46 个合约）。**
  - 上游生成器无法直接运行，有三处 API 不兼容：`source_mapping` 不再是 dict；networkx 3 去掉了 `write_gpickle`；打印器基类的构造参数改变。以测试用垫片绕过前两处后，CFG 可以生成，调用图仍需移植。
  - 节点类型名全部改写（如 `EXPRESSION` → `NodeType.EXPRESSION`）。模型特征是节点类型的 one-hot，不映射回旧名就是另一套特征。
  - 按旧名映射后，13,953 个节点相同。新版本多出 145 个 RETURN（具名返回值的隐式返回）和 14 个新类型 ENDASSEMBLY。另有 15 个节点表达式写法改变（如结构体字面量带字段名）或常量初始化节点不同。已标注节点 7,339 → 7,338（少 1 个）。CFG 边 11,337 → 11,392。
  - 信息基本没有丢失，反而略有增加，但图与作者的不再一致（`verify` 的节点数检查会失败），基线不可与论文比较，所有变体都要用同一版本重建，semgraph 的事实抽取也要移植。

## 2026-12-03：MANDO-HGT / semgraph 训练迁移到 5080（构图与训练分环境）

- **方案。**
  - 构图仍用 Slither 0.8.0 + Python 3.8：宿主机上的 CPU 环境，`mandohgt/env/setup.sh`，有 `mando` 时克隆，否则 `cpu`。
  - 训练用现有镜像 `mando-llm:5080`（Python 3.12、PyTorch 2.x、DGL 2.5、networkx 3）。镜像无需改动：`requirements.txt` 已含上游训练代码导入的全部包（torch_geometric、matplotlib 等），`semgraph` 分支的 docker/ 与 requirements 和 `rtx5080-rebuild` 相同。
  - 两者通过工作目录 `data/mandohgt/` 交接：容器把检出挂在 `/work/repo`，工作目录中的链接改为相对路径，所以宿主机和容器看到同一目录。训练路径不导入 Slither。
- **代码。**
  - `mandohgt/compat.py`：只在缺失时补上上游训练需要的接口，目前只有 networkx 3 去掉的 `read_gpickle`。上游代码不改。
  - `run.json` 按类别记录软件栈（Python、PyTorch、DGL、设备、CUDA、compat 补丁），已有重复的类别换栈续跑会被拒绝。
  - `python -m semgraph crosscheck graphs|export|compare` 和 `semgraph compare --baseline-work`，详见下文。
- **验收门槛。** 步骤见 docker/README.md 第 7 节。
  - G1：`check_env`。
  - G2：42 个训练用图（V0、V3、P × 7 类 × 2 层）与参考构建的内容摘要一致，且与各自 manifest 一致。
  - G3：4 个参考用例（V0/V3 × 行级/合约级可微池化，reentrancy）在 GPU 上的 logits 与梯度指纹，与旧栈导出的参考相差 ≤ 1e-4。参数按名字播种生成，不需保存权重；参考文件共约 150 KB，在 `semgraph/reference/`。
  - G4：GPU 上分批等价。
  - G5：V0 按 3050 开发设置在相同记录划分上跑 5 次，与 3050 结果配对比较。2026-12-03 起改为等价性检验（`semgraph equivalence`，双单侧检验）：每层 35 对差值、以及 7 个类别均值差的 90% 区间都须落在 ±`G5_MARGIN`（buggy F1 百分点，必须由研究者设定，无默认值）之内；每类须恰好 5 对，5080 一侧的每个结果须记录同一个 GPU 软件栈。原先的“符号翻转 p ≥ 0.05”只说明没检出差异，不能说明相同（1 对时 p 恒为 1）。
- **云端已在新栈上验证（CPU；Python 3.12.3、PyTorch 2.2.1、DGL 2.1.0、networkx 3.7，即 PyPI 上有 Linux 3.12 wheel 的最新 DGL，也是 CI 用的栈）：**
  - G2：42/42 一致。
  - G3：logits 最大差 4e-7 至 1.7e-6，梯度相对差 2.5e-7 至 1.3e-6。
  - 分批等价通过。
  - V3 两层级可训练；在旧栈上续跑同一运行被拒绝。
  - 新栈测试 53/53 通过。
- **发现并处理：零梯度与无梯度。** 新版 PyTorch/DGL 对没有训练节点的节点类型给出全零梯度，旧版给出 None。在训练文件固定的运行中，这类参数每轮都是零梯度，Adam 两种情况下都不更新它。比较时把没有梯度视为零梯度，按数值容差判断。
- **3050 结果的交接。** 3050 按以往惯例推送到 `results/semgraph-dev-3050-<日期>` 分支（工作目录路径、`git add -f`）。5080 用 `git worktree` 取出后作为 `--baseline-work`。
- **镜像中的 DGL 2.5 / CUDA 12.9 需在 5080 上由 G1、G3–G5 验证；** 云端无法下载该版本（PyTorch 与 DGL 的 wheel 站点不在白名单内）。

- **2026-12-03 补记：运行脚本与重编号问题。**
  - 新增 `docker/semgraph.sh accept|g5|final|publish`，在宿主机上分阶段运行，替代 Codex：每阶段遇错即停，日志写在 `runs/semgraph-5080/`，可续跑；g5 要求 accept 已通过，final 要求 g5 已通过。
  - 云端用“镜像替身”（新栈 CPU）完整跑了 accept：重建图后 G2 42/42 一致，但 G3 行级 logits 相差达 2.7，梯度却一致。原因是上游生成器每次构建的节点编号不同，而指纹按编号顺序保存 logits。已改为按节点内容排序（`_node_key`，与 `graphs.content_digest` 一致，去掉编号相关的 `node_hetero_id`），并检查排序摘要。随机重编号的图得到相同指纹（V0 6e-7、V3 1.2e-6），参考文件已重新导出（格式 v2）。
  - `mandohgt build` 每次都会全部重建（云端 2 核约 25 分钟，内容相同），并非“已建则跳过”，3050 步骤中的这条注释已更正。

- **2026-12-03 代码审查。** 修正：
  - 比较不完整时默认报错；
  - curated 集缺失时报错；
  - 验收标记随代码失效；
  - 显存试跑改在最大集合上；
  - publish 分支名加时分；
  - 两处罕见的中断。

  确认无误：划分跨 Python 版本一致；镜像已关闭 TF32。最终运行改为每个图一批（最大集合一轮增加 3.7 GB，远低于 16 GB）。详见 docs/history/training_changes_2026-12-02.md 第 10 节。

- **2026-12-03 外部审查的三个问题（针对 061f4e24，均已复现并修正）。**
  - G5 可在每层只有 1 对、双方重复序号不一致（3050 为 0、5080 为 17）、且都没有划分摘要的结果上通过（p 恒为 1）。现在 `compare` 要求双方第 r 个结果都是重复 r、都有且相同的划分摘要；G5 改为带边界的等价性检验（`G5_MARGIN` 必须设定）。
  - DFG 把读取 `a.length` 记为对 `a` 的部分写，条件语句因此成为后续读的定义和后续调用的 `param` 源。Dataset A 中 210/1,269 个文件、491 条语句受影响，881/48,011 条 `ddep` 为虚假边。改为与 Slither 自身一致：`Index`、`Member`、`Length`、`Balance` 只是命名位置。事实格式 v5，V3、P 全部 28 个图变化，G2 与 V3 的 G3 参考已重写。
  - 复制到 5080 工作目录的 3050 旧运行（`run.json` 无软件栈记录）会被记成 5080 的软件栈，不训练就“完成”；只有 2 次结果时，2 次 3050 与 3 次 5080 会混在同一个栈名下。现在每个结果记录自己的软件栈；没有记录的结果被拒绝，只有在训练它们的机器和环境上可用 `--adopt-stack` 认领。
  - **对 3050 的影响：** 已有的 V3、P 结果是在有误的图上训练的，需在新代码重建图后重跑（V0 不受影响，G5 仍可用 3050 的 V0 结果）。3050 上续跑旧 V0 运行需加 `--adopt-stack`。详见 docs/history/training_changes_2026-12-02.md 第 11 节。

- **2026-12-04 G5 通过。** 5080（3beaa0ed）与 3050 的 V0 逐对比较，边界 ±1.0 buggy F1：行级平均差 +0.03（90% 区间 [−0.01, +0.07]），合约级 −0.11（[−0.38, +0.17]）。最终运行改为每类 10 次（`REPEATS`），10 次约 25–34 小时（16 个文件一批的估计）。详见 docs/history/training_changes_2026-12-02.md 第 12 节。

- **2026-12-04 并行训练。** 单进程时 5080 仅用约 1 个 CPU 核、23% GPU。`final` 改为 4 个进程共用 GPU（`WORKERS`，`mandohgt/schedule.py`），先通过 G6（并行与顺序结果一致），每个进程显存上限 3.2 GB。训练代码改动后需重新运行 `accept` 与 `g5`（g5 不重训）。详见 docs/history/training_changes_2026-12-02.md 第 13 节。

- **2026-12-05 补充实验。** 新增 `supplement` 阶段（每类 6 次）：行级 V2，与 final 的 V3、P 按重复配对；合约级可训练池化的 V0、V3、P。修正 V1、V2 因孤立 REVERT 节点无法训练的问题（V0、V3、P 的图不变）。`WORKERS` 默认沿用 final 的进程数。详见 docs/history/training_changes_2026-12-02.md 第 14 节。

- **2026-12-05 合约级调度。** 合约级可训练池化整图在 3 个进程（每个 4.25 GiB）下显存不足（最大 V3 图前向约 3.9 GiB，反向更高）。`supplement contract` 先实测“2 进程整图”与“3 进程 16 文件一批”，选放得下且每小时运行数最多者；记录按全部相关因素命名，只完全匹配时复用。`CONTRACT_REPEATS` 默认 6。详见 docs/history/training_changes_2026-12-02.md 第 15 节。
