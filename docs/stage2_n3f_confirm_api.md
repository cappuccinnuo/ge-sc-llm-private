# N3F confirmation for the original AutoDL installation

Use the instance containing the completed max experiment and the 525 line fits.
The baseline launcher, 28 pinned files, the vector test and the saved training results
are kept in place. The installer authenticates to the GitHub Git Blobs API, checks
SHA-256 before installation and adds only the three entry points and this launcher.
It never calls Git or Hugging Face. A different or incomplete installation stops
with an error before any new training.

[Scoring and study design](stage2_n3f_confirm.md) at
[`96c9acf`](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/96c9acfc4689d4a44f992bb05be47504e0133320)
cover both tasks. The previous vector results are pinned to
[`29e6ff4`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/29e6ff4ae13ddd44dc2283ab3e0a9226a2c05a95).
The previous line report is at
[`81f2934`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/81f2934cec556fa19dcd3219dacb9007c355c813).

## Install and run both checks

Paste the block into an interactive Bash terminal on the same instance. Enter a read token
at the hidden prompt. The runner launches the checked line replay, then the contract
confirmation, under nohup. A line HOLD allows the second step. An input error stops it.

```bash
cd /root/autodl-tmp/n3f-max-2cafb28 && (
  set +x; set -euo pipefail; unset token;
  b=093d91ab1b461acd0c27726ceb3868279b4906e6;
  h=1f0fa8df5f8f758315580cc93156b400e4dbdfba74b371d127d1e2861ef1ad0a;
  f=$(mktemp); trap 'rm -f "$f"' EXIT;
  read -rsp 'GitHub Token (download): ' token </dev/tty; echo;
  [[ -n $token ]] || exit 1;
  printf 'Authorization: Bearer %s\n' "$token" |
    curl -q --http1.1 -fsS --retry 3 --retry-all-errors \
      --connect-timeout 10 --max-time 90 -H @- \
      -H 'Accept: application/vnd.github.raw+json' \
      "https://api.github.com/repos/cappuccinnuo/ge-sc-llm-private/git/blobs/$b" -o "$f";
  echo "$h  $f" | sha256sum -c -;
  printf '%s\n' "$token" | bash "$f" install;
  unset token;
  bash docker/n3f_confirm_api.sh all
)
```

The terminal follows `/root/autodl-tmp/n3f-confirm.log`. Closing the viewer leaves the
worker running. Look for `N3F_CONFIRM_DONE line`, `N3F_CONFIRM_DONE contract` and
`N3F_CONFIRM_RUN_DONE`. A second concurrent launch is blocked. If the process has
stopped, rerun just the interrupted step from the installation directory.

```bash
cd /root/autodl-tmp/n3f-max-2cafb28
bash docker/n3f_confirm_api.sh trained-lines
bash docker/n3f_confirm_api.sh contract-seeds
```

The second command validates and reuses completed fits. Set `WORKERS=1` in front
of it to run serially. The default is automatic. No training occurs during upload.

## Verify locally or publish

```bash
cd /root/autodl-tmp/n3f-max-2cafb28
bash docker/n3f_confirm_api.sh verify
```

The separate upload command below requests a GitHub token with Contents write.
It first performs the same local checks. It publishes to the **public** branch
`results/b2r-stage2-n3f-confirm-7b-96c9acf`. The two reports are readable at
the branch root. The split ZIP preserves the 440 confirmation artifacts including
the 14 held-out score tables, file names, identifiers, source locations, and
the two additional seeds' 140 sets of predictions and run metadata.
The whitelist excludes model checkpoints, vector caches, logs, unrelated files,
the old graph training directory and credentials.

```bash
cd /root/autodl-tmp/n3f-max-2cafb28 && bash docker/n3f_confirm_api.sh upload
```

The archive is checked locally by SHA-256 for every member and split into 2 MiB parts.
The uploader verifies the Git object ID of each upload, the entire remote tree,
parent and branch tip, and reads back the manifest. Large parts are not downloaded again.
After interruption, rerun the same upload command. An upload journal outside
`confirm` records acknowledged blobs. The create-only operation refuses to replace
different results. Only `N3F_CONFIRM_UPLOAD_VERIFIED` in
`/root/autodl-tmp/n3f-confirm-upload.log` indicates verified publication.
