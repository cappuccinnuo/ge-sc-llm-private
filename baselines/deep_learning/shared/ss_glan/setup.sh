#!/usr/bin/env bash
# Called by run.sh, after verifying the vendored sources.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
[[ $# == 0 ]] || { echo "Use bash run.sh setup with no arguments." >&2; exit 2; }
work="${SS_GLAN_WORK:-$PWD/runs/ss_glan}"
mkdir -p "$work"
python="${SS_GLAN_PYTHON:-$work/train-venv/bin/python}"
ref="${SS_GLAN_REF_PYTHON:-$work/reference-venv/bin/python}"
for cmd in git curl; do
    command -v "$cmd" >/dev/null || { echo "Install $cmd." >&2; exit 2; }
done
if [[ -z "${SS_GLAN_PYTHON:-}" || -z "${SS_GLAN_REF_PYTHON:-}" ]]; then
    command -v uv >/dev/null || { echo "Install uv for managed setup." >&2; exit 2; }
fi
if [[ -z "${SS_GLAN_REF_PYTHON:-}" ]]; then
    command -v cc >/dev/null || { echo "Install a C compiler for pysha3." >&2; exit 2; }
    if [[ ! -x "$ref" ]]; then uv venv --python 3.8 "$work/reference-venv"; fi
    uv pip install --python "$ref" -r "$here/reference-requirements.txt"
fi
if [[ -z "${SS_GLAN_PYTHON:-}" ]]; then
    wheel="${TORCH_WHEEL:-auto}"
    marker="$work/train-venv/.ss-glan-backend"
    if [[ -f "$marker" ]]; then
        prior="$(cat "$marker")"
        if [[ "$wheel" == auto ]]; then wheel="$prior"; fi
        [[ "$wheel" == "$prior" ]] || { echo "Use another SS_GLAN_WORK to change Torch backend." >&2; exit 2; }
    fi
    if [[ "$wheel" == auto ]]; then
        wheel=cpu
        if [[ "${DEVICE:-auto}" == cuda* ]] || { [[ "${DEVICE:-auto}" == auto ]] && nvidia-smi -L 2>/dev/null | grep -q '^GPU '; }; then
            wheel=cu128
        fi
    fi
    [[ "$wheel" == cpu || "$wheel" == cu128 ]] || { echo "Use TORCH_WHEEL=auto, cpu or cu128." >&2; exit 2; }
    if [[ ! -x "$python" ]]; then uv venv --python 3.12 "$work/train-venv"; fi
    uv pip install --python "$python" --torch-backend "$wheel" -r "$here/requirements.txt"
    printf '%s\n' "$wheel" > "$marker"
fi

"$ref" - <<'PY'
from importlib.metadata import version
from baselines.deep_learning.shared.ss_glan.upstream.preprocess import CallGraphGenerator, ControlFlowGraphGenerator
from mandohgt import b2r_parser
for name, pin in [("slither-analyzer", "0.8.0"), ("crytic-compile", "0.2.0"), ("networkx", "2.6.3")]:
    if version(name) != pin:
        raise SystemExit(f"Expected {name}=={pin}")
print("SS_GLAN_REFERENCE_OK")
PY
"$python" - <<'PY'
import os
import torch
import transformers
from baselines.deep_learning.shared.ss_glan.__main__ import device_for
from baselines.deep_learning.shared.ss_glan.learning import GraphBatch, GATConv
from baselines.deep_learning.shared.ss_glan.features import syntax_table
device = device_for(os.environ.get("DEVICE", "auto"))
g = GraphBatch([2], torch.tensor([[0, 1, 0], [0, 1, 1]], device=device))
x = torch.randn(2, 600, requires_grad=True, device=device)
model = GATConv(600, 600, 2).to(device)
model(g, x).square().mean().backward()
if not torch.isfinite(x.grad).all():
    raise RuntimeError("GAT gradient probe failed")
print("SS_GLAN_SETUP_OK", "torch", torch.__version__, "transformers", transformers.__version__,
      device, "syntax types", len(syntax_table()))
PY
