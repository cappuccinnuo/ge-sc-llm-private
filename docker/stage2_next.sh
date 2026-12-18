#!/usr/bin/env bash
# Follow the bdfc5c8201fa Stage 2 Raw job on AutoDL. Run with bash from any directory.
# Default: stay on after encoding. AUTO_OFF=1 requests shutdown on successful completion.
# Optional: EXTRACT_LOG=/absolute/path/to/the/extraction.log for a custom log name.
set -euo pipefail
export B2R_HOME="${B2R_HOME:-/root/autodl-tmp/b2r4090}"
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
cd "$B2R_HOME/.."
export AUTO_OFF="${AUTO_OFF:-0}"
case "$AUTO_OFF" in
    0|1) ;;
    *) echo 'Expected AUTO_OFF=0 or AUTO_OFF=1' >&2; exit 2 ;;
esac
log="$PWD/stage2-next.log"
exec 8>>.stage2-next.lock
if ! flock -n 8; then
    echo "ALREADY_RUNNING see $log"
    exit 0
fi

# The background shell inherits the queue lock. The terminal only follows its log.
nohup bash -s >>"$log" 2>&1 <<'NEXT' &
set -eo pipefail
trap 'echo "STOPPED line $LINENO, check stage2-next.log. Instance left on."' ERR
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
echo "WAIT_EXTRACT $(date -Iseconds) AUTO_OFF=$AUTO_OFF"
exec 9>>"$B2R_HOME/.stage2-raw.lock"
flock 9
log=${EXTRACT_LOG:-}
if [[ -z "$log" ]]; then
    for candidate in stage2-extract-*.log stage2-extract.log stage2-online.log; do
        [[ -f "$candidate" ]] || continue
        if [[ -z "$log" || "$candidate" -nt "$log" ]]; then log=$candidate; fi
    done
fi
if [[ ! -f "$log" ]] || ! grep -Fxq 'Stage 2 extract completed for node and contract' "$log"; then
    echo "STOPPED No extraction success marker in ${log:-the extraction logs}. Check extraction before retrying."
    exit 1
fi
echo "EXTRACT_OK $log"
cd "$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa"
if [[ -f .n2-ready ]]; then echo N2_ALREADY_DONE; exit 0; fi
source docker/b2r-autodl.sh
# Use the migrated Stage 1 work folders for both the launcher and the encoder.
export STAGE2_WORK_LINE="${STAGE2_WORK_LINE:-$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line}"
export STAGE2_WORK_CONTRACT="${STAGE2_WORK_CONTRACT:-$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090}"
unset CATEGORIES
bash docker/stage2-autodl.sh stores
# G0 only reads keys and labels. Fail before spending GPU time on mismatched stores.
bash docker/stage2-autodl.sh align
gpu python -u - <<'PY'
import hashlib
import json
import os
from pathlib import Path

from semgraph.stage2 import device, features, n2
from semgraph.stage2.__main__ import CATEGORIES

# Same local snapshot and SHA-256 values as docker/B2R-graphcodebert.py.
model = Path(os.environ["B2R_HOME"]) / "graphcodebert-base/2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d"
hashes = {
    "config.json": "9db18719a4fa71bde36793df49c00b03642b57d0bd4cbd513fbd0a548eda3933",
    "merges.txt": "1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5",
    "special_tokens_map.json": "c611b1f7d416eb001ee4f293d903ea8c88e703463f1d403f1866a0352743fd00",
    "tokenizer_config.json": "994f46754c5bf4014f1aa92d34b1374319c3a6b3f702105cd5b742beaecd18ce",
    "vocab.json": "06b4d46c8e752d410213d9548eb27a54db70fda0319b6271fb8d59dead5e1cab",
    "pytorch_model.bin": "fc542850abf74be2df516bcdedfc2dcdb9bd02c8098a6d5f4d63da73cbcb9e71",
}
for name, digest in hashes.items():
    with (model / name).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise SystemExit(f"GraphCodeBERT hash mismatch at {name}")
print("MODEL_SHA256_OK", model.name)
jobs = []
for level, key in (("node", "STAGE2_WORK_LINE"), ("contract", "STAGE2_WORK_CONTRACT")):
    for category in CATEGORIES:
        folder = features.store_dir(os.environ[key], "V2s", category, level)
        manifest = json.loads((folder / "manifest.json").read_text())
        missing = manifest["coverage"]["files_without_extraction"]
        if missing:
            raise SystemExit(f"Incomplete extraction at {folder}, {len(missing)} files, e.g. {missing[:3]}")
        jobs.append((level, category, folder))

target = device.resolve(os.environ.get("DEVICE", "auto"))
if target == "cpu":
    raise SystemExit("N2 requires a visible GPU for this launcher")
encoder = n2.Encoder(model, target, 32)
encoder.name = dict(repo_id="microsoft/graphcodebert-base", revision=model.name, files=n2.fingerprint(model))
for index, (level, category, folder) in enumerate(jobs, 1):
    entry = n2.encode_store(folder, encoder)
    print(f"N2 {index}/{len(jobs)} {level} {category} coverage={entry['statement_coverage']}")
PY
touch .n2-ready
echo "N2_READY $(date -Iseconds)"
if [[ "$AUTO_OFF" == 1 ]]; then
    echo SHUTDOWN_REQUESTED
    sync
    /usr/bin/shutdown
fi
NEXT
pid=$!
exec 8>&-
echo "Stage 2 queue PID=$pid log=$log"
tail --pid="$pid" -n 15 -F "$log" || true
wait "$pid"
