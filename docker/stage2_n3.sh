#!/usr/bin/env bash
# Step D: N3 training-only teacher study. Keep all earlier reports read-only.
# Steps, gates and assumptions are documented in docs/stage2_n3.md.
#   llm-install  build llama-cpp-python with CUDA for this GPU in the training venv (once)
#   env          check the LLM backend and pin the teacher GGUF (resolves only the teacher)
#   data         requests, rule records, counts (CPU)          pilot     timed pilot + audit sheets (GPU)
#   gates        score the filled audit sheets (G4, G5)          generate  all categories + targets (GPU)
#   prepare      data + backend + env + pilot, then stop for the blinded review
#   resume-prepare  reuse a finished data step after a backend or model-download failure
#   pilot-check  replay cached pilot only, check split, targets and blind reviews
#   pilot-train  pilot-check + 12 paired development fits, never launch the teacher
#   train        gates + generate + auto, including the training preflight
#   check        training preflight                              auto      280 jobs + report (GPU)
#   report       report on completed fits
# WORKERS=auto (default) benchmarks independent folds. A positive number caps the search.
set -euo pipefail
mode=${1:-check}
case "$mode" in
    prepare|resume-prepare|pilot-check|pilot-train|train|llm-install|env|data|pilot|gates|generate|check|auto|report) ;;
    *) echo 'Usage: bash stage2_n3.sh [prepare|resume-prepare|pilot-check|pilot-train|train|llm-install|env|data|pilot|gates|generate|check|auto|report]' >&2; exit 2 ;;
esac
[[ $# -le 1 && ${POLICY:-orig} == orig && ${AUTO_OFF:-0} =~ ^[01]$ && ${WORKERS:-auto} =~ ^(auto|[1-9][0-9]*)$ && ${N3_RETUNE:-0} =~ ^[01]$ ]] || {
    echo "Expected one mode, POLICY=orig, WORKERS=auto or a positive cap, N3_RETUNE and AUTO_OFF=0 or 1." >&2; exit 2
}
if [[ ( $mode == train || $mode == pilot-check || $mode == pilot-train ) && -n ${STAGE2_N3_OVERRIDE:-} ]]; then
    echo 'The standard train sequence requires an unmodified G4 decision. Unset STAGE2_N3_OVERRIDE.' >&2
    exit 2
fi
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
src=$B2R_HOME/semgraph-stage2-raw-bdfc5c8201fa
repo=cappuccinnuo/ge-sc-llm-private
branch=stage2-n3
revision=${N3_REVISION:-$branch}
[[ $revision == "$branch" || $revision =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid N3_REVISION' >&2; exit 2; }
work=$B2R_HOME/semgraph-stage2-n3-v1
previous=$B2R_HOME/semgraph-stage2-file-v1
reference_file=$previous/auto/reports/cd84443f6fcb5067
reference_confirm=$B2R_HOME/semgraph-stage2-confirm-v1/auto/reports/fa237eb2e50f7439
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
    local file=$1 sha=$2 dest temp url blob=
    local -a urls=()
    dest=$work/src-cache/$sha
    if matches "$dest" "$sha"; then return 0; fi
    temp=$scratch/partial
    if matches "$B2R_HOME/semgraph-stage2-n2-original-v1/src-cache/$sha" "$sha"; then
        install -m 600 "$B2R_HOME/semgraph-stage2-n2-original-v1/src-cache/$sha" "$temp"
    elif matches "$previous/src-cache/$sha" "$sha"; then
        install -m 600 "$previous/src-cache/$sha" "$temp"
    elif matches "$modules/$file" "$sha"; then
        install -m 600 "$modules/$file" "$temp"
    elif matches "$src/semgraph/stage2/$file" "$sha"; then
        install -m 600 "$src/semgraph/stage2/$file" "$temp"
    else
        echo "N3_FETCH $file"
        # AutoDL can have a route to the blob API while raw and contents time out.
        case "$file" in
            models.py) blob=51e355d1bc8ac623ab8d6bf89fb7e36fec61811e ;;
            n3_pilot_train.py) blob=c0352e07f682cd38e86ca69fa28c3558c3745625 ;;
            n3_pilot_metrics.py) blob=a51296167340a97e40f2e1a210120260377eed0b ;;
        esac
        if [[ -n $blob ]]; then urls+=("https://api.github.com/repos/$repo/git/blobs/$blob"); fi
        urls+=("https://raw.githubusercontent.com/$repo/$revision/semgraph/stage2/$file"
               "https://api.github.com/repos/$repo/contents/semgraph/stage2/$file?ref=$revision")
        for url in "${urls[@]}"; do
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
extract.py 1ab06f07a2881686668adeaf0cd90747ba0583203e6c74c5c93c7c9d14add3f7
features.py a170572b2f5580014531340a1a394156155113582feaec0e1ea1d0577e48dc66
file_auto.py 0f58241fc63eecb75400f3467a5f9d321735f9df95596861ca7830cdc0504a04
file_metrics.py 93179c34059ff0f3eb80ed2ce3b57d64354cd8c72255ad70a764aa8c88705f37
followup_auto.py a925c0c5eb3c94a5ff01d03bb17f51004f1a7ea3c617e5c5d93ae06a6fcc9d68
joint_auto.py 22c89660bb2ed5ebc3238bd4f5bfeb9206ca7a3046d4fc4e7dbdfb53f24258cd
local.py 69bdf55ff5bc662ea3862317deca05f1af2da765a0fe2d3faa0f4541508d1e56
losses.py ecfaeb76f6087d256ee9b6b44588ee92f5d6fd5eb05c9fdbf849459ba480874f
metrics.py bb91eeec1a9a61d5cff2e724b4a98420a9aa3e5eeb2a1efbe5fae1d42caacb3a
model.py 1d1b10439763ccff539c2ddc5ecb94c3a030356edb10273af27ccf92487334e3
models.py 7d312fb666f881615b69eec6a488c116aefd49296ce551e6d92152d9d7dcc1c3
n1.py c0b34e66bf8b6c3d33f158150b055835a386d5562d379679cc79df4ab96fdd88
n2.py 843b5af414a45e63ad076125589e118806ac14e3a6580cad20a26cfae4bbdf2a
n3_auto.py dc2ac32fffdacbf27e8d00963b5cdf02f8b8fde7fd34b4520fbd0b1e142817b6
n3_metrics.py 0dc0130de4f79ac14532888a153f7d0c51e2eac70bf0cdf17a771b1dd664f561
n3_pilot_train.py ca65a0a0d163b10edc598a5ade87310340f6f66cafa53c0ba157495e291dd19f
n3_pilot_metrics.py e708fbd0791b9cdea80720a590cdee759e6efa163e36aada0fdbd3112bb8d1b7
n3_tuning.py 59396da9bdab1dfec326c2ca2b53e3a874703a2a62045f5a50a408d65ed3b6bb
normalize.py b498bfc6174ace7518434ed8a48797db03fe3af6eefbe18d24bcd653d82d9bab
packed.py b9add1936b818780c7ce76a4c3b20f3b63a5126c23506b67be679744b904352d
pilot_auto.py 734a5adc6f6bf59bbf5eda01bd9c545ce08285e5193c1ddff3a0cb42512a649d
pilot_bench.py 0337d0b4fca65ba212431f4e4847c9d13059a32219dd70fe81015796c9b694fb
protocol_file.json 9e1e1f72c2a39388f194ae3e10626ffe6951c0e1554d26e30fe025c15524f750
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
teacher/llm.py 6018836aab669a64e48e8c37aa6a2306a60c2313553b83cf52cc3b640bf62da8
teacher/n3data.py b01d2a246ddc3b04feb3a957fe1bf49a62f151926ee16747ab5d05583f8d37e1
teacher/rules.py 9c7ef4df0bf2faa13268877d163dde92deed047ac9fc143ff794a0ea8c920365
teacher/schema.py 8f323ce5300129ff2e258e3e8880e608ccbfd96a06e6ac0eb0d2eebfc355b8cc
teacher/targets.py d0acfdf5e035ccee2e77936acc3885e1dbfb46757386eccb9eb5dfac95264584
teacher/tuning.py e7a05f25c6ce2ccc96d7d83dcc3cc6ff729e62111700bd0e7333980a44d21422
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
    if [[ $file == n3_pilot_* && $mode != pilot-check && $mode != pilot-train ]]; then continue; fi
    fetch "$file" "$sha"
    mkdir -p "$(dirname "$stage/semgraph/stage2/$file")"
    install -m 644 "$work/src-cache/$sha" "$stage/semgraph/stage2/$file"
    matches "$stage/semgraph/stage2/$file" "$sha"
done < <(manifest)
cd "$stage"
lock=semgraph/stage2/models.lock.json
if [[ -f $work/models.lock.json ]]; then
    install -m 644 "$work/models.lock.json" "$lock"
fi
export HF_HOME=${HF_HOME:-$B2R_HOME/huggingface}
unset STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export STAGE2_ENGINE=joint-packed STAGE2_N3=1
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
source docker/b2r-autodl.sh
line=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-line
contract=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
[[ -x $autodl_train/bin/python && -d $line && -d $contract ]] || { echo 'Missing training env or stores.' >&2; exit 1; }
echo "N3_READY mode=$mode revision=$revision identifiers=normalize-v1"
opts=(--work-line "$line" --work-contract "$contract")
if [[ ${WORKERS:-auto} != auto ]]; then opts+=(--workers "$WORKERS"); fi
# Exit before all teacher functions, the full-study CLI and auto-shutdown.
if [[ $mode == pilot-check || $mode == pilot-train ]]; then
    export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
    gpu python -u -m semgraph.stage2.n3_pilot_train "$mode" --device "${DEVICE:-auto}" \
        --root "$work/pilot-train" "${opts[@]}"
    exit 0
fi
opts+=(--root "$work/auto")
if [[ -d $reference_file ]]; then opts+=(--reference-file "$reference_file"); fi
if [[ -d $reference_confirm ]]; then opts+=(--reference-locator "$reference_confirm"); fi
teacher=$contract/semgraph/stage2/teacher/V2s
arch=
teacher_device=
teacher_cxx=
teacher_checked=0
teacher_gpu() (
    # Scope the fallback to this interpreter and its spawned teacher replicas.
    if [[ -n $teacher_cxx ]]; then
        export LD_PRELOAD="$teacher_cxx${LD_PRELOAD:+:$LD_PRELOAD}"
    fi
    gpu "$@"
)
teacher_runtime() {
    if (( teacher_checked )); then return 0; fi
    # Fold construction can load an older Conda libstdc++ before llama.cpp.
    # Reproduce that order in a fresh interpreter, before model loading.
    local probe='from semgraph.stage2 import n3_auto
from sklearn.model_selection import KFold
import llama_cpp as lc
import torch
if lc.__version__ != "0.3.19" or not lc.llama_supports_gpu_offload():
    raise SystemExit("N3 requires llama-cpp-python 0.3.19 with GPU offload")'
    local err="$scratch/teacher-import.log" lib
    if teacher_gpu python -c "$probe" >"$err" 2>&1; then
        teacher_checked=1
        echo "N3_RUNTIME_OK default"
        return 0
    fi
    if ! grep -Eq 'GLIBCXX_|CXXABI_|libstdc\+\+\.so\.6' "$err"; then
        cat "$err" >&2
        return 1
    fi
    echo "N3_RUNTIME_RETRY checking compatible libstdc++ for the teacher"
    # Prefer the library actually loaded by a successful llama-first import.
    while IFS= read -r lib; do
        [[ $lib == /*/libstdc++.so.6* && -f $lib && $lib != *[[:space:]:]* ]] || continue
        teacher_cxx=$lib
        if teacher_gpu python -c "$probe" >"$scratch/teacher-retry.log" 2>&1; then
            teacher_checked=1
            echo "N3_RUNTIME_OK preload=$lib"
            return 0
        fi
    done < <(
        gpu python -c 'import llama_cpp
from pathlib import Path
for line in Path("/proc/self/maps").read_text().splitlines():
    fields = line.split(None, 5)
    if len(fields) == 6 and Path(fields[-1]).name.startswith("libstdc++.so.6"):
        print(fields[-1])
        break' 2>/dev/null || true
        if command -v g++ >/dev/null; then g++ -print-file-name=libstdc++.so.6 || true; fi
        printf '%s\n' /usr/lib/*-linux-gnu/libstdc++.so.6 /usr/lib64/libstdc++.so.6 /usr/lib/libstdc++.so.6
    )
    teacher_cxx=
    cat "$err" >&2
    if [[ -s $scratch/teacher-retry.log ]]; then cat "$scratch/teacher-retry.log" >&2; fi
    echo "No compatible libstdc++ found for N3. The installed backend was left intact." >&2
    return 1
}
run_n3() {
    local runtime_device=${DEVICE:-auto}
    local runner=gpu
    if [[ -n $teacher_device && ( $1 == pilot || $1 == generate ) ]]; then
        runtime_device=$teacher_device
    fi
    if [[ ( $1 == pilot && ! -f $teacher/n3-pilot.json ) ||
          ( $1 == generate && ! -f $teacher/n3-generation.json ) ]]; then
        teacher_runtime
        runner=teacher_gpu
    fi
    "$runner" python -u -m semgraph.stage2.n3_auto "$1" --device "$runtime_device" "${opts[@]}"
}
detect_arch() {
        # Use the same logical CUDA device as the timing and generation processes.
        local detected
        detected=$(gpu python -c 'import sys, torch
from semgraph.stage2.device import resolve
device = resolve(sys.argv[1], log=lambda *_: None)
print(device, "%d%d" % torch.cuda.get_device_capability(device))' "${DEVICE:-auto}")
        read -r selected_device arch <<< "$detected"
        [[ $selected_device =~ ^cuda:[0-9]+$ && $arch =~ ^[0-9]{2,3}$ ]] || {
            echo "Could not determine CUDA capability: $detected" >&2; exit 1; }
        teacher_device=$selected_device
        echo "N3_TEACHER_DEVICE $selected_device sm_$arch"
}
fetch_llama_source() {
        # PyPI release 0.3.19. Check the exact archive before running its build backend.
        local sha=6816e4a0a74ae9a356e7a0546e13147543f01f695c86a28d940e4b86519acf13
        local rel=packages/d7/0f/b26ceec20294f5d592ac137ccc2f10e91fa1f35bb8555906b5718a625ac1
        local host part="$sdist.part" offset rc http
        local -a limits=(--speed-limit 65536 --speed-time 15 --max-time 960)
        if matches "$sdist" "$sha"; then
            echo "N3_SOURCE_CACHED ${sdist##*/}"
            return 0
        fi
        # The stage lock protects the persistent partial. All hosts serve the same
        # pinned bytes. Only a verified archive can be handed to the build backend.
        if matches "$part" "$sha"; then
            mv -f -- "$part" "$sdist"
            echo "N3_SOURCE_OK ${sdist##*/}"
            return 0
        fi
        for host in https://pypi.tuna.tsinghua.edu.cn https://mirrors.aliyun.com/pypi https://files.pythonhosted.org; do
            if [[ $host == https://files.pythonhosted.org ]]; then
                # Last resort when both mirrors fail, allow a slow but live transfer.
                limits=(--speed-limit 8192 --speed-time 45 --max-time 7200)
            fi
            while :; do
                offset=0
                if [[ -f $part ]]; then offset=$(stat -c %s "$part"); fi
                echo "N3_SOURCE_FETCH $host offset=$offset"
                rc=0
                http=$(curl -q -fsSL --proto '=https' --connect-timeout 8 "${limits[@]}" \
                    --continue-at - --write-out '%{http_code}' "$host/$rel/${sdist##*/}" -o "$part") || rc=$?
                if matches "$part" "$sha"; then
                    mv -f -- "$part" "$sdist"
                    echo "N3_SOURCE_OK ${sdist##*/}"
                    return 0
                fi
                # A stale prefix, a range refusal or a wrong digest permits one
                # fresh attempt on this host. Keep partial bytes on a timeout.
                if [[ $rc == 0 || $rc == 33 || $http == 416 ]]; then
                    echo "N3_SOURCE_RESET $host curl=$rc http=$http" >&2
                    rm -f -- "$part" || return 1
                    if (( offset > 0 )); then continue; fi
                fi
                break
            done
        done
        echo 'Could not download and verify the pinned llama-cpp-python 0.3.19 source.' >&2
        return 1
}
pip_backend() {
        # Keep environment changes local to this installation. Retry dependency resolution
        # on another HTTPS index, never repeat a compiler failure as a network retry.
        local index
        for index in https://pypi.org/simple https://pypi.tuna.tsinghua.edu.cn/simple https://mirrors.aliyun.com/pypi/simple; do
            export PIP_INDEX_URL="$index"
            if gpu python -m pip "$@" 2>&1 | tee "$scratch/pip.log"; then return 0; fi
            grep -Eiq 'no matching distribution|could not find a version|could not fetch URL|connection (error|broken)|timed out|network is unreachable|temporary failure in name resolution' "$scratch/pip.log" || return 1
        done
        return 1
}
install_backend() (
        # Use the visible GPU, or supply CUDA_ARCH when building without a GPU.
        if [[ -z ${arch:-} ]]; then
            if [[ -n ${CUDA_ARCH:-} ]]; then arch=$CUDA_ARCH; else detect_arch; fi
        fi
        [[ $arch =~ ^[0-9]{2,3}$ ]] || { echo 'Invalid CUDA_ARCH. Use 80, 89 or 120, for example.' >&2; exit 1; }
        command -v nvcc >/dev/null || { echo 'llm-install needs nvcc in PATH.' >&2; exit 1; }
        echo "N3_BUILD llama-cpp-python=0.3.19 sm_$arch"
        export CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=$arch" FORCE_CMAKE=1
        export CMAKE_BUILD_PARALLEL_LEVEL=${CMAKE_BUILD_PARALLEL_LEVEL:-4}
        local sdist="$work/llama_cpp_python-0.3.19.tar.gz"
        fetch_llama_source
        export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_RETRIES=2 PIP_TIMEOUT=30
        unset PIP_EXTRA_INDEX_URL PIP_NO_INDEX PIP_FIND_LINKS PIP_ONLY_BINARY
        export TMPDIR="$scratch"
        pip_backend wheel --no-deps --no-cache-dir -w "$scratch" "$sdist"
        local wheel=("$scratch"/llama_cpp_python-0.3.19-*.whl)
        [[ ${#wheel[@]} == 1 && -f ${wheel[0]} ]] || { echo "Expected one compiled teacher wheel." >&2; exit 1; }
        # Replace a same-version CPU build without reinstalling the training stack.
        if gpu python -m pip show llama-cpp-python >/dev/null 2>&1; then
            gpu python -m pip install --no-index --force-reinstall --no-deps "${wheel[0]}"
        fi
        pip_backend install "${wheel[0]}"
        teacher_runtime
        printf '%s\n' "$arch" > "$autodl_train/.n3-llama-sm"
)
ensure_backend() {
        detect_arch
        local stamp="$autodl_train/.n3-llama-sm"
        if [[ -f $stamp && $(cat "$stamp") != "$arch" ]]; then
            install_backend
        elif ! gpu python -c 'import llama_cpp as lc, sys; sys.exit(lc.__version__ != "0.3.19" or not lc.llama_supports_gpu_offload())' 2>"$scratch/llama-check.log"; then
            if grep -Eq 'GLIBCXX_|CXXABI_|libstdc\+\+\.so\.6' "$scratch/llama-check.log"; then
                teacher_runtime
            else
                install_backend
            fi
        fi
}
teacher_env() {
        teacher_runtime
        teacher_gpu python - <<'PY'
import llama_cpp
from semgraph.stage2.n3_auto import encoder_snapshot
if llama_cpp.__version__ != "0.3.19" or not llama_cpp.llama_supports_gpu_offload():
    raise SystemExit("Run llm-install for llama-cpp-python 0.3.19 with CUDA support")
print("LLM_BACKEND_OK", llama_cpp.__version__)
print("N2_SNAPSHOT_OK", encoder_snapshot()[1])
PY
        if [[ ! -f $lock ]] || ! gpu python -c 'import sys; from semgraph.stage2.models import read_lock; sys.exit("teacher" not in read_lock())'; then
            gpu python -u -m semgraph.stage2 models --resolve --names teacher
        else
            gpu python -u -m semgraph.stage2 models --names teacher
        fi
        install -m 644 "$lock" "$scratch/verified.lock"
        mv "$scratch/verified.lock" "$work/models.lock.json"
        echo "N3_ENV_OK teacher pinned in $work/models.lock.json"
}
check_prepared_data() {
        gpu python - "$teacher" "$contract" <<'PY'
import json
import sys
from pathlib import Path
from semgraph.stage2 import features, n3_auto
root, contract = map(Path, sys.argv[1:])
marker = root / "n3-counts.json"
doc = json.loads(marker.read_text())
def require(ok, path):
    if not ok:
        raise SystemExit(f"Incomplete or changed N3 data in {path}. Run prepare to rebuild.")
require(set(doc["categories"]) == set(n3_auto.CATS), marker)
total = 0
for category, summary in doc["categories"].items():
    folder = root / category
    manifest = folder / "requests.manifest.json"
    meta = json.loads(manifest.read_text())
    store = features.store_dir(contract, n3_auto.VARIANT, category, "contract") / "manifest.json"
    require(meta["store_graph_sha256"] == json.loads(store.read_text())["graph_sha256"], store)
    require(manifest.stat().st_mtime_ns <= marker.stat().st_mtime_ns, manifest)
    for name, field in (("requests.jsonl", "requests"), ("records-rule.jsonl", "uses")):
        path = folder / name
        require(path.stat().st_mtime_ns <= marker.stat().st_mtime_ns, path)
        with path.open("rb") as stream:
            require(sum(1 for _ in stream) == meta[field] == summary[field], path)
    total += meta["requests"]
require(total == doc["requests_total"] and total > 0, marker)
print("N3_DATA_REUSED", "requests=" + str(total), "unique_prompts=" + str(doc["unique_prompts"]))
PY
}
case "$mode" in
    llm-install) install_backend ;;
    env) teacher_env ;;
    prepare|resume-prepare)
        # Keep one lock across all stages. Each Python process releases its device on exit.
        if [[ ! -f $teacher/n3-pilot.json ]]; then
            if [[ $mode == resume-prepare ]]; then check_prepared_data; else run_n3 data; fi
            ensure_backend
            teacher_env
        fi
        run_n3 pilot
        # Pack copies only. Never include the unblinding keys, prompts or answer cache.
        gpu python - "$teacher" "$scratch/review.zip" <<'PY'
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from semgraph.stage2.teacher.n3data import PILOT_CATEGORIES
root = Path(sys.argv[1])
with ZipFile(sys.argv[2], "w", compression=ZIP_DEFLATED) as archive:
    archive.write(root / "n3-estimate.json", "n3-estimate.json")
    for c in PILOT_CATEGORIES:
        archive.write(root / c / "audit-sample.csv", f"{c}/audit-sample.csv")
PY
        mv "$scratch/review.zip" "$work/n3-review.zip"
        echo "N3_REVIEW_REQUIRED $work/n3-review.zip"
        echo "Edit the three audit-sample.csv files under $teacher before running train." ;;
    train)
        run_n3 gates
        if [[ ! -f $teacher/n3-generation.json ]]; then ensure_backend; fi
        run_n3 generate
        run_n3 auto ;;
    *) run_n3 "$mode" ;;
esac
if [[ ( $mode == auto || $mode == train ) && ${AUTO_OFF:-0} == 1 ]]; then
    gpu python -u -m semgraph.stage2.n3_auto verify --root "$work/auto"
    if [[ -x /usr/bin/shutdown ]] && processes=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader) && [[ -z $processes ]]; then
        echo "AUTO_OFF after successful report"
        sync
        /usr/bin/shutdown
    else
        echo "AUTO_OFF_SKIPPED check other GPU processes and shut down manually."
    fi
fi
