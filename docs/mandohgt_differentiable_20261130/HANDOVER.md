# 合约恢复池化梯度：交接记录

用户授权：仅合约级，七类各五次，mando 环境，离线可继续。按 Claude 新命令执行，不改训练源码。源码已快进至 3a7dd07c8f2504aca24fe15376c68f8cf4ce4aea。

阶段验收：git pull --ff-only 成功；17 项单元测试通过；合约 verify 输出 all checks passed；七类融合图实际内容摘要与上一轮一致，源码图及标签文件已记录 SHA256；旧合约七类各五次完整，单独记录原始报告哈希。

新配置：contract，authors 标签，differentiable 池化，50 epoch，repeat=5，seed 参数=1。新结果目录 contract-authors-differentiable-e50-lr0.0005-0.01-s1-ea8c3d67。每次模型从头初始化；不重跑节点级或旧合约基线。

执行由 tmux 后台托管，训练及报告读取本地数据，不需要网络。已核验 Windows 交流/直流自动睡眠和休眠均为 0。断网后不要关闭电脑或终止 WSL。其他 tmux 会话保留。

自动步骤：train --device auto → 仅 CUDA OOM 时以 --device cpu 补足 → report_differentiable.json → report_authors.json → 重算指标、核对旧报告/图哈希及源码完整性。其他错误即停，failure.txt 保存原始错误。完成状态为 COMPLETE_LOCAL_PUBLICATION_PENDING；GitHub 推送需恢复网络，目标 results/mandohgt-differentiable-20261130（日期按 UTC）。

execution.json、pipeline.state、pipeline.log 和各阶段日志记录实时状态。最终 acceptance.json 记录验收及结果哈希。

2026-11-30T03:59:35.156690+00:00 开始合约级 differentiable 训练：七类各五次，mando 环境，原生 train 入口。

启动验收：2026-11-30T04:01:15.928601+00:00，tmux 后台及 mando 解释器已核验；RTX 3050 上权限访问控制首个 50 epoch 轮次已完成并写入 test_report.json，累计 1/35，尚未触发 CPU 回退。启动凭据见 startup_receipt.json。现在可断网，训练和报告仍会继续。

2026-11-30T04:28:57.881985+00:00 35 次训练及两份报告完成，均值/标准差/最佳两次重算通过，旧结果及图未变。联网后推送结果分支。

复核 2026-11-30T05:43:04.108176+00:00：35/35，tmux 已正常退出（0），全程 GPU，无 CPU 回退。重新核对原始报告及封存哈希通过。七类平均 F1 由 86.2615% 到 91.9283%，新旧随机划分未配对。正在按此前授权发布结果分支。
