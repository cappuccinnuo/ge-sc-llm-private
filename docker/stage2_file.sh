#!/usr/bin/env bash
# Step C historical file-loss study. Keep all existing reports read-only.
# Invocation and assumptions are documented in docs/stage2_file.md.
set -euo pipefail
mode=${1:-check}
case "$mode" in
    prepare|check|auto|report) ;;
    *) echo 'Usage: bash stage2_file.sh [prepare|check|auto|report]' >&2; exit 2 ;;
esac
[[ $# -le 1 && ${POLICY:-orig} == orig && ${AUTO_OFF:-0} =~ ^[01]$ ]] || {
    echo "Expected one mode, POLICY=orig, AUTO_OFF=0 or 1." >&2; exit 2
}
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=stage2-file-loss
revision=9d477cfcf2600074b98127a5850a0744d7aa2950
work=$B2R_HOME/semgraph-stage2-file-v1
previous=$B2R_HOME/semgraph-stage2-confirm-v1
reference=$previous/auto/reports/fa237eb2e50f7439
[[ -f $src/.n2-ready ]] || { echo "Missing Raw N2 ready marker under $src" >&2; exit 1; }
[[ -f $reference/validation.json ]] || {
    echo "Missing Step B report at $reference. Restore the complete data disk." >&2; exit 1
}
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
modules=$checkout/../semgraph/stage2
cd "$src"
exec 9>>.pilot.lock
flock -n 9 || { echo 'Another Stage 2 run holds the lock, nothing started.' >&2; exit 1; }
sha256sum --quiet -c - <<'BASE' || { echo "Wrong base source, stopped" >&2; exit 1; }
830ca7c5a7f9a8f6f1546ddfc9ca201208cd4c70b28aa050a36b122e00b053fb  semgraph/stage2/train.py
a0a08abbbe37ffc1e9e89391b19eed61e3dd60cff1f45e6fe98b375529bb9ed1  semgraph/stage2/model.py
366d30fed872ec2d385da896f3f59cd9cd588e3d26df96d2192db164b9c514dc  semgraph/stage2/__init__.py
31c194d2de3a14ca5fc672623918d464b04c880656cd574452321aa813e8c24b  semgraph/stage2/device.py
39b0e7b27f88df2d058c7db81e21a263ca88c0ff5fcc8c20b81e0a521fe395cc  semgraph/stage2/edges.py
a170572b2f5580014531340a1a394156155113582feaec0e1ea1d0577e48dc66  semgraph/stage2/features.py
c9d708d09988ab5220bb21ea2ae52780fabd10eb50401e95962677854e178b62  semgraph/stage2/models.py
c0b34e66bf8b6c3d33f158150b055835a386d5562d379679cc79df4ab96fdd88  semgraph/stage2/n1.py
843b5af414a45e63ad076125589e118806ac14e3a6580cad20a26cfae4bbdf2a  semgraph/stage2/n2.py
b498bfc6174ace7518434ed8a48797db03fe3af6eefbe18d24bcd653d82d9bab  semgraph/stage2/normalize.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  semgraph/__init__.py
cfbc89b5845693c0bfac16bf22568ea591fc25629b7f59b790177b69d3c2aecb  mandohgt/b2r_folds.py
43569ab3c59344c2a80be1f30b07d283a2b817c5eae46c0eece4b0899c95b25a  docker/b2r-autodl.sh
ff5cf60eccd6b94fc179d0f1767261fb8d924801335f673faaf3462cecbd59cf  docker/stage2-autodl.sh
BASE
mkdir -p "$work/src-cache"
scratch=$(mktemp -d "$work/fetch.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
# The filtered Git fallback avoids the large dataset. Only verified files enter the build.
checkout_code() (
    if [[ $1 == turbo ]]; then
        set +u
        source /etc/network_turbo >/dev/null || exit 1
        set -u
    else
        unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
    fi
    export GIT_TERMINAL_PROMPT=0
    timeout 75 git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none --no-checkout \
        --single-branch -b "$branch" "https://github.com/$repo.git" "$scratch/$1" || exit 1
    timeout 90 git -C "$scratch/$1" -c http.version=HTTP/1.1 checkout HEAD -- semgraph/stage2 || exit 1
)
matches() {
    [[ -f $1 ]] && echo "$2  $1" | sha256sum --status -c -
}
fetch() {
    local file=$1 blob=$2 sha=$3 url temp dest net
    dest=$work/src-cache/$sha
    if matches "$dest" "$sha"; then return 0; fi
    temp=$scratch/partial
    if matches "$previous/src-cache/$sha" "$sha"; then
        install -m 600 "$previous/src-cache/$sha" "$temp"
    elif [[ -f $modules/$file ]]; then
        install -m 600 "$modules/$file" "$temp"
    else
        for url in "https://api.github.com/repos/$repo/git/blobs/$blob" \
                   "https://raw.githubusercontent.com/$repo/$revision/semgraph/stage2/$file" \
                   "https://api.github.com/repos/$repo/contents/semgraph/stage2/$file?ref=$revision"; do
            if curl -q -fsSL --connect-timeout 5 --max-time 18 --retry 1 \
                    -H 'Accept: application/vnd.github.raw+json' "$url" -o "$temp" &&
                    matches "$temp" "$sha"; then
                break
            fi
            rm -f -- "$temp"
        done
        if [[ ! -f $temp && -z ${tried_git:-} ]]; then
            tried_git=1
            for net in normal turbo; do
                if [[ $net == turbo && ! -r /etc/network_turbo ]]; then continue; fi
                if checkout_code "$net"; then
                    modules=$scratch/$net/semgraph/stage2
                    install -m 600 "$modules/$file" "$temp"
                    break
                fi
            done
        fi
    fi
    matches "$temp" "$sha" || { echo "Could not verify $file. Rerun to resume." >&2; exit 1; }
    mv -- "$temp" "$dest"
    echo "Verified $file"
}
manifest() {
    cat <<'FILES'
train.py 93760a03784228fc82f1be7695a188bf0cabfe30 97dbba83639248234f2da4ca80ad1dfdfc9b9edd1bb24eb724ff8381570227c7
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
file_auto.py b267aa52d774e7080a4a71e768f447016d320893 0f58241fc63eecb75400f3467a5f9d321735f9df95596861ca7830cdc0504a04
file_metrics.py b36d84ed9d908b9ae91359f5cf439bf80fe3d001 4d40bb8e1fbe6050a3b7f3737d5f556d91876cfa2b8cf9c91b2ae4964464bbb8
protocol_file.json ce516fa0b24f2b57ccbbfab1b01fef84e0181efc 9e1e1f72c2a39388f194ae3e10626ffe6951c0e1554d26e30fe025c15524f750
FILES
}
stage=$scratch/build
mkdir -p "$stage/docker"
cp -R "$src/semgraph" "$stage/"
cp "$src/docker/b2r-autodl.sh" "$src/docker/stage2-autodl.sh" "$stage/docker/"
ln -s "$src/mandohgt" "$stage/mandohgt"
ln -s "$src/hcg" "$stage/hcg"
find "$stage/semgraph" -type f -name '*.pyc' -delete
while read -r file blob sha; do
    fetch "$file" "$blob" "$sha"
    install -m 644 "$work/src-cache/$sha" "$stage/semgraph/stage2/$file"
    matches "$stage/semgraph/stage2/$file" "$sha"
done < <(manifest)
cd "$stage"
unset STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256
export STAGE2_ENGINE=joint-packed
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
line=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
[[ -x $autodl_train/bin/python && -d $line && -d $contract ]] || { echo 'Missing training env or stores.' >&2; exit 1; }
echo "FILE_READY mode=$mode code=$revision"
if [[ $mode == prepare ]]; then exit 0; fi
opts=()
if [[ -n ${WORKERS:-} ]]; then opts+=(--workers "$WORKERS"); fi
gpu python -u -m semgraph.stage2.file_auto "$mode" --work-line "$line" --work-contract "$contract" \
    --reference "$reference" --root "$work/auto" --device "${DEVICE:-auto}" "${opts[@]}"
if [[ $mode == auto && ${AUTO_OFF:-0} == 1 ]]; then
    # Recheck the report on disk. A failed check or an unavailable GPU process list leaves the host up.
    gpu python -u -m semgraph.stage2.file_auto verify --root "$work/auto"
    if [[ -x /usr/bin/shutdown ]] && processes=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader) && [[ -z $processes ]]; then
        echo "AUTO_OFF after successful report"
        sync
        /usr/bin/shutdown
    else
        echo "AUTO_OFF_SKIPPED check other GPU processes and shut down manually."
    fi
fi
