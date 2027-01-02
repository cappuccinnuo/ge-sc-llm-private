#!/usr/bin/env bash
# run.sh supplies the checkout root and absolute work directory.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="${MV_SCVD_WORK:?Use the MV-SCVD run.sh setup entry point}"
fail() { echo "MV-SCVD setup: $*" >&2; exit 2; }
[[ $# == 0 ]] || fail 'Expected setup without arguments.'
[[ "$(uname -sm)" == "Linux x86_64" ]] || fail 'Use x86-64 Linux or WSL2 for the pinned solc builds.'
for cmd in git curl; do command -v "$cmd" >/dev/null || fail "Install $cmd."; done
mkdir -p "$work"
wheel="${TORCH_WHEEL:-auto}"
[[ "$wheel" =~ ^(auto|cpu|cu128)$ ]] || fail "Expected TORCH_WHEEL=auto, cpu or cu128."
if [[ "$DEVICE" == cuda* && "$wheel" == cpu ]]; then fail "CUDA requested with CPU wheels."; fi

if [[ -z "${MV_SCVD_REF_PYTHON:-}" || -z "${MV_SCVD_PYTHON:-}" ]]; then
    # Use the same index for the bootstrap and the two managed environments.
    case "${MV_SCVD_INDEX:-}" in
        cn) export UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple ;;
        https://*) export UV_DEFAULT_INDEX="$MV_SCVD_INDEX" ;;
        '') ;;
        *) fail "Use MV_SCVD_INDEX=cn or an HTTPS package index." ;;
    esac
    export PATH="$work/tools/bin:$HOME/.local/bin:$PATH"
    if ! uv pip install --help 2>/dev/null | grep -F -- '--torch-backend' >/dev/null; then
        command -v python3 >/dev/null || fail "Install uv with --torch-backend support."
        args=()
        if [[ -n "${UV_DEFAULT_INDEX:-}" ]]; then args+=(--index-url "$UV_DEFAULT_INDEX"); fi
        python3 -m pip install --target "$work/tools" --upgrade "${args[@]}" 'uv==0.9.18'
        hash -r
    fi
    uv --version
    export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-180}" UV_HTTP_RETRIES="${UV_HTTP_RETRIES:-4}"
fi

install_env() {
    local dir="$1" py="$2" tag="$3" requirements="$4"
    shift 4
    local mark="$dir/.mv-scvd"
    if [[ ! -e "$dir" ]]; then
        uv venv --python "$py" "$dir"
        printf '%s\n' "$tag" > "$mark"
    fi
    [[ ! -L "$dir" && -f "$mark" && "$(cat "$mark")" == "$tag" ]] ||
        fail "Another environment occupies $dir. Use a new MV_SCVD_WORK or an explicit interpreter."
    uv pip install --python "$dir/bin/python" "$@" -r "$requirements"
}

if [[ -z "${MV_SCVD_REF_PYTHON:-}" ]]; then
    command -v cc >/dev/null || fail 'Install a C compiler for pysha3.'
    install_env "$work/reference-venv" 3.8 reference "$here/reference-requirements.txt"
fi
ref="${MV_SCVD_REF_PYTHON:-$work/reference-venv/bin/python}"
"$ref" - <<'PY'
import sys
from importlib.metadata import version
from slither.slither import Slither
from baselines.deep_learning.shared.mvd_hg.export_reference import prepare_compilers
from mandohgt import b2r_parser
for name, pin in (("slither-analyzer","0.8.0"), ("crytic-compile","0.2.0"), ("networkx","2.6.3")):
    if version(name) != pin:
        raise SystemExit(f"Expected {name}=={pin}")
print("MV_SCVD_REFERENCE_OK", sys.executable, sys.version.split()[0])
PY

if [[ -z "${MV_SCVD_PYTHON:-}" ]]; then
    if [[ "$wheel" == auto && -f "$work/train-venv/.mv-scvd" ]]; then
        wheel="$(cat "$work/train-venv/.mv-scvd")"
    fi
    if [[ "$wheel" == auto ]]; then
        wheel=cpu
        if [[ "$DEVICE" == cuda* ]] || { [[ "$DEVICE" == auto ]] && nvidia-smi -L 2>/dev/null | grep -q '^GPU '; }; then
            wheel=cu128
        fi
    fi
    [[ "$wheel" =~ ^(cpu|cu128)$ ]] || fail "Unexpected Torch backend in train-venv."
    install_env "$work/train-venv" 3.12 "$wheel" "$here/requirements.txt" --torch-backend "$wheel"
fi
python="${MV_SCVD_PYTHON:-$work/train-venv/bin/python}"
"$python" - "$wheel" <<'PY'
import os
import sys
import warnings
import sklearn
import torch
from sklearn.linear_model import LogisticRegression
from baselines.common.inputs import Benchmark
device = os.environ["DEVICE"]
wheel = sys.argv[1]
if device == "auto":
    device = "cuda" if torch.cuda.is_available() else "cpu"
if (wheel == "cpu" and torch.version.cuda) or (wheel == "cu128" and torch.version.cuda != "12.8"):
    raise SystemExit(f"PyTorch {torch.__version__} does not match {wheel}.")
x = torch.randn(4, 8, device=device, requires_grad=True)
idx = torch.tensor([0, 1, 1, 0], device=device)
pooled = x.new_zeros(2, 8).index_add_(0, idx, x)
pooled.square().mean().backward()
if x.grad is None or not torch.isfinite(x.grad).all() or not torch.count_nonzero(x.grad):
    raise RuntimeError("Gradient probe failed")
with warnings.catch_warnings():
    warnings.simplefilter("ignore", FutureWarning)
    LogisticRegression(penalty=None, multi_class="multinomial").fit([[0.0], [1.0]], [0, 1])
print("MV_SCVD_SETUP_OK", sys.executable, torch.__version__, sklearn.__version__, device)
PY
