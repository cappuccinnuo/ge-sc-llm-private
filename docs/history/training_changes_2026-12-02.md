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
- `docs/history/github_archive_prompt8a_2026-10-27.md`
- `docs/history/github_archive_prompt8b_2026-10-28.md`
- `docs/history/github_archive_prompt8d_2026-10-29.md`
- `docs/history/github_archive_prompt8e_2026-10-29.md`
- `docs/history/github_archive_prompt8f_2026-10-29.md`
- `docs/history/github_archive_prompt8g_2026-10-30.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.
