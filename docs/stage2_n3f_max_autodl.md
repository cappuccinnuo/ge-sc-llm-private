# AutoDL retest with cached N3F vectors

The installer pins [experiment 2cafb28](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/2cafb28c4bb721fad6e6adca1cda90c1d0af4d63)
and the matching [exporter](../docker/export_n3f_real_results.py). The [experiment notes](stage2_n3f.md)
describe the original MANDO-HGT classification and aggregation rules on the fixed B2R splits.

## Install and run the vector test

Run the block in a Bash terminal on the existing instance. The download prompt accepts a
GitHub token with read access. The installer copies the four runtime directories from
`/root/autodl-tmp/n3f` into a new directory. It verifies pinned files using SHA-256 and
fetches missing or different copies from the GitHub Git Blobs API. Neither a Git fetch
nor a checkout of omitted paths is required. The training Python, stores, archived
predictions and both vector caches stay under `/root/autodl-tmp/b2r4090`.

```bash
cd /root/autodl-tmp && (
  set +x; set -euo pipefail;
  b=9b5cdebfb950cb23173b004e90b5cb200ed547b3;
  h=3b08fb6a39925470ee82f5c2bda22552efe9036754bd579564ef1df2a30bca57;
  f=$(mktemp); trap 'rm -f "$f"' EXIT;
  unset token; read -rsp "GitHub token (download): " token </dev/tty; echo;
  [[ -n $token ]] || exit 1;
  printf 'Authorization: Bearer %s\n' "$token" |
    curl -q --http1.1 -fsS --retry 3 --retry-all-errors --connect-timeout 10 --max-time 90 \
      -H @- -H 'Accept: application/vnd.github.raw+json' \
      "https://api.github.com/repos/cappuccinnuo/ge-sc-llm-private/git/blobs/$b" -o "$f";
  echo "$h  $f" | sha256sum -c -;
  printf '%s\n' "$token" | bash "$f" install;
  unset token;
  bash /root/autodl-tmp/n3f-max-2cafb28/run.sh test
)
```

Both `7b` and `graphcodebert` should log 56,948 cached functions each. This mode
never generates missing vectors. The probes and calibration regressions are refitted
on their original partitions. A rerun skips finished categories with valid hashes.
The output is in `semgraph-stage2-n3f/test/7b-aliased-original-question@0.75-d512-max`
under `B2R_HOME`. The previous output directory stays in place.

Read `N3F_TEST_DONE` for the main screens and the separate line admission rule.
The vector test covers both tasks, including all seven categories in each main table.
`real.md` gives the extra DAppSCAN and LLMAV contract comparisons.
No training job starts automatically.

## Verify or publish the test results

Run one command at a time. Local verification is optional. Publication repeats the same checks.
The upload prompt requests a GitHub token with Contents write access. Do not put a token
into a command, a log or a source file.

```bash
bash /root/autodl-tmp/n3f-max-2cafb28/run.sh verify
bash /root/autodl-tmp/n3f-max-2cafb28/run.sh upload
```

The public destination is `results/b2r-stage2-n3f-max-7b-2cafb28`. The export includes
the 18 original outputs (two Markdown reports, two JSON reports, seven JSON category
parts and seven NPZ score files with names, identifiers and source locations).
It also includes 1,575 fold results, summary tables, two contract source and AUC tables,
checksums and sanitized timing events when available. It excludes the vector caches,
weights, raw logs and graph training outputs.

The uploader creates a new ref once and verifies the tree and every file by readback.
Wait for `N3F_UPLOAD_VERIFIED`. If the worker stops before that marker, rerun only
`upload` with the same data and test log. The journal tracks confirmed blob IDs.
A differing remote branch is never overwritten.

## Run line training separately

Require `real_lines_pass=True` and `N3F_TRAIN_STORES base=original missing=none` from
this version's test. The graph job also validates the original-name V2s stores and their
alignment with the normalized text. Restore any missing original stores before training.
Changing the baseline would break the comparison. A `pass=False` for the primary vector
screens is compatible with passing the separate line admission rule.

```bash
bash /root/autodl-tmp/n3f-max-2cafb28/run.sh train
```

This runs 525 fits (seven categories, five folds, five arms and three seeds). The output
is in `semgraph-stage2-n3f/graph/real-line-max`. Expect `N3F_TRAIN_DONE` after the
final report. Use `run.sh report` to rebuild it from completed folds. This launcher
does not train a contract model.

## Reconnect

The runner uses `nohup` and follows the selected log. If the terminal disconnects,
check the appropriate log before relaunching. Start only one job at a time.

```bash
cd /root/autodl-tmp
tail -n 25 n3f-max-test.log
tail -n 25 n3f-max-upload.log
tail -n 25 n3f-max-train.log
```
