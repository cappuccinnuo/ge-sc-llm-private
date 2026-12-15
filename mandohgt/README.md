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
| `training.py` | upstream's line-level script as released; its contract-level loop for source code; run identity; reports |
| `schedule.py` | task-level parallel training of paired runs: N processes share one GPU, each repeat recorded on its own; results equal sequential training's (`semgraph check-parallel`) |
| `models.py` | contract-level model variants: upstream's released classifier, or the same with gradient-preserving pooling |
| `dataset_b.py` | Dataset B: its compiled view in upstream's set layout, labels, exclusions |
| `solc_releases.py` | every native solc release from 0.4.10 with its SHA-256 (Dataset B's compilers) |
| `upstream/` | the authors' code, verbatim (`UPSTREAM.md`: provenance, blob ids, known defects) |
| `env/` | environment: a clone of the MANDO-LLM `mando` conda env plus extras (default), or a new venv |

## Running it

```bash
sudo apt-get install -y build-essential libgraphviz-dev   # once, for pygraphviz
bash mandohgt/env/setup.sh                # clones the conda env `mando` to `mandohgt`, adds the extras
conda activate mandohgt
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

**Environment.** The default is the MANDO-LLM `mando` conda env used on the RTX 3050
(Python 3.7.12, torch 1.8.1+cu111, DGL 0.6.1, Slither 0.8.0, networkx 2.6.3,
torch-geometric 1.7.2), the same stack the authors used. `setup.sh` clones it to
`mandohgt`, so `mando` itself is not changed. It then installs `env/requirements-extras.txt`
(pygraphviz and py-solc, which MANDO-LLM never needed), using the env's current versions
as constraints, so no installed package changes. Last, it refuses an env that cannot
reproduce the authors' graphs. Other forms:

* `setup.sh mando OTHER_ENV NEW_NAME`: clone a different source env.
* `setup.sh extras`: add the extras to the active env.
* `setup.sh cpu` or `setup.sh cu111`: a new Python 3.8 venv (`cpu` is what the cloud checks use).

**The RTX 5080 cannot run the faithful environment.** Blackwell needs CUDA 12.8 or newer,
and torch 1.8.1 / DGL 0.6.1 exist only for CUDA 11.1 or older. Run the faithful baseline
on CPU or on a CUDA 11.1 GPU (RTX 3050). Moving the model to the 5080 stack is a separate
step, and it is checked against these numbers.

## Paired runs: recorded splits, file batching

Comparing graph constructions requires the same test files for every variant. Upstream draws a new split in every run (`torch.randperm` at line level, an unseeded `train_test_split` at contract level), so its runs cannot be paired. Three options switch a run to `mandohgt`'s paired path. It uses upstream's models, optimiser, schedule and loss unchanged:

* `--split fixed|grouped` (`splits.py`): splits drawn once per (dataset, protocol, level, category, repeat) and stored in `<work>/splits/`. Every result records the split's digest.
  * `fixed` follows upstream's rules: line level 70/30 per stratum, contract level 70/30.
  * `grouped` (Dataset B) keeps each DAppSCAN project, and each set of identical files, on one side of the split.
* `--batch-files N` (`batching.py`): train and score in batches of N whole files.
  * The batch losses add up to the whole-graph loss, and Adam and the one-cycle schedule step once per epoch.
  * Files share no edges and HGT normalises per node, so the result equals whole-graph training up to rounding and dropout masks.
  * `python -m mandohgt check-batching --batch-files N` is the gate. On Dataset A reentrancy (2026-12-02) the largest logit difference was 5e-7 and the largest gradient difference 2e-6 of the largest gradient.
* `--reflect directional`: reverse edges get their own relation `rev_<type>`. Upstream's `reflect_graph` merges both directions whenever source and target node types are equal.
* `--readout aligned` (contract level): the pooled embedding averages only the nodes that are also V0's, leaving out the auxiliary nodes of graph variants (`config.AUXILIARY_NODE_TYPES`); they still pass messages. Upstream's `all` averages every node. Ignored at line level.

These settings enter the run id only when set, so the ids of earlier runs are unchanged. Batching and directional reflection require a recorded split. `semgraph` uses this path to train its graph variants (`semgraph/README.md`).

## Dataset B

`--dataset B` runs the same pipeline on MANDO-LLM's DAppSCAN-based Dataset B
(`hcg/datasets/dataset_b.json`), read through its compiled view (`hcg/compiled`):
every file repaired to compile with every line at its original number, so the
original line labels apply unchanged. 1,133 of its 1,190 distinct files are kept;
57 are left out with their reasons (`hcg/compiled/REPAIR_REPORT.md`).

```bash
python -m mandohgt fetch --dataset B          # + every native solc release, Dataset B's pinned sources
python -m mandohgt build --dataset B --labels category
python -m mandohgt verify --dataset B --labels category
python -m mandohgt train --dataset B --labels category      # runs under runs/B-<level>-...
```

`$MANDO_DATA_DIR` (default `<repo>/data`) holds the pinned sources, as for `hcg`.

* **Sets** (upstream's names, so the scripts run unmodified): `buggy_curated` = the
  buggy rows (DAppSCAN + SolidiFI), line level; `curated` = the DAppSCAN buggy rows,
  the stratum upstream's line-level split keeps apart (SmartBugs curated in A);
  `clean_<n>_buggy_curated_0` = every kept row, contract level.
* **Compilers**: every native release from 0.4.10 (`solc_releases.py`), so
  upstream's rule always finds the release a pragma names. Dataset A keeps the
  authors' set.
* **Labels**: `category` only, the lines each source labels for the category.
* **`verify`** has no released graphs to compare with. It checks that every file of a
  set has nodes, that labels are of the category only, that no clean file has a
  labelled node, that no node lying only on the imported-code line is labelled, and
  that contract targets match the composition. It lists buggy files with no labelled
  node: a label on lines no node covers (one file, a struct field).
* **Splits**: upstream's random 70/30 file split, as for A. It does not keep a
  DAppSCAN project on one side; the grouped protocol is separate work.

Built and verified (cloud, 2 cores):

| Category | line: files / nodes / labelled | contract: files / nodes |
|---|---|---|
| access control | 108 / 59,937 / 8,087 | 222 / 112,461 |
| arithmetic | 170 / 91,789 / 11,360 | 337 / 192,518 |
| denial of service | 141 / 91,750 / 10,184 | 284 / 171,830 |
| front running | 118 / 70,508 / 20,875 | 232 / 142,655 |
| reentrancy | 149 / 105,301 / 15,002 | 301 / 178,570 |
| time manipulation | 80 / 38,065 / 10,112 | 161 / 84,887 |
| unchecked low-level calls | 115 / 60,085 / 5,964 | 223 / 119,935 |

**Graph size.** The graphs are 2-5 times Dataset A's (time manipulation 16,765 /
28,806 nodes in A). 65-74% of DAppSCAN nodes come from imported code, which the
compiled view puts in the file (Dataset A's contracts carry their libraries in the
file too). Upstream trains on the whole graph at once; measured peak memory is about
0.1 MB per node (3.9 GB for time manipulation's line level on CPU), so most
categories need more than a 4 GB GPU, and the largest contract-level graphs (170-190k
nodes) about 16 GB. Leaving out the contracts declared only in imported code (their
inherited copies stay) halves the graphs (time manipulation contract level 46,159,
access control 52,790); that is a graph-construction choice, not made here.

Smoke runs (2 epochs, 1-2 repeats) completed at both levels: line level on time
manipulation, contract level on a 60-contract subset of it (the full contract-level
graph needs more than the cloud machine's 8 GB).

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
| Line-level learning rate | 0.0002 → 0.005 | Adam 0.0002, one-cycle to 0.005; effective 0.0002 → 0.005 → 2e-8 | same |
| Contract-level epochs | 50 | 50 | 50 |
| Contract-level learning rate | 0.0005 → 0.01 | `graph_classifier.py`: Adam 0.0005, one-cycle to 0.01 (effective 0.0004 → 0.01 → 4e-8); `experiments/graph_classification.py`: 0.0002 → 0.005 | **as `graph_classifier.py`** |
| Split | 70/30 train/test, proportion of buggy nodes kept | 70/30 per file, per source (SolidiFI / curated) | same |
| Runs | 20 random seeds, average reported, t-tests | `get_avg_results` averages the best half of the runs | mean over all runs; the best-half statistic is shown separately |
| Metric | Buggy-F1 (macro-F1 "very close", not shown) | classification report | buggy F1 and macro F1 |

**Effective one-cycle schedule.** torch's `OneCycleLR` replaces the Adam learning rate.
With its defaults (`div_factor` 25, `final_div_factor` 10⁴, 30% warm-up, cosine) a run
starts at `max_lr`/25, peaks at `max_lr`, and ends at `max_lr`/25/10⁴. At line level the
start, 0.0002, equals the paper's. At contract level the start is 0.0004, not the
paper's "0.0005": the paper names the Adam argument, and the authors' own trainer
(`graph_classifier.py`) runs exactly 0.0004 → 0.01 → 4e-8. `mandohgt` keeps the authors'
calls. `config.effective_schedule` gives the effective values, and a test checks them
against torch.

`report` puts the paper's MANDO-HGT one-hot values (Tables II and III) next to each
category. As a check, 3 contract-level runs for denial of service give 90.15 ± 3.19
against the paper's 89.33.

**Contract-level gradient (`--pooling`).** Upstream's `HGTVulGraphClassifier.forward`
averages each contract's node embeddings through `.tolist()` and `torch.tensor(...)`,
which cuts the autograd graph. Measured on denial of service, only the final linear
layer is trained: 258 of 3,465,222 parameters (0.007%), with 404 of 406 parameter
tensors getting no gradient. The HGT layers therefore stay at their random
initialisation, and run-to-run variance is high. The line-level model is not affected.

* `--pooling authors` (the default) is the released model. The faithful reproduction
  uses it.
* `--pooling differentiable` (`models.py`) is the same `forward` with the pooled
  embeddings kept as tensors (`torch.stack`). With the same weights its output is
  identical to upstream's (difference 0). Its gradient reaches 306 of 406 tensors, and
  75.7% of parameters change in 50 epochs. Its runs get their own run id.

Decision (2026-11-30): new methods are evaluated with the released model
(`--pooling authors`), the model behind the paper's numbers. At contract level only
its final linear layer learns, so contract-level differences between graph
constructions show how well a randomly initialised, untrained HGT separates contracts
on each graph. Line level trains end to end and is the primary comparison.

Five-run comparison of the two contract-level models
(`results/mandohgt-differentiable-20261130`, unpaired splits): mean of the seven
categories 86.26 (released) and 91.93 (differentiable). A structure-free baseline,
node-type counts per contract with a random forest (20 splits), reaches 86.61.

Five runs per category on an RTX 3050, released contract model (`results/mandohgt-faithful-20261129-repeat5`),
Buggy-F1 mean ± SD (paper):

| Category | Line level | Contract level |
|---|---|---|
| access control | 88.69 ± 1.07 (89.46) | 74.46 ± 7.50 (82.86) |
| arithmetic | 91.24 ± 0.26 (91.18) | 92.60 ± 5.01 (88.13) |
| denial of service | 87.50 ± 0.59 (86.81) | 85.76 ± 4.17 (89.33) |
| front running | 94.08 ± 0.43 (94.02) | 88.42 ± 6.29 (92.69) |
| reentrancy | 92.32 ± 0.63 (92.59) | 89.71 ± 4.53 (93.84) |
| time manipulation | 95.93 ± 0.14 (95.04) | 91.13 ± 5.82 (95.68) |
| unchecked low-level calls | 93.10 ± 0.93 (90.09) | 81.74 ± 4.17 (80.11) |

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

**Build-to-build variation in `cg`.** Upstream's call-graph generator keys nodes by
`<file>_<contract>_<function signature>`. Inherited and overriding functions often share
that key (hundreds per category), and which function's attributes are kept depends on
an iteration order that changes from build to build. So the standalone `cg` graphs of a
few contract-level sets differ between builds in some call-graph nodes' source lines.
Across all 846 contracts, only one colliding key (denial of service) could also flip a
label. The training graph `cfg_cg` takes its nodes and labels from the CFG, which keeps
duplicates apart. In four builds across two environments, its content was identical
every time. `cfg_cg` is what `train` uses and what `run.json` records.

**Contract level.** The released `experiments/graph_classification.py` is configured for
bytecode, and the source-code `graph_labels.json` were never released. `training.py`
restates its loop for the source-code sets with upstream's own `nodetype()` and
`train()`. The targets are 1 for the category's `buggy_curated` contracts and 0 for the
clean ones (`graphs.contract_labels`). As upstream does, the split is an unseeded
`train_test_split` with 70/30.

**Reported statistic.** Upstream's result tables (`get_avg_results`) average the best half
of the runs. `report` prints both the mean over all runs and that statistic, labelled
separately. Use the mean over all runs for comparisons.

**Environment (`setup.sh cpu|cu111`).** uv has no Python 3.7 build, so these venvs use Python 3.8 (upstream says 3.7.12).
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
