**MANDO-HGT 复现与失败感知语义层：训练改动记录（2026-11-29 至 2026-12-02）**

本文件独立新增，不覆盖既有的 `training_changes_2026-10-07.md` 和 `handover.md`。它记录 Claude 在两个分支上对训练路径所做的全部修改：
- `mandohgt` 分支（MANDO-HGT 忠实复现）；
- `semgraph` 分支（失败感知语义层与配对训练）。

本文区分三类内容：已修改并验证的、已修改但未在 GPU 上运行的、以及建议但尚未实施的。

时间一律使用 America/New_York（EST，UTC−05:00），取自提交时间（`git log --date=iso`）。行号以本文记录时 `semgraph` 分支 89d71bc4 的文件内容为准。

上游代码 `MANDO-Project/ge-sc-transformer`（固定在 f791a855）原样放在 `mandohgt/upstream/` 下，逐文件核对过 git blob id。下面所有改动都在上游代码之外；上游文件一行未改。

**1. 归属与时间**

| 事件 | EST 时间 | 提交 | 分支 |
| --- | --- | --- | --- |
| 忠实复现：重建源码图、`verify` 135 项全过、上游行级训练脚本原样调用 | 2026-11-29 07:46 | 2f0d3b7b | mandohgt |
| 按论文协议训练（行级 100 轮；合约级 Adam 0.0005、OneCycle 至 0.01），`report` 对照论文 Table II/III | 2026-11-29 07:59 | c0bd61f2 | mandohgt |
| `--labels category`（按类别过滤标签）；每个训练配置一个运行目录 | 2026-11-29 08:40 | 8acd6860 | mandohgt |
| 可移植的稀疏检出（兼容 git 2.34）；复用现有 CUDA 11.1 环境的说明 | 2026-11-29 09:05 | c0ea9cd6 | mandohgt |
| 默认环境改为克隆 MANDO-LLM 的 `mando` conda 环境 | 2026-11-29 09:33 | 8add3c89 | mandohgt |
| 修正版合约级模型 `--pooling differentiable`；记录实际生效的学习率曲线 | 2026-11-29 22:46 | 3a7dd07c | mandohgt |
| 基线决定：新方法用作者的合约级模型（`--pooling authors`）评估 | 2026-11-30 00:58 | 7ce8034c | mandohgt |
| 语义层 semgraph；配对训练路径（固定划分、按文件分批、方向保留反射）；配对统计 | 2026-12-02 07:38 | 966948ac | semgraph |
| 3050 运行步骤（README） | 2026-12-02 08:01 | 41c8aa18 | semgraph |
| 补全过程间 CDG/DFG；实验精简为 V0、V3、P | 2026-12-02 20:57 | 89d71bc4 | semgraph |
| 局部数据依赖改为到达定义分析，不再依赖 Slither SSA（事实格式 v4）；具名返回值流回调用方 | 2026-12-03 01:40 | 690e6c1c | semgraph |

`mandohgt` 分支此后被快进到 `dataset-b-compile`（ed124a65），加入另一会话的四个 Dataset B 提交。快进不改写历史，上表提交全部保留。`semgraph` 分支从 ed124a65 开出。

**2. 论文协议与实际生效的参数（mandohgt，`mandohgt/config.py`）**

| 项目 | 行级（node） | 合约级（contract） | 依据与说明 |
| --- | --- | --- | --- |
| 轮数 | 100 | 50 | 论文 §IV.D。上游 README 的行级命令用 50，此处按论文用 100 |
| Adam 参数 lr | 0.0002 | 0.0005 | 上游 `experiments/graph_classification.py` 复用了行级的 0.0002 → 0.005；论文与上游 `graph_classifier.py` 用 0.0005 → 0.01，此处按论文 |
| OneCycle max_lr | 0.005 | 0.01 | 同上 |
| 实际生效的曲线（起 → 峰 → 末） | 0.0002 → 0.005 → 2e-8 | 0.0004 → 0.01 → 4e-8 | OneCycleLR 会覆盖 Adam 的值（div_factor 25，final_div_factor 1e4），用 torch 1.8.1 实测。上游做同样的调用，这就是作者实际运行的曲线；论文的“0.0005 到 0.01”指的是 Adam 参数。`config.effective_schedule`（config.py:156）只做记录，调用未改 |
| 划分 | 70/30，分层（curated / SolidiFI） | 70/30，上游不设种子的 `train_test_split` | 上游行为 |
| 重复次数 | 默认 20（config.py:147）；开发阶段 5 | 同左 | 论文 20 次 |
| 汇报统计 | 全部运行的均值；上游“取较好的一半”单独标注 | 同左 | 上游 `get_avg_results` 只平均较好的一半，论文未说明此做法 |

**3. 修改在哪里（mandohgt）**

| 位置 | 当前行为 | 与上游的区别 |
| --- | --- | --- |
| mandohgt/config.py:86–87 | `LABEL_POLICIES = ("authors", "category")`，默认 `authors` | 上游 `get_vulnerabilities` 取同名的最后一条，且不按类别过滤。实测只影响一个合约 `0x627fa62c…`：两个 reentrancy 集合中 5 个节点误标、6 个节点漏标（共 11,238 个已标注节点）。`category` 只取本类别的全部漏洞；两种标签都通过 `verify` |
| mandohgt/training.py:56–101 | `run_config` / `run_id`：每个配置一个 `runs/<id>/`。id 包含层级、标签、轮数、学习率、种子和固定协议常量；`run.json` 记录每类图的 SHA-256，图变了就拒绝续跑 | 上游每类只有一个 `test_report.json`，冒烟运行或其他配置的运行会被计入新配置 |
| mandohgt/config.py:166–167、mandohgt/models.py:17–30 | `--pooling authors`（默认，即作者发布的模型）或 `differentiable` | 上游 `HGTVulGraphClassifier.forward` 经 `.tolist()` 和 `torch.tensor(...)` 池化，切断了梯度：406 个参数张量中 404 个无梯度，只训练最后的线性层（258 / 3,465,222 个参数）。`differentiable` 子类只把池化改成 `torch.stack`；同权重下输出与上游完全相同，梯度到达 306 / 406 个张量 |
| mandohgt/training.py:232–275 | 合约级循环按源码集合重述，使用上游的 `nodetype()` 与 `train()`，学习率按论文 | 上游发布的 `graph_classification.py` 是为字节码配置的 |
| mandohgt/setup.sh、requirements-extras.txt | 默认把 `mando` 环境克隆为 `mandohgt`，原环境不动。以当前版本作约束补包（实际只新增 pygraphviz、py-solc）；无法复现作者图的环境会被拒绝 | — |

基线决定（7ce8034c）：新方法统一用 `--pooling authors` 评估，与论文一致；`differentiable` 保留为可选项。

当时记录的合约级 5 次运行对比（见 mandohgt/README.md）：平均 Buggy-F1 authors 86.26，differentiable 91.93。另有一个不用图结构的基线，只统计节点类型数量，得 86.61。因此行级是主要对比。

**4. 配对训练路径（semgraph 分支，在 mandohgt 内实现）**

比较不同构图需要每个变体在相同的测试文件上评估。上游每次运行重新抽取划分（行级 `torch.randperm`，合约级不设种子），无法配对。

新路径只改划分、分批和反射方式。模型、优化器、学习率曲线和损失都是上游的。

| 位置 | 当前行为 | 说明 |
| --- | --- | --- |
| mandohgt/splits.py:30–32、45、96、129 | `--split fixed\|grouped`。每个（数据集、协议、层级、类别、重复）抽一次，存到 `<work>/splits/`，种子由这些键的 sha256 决定。每条结果记录划分文件的摘要 | `fixed` 沿用上游规则：行级按层 70/30，合约级 70/30。`grouped`（Dataset B）把同一 DAppSCAN 项目、以及内容相同的文件放在同一侧；项目之间共享 65–74% 的节点（引用代码） |
| mandohgt/batching.py:54–92、113–137、167–186 | `--batch-files N`：按整文件分批训练与评估 | 文件之间没有边，HGT 按节点归一化（`edge_softmax(norm_by='dst')`、逐节点 LayerNorm），`dgl.node_subgraph` 保留所有关系类型，所以分批结果与整图相同。每批损失 = 该批训练节点（或合约）损失之和 / 全部训练节点数，梯度在各批间累加，每轮 Adam 与 OneCycle 各走一步，与上游整图一致 |
| mandohgt/batching.py:29–51 | `--reflect directional`：反向边存为 `rev_<类型>` | 上游 `reflect_graph` 把反向边存为同名类型；源、目标节点类型相同时两个方向合并，方向丢失。默认仍是上游方式 |
| mandohgt/batching.py:205 起；mandohgt/training.py:353 | `check-batching`：关掉 dropout，比较整图与分批的 logits 和梯度 | 门槛 1e-4。换新栈（如 5080）必须先通过 |
| mandohgt/training.py:51–53、88–101 | 新增键 `variant`、`split`、`batch_files`、`reflect`；只在不同于上游时写入 run id。分批、方向反射和图变体必须配合固定划分使用 | 旧运行 id 不变（有测试） |
| mandohgt/training.py:278–350 | `_paired_model` / `_train_paired`：每次重复的种子 = sha256(种子:重复序号)。REVERT 节点不计入行级指标。结果追加到该配置的 `test_report.json`，带 `repeat`、`split_protocol`、`split_sha256` | 结果数与重复序号不符时报错，不会覆盖 |
| semgraph/analysis.py:20–90 | `semgraph compare`：逐类别 Wilcoxon 符号秩检验（双侧）加 Holm 校正；全部类别×重复配对的符号翻转置换检验（100,000 次，固定种子）；7 个类别均值的 Wilcoxon | 两次运行的划分摘要不一致时拒绝比较。5 次重复时双侧 Wilcoxon 最小 p 为 0.0625，开发阶段只看方向，结论用 20 次 |

**5. 默认值与当前实验配置（semgraph）**

| 项目 | 值 |
| --- | --- |
| 变体 | V0（mandohgt 原图）、V3（方法）、P（安慰剂）。V1、V2、V3noDFG 可构建但不运行 |
| 检验 | V3 vs P（主）；V3 vs V0（次） |
| 标签 | `--labels category` |
| 划分 | `--split fixed`（Dataset A）；Dataset B 用 `grouped` |
| 分批 | 所有变体一律 `--batch-files 16`（compare 要求设置相同） |
| 反射 | `upstream`（directional 作为独立因素，暂不运行） |
| 合约级池化 | `authors` |
| 重复 | 开发 5 次（`semgraph train` 默认），最终 20 次 |

**6. 验证（云端，CPU）**

| 项目 | 结果 |
| --- | --- |
| mandohgt `verify` | 7 类 × {行级、合约级} × {cfg, cg, cfg_cg} 的节点嵌入行数，加 denial_of_service 行级图内容逐项比对：135/135 通过；423/423、846/846 个合约可编译 |
| 分批等价（重建后） | V3 行级 reentrancy：logits 最大差 4.8e-7，梯度差 ≤ 最大梯度的 7.2e-7。V3、P 合约级（50 个文件，148 个关系三元组）：≤ 6e-8 / 4e-7。V0 两层级、两种池化：≤ 5e-7 / 2e-6 |
| 端到端 | V0 合约级 differentiable，denial_of_service，50 轮，固定划分：96.55（两次重复，测试集不同，各错一个干净合约）。V3 合约级第 0 次：92.86 |
| 单元测试 | tests/mandohgt + tests/semgraph：38 通过、3 跳过 |

时间估计（CPU 每轮实测，按 3050 自身的忠实运行时间换算：行级每次 82 秒，合约级每次 24 秒）：

| 变体 | 行级每次 | 合约级每次 |
| --- | --- | --- |
| V0 | 约 1.4 分钟 | 约 0.4 分钟 |
| V3 | 约 4.6 分钟 | 约 1.4 分钟 |
| P | 约 4.6 分钟 | 约 1.4 分钟 |

合计：5 次重复约 8 小时，20 次重复约 33 小时。V3 有 302–384 个关系类型（2026-12-03 重建后；测时用的是此前 328–400 的图），V0 为 104–126。GPU 上可能比估计慢至多 1.5 倍。

**7. 建议、尚未实施**

- RTX 5080：需要 CUDA 12.8 及以上和 PyTorch 2.7 及以上，DGL 没有官方 50 系列构建（需 NGC 容器或源码编译）。新栈须复现 Dataset A 忠实结果并通过 `check-batching` 才采用，然后用于 20 次最终运行和 Dataset B。
- Dataset B 的 semgraph 图尚未构建；`grouped` 划分只在合成数据上测试过。
- 跨交易的存储依赖未建边（计划中唯一排除的依赖），是否加入待定。
- `--reflect directional` 已实现，未进入当前实验。

**8. 2026-12-03 补记：图变化对训练的影响**

局部数据依赖改为不依赖 Slither SSA 后，V3、P（以及 V1、V2、V3noDFG）的 `ddep`、`param`、`retval` 边有变化，V0 不变。`run.json` 记录图内容摘要，所以用旧图跑出的 V3/P 运行在新图上会被 `train` 拒绝续跑；旧结果作废，需在新图上重跑。V0 的运行仍然有效。


**9. 2026-12-03 补记：5080 迁移的训练侧改动**

| 位置 | 当前行为 | 说明 |
| --- | --- | --- |
| mandohgt/compat.py | `install()` 只在缺失时补接口：networkx 3 的 `read_gpickle` / `write_gpickle`。`applied()` 列出已打的补丁 | 在 `graphs._upstream_cwd` 中调用，旧栈上不做任何事；上游代码不改 |
| mandohgt/training.py `software_stack` / `bind_stack` | `run.json` 的 `stacks` 按类别记录 Python、PyTorch、DGL、设备、CUDA、compat 补丁；已有重复的类别换栈续跑报错 | 在此之前建立、没有记录的类别，写入当前栈，不中断正在进行的 3050 运行 |
| mandohgt/batching.py `_gradients` | 没有梯度的参数视为零梯度 | 新栈给全零、旧栈给 None，Adam 下等价 |
| mandohgt/crosscheck.py | 图摘要（G2）与模型指纹（G3）：按参数名播种的确定性参数；logits 与每个梯度的和、绝对值和、随机方向投影 | 参考在旧栈导出，新栈比较，容差 1e-4 |
| mandohgt/graphs.py `_relink` | 工作目录链接改为相对路径 | 宿主机与容器（`/work/repo`）解析一致 |
| semgraph/__main__.py | `crosscheck graphs\|export\|compare`；`compare --baseline-work` | G5 跨工作目录配对比较，划分摘要不同则拒绝 |
| semgraph/reference/ | graphs-A-category.json（42 个摘要），fingerprint-*.json.gz（4 个用例，共约 150 KB） | 导出不含时间戳与文件名，重复导出逐字节相同 |

训练计算本身（模型、优化器、学习率曲线、损失、划分、分批）没有改变。旧栈上全部检查重新通过：分批等价，参考导出逐字节相同。

| 位置 | 当前行为 | 说明 |
| --- | --- | --- |
| mandohgt/crosscheck.py `fingerprint` | 行级 logits 按节点内容排序（`_node_key`），并记录排序摘要 `node_order`；格式 v2 | 上游每次构建编号不同；按编号排序时，重建后的图会让 G3 误报 |
| docker/semgraph.sh | 宿主机分阶段运行 accept / g5 / final / publish | 替代 5080 上的 Codex；训练计算不变 |


**10. 2026-12-03 代码审查（迁移相关的全部实验代码）**

逐个模块复查了 batching、training 的配对路径、splits、analysis、crosscheck、compat、semgraph CLI 与 docker/semgraph.sh。

已确认无误：
- 分批等价的论证与损失加权（与上游整图均值一致）；
- 每次重复先设种子再建模型；
- 结果按重复序号追加，不会错位；
- 上游 `get_classification_report` 自行转到 CPU，可在 GPU 上用；
- 记录划分在 Python 3.8、3.12、3.13 下逐字节相同，所以 3050 与 5080 的划分可配对；
- Holm、符号翻转与 Wilcoxon 的实现正确；
- 5080 镜像已关闭 TF32（Dockerfile 设 `NVIDIA_TF32_OVERRIDE=0`、`TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0`，G1 拒绝 TF32），与 3050 同为 FP32。

发现的问题与修正：

| 问题 | 后果 | 修正 |
| --- | --- | --- |
| `analysis.compare` 只配对双方都有的重复（`min`），缺少结果的类别直接跳过 | 3050 结果分支不完整、或运行中断时，G5 与最终比较仍会用部分数据给出结论 | 默认要求每个类别双方重复数相同，否则 `IncompleteComparison`；`--allow-partial` 仅用于查看进行中的运行 |
| `splits._curated_names` 找不到 curated 目录时返回空集 | Dataset A 行级划分会静默变成不分层 | 改为报错并提示先 `mandohgt fetch` |
| `docker/semgraph.sh` 的验收标记不随代码失效 | `git pull` 后 g5 / final 会在未验收的代码上运行 | 标记记录通过时的提交；训练相关代码（不含 `*.md`）有改动或未提交修改时，要求重跑对应阶段 |
| final 的测时 / 显存检查用 reentrancy | 最大的集合是 front_running（行级）和 unchecked_low_level_calls（合约级），整图可能在运行数小时后才 OOM | 改为在每层最大的集合上做 2 轮试跑 |
| publish 分支名只到日期 | 同一天第二次发布会推送失败 | 分支名加时分 |
| 次要：sklearn 报告缺少 buggy 类时，日志行与比较会 KeyError；没有计分节点的批次会调用 `int.backward()` | 罕见情况下中断 | 视为 F1 = 0；跳过空批次 |
| 次要：run.json 未记录 TF32 状态 | 记录不完整 | GPU 上记录 `tf32`（matmul 标志与两个环境变量） |

批次方案：5080 上最终运行改为每个图一批（`--batch-files 0`）。CPU 实测一个训练轮次在最大集合上增加的内存：
- V3 行级 front_running：3.7 GB；分 16 个文件一批时为 2.0 GB；
- V3 合约级 unchecked_low_level_calls（作者池化）：1.3 GB。

远低于 16 GB。final 会先在两个最大集合上试跑确认，放不下时退回 16。G5 仍用 16，以便与 3050 同配置配对；两者等价由 G4 保证。

修改后：测试在旧 Python 上 52 通过（4 个需 torch 的跳过），新栈上 56/56 通过；新栈 G3 与分批等价重新通过。

**11. 2026-12-03 外部审查问题核实与修正（Claude）**

针对 061f4e24 提出的三个问题，在 061f4e24 上逐一复现，并在当时的头提交 f090a8e5 上复核，三者均存在（问题 1 在 f090a8e5 上部分修正）。

| 问题 | 复现结果 | 影响 | 修正 |
| --- | --- | --- | --- |
| G5 可在不完整或错配的结果上通过 | 每层 1 对（reentrancy），3050 `repeat=0`、F1 1.0，5080 `repeat=17`、F1 0.0，双方无 `split_sha256`：061f4e24 上两层均 p = 1.000，G5 通过。f090a8e5 上该例因不完整被拒，但 7 类 × 5 次齐全、5080 重复号为 17–21、无摘要时仍通过 | G5 不能保证配对正确；p ≥ 0.05 只表示未检出差异，1 对时恒为 1，噪声越大越容易通过 | `compare` 检查双方第 r 个结果都是重复 r、都有且相同的划分摘要；G5 改为 `semgraph equivalence`（双单侧检验）：每层 35 对差值与 7 个类别均值差的 90% t 区间都须在 ±`G5_MARGIN` 内，每类恰好 5 对，5080 一侧须记录同一个 GPU 栈 |
| DFG 把读取 `a.length` 记为写 `a` | 探针与 access_control `buggy_43.sol`（`Post.initialize`）中，`multihash.length != 0` 的 `lwrites` 为 `[['multihash', False]]`，并成为 `_setProofHash` 两条 `param` 边的源及两条 `ddep` 边的起点；对照 `a[i] = n`、0.4.24 存储指针 `a.length = n` 仍为部分写，`who.balance` 不受影响 | Dataset A：1,269 个文件中 210 个、491 条语句；`ddep` 48,011 条中 881 条虚假，`param` 117 条源错误（其中 106 条改为调用语句作源）；`retval` 不变。部分写不删除旧定义，所以只多边、不缺边。只影响含 DFG 的变体（V3、P） | `_locals` 跳过 `Index`、`Member`、`Length`、`Balance`（与 Slither `state_variables_written` 一致），之后对该引用的赋值才是写；`a.push(x)` 由 Slither 展开为这些操作，仍为部分写。局部变量按源码位置编号（Slither 以集合返回，原编号每次不同，只影响缓存内容、不影响边）。事实格式 v5 |
| 3050 旧结果可在不训练的情况下记到 5080 栈下 | 用 e0a52ff5（软件栈记录之前）在旧栈上训练得到无 `stacks` 的运行，复制后在 061f4e24 新栈上续跑：5 次已有时新训练 0 次、`run.json` 记录新栈；2 次已有时新训练 3 次，5 次结果同记为新栈。对照：新工作目录、旧结果经 `--baseline-work` 读取，正常 | 复制 3050 结果到 5080 工作目录即可冒充 5080 结果，或混合两地结果 | 每个结果记录自己的 `stack`；有不同栈的结果则拒绝续跑；无记录的结果拒绝，只有在训练它们的机器与环境上可用 `train --adopt-stack` 认领（记为 `stack_adopted`）；`compare` 输出双方的栈；不再写 `run.json` 的 `stacks` |

其他：`training.report` 在缺少 buggy 类时不再 KeyError（与比较一致，记为 0）。

**G5 边界的选择。** `G5_MARGIN` 没有默认值：它是研究认可的最大平台差异（buggy F1 百分点），须由研究者在运行 G5 前确定并与结果一并报告。代码不替研究者选。

**重新生成与验证（云端）。**
- Dataset A 用事实 v5 重建，审计全部通过；V3、P 的 28 个图全部变化，V0 不变；G2 参考已重写（42 个）。
- V3 的两个 G3 指纹在旧栈（Python 3.8、torch 1.8.1）上重新导出；V0 指纹保留原文件（重新导出只有 1e-8 量级的浮点差，旧参考仍通过）。
- G3：旧栈 4/4 通过；新栈（Python 3.12、PyTorch 2.2.1、DGL 2.1.0，CPU）logits 差 ≤ 1.7e-6、梯度相对差 ≤ 1.2e-6。
- V3 行级分批等价（reentrancy，16 个文件一批，CPU）：6.6e-7 / 1.5e-6。
- 测试：系统 Python 3.13 上 58 通过、4 个需 torch 的跳过；新栈 62/62。`length` 回归测试在修正前提取的事实上失败。
- 三个问题的原复现脚本在新代码上分别报错或拒绝（错配重复号、无摘要、无栈记录）。

**对正在进行的 3050 开发运行的影响。** V3、P 结果是在有误的图上训练的，需重建图后重跑（新代码下 `bind_graph` 会因图内容变化拒绝续跑，按提示删除该类的 `test_report.json` 与 `run.json` 中的记录）。V0 不受影响，可作为 G5 的基线；在 3050 上用新代码续跑旧 V0 运行需加 `--adopt-stack`。

**12. 2026-12-04 G5 结果与最终重复次数（Claude）**

**G5 通过（5080，3beaa0ed，`G5_MARGIN` = 1.0）。** 5080 在 3beaa0ed 上重新验收（G1–G4 通过：G2 42/42，62 个测试，G3 ≤ 2.4e-6，G4 ≤ 1e-6），随后 V0 每类 5 次（16 个文件一批），与 3050（分支 `results/semgraph-dev-3050-20261204-0009`）逐对比较。我从两个分支的原始结果独立重算，结果与脚本一致：

| 层级 | 平均差（5080 − 3050，buggy F1） | 35 对的 90% 区间 | 类别均值的 90% 区间 |
| --- | --- | --- | --- |
| 行级 | +0.03 | [−0.01, +0.07] | [−0.01, +0.07] |
| 合约级 | −0.11 | [−0.38, +0.17] | [−0.30, +0.09] |

- 双方 35 对的重复序号与划分摘要全部一致；5080 结果都记录同一个 GPU 栈（Python 3.12、torch 2.8.0 nv25.05、DGL 2.5、CUDA 12.9、TF32 关）。
- 3050 结果记录的栈为 Python 3.7、torch 1.8.1+cu111、DGL 0.6.1，且 TF32 矩阵乘法为开（旧版 PyTorch 在 Ampere 上的默认）；G5 表明这一差别没有实际影响。3050 上续跑的 V0 部分结果用 `--adopt-stack` 认领（同机同环境，符合用途）。
- 行级平均 buggy F1：3050 91.34，5080 91.37。合约级 35 对中 18 对完全相同，个别对差 −3.0 至 +3.7，来自小测试集上一个合约类别的翻转。
- 用时：5080 上 V0 5 次共 8822 s（行级平均 176 s/次，合约级 74 s/次）。16 个文件一批时 5080 只比 3050 快约 1.3 倍（reentrancy 210–230 s 对 272–292 s），GPU 未被充分利用。

**最终重复次数改为 10（用户决定）。** `docker/semgraph.sh final` 新增 `REPEATS`（默认 10）；之后提高（如 20）再运行 `final` 会保留已训练的重复。依据：
- 每类双侧 Wilcoxon 的最小 p 为 2/2^n：6 次为 0.031（7 类 Holm 后 0.22，单类永远不可能显著），10 次为 0.002（Holm 后 0.014），20 次约 2e-6。10 次是单类可能显著的最少次数，但需要几乎每次都同向。
- 预计用时（16 个文件一批）：V0 每轮（7 类 × 2 层）约 29 分钟；V3、P 在 CPU 上为 V0 的 3.1–3.3 倍（reentrancy，3 轮），GPU 上按 2–3 倍估，10 次约 25–34 小时（6 次 15–21 小时，20 次 49–69 小时）。每图一批应更快，`final` 的试运行会给出实际数据。

**阶段标记不再包含 `docker/semgraph.sh`。** 标记记录各门槛验证过的代码（建图与训练），改动后续阶段的驱动脚本（如 `REPEATS`）不改变 accept 与 g5 已验证的内容，因此不必重跑。其余代码自 3beaa0ed 起未变，5080 上的 g5 标记仍有效。

**13. 2026-12-04 任务级并行训练（Claude）**

**原因。** 5080 上单个训练进程只占约一个 CPU 核（Docker CPU 95.9%），GPU 利用率约 23%，显存 2.4/16 GB，功耗 38/360 W；V3 行级 access_control 100 轮约 193 s。瓶颈是 Python 与大量小 GPU 核函数启动，不是 GPU。机器：Core Ultra 9 285（24 核：8 P + 16 E），WSL2 可用 24 核、47 GiB 内存，Docker 无 CPU 限制。

**设计（`mandohgt/schedule.py`，`semgraph train --workers N`，`WORKERS`，默认 4）。**
- 任务 = 每个缺少的（变体、层级、类别、重复）。主进程先完成所有共享步骤（运行目录、图与软件栈绑定、缺失重复的确定），工作进程只训练和写结果。
- 每个重复训练完立即在文件锁下写入，按重复编号排序；`report`、`compare` 读取的格式不变。
- 中断后重新运行只补缺失的重复（可能有空缺，如 0、1、3）；正在进行的重复从头重训。不做轮次级检查点：一次运行 1–5 分钟，而轮次级恢复需要完整恢复优化器、学习率调度和所有随机状态，对“结果相同”是额外风险。
- 结果不变的依据：重复 r 的种子由 (seed, r) 在建模前设定，批次按文件顺序，没有其他随机数；因此重复的执行顺序、同一进程中之前跑过什么、GPU 上同时跑什么都不进入结果。`training.train_repeat` 是顺序与并行共用的唯一实现。
- 资源：每个工作进程 CPU 线程 = 核数 / N（4 个时各 6 个）；GPU 显存上限 = 80% / N（4 个时各 3.2 GB，其余留给 CUDA 上下文），放不下的运行会立即失败，而不是在邻居恰好达到峰值时随机失败。N = 4 的依据：单进程约 23% GPU，4 个约可占满；显存与 CPU 都有余量。
- 安全：调度进程结束（Ctrl-C、`kill`、被杀死）时工作进程随之结束（Linux `PR_SET_PDEATHSIG`），不会留下孤儿进程继续写结果；同一工作目录同时只允许一个训练（`runs/.training.lock`）；同一重复重复写入会被拒绝。划分文件改为整文件原子写入。

**G6（`semgraph check-parallel`）。** `final` 在首次以 N 个进程训练前，在 5080 上把 V0 行级 reentrancy 的重复 0–3（16 个文件一批）分别顺序、并行各训练一次，并与 G5 自己的顺序结果比较：若顺序重训与 G5 完全一致，并行也必须完全一致；否则并行与顺序重训的差不得大于顺序重训与 G5 的差。每个代码版本和工作进程数通过一次即可。

**`final` 的批大小选择。** 每图一批是否可行，改为在一个工作进程的显存份额内检查（V3 两轮，最大集合）；工作进程数改变时重新检查。若与之前的选择不同（例如此前单进程时选了每图一批），之前已训练的结果保留但不计入。

**云端验证（CPU）。**
- V0 行级与 V3 合约级（reentrancy，3 轮，4 个重复，2–3 个进程）：并行与顺序结果完全相同（全部报告数值差 0）。
- V3 合约级 6 个重复：并行运行中途用 SIGTERM 停止（已有重复 0、1），重新运行补齐 2–5，结果与不中断的顺序运行完全相同。
- 杀死调度进程（SIGKILL）：工作进程随之结束，未写入任何结果。
- 同一工作目录启动第二个训练：被拒绝。
- 旧栈（Python 3.8、torch 1.8.1）上并行运行：结果与新栈相同。
- 测试：新栈 66/66；系统 Python 3.13 上 62 通过、4 个跳过。

**对 5080 的影响。** 训练代码改动后，accept 与 g5 需在新提交上重新通过：accept 约 14 分钟；g5 的 V0 结果已存在，不会重训，只重新比较（约 1 分钟）；随后 `final` 先跑 G6（约 20 分钟），再并行训练。预计 10 次重复由约 25–34 小时缩短到约 8–12 小时（以 G6 和实际运行为准）。

**14. 2026-12-05 最终结果核查与补充实验（Claude）**

**最终结果（5080，`results/semgraph-final-5080-20261205-1334`，每类 10 次，3 个进程，每图一批）。** 从原始结果独立核对：每个变体每类都有重复 0–9；三个变体每个重复的划分摘要相同；全部结果来自同一个 5080 软件栈（Python 3.12、torch 2.8.0 nv25.05、DGL 2.5、TF32 关），没有认领的结果。G6 在 3 个与 4 个进程下都与顺序训练逐值相同。部分重复在并行训练改动之前训练，部分之后，同属一个运行；G6 表明两版代码结果逐值相同。

| 层级 | V3 − P | P − V0 | V3 − V0 |
| --- | --- | --- | --- |
| 行级（7 类合并） | +0.85（6 类 10/10 胜，1 类 9/10；各类 Holm p = 0.014） | +4.95 | +5.80 |
| 合约级 | 70 对全部为 0 | −0.45 | −0.45（符号翻转 p = 0.22） |

**设计与实现的核对。**
- 一致：14 个图集中 V3、P 都完整包含 V0 的节点、标签与边，另加每个文件一个 REVERT 节点和新增边；P 的失败边条数与 V3 逐类型相同（如 reentrancy 行级 abort 3,935、cdep_abort 6,666），其余新增边完全相同；`cdep` 为经典控制依赖，`cdep_abort` 只含失败建模后才有的依赖；REVERT 节点不计入行级损失与指标；划分记录并共享，行级 100 轮、合约级 50 轮，报告全部运行的均值；统计为各类 Wilcoxon + Holm 及合并符号翻转检验。批大小与计划不同（每图一批而非 16 个文件），G4 与 G6 表明结果相同。
- 缺口：（1）计划的核心检验是 V3 vs V2，实验精简后没有运行 V2。V3 vs P 只能说明增益不是边数效应；P 是 V2 加随机连接的失败边，若随机边有害，V3 > P 在 V3 = V2 时也会成立。（2）按边类型索引关系参数的消融尚未实现。（3）Dataset B 尚未运行。

**合约级为何持平，以及访问控制为何偏低。**
- 发布的合约级分类器（`authors` 池化）用 `.tolist()` 切断梯度，只训练最后的线性层（3,465,222 个参数中的 258 个），HGT 保持随机初始化。合约表示是随机 HGT 节点嵌入的均值，重连少量失败边几乎不改变它：reentrancy 上 V3 与 P 的合约嵌入最大差 2e-4（嵌入量级 0.4），因此预测完全相同。V0 与 V3 不同只因节点集合不同。计划已写明合约级差异“衡量未训练的 HGT 在各图上区分合约的能力，并照此报告”。
- 访问控制合约级：最终 V0 74.87；忠实复现（作者标签与划分）74.46；同一设置下可训练池化 89.41；论文 82.86；上游 best-half 统计 78.89。偏低来自发布的分类器本身，而非新图。每个重复的测试集只有 35 个合约（13–20 个有漏洞），一个合约翻转约改变 3 分 F1；每次 64.5–80.0，标准差为各类最大（V0 5.8，V3 7.2）。

**补充实验（`docker/semgraph.sh supplement`，`SUPPLEMENT_REPEATS` 默认 6，用户决定）。**
- V2 行级：使用 final 的批设置与进程数，按重复与 final 的 V3、P 配对（`compare --repeats 6`，比较重复 0–5）。
- 合约级可训练池化（V0、V3、P）：作为次要分析，发布的分类器仍是基线。云端 CPU 上训练 10 轮后 V3 与 P 的合约嵌入差 0.12、logits 差 0.24，说明此时图层确实在学习。反向传播经过 HGT 需要更多显存，先在一个进程的份额内检查每图一批，否则用 16 个文件一批。
- 6 次重复时单类不可能达到 Holm 校正后的显著（最小 p 0.031，Holm 后 0.22），结论依赖每层 42 对的合并检验。

**修正：V1、V2 无法训练。** 运行 V2 时上游 HGT 报 `KeyError: 't'`：V1、V2 每个文件都加了 REVERT 节点，但没有任何边连到它，上游 HGT 对收不到消息的节点类型会失败。此前只训练过 V0、V3、P，所以没有暴露。现在只有带失败边的变体（V3、V3noDFG、P）加 REVERT 节点。REVERT 从不计分，孤立节点不影响其他节点的嵌入，因此各变体计分的节点相同，V2 与 V3 仍只差失败边。V0、V3、P 的图不变（G2 42/42 仍通过），审计全部通过，V2 在 CPU 上可以训练并与 V3 配对。

**其他改动。** `semgraph compare --repeats N` 只比较重复 0..N-1，用于重复次数不同的变体。`WORKERS` 默认改为 final 选择批大小时的进程数（`fit_workers`），以免误用 4 个进程使每图一批的选择失效、重训全部结果。

**5080 上的顺序。** 代码改动后需重新通过：`accept`（约 14 分钟，会按新规则重建 V1、V2）→ `G5_MARGIN=1.0 g5`（结果已在，约 1 分钟）→ `final`（G6 约 25 分钟，训练全部跳过，只重做报告）→ `supplement` → `publish supplement`。

**15. 2026-12-05 合约级可训练池化的调度（Claude）**

**问题。** 5080 上 3 个进程、80% 显存策略（每个进程 4.25 GiB）时，最大的 V3 合约级图整图训练在 HGT 前向的 Q 投影处显存不足，而 GPU 仍有 10.31 GiB 空闲。这是每进程上限在起作用。原因：上游 HGTLayer 对每个关系类型都在源类型的全部节点上算 K、V，在目标类型的全部节点上算 Q，训练时都要保留给反向传播；V3 合约级有 354–384 个关系类型（V0 为 126 个）。按实际图估计，前向保留的激活约为：

| 图（合约级） | 关系类型 | 前向保留（2 层） |
| --- | --- | --- |
| V0 unchecked_low_level_calls | 126 | 约 1.1 GiB |
| V3 front_running | 332 | 约 3.5 GiB |
| V3 reentrancy | 354 | 约 3.8 GiB |
| V3 unchecked_low_level_calls | 384 | 约 3.9 GiB |

前向在第二层 Q 投影时约达 3.9 GiB，与出错位置一致；反向峰值更高（估计 5–6.5 GiB，待实测）。

**为何不把显存比例提到 90%。** 3 个进程时每个 4.78 GiB，大概率仍低于反向峰值；且 3 × 4.78 GiB 加 4 个 CUDA 上下文约 16 GiB，超过 WSL2 实际可用的约 14.6 GiB，上限不再能保证不越界，可能随机显存不足或被 WDDM 挪到系统内存而大幅变慢。保持 80%。

**设计（只改 `docker/semgraph.sh` 与文档，训练代码、模型、建图、划分、种子、训练参数均不变）。**
- `supplement [line|contract]`：两部分可分别运行；已有的重复一律跳过，重跑只重算报告。行级 V2 用 `LINE_REPEATS`（默认 10，与已完成的 10 次一致），沿用 final 的批设置（每图一批）与进程数（3），并以 `compare --repeats` 与 final 的 V3、P 配对。合约级用 `CONTRACT_REPEATS`（默认 6，运行时可设）。
- 合约级配置实测（`contract_configuration`）：候选默认为“2 个进程、每图一批”（`CONTRACT_WORKERS`）与“3 个进程、16 个文件一批”；也可用 `CONTRACT_BATCH` 固定批设置、只测这一种。每个候选在临时工作目录（`data/stress`）中同时训练与进程数相同份数的最大合约级集合的 V3，各 2 轮，每秒采样 GPU 显存与利用率；记录是否放得下、每份 2 轮用时、折算的每小时 50 轮运行数、峰值显存与平均利用率。在放得下的候选中选每小时运行数最多的。这正是两个最大任务同时运行的显存压力测试。
- 记录按影响结果的全部因素命名（层级、池化、集合、进程数、批设置、每进程显存比例、代码版本），保存在 `runs/semgraph-5080/fit/`，只有完全匹配才复用；旧的 `batch_files_differentiable`、`fit_workers_differentiable` 不再使用。
- 若选定的批设置与已有的 50 轮可训练池化结果不同（批设置是运行名的一部分），已有结果保留并在日志中列出，但不计入这次结果；两种批设置的结果相同（G4）。
- 新的进程数（2）首次使用前跑一次 G6（约 20 分钟）。

**预期。** 整图训练时每轮只有一次前向与反向；16 个文件一批时最大集合每轮约 18 批，每批都要遍历全部关系类型，内核启动与 Python 开销约成比例增加。因此预计 2 个进程整图明显快于 3 个进程分批，但以实测为准，脚本按实测结果选择。

**云端验证。** 用替身镜像与替身 `nvidia-smi` 模拟：两个候选各测一次并写入记录，按每小时运行数选择；第二次运行直接复用记录、跳过已通过的 G6；已有的其他批设置结果被列出；`WORKERS`、`CONTRACT_REPEATS`、部分名的错误输入被拒绝。由于只改了驱动脚本（不在门槛代码范围内），accept、g5、final 与 G6（3 个进程）的标记仍然有效。


## 2026-12-13 | English translation and terminology review

Modified by Codex. This revision translates the following files or updates their references. The original text and historical file hashes remain available in the parent commit. No training was performed. The model architecture, split definitions, labels and reported metrics are unchanged.

- `compile_repair/REPORT_TEMPLATE.md`
- `compile_repair/artifacts/cp2_6c_v1/README.md`
- `compile_repair/artifacts/cp2_6c_v2/README.md`
- `compile_repair/artifacts/cp2_6c_v3/README.md`
- `compile_repair/artifacts/cp2_desc_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v2/README.md`
- `compile_repair/artifacts/cr_store_mando_v3/README.md`
- `compile_repair/artifacts/cr_store_mando_v4/README.md`
- `compile_repair/docs/README.md`
- `compile_repair/pipeline.py`
- `compile_repair/tests/test_core.py`
- `compile_repair/tests/test_environment.py`
- `compile_repair/tests/test_pipeline.py`
- `docker/B2R-export4090.py`
- `docs/history/github_archive_prompt8a_2026-10-27.md`
- `docs/history/github_archive_prompt8b_2026-10-28.md`
- `docs/history/github_archive_prompt8d_2026-10-29.md`
- `docs/history/github_archive_prompt8e_2026-10-29.md`
- `docs/history/github_archive_prompt8f_2026-10-29.md`
- `docs/history/github_archive_prompt8g_2026-10-30.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.
