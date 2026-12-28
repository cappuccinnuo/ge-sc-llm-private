#!/usr/bin/env bash
# Standalone Linux/WSL setup. Supply MANDO_LLM_PYTHON to probe an existing environment.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
source "$here/env/runtime.sh"

fail() { echo "MANDO-LLM setup: $*" >&2; exit 2; }
[[ $# == 0 ]] || fail 'Use bash setup.sh with no positional arguments.'
[[ -f "$here/env/stage2_dgl.py" && -f "$TREE_SITTER_VENDOR_DIR/tree-sitter-solidity/src/parser.c" ]] ||
    fail 'Missing local DGL helper or Solidity grammar. Apply checkout.paths from README.md.'
command -v cc >/dev/null || fail 'A C compiler is required. Install build-essential on Ubuntu.'
device="${DEVICE:-auto}"
[[ "$device" =~ ^(cpu|auto|cuda(:[0-9]+)?)$ ]] || fail 'DEVICE must be cpu, auto, cuda or cuda:N.'
[[ "${SKIP_TOKENIZER:-0}" =~ ^[01]$ ]] || fail 'SKIP_TOKENIZER must be 0 or 1.'
# The shared probe recognizes auto and CUDA. runtime.sh hides CUDA for a CPU request.
if [[ "$device" == cpu ]]; then device=auto; fi

if [[ -z "${MANDO_LLM_PYTHON:-}" ]]; then
    command -v uv >/dev/null || fail 'Install uv or supply MANDO_LLM_PYTHON.'
    prefix="$MANDO_LLM_WORK/train-venv"
    marker="$prefix/.mando-llm-wheel"
    wheel="${TORCH_WHEEL:-auto}"
    if [[ -e "$marker" ]]; then
        previous="$(cat "$marker")"
        if [[ "$wheel" == auto ]]; then wheel="$previous"; fi
        [[ "$wheel" == "$previous" ]] || fail 'Use another MANDO_LLM_WORK to change the PyTorch build.'
    elif [[ -e "$prefix" ]]; then
        fail 'Unrecognized train-venv. Set MANDO_LLM_PYTHON for reuse or select another MANDO_LLM_WORK.'
    fi
    if [[ "$wheel" == auto ]]; then
        wheel=cpu
        if [[ "$device" == cuda* ]] || { [[ "${DEVICE:-auto}" == auto ]] && nvidia-smi -L 2>/dev/null | grep -q '^GPU '; }; then
            wheel=cu128
        fi
    fi
    case "$wheel" in
        cpu)
            [[ "$device" != cuda* ]] || fail 'A CUDA device needs TORCH_WHEEL=cu128 and a separate CUDA environment.'
            version=3.11
            ;;
        cu128)
            command -v curl >/dev/null || fail 'Install curl for the pinned CUDA graph core.'
            version=3.12
            ;;
        *) fail 'TORCH_WHEEL must be cpu, cu128 or auto.' ;;
    esac
    if [[ ! -e "$marker" ]]; then
        uv venv --python "$version" "$prefix"
        printf '%s\n' "$wheel" > "$marker"
    fi
    uv pip install --python "$python" --torch-backend "$wheel" \
        --only-binary :all: --require-hashes -r "$here/env/$wheel.lock"
    if [[ "$wheel" == cu128 ]]; then
        # Same verified DGL core as the repository's AutoDL experiments.
        # The helper checks its archive digest and omits optional torch ABI plugins.
        mando_llm_library_path
        STAGE2_PYPI="${STAGE2_PYPI:-https://pypi.org/simple}" \
        B2R_HOME="$MANDO_LLM_WORK" STAGE2_TRAIN_PREFIX="$prefix" \
            "$python" -u "$here/env/stage2_dgl.py" --core-only --device "$device"
    fi
fi

command -v "$python" >/dev/null || fail "No Python interpreter at $python."
"$python" -u - "$device" "$here" <<'PY'
import os
import runpy
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import torch
import dgl
from baselines.deep_learning.shared.mando_llm.runtime.hcg.cfg import builder
from baselines.deep_learning.shared.mando_llm.runtime.hcg.features import tokens
from baselines.deep_learning.shared.mando_llm.runtime.mando.models.model_hgt import HGTVulGraphClassifier, HGTVulNodeClassifier

runtime = runpy.run_path(str(Path(sys.argv[2]) / "env/stage2_dgl.py"))
request = sys.argv[1]
if request == "auto" and (os.environ.get("DEVICE") == "cpu" or not torch.version.cuda):
    runtime["graph_test"](torch, dgl, "cpu")
    print("DGL_CPU_OK forward + backward", "torch", torch.__version__, "DGL", dgl.__version__)
else:
    runtime["probe"](request != "auto", "cuda:0" if request == "cuda" else request)
print("Python", sys.version.split()[0], "tree-sitter", version("tree-sitter"),
      "transformers", version("transformers"), "tokenizers", version("tokenizers"))
builder._check_builder()
with tempfile.TemporaryDirectory() as temp:
    sample = Path(temp) / "Sample.sol"
    sample.write_text("contract Sample {\n uint x;\n function set(uint n) public {\n x = n;\n }\n}\n")
    graph = builder.build_contract(sample)
    if not graph.number_of_nodes() or not graph.number_of_edges():
        raise RuntimeError("The vendored Solidity grammar produced an empty graph")
    print("MANDO_LLM_GRAPH_OK", graph.number_of_nodes(), graph.number_of_edges())
    if os.environ.get("SKIP_TOKENIZER") == "1":
        print("Tokenizer download deferred to graph preparation.")
    else:
        tokens.add_tokens(graph, tokens.load_tokenizer())
        if any(data["token"].shape != (512,) for _, data in graph.nodes(data=True)):
            raise RuntimeError("Unexpected tokenizer feature width")
        print("MANDO_LLM_TOKENIZER_OK", tokens.TOKENIZER, tokens.REVISION)
PY
echo "MANDO_LLM_SETUP_OK $python"
