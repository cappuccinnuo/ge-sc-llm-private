#!/usr/bin/env bash
# N3 v2 development study (docs/stage2_n3v2.md). Keeps every earlier study read-only.
#   check     CPU preflight                       probe     teacher diagnostic before any study step (teacher)
#   prepare   inventory + bench + round 1 + G4' sheet (teacher)
#   review    score the filled G4' sheet          train     select + round 2 + targets + 30 fits + report
#   report    rebuild the report                  inventory|bench|round1|select|round2|targets|fits  single steps
# DEVICE=auto, TEACHER_WIDTH=auto, WORKERS=auto, N3_RETUNE=0, optional TEACHER_GGUF + TEACHER_SHA256,
# TEACHER_FORMAT=binary|reason|abstain (default: protocol). probe: PROBE_FORMATS, PROBE_PER_CATEGORY,
# optional PROBE_GGUF + PROBE_SHA256 (a second teacher to compare).
set -euo pipefail
mode=${1:-check}
case "$mode" in
    check|probe|prepare|review|train|report|inventory|bench|round1|select|round2|targets|fits) ;;
    *) echo 'Usage: bash stage2_n3v2.sh [check|probe|prepare|review|train|report|inventory|bench|round1|select|round2|targets|fits]' >&2; exit 2 ;;
esac
[[ $# -le 1 && ${TEACHER_WIDTH:-auto} =~ ^(auto|[1-9][0-9]*)$ ]] || { echo 'Expected one mode and TEACHER_WIDTH=auto or a positive integer.' >&2; exit 2; }
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
v1=$B2R_HOME/semgraph-stage2-n3-v1
work=${N3V2_WORK:-$B2R_HOME/semgraph-stage2-n3v2-teacher2}
# Earlier studies stay read-only. Their teacher answers use the old prompt and cannot be reused.
target=$(realpath -m "$work")
for previous in "$v1" "$B2R_HOME/semgraph-stage2-n3v2" "$B2R_HOME/semgraph-stage2-n3v2-select25"; do
    previous=$(realpath -m "$previous")
    if [[ $target == "$previous" || $target == "$previous/"* ]]; then
        echo "This study needs its own output directory. $previous is read-only." >&2
        exit 2
    fi
done
[[ ${TEACHER_FORMAT:-binary} =~ ^(binary|reason|abstain)$ ]] || { echo 'TEACHER_FORMAT must be binary, reason or abstain.' >&2; exit 2; }
[[ $work == /* ]] || { echo "Use an absolute path for N3V2_WORK." >&2; exit 2; }
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
[[ -f $src/.n2-ready ]] || { echo "Missing Raw N2 ready marker under $src" >&2; exit 1; }
branch=$(git -C "$checkout" rev-parse --abbrev-ref HEAD)
[[ $branch == stage2-n3v2-select25 ]] || { echo "Check out branch stage2-n3v2-select25 (found $branch)." >&2; exit 1; }
if [[ -n $(git -C "$checkout" status --porcelain -- semgraph docker docs) && ${N3V2_ALLOW_DIRTY:-0} != 1 ]]; then
    echo 'The checkout has uncommitted changes. Commit or stash them, or set N3V2_ALLOW_DIRTY=1.' >&2; exit 1
fi
export N3V2_REVISION=$(git -C "$checkout" rev-parse HEAD)
cd "$src"
exec 9>>.pilot.lock
flock -n 9 || { echo 'Another Stage 2 run holds the lock, nothing started.' >&2; exit 1; }
sha256sum --quiet -c - <<'BASE' || { echo "Wrong base source, stopped" >&2; exit 1; }
366d30fed872ec2d385da896f3f59cd9cd588e3d26df96d2192db164b9c514dc  semgraph/stage2/__init__.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  semgraph/__init__.py
cfbc89b5845693c0bfac16bf22568ea591fc25629b7f59b790177b69d3c2aecb  mandohgt/b2r_folds.py
43569ab3c59344c2a80be1f30b07d283a2b817c5eae46c0eece4b0899c95b25a  docker/b2r-autodl.sh
ff5cf60eccd6b94fc179d0f1767261fb8d924801335f673faaf3462cecbd59cf  docker/stage2-autodl.sh
BASE
mkdir -p "$work"
scratch=$(mktemp -d "$work/stage.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
stage=$scratch/build
mkdir -p "$stage/docker"
cp -R "$src/semgraph" "$stage/"
cp "$src/docker/b2r-autodl.sh" "$src/docker/stage2-autodl.sh" "$stage/docker/"
ln -s "$src/mandohgt" "$stage/mandohgt"
ln -s "$src/hcg" "$stage/hcg"
# This branch's Stage 2 modules (tracked files only) over the frozen base.
while IFS= read -r file; do
    mkdir -p "$stage/$(dirname "$file")"
    install -m 644 "$checkout/$file" "$stage/$file"
done < <(git -C "$checkout" ls-files -- 'semgraph/stage2/*.py' 'semgraph/stage2/*.json' 'semgraph/stage2/**/*.py')
find "$stage/semgraph" -type f -name '*.pyc' -delete
# Every module shared with Step D must equal its pinned v1 bytes.
while read -r file sha; do
    echo "$sha  $stage/semgraph/stage2/$file" | sha256sum --status -c - ||
        { echo "semgraph/stage2/$file differs from the pinned Step D module." >&2; exit 1; }
done < <(sed -n '/^manifest() {/,/^FILES/p' "$checkout/docker/stage2_n3.sh" | grep -E '^[A-Za-z_/0-9.]+ [0-9a-f]{64}$')
cd "$stage"
if [[ -z ${TEACHER_GGUF:-} ]]; then
    [[ -f $v1/models.lock.json ]] || { echo "Run bash docker/stage2_n3.sh env first (writes $v1/models.lock.json)." >&2; exit 1; }
    install -m 644 "$v1/models.lock.json" semgraph/stage2/models.lock.json
fi
export PYTHONDONTWRITEBYTECODE=1
export HF_HOME=${HF_HOME:-$B2R_HOME/huggingface} HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
unset STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export STAGE2_ENGINE=joint-packed STAGE2_N3=1
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
[[ -x $autodl_train/bin/python && -d $contract ]] || { echo 'Missing training env or contract stores.' >&2; exit 1; }
teacher_cxx=
teacher_gpu() (
    if [[ -n $teacher_cxx ]]; then export LD_PRELOAD="$teacher_cxx${LD_PRELOAD:+:$LD_PRELOAD}"; fi
    gpu "$@"
)
teacher_runtime() {
    # As Step D: import llama.cpp after torch and sklearn in a fresh interpreter; retry with the
    # libstdc++ that a llama-first import loads when the default order fails.
    local probe='from sklearn.model_selection import KFold
import torch
import llama_cpp as lc
if not lc.llama_supports_gpu_offload():
    raise SystemExit("N3 v2 needs llama-cpp-python with GPU offload (bash docker/stage2_n3.sh llm-install)")'
    local err=$scratch/teacher-import.log lib
    if teacher_gpu python -c "$probe" >"$err" 2>&1; then echo "N3V2_RUNTIME_OK default"; return 0; fi
    grep -Eq 'GLIBCXX_|CXXABI_|libstdc\+\+\.so\.6' "$err" || { cat "$err" >&2; return 1; }
    while IFS= read -r lib; do
        [[ $lib == /*/libstdc++.so.6* && -f $lib && $lib != *[[:space:]:]* ]] || continue
        teacher_cxx=$lib
        if teacher_gpu python -c "$probe" >/dev/null 2>&1; then echo "N3V2_RUNTIME_OK preload=$lib"; return 0; fi
    done < <(
        gpu python -c 'import llama_cpp
from pathlib import Path
for line in Path("/proc/self/maps").read_text().splitlines():
    fields = line.split(None, 5)
    if len(fields) == 6 and Path(fields[-1]).name.startswith("libstdc++.so.6"):
        print(fields[-1])
        break' 2>/dev/null || true
        printf '%s\n' /usr/lib/*-linux-gnu/libstdc++.so.6 /usr/lib64/libstdc++.so.6
    )
    teacher_cxx=
    cat "$err" >&2
    echo 'No compatible libstdc++ found for the teacher.' >&2
    return 1
}
run() {
    teacher_gpu python -u -m semgraph.stage2.n3v2.run "$1" --work-contract "$contract" --root "$work" \
        --device "${DEVICE:-auto}" --teacher-width "${TEACHER_WIDTH:-auto}"
}
echo "N3V2_READY mode=$mode revision=$N3V2_REVISION work=$work"
case "$mode" in
    probe|prepare|bench|round1|round2|train) teacher_runtime ;;
esac
case "$mode" in
    prepare|bench)
        # Fail before any teacher work if the graph stack cannot run on this GPU.
        teacher_gpu python -c 'from semgraph.stage2 import device
import sys
device.resolve(sys.argv[1], graph=True)' "${DEVICE:-auto}" ;;
esac
run "$mode"
