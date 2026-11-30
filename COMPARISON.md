# Claude five-run comparison

Claude: pinned commit 8acd68606d09ada10081fcd80ace28c7904545d8; existing mando environment; authors labels; five repeats with seed argument 1.

Baseline: local B labels, paper-range OneCycle, seed=1, one run per category and level. Different labels, schedules and splits mean this is a descriptive comparison, not a controlled single-factor experiment. Both retain author detached pooling and duplicate-containing cohorts.

| Level | Category | Paper F1 % | Local B seed1 F1 % | Claude mean F1 % | Claude SD | Runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| node | access_control | 89.46 | 89.19 | 88.69 | 1.07 | 5 |
| node | arithmetic | 91.18 | 90.63 | 91.24 | 0.26 | 5 |
| node | denial_of_service | 86.81 | 86.96 | 87.50 | 0.59 | 5 |
| node | front_running | 94.02 | 93.06 | 94.08 | 0.43 | 5 |
| node | reentrancy | 92.59 | 92.64 | 92.32 | 0.63 | 5 |
| node | time_manipulation | 95.04 | 94.49 | 95.93 | 0.14 | 5 |
| node | unchecked_low_level_calls | 90.09 | 90.89 | 93.10 | 0.93 | 5 |
| contract | access_control | 82.86 | 82.93 | 74.46 | 7.50 | 5 |
| contract | arithmetic | 88.13 | 92.31 | 92.60 | 5.01 | 5 |
| contract | denial_of_service | 89.33 | 85.71 | 85.76 | 4.17 | 5 |
| contract | front_running | 92.69 | 89.66 | 88.42 | 6.29 | 5 |
| contract | reentrancy | 93.84 | 91.30 | 89.71 | 4.53 | 5 |
| contract | time_manipulation | 95.68 | 100.00 | 91.13 | 5.82 | 5 |
| contract | unchecked_low_level_calls | 80.11 | 88.46 | 81.74 | 4.17 | 5 |
