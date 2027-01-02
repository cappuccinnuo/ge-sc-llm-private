#!/usr/bin/env bash
# Called from the checkout root by run.sh. Never install into the base interpreter.
set -euo pipefail
work="${MRN_GCN_WORK:?Use the MRN-GCN run.sh setup entry point}"
fail() { echo "MRN_GCN_SETUP_ERROR $*" >&2; exit 2; }
[[ $# == 0 ]] || fail 'Expected setup without arguments.'
[[ "$(uname -sm)" == "Linux x86_64" ]] || fail 'Use x86-64 Linux or WSL2 for the solc releases.'
for cmd in git curl; do command -v "$cmd" >/dev/null || fail "Install $cmd."; done
mkdir -p "$work"
wheel="${TORCH_WHEEL:-auto}"
[[ "$wheel" =~ ^(auto|cpu|cu128)$ ]] || fail 'Use TORCH_WHEEL=auto, cpu or cu128.'
[[ "$DEVICE" != cuda* || "$wheel" != cpu ]] || fail 'CUDA requested with CPU wheels.'
train="$work/train-venv"
py="${MRN_GCN_PYTHON:-$train/bin/python}"
[[ "$py" == /* ]] || fail "MRN_GCN_PYTHON must be an absolute path."

install_wheels() {
    local mirror progress=on
    local -a indexes
    case "${MRN_GCN_INDEX:-pypi}" in
        cn) indexes=(https://pypi.tuna.tsinghua.edu.cn/simple https://mirrors.aliyun.com/pypi/simple https://pypi.org/simple) ;;
        pypi) indexes=(https://pypi.org/simple) ;;
        https://*) indexes=("$MRN_GCN_INDEX") ;;
        *) fail 'Use MRN_GCN_INDEX=cn, pypi or an HTTPS simple index.' ;;
    esac
    if "$py" -m pip install --help | grep -F 'off, raw' >/dev/null; then progress=raw; fi
    for mirror in "${indexes[@]}"; do
        echo "MRN_GCN_INSTALL index=${mirror##*@} packages=$*"
        if "$py" -m pip --disable-pip-version-check install --only-binary=:all: \
            --index-url "$mirror" --progress-bar "$progress" --timeout 45 --retries 2 "$@"; then
            return 0
        fi
    done
    fail 'Package download failed. Retry setup or set MRN_GCN_PYTHON to a prepared interpreter.'
}

if [[ -z "${MRN_GCN_PYTHON:-}" ]]; then
    base="${MRN_GCN_BASE_PYTHON:-python3}"
    "$base" -c 'import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 12)))' ||
        fail 'Select CPython 3.10–3.12 with venv, for example MRN_GCN_BASE_PYTHON=python3.12.'
    marker="$train/.mrn-gcn"
    if [[ ! -e "$train" && ! -L "$train" ]]; then
        echo "MRN_GCN_BASE $("$base" -c 'import sys; print(sys.executable)') wheel=$wheel"
        backend="$wheel"
        options=()
        if [[ "$wheel" == auto ]]; then
            candidate=cpu
            if [[ "$DEVICE" == cuda* ]] || { [[ "$DEVICE" == auto ]] && nvidia-smi -L 2>/dev/null | grep '^GPU ' >/dev/null; }; then
                candidate=cu128
            fi
            if "$base" - "$candidate" <<'PY'
import importlib.metadata as md, sys
try:
    version = md.version("torch")
except md.PackageNotFoundError:
    sys.exit(1)
if version.split("+")[0] != "2.8.0" or (sys.argv[1] == "cu128" and "+cpu" in version):
    sys.exit(1)
print("MRN_GCN_REUSE_TORCH", version)
PY
            then
                backend=host
                options+=(--system-site-packages)
            else
                backend="$candidate"
            fi
        fi
        echo "MRN_GCN_VENV $train backend=$backend"
        "$base" -m venv "${options[@]}" "$train"
        if [[ "$backend" == host ]]; then
            # A nested venv sees the system prefix, but not an outer venv's packages.
            parent="$("$base" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
            child="$("$py" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
            printf '%s\n' "$parent" > "$child/mrn-base.pth"
        fi
        printf '%s\n' "$backend" > "$marker"
    fi
    [[ ! -L "$train" && -f "$marker" && -x "$py" ]] || fail "Unexpected environment at $train. Use a fresh MRN_GCN_WORK."
    backend="$(cat "$marker")"
    [[ "$backend" =~ ^(host|cpu|cu128)$ && ( "$wheel" == auto || "$wheel" == "$backend" ) ]] ||
        fail 'Use a fresh MRN_GCN_WORK to switch the Torch backend.'
    if ! "$py" -c 'from importlib.metadata import version as v; import sys; sys.exit([v(k) for k in ("numpy","scipy","scikit-learn")] != ["1.26.4","1.13.1","1.5.0"])' 2>/dev/null; then
        install_wheels numpy==1.26.4 scipy==1.13.1 scikit-learn==1.5.0
    fi
    case "$backend" in
        host) echo 'MRN_GCN_TORCH host (no Torch or CUDA installation)' ;;
        cpu) install_wheels 'torch==2.8.0+cpu' --extra-index-url https://download.pytorch.org/whl/cpu ;;
        cu128) install_wheels 'torch==2.8.0' ;;
    esac
    wheel="$backend"
fi

echo "MRN_GCN_PROBE device=$DEVICE python=$py"
"$py" -u - "$wheel" <<'PY'
import os, sys
import numpy, scipy, sklearn, torch
from baselines.common.inputs import Benchmark
from baselines.deep_learning.shared.mvd_hg.export_reference import prepare_compilers
from baselines.deep_learning.shared.mvd_hg.evaluation import score_fold

wheel, device = sys.argv[1], os.environ["DEVICE"]
if torch.__version__.split("+")[0] != "2.8.0":
    raise SystemExit(f"Expected torch 2.8.0, found {torch.__version__}.")
if (wheel == "cpu" and torch.version.cuda) or (wheel == "cu128" and torch.version.cuda != "12.8"):
    raise SystemExit(f"Unexpected torch backend {torch.__version__}, requested {wheel}.")
if device == "auto":
    device = "cuda" if torch.cuda.is_available() else "cpu"
if device.startswith("cuda") and not torch.cuda.is_available():
    raise SystemExit("CUDA unavailable. Check the driver and image or set DEVICE=cpu.")
x = torch.randn(4, 8, device=device, requires_grad=True)
idx = torch.tensor([0, 1, 1, 0], device=device)
out = x.new_zeros(2, 8).index_add_(0, idx, x)
out.square().mean().backward()
if x.grad is None or not torch.isfinite(x.grad).all() or not torch.count_nonzero(x.grad):
    raise RuntimeError("Gradient probe failed")
print("MRN_GCN_SETUP_OK", sys.executable, sys.version.split()[0], torch.__version__,
      numpy.__version__, scipy.__version__, sklearn.__version__, device)
PY
