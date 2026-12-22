#!/usr/bin/env bash
# Paired Teacher2 first-round replay. No model download, generation or acquisition modes.
set -euo pipefail
umask 077
mode=${1:-train}
[[ $# -le 1 && $mode =~ ^(check|train|report)$ ]] || {
    echo 'Usage: bash docker/stage2_n3v2_cached.sh [check|train|report]' >&2; exit 2; }
export DEVICE=${DEVICE:-auto} WORKERS=${WORKERS:-auto} N3_RETUNE=${N3_RETUNE:-0}
export CACHE1438_SEEDS=${CACHE1438_SEEDS:-1,2,3}
[[ $CACHE1438_SEEDS =~ ^1(,[1-9][0-9]*)*$ ]] || {
    echo 'Use CACHE1438_SEEDS as a comma list that starts with 1, for example 1,2,3.' >&2; exit 2; }
[[ $WORKERS =~ ^(auto|[1-9][0-9]*)$ && $N3_RETUNE =~ ^[01]$ ]] || {
    echo 'Use WORKERS=auto or a positive cap and N3_RETUNE=0 or 1.' >&2; exit 2; }
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
parent=$(dirname "$B2R_HOME")
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
work=$B2R_HOME/semgraph-stage2-n3v2-cache1438
backup=$parent/teacher2-round1-f07b00bb1f42e098.zip
input=${CACHE1438_SOURCE:-}
if [[ -z $input ]]; then
    if [[ -f $backup ]]; then input=$backup; else input=$B2R_HOME/semgraph-stage2-n3v2-teacher2; fi
fi
[[ -e $input ]] || { echo "Missing Teacher2 input $input. Set CACHE1438_SOURCE to the study or audit ZIP." >&2; exit 1; }
input=$(realpath -e "$input")
[[ ! -L $work && -f $src/.n2-ready && -x $B2R_HOME/train/bin/python && -d $contract ]] || {
    echo 'Check the original normalized stores, .n2-ready, training environment and cache1438 output path.' >&2; exit 1; }

# A standalone launcher needs both Python modules beside it.
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
driver=$here/../semgraph/stage2/n3v2_cached.py
if [[ -f $here/n3v2_cached.py ]]; then driver=$here/n3v2_cached.py; fi
[[ -f $driver ]] || { echo 'Missing n3v2_cached.py beside the launcher or in the branch.' >&2; exit 1; }
secondary=$(dirname "$driver")/locator_secondary.py
[[ -f $secondary ]] || { echo 'Missing locator_secondary.py beside n3v2_cached.py.' >&2; exit 1; }
checkout=
for candidate in "$here/.." "$parent/n3v2-select25" "$parent/n3v2-teacher2" "$parent/n3v2" "$PWD"; do
    if [[ -f $candidate/docker/stage2_n3.sh && -e $candidate/.git ]] &&
            echo "ee10e2fc30eb1b7b9a1e7c56ed47927058023f0a79de23712e03a0dc18cc3198  $candidate/semgraph/stage2/protocol_n3v2.json" |
                sha256sum --status -c - 2>/dev/null; then
        checkout=$(cd "$candidate" && pwd -P)
        break
    fi
done
[[ -n $checkout ]] || { echo 'Cannot find the Teacher2 checkout. Run from its root or the cache1438 branch.' >&2; exit 1; }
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
install -m 644 "$driver" "$secondary" semgraph/stage2/
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
unset STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export STAGE2_ENGINE=joint-packed STAGE2_N3=1
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
echo "CACHE1438_START mode=$mode device=$DEVICE workers=$WORKERS seeds=$CACHE1438_SEEDS source=$input work=$work"
gpu python -u -m semgraph.stage2.n3v2_cached "$mode" --work-contract "$contract" --root "$work" \
    --source "$input" --device "$DEVICE" --seeds "$CACHE1438_SEEDS"
