# AutoDL RTX 4090 B2R contract results

Training commit 288ab422f129e3be2f0e97643e0bb0895ddb28a7

Each experiment uses seven categories, five folds per category, V0 and V3, and seed 1.
Counts include saved formal folds only. Partial means cover the listed folds only.
Worker counts may change mid-run. Batch size and pooling mode identify separate experiments.
The quick-v1 comparison and its probe files are timing evidence. They do not count toward the 70 fits.
A snapshot taken during training excludes outputs saved after collection.

| Pooling | Batch | V0 | V3 | Saved |
|---|---:|---:|---:|---:|
| authors | 32 | 4/35 | 0/35 | 4/70 |
| authors | 128 | 35/35 | 35/35 | 70/70 |
| differentiable | 32 | 6/35 | 0/35 | 6/70 |
