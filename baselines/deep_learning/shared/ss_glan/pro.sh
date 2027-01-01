#!/usr/bin/env bash
# Run from the SS-GLAN checkout, or download this file alone and pass its Git revision.
set -Eeuo pipefail
umask 077
method=baselines/deep_learning/shared/ss_glan
url=https://github.com/cappuccinnuo/ge-sc-llm-private.git
self=$(realpath "$0")
home=$(realpath -m "${SS_GLAN_HOME:-/root/autodl-tmp/ss-glan-only}")
old=$(realpath -m "${MANDO_PREVIOUS:-/root/autodl-tmp/mando-only/work}")
action=${1:-start}
revision=${2:-${SS_GLAN_REV:-}}
fail() { printf 'SS_GLAN_ERROR %s\n' "$*" >&2; exit 2; }
[[ "$home" != / && "$home" != "$old" && "$home/work" != "$old" ]] || fail "Select a new SS_GLAN_HOME."
[[ -z "$revision" || "$revision" =~ ^[0-9a-f]{40}$ ]] || fail "Expected a full commit SHA."
mkdir -p "$home"
log="$home/train.log"
if [[ "$action" == status ]]; then
    if flock -n "$home/lock" true; then echo "No active launcher."; else echo "Launcher is active."; fi
    if [[ -f "$log" ]]; then tail -n 22 "$log"; fi
    exit 0
fi
if [[ "$action" == start ]]; then
    exec 9>>"$home/lock"
    flock -n 9 || fail "A run already owns $home. See $log."
    nohup bash "$self" _run "$revision" >>"$log" 2>&1 </dev/null &
    echo "SS_GLAN_STARTED pid=$! log=$log"
    exit 0
elif [[ "$action" == run || "$action" == probe ]]; then
    exec 9>>"$home/lock"
    flock -n 9 || fail "A run already owns $home. See $log."
elif [[ "$action" != _run || ! -e /proc/$$/fd/9 ]]; then
    fail "Usage: bash pro.sh [start|run|probe|status] [commit]"
fi
trap 'rc=$?; if ((rc)); then echo "SS_GLAN_STOPPED exit=$rc at $(date -Is). Repeat the same launch to resume."; fi' EXIT
printf '\nSS_GLAN_START %s pid=%s\n' "$(date -Is)" "$$"
for cmd in git curl sha256sum cc; do command -v "$cmd" >/dev/null || fail "Missing $cmd"; done
retry() {
    local delay
    for delay in 3 9; do
        "$@" && return 0
        echo "Retrying $1 in $delay seconds." >&2
        sleep "$delay"
    done
    "$@"
}
export GIT_TERMINAL_PROMPT=0
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.version GIT_CONFIG_VALUE_0=HTTP/1.1
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV CONDA_PREFIX MVD_V0_WORK
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export SS_GLAN_WORK="$home/work" HF_HOME="$home/hf" TMPDIR="$home/tmp"
export UV_CACHE_DIR="$home/uv-cache" UV_PYTHON_INSTALL_DIR="$home/uv-python"
export UV_HTTP_TIMEOUT=180 UV_HTTP_RETRIES=5 UV_LINK_MODE=hardlink
export DEVICE="${DEVICE:-cuda:0}" WORKERS="${WORKERS:-auto}"
if [[ "$DEVICE" == auto ]]; then export DEVICE=cuda:0; fi
export TORCH_WHEEL="${TORCH_WHEEL:-cu128}" OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS="$OMP_NUM_THREADS"
export PATH="$home/tools/bin:$HOME/.local/bin:$PATH"
export MPLCONFIGDIR="$home/matplotlib" TOKENIZERS_PARALLELISM=false
policy="${SS_GLAN_PARALLEL:-auto}"
pca="${SS_GLAN_PCA:-full}"
[[ "$policy" =~ ^(auto|[1-5])$ ]] || fail "SS_GLAN_PARALLEL must be auto or 1..5"
[[ "$pca" == full || "$pca" == train ]] || fail "SS_GLAN_PCA must be full or train"
[[ "$DEVICE" =~ ^cuda(:[0-9]+)?$ || "$DEVICE" == cpu ]] || fail "Use auto, cuda:N or explicit cpu"
if [[ "$DEVICE" == cpu ]]; then export TORCH_WHEEL=cpu; fi
mkdir -p "$SS_GLAN_WORK" "$HF_HOME" "$TMPDIR" "$UV_CACHE_DIR" "$MPLCONFIGDIR"
echo "SS_GLAN_CONFIG device=$DEVICE workers=$WORKERS parallel=$policy pca=$pca batch=4 epochs=100"
df -h "$home"
if command -v nvidia-smi >/dev/null; then nvidia-smi -L || true; fi

if [[ "$self" == */"$method"/pro.sh ]]; then
    repo="${self%/"$method"/pro.sh}"
    if [[ -z "$revision" ]]; then revision=$(git -C "$repo" rev-parse HEAD); fi
else
    if [[ -z "$revision" && -f "$home/revision" ]]; then revision=$(cat "$home/revision"); fi
    if [[ -z "$revision" ]]; then
        revision=$(retry git ls-remote "$url" refs/heads/baselines | cut -f1)
    fi
    [[ "$revision" =~ ^[0-9a-f]{40}$ ]] || fail "Could not identify baselines revision."
    repo="$home/repo-$revision"
    if [[ ! -d "$repo/.git" ]]; then
        [[ ! -e "$repo" ]] || fail "Unrecognized checkout: $repo"
        stage=$(mktemp -d "$home/tmp/checkout-XXXXXX")
        git init -q "$stage"
        git -C "$stage" remote add origin "$url"
        retry git -C "$stage" fetch -q --depth 1 --filter=blob:none --no-tags origin "$revision"
        retry git -C "$stage" show "$revision:$method/checkout.paths" >"$stage/.git/ss.paths"
        git -C "$stage" sparse-checkout init --no-cone
        git -C "$stage" sparse-checkout set --no-cone --stdin <"$stage/.git/ss.paths"
        retry git -C "$stage" checkout -q --detach "$revision"
        mv "$stage" "$repo"
    fi
    cmp -s "$self" "$repo/$method/pro.sh" || fail "Launcher differs from the selected commit."
    printf '%s\n' "$revision" >"$home/revision"
fi
cd "$repo"
[[ "$(git rev-parse HEAD)" == "$revision" ]] || fail "Checkout revision mismatch."
git diff --quiet HEAD -- || fail "Uncommitted changes in checkout."
echo "SS_GLAN_REV $revision"
launcher="$method/run.sh"
bash "$launcher" verify
if [[ -z "${SS_GLAN_PYTHON:-}" || -z "${SS_GLAN_REF_PYTHON:-}" ]]; then
    if ! uv pip install --help 2>/dev/null | grep -F -- '--torch-backend' >/dev/null; then
        retry python3 -m pip install --no-cache-dir --target "$home/tools" --upgrade uv
        hash -r
    fi
    uv --version
fi
# Reuse only verified inputs. Never activate or install into another baseline's venv.
if [[ -z "${SOLC_DIR:-}" && -d "$old/solc" ]]; then export SOLC_DIR="$old/solc"; fi
retry bash "$launcher" setup
python="${SS_GLAN_PYTHON:-$SS_GLAN_WORK/train-venv/bin/python}"
if [[ -z "${MANDO_DATA_DIR:-}" && -d "$old/data" ]] && "$python" - "$old/data" <<'PY'
import sys
from pathlib import Path
from hcg.sources import repos
from mandohgt import dataset_b
root = Path(sys.argv[1])
for name in (*dataset_b.REPOSITORIES, "LLMAV"):
    _, sha, paths = repos.REPOSITORIES[name]
    if repos.head(root/name) != sha or any(not (root/name/p).exists() for p in paths or ()):
        sys.exit(1)
PY
then
    export MANDO_DATA_DIR="$old/data" SS_GLAN_FETCH=0
    echo "Reusing pinned sources read-only from $old/data."
fi
"$python" - <<'PY'
import os, torch
from baselines.deep_learning.shared.ss_glan.__main__ import device_for
from baselines.deep_learning.shared.ss_glan.semantic import codebert_path
from baselines.deep_learning.shared.ss_glan.data import work_dir
device = device_for(os.environ["DEVICE"])
if device != "cpu":
    print("GPU", torch.cuda.get_device_name(device), "VRAM", torch.cuda.mem_get_info(device),
          "capability", torch.cuda.get_device_capability(device), "torch", torch.__version__)
    layer = torch.nn.LSTM(600, 600, 6, batch_first=True).to(device)
    out, _ = layer(torch.randn(4, 64, 600, device=device))
    out.square().mean().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in layer.parameters())
    print("SS_GLAN_LSTM_CUDA_OK")
print("SS_GLAN_CODEBERT_OK", codebert_path(work_dir()))
PY
for ds in A B2R; do bash "$launcher" plan "$ds"; done
if [[ "$action" == probe ]]; then
    retry bash "$launcher" prepare A --category access_control
    bash "$launcher" check A --category access_control
    bash "$launcher" smoke A --category access_control --pca "$pca"
    echo "SS_GLAN_PROBE_OK"
    exit 0
fi
for ds in A B2R; do
    retry bash "$launcher" prepare "$ds"
    bash "$launcher" check "$ds"
    if [[ "$ds" == A ]]; then bash "$launcher" smoke A --category access_control --pca "$pca"; fi
done
bash "$launcher" test
reports=()
for ds in A B2R; do
    bash "$launcher" run "$ds" --parallel "$policy" --pca "$pca" \
        --epochs 100 --batch-size 4 --model-dim 600 | tee "$home/$ds-$pca.log"
    report=$(sed -n 's/^REPORT //p' "$home/$ds-$pca.log")
    [[ -f "$report" ]] || fail "Missing completed report for $ds."
    reports+=("$report")
done
"$python" -m baselines.deep_learning.shared.ss_glan.collect "$SS_GLAN_WORK" "$revision" "$pca" "${reports[@]}"
echo "SS_GLAN_ALL_DONE $(date -Is)"
