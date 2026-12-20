#!/usr/bin/env bash
# Stage 2 original-identifier ablation. See docs/stage2_n2_original.md.
# Uses the existing environment, B2R graphs, extraction and normalized N2.
set -euo pipefail
mode=${1:-check}
case "$mode" in
    check|encode|auto|all|report) ;;
    *) echo 'Usage: bash stage2_n2_original.sh [check|encode|auto|all|report]' >&2; exit 2 ;;
esac
[[ $# -le 1 && ${POLICY:-orig} == orig && ${WORKERS:-1} =~ ^[1-9][0-9]*$ ]] || {
    echo 'Expected one mode, POLICY=orig and a positive WORKERS.' >&2; exit 2
}
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=stage2-n2-original
revision=${N2_ORIGINAL_REVISION:-$branch}
[[ $revision == "$branch" || $revision =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid N2_ORIGINAL_REVISION' >&2; exit 2; }
work=$B2R_HOME/semgraph-stage2-n2-original-v1
previous=$B2R_HOME/semgraph-stage2-file-v1
[[ -f $src/.n2-ready ]] || { echo "Missing Raw N2 ready marker under $src" >&2; exit 1; }
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
modules=$checkout/../semgraph/stage2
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
mkdir -p "$work/src-cache"
scratch=$(mktemp -d "$work/fetch.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
matches() {
    [[ -f $1 ]] && echo "$2  $1" | sha256sum --status -c -
}
# A standalone copy can reuse local caches and fetch just the missing modules.
fetch() {
    local file=$1 sha=$2 dest temp url
    dest=$work/src-cache/$sha
    if matches "$dest" "$sha"; then return 0; fi
    temp=$scratch/partial
    if matches "$B2R_HOME/semgraph-stage2-n3-v1/src-cache/$sha" "$sha"; then
        install -m 600 "$B2R_HOME/semgraph-stage2-n3-v1/src-cache/$sha" "$temp"
    elif matches "$previous/src-cache/$sha" "$sha"; then
        install -m 600 "$previous/src-cache/$sha" "$temp"
    elif matches "$modules/$file" "$sha"; then
        install -m 600 "$modules/$file" "$temp"
    elif matches "$src/semgraph/stage2/$file" "$sha"; then
        install -m 600 "$src/semgraph/stage2/$file" "$temp"
    else
        echo "N2_ORIGINAL_FETCH $file"
        for url in "https://raw.githubusercontent.com/$repo/$revision/semgraph/stage2/$file" \
                   "https://api.github.com/repos/$repo/contents/semgraph/stage2/$file?ref=$revision"; do
            if curl -q -fsSL --connect-timeout 8 --max-time 45 --retry 2 \
                    -H 'Accept: application/vnd.github.raw+json' "$url" -o "$temp" &&
                    matches "$temp" "$sha"; then
                break
            fi
            rm -f -- "$temp"
        done
    fi
    matches "$temp" "$sha" || {
        echo "Could not verify semgraph/stage2/$file. Pull branch $branch of $repo and rerun." >&2; exit 1; }
    mv -- "$temp" "$dest"
}
manifest() {
    cat <<'FILES'
__init__.py 366d30fed872ec2d385da896f3f59cd9cd588e3d26df96d2192db164b9c514dc
__main__.py b602b9b18c7023b32803af193b3a288ba45c29f98257731320726cbcc43fb966
confirm_auto.py cdffcc5faac60b355cc5e9717907acfcc3f978653bf8b93f8f8a5b1b14b746da
confirm_checks.py bae224e8004f4c0778e06abe20b6f81191ac4f312ddc5a3e2115384cf371cea6
confirm_metrics.py 284414389f36341985619b84f44b5c06a9019a9aa9fcc80956d0af30701f4e99
control_auto.py b4dbab3ced16d8d14ccd2a0317b34a46c7f7659b053f6792eef1d37cc02c5cf3
data.py d327f6e88d9fa8406f1ad99246f5a30d6419d54bca259cc3082ac4a983a4a0eb
device.py 31c194d2de3a14ca5fc672623918d464b04c880656cd574452321aa813e8c24b
edges.py 39b0e7b27f88df2d058c7db81e21a263ca88c0ff5fcc8c20b81e0a521fe395cc
extract.py 63cda7e85bb52cb47d630603e2e9563f1ee0ba33431fef17436399031122e6e7
features.py a170572b2f5580014531340a1a394156155113582feaec0e1ea1d0577e48dc66
file_auto.py 0f58241fc63eecb75400f3467a5f9d321735f9df95596861ca7830cdc0504a04
file_metrics.py 93179c34059ff0f3eb80ed2ce3b57d64354cd8c72255ad70a764aa8c88705f37
followup_auto.py a925c0c5eb3c94a5ff01d03bb17f51004f1a7ea3c617e5c5d93ae06a6fcc9d68
joint_auto.py 22c89660bb2ed5ebc3238bd4f5bfeb9206ca7a3046d4fc4e7dbdfb53f24258cd
local.py 69bdf55ff5bc662ea3862317deca05f1af2da765a0fe2d3faa0f4541508d1e56
losses.py ecfaeb76f6087d256ee9b6b44588ee92f5d6fd5eb05c9fdbf849459ba480874f
metrics.py bb91eeec1a9a61d5cff2e724b4a98420a9aa3e5eeb2a1efbe5fae1d42caacb3a
model.py 1d1b10439763ccff539c2ddc5ecb94c3a030356edb10273af27ccf92487334e3
models.py c9d708d09988ab5220bb21ea2ae52780fabd10eb50401e95962677854e178b62
n1.py c0b34e66bf8b6c3d33f158150b055835a386d5562d379679cc79df4ab96fdd88
n2.py 843b5af414a45e63ad076125589e118806ac14e3a6580cad20a26cfae4bbdf2a
n2_original.py 09e970464c163c27988e183d86f19721ece03e78ab5aa32734734d35637e2629
n2_original_auto.py 4bfdab8be28b974d9b9274120be626f63471709c049f8d57e308a9f4c2031e0a
n2_original_metrics.py 657af305c8f6aa3820ac2206ed7efadec495acc919291033a3de748aabbf3d42
n3_auto.py e96ad637ab12cc03c44cc7b4f600adb29f13242c4be4242b8abf5a37a82ebefb
n3_metrics.py 0dc0130de4f79ac14532888a153f7d0c51e2eac70bf0cdf17a771b1dd664f561
normalize.py b498bfc6174ace7518434ed8a48797db03fe3af6eefbe18d24bcd653d82d9bab
packed.py b9add1936b818780c7ce76a4c3b20f3b63a5126c23506b67be679744b904352d
pilot_auto.py 734a5adc6f6bf59bbf5eda01bd9c545ce08285e5193c1ddff3a0cb42512a649d
pilot_bench.py 0337d0b4fca65ba212431f4e4847c9d13059a32219dd70fe81015796c9b694fb
protocol_file.json 9e1e1f72c2a39388f194ae3e10626ffe6951c0e1554d26e30fe025c15524f750
protocol_n2_original.json 82edef78c2e4b2f2ac56e4ed4126580bcc58b50807f47b6e5a7cfe103e5e766e
protocol_n3.json fdf2fb65ec222dd1ff7daeda361f05bfc39b1e1473e601624a5f594561877b31
protocol_stepB.json e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415
rewire.py 8389f955c59aa8680782def4c83d65aa10368e3e09176be73b1fe61904d86709
split_auto.py d998469b86060e48dd77d465633cdb11fafd8fc2b032908373752de4af47b909
split_checks.py b86cedf222e607ed2279fa2fb596a13cdd59bbefd24668d7fbcf5e51dde82bb1
split_metrics.py 19686a99b06ffcd6283863c30a2618b761999bd8f2c019f95785310a58beb3f9
teacher/__init__.py c8b62a6a7338bbd29d4afaf972daa7c2739704f066dd5e0cd4728e4a044f44c1
teacher/arms.py 8036eca73ed0a8178ad42c8ee6bce058ec1357c45fcd58d6356b27a1b58dc1ac
teacher/audit.py 10878a4a7eaf6e5fb398e9803c43c44c7979d17b221c02a8e23cd17a00301c83
teacher/candidates.py 89c1d28f120ccb7c5509416aacfceeed3c5498df949c2d707e94aab52848652f
teacher/cli.py 47d2579d51694f9ff872657e6040828fe1f176c5fe92bbe0e6aab565432b725a
teacher/ctx.py e18aed2f6572634092f21cd6b727c84bd1923aad1a7bd488e11fbc5d7e528aa5
teacher/llm.py 1343105d2b501fde8b38d4cf0dde4d02fc3b6924e5c9267052a0ba234f331624
teacher/n3data.py b01d2a246ddc3b04feb3a957fe1bf49a62f151926ee16747ab5d05583f8d37e1
teacher/rules.py 9c7ef4df0bf2faa13268877d163dde92deed047ac9fc143ff794a0ea8c920365
teacher/schema.py 8f323ce5300129ff2e258e3e8880e608ccbfd96a06e6ac0eb0d2eebfc355b8cc
teacher/targets.py d0acfdf5e035ccee2e77936acc3885e1dbfb46757386eccb9eb5dfac95264584
train.py 9b4da0904bd28e3379a84ecf419f4486fb121d6ff1a622a9f6171253a9cf41bb
FILES
}
stage=$scratch/build
mkdir -p "$stage/docker"
cp -R "$src/semgraph" "$stage/"
cp "$src/docker/b2r-autodl.sh" "$src/docker/stage2-autodl.sh" "$stage/docker/"
ln -s "$src/mandohgt" "$stage/mandohgt"
ln -s "$src/hcg" "$stage/hcg"
find "$stage/semgraph" -type f -name '*.pyc' -delete
while read -r file sha; do
    fetch "$file" "$sha"
    mkdir -p "$(dirname "$stage/semgraph/stage2/$file")"
    install -m 644 "$work/src-cache/$sha" "$stage/semgraph/stage2/$file"
    matches "$stage/semgraph/stage2/$file" "$sha"
done < <(manifest)
cd "$stage"
unset STAGE2_N3 STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export STAGE2_ENGINE=joint-packed
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
line=${STAGE2_WORK_LINE:-$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line}
contract=${STAGE2_WORK_CONTRACT:-$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090}
[[ -x $autodl_train/bin/python && -d $line && -d $contract ]] || { echo 'Missing training env or stores.' >&2; exit 1; }
echo "N2_ORIGINAL_READY mode=$mode source=$revision output=$work"
run_phase() {
    gpu python -u -m semgraph.stage2.n2_original_auto "$1" --line "$line" --contract "$contract" \
        --root "$work" --device "${DEVICE:-auto}" --workers "${WORKERS:-1}"
}
# The encoder disables gradients in its process. Release it before starting the fits.
if [[ $mode == all ]]; then
    run_phase encode
    run_phase auto
else
    run_phase "$mode"
fi
