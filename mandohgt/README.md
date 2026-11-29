# mandohgt — faithful MANDO-HGT reproduction

Reproduces MANDO-HGT ([Nguyen et al., MSR 2023](https://github.com/MANDO-Project/ge-sc-transformer))
on the source-code track, from the authors' released code and Solidity sources, with
their graphs rebuilt and checked against what they released. This is the baseline for
the MANDO-HGT migration. The new graph construction will be a separate package built
on these graphs, and it does not modify this one.

```
upstream sources (pinned) ──► fetch ──► build (upstream generators, unmodified) ──► verify
                                                │
                                                └──► train (upstream protocol) ──► report
```

| Module | Role |
|---|---|
| `config.py` | pins: upstream commit, categories, compiler builds and hashes, the authors' compiler set |
| `sources.py` | sparse checkout of the pinned commit (data + Solidity sources, 1.9 GB); compiler store; vendored-code check |
| `graphs.py` | run directory in upstream's layout; graph build with upstream's generators; verification |
| `training.py` | upstream's line-level script as released; its contract-level loop for source code; reports |
| `upstream/` | the authors' code, verbatim (`UPSTREAM.md`: provenance, blob ids, known defects) |
| `env/` | faithful environment (Python 3.8, torch 1.8.1, DGL 0.6.1, Slither 0.8.0) |

## Running it

```bash
bash mandohgt/env/setup.sh cpu            # or: cu111 (CUDA 11.1 GPUs up to Ampere, e.g. RTX 3050)
source .venv-mandohgt/bin/activate
python -m mandohgt fetch                  # ~1 min; pinned checkout + 20 compilers (SHA-256 checked)
python -m mandohgt build                  # all 7 categories x {line, contract} x {cfg, cg, cfg_cg}
python -m mandohgt verify                 # must print "all checks passed"
python -m mandohgt train                  # paper protocol: line 100 epochs, contract 50, 20 runs each
python -m mandohgt report                 # paper-protocol runs vs Tables II and III
python -m mandohgt report --all           # every run directory and its run counts
```

Add `--labels category` to `build`, `verify`, `train` and `report` for category-filtered
labels (see "Labels"). The default, `authors`, is the faithful baseline.

`MANDOHGT_WORK` moves the work area (default `data/mandohgt/`). Build and train can be
interrupted and re-run. `train --epochs 2 --repeat 1 --categories denial_of_service` is a
quick smoke run (about 15 s).

Measured on 2 CPU cores:

| Step | Time |
|---|---|
| `fetch` | about 1 min |
| `build` (all seven categories, in parallel) | about 25 min |
| `verify` | 6 s |
| one line-level run (100 epochs) | about 4 min |
| one contract-level run (50 epochs) | about 1 min |

The full protocol (7 × 20 runs per level) therefore takes about 12 hours on CPU. A CUDA 11.1
GPU is much faster. To build or train several categories in parallel, run one process
per category; they can share the work area.

**Reusing an existing CUDA 11.1 environment.** An environment with Python 3.7 or 3.8,
torch 1.8.x+cu111, DGL 0.6.1, Slither 0.8.0 and networkx < 3 can be used instead of
`setup.sh` (for example the MANDO-LLM `mando` env from the RTX 3050). Clone it first, so
the original stays untouched. Add only what upstream imports and such an env may lack,
not `requirements-faithful.txt`, which would downgrade its pins:

```bash
conda create -n mandohgt --clone mando && conda activate mandohgt
sudo apt-get install -y libgraphviz-dev
pip install pygraphviz==1.7 py-solc==3.2.0 timebudget==0.7.1 tabulate tqdm pandas matplotlib
python -c "import torch, dgl, torch_geometric, slither, networkx, pygraphviz, solc, timebudget; print(torch.__version__, dgl.__version__, networkx.__version__)"
```

Different minor versions (for example torch-geometric 1.7.2, networkx 2.6.3) are fine as
long as `verify` passes, because it checks the graphs against the authors' evidence.

**The RTX 5080 cannot run the faithful environment.** Blackwell needs CUDA 12.8 or newer,
and torch 1.8.1 / DGL 0.6.1 exist only for CUDA 11.1 or older. Run the faithful baseline
on CPU or on a CUDA 11.1 GPU (RTX 3050). Moving the model to the 5080 stack is a separate
step, and it is checked against these numbers.

## What was verified

The rebuilt graphs were checked against the two kinds of evidence the authors released:

* **Node-embedding matrices.** Upstream ships GAE/LINE/node2vec matrices for each
  category graph, and each matrix has one row per node of the authors' graph. Every
  rebuilt graph has exactly that many nodes: 7 categories, line and contract level,
  cfg / cg / cfg_cg.
* **Released graphs.** The denial-of-service line-level graphs were released by mistake
  as `*_compressed_graphs.gpickle copy`. The rebuild has the same nodes with all their
  attributes (including the 7,339 vulnerability labels) and the same edges. Only the
  node numbering differs (see "File order").

The vendored code is checked byte for byte against the pinned commit (`tests/mandohgt`).

## Paper versus released code

The paper is Nguyen et al., MSR 2023, Sections IV.D and V. Where the paper and the
released scripts disagree, `mandohgt` follows the paper, because the paper's numbers are
the comparison target.

| Setting | Paper | Released code | `mandohgt` |
|---|---|---|---|
| Data (Table I) | 846 contracts, 423 buggy, 1:1 clean | `clean_<n>_buggy_curated_0` sets | same sets; 846/846 compile |
| Model | 2 HGT layers, 8 heads, 128 hidden, MLP + softmax | `HGTVul*Classifier` defaults (2, 8, 128) | upstream model, unchanged |
| Node features | one-hot node type (main MANDO-HGT setting) | `nodetype` | `nodetype` |
| Line-level epochs | loss plateaus after 100 | 50 in the README's inspection command | **100** |
| Line-level learning rate | 0.0002 → 0.005 | Adam 0.0002, one-cycle to 0.005 | same |
| Contract-level epochs | 50 | 50 | 50 |
| Contract-level learning rate | 0.0005 → 0.01 | `graph_classifier.py`: 0.0005 → 0.01; `experiments/graph_classification.py`: 0.0002 → 0.005 | **0.0005 → 0.01** |
| Split | 70/30 train/test, proportion of buggy nodes kept | 70/30 per file, per source (SolidiFI / curated) | same |
| Runs | 20 random seeds, average reported, t-tests | `get_avg_results` averages the best half of the runs | mean over all runs; the best-half statistic is shown separately |
| Metric | Buggy-F1 (macro-F1 "very close", not shown) | classification report | buggy F1 and macro F1 |

`report` puts the paper's MANDO-HGT one-hot values (Tables II and III) next to each
category. As a check, 3 contract-level runs for denial of service give 90.15 ± 3.19
against the paper's 89.33.

**Open: the contracts used at line level.** The paper says clean contracts are mixed with
the buggy ones at 1:1 for the experiments. Upstream's line-level script, the README
example commands, and the released line-level embedding matrices
(`*_cfg_cg_buggy_curated.pkl`) all use only the 423 buggy contracts (`buggy_curated`).
`mandohgt` follows the code. A 1:1 mix would add clean contracts whose nodes are all
labelled 0, which makes the line-level task easier. The graphs for that variant are
already built (the contract-level sets carry the same node labels), so it can be run
if needed.

## Findings and decisions

**The source-code graphs were never released.** Upstream's `.gitignore` excludes `*.gpickle`
and `*.json`. The inspection scripts need `<category>/buggy_curated/cfg_cg_compressed_graphs.gpickle`,
and those files are missing from the repository, so the graphs must be rebuilt.

**Compiler set.** Upstream compiles each contract with the first `x.y.z` in its pragma
from `.solc-select/artifacts/solc-<v>` and falls back to 0.4.25 when that file is
missing. The authors' graphs are reproduced only if **0.4.10, 0.4.11, 0.4.13, 0.4.16, 0.4.18
and 0.4.20 are not installed**:

* Installing 0.4.11 makes one 2,469-line contract fail to compile (it uses `view`);
  its line-level graph then falls short by 3,068 nodes.
* With 0.4.10 installed, upstream's CFG builder crashes (a node without source lines).
* The other four versions each make one to three clean contracts fail.

Versions below 0.4.10 have no native Linux build and fall back to 0.4.25, as they did
for the authors. With this set, every contract compiles: line level 423/423, contract
level 846/846.

**Label source.** Each category is labelled from its own SolidiFI `vulnerabilities.json`
plus the SmartBugs-curated one. The generators' `__main__` blocks hard-code the reentrancy
file for every category. The per-category files are the ones that reproduce the released
labels.

**Labels: upstream does not filter by category.** `get_vulnerabilities` keeps the last
entry whose `name` matches the contract. No step checks the category:
`get_vulnerabilities_of_node_by_source_code_line` copies every vulnerability whose lines
touch a node, and `get_node_label` sets target 1 for any vulnerability. Measured on the
data, the effect is limited to one contract:

* Only one SmartBugs name occurs twice, `0x627fa62c…`. It appears as reentrancy at line 94
  and as unchecked low-level calls at line 44.
* In the reentrancy sets, the last entry (line 44) wins. That gives 5 false-positive
  nodes, and the 6 nodes on line 94 are missed. That is out of 11,238 labelled nodes in
  both the line-level and the contract-level sets.
* In the unchecked-low-level-calls sets, the last entry is its own category, so the
  labels are right.
* No other contract in any set carries a label of another category, and no clean
  contract carries any label.

`--labels authors` (the default) keeps this behaviour, because it produced the paper's
numbers. `--labels category` gives each contract one entry with all of its vulnerabilities
in the set's category, without changing upstream code. It reproduces the same node counts,
and `verify` checks that it contains no other category. Use `category` labels for the
baseline and for every new method alike when comparing methods.

**Run isolation.** Each configuration trains in its own `runs/<id>/` directory. The id
covers the level, label policy, epochs, learning rates, seed and fixed protocol
constants, so smoke runs and runs under other settings are never counted toward
another configuration. `run.json` records the SHA-256 of each category's graph. If the
graph changes after runs exist, `train` refuses to continue that category.

**File order.** Upstream builds graphs in `os.listdir` order, which depends on the
authors' file system and cannot be recovered. Builds here use sorted order. This changes
only the node numbering, not the graph content. The line-level training split also uses
`os.listdir` order with `torch.randperm`, so splits are machine-dependent even with a
fixed seed. That is upstream behaviour, and it is kept.

**Contract level.** The released `experiments/graph_classification.py` is configured for
bytecode, and the source-code `graph_labels.json` were never released. `training.py`
restates its loop for the source-code sets with upstream's own `nodetype()` and
`train()`. The targets are 1 for the category's `buggy_curated` contracts and 0 for the
clean ones (`graphs.contract_labels`). As upstream does, the split is an unseeded
`train_test_split` with 70/30.

**Reported statistic.** Upstream's result tables (`get_avg_results`) average the best half
of the runs. `report` prints both the mean over all runs and that statistic, labelled
separately. Use the mean over all runs for comparisons.

**Environment.** uv has no Python 3.7 build, so Python 3.8 is used (upstream says 3.7.12).
torch 1.8.1, DGL 0.6.1, PyG 2.0.1 and Slither 0.8.0 all support 3.8. Other changes:

* the conflicting torch pin is dropped;
* `timebudget` is added;
* pandas, matplotlib and Pillow are pinned to the last versions that work with numpy 1.20.

torch-scatter and torch-sparse are built from source on CPU (about 7 minutes).

## Layout of the work area

```
data/mandohgt/
  upstream/   pinned sparse checkout (data/, experiments/ge-sc-data/source_code/)
  solc/       compiler store (the authors' set)
  graphs/<labels>/   cwd for the generators: .solc-select/artifacts, data -> ../../upstream/data,
              experiments/ge-sc-data/source_code/<category>/<set>/{*.sol links, *_compressed_graphs.gpickle,
              graph_labels.json (contract level), manifest.json, build.log}
  runs/<id>/  one training configuration: run.json, experiments/ge-sc-data -> graphs/<labels>,
              experiments/logs/ (upstream's test_report.json per category), experiments/models/
```
