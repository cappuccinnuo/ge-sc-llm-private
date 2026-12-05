# Running the pipeline on the RTX 5080 (WSL2 + Docker)

The GPU environment is one image, built from an NVIDIA DGL container (default 25.05:
CUDA 12.9, DGL 2.5, Python 3.12; `--build-arg BASE=nvcr.io/nvidia/dgl:25.08-py3` for
CUDA 13.0) plus `requirements.txt` and llama.cpp built for the 5080 (sm_120). The checkout is mounted into the container, so code updates need
only `git pull`; the image is rebuilt only when `requirements.txt` or the Dockerfile change.

| File | Purpose |
|---|---|
| `Dockerfile` | the image (`mando-llm:5080`) |
| `run.sh` | run any command in the image with the GPU, the checkout and the cache mounted |
| `check_env.py` | environment check: GPU, PyTorch for sm_120, DGL GPU kernels, grammar, llama.cpp |
| `smoke.sh` | the whole pipeline on one category (fold 0, 2 epochs) after the equivalence tests |
| `benchmark.sh` | the MANDO-LLM baseline from source to final detection on all 7 categories, against the paper |
| `method.sh` | the proposed method (FULL) against the baseline (G0) on Dataset B, grouped protocol, several seeds |

## 1. Prerequisites (once)

* **Windows NVIDIA driver** recent enough for the base image's CUDA: in WSL, `nvidia-smi`
  must show the RTX 5080 and a CUDA version at least that of the image (12.9 for 25.05,
  13.0 for 25.08). Update the driver on Windows if not.
  Do not install a Linux NVIDIA driver inside WSL; WSL uses the Windows one.
* **Docker with GPU support**, either Docker Desktop (Settings → Resources → WSL
  integration on for your Ubuntu distribution) or Docker Engine installed in WSL plus the
  NVIDIA Container Toolkit. Check with the base image itself (it must list the GPU):
  `docker run --rm --gpus all nvcr.io/nvidia/dgl:25.05-py3 nvidia-smi -L`.
* **Docker without sudo**: `docker/run.sh` runs containers as your user so `data/` and
  `runs/` stay yours; with `sudo` they would belong to root. Once:
  `sudo usermod -aG docker $USER`, then `wsl --shutdown` in Windows and reopen WSL.
* **Disk**: put the checkout on the WSL filesystem (e.g. `~/work`), not under `/mnt/c`,
  which is many times slower. Plan for about 150 GB: image ~50 GB, models ~3 GB, data
  and runs the rest.
* **Memory**: WSL gets half of the Windows RAM by default; raise it in
  `%UserProfile%\.wslconfig` (`[wsl2]` `memory=...`) if builds are killed.

* **Network**: the pipeline downloads the two label repositories from GitHub
  (`hcg fetch`) and the encoder/LLM weights from Hugging Face. `docker/run.sh` gives the
  container the host's network, its `http(s)_proxy`/`no_proxy`/`HF_ENDPOINT` variables
  and `~/.gitconfig` (read-only), so whatever works in the WSL shell works inside. Check
  from the shell first:
  `git ls-remote https://github.com/smartbugs/smartbugs-curated.git HEAD` and
  `curl -sI https://huggingface.co | head -1`. Behind a proxy, export it in the shell
  (e.g. `export https_proxy=http://<host>:<port> http_proxy=$https_proxy`) before
  `docker/run.sh`; the proxy must be reachable from WSL (with WSL's default NAT
  networking that is the Windows host's address, not 127.0.0.1).
* **Model downloads**: `python -m hcg fetch` also downloads the four pinned models and
  verifies every file (size, ETag and content hash against the Hub's listing at the
  pinned commit) before it enters the cache; nothing unverified is ever cached, and
  broken cache entries (such as 0-byte `config.json` files from an earlier download)
  are replaced while verified weights are kept. Some proxies answer `HEAD` with
  `Content-Length: 0`; the downloader never relies on that value.
  `docker/run.sh python -m hcg fetch --diagnose-hub` prints what `HEAD`, a 1-byte Range
  `GET` and a full `GET` return through the configured proxy and directly, with
  `Via`/`Server`/cache headers, to identify which layer rewrites the length.

## 2. Code and image

```bash
mkdir -p ~/work && cd ~/work
git clone -b rtx5080-rebuild git@github.com:cappuccinnuo/ge-sc-llm-private.git
cd ge-sc-llm-private
docker build -f docker/Dockerfile -t mando-llm:5080 .      # 20-40 min, mostly llama.cpp
```

`docker/run.sh` keeps the Hugging Face model downloads (CodeT5+, BGE, the Qwen GGUF)
and `$HOME` in `~/work/mando-cache` (set `MANDO_CACHE` to move it) and runs as your user,
so everything written to `data/` (including the LLM response cache) and `runs/` stays
yours.

## 3. Check and smoke run

```bash
docker/run.sh python docker/check_env.py          # seconds
docker/run.sh docker/smoke.sh                     # access_control; ~1-2 h with the dataset tests
```

`smoke.sh` stops at the first failure and writes `runs/smoke/smoke_access_control.log`
with the time of every step; that log is what to send back. `SKIP_DATASET_TESTS=1`
skips the equivalence tests (only after they have passed once on this machine).

What a failed check means:

| Check | Likely cause |
|---|---|
| GPU | driver too old for CUDA 13, or Docker started without GPU support |
| PyTorch built for … not sm_120 | the base image lacks Blackwell kernels: a different base image is needed |
| DGL GPU kernels | the container's DGL was not built for sm_120: DGL must be built from source |
| tree-sitter grammar | no C compiler or setuptools in the image |
| llama.cpp | llama-cpp-python was built without CUDA; check the `docker build` log |

## 4. Benchmark: source to detection, against the paper

```bash
QUICK=1 docker/run.sh docker/benchmark.sh     # plumbing: reentrancy, fold 0, 2 epochs (minutes)
docker/run.sh docker/benchmark.sh             # all 7 categories, 4-10 h; run inside tmux
```

It rebuilds the graphs of every category from the Solidity sources (`hcg build` into
`runs/benchmark/full/hcg`, checked against the paper's Table 1 and the authors' graphs),
then trains and scores the MANDO-LLM baseline (G0) under the paper's protocol and the
grouped protocol, with the authors' own trainers as a cross-check (55 fits per
category). The result is `runs/benchmark/full/report.md` (contract level vs. paper
Table 3, line level vs. Table 5, source-line scores, the two-phase detector) with
`evaluation.json`, `findings/` and `benchmark.log`. Rerunning the same command resumes
an interrupted run. To return the results, commit `report.md`, `evaluation.json`,
`run.json`, `benchmark.log` and `findings/` of `runs/benchmark/full/` (not the per-fold
files or `hcg/`, which are large). Details: [`benchmark/README.md`](../benchmark/README.md).

### Dataset B graphs

```bash
docker/run.sh python -m hcg fetch --dataset B --no-models   # the authors' DAppSCAN release, clean pool
docker/run.sh python -m hcg build --dataset B               # data/hcg/B/<category>, with tokens (~10 min)
```

The composition is fixed in `hcg/datasets/dataset_b.json` (see `hcg/README.md`, Dataset B).
Its buggy side is the paper's; its clean side pairs every buggy source with clean files
of its own kind (DAppSCAN-clean, SmartBugs Wild), so its contract-level numbers are not
those of the paper's Table 4. The benchmark on Dataset B builds its own graphs:

```bash
QUICK=1 DATASET=B docker/run.sh docker/benchmark.sh   # plumbing: reentrancy, fold 0, 2 epochs
DATASET=B docker/run.sh docker/benchmark.sh           # all 7 categories -> runs/benchmark/full_b
```

## 5. Full run of the enhancements

Run long jobs inside `tmux` (they resume if interrupted). In order:

```bash
docker/run.sh python -m hcg fetch
docker/run.sh python -m hcg build
docker/run.sh python -m dfg build
docker/run.sh python -m dfg train --out runs/dfg/all
docker/run.sh python -m nodesem analyze
docker/run.sh python -m nodesem encode
docker/run.sh python -m nodesem describe          # the longest step (LLM, all 7 categories)
docker/run.sh python -m nodesem encode --teacher
docker/run.sh python -m nodesem train --out runs/nodesem/all
docker/run.sh python -m edgesem build
docker/run.sh python -m edgesem train --out runs/edgesem/all
```

`dfg train`, `nodesem train` and `edgesem train` print a paired report at the end (also
`python -m <stage> report <run dir>`). The `dfg`, `nodesem` and `edgesem` trainings are
independent of each other once their inputs exist.

## 6. The proposed method on Dataset B: FULL vs G0

FULL is the three enhancements in one model (DFG G3R + NodeSem S6 + EdgeSem G4R-AC,
[`combined/README.md`](../combined/README.md)); G0 is the MANDO-LLM baseline. Run inside
`tmux`:

```bash
git pull
QUICK=1 docker/run.sh docker/method.sh     # plumbing first: time_manipulation, fold 0, 2 epochs, 1 seed
docker/run.sh docker/method.sh             # all 7 categories, seeds 1 2 3 -> runs/method/b
```

Steps (each finished stage leaves a marker in `runs/method/<name>/.done/`, each finished
fit its `result.json`; rerunning the same command resumes):

1. environment check and unit tests;
2. `hcg fetch --dataset B` and every stage regenerated from the Solidity sources into the
   run directory: `hcg build` (CodeT5+ tokens), `dfg build`, `nodesem analyze`,
   `nodesem encode`, `nodesem describe` (Qwen2.5-Coder-3B over every Dataset B node: the
   longest step; `WORKERS` processes, default 4, each with its own model copy of ~3 GB GPU
   memory), `nodesem encode --teacher`, `edgesem build`;
3. per seed, `benchmark run --protocols grouped --profiles G0 FULL` (contract, line and
   cascade tracks; both profiles on the same project-grouped folds) into `seed_<n>/`;
4. `combined compare`: FULL vs G0 paired over (seed, fold) -> `compare.md`, `compare.json`.

`SEEDS`, `CATEGORIES`, `NAME` and `WORKERS` override the defaults. Stopping the run
(Ctrl-C) is safe at any point. Rerun the same command: every sealed LLM response and
every finished fit is kept, and a response cut off mid-generation is generated again. To return the results, commit
from `runs/method/b/`: `compare.md`, `compare.json`, `method.log`, and from every
`seed_<n>/` `report.md`, `evaluation.json`, `run.json` and `findings/` (not `hcg/`, `dfg/`,
`nodesem/`, `edgesem/` or the per-fold folders, which are large).

## 7. MANDO-HGT and semgraph (graphs on the host, training in the image)

MANDO-HGT's graphs must be built with Slither 0.8.0, which needs Python 3.7/3.8 (on
Python 3.12 its SSA, and with it data dependence, can differ). They are therefore built
on the host in a Python 3.8 CPU environment, and trained in this image. This image is
unchanged: `requirements.txt` already has everything upstream's training code imports.
The graphs are plain files in the work folder `data/mandohgt/`, which is the same folder
on the host and in the container (the checkout is mounted at `/work/repo`; links in the
work folder are relative). Training never imports Slither, and `mandohgt/compat.py` fills
in what upstream needs from newer libraries (networkx 3 has no `read_gpickle`).

Every result records the software stack it was trained on (Python, PyTorch, DGL, device,
CUDA, TF32 state), and a run continues only on the stack of its earlier results, so 3050
and 5080 results never mix within a run. Results that record no stack (the 3050's
development runs, trained before results recorded one) are refused: never copy them into
the 5080's work folder; G5 reads them from their own folder (`--baseline-work`). On the
3050 itself, continuing such a run takes `train --adopt-stack`.

**`docker/semgraph.sh` runs all of this from the host**, one stage at a time. Each stage
stops at its first failure, logs to `runs/semgraph-5080/<stage>.log`, and resumes when run
again. Run the long stages in `tmux`, or with
`nohup bash docker/semgraph.sh <stage> >/dev/null 2>&1 &`.

```bash
cd ~/work/ge-sc-llm-private && git fetch origin
git worktree add ../semgraph origin/semgraph && cd ../semgraph      # once
bash docker/semgraph.sh accept          # G1-G4, graph build included (~40 min)
bash docker/semgraph.sh publish accept  # optional: push the logs to a results branch
bash docker/semgraph.sh g5              # after the 3050's results branch exists
bash docker/semgraph.sh final           # G6, then V0 V3 P x 10 repeats (REPEATS) on 4 workers (WORKERS)
bash docker/semgraph.sh publish final   # push the results
bash docker/semgraph.sh supplement      # [line|contract]: V2 (line level); contract level, differentiable pooling
bash docker/semgraph.sh publish supplement
```

The script finds or creates the build environment: `.venv-mandohgt`, else the conda env
`mandohgt`, else a clone of `mando`, else a new uv venv. The host needs
`libgraphviz-dev`; the script says so if it is missing. An acceptance holds for the code
it ran on: `g5` and `final` refuse to start when `mandohgt/`, `semgraph/`, `docker/`, the
tests or `requirements.txt` changed since (`git pull` included; edits to `*.md` files
don't count), so the changed code is accepted again first. The manual commands below are
what the stages run.

```bash
# once: a worktree of the semgraph branch next to the existing checkout
cd ~/work/ge-sc-llm-private && git fetch origin
git worktree add ../semgraph origin/semgraph && cd ../semgraph

# host, build environment (Python 3.8, Slither 0.8.0; CPU). If this machine has MANDO-LLM's
# `mando` conda env, `bash mandohgt/env/setup.sh` clones it (then `conda activate mandohgt`);
# otherwise the uv venv below (needs uv; torch-scatter/-sparse build from source, ~7 min).
bash mandohgt/env/setup.sh cpu && source .venv-mandohgt/bin/activate
python -m mandohgt fetch && python -m mandohgt build --labels category
python -m semgraph build --labels category                    # ~10 min on 2 cores in the cloud
python -m semgraph audit --labels category                    # "all audit gates passed"
python -m semgraph crosscheck graphs                          # G2
deactivate
```

Acceptance of the image for these runs (stop at the first failure and report it):

| Gate | Command | Passes when |
|---|---|---|
| G1 | `docker/run.sh python docker/check_env.py` | the RTX 5080 and DGL's CUDA kernels work |
| G2 | `python -m semgraph crosscheck graphs` (host, above) | all 42 trained graphs equal the reference build's |
| G3 | `docker/run.sh python -m semgraph crosscheck compare --device cuda:0` | outputs and gradients of 4 reference cases within 1e-4 |
| G4 | `docker/run.sh python -m semgraph check-batching --labels category --categories reentrancy --variants V0 V3 --levels node --batch-files 16 --device cuda:0` | batched equals whole-graph training on the GPU |
| G5 | see below | V0 on the 5080 agrees with V0 on the 3050 |

G1-G4 take minutes. G5 checks the whole training loop on the GPU (optimiser, schedule,
GPU arithmetic, which is not bit-identical): V0 is trained with the 3050's development
settings, on the same recorded splits, and compared with the 3050's results. Those are on
their results branch (see semgraph/README.md, "Development runs on the RTX 3050"):

```bash
G5_MARGIN=<points> bash docker/semgraph.sh g5     # or by hand:
git worktree add ../results-3050 origin/<the 3050 results branch>
docker/run.sh python -m semgraph train --labels category --variants V0 --repeat 5 \
    --batch-files 16 --device cuda:0
docker/run.sh python -m semgraph compare --labels category --batch-files 16 --baseline V0 \
    --variants V0 --baseline-work ../results-3050/data/mandohgt --json g5_compare.json
docker/run.sh python -m semgraph equivalence --json g5_compare.json --margin <points> \
    --repeats 5 --require-gpu
```

`compare` refuses results that are incomplete (every category needs the same number of
repeats on both sides; `--allow-partial` only for looking at runs in progress), results
that are not repeats 0, 1, ... in order on either side, and results without a recorded
split or with different splits.

G5 asks whether the 5080 gives the same results, which a test for a difference cannot
show: p >= 0.05 only means no difference was found (one pair always gives p = 1, and a
noisier run passes more easily). `semgraph equivalence` tests equality within a margin
instead (two one-sided tests at the 5% level): at each level, the 90% interval of the
mean buggy-F1 difference over the 35 pairs, and over the 7 per-category means, must lie
within +-`G5_MARGIN`. The second interval catches category shifts of opposite sign that
cancel in the mean. It also requires 5 pairs in every category and 5080 results that
record one GPU stack. `G5_MARGIN` (buggy-F1 points) has no default: it is the largest
platform difference the study accepts, to be set by the researcher before G5 runs and
reported with it. G3 remains the precise check of the model itself. Report
`g5_compare.json` either way.

After G1-G5 pass, the final Dataset A runs (`REPEATS`, default 10; V3 first). Ten repeats
are the fewest at which a single category can reach Holm-corrected significance: the
smallest two-sided Wilcoxon p is 2/2^n, 0.002 at 10 repeats (0.014 after Holm over 7
categories) against 0.031 at 6 (0.22). Raising `REPEATS` later (e.g. to 20) and rerunning
`final` keeps the repeats already trained. Expected time at 16 files per batch: V0 took 29
minutes per repeat of all categories and both levels in G5; V3 and P cost 3.1-3.3x V0 on
CPU (2-3x assumed on the GPU), so about 25-34 hours for 10 repeats; one batch per graph
should be faster (at 16 files per batch the 5080 was only 1.3x the 3050).

One training process keeps the 5080 about a quarter busy (measured: one CPU core at 96%,
GPU 23%, 2.4 of 16 GB, 38 of 360 W): a run is bound by Python and many small kernel
launches. `final` therefore trains on `WORKERS` processes (default 4; `semgraph train
--workers`, `mandohgt/schedule.py`). Every missing (variant, level, category, repeat) is a
task; the workers take them in order and record each repeat as it finishes. A repeat
depends only on its configuration, graph, split and repeat number, so the results are
those of sequential training. Before the first parallel run, G6 (`semgraph
check-parallel`) trains V0, line level, reentrancy, repeats 0-3 at 16 files per batch
twice, sequentially and on the workers, and compares both with G5's own runs: if the
sequential rerun reproduces G5 exactly, the parallel runs must too; otherwise they may
differ from the rerun by no more than the rerun differs from G5. G6 passes once per code
version and worker count. Each worker gets 80% / `WORKERS` of the GPU memory (the rest is
for the CUDA contexts), so a run that does not fit fails at once; with 4 workers that is
3.2 GB each. Stopping `final` (Ctrl-C, `kill`) stops the workers with it; rerunning resumes,
keeping every finished repeat. One training per work folder runs at a time
(`runs/.training.lock`).

They train each graph in one batch (`--batch-files 0`) if it fits in one worker's share. A training epoch adds at most 3.7 GB on the largest
set (V3, front_running, line level; 1.3 GB at contract level with the authors' pooling;
measured on CPU). The `final` stage first runs V3 for 2 epochs on the largest set of each
level (front_running, unchecked_low_level_calls) in one worker's share to confirm it fits,
and falls back to batches of 16 files if not (the choice is made again when `WORKERS`
changes). The epoch count is part of the run id, so
these runs stay apart from the real ones. `compare` needs the same value for every
variant; G5 keeps 16, the 3050's setting, so it pairs with the 3050's runs (batched and
whole-graph training are equal: G4):

```bash
docker/run.sh python -m semgraph train --labels category --variants V3 P V0 --repeat 10 \
    --batch-files <chosen> --workers 4 --device cuda:0
docker/run.sh python -m semgraph report  --labels category --batch-files <chosen> --variants V0 V3 P --json final_report.json
docker/run.sh python -m semgraph compare --labels category --batch-files <chosen> --baseline P  --variants V3 --json final_compare_P.json
docker/run.sh python -m semgraph compare --labels category --batch-files <chosen> --baseline V0 --variants V3 --json final_compare_V0.json
```

**Supplement** (`supplement [line|contract]`, after `final`; both parts by default). Two
analyses added after the final results (docs/history/training_changes_2026-12-02.md, sections
14-15). Training skips every repeat already present, so rerunning a part recomputes only its
reports.

* `line`: V2, the standard dependence layer, at line level (`LINE_REPEATS`, default 10). The
  plan's central test is V3 vs V2. V3 vs P shows the gain is not an edge-count effect, but P
  is V2 plus randomly wired failure edges, so if random edges hurt, V3 > P can hold with V3 =
  V2. V2 uses final's batch setting and worker count and is paired with final's V3 and P runs
  by repeat (`compare --repeats`).
* `contract`: V0, V3 and P at contract level with differentiable pooling (`CONTRACT_REPEATS`,
  default 6). The released classifier trains only its last layer, and its contract-level V3
  and P runs gave identical predictions in all 70 pairs (embeddings within 2e-4); with
  trainable pooling the graph layers learn. A secondary analysis: the released classifier
  stays the baseline.

Contract-level training with differentiable pooling backpropagates through the HGT layers,
which keep K, V and Q of every node of a relation's node types for each of V3's 354-384
relation types: about 3.9 GiB for the largest set's forward pass alone, more at the backward
peak. One batch per graph therefore did not fit in 3 workers' shares (4.25 GiB each), and
raising the share to 90% would neither be safe (3 x 4.78 GiB plus the CUDA contexts exceeds
the ~14.6 GiB WSL2 leaves free) nor enough. The workers and batch setting are measured
instead (`contract_configuration`): each candidate, by default 2 workers with one batch per
graph (`CONTRACT_WORKERS`) and 3 workers with batches of 16 files, trains as many copies of V3
on the largest contract-level set as it has workers, at the same time, for 2 epochs, in a
scratch work folder (`data/stress`), with the GPU's memory and use sampled every second. Of
the candidates that fit, the one with the most runs per hour is used. Each result is kept in
`runs/semgraph-5080/fit/` under a name holding everything it depends on (level, pooling, set,
workers, batch setting, memory share, code version) and is reused only on an exact match.
`CONTRACT_BATCH` fixes the batch setting and measures only that candidate. If the chosen batch
setting differs from that of 50-epoch results already present, those are kept and named, but
are not part of these results (the batch setting is part of a run's name; results are equal
either way, G4). G6 runs once for a new worker count.

Push the results as before: a branch `results/semgraph-final-<date>` with the JSON files
above, `g5_compare.json`, and, at their work-folder paths (`git add -f`),
`data/mandohgt/runs/*-fixed-*/run.json`, every `test_report.json` under them and
`data/mandohgt/splits/A/`.
