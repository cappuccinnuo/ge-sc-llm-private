#!/usr/bin/env bash
# Prepare the faithful MANDO-HGT environment.
#
#   bash mandohgt/env/setup.sh [mando] [SOURCE_ENV] [TARGET_ENV]
#       default: clone the MANDO-LLM conda env (default `mando`) to `mandohgt` and add
#       what upstream needs (requirements-extras.txt). The original env is not changed.
#   bash mandohgt/env/setup.sh extras
#       add requirements-extras.txt to the currently active Python environment.
#   bash mandohgt/env/setup.sh cpu|cu111 [ENV_DIR]
#       a new uv venv (Python 3.8) from scratch; cpu is what CI and the cloud checks use.
#
# Needs the graphviz headers for pygraphviz (Ubuntu: sudo apt-get install -y
# build-essential libgraphviz-dev); cpu|cu111 also need uv (pip install uv).
# CUDA 11.1 builds do not run on Blackwell GPUs (RTX 50xx); see mandohgt/README.md.
set -euo pipefail
variant=${1:-mando}
here=$(cd "$(dirname "$0")" && pwd)

# Install the extras into the active interpreter without changing anything installed.
add_extras() {
  local constraints
  constraints=$(mktemp)
  python -m pip freeze --exclude-editable > "$constraints"
  python -m pip install -c "$constraints" -r "$here/requirements-extras.txt"
  rm -f "$constraints"
}

# The faithful stack: refuse an environment that cannot reproduce the authors' graphs.
check_stack() {
  python - <<'PY'
import sys
import dgl, networkx, slither, torch, torch_geometric, pygraphviz, solc, timebudget  # noqa: F401
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
import pkg_resources                 # importlib.metadata needs Python >= 3.8
version = lambda name: pkg_resources.get_distribution(name).version
found = {"python": sys.version.split()[0], "torch": torch.__version__, "dgl": dgl.__version__,
         "slither-analyzer": version("slither-analyzer"), "networkx": networkx.__version__,
         "torch-geometric": torch_geometric.__version__}
print(" | ".join(f"{k} {v}" for k, v in found.items()), "| cuda", torch.cuda.is_available())
problems = []
if sys.version_info[:2] not in ((3, 7), (3, 8)):
    problems.append("Python 3.7 or 3.8")
if not torch.__version__.startswith("1.8."):
    problems.append("torch 1.8.x")
if dgl.__version__ != "0.6.1":
    problems.append("DGL 0.6.1")
if found["slither-analyzer"] != "0.8.0":
    problems.append("slither-analyzer 0.8.0 (it builds the graphs)")
if int(networkx.__version__.split(".")[0]) >= 3:
    problems.append("networkx < 3 (upstream uses read_gpickle/write_gpickle)")
if problems:
    sys.exit("this environment cannot run upstream MANDO-HGT faithfully; needs " + ", ".join(problems))
PY
}

case "$variant" in
  mando)
    source_env=${2:-mando}
    target_env=${3:-mandohgt}
    command -v conda >/dev/null || { echo "conda not found (activate your conda base first)" >&2; exit 2; }
    if conda env list | awk '{print $1}' | grep -qx "$target_env"; then
      echo "conda env $target_env exists; adding extras to it"
    else
      conda create -y -n "$target_env" --clone "$source_env"
    fi
    # shellcheck disable=SC1091
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$target_env"
    add_extras
    check_stack
    echo "ready: conda activate $target_env"
    ;;
  extras)
    add_extras
    check_stack
    ;;
  cpu|cu111)
    env_dir=${2:-.venv-mandohgt}
    uv venv -p 3.8 "$env_dir"
    # shellcheck disable=SC1091
    source "$env_dir/bin/activate"
    uv pip install "setuptools<70" wheel pip
    if [ "$variant" = cpu ]; then
      uv pip install torch==1.8.1 dgl==0.6.1
      # torch-scatter / torch-sparse have no wheels for this stack on PyPI: built from source (~7 min)
      MAX_JOBS=${MAX_JOBS:-2} uv pip install --no-build-isolation torch-scatter==2.0.8 torch-sparse==0.6.11
    else
      uv pip install "torch==1.8.1+cu111" -f https://download.pytorch.org/whl/torch_stable.html
      uv pip install dgl-cu111==0.6.1 -f https://data.dgl.ai/wheels/repo.html
      uv pip install torch-scatter==2.0.8 torch-sparse==0.6.11 -f https://data.pyg.org/whl/torch-1.8.0+cu111.html
    fi
    uv pip install -r "$here/requirements-faithful.txt"
    check_stack
    echo "ready: source $env_dir/bin/activate"
    ;;
  *) echo "usage: $0 [mando [SOURCE_ENV] [TARGET_ENV]] | extras | cpu|cu111 [ENV_DIR]" >&2; exit 2 ;;
esac
