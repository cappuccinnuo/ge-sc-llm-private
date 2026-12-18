#!/usr/bin/env bash
# GitHub bootstrap for the verified Raw checkout. No positional argument or
# "tune" only selects settings. "auto" tunes and runs/resumes the full pilot.
# "prepare" needs no GPU. "first" and "bench" retain manual diagnostics.
set -euo pipefail
mode=${1:-tune}
case "$mode" in
    prepare|bench|first|tune|auto|pilot) ;;
    *) echo 'Usage: bash stage2_speed.sh [prepare|bench|first|tune|auto|pilot]' >&2; exit 2 ;;
esac
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=stage2-pilot-speed
work=$B2R_HOME/semgraph-stage2-packed-v1
if [[ ! -f $src/.n2-ready ]]; then echo "No N2 ready marker under $src" >&2; exit 1; fi
cd "$src"
exec 9>>.pilot.lock
flock -n 9 || { echo 'Pilot lock busy, nothing started.' >&2; exit 1; }
sha256sum --status -c - <<'BASE' || { echo "Wrong base source, stopped" >&2; exit 1; }
830ca7c5a7f9a8f6f1546ddfc9ca201208cd4c70b28aa050a36b122e00b053fb  semgraph/stage2/train.py
a0a08abbbe37ffc1e9e89391b19eed61e3dd60cff1f45e6fe98b375529bb9ed1  semgraph/stage2/model.py
43569ab3c59344c2a80be1f30b07d283a2b817c5eae46c0eece4b0899c95b25a  docker/b2r-autodl.sh
ff5cf60eccd6b94fc179d0f1767261fb8d924801335f673faaf3462cecbd59cf  docker/stage2-autodl.sh
BASE
# Copy the small source tree only. Reuse the exact split data, feature stores
# and Python environment. No writes to Raw source or previous result folders.
mkdir -p "$work/src-cache"
fetch() {
    local file=$1 blob=$2 sha=$3 url temp dest
    dest=$work/src-cache/$sha
    if [[ -f $dest ]] && echo "$sha  $dest" | sha256sum --status -c -; then return 0; fi
    temp=$(mktemp "$work/src-cache/partial.XXXXXXXX")
    for url in "https://api.github.com/repos/$repo/git/blobs/$blob" \
               "https://raw.githubusercontent.com/$repo/$branch/semgraph/stage2/$file" \
               "https://api.github.com/repos/$repo/contents/semgraph/stage2/$file?ref=$branch"; do
        if curl -q -fsSL --connect-timeout 5 --max-time 18 --retry 1 \
            -H 'Accept: application/vnd.github.raw+json' "$url" -o "$temp" &&
            echo "$sha  $temp" | sha256sum --status -c -; then
            mv "$temp" "$dest"
            echo "Verified $file"
            return 0
        fi
    done
    rm -f "$temp"
    echo "Could not verify $file, rerun to resume." >&2
    return 1
}
manifest() {
    cat <<'FILES'
train.py 64523ea1bbb44701f2e998eab186708c90a8e9d6 230a783fb2e5b172831e6269c5d2e948bb6e995731e5a4b4b3333db2d3e21caa
model.py 107cc2bcbdf0d14f48e5fddfc07bbae30109c5eb c4c2f785929e3874fa7ab35d9142e6391a2c71fada2b8f52bef107b62ee6995b
packed.py 81bcdf622bb704af6be226f4179ffd1aae245ce1 c29b9fcd87be37459c0b7affce541272291cb241207134cff24cc14665b98ce2
pilot_bench.py f6680acc747425ddf7eb24b05ee26e9e37d8c7c7 0337d0b4fca65ba212431f4e4847c9d13059a32219dd70fe81015796c9b694fb
pilot_auto.py 3e13c285d665a4eb36f364b1104e57168f934ebf 68bd82f561f0d440d744ca00e9b69043049a3b8fb4c6887bde62a4082991241b
metrics.py fd0b950244a90f13455aea38076a8a04641b2c23 8e6984101aab41c2bd8832605df5005ac15ff0fd5c8e61a6972a9123fc4f74ed
FILES
}
while read -r file blob sha; do
    fetch "$file" "$blob" "$sha"
done < <(manifest)
stage=$(mktemp -d "$work/build.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
cp -R "$src/semgraph" "$stage/"
mkdir "$stage/docker"
cp "$src/docker/b2r-autodl.sh" "$src/docker/stage2-autodl.sh" "$stage/docker/"
ln -s "$src/mandohgt" "$stage/mandohgt"
ln -s "$src/hcg" "$stage/hcg"
find "$stage/semgraph" -type f -name '*.pyc' -delete
while read -r file blob sha; do
    install -m 644 "$work/src-cache/$sha" "$stage/semgraph/stage2/$file"
done < <(manifest)
cd "$stage"
unset STAGE2_TRAIN_PREFIX
export STAGE2_ENGINE=packed
source docker/b2r-autodl.sh
line=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
[[ -x $autodl_train/bin/python && -d $line && -d $contract ]] || { echo 'Missing training env or stores.' >&2; exit 1; }
echo "PACKED_READY mode=$mode"
case "$mode" in
    prepare) exit 0 ;;
    auto|pilot|tune)
        [[ $mode != pilot ]] || mode=auto
        opts=()
        if [[ ${RETUNE:-0} == 1 ]]; then opts+=(--retune); fi
        gpu python -u -m semgraph.stage2.pilot_auto "$mode" --work-line "$line" \
            --device "${DEVICE:-auto}" --root "$work/auto" "${opts[@]}"
        if [[ $mode == auto && ${AUTO_OFF:-0} == 1 ]]; then
            sync
            /usr/bin/shutdown
        fi ;;
    bench)
        gpu python -u -m semgraph.stage2.pilot_bench --work-line "$line" --device "${DEVICE:-auto}" \
            --batches 16 64 2>&1 | tee "$work/bench.log" ;;
    first)
        batch=${BATCH:-0}
        [[ $batch =~ ^(0|[1-9][0-9]*)$ ]] || { echo "Bad BATCH=$batch" >&2; exit 2; }
        gpu python -u -m semgraph.stage2 train --work-line "$line" --work-contract "$contract" \
            --out "$work/results-b$batch/pilot" --device "${DEVICE:-auto}" --batch-files "$batch" \
            --arms P0 --categories denial_of_service --folds 0 --inner-threshold ;;
esac
