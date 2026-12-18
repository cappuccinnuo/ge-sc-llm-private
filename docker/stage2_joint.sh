#!/usr/bin/env bash
# AutoDL launcher for the two-category joint follow-up. Uses the verified Raw
# source, encodings and environment. The default "check" mode starts no training.
set -euo pipefail
mode=${1:-check}
case "$mode" in
    prepare|check|tune|auto|report) ;;
    *) echo 'Usage: bash stage2_joint.sh [prepare|check|tune|auto|report]' >&2; exit 2 ;;
esac
if [[ ${POLICY:-orig} != orig ]]; then echo 'This follow-up is fixed to POLICY=orig.' >&2; exit 2; fi
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=8262569ea341a7037b8a4d8a1dfaaff452de0fc2
work=$B2R_HOME/semgraph-stage2-joint-v1
if [[ ! -f $src/.n2-ready ]]; then echo "No N2 ready marker under $src" >&2; exit 1; fi
cd "$src"
exec 9>>.pilot.lock
flock -n 9 || { echo 'Pilot or joint lock busy, nothing started.' >&2; exit 1; }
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
train.py cfca6bc720d9bb7e945b725c9913cdf647b568a9 425a3922761bf73b1c763e1d328b0cecdb2a4a050dca928007b1c414f838ec5b
model.py 24e1a67f6c6e3105c2b5b35cfa443c190eaf8c98 17cfedfbb32e65cd10fa8352c6ce7c0b27ccc6820ac2f3a134f5d000d0757829
local.py e4b8aac073d5b6e7245af8d71d627e03be3c7882 f7615ec18209a6c2c8609b008fcc184c3fd7f9a1a8da8f66018b28175ebadded
packed.py 2aca926ea3d61805d26dfb8781fe18c4535f66cd 57854ee63554d913b9b71cba23b95dbde942b539a29bb9627e144ae9838f150e
pilot_bench.py f6680acc747425ddf7eb24b05ee26e9e37d8c7c7 0337d0b4fca65ba212431f4e4847c9d13059a32219dd70fe81015796c9b694fb
pilot_auto.py 75836f588e704bcba1e80a8449092ed02669c3c5 8b9551cb9338c89930f5dbb6c158df68483ae31f36d8679b521082229308ec62
metrics.py 3c8fb9674cca296b958e351dff6b45e8b0dee21f f0b830760148b2cdbfbfaf8d5b5276b163c9f6a857f043045fa3609c247eaae0
joint_auto.py f0f97867beea06a5ed2c0ec0ebbc196531592356 22c89660bb2ed5ebc3238bd4f5bfeb9206ca7a3046d4fc4e7dbdfb53f24258cd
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
export STAGE2_ENGINE=joint-packed
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
line=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
[[ -x $autodl_train/bin/python && -d $line && -d $contract ]] || { echo 'Missing training env or stores.' >&2; exit 1; }
echo "JOINT_READY mode=$mode code=$branch"
if [[ $mode == prepare ]]; then exit 0; fi
opts=()
if [[ ${RETUNE:-0} == 1 ]]; then opts+=(--retune); fi
gpu python -u -m semgraph.stage2.joint_auto "$mode" --work-line "$line" --work-contract "$contract" \
    --root "$work/auto" --device "${DEVICE:-auto}" "${opts[@]}"
if [[ $mode == auto && ${AUTO_OFF:-0} == 1 ]]; then
    if [[ -x /usr/bin/shutdown && -z $(nvidia-smi --query-compute-apps=pid --format=csv,noheader || echo unknown) ]]; then
        echo "AUTO_OFF after successful report"
        sync
        /usr/bin/shutdown
    else
        echo "AUTO_OFF_SKIPPED check other GPU processes and shut down manually."
    fi
fi
