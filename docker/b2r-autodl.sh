#!/usr/bin/env bash
# Sourced by the contract launcher. The installer puts both prefixes beside the checkout.
autodl_root=${B2R_HOME:-/root/autodl-tmp/b2r4090}
autodl_root=$(cd "$autodl_root" && pwd -P)
autodl_train="$autodl_root/train"
export PYTHONNOUSERSITE=1 DGLBACKEND=pytorch
unset PYTHONPATH PYTHONHOME

# PyG 2.0.1's CPU-only extensions choose the .so suffix at import time.
build_cpu() (
    local prefix="$autodl_root/build"
    export PATH="$prefix/bin:$PATH" LD_LIBRARY_PATH="$prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export CUDA_VISIBLE_DEVICES=-1
    exec "$prefix/bin/python" "$@"
)

gpu() (
    local prefix="$autodl_train" lib
    local libs="$prefix/lib"
    for lib in "$prefix"/lib/python3.*/site-packages/nvidia/*/lib; do
        if [[ -d $lib ]]; then libs="$lib:$libs"; fi
    done
    export LD_LIBRARY_PATH="$libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export PATH="$prefix/bin:$PATH" NVIDIA_TF32_OVERRIDE=0 TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0
    [[ $1 == python ]] || { echo "AutoDL expects a Python entry point." >&2; exit 2; }
    shift
    exec "$prefix/bin/python" "$@"
)

check_autodl_build() {
    build_cpu - <<'PY'
import sys
from importlib.metadata import version
import slither, torch, torch_geometric, torch_sparse, torch_scatter, pygraphviz
from mandohgt.sources import vendored_code_matches
if sys.version_info[:2] != (3, 8) or torch.cuda.is_available():
    raise SystemExit("Expected the Python 3.8 CPU build environment")
for package, expected in [("slither-analyzer", "0.8.0"), ("crytic-compile", "0.2.0"), ("networkx", "2.5.1")]:
    if version(package) != expected:
        raise SystemExit(f"{package} must be {expected}, got {version(package)}")
if vendored_code_matches():
    raise SystemExit("Vendored build code differs")
print("BUILD_PASS", sys.version.split()[0], version("slither-analyzer"), version("crytic-compile"))
PY
}

# Retain the pinned Stage 1 check for the original reproduction commands.
check_autodl() {
    check_autodl_build
    gpu python docker/check_env.py --hgt-only --rtx4090
    gpu python -c 'from torch_geometric.nn import MetaPath2Vec; from semgraph import b2r_contract'
}
