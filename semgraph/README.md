# semgraph — failure-aware semantic layer on MANDO-HGT's graph

`semgraph` adds program-dependence edges to the heterogeneous graph that `mandohgt`
rebuilds with MANDO-HGT's own generator. The nodes, node types, labels and upstream
edges stay exactly as built. The new edges are computed under Solidity's failure
semantics: `require`, `assert`, `revert`, `throw`, failing external calls, checked
arithmetic, division, indexing and the rest abort the transaction. Every variant trains
with upstream's unchanged HGT models through `mandohgt`. All variants of an experiment
use the same recorded splits, so their results can be compared pairwise.

This is layer 1 of the A-HCG plan: the A-HCG components are to be integrated on top
of it later.

## Running it

In the `mando` conda env (or the `mandohgt` clone of it), after `python -m mandohgt
fetch` and `python -m mandohgt build --labels category`:

```bash
python -m semgraph build --labels category        # facts + 5 variants x 7 categories x 2 levels
python -m semgraph audit --labels category        # gates: >= 99% matched, placebo triples
python -m semgraph check-batching --labels category --variants V0 V3 --batch-files 16
python -m semgraph train --labels category --variants V0 V1 V2 V3 V3noDFG P --repeat 5
python -m semgraph compare --labels category --baseline V2 --variants V3 P
python -m semgraph report --labels category --variants V0 V3
```

Options shared by `train`, `report`, `compare` and `check-batching`:

* `--split fixed` (default) or `grouped`: the recorded split protocol (see "Splits"). `grouped` is for Dataset B.
* `--batch-files N`: train and score in batches of N whole files. This gives the same result as one batch (see "File batching") and uses less memory.
* `--reflect upstream|directional`: how reverse edges are added (see "Edge direction").
* `--pooling authors|differentiable`: contract level only, as in `mandohgt`.
* `--levels`, `--categories`, `--dataset`, `--epochs`, `--seed` and `--device` work as in `mandohgt`.

Every option combination is its own run directory (`<work>/runs/<id>/`), so runs with different settings are never mixed. V0 is mandohgt's graph on the same split. `--repeat 5` is the development setting; final runs use 20.

## What is built

**Facts** (`extract/facts.py`). Slither 0.8.0 is run once per source file, with the compiler upstream's generator would pick. For each function and modifier it records:

* the statements and their CFG successors;
* resolved calls;
* failure points;
* catch clauses;
* the SSA definitions and uses.

Facts are cached per (file content, compiler) under `<work>/semgraph/facts/`.

**Matching** (`extract/matching.py`). Upstream writes each function's statements in ascending Slither node id. It adds one FUNCTION_NAME node per function, whose position in the list depends on a string hash. Statements are therefore matched to graph nodes per (file, contract, function), in order, with an exact check of node type, source lines and expression. Nothing is matched by similarity.

**Failure points** (`facts.FAILURE_KINDS`, from the Solidity specification):

* `require`/`assert`;
* `revert` and `throw` (unconditional);
* `external`: high-level calls outside `try`;
* `transfer`;
* `create`;
* `checked_arith`: `+ - * **` in checked code, Solidity ≥ 0.8;
* `div_mod`: division or modulo by anything but a nonzero constant;
* `index`: array or bytes indexing;
* `enum_conv`;
* `callee`: a call to an internal or library function that can fail.

`callee` is computed as a fixpoint. Modifier invocations are not counted as `callee`; the modifier's own failure points are part of the stitched unit. Low-level `call` and `send` return a status instead of reverting, so they are not failure points; the audit counts them as `swallowed_calls`.

**Edges** (`layers/`):

| type | layer | from → to |
|---|---|---|
| `call` | ICFG | calling statement → callee entry (internal, library, high-level calls with a body) |
| `ret` | ICFG | callee normal exits → statements after the call |
| `mod_enter` | ICFG | modifier invocation → modifier entry |
| `placeholder` | ICFG | modifier `_` → what runs there (next modifier or the body) |
| `mod_exit` | ICFG | exits of what ran at `_` → statements after `_` |
| `cdep` | CDG | classic control dependence (post-dominance, one EXIT; Ferrante et al. 1987) |
| `cdep_abort` | failure | control dependences that exist only when failure is modelled |
| `ddep` | DFG | SSA definition → use within a function |
| `param` | DFG | argument definition (or the call itself) → callee's uses of the parameter |
| `retval` | DFG | callee return statements → caller's uses of the result |
| `abort` | failure | failure point → the file's REVERT node |
| `catch` | failure | try statement → its catch clauses (not the success clause) |

How the control dependences are computed:

* The unit is a function with its modifiers stitched in, plus every modifier on its own. Calls are not inlined; a call to a callee that can fail is itself a failure point.
* The failure-aware CDG adds a branch to REVERT at every failure point. Unconditional failure points (`revert`, `throw`) lose their normal successors. EXIT and REVERT both lead to END, and post-dominance is computed from END. This is the exception-aware construction of Sinha & Harrold (TSE 2000) applied to Solidity's failure model.
* `cdep` together with `cdep_abort` is the failure-aware CDG; `cdep` alone is the classic CDG.

**Variants** (`layers/variants.py`). Every variant keeps upstream's graph. V1 and later variants add one unlabelled REVERT node per file.

| variant | adds | role |
|---|---|---|
| V0 | nothing (mandohgt's graph) | baseline |
| V1 | ICFG | interprocedural control flow |
| V2 | V1 + `cdep` + DFG | standard dependence layer |
| V3 | V2 + `abort`, `catch`, `cdep_abort` | the method |
| V3noDFG | V3 − DFG | ablation |
| P | V2 + V3's failure edges rewired at random within each file, keeping each edge's source and target node types | placebo: same relation triples and edge counts as V3, no failure semantics |

V3 against P separates "failure semantics help" from "more relation types help". Upstream HGT averages over relation types (`cross_reducer='mean'`), so adding relations alone changes every node's aggregation. P has exactly V3's relation triples, and the audit checks this.

## Gates (Dataset A, category labels; cloud, 2026-12-02)

* **Matching: 100% in every set.** All 7 categories × 2 levels; 0 files without facts. For example, reentrancy line level matched 15,523/15,523 statements and contract level 26,084/26,084. The gate is ≥ 99%.
* **Placebo.** P has V3's relation triples in all 14 sets, for example 206 at reentrancy line level and 215 at contract level. V2 has 167 and 173 there.
* **File batching equals the whole graph** (dropout off; reentrancy, batches of 8–16 files). The tolerance is 1e-4.

  | case | logits, max abs diff | gradients, max diff / largest gradient |
  |---|---|---|
  | V0, line level | ≤ 5e-7 | ≤ 7e-7 |
  | V0, contract level, both poolings | 3e-8 | ≤ 2e-6 |
  | V3 and P, line level (both reflections for V3) | ≤ 5e-7 | ≤ 1e-6 |
  | V3 and P, contract level, differentiable pooling, both reflections | ≤ 6e-8 | ≤ 3e-7 |

  The V3 and P contract-level checks ran on 50 of the 142 files (136 relation triples). The whole-graph reference pass, which is what batching avoids, needs more than this machine's 8 GB.
* **Unit tests:** `tests/semgraph` (layers, matching, placebo, statistics).

Audit summary (`<work>/semgraph/A/category/audit/*.json`):

| set | files | failure points | statements whose controllers change | labelled statements whose controllers change |
|---|---|---|---|---|
| access_control, line | 57 | 4,191 | 3,331 / 3,945 | 1,166 / 5,927 |
| arithmetic, line | 60 | 3,350 | 4,489 / 4,981 | 2,018 / 9,672 |
| denial_of_service, line | 46 | 2,492 | 2,954 / 3,787 | 861 / 7,339 |
| front_running, line | 44 | 7,073 | 6,479 / 7,762 | 4,383 / 16,170 |
| reentrancy, line | 71 | 4,443 | 6,330 / 8,072 | 4,017 / 11,239 |
| time_manipulation, line | 50 | 3,172 | 3,871 / 5,562 | 1,535 / 9,406 |
| unchecked_low_level_calls, line | 95 | 4,749 | 3,919 / 5,250 | 56 / 5,415 |

Failure points over all 14 sets, by kind:

| kind | count |
|---|---|
| require | 33,709 |
| callee | 18,166 |
| external | 12,638 |
| transfer | 12,406 |
| revert | 2,716 |
| index | 2,468 |
| div_mod | 1,935 |
| throw | 306 |
| create | 29 |
| enum_conv | 6 |
| checked_arith | 0 |

Dataset A has no Solidity ≥ 0.8 contracts, so `checked_arith` never occurs. Overflow semantics can only matter on Dataset B. Unchecked low-level calls barely change, as expected, because `call` and `send` do not revert.

## File batching

Files share no edges. Upstream HGT normalises per node (`edge_softmax(norm_by='dst')`, per-node LayerNorm), and `dgl.node_subgraph` keeps every relation type. The model run on the subgraph of some files therefore gives exactly those nodes' outputs of the whole-graph forward.

`mandohgt/batching.py`:

* Each batch's loss is its share of the epoch loss: the sum over its training nodes or contracts, divided by their total.
* Gradients accumulate over the batches.
* Adam and the one-cycle scheduler step once per epoch, as upstream's whole-graph step does.

Peak memory follows the batch size, not the dataset. `check-batching` is the gate and must pass on any new stack, including the 5080 port.

The memory cost of an HGT layer grows with (relation triples × nodes), because each triple projects all source nodes of its type. Measured on CPU, reentrancy, batches of 16 files, two repeats of two epochs at each level:

| variant | peak RSS | time per line-level epoch | time per contract-level epoch |
|---|---|---|---|
| V0 | 1.2 GB | 3.5 s | 8 s |
| V3 | 2.6 GB | 12 s | 22 s |

## Splits

`mandohgt/splits.py` draws splits once per (dataset, protocol, level, category, repeat) and stores them in `<work>/splits/`, seeded from those keys. Every result records the split's digest, and `compare` refuses to pair results whose digests differ.

* `fixed` follows upstream's rules: 70/30 per stratum at line level (Dataset A: SmartBugs-curated vs SolidiFI files), 70/30 at contract level.
* `grouped` (Dataset B) keeps files of the same DAppSCAN project, and files with identical text, on one side of the split. Projects share 65–74% of their nodes (imported code), so the `fixed` protocol would leak shared code into the test set.

## Statistics

`semgraph compare` (`analysis.py`) compares two variants per category on the same splits:

* the mean difference in buggy-class F1, with wins and losses;
* a two-sided Wilcoxon signed-rank test, Holm-corrected across the categories of a level;
* a pooled sign-flip permutation test over all category × repeat pairs;
* a Wilcoxon test over the seven per-category means.

With 5 repeats the smallest two-sided Wilcoxon p is 0.0625, so development runs show direction only. Claims rest on 20 repeats. A "5 of 7 categories improved" count alone has a one-sided sign-test p of 0.23.

## Edge direction

Upstream's `reflect_graph` stores each edge's reverse under the same edge type. When the source and target node types are equal, both directions fall into one relation and the direction is lost. Most dependence edges join statement nodes of the same type, for example EXPRESSION → EXPRESSION.

`--reflect directional` stores reverses as `rev_<type>` instead. It applies to every variant alike, including V0, so it is a separate experimental factor. The default stays upstream's.

## Development runs on the RTX 3050 (Codex)

Everything above was verified in the cloud. On the 3050, only build the graphs and train. Do not re-run the gates other than `audit`, which only reads the local build. Use the `mandohgt` clone of the `mando` env. Every variant must use the same `--split`, `--batch-files`, `--reflect` and `--pooling`, or `compare` cannot pair them.

```bash
git fetch origin && git checkout semgraph && git pull
conda activate mandohgt
python -m mandohgt build --labels category          # skipped where already built
python -m semgraph build --labels category          # about 8 min on 2 cores in the cloud
python -m semgraph audit --labels category          # must print "all audit gates passed"
# 1-minute CUDA smoke on the new device
python -m semgraph train --labels category --variants V3 --categories denial_of_service \
    --levels node --epochs 2 --repeat 1 --batch-files 16 --device cuda:0
# stage 1: the core comparison, 5 repeats
python -m semgraph train --labels category --variants V0 V2 V3 P --repeat 5 --batch-files 16 --device cuda:0
# stage 2: the ablations
python -m semgraph train --labels category --variants V1 V3noDFG --repeat 5 --batch-files 16 --device cuda:0
python -m semgraph report  --labels category --batch-files 16 --json semgraph_report.json
python -m semgraph compare --labels category --batch-files 16 --baseline V2 --variants V3 P --json compare_V2.json
python -m semgraph compare --labels category --batch-files 16 --baseline P  --variants V3    --json compare_P.json
python -m semgraph compare --labels category --batch-files 16 --baseline V0 --variants V1 V2 V3 V3noDFG P --json compare_V0.json
```

Stage 1 is about 140 line-level and 140 contract-level runs. On the cloud CPU, one 100-epoch line-level run takes about 6 min for V0 and about 20 min for V3. The 3050 ran the faithful line-level protocol about 4× faster than this CPU, so stage 1 is several hours. Push `semgraph_report.json`, the `compare_*.json` files, `<work>/splits/A/` and the `test_report.json` of every run directory under `<work>/runs/*-fixed-*`.

## Layout

```
semgraph/
  __main__.py        CLI: build, audit, check-batching, train, report, compare
  build.py           facts collection, per-variant graphs, manifests, audit records
  analysis.py        paired comparison statistics
  extract/facts.py   Slither facts (the only module that imports Slither)
  extract/matching.py  statement -> graph node matching
  layers/icfg.py     interprocedural control flow
  layers/dependence.py  failure points, classic and failure-aware CDG, DFG, failure edges
  layers/variants.py variant definitions, placebo, writing edges into the graph
mandohgt/splits.py   recorded splits (shared with mandohgt runs)
mandohgt/batching.py file-batched exact training, directional reflection, equivalence check
tests/semgraph/      unit tests (fixtures: probe08.sol / probe04.sol with their facts)
```

Work area (`$MANDOHGT_WORK`):

* `semgraph/facts/`: the facts cache;
* `semgraph/<dataset>/<labels>/<variant>/experiments/ge-sc-data/...`: upstream's layout, one graph per set, plus `manifest.json` and `graph_labels.json`;
* `semgraph/<dataset>/<labels>/audit/`;
* `splits/`;
* `runs/`.

## Change log

* 2026-12-02: first version.
  * Layers, variants and placebo.
  * Recorded splits (fixed, grouped).
  * Exact file-batched training.
  * Directional reflection.
  * Paired statistics.
  * Dataset A built and audited.
  * Gates passed in the cloud.
  * Facts format `semgraph-facts-v2` (PhiCallback values alias their pre-call operand).
