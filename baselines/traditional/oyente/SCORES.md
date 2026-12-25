# Dataset A results from archived Oyente observations

These are **archive-coverage measurements** on the registered Dataset A
folds. They describe how much of A can be scored from verified published
records. They cannot estimate the performance or completion rate of a
new Oyente run. See the [handoff](HANDOFF.md) for the join, the
[historical replay](mando2022/README.md) for the separate 128-entry comparison
and the [run guide](README.md) for reproducible commands.

All F1 values and coverage are percentages. **All** and **OK** use equal
weight for each of the five held-out folds. All includes empty predictions
on failure. OK uses only successful observations. A dash means that at least
one fold had no usable observations. The pooled columns combine confusion
counts first. Pooled OK can be computed whenever any observation succeeded.
The Control column gives the unrestricted five-fold mean on the typed
population. Unsupported rows are omitted here and retained in the JSON and CSV.

| Mode | Task | Eligible | OK | Coverage | Missing | Compile | Invalid | Changed source | Timer warning |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| strict | contract | 656 | 136 | 20.73 | 276 | 235 | 5 | 3 | 1 |
| strict | line | 284 | 43 | 15.14 | 236 | 1 | 0 | 3 | 1 |
| mando | contract | 846 | 166 | 19.62 | 367 | 301 | 8 | 3 | 1 |
| mando | line | 423 | 51 | 12.06 | 367 | 1 | 0 | 3 | 1 |
| mando_typed | contract | 568 | 123 | 21.65 | 236 | 200 | 5 | 3 | 1 |
| mando_typed | line | 284 | 43 | 15.14 | 236 | 1 | 0 | 3 | 1 |

## strict

| Task | Category | OK / eligible | Coverage | All | OK | Pooled all | Pooled OK | Control |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| File | AC | 33 / 114 | 28.95 | 0.00 | 0.00 | 0.00 | 0.00 | n/a |
| File | AR | 27 / 120 | 22.50 | 36.19 | 80.00 | 33.33 | 96.00 | n/a |
| File | DoS | 15 / 92 | 16.30 | 4.00 | 10.00 | 4.26 | 33.33 | n/a |
| File | FR | 13 / 88 | 14.77 | 4.00 | — | 4.44 | 40.00 | n/a |
| File | RE | 29 / 142 | 20.42 | 10.14 | 37.14 | 10.67 | 88.89 | n/a |
| File | TM | 19 / 100 | 19.00 | 4.00 | 20.00 | 3.92 | 40.00 | n/a |
| Line | AC | 16 / 57 | 28.07 | 0.00 | 0.00 | 0.00 | 0.00 | n/a |
| Line | AR | 13 / 60 | 21.67 | 0.71 | 69.09 | 0.31 | 64.86 | n/a |
| Line | DoS | 5 / 46 | 10.87 | 0.00 | — | 0.00 | 0.00 | n/a |
| Line | RE | 5 / 71 | 7.04 | 0.09 | — | 0.09 | 88.89 | n/a |
| Line | TM | 4 / 50 | 8.00 | 0.00 | — | 0.00 | 0.00 | n/a |

## mando

| Task | Category | OK / eligible | Coverage | All | OK | Pooled all | Pooled OK | Control |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| File | AC | 33 / 114 | 28.95 | 25.15 | 66.76 | 24.62 | 66.67 | n/a |
| File | AR | 27 / 120 | 22.50 | 36.19 | 80.00 | 33.33 | 96.00 | n/a |
| File | DoS | 15 / 92 | 16.30 | 15.71 | 40.00 | 16.00 | 88.89 | n/a |
| File | FR | 13 / 88 | 14.77 | 4.00 | — | 4.44 | 40.00 | n/a |
| File | RE | 29 / 142 | 20.42 | 11.97 | 40.00 | 13.16 | 100.00 | n/a |
| File | TM | 19 / 100 | 19.00 | 8.00 | 30.00 | 7.69 | 66.67 | n/a |
| File | UL | 30 / 190 | 15.79 | 5.72 | 60.00 | 6.12 | 85.71 | n/a |
| Node | AC | 16 / 57 | 28.07 | 0.36 | 30.61 | 0.30 | 22.78 | n/a |
| Node | AR | 13 / 60 | 21.67 | 2.71 | 72.75 | 1.03 | 77.52 | n/a |
| Node | DoS | 5 / 46 | 10.87 | 0.52 | — | 0.41 | 51.72 | n/a |
| Node | FR | 4 / 44 | 9.09 | 0.00 | — | 0.00 | 0.00 | n/a |
| Node | RE | 5 / 71 | 7.04 | 0.35 | — | 0.30 | 60.71 | n/a |
| Node | TM | 4 / 50 | 8.00 | 0.10 | — | 0.08 | 30.77 | n/a |
| Node | UL | 4 / 95 | 4.21 | 0.46 | — | 0.52 | 59.57 | n/a |

## mando_typed

| Task | Category | OK / eligible | Coverage | All | OK | Pooled all | Pooled OK | Control |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| File | AC | 33 / 114 | 28.95 | 0.00 | 0.00 | 0.00 | 0.00 | 25.15 |
| File | AR | 27 / 120 | 22.50 | 36.19 | 80.00 | 33.33 | 96.00 | 36.19 |
| File | DoS | 15 / 92 | 16.30 | 4.00 | 10.00 | 4.26 | 33.33 | 15.71 |
| File | RE | 29 / 142 | 20.42 | 10.14 | 37.14 | 10.67 | 88.89 | 11.97 |
| File | TM | 19 / 100 | 19.00 | 4.00 | 20.00 | 3.92 | 40.00 | 8.00 |
| Node | AC | 16 / 57 | 28.07 | 0.00 | 0.00 | 0.00 | 0.00 | 0.36 |
| Node | AR | 13 / 60 | 21.67 | 2.71 | 72.75 | 1.03 | 77.52 | 2.71 |
| Node | DoS | 5 / 46 | 10.87 | 0.10 | — | 0.08 | 15.00 | 0.52 |
| Node | RE | 5 / 71 | 7.04 | 0.35 | — | 0.30 | 87.18 | 0.35 |
| Node | TM | 4 / 50 | 8.00 | 0.02 | — | 0.02 | 10.00 | 0.10 |

## Interpretation

Failure counts describe eligible file/category pairs. Missing combines
72 unmatched Curated entries and 295 SolidiFI entries without matching
input bytes in the untyped run. The three changed sources have matched
names and different bytes. The conservative timer treatment discards
findings from one RE file. These distinctions matter when reading the
large difference between full and success-only recall. Failures on clean
files add true negatives, so also inspect coverage and the per-fold
confusion counts. Keep these archive-based figures separate from results
using newly collected observations.
