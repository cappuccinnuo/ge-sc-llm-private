# MANDO-LLM with data-flow and semantic enhancements

Smart-contract vulnerability detection with heterogeneous graph transformers (HGT),
extending [MANDO-LLM](https://github.com/MANDO-Project/ge-sc-llm). Every stage is rebuilt
from the raw Solidity sources, so all graphs, features and model weights can be
regenerated on a new machine. Each stage reads only the outputs of the stages before it,
and refuses outputs that were built from different inputs.

```
Solidity sources ──► hcg ──► dfg ──► nodesem ──► (training)
                      │       │  └──► edgesem ──► (training)
                      │       └──────────────────► combined (DFG + NodeSem + EdgeSem = FULL, vs G0)
                      │       └──► dfg train  (DFG profiles; G0 = MANDO-LLM baseline)
                      ├──► mando classifiers (upstream baseline on the rebuilt graphs)
                      └──► benchmark (baseline end to end: contract + line level, two-phase
                                      detector, source lines; vs. the paper's tables)
```

| Stage | What it adds | Output |
|---|---|---|
| [`hcg`](hcg/README.md) | contract graphs (CFG + call graph) in the authors' format, labels, CodeT5+ tokens; checked against the authors' released graphs | `data/hcg/` |
| [`dfg`](dfg/README.md) | data-flow layers L1 def-use, L2 state reads/writes, L3 environment flow; grouped nested CV training | `data/dfg/`, `runs/dfg/` |
| [`nodesem`](nodesem/README.md) | node semantics: code/context encoders, static facts, LLM descriptions (Qwen2.5-Coder) distilled into a student | `data/nodesem/`, `runs/nodesem/` |
| [`edgesem`](edgesem/README.md) | edge semantics: MOD_APPLY / CALL_SITE / GUARDS relations, 74-bit edge attributes, edge-aware HGT | `data/edgesem/`, `runs/edgesem/` |
| [`combined`](combined/README.md) | the proposed method: DFG G3R + NodeSem S6 + EdgeSem G4R-AC in one model (benchmark profile FULL), compared with G0 over seeds | `runs/method/` |
| [`mando`](mando/README.md) | the upstream MANDO-LLM baseline: HGT models, tree-sitter graph construction, trainers, inference | — |
| [`benchmark`](benchmark/README.md) | the baseline from source to final detection under the paper's and the grouped protocol, scored on nodes and source lines and set against the paper's Tables 3 and 5 | `runs/benchmark/` |
| [`mandohgt`](mandohgt/README.md) | faithful MANDO-HGT (MSR 2023) reproduction: the authors' code, verbatim, rebuilding their source-code graphs with Slither 0.8.0 (checked against their released evidence), and their training protocol; baseline for the MANDO-HGT migration | `data/mandohgt/` |

## Layout

```
hcg/ dfg/ nodesem/ edgesem/   pipeline stages (each: README, CLI `python -m <stage>`, layered subpackages)
combined/                     the proposed method: the three enhancements in one model, FULL vs G0
mando/                        upstream MANDO-LLM baseline (models/, graphs/, classifiers, inference)
benchmark/                    end-to-end evaluation of the pipeline against the paper
compile_repair/               compile-repair subsystem (in development)
mandohgt/                     faithful MANDO-HGT reproduction (own environment: mandohgt/env/setup.sh)
tests/                        per-package tests: hcg/ dfg/ nodesem/ edgesem/ combined/ mando/ benchmark/ (+ reference data)
data/upstream_mando_llm/      the authors' released graphs (reference for hcg)
experiments/ge-sc-data/       Dataset A Solidity sources (Dataset B: hcg/datasets/dataset_b.json -> data/corpus/B)
docker/                       GPU image, environment check and smoke run (RTX 5080 / WSL2)
docs/                         migration_5080.md (rebuild log), history/ (earlier handovers and archives)
.github/workflows/            CI: unit tests + every category end to end on CPU
```

Generated data goes to `data/` and training runs to `runs/` (both git-ignored).

## Setup

* **GPU (RTX 5080, WSL2):** one Docker image based on an NVIDIA DGL container
  (default 25.05: CUDA 12.9, DGL 2.5, Python 3.12); see [`docker/README.md`](docker/README.md)
  for prerequisites, the environment check, the smoke run and the full run.
* **CPU (as in CI):** Python 3.11 with `torch==2.2.1` (CPU wheel), `dgl==2.1.0` and
  `numpy<2`, then `pip install -r requirements.txt` (plus llama-cpp-python for
  `nodesem describe`, see the end of `requirements.txt`).

`requirements.txt` holds every pin on top of PyTorch + DGL for both. A C compiler is
needed once to build the tree-sitter grammar.

## Running everything

```bash
python -m hcg fetch                       # pinned SmartBugs-curated + SolidiFI, and the 4 pinned models (verified)
python -m hcg build                       # 7 categories, with tokens
python -m hcg fetch --dataset B && python -m hcg build --dataset B   # Dataset B (hcg/README.md)
python -m dfg build
python -m dfg train --out runs/dfg/all && python -m dfg report runs/dfg/all

python -m nodesem analyze && python -m nodesem encode
python -m nodesem describe && python -m nodesem encode --teacher
python -m nodesem train --out runs/nodesem/all && python -m nodesem report runs/nodesem/all

python -m edgesem build
python -m edgesem train --out runs/edgesem/all && python -m edgesem report runs/edgesem/all

python -m benchmark run --out runs/benchmark/full     # baseline end to end vs. the paper
```

Training commands use the GPU when available (`--device`), resume interrupted runs and
accept `--categories`, `--tasks`, `--folds` and `--seed`; the stage READMEs list the
rest. The upstream baseline runs as `python -m mando.graph_classifier` /
`python -m mando.node_classifier` (see `mando/README.md`).

## Verification

`python -m pytest tests/<stage>/test_units.py` runs without data. The
`tests/<stage>/test_dataset_a.py` suites (need `$MANDO_DATA_DIR`) rebuild each category
and check it against the authors' graphs, the pre-restructure code and the sealed
evidence of the earlier experiments; CI runs them for all seven categories.

Code and artifacts removed during the restructure are kept on the branches
`archive/pre-restructure-2026-11-15` and `archive/pre-root-tidy-2026-11-16`.
