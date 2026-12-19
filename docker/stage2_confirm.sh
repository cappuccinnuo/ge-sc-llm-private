#!/usr/bin/env bash
# AutoDL launcher for Step B, the frozen confirmatory study (docs/stage2_confirm.md, protocol_stepB.json):
# 150 folds on five untouched categories plus 40 development folds, reusing the verified Raw source, stores,
# the joint run and the structure control. "check" (default) is CPU only; "auto" runs Step B.
set -euo pipefail
mode=${1:-check}
case "$mode" in
    prepare|check|auto|report) ;;
    *) echo 'Usage: bash stage2_confirm.sh [prepare|check|auto|report]' >&2; exit 2 ;;
esac
if [[ ${POLICY:-orig} != orig ]]; then echo 'Step B is fixed to POLICY=orig.' >&2; exit 2; fi
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=stage2-confirm          # SHA-256 below pins each downloaded module.
work=$B2R_HOME/semgraph-stage2-confirm-v1
joint_root=$B2R_HOME/semgraph-stage2-joint-v1/auto
control_root=${CONTROL_ROOT:-$B2R_HOME/semgraph-stage2-control-v2/auto}
if [[ ! -f $src/.n2-ready ]]; then echo "No N2 ready marker under $src" >&2; exit 1; fi
if [[ ! -f $joint_root/latest.json ]]; then echo "No completed joint run under $joint_root" >&2; exit 1; fi
if ! grep -q '"view"' "$control_root/latest.json" 2>/dev/null; then
    echo "No completed structure-control report under $control_root (set CONTROL_ROOT)" >&2; exit 1
fi
# Resolve the checkout before switching to the verified Raw working directory.
# A standalone launcher can still use the normal cache and HTTP sources.
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
modules=$checkout/../semgraph/stage2
cd "$src"
exec 9>>.pilot.lock
flock -n 9 || { echo 'Another Stage 2 run holds the lock, nothing started.' >&2; exit 1; }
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
    for prior in "$B2R_HOME/semgraph-stage2-split-v1/src-cache/$sha" "$B2R_HOME/semgraph-stage2-control-v2/src-cache/$sha" "$B2R_HOME/semgraph-stage2-followup-v1/src-cache/$sha" "$B2R_HOME/semgraph-stage2-joint-v1/src-cache/$sha"; do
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
    if [[ -z ${tried_git:-} ]]; then
        tried_git=1
        local net
        for net in normal turbo; do
            if [[ $net == turbo && ! -r /etc/network_turbo ]]; then continue; fi
            if checkout_code "$net"; then
                modules=$scratch/$net/semgraph/stage2
                fetch "$file" "$blob" "$sha"
                return $?
            fi
        done
    fi
    echo "Could not verify $file, rerun to resume." >&2
    return 1
}
scratch=$(mktemp -d "$work/fetch.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
checkout_code() (
    if [[ $1 == turbo ]]; then
        set +u
        source /etc/network_turbo || exit 1
        set -u
    fi
    export GIT_TERMINAL_PROMPT=0
    timeout 75 git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none --no-checkout \
        --single-branch -b "$branch" "https://github.com/$repo.git" "$scratch/$1" || exit 1
    timeout 90 git -C "$scratch/$1" -c http.version=HTTP/1.1 checkout HEAD -- semgraph/stage2 || exit 1
)
manifest() {
    cat <<'FILES'
train.py 6d60912ac6e4fc5600b51784745bf894d7c12bd1 acc15dc5824b79f9e143f7a81d11b08ddafc09c7d3f0c495ba621f50f556eccb
model.py bc4d557d507a8a9a353a2f57bdc08376b2086d34 ac4da4cf8bfadd83f00a121924e30d850fd195b64cd0be4baa8e23d90f1817f3
data.py be8cadeaa6c5e8dc1700785b7f384fb0189992c4 d327f6e88d9fa8406f1ad99246f5a30d6419d54bca259cc3082ac4a983a4a0eb
losses.py fac790f3879bd1dae699a0b99af14f228af633fa ecfaeb76f6087d256ee9b6b44588ee92f5d6fd5eb05c9fdbf849459ba480874f
local.py c5b80d45b9b655fd4eb7e02c3d88516e16d6016c 69bdf55ff5bc662ea3862317deca05f1af2da765a0fe2d3faa0f4541508d1e56
packed.py 8e6aed48d30fd7823dc8264587fb383dc43509b1 b9add1936b818780c7ce76a4c3b20f3b63a5126c23506b67be679744b904352d
pilot_bench.py f6680acc747425ddf7eb24b05ee26e9e37d8c7c7 0337d0b4fca65ba212431f4e4847c9d13059a32219dd70fe81015796c9b694fb
pilot_auto.py 75836f588e704bcba1e80a8449092ed02669c3c5 8b9551cb9338c89930f5dbb6c158df68483ae31f36d8679b521082229308ec62
metrics.py 66b73a1e231096149ea3d6f1dfb6bb37a7bced12 bb91eeec1a9a61d5cff2e724b4a98420a9aa3e5eeb2a1efbe5fae1d42caacb3a
joint_auto.py f0f97867beea06a5ed2c0ec0ebbc196531592356 22c89660bb2ed5ebc3238bd4f5bfeb9206ca7a3046d4fc4e7dbdfb53f24258cd
followup_auto.py 67af041fd36967201df903b536684391d7e450e4 a925c0c5eb3c94a5ff01d03bb17f51004f1a7ea3c617e5c5d93ae06a6fcc9d68
rewire.py 73622939705eaec89fbfbf0055275a18ff05f2e0 8389f955c59aa8680782def4c83d65aa10368e3e09176be73b1fe61904d86709
control_auto.py f1e03ba3c07aacf942c3c22b20784257581a90bb b4dbab3ced16d8d14ccd2a0317b34a46c7f7659b053f6792eef1d37cc02c5cf3
split_metrics.py 3b7a7164da1399e22b998c1578bd46a805fd7a8b 19686a99b06ffcd6283863c30a2618b761999bd8f2c019f95785310a58beb3f9
split_checks.py 6a26abc9d61d6b1ebc1f47e9acd3c6579bf0fee0 b86cedf222e607ed2279fa2fb596a13cdd59bbefd24668d7fbcf5e51dde82bb1
split_auto.py e470a2dbe7511a7d3a554d8d66a6c59c6c3436db d998469b86060e48dd77d465633cdb11fafd8fc2b032908373752de4af47b909
confirm_metrics.py 3aca9ce0acf8f94d2c3e18112a8ceebe7918eba4 284414389f36341985619b84f44b5c06a9019a9aa9fcc80956d0af30701f4e99
confirm_checks.py df0285e84eb7dcb2e522cfa681eee93ca5b6e429 bae224e8004f4c0778e06abe20b6f81191ac4f312ddc5a3e2115384cf371cea6
confirm_auto.py fa36afc9ec75517b8433b9179b7357f9ee38c09c cdffcc5faac60b355cc5e9717907acfcc3f978653bf8b93f8f8a5b1b14b746da
protocol_stepB.json 181bada77f02bc8e2b1736595f17fd2f145b57b2 e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415
FILES
}
while read -r file blob sha; do
    fetch "$file" "$blob" "$sha"
done < <(manifest)
stage=$(mktemp -d "$work/build.XXXXXXXX")
trap 'rm -rf -- "$stage" "$scratch"' EXIT
cp -R "$src/semgraph" "$stage/"
mkdir "$stage/docker"
cp "$src/docker/b2r-autodl.sh" "$src/docker/stage2-autodl.sh" "$stage/docker/"
ln -s "$src/mandohgt" "$stage/mandohgt"
ln -s "$src/hcg" "$stage/hcg"
find "$stage/semgraph" -type f -name '*.pyc' -delete
while read -r file blob sha; do
    install -m 644 "$work/src-cache/$sha" "$stage/semgraph/stage2/$file"
    echo "$sha  $stage/semgraph/stage2/$file" | sha256sum --status -c -
done < <(manifest)
cd "$stage"
unset STAGE2_TRAIN_PREFIX
export STAGE2_ENGINE=joint-packed
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
line=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
[[ -x $autodl_train/bin/python && -d $line && -d $contract ]] || { echo 'Missing training env or stores.' >&2; exit 1; }
echo "CONFIRM_READY mode=$mode code=$branch"
if [[ $mode == prepare ]]; then exit 0; fi
opts=()
if [[ -n ${WORKERS:-} ]]; then opts+=(--workers "$WORKERS"); fi
gpu python -u -m semgraph.stage2.confirm_auto "$mode" --work-line "$line" --work-contract "$contract" \
    --joint-root "$joint_root" --control-root "$control_root" --root "$work/auto" --device "${DEVICE:-auto}" \
    "${opts[@]}"
if [[ $mode == auto && ${AUTO_OFF:-0} == 1 ]]; then
    # Exit zero alone is insufficient. Verify this run's completed report before power-off.
    "$autodl_train/bin/python" - "$work/auto" <<'PYVERIFY'
import hashlib, json, re, sys
from pathlib import Path
root = Path(sys.argv[1])
last = json.loads((root / "latest.json").read_text())
if not re.fullmatch("[0-9a-f]{16}", last.get("view", "")):
    raise SystemExit("AUTO_OFF_SKIPPED no completed report")
view = root / "reports" / last["view"]
raw = (view / "validation.json").read_bytes()
record = json.loads(raw)
if (hashlib.sha256(raw).hexdigest() != last["validation_sha256"] or len(record["inputs"]) != 230
        or sum("all_nodes" in v for v in record["inputs"].values()) != 190
        or any(hashlib.sha256((view / f).read_bytes()).hexdigest() != h for f, h in record["reports"].items())):
    raise SystemExit("AUTO_OFF_SKIPPED incomplete run")
PYVERIFY
    if [[ -x /usr/bin/shutdown && -z $(nvidia-smi --query-compute-apps=pid --format=csv,noheader || echo unknown) ]]; then
        echo "AUTO_OFF after successful report"
        sync
        /usr/bin/shutdown
    else
        echo "AUTO_OFF_SKIPPED check other GPU processes and shut down manually."
    fi
fi
