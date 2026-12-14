# CP4.5 verification of definitions and uses in ordinary scoring

This batch uses `compile-repair@c8ca807a` and PROMPTS r2.21 §4.6f as its baseline. The root directory preserves the initial implementation, tests, two inventories of differences from historical results and individual attributions. See `continuation/` for the complete recheck after the second user authorization. Both comparisons use CP4.4 as the historical baseline.

## Evidence

| Question | Files |
|---|---|
| Which REF writebacks were approved? | [Initial approval](authorization.json), [repeated definitions in a neutral fixture](definition_request.json), [second approval](continuation/authorization.json) and [individual checks of the two write forms](write_semantics_request.json) |
| Which samples differed in the first run? | See [moves](moves_summary.json) and [exact restoration](exact_summary.json). Each row in [move attributions](moves_causes.jsonl.gz) and [restoration attributions](exact_causes.jsonl.gz) identifies the unit, mutation, affected nodes, instruction position, operation forms on both sides and SHA256. In the separately reported exact restoration case `cp3_13918`, deletion targets a TMP. See the write verification script for evidence. |
| Can the incorrect node be located? | [Probe tests](../../tests/test_cp45.py), [log of 22 probes](continuation/anchor_tests.log), [earlier and revised scores for stale names and deliberate errors](continuation/fixture_comparison.json) and [six production graph fixtures](continuation/review_scores.json) |
| Do scores agree with historical results? | [200 moves](continuation/moves_summary.json), [14,196 exact restorations](continuation/exact_summary.json) and [114 migrations](continuation/migration_summary.json). Each group also has a matching compressed JSONL file. Each row contains the input identity, graph digest, original score, primary and surviving metrics and evidence. |
| How is delivery verified? | [Final acceptance](acceptance.json), [production function line counts](continuation/scope.json), [tests](continuation/suites/), [document checks](doc_check.json) and [final SHA256 manifest](seal.json) |

## Verification procedure

Use the existing `compile-repair-production` environment from the repository root. Read compressed JSONL line by line with `gzip -dc` and align it with CP4.4 by `unit_id`, `operator` and `mutation_sha256`. The respective `*_tests.json` files record complete commands, working directories, exit codes and durations for module tests in both environments and DFG v2. Historical graphs for the handwritten fixtures are read from `compile-repair-local/cp4_4_v1/review/` using the registered SHA256 digests. Temporary outputs for both runs reside outside the repository in `compile-repair-local/cp4_5_v1/`.

The file `comparison_stop_seal.json` records files and production implementation hashes at the first comparison. The listed `initial_code.patch` is stored in Git as a [lossless gzip archive](initial_code.patch.gz). Its decompressed bytes correspond to the manifest SHA256. The final evidence seal records inputs and results for both runs. The delivery manifest additionally includes reports and code.

```bash
python -B -m pytest -q -p no:cacheprovider compile_repair/tests/test_cp45.py
gzip -dc compile_repair/artifacts/cp4_5_v1/initial_code.patch.gz | sha256sum
```

Review frozen results by inspecting receipts in read-only mode. Recalculation uses `open("x")` to protect existing results. The entry points in order are `review_fixtures.py`, `replay_scores.py moves|exact|migration`, `negative.py` and `fixture_comparison.py`. Full historical recalculation requires locally archived tool output and corpora. The entire process used CPU and cost USD 0.
