# Restoring gradients through contract-level pooling in the Claude implementation

The existing mando environment ran commit `3a7dd07c8f2504aca24fe15376c68f8cf4ce4aea` from Claude’s mandohgt branch. All 35 contract-level runs completed, with five 50-epoch runs per category across seven categories. Training took 29 minutes 22 seconds on an RTX 3050 with no CPU fallback.

The new setting `--pooling differentiable` uses `torch.stack` to preserve gradients through mean pooling. The runs reused the previous source-code fusion graphs and `authors` labels without changing the training source. Each run reinitialized the model. The comparison uses the previous five runs with Claude’s implementation of the authors’ pooling method. The seed argument remained 1. The original entry point did not fix the NumPy seed for splitting.

## Mean across all five runs

The metric is Buggy-F1 (%) for the vulnerable class. The current results show the mean ± sample standard deviation over five runs. Changes are in percentage points. The published values correspond to the source-code NodeType One-Hot configuration in Table II.

|Category|Published|Previous, gradients interrupted|Current, gradients restored|Change|
|---|---:|---:|---:|---:|
|Access control|82.86|74.46|89.41 ± 9.76|+14.95|
|Arithmetic|88.13|92.60|91.93 ± 2.47|-0.67|
|Denial of service|89.33|85.76|93.48 ± 3.60|+7.71|
|Front-running|92.69|88.42|94.90 ± 4.01|+6.48|
|Reentrancy|93.84|89.71|95.27 ± 2.40|+5.56|
|Time manipulation|95.68|91.13|93.30 ± 2.49|+2.17|
|Unchecked low-level calls|80.11|81.74|85.21 ± 6.84|+3.47|
|Mean across seven categories|88.95|86.26|91.93|+5.67|

## Individual scores and the authors’ selection rule

The authors’ published aggregation function selects the upper half of the scores, retaining the top two for five runs. The final column illustrates the effect of this convention. The primary estimate remains the mean of all five runs.

|Category|Five individual F1 scores (%)|Mean of the top two|
|---|---|---:|
|Access control|100.00 / 84.85 / 97.44 / 75.86 / 88.89|98.72|
|Arithmetic|92.31 / 94.44 / 88.24 / 90.91 / 93.75|94.10|
|Denial of service|97.30 / 90.91 / 96.55 / 88.89 / 93.75|96.92|
|Front-running|96.55 / 89.66 / 100.00 / 92.31 / 96.00|98.28|
|Reentrancy|95.65 / 93.33 / 92.31 / 97.30 / 97.78|97.54|
|Time manipulation|92.86 / 91.67 / 93.75 / 90.91 / 97.30|95.52|
|Unchecked low-level calls|88.46 / 92.31 / 88.46 / 75.00 / 81.82|90.38|

## Verification and limitations

All stages exited with code 0. Means, sample standard deviations and top-two means recalculated from the 35 raw classification reports matched the reported values. Hashes of the graphs and contract labels for all seven categories and of the previous raw reports remained unchanged. The experiment retained the authors’ repeated samples and random splits. The two batches used unpaired splits, so pooling alone cannot account for the full difference by inference. The results do not measure generalization after deduplication. Access control in the first run and front-running in the third achieved 100% F1 on the original small test sets. Only the final weights and test list for each category were retained, precluding complete sample-level replay of those two earlier runs.

The default OneCycle learning rate started at 0.0004, peaked at 0.01 and reached 4e-8 for the last update. The report stores both summaries and distinguishes the top-two mean from the full mean.

- [Current report](report_differentiable.json)
- [Previous report](report_authors.json)
- [Run-level results and comparison](comparison_differentiable.json)
- [Verification and hashes](docs/mandohgt_differentiable_20261130/acceptance.json)
- [Paper](https://hoanghnguyen.com/assets/pdf/nguyen2023msr.pdf)
