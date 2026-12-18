#!/usr/bin/env bash
# AutoDL launcher for the exploratory Stage 2 structure control (docs/stage2_control.md): C-nofile on a
# degree-preserving random rewiring of its graph. Reuses the verified Raw source, encodings, environment,
# the completed joint run and the completed follow-up. "check" (default) rewires on the CPU and starts no
# training.
set -euo pipefail
mode=${1:-check}
case "$mode" in
    prepare|check|auto|report) ;;
    *) echo 'Usage: bash stage2_control.sh [prepare|check|auto|report]' >&2; exit 2 ;;
esac
if [[ ${POLICY:-orig} != orig ]]; then echo 'This control is fixed to POLICY=orig.' >&2; exit 2; fi
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=stage2-control          # Raw fallback only; every module is verified by its SHA-256 below
work=$B2R_HOME/semgraph-stage2-control-v2
joint_root=$B2R_HOME/semgraph-stage2-joint-v1/auto
followup_root=$B2R_HOME/semgraph-stage2-followup-v1/auto
if [[ ! -f $src/.n2-ready ]]; then echo "No N2 ready marker under $src" >&2; exit 1; fi
if [[ ! -f $joint_root/latest.json ]]; then echo "No completed joint run under $joint_root" >&2; exit 1; fi
if ! grep -q '"view"' "$followup_root/latest.json" 2>/dev/null; then
    echo "No completed follow-up report under $followup_root" >&2; exit 1
fi
# Resolve the checkout before switching to the verified Raw working directory.
# A standalone launcher can still use the normal cache and HTTP sources.
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
modules=$checkout/../semgraph/stage2
cd "$src"
exec 9>>.pilot.lock
flock -n 9 || { echo 'Pilot, joint, follow-up or control lock busy, nothing started.' >&2; exit 1; }
sha256sum --status -c - <<'BASE' || { echo "Wrong base source, stopped" >&2; exit 1; }
830ca7c5a7f9a8f6f1546ddfc9ca201208cd4c70b28aa050a36b122e00b053fb  semgraph/stage2/train.py
a0a08abbbe37ffc1e9e89391b19eed61e3dd60cff1f45e6fe98b375529bb9ed1  semgraph/stage2/model.py
43569ab3c59344c2a80be1f30b07d283a2b817c5eae46c0eece4b0899c95b25a  docker/b2r-autodl.sh
ff5cf60eccd6b94fc179d0f1767261fb8d924801335f673faaf3462cecbd59cf  docker/stage2-autodl.sh
BASE
# Copy the small source tree only. No writes to the Raw source, the joint run or the stores.
mkdir -p "$work/src-cache"
fetch() {
    local file=$1 blob=$2 sha=$3 url temp dest
    dest=$work/src-cache/$sha
    if [[ -f $dest ]] && echo "$sha  $dest" | sha256sum --status -c -; then return 0; fi
    # A filtered Git checkout needs no API or Raw requests. Fail closed on bad content.
    if [[ -f $modules/$file ]]; then
        echo "$sha  $modules/$file" | sha256sum --status -c - || {
            echo "Checkout checksum mismatch: $file" >&2
            return 1
        }
        temp=$(mktemp "$work/src-cache/partial.XXXXXXXX")
        install -m 600 "$modules/$file" "$temp"
        mv "$temp" "$dest"
        echo "Verified $file from Git checkout"
        return 0
    fi
    local prior
    for prior in "$B2R_HOME/semgraph-stage2-followup-v1/src-cache/$sha" "$B2R_HOME/semgraph-stage2-joint-v1/src-cache/$sha"; do
        if [[ -f $prior ]] && echo "$sha  $prior" | sha256sum --status -c -; then
            install -m 600 "$prior" "$dest"
            echo "Reused $file from an earlier run's cache"
            return 0
        fi
    done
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
train.py c24db93bc936b1450b0d822c90cb949a7c50b934 f3b057addf220dd686d4584a70d6cf4037d4550b35170cad78c96b43f43277a3
model.py 24e1a67f6c6e3105c2b5b35cfa443c190eaf8c98 17cfedfbb32e65cd10fa8352c6ce7c0b27ccc6820ac2f3a134f5d000d0757829
local.py c5b80d45b9b655fd4eb7e02c3d88516e16d6016c 69bdf55ff5bc662ea3862317deca05f1af2da765a0fe2d3faa0f4541508d1e56
packed.py 2aca926ea3d61805d26dfb8781fe18c4535f66cd 57854ee63554d913b9b71cba23b95dbde942b539a29bb9627e144ae9838f150e
pilot_bench.py f6680acc747425ddf7eb24b05ee26e9e37d8c7c7 0337d0b4fca65ba212431f4e4847c9d13059a32219dd70fe81015796c9b694fb
pilot_auto.py 75836f588e704bcba1e80a8449092ed02669c3c5 8b9551cb9338c89930f5dbb6c158df68483ae31f36d8679b521082229308ec62
metrics.py 66b73a1e231096149ea3d6f1dfb6bb37a7bced12 bb91eeec1a9a61d5cff2e724b4a98420a9aa3e5eeb2a1efbe5fae1d42caacb3a
joint_auto.py f0f97867beea06a5ed2c0ec0ebbc196531592356 22c89660bb2ed5ebc3238bd4f5bfeb9206ca7a3046d4fc4e7dbdfb53f24258cd
followup_auto.py 67af041fd36967201df903b536684391d7e450e4 a925c0c5eb3c94a5ff01d03bb17f51004f1a7ea3c617e5c5d93ae06a6fcc9d68
rewire.py 73622939705eaec89fbfbf0055275a18ff05f2e0 8389f955c59aa8680782def4c83d65aa10368e3e09176be73b1fe61904d86709
control_auto.py f1e03ba3c07aacf942c3c22b20784257581a90bb b4dbab3ced16d8d14ccd2a0317b34a46c7f7659b053f6792eef1d37cc02c5cf3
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
echo "CONTROL_READY mode=$mode code=$branch"
if [[ $mode == prepare ]]; then exit 0; fi
opts=()
if [[ -n ${WORKERS:-} ]]; then opts+=(--workers "$WORKERS"); fi
gpu python -u -m semgraph.stage2.control_auto "$mode" --work-line "$line" --work-contract "$contract" \
    --joint-root "$joint_root" --followup-root "$followup_root" --root "$work/auto" --device "${DEVICE:-auto}" \
    "${opts[@]}"
if [[ $mode == auto && ${AUTO_OFF:-0} == 1 ]]; then
    if [[ -x /usr/bin/shutdown && -z $(nvidia-smi --query-compute-apps=pid --format=csv,noheader || echo unknown) ]]; then
        echo "AUTO_OFF after successful report"
        sync
        /usr/bin/shutdown
    else
        echo "AUTO_OFF_SKIPPED check other GPU processes and shut down manually."
    fi
fi
