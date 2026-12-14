# Training changes and issues

Pulling Claude's branch introduced a differentiable subclass in models.py that uses torch.stack to retain gradients through mean pooling. The default authors model remained unchanged. No additional edits were made to Claude's training, model or data code.

The sole deliberate change to the training options was --pooling differentiable. Existing authors graphs and contract labels were reused in the existing mando environment without installing or upgrading dependencies. The effective learning rate followed the default OneCycle schedule from 0.0004 to a peak of 0.01, with 4e-8 used for the final update. No additional lower bound was imposed.

The seed argument was fixed at 1, but the original contract partitioning procedure did not fix the NumPy seed. The two test sets may therefore differ. Comparison with the previous five runs evaluates configurations and cannot isolate the effect of a single variable under fixed splits. The entry point uses completed reports to determine how many runs remain to reach five per category. It does not resume interrupted epochs. Only the last run's weights are retained for each category.

The new run ID separates these results from the earlier contract directory. Additions were confined to launch and acceptance wrappers and records in this batch's control directory. Application source remained unchanged. Verification found no tracked source differences.

On GPU OOM, switch to the CPU as explicitly instructed by the user and record the number of completed runs per category before the switch. On any other error, stop and preserve the evidence. No training errors have occurred so far.

2026-11-30T03:59:35.156757+00:00 Contract-level differentiable training began using the native train entry point in mando, with five runs per category across seven categories.

2026-11-30T04:28:57.882032+00:00 All 35 training runs and both reports were complete. Recalculation confirmed the means, standard deviations and top two results. Earlier results and graphs remained unchanged. Push the results branch when connectivity returns.

Review at 2026-11-30T05:43:04.108176+00:00 confirmed 35/35 runs. The tmux session exited normally (0). All runs used the GPU without CPU fallback. Original reports and sealed digests passed revalidation. Mean F1 across the seven categories rose from 86.2615% to 91.9283%. The two sets of random splits were unpaired. Publication of the results branch was underway under the prior authorization.

---

English translation by Codex, 2026-12-13. The entries above describe historical work. This translation does not change the experiments, training code or measured results.
