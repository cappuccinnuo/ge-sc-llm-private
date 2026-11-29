#!/usr/bin/env bash
# Create the faithful MANDO-HGT environment.
#   bash mandohgt/env/setup.sh cpu   [ENV_DIR]   # verified (cloud, CI)
#   bash mandohgt/env/setup.sh cu111 [ENV_DIR]   # CUDA 11.1 GPUs up to Ampere (e.g. RTX 3050/3080)
# Needs: uv (pip install uv), a C++ compiler, and the graphviz headers
# (Ubuntu: sudo apt-get install -y build-essential libgraphviz-dev).
# CUDA 11.1 builds do not run on Blackwell GPUs (RTX 50xx); see mandohgt/README.md.
set -euo pipefail
variant=${1:-cpu}
env_dir=${2:-.venv-mandohgt}
here=$(cd "$(dirname "$0")" && pwd)

uv venv -p 3.8 "$env_dir"
# shellcheck disable=SC1091
source "$env_dir/bin/activate"
uv pip install "setuptools<70" wheel
case "$variant" in
  cpu)
    uv pip install torch==1.8.1 dgl==0.6.1
    # torch-scatter / torch-sparse have no wheels for this stack on PyPI: built from source (~7 min)
    MAX_JOBS=${MAX_JOBS:-2} uv pip install --no-build-isolation torch-scatter==2.0.8 torch-sparse==0.6.11
    ;;
  cu111)
    uv pip install "torch==1.8.1+cu111" -f https://download.pytorch.org/whl/torch_stable.html
    uv pip install dgl-cu111==0.6.1 -f https://data.dgl.ai/wheels/repo.html
    uv pip install torch-scatter==2.0.8 torch-sparse==0.6.11 -f https://data.pyg.org/whl/torch-1.8.0+cu111.html
    ;;
  *) echo "usage: $0 cpu|cu111 [ENV_DIR]" >&2; exit 2 ;;
esac
uv pip install -r "$here/requirements-faithful.txt"
python -c "import torch, dgl, torch_scatter, torch_sparse, slither; print('torch', torch.__version__, '| dgl', dgl.__version__, '| cuda', torch.cuda.is_available())"
