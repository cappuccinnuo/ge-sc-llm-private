# Deep learning

The two report views are [contract detection](contract/README.md) and
[line localization](line/README.md). [Shared adapters](shared/README.md)
participate in both. A model can have distinct training heads or separate fits
while sharing data preparation and upstream provenance.

To inspect the planned membership including shared methods, run
`python3 -m baselines list --family deep_learning --task line` or replace
`line` with `contract`. Append `--scope rhda` to limit the view to RHDA's comparisons.
