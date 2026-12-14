# Restoring gradients through pooling for contract-level classification

The user authorized contract-level experiments only, with five runs for each of seven categories in the mando environment and permission to continue offline. Follow Claude's new commands without editing the training source. The source tree was fast-forwarded to 3a7dd07c8f2504aca24fe15376c68f8cf4ce4aea.

Stage acceptance checks: git pull --ff-only succeeded, 17 unit tests passed and contract verification returned all checks passed. Content digests of the fused graphs for all seven categories matched the previous round. SHA256 digests were recorded for source graphs and label files. All five earlier contract runs were complete for each of the seven categories. Original report hashes were recorded separately.

New configuration: contract, authors labels, differentiable pooling, 50 epochs, repeat=5, seed argument=1. The new results directory is contract-authors-differentiable-e50-lr0.0005-0.01-s1-ea8c3d67. Initialize each model from scratch. Neither the node-level task nor the previous contract baseline will be rerun.

Execution runs in the background under tmux. Training and reporting read local data and require no network connection. Windows automatic sleep and hibernation timeouts were verified as 0 on AC and battery power. Keep the computer and WSL running after disconnecting. Other tmux sessions remain intact.

Automated sequence: train --device auto → complete outstanding runs with --device cpu only on CUDA OOM → report_differentiable.json → report_authors.json → recompute metrics, check earlier report and graph hashes, and verify source integrity. Stop on other errors and preserve the original error in failure.txt. The completion state is COMPLETE_LOCAL_PUBLICATION_PENDING. A GitHub push requires restored connectivity. The target is results/mandohgt-differentiable-20261130 (UTC date).

Live status appears in execution.json, pipeline.state, pipeline.log and the stage logs. The final acceptance.json records validation and result hashes.

2026-11-30T03:59:35.156690+00:00 Contract-level differentiable training began using the native train entry point in mando, with five runs per category across seven categories.

Startup verification at 2026-11-30T04:01:15.928601+00:00 confirmed the background tmux session and mando interpreter. The first 50-epoch access control run on the RTX 3050 finished and wrote test_report.json, bringing progress to 1/35. No CPU fallback had occurred. See startup_receipt.json. Training and reporting can now continue offline.

2026-11-30T04:28:57.881985+00:00 All 35 training runs and both reports were complete. Recalculation confirmed the means, standard deviations and top two results. Earlier results and graphs remained unchanged. Push the results branch when connectivity returns.

Review at 2026-11-30T05:43:04.108176+00:00 confirmed 35/35 runs. The tmux session exited normally (0). All runs used the GPU without CPU fallback. Original reports and sealed digests passed revalidation. Mean F1 across the seven categories rose from 86.2615% to 91.9283%. The two sets of random splits were unpaired. Publication of the results branch was underway under the prior authorization.

---

English translation by Codex, 2026-12-13. The entries above describe historical work. This translation does not change the experiments, training code or measured results.
