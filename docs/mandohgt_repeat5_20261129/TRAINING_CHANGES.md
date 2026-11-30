# 训练变更及问题记录

## 授权范围与参数

用户要求执行 Claude 分支流程，作为本地先前结果的对照；重复次数由默认 20 改为命令行 --repeat 5。后续明确要求使用现有 mando 环境并补齐依赖。除上述环境和次数选择外，沿用分支默认行为，未改训练、模型、标签或数据集源码。

## 环境处理

- 系统原缺 libgraphviz-dev，已通过 WSL root 执行用户指定 apt 安装；build-essential 原已安装。
- 新环境 setup.sh cu111 在下载 PyTorch 时按用户要求停止。未在该新环境启动实验。
- 原 mando 为 Python 3.7.12、torch 1.8.1+cu111、DGL 0.6.1。
- 新增 pygraphviz 1.7、py-solc 3.2.0、semantic-version 2.10.0，详见 mando_package_changes.json；原有包未升级或降级。
- pip 下载曾出现 SSL EOF，pip 自带重试后成功，最终退出码 0；日志完整保留。
- 之前的 ModuleNotFoundError: No module named pygraphviz/solc 已通过补依赖解决，入口导入验收通过。

## 对照边界

- Claude authors 标签不是本地早期 A：它读取各类别 SolidiFI 文件，但保留 SmartBugs 同名记录取最后一条的行为；本地 B 会合并并按当前类别筛选。
- 本地最近一轮限制 OneCycle 在论文上下限内；Claude 保留默认调度器参数，合约实际起点 0.0004、峰值 0.01、调度最低值 4e-8；节点起点 0.0002、峰值 0.005、最低值 2e-8。本次不更改。
- 两者当前均使用作者 .tolist() 截断池化梯度。
- 本次五次均值与本地一次 seed=1 是描述性对照，标签、学习率、划分和运行次数不同，不能把分数差异归因为单一因素。
- 保留作者划分和重复样本；不将结果称为去重后的泛化评估。
- 本次 Python 及部分依赖版本不同于 Claude 的新建 3.8 环境，需以实际构图 verify 验收，不宣称逐包环境一致。

## 原始输入缓存复用

原始 fetch 的部分克隆在逐个补取对象。本地 ge-sc-transformer 保存同一作者提交 f791a855 的全部 1256 个所需 blob，缺失 0 个。通过 Git pack-objects/index-pack 将这些已提交内容补入新 checkout 的对象库；未复制工作区修改、旧生成图或旧权重，也未修改 Claude fetch 源码。原 fetch 继续完成 checkout 及编译器哈希校验；详见 git_object_cache_reuse.json。

编译器缓存：已有或复制的二进制均逐个比对 Claude config.py 指定的 SHA256，20/20 通过。只复用原始输入和工具缓存；图仍由 Claude 原始生成器新建，模型仍从头初始化。
