# Stage 2 joint follow-up

This branch runs a bounded follow-up to the line-level Pilot. It tests B, C and C-node on denial_of_service and arithmetic. The Pilot informed the choice to continue on these two categories. Treat the follow-up as exploratory and disclose that selection. Other categories and teacher arms are outside this run.

B is the joint HGT baseline. C adds the frozen, cross-fitted local score and a gated graph correction. C-node has a local correction head. Its HGT states do not feed its prediction. Check the parameter counts and unused layers in each audit before making a capacity claim. The comparisons are C minus B and C minus C-node for both node and contract predictions. Report the all-source and D+L results separately. Use the original all-source inner threshold for the calibrated comparison.

## Run on AutoDL

Use the same data disk as the Pilot. Keep the original Raw directory ending in bdfc5c8201fa, its .n2-ready marker, the train environment and both V2s stores. No extraction, re-encoding, checkout replacement or private credentials are needed. The launcher checks the base hashes, tries GitHub blob, raw and contents endpoints, verifies SHA-256 before use and caches the small modules. All output goes under `$B2R_HOME/semgraph-stage2-joint-v1`.

Save the verified launcher as `/root/autodl-tmp/stage2_joint.sh`. Run the following from that directory on an instance with a working GPU.

```bash
AUTO_OFF=0 nohup bash stage2_joint.sh auto >>stage2-joint.log 2>&1 </dev/null &
tail --pid=$! -n 25 -F stage2-joint.log
```

Use the same command to resume. Ctrl+C stops the log viewer. The background process keeps running. An exclusive lock prevents overlapping Pilot and joint launches. Switching to AUTO_OFF=1 requests instance shutdown after a successful report if the shutdown command is installed and no GPU compute processes are visible. It can interrupt unrelated CPU jobs. The default is to keep the instance running. A failed run needs attention and may continue to incur charges.

| Mode | Work |
|---|---|
| prepare | Verify source and download modules only |
| check (default) | Check file sets, node keys, labels, folds and N2 availability on CPU |
| tune | Check data and numerical agreement, measure training throughput and cache settings |
| auto | Check, tune or reuse a matching profile, resume all folds and generate both reports |
| report | Regenerate the latest completed set of folds on CPU |

## What is checked

G0 requires exact scored-node key and label agreement in each shared file, complete coverage of line files and consistent held-out assignments. G1_REVIEW flags missing coverage metadata or a coverage target missed. Review alignment.json before interpreting results. The existing file_kfold5 split, seed 1, original node loss, joint file loss, 50 epochs, one accumulated optimizer update per epoch and inner calibration stay fixed.

Before tuning on a new profile each arm is compared on a small training-only sample with dropout disabled. The check uses identical model weights, nonzero attribute projections and fixed local inputs for the two residual arms. It compares node logits, contract logits and independent gradients of both losses. Training uses real cross-fitted local scores. First, middle and final gradient audits remain enabled.

The scheduler tests C on training partitions, including the local solver for training files. It considers full batch and selected split batches with up to five simultaneous independent folds, subject to available memory and CPU quotas. Timing estimates exclude prediction, some solver work and reporting. RETUNE=1 forces a fresh measurement. A full batch covers only the current training partition. On CUDA memory pressure the scheduler lowers concurrency first. Changing batch size uses a different output directory, so previous results remain intact. A matching completed fold is reused. Interrupted fits restart at fold granularity.

## Completion

The two categories, three arms and five folds produce 30 result files. Each includes an inner and an outer fit. Each fold has inner_nodes.csv.gz, inner_files.csv.gz, nodes.csv.gz and files.csv.gz. JOINT_FOLDS_DONE identifies the completed view, followed by metric computation and 220 comparisons. JOINT_DONE gives the path to report.md and report.json. If reporting alone fails, run `bash stage2_joint.sh report`. The reports view uses symlinks to runs. Keep both directories together. This launcher never publishes experiment outputs.

## Tests

From the repository root run `python -m pytest tests/stage2` with a compatible Torch, DGL, NumPy, SciPy and scikit-learn environment. The synthetic CPU tests check the optimized kernels, both losses, isolated nodes, parallel edges, split isolation, resume and report equivalence. Hardware-specific speed and numerical checks run on the target device.

## Optional CPU comparison after JOINT_DONE

The original report contains C minus B and C minus C-node at both evaluation levels. Run the following once after JOINT_DONE to add C minus P1-local and C-node minus P1-local at node level. The original launcher, training cache and original reports are unchanged. This command can also run after an earlier launch has completed.

```bash
cd /root/autodl-tmp && (
  set -e
  r=cappuccinnuo/ge-sc-llm-private
  f=$(mktemp)
  trap 'rm -f "$f"' EXIT
  for url in "https://api.github.com/repos/$r/git/blobs/93a988746a0f391849c9beee135212012fd917bf" \
             "https://raw.githubusercontent.com/$r/stage2-joint-speed/docker/stage2_compare_local.py"; do
    if curl -q -fsSL --retry 1 --connect-timeout 5 --max-time 20 \
      -H 'Accept: application/vnd.github.raw+json' "$url" -o "$f" &&
      echo "4f6d70f2678575c2c31bc721b4d05990b034c1b722aad6024d07aad00d811992  $f" | sha256sum -c -; then
      /root/autodl-tmp/b2r4090/train/bin/python -I -u "$f"
      exit 0
    fi
  done
  echo DOWNLOAD_FAILED
  exit 1
)
```

The script reads the local Pilot view 5e6f9988175607ee, verifies 31 files against the published Pilot commit a58a5d127c96887ace05fca186358898af22f909, and reads the latest completed joint view and pinned metric code. It requires no GPU and performs no training or publication. Keep the original views, runs and joint src-cache on the same disk. LOCAL_REPORT_DONE prints the new directory under semgraph-stage2-joint-v1/auto/with-local. Its report.json and report.md include 220 joint and 140 additional node comparisons.

The contract and line files have different manifests and split hashes. The comparison requires matching inner and outer node identities, labels, training node counts, solver settings and compatible feature configurations. Calibration uses each arm's own inner scores. The unexposed subset excludes records flagged by either arm, since contract training includes additional files. The local_audit record shows differences between the actual frozen local logits and P1-local. Check that record before attributing any change solely to the correction. This supplement uses the same two exploratory categories as the Pilot.
