# MANDO-LLM reproduction handover

> 2026-10-08 Codex update: the current verified state, training changes and labeling_v2 inputs are in section 11 below. Earlier sections are historical and may contain superseded conclusions.


> Objective. Reproduce the end-to-end workflow of the MANDO-LLM paper (TOSEM 2026) from Solidity source code. The initial scope covers **reentrancy** only.
> For the paper's method, see `scripts/mando-llm.md`. The comparison with the paper below includes its reported results.
>
> **Key finding at this stage.** The complete workflow runs, and the reported graph dimensions match exactly. However, **the current evaluation scores are unreliable**.
> A code lookup table achieves a Buggy-F1 of 98.69. Within the observed variation, this is indistinguishable from the full model's 98.98.
> Draw no conclusions about model performance from these figures until the evaluation protocol has been corrected.

---

## 0. Environment and setup requirements

```bash
conda activate mando          # Python 3.7.12 / torch 1.8.1+cu111 / dgl 0.6.1 / transformers 4.30.2
cd ~/SmartContract/ge-sc-llm
export TREE_SITTER_LIB_DIR=$PWD/build/linux-x86_64    # See issue 1 below.
```

The GPU is an RTX 3050 Laptop with 4 GiB of memory. CodeT5p-770m runs with batch=16.

### Issue 1. The bundled `.so` is a macOS library
`process_graphs/tree_sitter_codeviews/build/my-languages.so` is a **Mach-O arm64** binary. Loading it on Linux produces
`invalid ELF header`. A Linux version was built in `build/linux-x86_64/`. Set `TREE_SITTER_LIB_DIR`
to point to it. **The original file in the repository remains available for rollback.**

### Issue 2. The grammar is an unregistered submodule
The repository tracks `vendor/tree-sitter-solidity` as a gitlink but lacks **`.gitmodules`**, leaving an empty directory after cloning.
The gitlink points to SHA `9004b86531cb424bd379424cf7266a4585f2af7d`, confirmed to belong to
**JoranHonig/tree-sitter-solidity**. The grammar was fetched using `scripts/fetch_grammar.sh`.

### Issue 3. Windows Git Bash can alter shell variables
In this session the assistant accessed WSL via `wsl.exe`. Path conversion frequently corrupted loop variables and URLs.
**Save multiline commands containing variables as `scripts/*.sh` and run those scripts** to avoid inline path conversion.

---

## 1. Diagnosis of the original repository

`MANDO-Project/ge-sc-llm` requires additional setup. Its `.gitignore` excludes `*.gpickle`, `*.json` and `data/`,
and the authors commented out several critical sections of code. The following gaps and defects were identified.

| Item | Finding |
|---|---|
| Compressed graphs `*.gpickle` and labels `*.json` | All are excluded by gitignore and must be generated locally. |
| Batch driver for directory-to-CFG conversion | No driver was committed. Only library functions and unit tests are available. |
| Production script assigning `node['token']` | None found in the repository. |
| Parsing of `end_if` line numbers in `generator.py` | The parser interprets (line, column) as (first line, last line). |
| `end_loop` nodes | Missing line numbers in labels led to the silent deletion of 35 nodes. |
| Call edge types | With `internal_call`, `external_call` and related types commented out, the corresponding edges collapse into `next`. |
| Calls to `visualize_*` | Commented out in both classifiers. The routines first call `rmtree` on the log directory. |
| Per-epoch output | 16 `# print` statements were commented out. |
| `EarlyStopping.save_checkpoint` | The call that saves an improvement was commented out. The message incorrectly reported `inf --> x`. |
| `NODE_RUNTIME_DEFAULTS` | Only `num_heads` takes effect. All other settings are inactive. |

---

## 2. Modified repository files (8)

```
auto_version_solc.py                         91 +/-   Legacy Slither path, unused here and reversible
graph_classifier.py                          72 +/-
node_classifier.py                           84 +/-
process_graphs/.../CFG/CFG_solidity.py       49 +/-   Restore call edge types
process_graphs/.../utils/solidity_nodes.py   28 +/-   Correct end_if and end_loop labels
sco_models/classifier_cli.py                 12 +/-   Add --verbose_epochs and --no_progress
sco_models/tools.py                          30 +/-   Correct EarlyStopping messages
sco_models/visualization.py                 138 +/-   Repair two functions that previously crashed
```

The changes addressed defects, restored output and reinstated type annotations. The training logic, k-fold procedure, loss function and evaluation criteria were unchanged.
The sole hyperparameter change was the contract-level learning rate, `0.00005 → 0.0005`, following Appendix A of the paper at the user's explicit request.

### Deliberate deviation retained
**Saving the best weights was not implemented.** The review found that neither MANDO (ge-sc) nor MANDO-HGT (ge-sc-transformer) used EarlyStopping.
Both saved final-epoch weights. This historical decision retained the convention of the MANDO series to maintain comparability with the paper.

---

## 3. Data pipeline (fully scripted in `scripts/`)

```
source_files/*.sol
  │  gen_reentrancy_cfg.py           tree-sitter → one CFG per contract, including call edges
  ▼
/tmp/reentrancy_cfg_full/*.gpickle
  │  build_labeled_graph.py          merge with disjoint_union and annotate vulnerabilities
  ▼  (uses line_mapping.py for line mapping, see issue 4)
hcg_compressed_graphs.gpickle        18,312 nodes / 19,267 edges
  │
  ├─ make_graph_labels.py         → graph_labels.json (142 contracts, 71/71)
  │
  ├─ encode_tokenizer_features.py → tokenizer_ids_*.gpickle (512 dimensions, paper method)
  │  encode_llm_tokens.py         → encode_token_*.gpickle (encoder baseline from the paper)
  │
  └─ filter_buggy_contracts.py     → linelevel_*.gpickle (12,036 nodes / 71 contracts)
```

### Issue 4. Tree-sitter line numbers refer to preprocessed text
Before parsing, `parser_driver.py:27-28` calls `remove_empty_lines` and `remove_comments`.
Consequently, `node_source_code_lines` refers to the **preprocessed source**, whereas vulnerability annotations refer to the **original source**.
`scripts/line_mapping.py` traces individual characters to their origins. Multiline `/* */` comments can merge lines, ruling out a constant offset.
**Without this mapping, 8 contracts had no matches and the other 63 matched incorrect nodes.**
After mapping, the check reported correct matches for 71/71 contracts. Nodes also retain `node_source_code_lines_original`.

---

## 4. Comparison with the paper

### Exact matches and discrepancies (Appendix C, reentrancy row)

| Metric | Paper | Reproduction |
|---|---|---|
| Total / Buggy Contracts | 142 / 71 | 142 / 71 |
| **Nodes** | **18,312** | **18,312** |
| **Edges** | **19,267** | **19,267** |
| Buggy Nodes | 6,570 | **6,978** ❌ +408 |

The original account refers to three independent checks and lists the following observations.
- The **12,036** nodes of the line-level graph match the row count of the authors' `node2vec_cfg_cg_compressed_graphs.pkl`.
- The **18,312** contract-level nodes match the row count of `node2vec_coarse_grained_cfg_cg_compressed_graphs.pkl`.
- The CodeT5p-770m tokenizer vocabulary size of **32,100** agrees with Appendix B.
- The runtime count of meta-relations, `Etype dict: 147`, lies within the range of tens to hundreds in §5.2 of the paper.

### Agreement with all settings in Appendix A
Node feature dimension 512, hidden dimension 128, 2 layers, 8 heads, contract-level 5-fold evaluation with LR 0.0005→0.01,
line-level 10-fold evaluation with LR 0.0002→0.005, patience 7, delta 0.001 and cross-entropy loss.

---

## 5. Experimental results (originally described as single runs and unreliable, see Section 6)

### Paper Table 5 (line-level reentrancy Buggy-F1)
```
Best MANDO-HGT                85.06
LLMs Encoder (Codet5p-770m)   84.96
MANDO-LLM (Codet5p-770m)      96.78   ← reference target
```

### Phase 2, line level (10 folds, 71 vulnerable contracts, 12,036 nodes)
| Node features | Buggy F1 | Macro F1 |
|---|---|---|
| `nodetype` (structure only) | 87.84 | 83.68 |
| **Tokenizer `ids` (paper method)** | **98.87 ~ 99.10** (6 runs, mean 98.98) | ~98.85 |
| Tokenizer `ids_norm` | 97.19 | 96.71 |
| Tokenizer `hashed_bow` | 99.32 | 99.24 |

### Phase 1, contract level (5 folds, 142 contracts, 1:1)
| Node features | Buggy F1 | Macro F1 |
|---|---|---|
| `nodetype` | 92.64 | 92.18 |
| Tokenizer `ids` | 90.09 | 90.13 |

### Two-stage cascade (`scripts/cascade_detect.py`)
```
Phase 1: 142 contracts → 65 selected
Phase 2: vulnerabilities localized in 63 of the 65
Against the reference labels: TP 61  FP 4  FN 10  TN 67
  The 10 vulnerable contracts filtered out in Phase 1 cannot reach Phase 2, an inherent cost of the cascade.
```
The two stages train on different graphs (147 vs 132 meta-relations). The first dimension of each HGT `relation_*` parameter equals the number of meta-relations,
preventing a direct `load_state_dict`. **Remapping by meta-relation triples** transfers the 132 shared relations exactly.
The 15 relations unique to the full graph retain their initial values and are flagged as `untrained_relation` in the output.

---

## 6. Primary concern at this stage, the reliability of the metrics

### 6.1 Run-to-run variation of ±0.12
Six runs used the same command, graph file and `--seed 1`.
```
99.0043  98.9415  98.9438  98.9924  99.1047  98.8653     Range 0.24
```
In the reported setup, the seed fixed weight initialization and KFold shuffling. **The choice of cuDNN kernels and
nondeterministic scatter-add operations in DGL message passing remained uncontrolled.**

**The authors of this record therefore discarded comparisons below approximately 0.5 points**, including the following.
- Restoring heterogeneous edge types yielded +0.26, attributed to noise.
- Narrowing `end_if` yielded +0.05, attributed to noise.
- The 0.31-point advantage of MANDO-LLM over lookup was attributed to **noise, with no measurable advantage**.

### 6.2 Repeated code fragments across folds and the role of memorization
```
Dictionary lookup only (code string → majority label in the training fold, without a model, graph, HGT or LLM)
  P 0.9988   R 0.9752   Buggy-F1 98.69
```
The 12,036 nodes contain only **3,077 distinct code fragments** (25.6%). For 83.8% of the nodes, the corresponding fragment occurs more than once.
**For 76.5% of validation nodes, the corresponding training fold contains identical code with an identical label.**
SolidiFI injects a small set of templates into 40 contracts. The most frequent fragment occurs **322 times**.
```
x322  'if( ! (msg.sender.send(10 ether) ) ){ revert(); }'
x312  'if( ! success ){ revert(); }'
x232  'if( ! (msg.sender.send(1 ether) ) ){ revert(); }'
```
Splitting by contract keeps nodes of a single contract together. **The same code fragment can still occur in different folds.**

**Initial inference.** Memorization appeared to leave no room for observable improvements from model changes such as relation semantics on this benchmark.

---

## 6.5 Semantic defects in call edges identified later (**affecting graph construction correctness**)

Three defects were demonstrated using both minimal examples and the actual corpus (`scripts/probe_dummy_edges.py`, `scripts/probe_call_matching.py` and `scripts/quantify_call_defects.py`).

### ① `recursive_method_call` represents declaration containment

The comment in `CFG_solidity.function_list` refers to “collecting method invocations,” but the condition `current_node.type in statement_types['method_type']` selects **function definitions**. Consequently, the keys of `records['function_calls']` are function definitions. The parent in each value is the nearest `method_type` ancestor, which for a top-level function in a contract is the **contract node**. The `add_dummy_edges` routine then connects that node to the function.

In a minimal example, the two functions in `contract NoCalls` never call each other. Nevertheless, the builder produces 2 `recursive_method_call` edges from `contract_declaration` to `function_definition`.

In the actual corpus, there are 3,981 edges of this type. **Declaration nodes account for 100% of their sources** (3,339 contracts, 410 libraries and 232 interfaces). **None represents an actual recursive call.** These edges account for 20.7% of the full graph's edges.

### ② Fan-out across overloads and spurious substring matches

`CFG_solidity.add_function_call_edges` uses the following matching rule.

```python
if '_'.join(dest_method_name.split('_')[:-1]) + '(' in code:
```

It removes the arity suffix before testing for a literal substring. This has two consequences.

- Both `f_1` and `f_2` become `f`, so one call to `f(1)` acquires edges to **all overloads of the same name**.
- The expression `'f(' in 'notf(3)'` is true. A function name ending in the putative callee's name can therefore produce a **spurious edge**.

In the actual corpus, **375** callers exhibited fan-out across overloads and **86** edges were attributed to substring mismatches. The recorded example was `transferFrom(...)` being classified as a call to `transfer`.

### ③ Edges missed because of whitespace

The expression `+ '('` requires the opening parenthesis to follow the name immediately. It misses `safeAdd (x)`. In a minimal example, `target (7)` yielded **0 edges**. In the actual corpus, **403** genuine calls were missed.

### A decision reversed at this stage — `add_dummy_edges` disabled by default

The original rationale was that enabling the option increased the edge count from 15,286 to 19,267, matching Appendix C exactly. **That argument is invalid.** A scalar count cannot distinguish correct edges from incorrect ones.

Four pieces of evidence were considered.

| Evidence | Favored setting |
|---|---|
| The **edge count** matches 19,267 | On |
| The **number of edge types** conforms to the paper's upper bound of 5 | **Off** |
| 100% of `recursive_method_call` edges represent membership | **Off** |
| Original repository default | **Off** |

Measurements from `scripts/verify_dummy_switch.sh` follow.

```
OFF: 18,312 nodes / 15,286 edges / edge types next, external_call, internal_call,
                                      if_true, if_false = exactly 5 types
                                      (plus 1 jump_next edge, treated as noise)
ON : 18,312 nodes / 19,267 edges / 7 edge types, exceeding the paper's limit of 5
```

With the option disabled, the 5 principal edge types correspond exactly to the MANDO-HGT design, combining CFG relations `next`/`if_true`/`if_false` with CG relations `internal_call`/`external_call`. The tree-sitter pipeline lacks Slither's `solidity_call`.

**Default at this stage — off.** The environment variable permits switching the option.

```bash
MANDO_DUMMY_EDGES=1 python -m scripts.gen_reentrancy_cfg ...   # Enable the previous behavior
```

⚠️ **All experimental results in Section 5 were obtained with the option on.** After changing the default, rerun these experiments for longitudinal comparisons.

⚠️ **The discrepancy of 3,981 edges remains unexplained.** Filling the gap with semantically incorrect edges would obscure it.

---

## 6.6 Controlled comparison of fold assignment methods (**memorization was not the primary explanation**)

Added `--split_by {contract,snippet}` to `node_classifier.py` and `classifier_cli.py`. Removing the blocks marked `ADDED` / `END ADDED` reverts the change.

- `contract` (**default, following the paper**) splits the contract list before expanding to nodes. This preserves the original repository behavior.
- `snippet` groups samples by code text and uses `StratifiedGroupKFold` to keep each group of identical snippets within a single fold.

**Always check the following line**, printed after every training run.

```
Split mode: <mode>   validation nodes whose exact (code, label) pair was in their
                     training fold: N/M (X%)
```

### Results

| Configuration | Duplication rate | Contract split | Snippet split |
|---|---|---|---|
| With dummy edges | 78.2% / 0% | 98.90–99.03 | 97.33 |
| Without dummy edges | 78.4% / 0% | **99.07** | **97.81** |
| Paper | — | **96.78** | — |

### Conclusion — **memorization contributes but is not the primary explanation**

Eliminating overlap reduced the duplication rate to **0.0%**, yet scores declined by only 1.3–1.6 points and **remained above the paper's 96.78**. The conclusion in Section 6.2 that the model offers no measurable advantage over a lookup table therefore applies **only to the contract split**. A score of 97.81 after removing exact overlap suggests that the model learned some generalizable patterns.

⚠️ **Implementation pitfall.** The original `train_linelevel.sh` and `train_contractlevel.sh` scripts did not forward `"$@"`. They silently dropped `--split_by snippet` and reverted to the default. The `Split mode:` line exposed this defect, which has since been corrected.

## 6.7 Final decision on `add_dummy_edges` — **enabled**

Section 6.5 described disabling the option by default because of the semantic error. Subsequent experiments measured both configurations.

| Setting | Edges | Edge types | Contract | Snippet |
|---|---|---|---|---|
| ON | 19,267 | 7 | 98.90 | 97.33 |
| OFF | 15,286 | 6 (5 principal types) | 99.07 | 97.81 |
| Difference | | | +0.17 (within noise) | +0.48 |

**Removing the 3,981 edges increased the scores**, suggesting that the model did not depend on them. Since their effect on the results was judged negligible, **the configuration matching the 19,267 edges in Appendix C of the paper was selected**. The default was therefore restored to on.

```bash
MANDO_DUMMY_EDGES=0 python -m scripts.gen_reentrancy_cfg ...   # Build the 15,286-edge version
```

**When interpreting meta-relations**, remember that the 3,981 `recursive_method_call` edges represent **declaration membership**. They indicate that a contract declares a function. Their sources are 100% declaration nodes. Interpreting them as calls would be incorrect. They also bring the number of edge types to 7, exceeding the paper's upper bound of 5.

⚠️ A counterintuitive result was that **removing the erroneous edges increased the discrepancy with the paper** (+2.12 → +2.29). This contradicts the hypothesis that the structural defect inflated the scores.

### Effect on nodes

`add_dummy_edges` **has no effect on nodes**. Both configurations have 18,312 nodes of 16 types with no differences. The `external_function` node count is 0 because this branch never executes on the corpus. Agreement with the paper's 18,312 nodes therefore **provides no evidence for either switch setting**. It bears only on the **node definitions**.

### How MANDO-HGT handles this issue

**MANDO-HGT has no equivalent mechanism.** It constructs the CG separately and then fuses the graphs. The `add_new_cfg_edges_from_call_graph` function transfers only CG edges (`internal_call` / `solidity_call` / `external_call`). The **CG contains no contract-to-function membership edges**. The `recursive_method_call` relation is specific to the tree-sitter pipeline.

## 6.8 Six hypotheses ruled out in the investigation of the +408 and +2.2-point discrepancies

| Hypothesis | Verification method | Finding |
|---|---|---|
| Memorization is the main cause | Split by snippet to eliminate exact overlap | Rejected. The resulting 97.81 still exceeds 96.78 |
| Erroneous `add_dummy_edges` edges inflate the score | Remove them and rerun | Rejected. The score rose by 0.17–0.48 |
| Duplicate `end_if` labels inflate the score | Narrow the spans and rerun | Rejected. The change was +0.05, within noise |
| Container nodes inflate the score | Exclude nodes by type and recalculate | The recorded result was nearly unchanged, although the measurement itself was invalid because it used fitted values |
| SolidiFI annotations cover one line | `--solidifi_lines start` | Rejected. The count fell to 1,347. The appropriate setting was range |
| The paper used a different labeling rule | Enumerate 12 rules with documented rationales | **None yielded 6,570** |

The sixth investigation produced the following results (`scripts/search_labeling_rule.py`).

```
intersect (current)                 6978   +408
no contract_declaration only        6840   +270
first_line must be annotated        6784   +214
node fully inside annotated range   6758   +188
span <= 10 lines                    6821   +251
no_container                        5689   -881
reentrancy category only            6976   +406
```

---

## 6.9 Key findings after obtaining the full paper and the authors' original graphs

### Two additional primary sources

| Source | Location |
|---|---|
| **Paper PDF and extracted full text** | `data/MANDO-LLM-TOSEM25.pdf` / `.txt` (30 pages, extracted with `scripts/extract_paper.py`) |
| **The authors' original graphs** (Google Drive) | `data/upstream_mando_llm/{node_detection,graph_detection}/` |

The authors' gpickle files use **pickle protocol 5**, which Python 3.7 cannot read natively. The `pickle5` backport was installed and `scripts/convert_upstream_graphs.py` converted the files to protocol 4. Round-trip fingerprint checks confirmed lossless conversion.

```
upstream_linelevel_cfg.gpickle          11,948 nodes / 7,987 edges  / buggy 6,572
upstream_contractlevel_cfg_cg.gpickle   18,312 nodes / 19,267 edges / buggy 6,570
```

### Protocol confirmed in the paper (§5.3 and §5.4, **matching our settings exactly**)

```
Node features: 512 dimensions ("double size compared with the reimplement of HGT by DGL", i.e., 256→512)
Hidden dimension: 128 ("reduced half from 256 to 128 to meet our computing resources")
HGT: 2 layers / 8 heads
Contract-level LR 0.0005→0.01, line-level LR 0.0002→0.005
Contract-level 5-fold, line-level 10-fold, "average scores of all folds"
patience 7, delta 0.001
"we only use the tokenizer of the LLMs instead of passing the input through the LLMs"
```

⚠️ **My earlier inference from `experiments/node_classification.py` that the paper repeated the experiment 20 times and retained the top 50% was incorrect.** That script is a legacy artifact of MANDO-HGT. All its paths refer to `buggy_curated`, `curated` or `gesc_matrices` and it has no tokenizer branch. The paper explicitly specifies k-fold evaluation and averaging across all folds. **I retract the earlier inference.**

### One unresolved detail in the paper

The paper leaves open **how the token ID sequence becomes a 512-dimensional vector**. Section §5.3 explains only the choice of 512, which doubles the 256 dimensions in DGL's HGT example. The construction method is unspecified. Our truncation and padding implementation remains an inference (see 7.3).

### Two phases — a cascade in the description, **independent evaluation in practice**

The cascade is described in §4.5.

> Phase 1 "filtering out likely clean smart contracts, **preparing them for the second phase**"
> Phase 2 "**For the smart contracts identified as potentially vulnerable in the previous phase**"

The evaluation is described in §5.1.

> "the fine-grained line-level vulnerability detection task **focuses exclusively on the buggy contracts**"

The line-level input consists of **all genuinely vulnerable contracts selected by ground truth**. The Phase 1 predictions do not select this set. Each phase uses its own k-fold evaluation and reports its own average. **The paper does not report end-to-end cascade metrics.**

**The repository code follows the paper's evaluation protocol.** The two scripts run independently without a filtering stage between them. The supplementary `scripts/cascade_detect.py` **goes beyond the paper's scope**. It found that Phase 1 would miss 10 genuinely vulnerable contracts, a cost bypassed entirely under the paper's evaluation procedure.

### The authors' two graphs were built independently

The classification relies on edge content rather than filenames (`scripts/verify_upstream_graph_kinds.py`).

| Property | Line-level node_detection | Contract-level graph_detection |
|---|---|---|
| Edge types | `next_line` / `neg_next` / `pos_next` / `end_if` (**4 types**) | The preceding types plus `recursive_method_call` / `internal_call` / `external_call` / `first_next_line` (**8 types**) |
| Call edges | **NONE** | Present |
| Function-to-function edges | **0** | 2,502 |
| Contracts | 71 (0 clean) | 142 (71 clean) |
| Buggy nodes | **6,572** | **6,570** |

The different buggy node counts (6,572 versus 6,570) indicate separate construction paths, ruling out simple subgraph extraction with unchanged labels. The repository's `classifier_cli.py` path resolver provides further evidence. It selects `cfg` for the line-level task and `cfg_cg` for the contract-level task.

⚠️ **Section 4.5 of the paper states that Phase 2 uses an HCG (CFG+CG), whereas the released asset contains only a CFG. This discrepancy remains unresolved.**

### Detailed comparison with our graphs (`scripts/diff_against_upstream.py`)

**Contract level — identical nodes and different edge type schemes**

```
Nodes 18,312 == 18,312   Counts match exactly for all 16 types
Contracts 142, labels 71/71, no contract-level label disagreements
recursive_method_call 3,981 == 3,981   internal_call 973 == 973   external_call 1,589 == 1,589
```

The comparison **supported our node definitions and call edge construction**. The authors did retain `recursive_method_call`, validating our decision to re-enable the option for reproduction (Section 6.7).

**The control-flow edges were classified incorrectly.** The authors subdivided `next` into `next_line` (10,161), `end_if` (568) and `first_next_line` (157). We collapsed them into `next` (12,035). The authors also had **1,260** `neg_next` edges, whereas our `if_false` count was only **110**. The difference of 1,150 approximately equals the 1,149 excess above. **Many edges that should have been labeled `neg_next` were incorrectly labeled `next` in our graph.**

**Line level — tracing the +408 discrepancy**

```
contract_declaration      +138   ← The authors labeled 0 nodes of this type as buggy. We labeled 138.
expression_statement       +72
function_definition        +66
new_variable               +54
if                         +52
end_if                     +26
                          ─────  +408
```

**The authors assigned no vulnerability labels to contract-level container nodes**, accounting for 138 of the difference. Differences in annotation span account for the remaining 270. Moreover, **the authors' line-level graph has no declaration nodes** (contract/library/interface/struct/modifier/constructor counts are all 0), whereas the contract-level graph has 412/86/45/70/165/165, respectively. The repository lacks a code path that produces this form of line-level graph.

### Training on the authors' original graphs — **only half the gap closed, with the opposite direction for nodetype**

| Configuration | Our graphs | **Authors' graphs** | Paper, Table 5 |
|---|---|---|---|
| Line-level `nodetype` | 87.84 | **80.16** | 85.06 (MANDO-HGT) |
| Line-level tokenizer | 98.90 | **97.87** | **96.78** |
| Contract-level `nodetype` | 92.64 | 88.23 | — |
| Contract-level tokenizer | 90.09 | 87.72 | — |

**With the same graph and training code, the tokenizer score was 1.1 points higher and the nodetype score was 4.9 points lower than the respective published figures.** The opposite directions suggest multiple causes. **Graph construction accounted for approximately half the gap** (2.12 → 1.09).

The 85.06 entry is the best MANDO-HGT result. MANDO-HGT used Slither to construct its graphs, so the nodetype figures **are not directly comparable**.

**Additional finding.** Snippet duplication rates of 77.3%/75.7% on the authors' graphs were close to the 78.2% on ours. This indicates that **the potential for memorization is intrinsic to the dataset and predates our graph construction**.

## 6.10 Form-A and Form-B in the README are inherited from MANDO-HGT and fall outside MANDO-LLM

The Results section of the README lists three configurations. Three pieces of evidence establish the origin of this material.

1. **All 4 referenced result images are missing.** The `assets/` directory contains only `MANDO-LLM-full.png/pdf`. All four links are broken.
2. The links point to `anonymous.4open.science/r/ge-sc-FE31`, the double-blind submission address for MANDO-HGT.
3. **Neither `Form-A` nor `Form-B` occurs in the 30-page paper.** The paper describes a single HCG fusion method.

The configurations have the following meanings.

| Configuration | Meaning | Code |
|---|---|---|
| **Form-A** (HCFGs+HCGs) | **Merge the CFG and CG into one graph** by alignment on `FUNCTION_NAME` | `combination_..._helper.py` |
| **HCFGs only** | Use the CFG alone | Use `cfg_compressed_graphs.gpickle` directly |
| **Form-B** (CFGs+CGs) | Keep graphs separate and stack two HAN layers. Outputs of the HCFG layer become node features for the HCG layer | `--node_feature han` + `--cfg_feature_extractor` |

Line 277 of the README states, "We also **stack 2 HAN layers** for function-level detection ...
(**It will be deprecated in a future version**)". The interpretation here is that MANDO-LLM represents that future version.

In terms of granularity, nodes in Form-A and HCFGs-only represent **statements** for line-level detection. The second layer of Form-B runs on the HCG, where nodes represent **functions** for function-level detection.

**Our approach corresponds to Form-A and is consistent with the paper. Reproducing Form-B and HCFGs-only is unnecessary for this purpose.**

## 6.11 Slither versus tree-sitter — no controlled comparison in the paper

The paper's rationale for switching to tree-sitter is **entirely technical** (§2).

> Slither "required the **compilation** of smart contracts, which occasionally precipitate
> **version conflicts** and the **absence of necessary libraries** ... needs **more human effort**"

The conclusions emphasize only **compiler independence** and **extensibility across languages**. **The paper makes no claim that tree-sitter provides richer semantics or improves performance.**

The comparison of MANDO-HGT at 85.06 and MANDO-LLM at 96.78 in Table 5 **cannot resolve this question**. Two variables changed simultaneously, graph generation and node features (Slither with traditional features versus tree-sitter with an LLM tokenizer). The ablation in §5.5 compares the presence and absence of LLM features. It does not isolate the choice of parser.

In the actual artifacts, **Slither provides substantially richer semantic information**.

| Property | Slither | tree-sitter |
|---|---|---|
| **Intermediate representation (IR)** | `node_irs` (SSA operation sequence) | Raw text only |
| Expression parsing | `node_expression` | Unavailable |
| Contract and function membership | `contract_name` and `function_fullname` | Only the `method` string |
| Semantic level | CFG after compilation (basic blocks and data flow) | CFG derived from the syntax tree |
| IF node granularity | Condition line only | Entire if block |
| Call resolution | Resolves calls | Literal substring matching (see the three defects in 6.5) |
| Compilation dependency | Requires an appropriate solc version | None |

**A countervailing consideration** is that MANDO-LLM obtains most of its semantic information from the `code` text through the LLM tokenizer. Both pipelines supply `code`. The LLM features may therefore mask the advantage of Slither's IR. This may help explain the authors' decision to switch.

**A single-variable controlled experiment would require** installing multiple solc versions (`auto_version_solc.py` has already been adapted), obtaining the three upstream graph construction scripts, running Slither on 142 contracts while accounting for possible compilation failures, and using identical tokenizer features and 10 folds. **This experiment has yet to be performed.**

---

## 7. Unresolved issues

### 7.1 Excess of 408 vulnerable nodes (6,978 versus 6,570)

Three hypotheses were tested and **rejected**.

| Hypothesis | Procedure | Result |
|---|---|---|
| The `end_if` span is too broad | Restrict it to the closing line | 7,026 → 6,978, accounting for only 48 excess positives |
| SolidiFI annotates single lines | Use `lines=[loc]` instead of `range(loc, loc+length)` | 1,347, **a shortfall of 5,223**. The original analysis took this as evidence for the range convention. |
| Container nodes should be excluded from labeling | Inspect actual upstream Slither artifacts | **Upstream FUNCTION_NAME nodes are labeled** (20/112 vulnerable, with spans covering entire functions). |

The following comparison of positive-label rates in the upstream Slither artifacts and our graphs comes from `scripts/compare_upstream_labeling.py`.

| Upstream node type (access_control/curated) | Positive rate | Local node type (reentrancy, line level) | Positive rate |
|---|---:|---|---:|
| `FUNCTION_NAME` | 17.9% | `function_definition` | 54.2% |
| `EXPRESSION` | 5.9% | `expression_statement` | 52.5% |
| `IF` (single line) | 0.0% | `if` (entire block) | 79.7% |
| `END_IF` | 0.0% | `end_if` | 77.4% |
| No contract-level nodes | — | `contract_declaration` | 83.6% |
| Overall | 8.1% | Overall | 58.0% |

Two structural differences are evident. **The upstream graph has no contract-level nodes**, and **upstream IF nodes cover only the condition line**. Our nodes cover the entire if block.
The initial analysis attributed these differences in granularity to Tree-sitter and Slither. It inferred agreement with the graph structure in the paper from the exact match in node and edge counts.
**The source of the excess 408 nodes was still unresolved at this stage.**

**Important historical finding.** At this stage, the analysis concluded that **correcting the difference of 408 would not lower F1**. Narrowing `end_if` removed 48 positive labels, yet F1 rose by 0.05, within the observed noise.
It therefore treated the discrepancy in positive counts and the elevated F1 as **independent issues**.

### 7.2 A 2.2-point difference from the published 96.78, exceeding the observed noise

The central discrepancy was that **the paper’s 96.78 fell below the lookup baseline of 98.69**. The initial analysis assumed that this could not occur with the same data and split.
It hypothesized that the authors **assigned folds differently**, possibly after deduplication by code fragment. The contents of `mando-llm.md` alone could not establish this.
Verification requires the experimental settings section of the paper or the authors’ actual splitting code.

Additional evidence came from the local `nodetype` baseline of 87.84 versus the paper’s MANDO-HGT result of 85.06, **also about 2.8 points higher**.
Given similar discrepancies for two entirely different feature sets, the initial analysis **attributed the discrepancy to the data or labels and discounted the features and model as explanations**.

### 7.2b Distinguishing the two line-level graph files

| File | `end_if` span | Vulnerable nodes | Difference from the published 6,570 |
|---|---|---|---|
| `linelevel_tokenizer_ids.gpickle` | Entire if block | 7,026 | +456 |
| `linelevel_narrow.gpickle` | **Closing line only** | 6,978 | +408 |

**The two graph structures are identical**, with 12,036 nodes, 11,710 edges and the same distribution of node types.
**Only the labels of 48 `end_if` nodes differ.**

- All results in Section 5 used the **broad-span version**, `linelevel_tokenizer_ids.gpickle`.
- The sole run of `linelevel_narrow.gpickle` (99.0510) tested whether duplicate labels on paired `end_if` and `if` nodes inflated the score.
- **The narrow definition was judged more appropriate.** An `end_if` node represents a control-flow join point, distinct from the if statement itself. With broad spans, 1025 `end_if` nodes had **exactly the same spans and labels** as their adjacent `if` nodes. Both nodes were labeled vulnerable in 841 pairs. Upstream Slither’s `END_IF` spans (e.g., `[107,108]` and `[129]`) differ from its `IF` spans.
- **The change of version left the conclusions at this stage unchanged.** F1 moved from 99.0043 to 99.0510, within the noise interval of ±0.12.

**The recommendation at this stage was to use the narrow version consistently in subsequent work.**

### 7.3 Implementation inferred from details omitted in the paper

**Mapping token IDs to 512 dimensions.** The paper states that a tokenizer generates node features but does not specify how to obtain 512 dimensions.
Three schemes were implemented through `--scheme`. The user specified `ids` as the default, with truncation or padding to 512 positions.

| Scheme | Method | Information retention as originally assessed | F1 in a single run |
|---|---|---|---|
| **ids** (default) | Truncate or pad the token ID sequence to 512 positions | Reported as lossless (6278 features for 6278 fragments) | 98.98 |
| ids_norm | Apply the same procedure and divide by `vocab_size` | Reported as lossless | 97.19 |
| hashed_bow | Hash tokens into 512 bins and count occurrences | **Lossy** (25 collision groups) | 99.32 |

The rationale for selecting `ids` was that treating 512 as a sequence length budget best fit the two clues `MAX_INPUT_LENGTH=516` and `embedding_dim=512`.
**The choice was independent of the scores**, since score-based selection would tune the implementation to the evaluation metric.

---

## 8. Frequently used commands

```bash
conda activate mando && cd ~/SmartContract/ge-sc-llm
export TREE_SITTER_LIB_DIR=$PWD/build/linux-x86_64

# ---- Rebuild the data if absent ----
python -m scripts.gen_reentrancy_cfg \
  --source_dir experiments/ge-sc-data/source_code/reentrancy/source_files \
  --output_dir /tmp/reentrancy_cfg_full
python scripts/build_labeled_graph.py --cfg_dir /tmp/reentrancy_cfg_full \
  --output experiments/ge-sc-data/source_code/reentrancy/hcg_compressed_graphs.gpickle
python scripts/encode_tokenizer_features.py --scheme ids
python scripts/make_graph_labels.py --source_dir experiments/ge-sc-data/source_code/reentrancy/source_files
bash scripts/make_linelevel_graphs.sh

# ---- Training ----
# Phase 2, line level (10-fold, vulnerable files only)
bash scripts/train_linelevel.sh \
  experiments/ge-sc-data/source_code/reentrancy/linelevel_tokenizer_ids.gpickle \
  inside_token tok_ids
# Phase 1, contract level (5-fold, 1:1)
bash scripts/train_contractlevel.sh \
  experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_codet5p-770m_hcg_compressed_graphs.gpickle \
  inside_token tok_ids
# Structure-only baseline
bash scripts/train_linelevel.sh   .../linelevel_hcg.gpickle nodetype hcg_nodetype
bash scripts/train_contractlevel.sh .../hcg_compressed_graphs.gpickle nodetype hcg_nodetype

# ---- Cascaded inference ----
python scripts/cascade_detect.py

# ---- Verification ----
python scripts/validate_pipeline.py            # 4 pipeline consistency checks
python scripts/verify_source_correspondence.py # Compare each graph node against the source files
python scripts/measure_fold_leakage.py         # Cross-fold code duplication and lookup baseline
python scripts/repeat_linelevel.sh 3           # Measure variation across runs

tensorboard --logdir logs/linelevel_tok_ids
```

---


## 9. Script inventory (`scripts/`)

**Data construction** — `gen_reentrancy_cfg.py` `build_labeled_graph.py` `line_mapping.py`
`filter_buggy_contracts.py` `make_graph_labels.py` `make_linelevel_graphs.sh`

**Node features** — `encode_tokenizer_features.py` (the paper’s tokenizer-only method),
`encode_llm_tokens.py` (the paper’s encoder baseline) and `transplant_tokens.py`

**Training and inference** — `train_linelevel.sh` `train_contractlevel.sh` `run_all_linelevel.sh`
`run_all_contractlevel.sh` `cascade_detect.py` `verify_inference.sh` `repeat_linelevel.sh`

**Verification and diagnostics** — `validate_pipeline.py` `verify_source_correspondence.py` `verify_token_interface.py`
`review_tokenizer_features.py` `measure_fold_leakage.py` `diagnose_inflation.py`
`eval_by_nodetype.py` `compare_upstream_labeling.py` `probe_*.py` `cmp_*.py`

**Environment and external resources** — `fetch_grammar.sh` `fetch_model.sh` `fetch_vuln_labels.sh` `fetch_upstream.sh`

---

## 10. Proposed next steps in priority order

### 🔴 P0'' — Correct control-flow edge types (the best-supported finding from Section 6.9)

The local implementation collapses `next`, `next_line`, `end_if` and `first_next_line` into `next`. It also misclassifies `neg_next` edges as `next`. The authors have 1,260 such edges, whereas the local graph contains only 110 `if_false` edges, a difference of 1,150.
At this stage, this was the only confirmed structural discrepancy with the authors’ graph. **Nodes and call edges had been verified to agree exactly.**
The original assessment therefore identified this as the only graph construction issue warranting a change.

### 🔴 P0' — Rerun the graph construction baseline

0. The default for `add_dummy_edges` was reported as disabled (Section 6.5). All results in Section 5 were obtained with it enabled.
   **Rerun with the new default and `linelevel_narrow`** to preserve comparability across successive runs.
   F1 was expected to remain near 98.9, since memorization (Section 6.2) and edge semantics are distinct phenomena.

### 🔴 P0 — Prerequisites considered essential to the validity of the conclusions

1. **Deduplicate by code fragment when assigning folds** to prevent identical fragments from appearing in both training and validation. At this stage, this was considered the most likely explanation for the paper’s 96.78 and a prerequisite for restoring the benchmark’s ability to distinguish methods.
2. **Repeat all experiments with multiple seeds (at least 5 runs) and report the mean ± standard deviation.** Use the repository’s `t_test.py` for significance tests. The original assessment considered differences below 0.5 points uninterpretable given the observed noise of ±0.12.

### 🟡 P1 — Cover the remaining experiments in the paper

3. Extend the experiments to the other 6 vulnerability categories. The entire procedure is scripted, so the principal requirement is compute time. Check the counts against the other 6 rows in Appendix C and test the earlier conjecture that 96.78 might be a mean over 7 categories.
4. Add both the Solidity-T5 and StarCoder tokenizers to complete the three-way comparison in the paper.

### 🟢 P2 — Complete the functionality

5. **End-to-end detection for individual contracts.** Accept a new `.sol` file and return a result directly. The current `infer_smart_contract.py` uses the earlier Tree-sitter CFG with `nodetype` features. This is **incompatible** with the HCG and tokenizer features and requires adaptation.
6. Continue investigating the excess of 408 vulnerable nodes. This was initially assigned low priority on the assumption that the discrepancy had been shown to leave F1 unaffected.

### ⛔ Work to defer

**Model changes such as relation semantics encoding.** Before completion of P0, memorization was considered to have saturated the benchmark at 98.98.
The lookup baseline alone reached 98.69, leaving little room for an improvement to be observed.

---

## Appendix — Data sources

- Corpus in `experiments/ge-sc-data/source_code/reentrancy/source_files/`, comprising 142 `.sol` files. The 71 vulnerable files comprise 31 from SmartBugs Curated and 40 from SolidiFI. The 71 clean files come from SmartBugs Wild.
- Annotations in `data/smartbug-dataset/vulnerabilities.json` and `data/SolidiFI-benchmark/buggy_contracts/Re-entrancy/BugLog_*.csv`. Both repositories had been cloned.
- Upstream references in `/tmp/mando-upstream/ge-sc/` and `/tmp/mando-upstream/ge-sc-transformer/`. These sparse clones must be fetched again after a restart.

**Verified findings.** The MD5 digest of the corpus copy of `buggy_20.sol` matched that of the official SolidiFI file. BugLog line numbers could be used directly.
The semantics of `lines = range(loc, loc+length)` were verified empirically. The corpus contained only 1 pair of identical contracts
(`buggy_22.sol` and `buggy_36.sol`).

## The current design supports both contract and snippet modes


## 11. Handover of recent training changes and labeling tools by Codex (2026-10-08)

Modified by **Codex**. This section records the findings as of 2026-10-08. Earlier interim accounts remain for historical reference. The empirical evidence in this section takes precedence. See `docs/training_changes_2026-10-07.md`, especially Sections 10 and 11, for the affected locations, timing, validation and rollback procedure.

### 11.1 Previously completed training changes

- Contract pooling now retains tensors and uses `torch.stack` in place of `.tolist()` and `torch.tensor`. This restores gradient flow from the classification loss to HGT. The change applies only to this pooling path in contract classification. Node training was unaffected.
- Both tasks currently use `patience=7` and `delta=0.001`. The OneCycle schedules are 0.0005 → 0.01 → 0.0005 for contracts and 0.0002 → 0.005 → 0.0002 for nodes. The precise trajectories are implementation choices. The paper did not specify a complete schedule.
- Node validation now performs a new forward pass with `eval()` and `no_grad()` after updating the parameters. The next epoch restores `train()`.
- Each fold saves `best.pt` at the minimum validation loss and `last.pt` when training ends. It then restores the best weights for reevaluation. Best-checkpoint selection is independent of the `delta` and patience counters. The last checkpoint is written only at the end of the fold and does not provide a complete state for resuming every epoch.
- The current entry point retains live logging and per-epoch parameter records. Some earlier local changes to graph construction and labeling were made by others. Their attribution remains unchanged.

### 11.2 Updated audit findings

- The original repository supports both CFG and combined CFG+CG inputs for the line-level task. The main approach in the paper describes a combined graph. A claim that line-level analysis requires CFG alone is inaccurate.
- The local narrow graph and the authors’ full combined graph were aligned element by element across 18,312 nodes and 19,267 edges. Normalized node contents and connectivity with edge types ignored agree. Control-flow types, labels and raw string or token representations differ. Full agreement with the experimental conditions of the paper has yet to be established.
- Both versions share the same call-matching defect. That defect cannot explain differences in connectivity between the two existing combined graphs.
- A total of 410 node labels differ, with a net difference of 408 positives. Endpoint behavior and replay of recovered annotations account for the differences. The earlier assertion that the difference of 408 was untraceable or had no effect on F1 is untenable. Isolating its contribution to F1 requires a fixed-fold ablation.
- The authors’ annotations for `buggy_18` include out-of-bounds lines. Agreement with the authors’ artifacts does not imply greater accuracy for the current source. Of 71 vulnerable files, 68 have recoverable annotations that match the local annotations and 3 differ.
- The earlier suggestion that 96.78 might be the mean across 7 classes is incorrect. Table 5 reports it for reentrancy alone on Dataset A with CodeT5p. Describing features truncated to 512 positions as “lossless” was also too strong.
- The earlier statement that dummy edges are disabled by default is outdated. The current `CFG_solidity.py` defaults to `MANDO_DUMMY_EDGES=1`. This setting was unchanged in the present revision.

### 11.3 Latest completed experiments on the authors’ combined graph

| Experiment tag | Buggy-F1 | Macro-F1 |
| --- | --- | --- |
| `author_hcg_contract_v1` | 94.8089% | 95.0137% |
| `author_hcg_line_v1` | 96.8931% | 97.0788% |

The line-level combined graph was extracted from the authors’ full CFG+CG graph using the same 71 vulnerable files. The earlier line-level score of 96.8031% for `upstream_best_20261008_v1` used the authors’ standalone CFG file. Keep these results separate.

### 11.4 New implementation in `scripts/labeling_v2/`

All new implementation files, tests and outputs reside in this directory. Codex made these changes and left all other existing code intact.

- `author_compat` replays labels using the authors’ endpoint and single-line records. It yields 6570 positives and 410 label changes relative to the narrow graph. It retains the authors’ anomalies and 1 positive from another class for compatibility.
- `source_range` uses JSON and CSV annotations checked against the source, retains only reentrancy and preserves narrow spans. It yields 6976 positives after removing 2 positives belonging exclusively to other classes in the older version.
- Both versions preserve the 7 local edge types and existing tokens. Neither restores all 8 reference relations or regenerates features.
- Output files follow `scripts/labeling_v2/artifacts/labels_v1/<mode>/{contractlevel.gpickle,linelevel.gpickle,graph_labels.json,manifest.json,...}`. Node and edge counts are 18312/19267 for the full graph and 12036/11710 for the line-level graph.
- Separate copies preserve the changed node annotations in the full graphs. Effective contract-level supervision is unchanged, so contract training generally need not be repeated. Changes to line-level supervision require new experiments.
- Checks of individual node labels, invariance of non-label attributes, the actual training label reader, serialization and reloading all passed, as did 12 regression tests. Four source files differed only in pragma versions at the same positions. These differences were recorded separately.
- No new training was launched in this revision. See `scripts/labeling_v2/README.md` for commands. Run `labels_author_compat_v1` first and `labels_source_range_v1` second, in sequence.
- The new labeling tools leave several evaluation limitations unresolved, including random fold assignments, repeated templates and selection of the best weights on the same held-out fold used for scoring.


## 12. Claude session record (2026-10-09 to 2026-10-10)

Modified by **Claude (Opus 5.5)**. This section records the conclusions, results and unresolved questions of the session in the order in which they arose. Where an earlier section conflicts with this one, this section takes precedence.
Append subsequent exchanges to “12.12 Follow-up questions” at the end of this section.

The user specified on 2026-10-09 that all test code and any scripts whose inclusion in production remains undecided belong under `Test_code/`.

### 12.1 Upstream repository and local additions

- The baseline is `MANDO-Project/ge-sc-llm` at HEAD `6c8d241`. All local changes were uncommitted.
- **9 upstream files** were modified. Section 2 lists 8 because it omits `sco_models/model_hgt.py`. The complete list is `auto_version_solc.py`, `graph_classifier.py`, `node_classifier.py`, `CFG_solidity.py`, `solidity_nodes.py`, `classifier_cli.py`, `model_hgt.py`, `tools.py` and `visualization.py`.
- New additions include `scripts/`, `Test_code/`, `HANDOVER.md`, `docs/training_changes_2026-10-07.md` and `tests/test_early_stopping.py`. The entries `data/`, all `*.gpickle` and `*.json` files, `models/`, `logs/`, `outputs/` and `build/` are ignored by `.gitignore`. Their contents were generated locally or downloaded.
- `ge-sc-llm-backup/` is a snapshot from around 9/16 that **already contains early modifications**. To inspect the original version, use `git show HEAD:<file>`.
- `ge-sc-transformer/` is the upstream repository for the preceding work, MANDO-HGT. Its working tree is clean.

### 12.2 Review of hyperparameters, early stopping and best-checkpoint weights

| Setting | Paper | Observed behavior at upstream HEAD | Current implementation |
|---|---|---|---|
| Feature dimension / hidden dimension / layers / heads | 512 / 128 / 2 / 8 | Same | Same |
| Folds | 5 contract-level, 10 line-level | Same | Same |
| Patience / delta | 7 / 0.001 | Line-level 7/0.001, contract-level 10/0.005 | 7/0.001 for both |
| Contract-level learning rate | 0.0005–0.01 | Scheduler never stepped, constant 0.0004 | 0.0005→0.01→0.0005 |
| Line-level learning rate | 0.0002–0.005 | 0.0002→0.005→approximately 2e-8 | 0.0002→0.005→0.0002 |
| Epoch limit | **Unspecified** | CLI default 100, README and quickstart examples 50 | Scripts specify 50 |

- A line-by-line review found that the early stopping decision, saving of best and last checkpoints, reevaluation after line-level updates and the contract-level gradient fix were implemented correctly.
- In `classifier_cli.py`, `hidden_units=8`, `dropout=0.6` and `weight_decay=0.001` are unused settings. Actual dropout is 0.2. Weight decay is 5e-6 at the contract level and 0 at the line level.
- **Neither the paper nor the original code uses restoration of the best weights.** The original code evaluates the weights at stopping. Scores differ substantially between the two conventions. Report both best and last in future work using `scripts/eval_best_last.py`.
- The 512-dimensional features are raw token IDs truncated or padded without normalization. The authors’ graphs contain no tokens against which to check this step.
- Unresolved issue. The total number of OneCycle steps equals the epoch count. The peak therefore occurs at different epochs for 50 and 100 epochs. The paper does not establish which setting was used.

### 12.3 Fold seed fix (2026-10-09, applied to production code)

- In `graph_classifier.py`, `StratifiedKFold` now takes `random_state=seed` and operates on a list of contracts sorted by filename.
- In `node_classifier.py`, `KFold` now takes `random_state=seed` and the contract list is sorted first.
- The changes are marked `FOLD SEED FIX (2026-10-09)`. The previous statements remain as comments.
- Section 6.1 incorrectly stated that `torch.manual_seed` fixed the shuffle in KFold. Before the fix, runs through the main entry points used different folds and could not be compared directly. After the fix, the same seed reproduced the splits exactly. Independent runs by Codex and Claude produced bitwise identical results.

### 12.4 Graphs released by the authors (all 7 categories downloaded)

The files are under `data/upstream_mando_llm/{graph_detection,node_detection}/`.

- `graph_detection/*_tree_sitter_cfg_cg_*` contains fused CFG+CG graphs for all contracts, with 8 edge types. The counts of nodes, edges and vulnerable nodes for all 7 categories **match Table 1 of the paper exactly**.
- `node_detection/*_tree_sitter_cfg_*` contains CFG-only graphs for vulnerable contracts, with 4 edge types and no declaration nodes. These were constructed independently of the fused graphs and are not subgraphs of them. The access control file in this set was neither downloaded nor needed.
- **Both stages in the paper use fused graphs**, with the line-level stage restricted to vulnerable contracts. The supporting evidence consists of the following.
  - The descriptions in §§4.5 and 5.5 of the paper.
  - Row counts in the authors’ line-level node2vec feature matrices in the repository, namely 12,036 for reentrancy and 9,332 for unchecked_low_level_calls. These match the vulnerable-contract subsets of the fused graphs. The CFG-only counts are 11,948 and 9,351.
  - The settings `GRAPH_TYPE='cfg_cg'` and `K_FOLDS=10` in `experiments/token_baselines.py`.
- The CFG-only graphs in `node_detection` are demonstration assets for the quickstart and single-file inference with nodetype features. The previous reentrancy score of 96.80 obtained on these graphs falls outside the paper’s protocol.
- Limitation. Line-level feature matrices remain for only 2 categories. There is no direct record of the graph used to train MANDO-LLM itself at the line level. The conclusion above is inferred from the paper and baseline artifacts.
- Select vulnerable contracts for line-level subgraphs using **contract labels**. Selecting by the presence of positive nodes excludes one vulnerable contract without any positive nodes in each of access control (56/57) and unchecked_low_level_calls (94/95). The latter criterion in `scripts/filter_buggy_contracts.py` therefore omits one contract in each category.

### 12.5 Provenance of the authors’ graph node labels

The paper devotes only one sentence in §5.1 to this step and does not specify an algorithm. Upstream HEAD contains no code that writes `node_info_vulnerabilities`. The following general rule was reconstructed from 7 author-released graphs.

1. Retrieve annotated original line numbers. For SolidiFI, take `range(loc, loc+length)` for each BugLog row. For SmartBugs, use `lines` from `vulnerabilities.json`.
2. Convert the coordinates to those of the source after comment and blank-line removal.
3. For each node, use only the endpoints `[first line, last line]`. For `end_if` and `end_loop`, use the single 0-based starting line of the statement.
4. If either endpoint matches an annotated line, label the node as vulnerable and attach the entire annotation record.

- Steps 3 and 4 produced **0 discrepancies** across 7 fused graphs and 6 CFG-only graphs. Using the full line interval produced 111–260 discrepancies per category.
- Unconfirmed inference. The preceding implementation intersected a list of node lines with the set of vulnerable lines. Slither supplied the full list. After migration to tree-sitter, only the start and end numbers were stored, reducing the intersection to endpoint matching.
- Consequently, a multiline node is positive only when its first or last line is annotated. The authors’ graphs contain no positive `contract_declaration` nodes.

Two issues were identified in the authors’ data.

- **The rule cannot reproduce the annotations of 17 files among 423 vulnerable contracts.** Of these, 13 are SolidiFI files named `buggy_12/18/26.sol` with overlapping lines in BugLog. The authors’ coordinate conversion breaks down near the overlaps. All subsequent annotated lines disappear and are replaced by line numbers beyond the file length. These numbers overlap by 67%–100% with the original SolidiFI TOD BugLog line numbers. The other 4 files are from SmartBugs.
- In each category, `buggy_20.sol` is missing 2 lines because lines containing both code and `/* */` comments were omitted from the conversion.
- The exact failure points in the 13 files remain unexplained. A rule that stops at the first repeated line explains only 8 of them.

Dataset review found agreement among local source code, SolidiFI CSVs and the preceding implementation’s annotation JSON. Preprocessed text matched the authors’ `cleaned_buggy_curated` exactly. Only 2 records differed by 1–2 lines between the local and earlier SmartBugs JSON copies. **The review found no problems in the dataset or local graph construction and attributed the discrepancies with the authors’ graphs to node labeling.**

### 12.6 Two labeling implementations with the same core rules

| Aspect | `Test_code/label_pipeline` (Codex) | `Test_code/labeling_v3` (Claude) |
|---|---|---|
| Core rule | The four steps above | Same rule, implemented independently |
| Positive counts for reconstructed labels across 7 categories | 3114 / 5722 / 4106 / 10889 / 6784 / 6020 / 2435 | Identical in `clean` mode |
| Anomalous author annotations | Used only for comparison, without replication | Additional `author` mode and `author_overrides.json` (17 files), with 0 node-level differences from the authors across all 7 categories |
| Provenance verification and tests | More comprehensive | No unit tests |

- The two implementations were developed independently in succession. Their `clean` functionality overlaps. The recommendation was to use `label_pipeline` for reconstructed labels and retain only the exception table and `author` mode from `labeling_v3`.
- Node counts differing between reconstructed and author labels were access_control 137, arithmetic 327, denial_of_service 0, front_running 491, reentrancy 216, time_manipulation 220 and unchecked_low_level_calls 91.
- `label_pipeline` also identified two potentially transposed lengths in the reentrancy file `BugLog_18.csv` and an extra column in `tx.origin/BugLog_36.csv`.
- Local graphs currently exist only for reentrancy and access control. For the remaining 5 categories, the rules were verified only on nodes in the authors’ graphs. **Local graph construction remains outstanding.**

### 12.7 Training results (seed=1, fixed folds)

Values are fold means of Buggy-F1 / Macro-F1. Contract-level training does not use node labels.

| Task | Graph | Labels | best | last | Paper |
|---|---|---|---|---|---|
| Reentrancy, contract-level | Local | — | 94.16 / 94.35 | 89.69 / 89.40 | 91.67 / 91.49 |
| Reentrancy, line-level | Local | author | 95.47 / 95.64 | 96.47 / 96.65 | 96.78 |
| Reentrancy, line-level | Local | clean | 99.10 / 99.14 | 99.26 / 99.25 | — |
| Access control, contract-level | Local | — | 95.46 / 95.62 | 84.96 / 85.08 | 86.71 / 85.63 |
| Access control, line-level | Local | author | 96.40 / 97.17 | 96.10 / 96.89 | 94.53 |
| Access control, line-level | Local | clean | 99.03 / 99.17 | 98.86 / 99.01 | — |
| Access control, contract-level | Authors | — | 93.56 / 93.83 | 86.29 / 85.79 | 86.71 / 85.63 |
| Access control, line-level | Authors | author | 96.02 / 96.89 | 95.11 / 96.11 | 94.53 |

- Artifacts are stored in `Test_code/labeling_v3/runs/v1/` and `scripts/access_control_test/runs/author_graph_v1/`.
- Contract-level last-checkpoint scores are close to the paper’s results. Best-checkpoint scores are 2.5–8.7 points higher, suggesting that the paper more likely reported weights at stopping.
- Line-level scores with author labels are close to those in the paper. With reconstructed labels they reach 99.
- Limitations. These runs use a single seed. With `author` labels, standard deviations across folds range from 6–11 points at the line level and 4–8 points at the contract level. Differences of 1–2 points are inconclusive. The validation fold also governs early stopping and epoch selection, so the reported scores do not constitute an independent test.

### 12.8 Benchmark saturation explains line-level scores of 99 rather than a code defect

The diagnostic script `Test_code/benchmark_headroom/diagnose.py` uses the same folds and weights without training. Results are in `diagnosis.json`.

Line-level Buggy-F1 averaged over folds

| Experiment | Positives in SolidiFI files | Validation positives with an identical-code positive in training | HGT | Lookup | Regex | HGT on SolidiFI only | HGT on SmartBugs only (positive count) |
|---|---|---|---|---|---|---|---|
| Reentrancy, local graph, clean | 99.51% | 99.78% | 99.10 | 81.04 | 88.98 | 99.62 | 60.00 (33) |
| Reentrancy, local graph, author | 99.50% | 99.77% | 95.47 | 79.04 | 87.25 | 96.88 | 42.42 (33) |
| Reentrancy, authors’ graph, author | 99.50% | 99.80% | 96.89 | 82.36 | 87.79 | 97.53 | 45.78 (33) |
| Access control, local graph, clean | 99.29% | 98.94% | 99.03 | 99.25 | 81.97 | 99.41 | 25.81 (22) |
| Access control, local graph, author | 99.33% | 98.99% | 96.40 | 96.68 | 80.10 | 97.18 | 14.29 (20) |
| Access control, authors’ graph, author | 99.33% | 98.99% | 96.02 | 96.64 | 80.11 | 96.95 | 0.00 (20) |

- Lookup maps “node type + code text” to the majority label in the training fold. The regular expression classifies code containing `re_ent` or `txorigin` followed by digits as positive. Neither method uses graphs or neural networks.
- For access control, lookup scores at least as high as HGT. For reentrancy, lookup scores 81 because identical code occurs in both positive and negative examples and requires context. HGT shows a gain in this setting.
- **The authors’ and local graphs produce nearly identical values on these measures.** The data composition is the same and baseline scores differ by less than 2 points. The review attributed this pattern to the dataset itself.
- The session attributed the paper’s score of 96.78, below 99, to the ceiling imposed by the 17 files with damaged annotations, rather than to greater task difficulty.

Contract-level results (correctly classified contracts in held-out folds)

| Experiment | HGT Buggy-F1 | Regex | Vulnerable SolidiFI contracts | Vulnerable SmartBugs contracts | Clean contracts |
|---|---|---|---|---|---|
| Reentrancy, local graph | 94.29 | 72.07 | 40/40 | 26/31 | 68/71 |
| Reentrancy, authors’ graph | 94.96 | 72.07 | 40/40 | 26/31 | 69/71 |
| Access control, local graph | 95.50 | 82.47 | 40/40 | 13/17 | 56/57 |
| Access control, authors’ graph | 93.58 | 82.47 | 40/40 | 11/17 | 56/57 |

- A single regular expression correctly classified all 40 SolidiFI contracts. The main challenge lay in the 17–31 SmartBugs contracts.
- The review ruled out leakage through the pathways examined. Features came only from each node’s own code. Validation labels were masked during training. Splitting by contract kept its nodes together in one fold.

### 12.9 Splitting and two proposed evaluation improvements

- **Current split.** Contracts are the splitting unit. The contract-level tasks divide 142/114 contracts into 5 folds. The line-level tasks divide 71/57 vulnerable contracts into 10 folds. All nodes of each contract belong to the same fold. The same injection template may occur in different contracts in training and validation.
- **Source-stratified reporting.** Training and splits remain unchanged. Compute separate metrics on held-out predictions from SolidiFI injections and real-world SmartBugs contracts. This prevents injected positives, which account for 99% of positives, from obscuring performance on real vulnerabilities.
- **Template-disjoint splits.** Assign every occurrence of an injection template to one fold so that validation templates are unseen during training. First normalize numeric suffixes in identifiers, for example `re_ent33` → `re_ent`. Otherwise variants differing only in the number can span folds. The snippet split in §6.6 groups raw text, which explains why the score remained at 97.8.

### 12.10 Scope for methodological contributions

The assessment found no meaningful room for improvement in the aggregate score for Dataset A. Potentially more discriminating evaluations, in order of increasing cost, include the following.

1. Report results separately by source at no additional training cost. SmartBugs has only 33 / 22 positive nodes, so estimates are variable.
2. Evaluate across sources by training on SolidiFI and testing on SmartBugs.
3. Use template-disjoint splits.
4. Switch to Dataset B (DAppSCAN). The paper reports line-level scores of 84.77 for reentrancy and 71.78 for access control, leaving room for improvement. Data and graphs would need to be prepared anew.

### 12.11 Files added in this iteration

- The only production change was the fold seed fix in §12.3.
- Under `scripts/`, the files `eval_best_last.py`, `access_control_test/prepare_author_graph.py` and `access_control_test/run_author_graph.sh` predate the Test_code convention and may be moved.
- `Test_code/author_graph_audit/` audits the authors’ graphs across 7 categories and identifies the graph used for line-level evaluation.
- `Test_code/dataset_check/` checks the dataset and CSVs and probes failure points in author annotations.
- `Test_code/labeling_v3/` contains the labeler, exception table, labeled graphs under `artifacts/v1/` and training runs under `runs/v1/`.
- `Test_code/benchmark_headroom/` contains the saturation diagnostics.

### 12.12 Follow-up questions

(Append subsequent exchanges here.)

#### 2026-10-10 | Feasibility of the DFG/DDG proposal and comparison of Slither with tree-sitter (analysis only, no code changes)

**Question 1. Is the DDG proposal under `scripts/DFG/` feasible? How should work proceed given uncertain labels and an F1 score already at 99?**

The proposal in the two documents adds only `def_use` edges between existing nodes, preserving the node set, features and HGT. It uses scope resolution and reaching definitions, starting with intraprocedural analysis and comparing E0/E1/E2 with a random-edge control. The design is deliberately limited in scope, amenable to ablation and feasible to implement.

The review identified several risks.

- **The first version targets dependencies that do not align well with the vulnerability patterns.** The MVP tracks only local variables and formal parameters. Key reentrancy dependencies involve state variables and mappings (read balance → external call → write balance), deferred to the second phase in the proposal. The MVP alone would add few edges to reentrancy-related code. It could cover access control patterns such as a formal parameter → `require(tx.origin == …)`.
- **Reaching definitions require a correct intraprocedural CFG, and the local CFG has known defects.** A total of 1,150 false-branch edges are labeled `next`. The relation `recursive_method_call` represents contract–function containment rather than control flow, and call edges are intermingled in the graph. Before data-flow analysis, extract a clean intraprocedural CFG and verify branches and loop back edges.
- **Node granularity is coarse.** An `if` node spans the entire conditional block and `function_definition` spans the entire function. The graph does not store AST references or byte intervals. Mapping definitions and uses back to nodes requires retrieving this information from tree-sitter.
- `reflect_graph` adds reverse edges under the same relation name. The new `def_use` relation requires separate handling, as already noted in the proposal.

Label uncertainty is no longer a barrier to starting this comparison.

- The authors’ rule has been reconstructed and the 17 anomalous files identified. Reconstructed labels can be independently generated and verified from public data.
- The DDG experiment makes a **relative comparison** between E0 and E1. The two conditions share nodes and labels and differ only in edges. The proposal assumes that fixing the labeling policy makes the comparison independent of absolute label correctness. Use reconstructed labels for the primary analysis and author labels to check whether the direction of the effect persists.

The principal obstacle is the lack of room for improvement. Resolve the evaluation protocol before implementing the DDG.

- Dataset A yields an aggregate line-level score of 99, with lookup at a similar level. Contract-level standard deviations across folds range from 4–8 points. A DDG benefit could escape detection under this protocol.
- Errors are concentrated in real-world SmartBugs contracts (line-level F1 of 60 / 26 and contract-level correct counts of 26/31 and 13/17). Samples of 33 / 22 positive nodes provide insufficient statistical power for individual categories.

Recommended sequence

1. **Specify the evaluation protocol and establish an E0 baseline** before introducing DDG edges. Fix reconstructed labels and folds, use at least 5 seeds, and report both best and last. In addition to aggregate scores, consistently report source-stratified results and cross-source evaluation (train on SolidiFI → test on SmartBugs). Pool real-world SmartBugs contracts across the 7 categories to obtain an adequate sample.
2. **Estimate the minimum detectable difference.** Use E0 variability across seeds to determine what magnitude of improvement would be distinguishable. Switch to Dataset B if even a 3–5 point difference is undetectable.
3. **Run low-cost feasibility probes before full implementation.**
   - Start with a random-edge negative control. If arbitrary edge additions leave scores unchanged, the evaluation may be insensitive to graph structure.
   - On the compilable subset, add edges using the available Slither data dependencies as an approximate upper-bound reference. If the precise dependencies from Slither yield no benefit, the proposed investment in tree-sitter reaching definitions may be unnecessary.
4. Implement the documented design only after the probes show a signal. Include exact matching of state variables and mappings from the first version to address reentrancy.
5. Prefer Dataset B (DAppSCAN) for the final primary experiments. The paper reports line-level scores of 72–92 on real-world code, leaving room for improvement.

Unresolved issues include the unknown benefit of the DDG, the unquantified effect of local CFG branch-edge defects on data-flow analysis, and the need to prepare Dataset B data and graphs.

**Question 2. Would using Slither to construct CFG+CG improve results over tree-sitter?**

- **Direct evidence is lacking.** The paper does not make this controlled comparison. Table 5 reports 85.06 for MANDO-HGT (Slither) and 96.78 for MANDO-LLM (tree-sitter), but both graph construction and features changed.
- **A difference would probably be difficult to detect on Dataset A.** Most of the score comes from identifying injection templates through token features. Changing only edge types produced a difference of 0.05 points. Purely structural features (nodetype) yielded only 80–88. Graph construction quality did not appear to be the limiting factor on this benchmark.
- **The analysis assessed Slither as more semantically precise.** It resolves calls, uses an intermediate representation, provides data dependencies and handles inheritance and modifiers. Local substring matching can fan out over overloads, add spurious links and miss edges. These advantages may matter for real contracts and cross-source evaluation, but this remains unverified.
- **Cost.** Slither requires compilation. Dataset A requires several solc versions. The preceding study produced only 56 Slither graphs from 57 vulnerable access control contracts. The numerous dependencies of Dataset B DApp projects were expected to increase compilation failures, motivating the paper’s adoption of tree-sitter.
- **Direct comparison with the paper is inappropriate.** Slither partitions nodes differently. IF contains only the condition lines and contract-level nodes are absent. Both node counts and label counts would change.
- Recommendation. Retain the main pipeline. Use Slither as a reference on the compilable subset both for an upper-bound DDG probe and for a controlled comparison of graph construction quality with features, folds and labeling policy held fixed.

#### 2026-10-11 | Specifying the evaluation protocol and the relationship between cross-source evaluation and the original experiment (analysis only)

**Question. Is an evaluation method not already in place? Would training on SolidiFI and testing on SmartBugs depart from the original experiment?**

- Retain the existing method of splitting by contract into 5 or 10 folds and reporting mean Buggy-F1 and Macro-F1 across folds. Specifying the protocol means fixing one value for each of four unresolved choices to compare the original graph fairly with the same graph augmented by the DDG.

| Choice | Options | Observed impact |
|---|---|---|
| Node labels | Reconstructed / author | 2.5–3.5 points at the line level |
| Checkpoint to evaluate | best / last | 4.5–10.5 points at the contract level |
| Graph | Local / author | Within 2 points |
| Number of seeds | 1 in all runs so far | Standard deviations of 4–11 points across folds |

- The user’s concern is valid. Cross-source evaluation is **a separate experiment**. The three proposed approaches depart from the original experiment to different degrees.
  - Source-stratified reporting preserves training and splits. The two additional rows provide supplementary statistics for the original experiment.
  - Cross-source evaluation and template-disjoint splitting change the training data and splits. These new experiments cannot be directly compared with the paper’s numbers. Rerun the baseline under each new protocol.
- Correction to the preceding recommendation. Cross-source evaluation is unsuitable as the primary experiment on Dataset A. The test sets contain only 31 / 17 contracts and 33 / 22 positive nodes. Large differences in coding style between sources may produce scores near the floor. Contract-level detection requires clean contracts, all of which come from SmartBugs Wild, precluding training solely on SolidiFI at that level. Use this approach only as a one-off stress test.

Revised sequence

1. Retain the paper’s original protocol for the primary experiment, fix all four choices and use at least 5 seeds.
2. Consistently include two additional rows broken down by source.
3. Use the multi-seed baseline to estimate the minimum detectable difference and assess room for improvement on Dataset A. Little was expected.
4. If the benchmark is saturated, switch datasets while retaining the protocol. Apply the original protocol to Dataset B, where the paper reports 72–92, leaving room for improvement and allowing direct comparison with the paper.

Outstanding issues. Dataset B (DAppSCAN) source code and annotations were unavailable locally. The `.gitignore` file excludes `experiments/DAppSCAN/`. The authors’ Drive had yet to be checked for Dataset B graphs.

#### 2026-10-11 | Availability of Dataset B data and graphs (read-only check using `Test_code/dataset_check/check_dataset_b.py`)

**Conclusion of this check. No Dataset B resources released by the authors were found. Reconstruction from the original DAppSCAN data would not reproduce Table 2 of the paper exactly.**

- Local copies. Neither repository contained DAppSCAN or Dataset B files. The contract counts under `experiments/ge-sc-data/source_code/<bug>/source_files` all matched Dataset A (114/120/92/88/142/100/190), far below Table 2 (244/372/316/252/326/172/246).
- Upstream repository. The only reference was the `experiments/DAppSCAN/` entry in `.gitignore`, suggesting a local directory that the authors did not commit. The only remote branch was `TOSEM-release`. The README did not mention Dataset B.
- Authors’ Drive. The directory page saved on 10-09 showed only graphs and contract labels for the 7 Dataset A categories under `graph_detection` and `node_detection`, without DAppSCAN or Dataset B.
- The original DAppSCAN data are public at [InPlusLab/DAppSCAN](https://github.com/InPlusLab/DAppSCAN). The directory `DAppSCAN-source` contains `contracts`, `audit_report` and `SWC_source`. Its README lists 682 DApps, 21,457 Solidity files and 1,646 SWC instances. The paper’s abstract gives different counts of 39,904 files and 1,618 weaknesses.
- Three processing steps were undisclosed. These were the mapping of SWC categories to the 7 categories (the paper cites MultiTagging), the selection of 614 vulnerable files, and the number of SolidiFI contracts and choice of clean contracts for each category. The review therefore expected the reconstructed contract, node and vulnerable-node counts to differ from Table 2.
- Unresolved issue. The annotation format in `SWC_source` had not been verified. Whether it provides line numbers determines the feasibility of line-level analysis. The DAppSCAN paper notes that the files may not compile directly, leading this review to regard tree-sitter as the only feasible route.

Additional finding. Each of the two Drive folders contains 7 files named `<bug>_cfg_cg_compressed_graphs.gpickle` **without `tree_sitter` in the name**. These were not downloaded locally. They may be Dataset A graphs constructed with Slither in the preceding work, but this is unconfirmed. If so, they could support a direct comparison of Slither and tree-sitter without local installation of several solc versions for graph construction.

Possible approaches
1. Request Dataset B graphs or processing scripts from the authors. This would minimize effort and allow direct comparison with the paper.
2. Reconstruct a Dataset B analogue from DAppSCAN. Verify the `SWC_source` annotation format first, then map categories and construct graphs. This requires substantial work and allows comparison only against locally rerun baselines.
3. First download and inspect the 7 non-tree-sitter graphs on Drive. This is the least costly initial step.

#### 2026-10-11 | Initial steps in DDG design (proposal only, no code changes, awaiting user confirmation)

**Question. If the immediate focus is the DDG, how should it be designed, where should work begin and must the evaluation protocol be settled first?**

The entire evaluation protocol need not be finalized separately. However, freeze the baseline before any DDG experiment. This requires relatively little work.

| Item | Setting |
|---|---|
| Node labels | Reconstructed labels |
| Graph | Locally constructed fused graph |
| Folds | Fixed by seed |
| Seeds | At least 5 |
| Weights | Record both best and last |
| Supplementary statistics | Breakdown by source |

Three proposed revisions to the two documents under `scripts/DFG/`

1. **Include intraprocedural state variables and mappings from the first version.** Tracking only local variables and formal parameters adds few edges to reentrancy-related code. Treat accesses within a function as referring to the same location only when the access expressions are textually identical. Otherwise, add no edge. Interprocedural state dependencies remain deferred.
2. **Reaching definitions require CFG connectivity alone, irrespective of edge types.** This revises the previous concern. The 1,150 false branches labeled `next` do not affect this data-flow analysis. Remove the three non-control-flow edge types `internal_call`, `external_call` and `recursive_method_call`, then verify loop back edges and `end_if` joins.
3. **The node–syntax tree correspondence already exists.** Node labels contain syntax tree node identifiers (44 in `44-function_definition-9-11`), and attributes include `file_node_id`. Reparsing the same source recovers the correspondence. For `if` nodes, extract reads only from the condition. Treat `function_definition` nodes as definition sites for formal parameters.

Proposed sequence

1. Freeze the baseline using 5 seeds for reentrancy and access control.
2. Run a random-edge control first. Add a comparable number of random intraprocedural edges. Unchanged scores would provide early evidence that the benchmark is insensitive to graph structure.
3. Implement DDG construction under `Test_code/`. The new graph should add only `def_use` edges and preserve nodes, labels and features.
4. Validate edges before training using the 8 documented unit tests and a manual spot check.
5. Compare the baseline, forward `def_use` edges alone, and forward edges plus separately named reverse edges. Use identical folds and seeds and report paired differences.

Expectation. Aggregate Dataset A scores may reveal no effect. The SmartBugs real-contract row and the number of correctly classified SmartBugs contracts warrant attention, although the sample is small. The realistic objective is to construct correct edges and assess the performance ceiling. Demonstrating effectiveness still requires a dataset with room for improvement.

Pending user decisions include whether to include intraprocedural state variables in the first version and whether to start training for steps 1 and 2.

#### 2026-10-11 | Should the frozen baseline include both local graphs with local labels and author graphs with author labels? (Proposal awaiting confirmation)

The user proposed both combinations for comparison. The recommendation was to include both and add a third because the two original configurations differ simultaneously in labels, edge types and tokenizer input text, preventing attribution.

| Configuration | Graph | Labels | Purpose |
|---|---|---|---|
| A | Authors’ graph | Author labels | Reproduction reference for comparison with the paper |
| B | Local graph | Author labels (`author` mode in `labeling_v3`) | A versus B isolates graph construction. B versus C isolates labels. |
| C | Local graph | Reconstructed labels | Baseline for DDG experiments |

- Graphs B and C are already available in `Test_code/labeling_v3/artifacts/v1/`.
- Contract filenames are identical across configurations. A common seed gives identical folds, allowing paired comparisons by fold. The previous reentrancy run on the authors’ graph predates the fold seed fix and must be repeated.
- Reselect line-level inputs for the authors’ graph using contract labels. Access control should include 57 contracts, compared with 56 in the previous run.
- The authors’ graph contains no tokens. Re-encode its stored code text and count this as part of the graph construction difference.
- Compute time. Configurations B and C share contract-level results because contract-level training does not use node labels. The 10 training runs per seed take approximately 1 hour, or about 5 hours for 5 seeds.
- Status. Training has not started. The number of seeds awaits user confirmation.


#### 2026-10-12 | Phase I of the DDG implemented (modified by Codex)

This entry documents the current implementation. It supersedes earlier descriptions of the DDG as unimplemented and recommendations to use `Test_code` or require mapping support in the first release. The earlier entries remain in the record. For this iteration, the user requested intraprocedural forward definition–use analysis with only one new edge type, `DATA_DEF_USE`. Reverse relations (REV) were deferred. No variable nodes were to be added.

- All new logic, tests, examples and audits are under `scripts/DFG/`. The only change to production code was in `sco_models/graph_utils.py::reflect_graph`. It preserves the direction of the exact relation name `DATA_DEF_USE` and retains the previous reflection behavior for existing relations.
- The implementation includes two AST views with UTF-8 coordinates, version-specific scoping, scalar DEF/USE extraction, a separate semantic CFG, fixed-point reaching definitions, strict projection onto the original HCG, checks of graph invariants after edge insertion, a `use_ddg` switch and separate checkpoint input and schema validation.
- The tokenizer, HGT core, two-stage detection procedure, labels, early stopping, learning rate and gradient fix are unchanged. All nodes and original edges are retained. In complex or uncertain cases, the graph is preserved and a fallback is reported.
- **140 tests passed (121 DDG tests and 19 original tests).** With `inside_token`, both HGT models passed checks for forward and backward propagation, DDG relation gradients, parameter updates and checkpoint reloading. For E0, weights and evaluation outputs matched those obtained with the original reflection function bit for bit.
- The minimal example used the actual cached CodeT5p-770m tokenizer and the original `encode_ids`. Adding 7 `DATA_DEF_USE` edges changed the graph from 11 nodes and 12 edges to 11 nodes and 19 edges. The node and contract models each ran one optimization step and reproduced their outputs exactly after reloading. **There are no new formal F1 results.**
- In single-file tests on real `buggy_18` graphs, both the authors' and local graphs gained 74 edges for reentrancy and 114 for access control. Edges matched when aligned by original source span. Base attributes were unchanged. For each category, 10 unmapped facts arose from 5 `emit` statements without HCG nodes. No nearest-line heuristic was used.
- Review identified a granularity error in the projection of the `for` update. The corrected projection maps `i++` to its own original node instead of the entire loop header. The HCG and CFG are unchanged. Modifiers, reference types and complex side effects still trigger fallback.
- The source SHA at original graph generation is generally unknown. This audit records the supplied source digest and checks node text and anchors for consistency. It cannot establish that the authors' entire historical generation process was reproduced.
- Coverage applies only to supported scalar facts. Full state and mapping analysis, interprocedural analysis, localization of implicit returns, a cascade for arbitrary input source code and a complete ablation runner remain unimplemented. Preserving labels controls one experimental variable. It establishes neither absolute label correctness nor a guaranteed benefit from the DDG.
- A full E0/E1 experiment still requires fixed folds, labels, tokens, best/last checkpoint conventions and seeds, with shared parameters initialized consistently in each fold. The original trainer does not invoke the new schema validator automatically.

Documentation and artifacts
- `scripts/DFG/IMPLEMENTATION_NOTES.md` records files, rationale, logic, tests and outstanding issues for all ten phases.
- **Section 12** of `docs/training_changes_2026-10-07.md` describes the changes and rollback procedure.
- `scripts/DFG/README.md` provides commands for verification, enabling or disabling augmentation, adding edges and integrating with training.
- `scripts/DFG/artifacts/minimal_20261012_v1/result.json` contains the minimal end-to-end results. The phase logs are in `audit/phase*.log`.
- `scripts/DFG/audit/real_projection_probe.json` documents the single-file audit of the authors' and local graphs for both categories.
- `scripts/DFG/audit/implementation_before_2026-10-12.json` and `implementation_after_2026-10-12.json` record checks of scope and digests. Snapshots of the original code and documents are in the same directory.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
export TREE_SITTER_LIB_DIR="$PWD/build/linux-x86_64"
PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests tests/test_graph_utils.py tests/test_model_imports.py \
  tests/test_classifier_cli.py tests/test_early_stopping.py
~~~

The simplest rollback is to use the original graph or `--no_ddg`. The reflection function can remain in place. If the code integration must be undone, verify the file digest and remove only the exact `DDG FORWARD FIX` branch. Avoid restoring the entire file with `git restore`. At the time of this implementation, the two original proposals and the analysis report of 2026-10-11 remained unchanged.


#### 2026-10-12 | Integration of the primary DDG protocol paper_kfold (modified by Codex)

This entry gives the latest experimental protocol at this point. The earlier ddg-nested-paired-v1 remains available separately as nested_strict. Previous results and the strict support policy are preserved. The new default entry point is `scripts.DFG.experiments.run_experiment`, with `protocol=paper_kfold` by default.

- Primary splits use 5 contract folds and 10 node folds. The new train set equals the previous inner_train ∪ inner_val and the new val set equals the previous outer_test. The same val set determines early stopping, best-checkpoint selection and scoring. Report this as CV validation. It cannot be described as an independent outer test.
- Registration and forward propagation use the entire fixed task graph. Node supervision uses file-specific node masks and contract supervision uses file batches. E0 and E1 each register their own schema, with semantically aligned initialization of shared parameters. E0 receives no empty DDG relations.
- Registered types and relations unseen in training remain available for prediction and auditing. Incorrect dictionaries, unregistered entries and inconsistent inputs still raise errors. DDG relations seen only in validation need not have nonzero training gradients. No edges or files were dropped and the seed was retained.
- All new implementations and 42 new tests reside under `scripts/DFG/experiments/`. The 46 frozen core files, original DDG, HGT, tokenizer and training scripts are unchanged. Previous prepared data, labels, tokens and nested logs remain intact.
- Regression tests yielded 95 experiment + 170 DDG + 25 original project tests = 290 passed, with 0 failures and 0 skips. All 30 primary folds passed structural audits. The 21 folds with registered schema entries unseen during training were retained.
- Checks ran for 3 epochs for each of E0 and E1 on fold0 of all four tasks. Both best and last corresponded to epoch 3. Reloaded outputs matched bit for bit and recomputed predictions agreed. These short checks establish neither full CV scores nor the ultimate DDG benefit.

| Task (fold0, CV validation) | E0 Buggy-F1 / Macro-F1 | E1 Buggy-F1 / Macro-F1 |
|---|---:|---:|
| Reentrancy / contract | 84.6154 / 86.0577 | 84.6154 / 86.0577 |
| Reentrancy / node | 78.3767 / 72.0414 | 78.3767 / 72.0414 |
| Access control / contract | 85.7143 / 86.8571 | 85.7143 / 86.8571 |
| Access control / node | 77.5385 / 75.4965 | 77.1822 / 74.9714 |


- New outputs reside in `scripts/DFG/experiments/artifacts/paper_kfold/20261012_v1/`. See the beginning of `experiments/README.md` for commands, `PAPER_KFOLD_REPORT_2026-10-12.md` for the full report and §13 of the training change log for details.
- The previous `REPORT_2026-10-12.md` already contained 2602 literal question marks and no Chinese characters in its body. The problem was in the file itself. The original and a byte-for-byte copy were preserved. The new report makes no speculative reconstruction of the earlier text.
- Work stopped after the required short checks. The 60 full training runs, a new narrow control, state variable and mapping extensions and reverse DDG edges were not started. The history of author labels, template reuse and selection bias from reusing val under the primary protocol still require separate discussion.


#### 2026-10-12 | Formal paper_kfold execution layer and Stage B passed verification (modified by Codex)

- Added `experiments/formal.py`, `formal_checks.py`, `formal_worker.py`, `resource_probe.py` and 4 test files. The README and handover records received append-only updates. The original DDG, HGT, tokenizer, training code, prepared data, labels and splits are unchanged.
- E0 uses the authors’ HCG and labels with verified local 512-dimensional CodeT5p-770m tokenizer IDs, without the full LLM. E1 adds only forward DATA_DEF_USE edges. Both use seed 1, a 50-epoch limit, patience 7, delta 0.001 and semantically aligned shared initialization. Narrow and nested results are kept separate.
- The new batch in `scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1/` covers two categories with 30 pairs/60 fits, short of all 7 categories. Base HEAD and origin HEAD both matched 70c9d44 in a read-only check. No pull or automatic commit occurred.
- Stage A GPU probes passed for all four tasks. The formal E1 run peaked at 2.58 GiB allocated and 2.78 GiB reserved. Free memory on the 4 GiB device briefly fell to 59 MiB. The narrow margin did not justify unilateral model changes.
- **Stage B passed.** For contract-level reentrancy fold0, both methods selected epoch 7 as best and stopped at epoch 14. Both best BF1/MF1 scores were 84.6154/86.0577. Last scores were 92.8571/93.0952 for E0 and 88.8889/89.6057 for E1. The additional E1 last-checkpoint false negative on `simple_dao.sol` and the resulting decline were retained.
- E1 had 2665 DDG edges with training support and nonzero supervised gradients. Reloaded best/last logits were bitwise identical. Predictions and bindings passed independent checks. This covers one CV validation fold only, without an independent test or complete CV evaluation.
- Tests yielded 133 experiment + 170 DDG + 25 original project tests = 328 passed, with 0 failures or skips. Digests of 67 existing files were unchanged. Documentation was only appended to.
- Successful folds are reused after hash checks. Failures remain on record and `--retry-failed` explicitly reruns an entire pair. **Resumption is at the fold level only.** Process checks prevent duplicate execution. A second invocation of stage-b confirmed that no new training occurred.
- **Stage C has not started. The remaining work comprises 29 pairs/58 fits.** After user confirmation, invoke `formal stage-c --confirm-stage-c`. Verify contract-level reentrancy → contract-level access control → node-level reentrancy → node-level access control in sequence. Do not start automatically.
- Single-fold details are in `experiments/audit/formal_20261012_v1/stage_b_summary.csv`. See `FORMAL_EXPERIMENT_REPORT_2026-10-12.md`, the commands at the end of `experiments/README.md` and §14 of `training_changes_2026-10-07.md` for the full record.
- The old REPORT containing question marks was left untouched. No DDG extensions, new solc runs, narrow/nested comparisons, multi-seed runs or random-edge experiments were performed.


#### 2026-10-12 | Stage C authorized and started, separate statistical analysis completed (modified by Codex)

- This interim entry records work in progress. The user authorized the remaining 29 pairs/58 fits, running serially in the prescribed four-task order.
- Current HEAD is 646e9b3 and the previous plan used 70c9d44. Digests matched for all 39 runtime code files and 68 frozen files. The original formal entry point rejected the old batch because HEAD had changed. The new batch `formal_20261012_v1_stage_c` permits differences only in the plan commit ID and creation time. No checks were relaxed and previous artifacts are unchanged.
- The previous contract-level reentrancy fold0 was copied in full. Both the receipt and complete fold passed verification. The state records `import_provenance`. No retraining or score selection occurred.
- The new batch is `scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c/`. The first attempt at fold1 is running. Do not start another controller.
- The main log is `audit/stage_c_20261012_v1/stage_c_controller.log`. See `execution.json` for status and `migration.json` for binding migration. The previous batch remains unchanged.
- New read-only statistics scripts reside in `audit/stage_c_20261012_v1/analysis/`, outside the training digest scan. All 26 new tests passed and were reviewed independently. For each task and best/last checkpoint, the scripts report four metrics, standard deviations of paired differences, gains/ties/losses, error transitions, support, parameters, GPU memory, duration and attempt history. Incomplete tasks appear only as pending.
- The original DDG, HGT, tokenizer, labels, folds, initialization, learning rate, early stopping and best-checkpoint rules remain unchanged. Nested, narrow and multi-seed experiments are outside this iteration.
- Observations include low GPU memory headroom, long training times and backward jumps in the WSL real-time clock. Precise fit durations use `perf_counter`. File mtime is unsuitable for precise timing. Permission restrictions prevented a read-only strace inspection of the internal stack. No system configuration was changed.
- At this point there had been no training failures or retries. E0 fold1 had stopped early at epoch 18 and E1 was still running. Append the actual final results after completion. Running status does not establish acceptance.
- See §15 of `training_changes_2026-10-07.md` for details. Sections 13 and 14 and the previous handover text remain intact.


#### 2026-10-13 | All four Stage C tasks completed and verified (modified by Codex)

This entry updates the preceding Stage C progress record. The run is complete. The earlier entry has been preserved.

- All four paper_kfold tasks completed in order, with 5 contract-level reentrancy folds → 5 contract-level access control folds → 10 node-level reentrancy folds → 10 node-level access control folds.
  The 30 paired folds comprised 60 fits, including 58 new training runs and 2 unchanged fits reused from the original contract-level reentrancy fold0.
  All runs used attempt_001, with 0 fit failures and 0 retries. The controller and final `formal verify` both exited with code 0.
  All 120 best/last checkpoints were complete. Controller duration measured with a monotonic clock was 8490.03 seconds.
- Version migration changed only base_git_head and created_utc in the new plan. Digests matched for 39 runtime code files and 68 frozen files.
  New HEAD was 646e9b3 and previous HEAD was 70c9d44. The earlier batch was retained. The fold0 copy was byte-identical and passed both checks. No retraining was used to select scores.
- E0 uses the authors’ fixed HCG and labels plus locally verified 512-dimensional CodeT5p-770m tokenizer IDs. E1 adds only forward DATA_DEF_USE edges to the same graph.
  The DDG, HGT, tokenizer, labels, folds, initialization, learning rate, early stopping and best-checkpoint rules were unchanged.
- The following values are **equally weighted CV validation fold means for the best checkpoints selected by minimum validation loss**. They are not independent test results.
  Node-level tasks measure HCG nodes, without deduplicating source lines to compute line-level F1. The final report gives all four metrics ± sample standard deviation and per-fold values.

| Task | E0 best BF1/MF1 | E1 best BF1/MF1 | BF1/MF1 difference (percentage points) |
|---|---|---|---|
| Reentrancy / contract | 94.1593/94.3452 | 93.5157/93.6245 | -0.6437/-0.7207 |
| Access control / contract | 93.5590/93.8316 | 93.5590/93.8316 | 0.0000/0.0000 |
| Reentrancy / node | 96.0580/96.0088 | 96.0740/96.0107 | 0.0161/0.0019 |
| Access control / node | 95.9723/96.8764 | 95.8130/96.7384 | -0.1593/-0.1380 |

- Node-level reentrancy best Buggy-F1 increased by 0.0161 percentage points, with 4 gains, 1 tie and 5 declines. These results provide no evidence of a consistent improvement.
  The low node-level reentrancy fold8 score was retained. The 250 best-checkpoint false positives in `buggy_18.sol` identify a concentration of errors but do not establish a label defect.
  Secondary last-checkpoint BF1 differences in table order were -1.9505, -2.1152, -0.2497 and -0.5698 percentage points. Best remained the primary checkpoint.
- The DDG had training support and nonzero supervised gradients. Registered relations unseen in training were retained. Zero gradients are expected for unsupported relations.
  E1 increases parameter count and changes the relation aggregation structure. The differences cannot all be attributed to DDG semantics alone.
- New code was confined to `analysis/report_stage_c.py` and 26 statistical tests, all of which passed without GPU or model imports.
  The earlier 328 tests are historical results and were not rerun. Independent prediction and statistical checks for all four tasks and the final frozen artifact audit passed.
- The new batch resides in `artifacts/paper_kfold/formal_20261012_v1_stage_c/`.
  The main log is `audit/stage_c_20261012_v1/stage_c_controller.log`.
  The final report is `analysis/reports/final_v1/REPORT.md`, accompanied by 6 CSV files and `report.json`.
  See §§15.7–15.13 of `training_changes_2026-10-07.md` for detailed changes, all four best/last metrics and resource and error analyses.
- The old plan’s HEAD check and the operating system’s denial of strace access were preflight and diagnostic issues, respectively. Neither was a training failure.
  Resource contention, tight GPU memory margins and backward jumps in the WSL clock were observed. Timing used `perf_counter` and included validation, saving and reloading.
  The E1/E0 timing ratios for individual slow folds cannot isolate the overhead of the DDG.
- All primary scores are CV validation results. Limitations include a single seed, the historical provenance of author labels, template duplication and selection bias from reusing the same validation fold.
  Work stopped here without nested/narrow experiments, additional seeds or DDG extensions for state variables, mappings or reverse edges.
  The current MVP covers intraprocedural scalars. It does not constitute a complete Solidity DDG.


## Completed Stage C archive and Git commits (2026-10-13)

The completed run is
`scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c`.
All 30 paired folds (60 fits) passed. Its sealed training base remains
`646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc`; do not rewrite the plan or seal
to match an archival commit.

The original `formal verify` and training commands intentionally require exact
HEAD equality. They are not the post-commit archive verification interface.
After committing results, verify the completed archive with the existing
read-only reporter (choose a fresh output directory on every invocation):

~~~bash
python -B scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/report_stage_c.py \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c \
  --output /tmp/ge-sc-llm-stage-c-archive-check-UNIQUE
~~~

Require `complete_tasks: 4` and `pending_tasks: 0`. The reporter checks the
plan seal, frozen inputs/code, receipt and artifact hashes, and recomputes
prediction metrics. It neither trains nor modifies the sealed run.
The archive commit must descend from the training base; check with
`git merge-base --is-ancestor 646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc HEAD`.

GitHub stores the code, documentation, text run artifacts, receipts and reports.
Model weights (.pt), prepared graph/data assets, process markers, locks and
temporary test directories stay local. A fresh clone alone cannot perform
full artifact verification without those local assets. This is a code/results
archive, not a replacement for a full experiment backup.


## DDG diagnostics archive (2026-10-13)

New diagnostic code and results are under
`scripts/DFG/experiments/audit/ddg_diagnostics_v1`.
This is frozen-checkpoint analysis, not a new training run.
Historical input_audit/final_drift records describe the completed diagnostic
session at its original HEAD; do not rewrite them after an archive commit.

Post-commit read-only diagnostic verification (requires local raw assets):
~~~bash
python -B -m scripts.DFG.experiments.audit.ddg_diagnostics_v1.aggregate_results \
  --pilot-output pilot_v2 --remaining-output remaining --validate-only
~~~
The completed training archive is verified separately by the Stage C reporter
documented above. Neither command requires rewriting the training plan.

The four large raw observation categories (message_norms.csv,
zero_message_norms.csv, rewiring_audit.json, representation_changes.csv) remain
local at every directory level. Their paths, sizes and SHA-256 digests are in
`docs/ddg_diagnostics_v1_local_assets.json`. GitHub contains scripts, reports,
predictions and other text evidence. A fresh clone lacks the raw observations,
weights and graph inputs needed for full verification.


#### 2026-10-13 DDG diagnostic addendum and completed v1.1 correctness fixes (modified by Codex)

This entry follows the sealed experiment and diagnostic archive records. Earlier results remain unchanged. For detailed changes, rationale, validation and limitations, see
Sections 16 and 17 of docs/training_changes_2026-10-07.md.

- The previous frozen-weight diagnostics were complete, with 97 tests passed, best checkpoints for 30 paired folds and initial/last states for 7 pilots.
  Zeroing DDG messages flipped 1, 0, 13 and 1 classifications across the four tasks, confirming that DDG messages contribute to the computation.
  These findings cannot establish a consistent net gain. Repeated snippets and annotation context, scalar coverage and redundancy in graph information require separate consideration.
  The old diagnostic directory, historical input_audit/final_drift records and archived data were preserved without rewriting them to match the current HEAD.
- This phase created an isolated working tree at `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` from 359a7f1.
  Changes to existing files were confined to scripts/DFG/projection.py, semantic_cfg.py and __init__.py in that working tree,
  supplemented by targeted tests and audit code. The original application source was unchanged. No commits, pushes or overwrites of the original graphs, weights, plan or seal occurred.
  In the original repository only this handover and training_changes received append-only updates preserving the original byte prefixes.
- Version v1.1 corrected exact comparison of DOT-serialized source and the erroneous selection of direct comment children as if/else bodies.
  Strict AST identity, branching, GEN/KILL and fallback behavior were preserved. Ambiguous serialized strings spanning physical lines are also rejected.
  HGT, the tokenizer, labels, training configuration and the scope of scalar DDG support remained unchanged.
- The four corrected graph sets were saved separately as E2. The original E0/E1 sets remain sealed.

| Task | Original E1 DDG edges | E2 DDG edges | Recovered edges | New canonical relations |
|---|---:|---:|---:|---:|
| Reentrancy / contract | 3363 | 3561 | 198 | 0 |
| Reentrancy / node | 1711 | 1894 | 183 | 2 |
| Access control / contract | 3765 | 4032 | 267 | 0 |
| Access control / node | 2632 | 2836 | 204 | 1 |

- Original nodes, IDs, types, labels, tokens, source mappings and CFG/CG multiedges were identical.
  All original DDG endpoints, canonical relations and semantic facts were retained. Recovery from projection fallback and newly extracted semantic facts were counted separately.
  The comment fix recovered two clean functions. In the node tasks, most of the recovery restored projection of existing facts. Recovered edge counts cannot establish an F1 increase.
- D2 checked 12 cases and 480 sources of training duplicates. Exact mapping to complete functions succeeded for 447. Multiple pragmas explicitly prevented mapping for 33.
  All 918 source byte-span checks and 121 original input SHA checks passed, with explicit bindings among labels, predictions and graph identities.
  In reentrancy (R), the authors labeled buggy_18 node 2706 negative, the public CSV covered it, and all 37 identical training snippets were positive. The authors' rule remains underdetermined.
  In access control (AC), some owner_txorigin cases involve parameters already covered by the DDG. Pure arithmetic misclassifications also have DDG coverage. Missing state dependencies cannot explain all of them.
  The variable map in mapping_write is an array. The link from a permission guard to a sensitive operation represents control dependence and must be distinguished from def–use.
- D3 delivered only a design covering state locations, read/write events, aliases, unknown entry state, call HAVOC, strong and weak updates, and projection interfaces.
  It specified 9 real-function oracle candidates and 5 synthetic cases. Independent human approvals and solc compilation validations both totaled 0.
  A balance read at entry followed by a call and a reset to zero may lack a concrete intraprocedural state def–use relation. Assess its representational value first,
  then decide how to model state, control and access order as separate relations. No state module was implemented and E2/E3 training had not begun.
- In total, 399 distinct tests passed. Logs of the first 18 environment or absolute resource path failures were retained.
  A copy of the existing grammar library with a matching SHA was used. Tests with absolute paths ran in the original directory without relaxing any assertions.
  The original formal archive's read-only reporter confirmed four completed tasks and none pending. For checks of 6217 original assets and new files,
  and the authorized append-only updates to two documents, see protected_before/after and documentation_update in the new directory.
- The new directory in the isolated working tree is
  `scripts/DFG/experiments/audit/ddg_v11_correctness/`.
  Start with the README. Deliverables include D1_FIX_REPORT and the coverage CSV, D2_CONTEXT_REVIEW/CASE_AUDIT,
  and D3_STATE_AWARE_DDG_DESIGN/ORACLE_SPEC/IMPLEMENTATION_PLAN.
  New graphs are stored as E2_contract/E2_node.gpickle under after/reentrancy_author/ and after/access_control_author/.
- Remaining limitations include fallback for unsupported semantics, incomplete label history, pending independent human approval of the oracles and no compilation validation.
  New canonical relations in the node tasks may also increase parameter counts. Validate a small state prototype and actual projection evidence before developing a separate training plan.
  This phase ended with correctness fixes, audits and design. No claim is made of a complete Solidity DDG or improved detection performance.


### Git archive follow-up (2026-10-13)

The v1.1 correctness fixes and audit are now saved on the separate branch
`ddg-v1.1-correctness` in the private GitHub repository. The main branch keeps
the frozen original training code and only receives documentation updates.
Earlier statements saying "not committed/pushed" describe the state at delivery.
Use the v1.1 worktree for the new code and the original main worktree for frozen
experiment verification. Do not merge the fixes into a frozen batch or rewrite
its plan/seal. E2 graph binaries remain local; their provenance hashes are
recorded in the v1.1 audit.


#### 2026-10-14 Stage E state DDG prototype and audit of real samples (modified by Codex)

This entry follows the v1.1/D3 design and Git archive notes. For detailed changes and rationale, see Section 18 of docs/training_changes_2026-10-07.md.

- New code resides in scripts/DFG/state/ under the isolated working tree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`. The original working tree's DDG, HGT, tokenizer and trainer remain unchanged. The audit entry point in the isolated tree is `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/README.md`.
- This phase implemented a separate StateFunctionIR, state locations identified by declaration and scope, simple mapping keys, READ/WRITE/RMW, ENTRY_UNKNOWN/HAVOC, strong and weak updates, reaching definitions for branches and loops, and exact v1.1 projection. The analyzer accepts neither vulnerability labels nor predictions, uses no sample-specific naming rules and adds no model nodes.
- The scope was limited to 3 difficult reentrancy files and 4 difficult access control files. Of 315 functions, 63 completed subset analysis and 252 required fallback. Both actual STATE_DEF_USE facts and additional model edges totaled 0. All four E3a_selected candidate graphs matched E2 byte hashes and added no two-hop context. They do not constitute a complete corpus-wide E3 release.
- The lack of additional edges reflects the entry read → call → update pattern in analyzable samples and coverage limits involving inheritance, versions and modifiers. Of the fallback cases, 204 involved inheritance binding. This cannot establish that a state DDG is ineffective. The 32 state access order records, 15 external-call-to-write records and 15 unconfirmed-call-to-write records remained in side tables and were excluded from data edges.
- The 9 original real oracles, 5 original synthetic cases and 6 new general specifications totaled 20 cases, with 13 subset analyses and 7 expected fallbacks. Synthetic cases produced 17 facts (16 EXACT/1 MAY) and 15 materialized edges. Independent human approvals totaled 0 and compilation checks totaled 0. Successful parsing alone cannot certify Solidity semantics.
- This version rejects all inheritance and imports. Modifiers, arrays, nested mappings, storage references and interprocedural or cross-transaction dependencies remain unsupported. Uncertain keys do not trigger a strong KILL. Call TOP is conservative. A CFG witness cannot establish satisfiability of path predicates. The analysis does not constitute a complete Solidity DDG.
- The original loader would reflect new STATE_DEF_USE edges. This phase added only an explicit model_adapter. A synthetic HGT test verified forward canonical relations and nonzero gradients. The former formal training entry point still requires migration. Its old commands cannot be applied directly to candidate graphs.
- All 56 new state tests passed. Including existing DDG, experiment and project regression tests, 436 distinct tests passed, with 0 failures and 0 skips. Tests requiring absolute resources ran separately in the original directory. Review added fixes for repeated traversal of emit arguments and handling of unknown event kinds. Evidence of 2 failures before the fixes and all earlier attempts was retained.
- The final audit used results_attempt_002 and retained attempt_001. Read-only verification of the original training archive found 4 complete tasks and 0 pending. The initial rejection of an existing output directory was also retained. See protected_before/after and documentation_update for protection of previous assets and append-only updates to four documents.
- No solc download, dependency upgrade, commit, push, E2/E3 training or evaluation of the other five categories occurred. There are no new F1 results. Next, verify the oracles and address documented coverage limitations or distinct access/call ordering semantics before deciding whether to proceed to formal training.

- **Stage E asset verification addendum.** An expanded scan found 203 older smoke-test paths missing from the initial SHA inventory. The initial requires_review record was retained. Inventory omission alone cannot establish that a file is new. The final protected_after_verified.json check used the formal and historical audit directories with complete baselines and documented the limits of before-and-after comparisons for unlisted files.


### Stage E Git archive follow-up (2026-10-14)

Stage E source, tests and text audit records are saved on
`ddg-v1.1-correctness`; main receives documentation only.
Earlier "not committed/pushed" statements describe the pre-archive delivery.
Generated E3a_selected graph binaries remain local with their recorded manifest
hashes. No training plan or historical seal is rewritten. Frozen training
verification remains in the original main worktree using the read-only reporter.


#### 2026-10-14 Stage F corpus-wide coverage recovery and candidate state-order relations (modified by Codex)

This entry follows the Stage E archive. For new files, rationale, failure evidence and commands, see
Section 19 of docs/training_changes_2026-10-07.md.

- New code is in `ge-sc-llm-ddg-v11/scripts/DFG/state/stage_f/` in the development working tree.
  The report entry point is `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/README.md`.
  The original working tree received only append-only documentation changes. The scalar implementation, Stage E, HGT, tokenizer, trainer, E0/E1/E2, labels and folds were unchanged.
- The inventory of all frozen sources for both categories covered 256 paths and 254 source SHA digests. The contract tasks used 142+114 files, with subsets of 71+57 for the node tasks.
  The full Stage E corpus already had 22 EXACT facts. The earlier zero increment in 7 difficult files cannot represent the entire corpus.
- Limited support for single-inheritance chains in one compilation unit, visibility and intersections of multiple pragmas recovered 274 reentrancy and 360 access control functions.
  Contract-level support rose from 1042 to 1316 and from 939 to 1299. For 27/16 source files, existing version records matched the source SHA.
  No arbitrary solc version was selected and no solc invocation occurred. Multiple inheritance, modifiers and arrays still trigger fallback.
- Review found that the state layer omitted HAVOC when a user-defined revert() parsed as a revert_statement.
  A new regression test first recorded 1 failure. It passed after a fix confined to the Stage F adapter. The frozen Stage E source was preserved.
  The first comparison omitted 121 function rows with front-end failures both before and after the change. All 6552 identities are now included. Graph samples were always retained.
- The accepted runs were F0_attempt_001, F1_attempt_002 and F3_attempt_002. Earlier attempts and failure logs were retained.
  The 8 separate candidate graphs preserve E2. E3a adds state def–use edges. E3b also adds state access order and call-to-write order edges.

| Task | E3a state edges | Additional access-order / call-to-write edges in E3b | New two-hop node pairs in E3b |
|---|---:|---:|---:|
| Reentrancy / contract | 6 | 847/547 | 1546 |
| Reentrancy / node | 3 | 829/547 | 1545 |
| Access control / contract | 11 | 33/0 | 17 |
| Access control / node | 4 | 16/0 | 1 |

- Original nodes, attributes, labels, tokens and base relations are retained. Disabling the augmentation reproduces E2. DGL does not reflect new relations.
  Each edge is traceable to source events. Semantic facts, projection evidence and deduplicated edges are recorded separately. No line numbers are inferred for missing anchors such as emit.
- The original 7 difficult files still support 63/315 functions and yield 0 EXACT state facts. Broad version constraints and inheritance still affect buggy_18.
  UNKNOWN calls and composite READ → CALL → WRITE patterns appear only in side tables. Structural reachability alone cannot establish path feasibility or vulnerability.
  Control dependencies involving permission guards or modifiers need separate validation and cannot be counted as state DDG edges.
- Rechecking 20 existing oracles found 13 supported cases and 7 fallbacks. Stage F added 45 tests. Across the full regression suite, 481 distinct tests passed,
  with 0 failures and 0 skips. Absolute-path resource tests ran separately in the original working tree. Independent human approvals totaled 0 and solc validations totaled 0.
- On a synthetic CPU graph, the original HGTLayer produced nonzero gradients for new relations, consistent input bindings and reloaded outputs, and equivalent common initialization.
  No optimizer was used. F4_initial_synthetic.pt is an untrained fixture state, outside the best/last checkpoint categories.
  The original formal entry point still needs migration. Peak GPU use for real paired runs remains unmeasured. Existing training commands cannot be applied directly to candidates.
- See protected_after.json for full protection of 13,579 initial assets and byte-prefix checks on four documents.
  No commits, pushes, seal changes, training or new F1 results occurred. Independently verify the oracles and candidate semantics first,
  then migrate the entry point and measure real-graph resource use before deciding on limited controlled fold validation. Full K-fold training must not start automatically.


### Stage F Git archive follow-up (2026-10-14)

Stage F implementation and text audit evidence are saved on
`ddg-v1.1-correctness`; main receives only documentation.
Earlier delivery statements about no commit/push are historical.
Candidate graph binaries, pickle caches and synthetic checkpoint assets stay
local. Keep old plan/seal and frozen training code unchanged.
After archival commits, validate the new delivery in the development worktree:
~~~bash
python -B scripts/DFG/experiments/audit/state_aware_ddg_stage_f/verify_delivery.py --validate-only
~~~
Use the original main worktree's read-only Stage C reporter for old training
results. Neither command trains models; both require the relevant local assets.

#### 2026-10-14 Stage G integration and short checks passed, formal single-fold runs in progress (modified by Codex)

- Following Stage F, new code is confined to `ge-sc-llm-ddg-v11/scripts/DFG/experiments/e23_pilot/` in the development working tree. The original HGT, tokenizer, DDG algorithm, labels, graphs, folds and training code remain unchanged. See Section 20 of training_changes for details.
- E2 uses the v1.1 scalar DDG. E3a adds state def–use and E3b further adds state access order and call-to-write order. All use frozen D1/F3 graphs without rebuilding or overwriting prior graphs.
- Limited review of 20 oracles, 17 state edges and 16 sampled order edges found no confirmed new blockers. Independent human approvals and solc checks remained at 0. Of 17 state edges, 12 were in constructors and 5 in pricing functions. AC fold 0 validation contained no STATE edges, an important limit on coverage.
- The new adapter inherits the original forward/HGT behavior and reuses the code objects of the original training and saving functions, extending only relation and binding handling. The CPU initialization chain E2 → E3a → E3b gave identical shared semantic parameters. Real E2 forward passes matched the original classifier bit for bit on all four tasks.
- All 591 distinct tests passed. The earlier archive of 30 paired folds passed read-only verification. All 12 new three-epoch smoke tests succeeded with 0 retries, retaining the full 50-step schedule. New relations received training gradients, and best/last checkpoints reproduced outputs on reload.
- In serial GPU smoke tests, peak allocated/reserved memory reached approximately 2.646/2.811 GiB. Device-wide free memory fell to 17 MiB. The user confirmed that other GPU applications were closed or absent. An OOM must stop execution without changing parameters or switching to the CPU.
- New output is under `artifacts/paper_kfold/e23_pilot_v1/`. At this entry, the 12 formal runs on fold 0 had just begun. Completion and final results would be recorded separately. The paper_kfold protocol selects and scores models on the same validation split. Scores are CV validation estimates and node metrics still use HCG nodes.
- The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately. Failed attempts are retained for explicit retry. Successful outputs are reused after hash verification. A mutex prevents duplicate controllers. No automatic launch occurred for the remaining 78 runs, nested/narrow protocols or new modules.
- HGT averaging across relations may itself change representations. The full E3 difference cannot be attributed solely to dependency semantics. The coverage_note side table records direct targets and validation files. Full K-fold runs and mechanism controls require separate decisions.


#### 2026-10-14 All 12 formal Stage G runs on fold 0 completed and passed acceptance (modified by Codex)

- This updates the preceding in-progress record. The formal controller returned 0. All 12 smoke and 12 full runs completed on attempt_001, with 0 failures, retries or OOM events. Only fixed fold 0 ran. The other 78 runs were not started.
- The entry point and report are in `ge-sc-llm-ddg-v11/scripts/DFG/experiments/e23_pilot/` in the development working tree. New artifacts are in `artifacts/paper_kfold/e23_pilot_v1/`. See training_changes Sections 20.7–20.10 and IMPLEMENTATION_REPORT.md for detailed changes and final acceptance.
- The primary CV validation results use the checkpoint with the strictly lowest validation loss. Node metrics use HCG nodes. The DDG, HGT, tokenizer, labels, folds, initialization formula and numerical training rules are unchanged.

| Task | E2 BF/MF | E3a BF/MF | E3b BF/MF |
|---|---:|---:|---:|
| Reentrancy / contract | 88.8889 / 89.6057 | 88.8889 / 89.6057 | 88.8889 / 89.6057 |
| Access control / contract | 90.0000 / 91.1538 | 90.0000 / 91.1538 | 90.0000 / 91.1538 |
| Reentrancy / node | 99.7071 / 99.5997 | 99.6487 / 99.5195 | 99.6491 / 99.5191 |
| Access control / node | 99.2883 / 99.3306 | 99.4652 / 99.4979 | 99.4652 / 99.4979 |

- Contract-level predictions were unchanged. For reentrancy, E3b corrected 1 E2 node error and introduced 2. In access control, augmentation corrected only a false positive at mapping_write.sol:12964. AC validation had no STATE_DEF_USE edges, precluding attribution of that change to a new state dependency at the validation node.
- Last checkpoints were summarized separately. Their AC node Buggy-F1 scores for E2/E3a/E3b were 99.4652/98.5866/96.7185. They did not replace the primary best checkpoints. The findings establish neither a clear, consistent improvement nor the ineffectiveness of state dependencies.
- All 591 distinct tests passed. Old and new E2 CPU forward passes agreed on all four tasks. Every checkpoint reproduced its output on reload. Independent metric checks and SHA checks for 180 formal artifacts passed. Across 12 smoke/full pairs, untrained initial states and complete histories for the first three epochs agreed.
- Checks passed for 13710 previous assets. Of these, 13706 remained identical and 4 authorized documents received only appended material. No files were added to or removed from the 6 previously complete directories. HEAD was unchanged. Documentation phase 2 separately verified original prefixes. There was no commit or push.
- STATE edges remained sparse and concentrated in constructors and pricing functions. Structural effects of HGT cross-relation averaging, a single fold, validation-based model selection and near-ceiling node scores limit interpretation. Independent human approvals totaled 0 and solc validations totaled 0. These checks cannot establish full semantic correctness.
- The sealed plan covers only 12 runs. The remaining 78 require a separate batch plan, initialization and per-fold support and resource checks. The old seal must remain unchanged. This run is insufficient as an entry point for full K-fold evaluation. Work stopped here.


### Stage G Git archive follow-up (2026-10-14)

Stage G code and text results are archived on ddg-v1.1-correctness; main
receives documentation only. Earlier no-commit statements describe delivery
before archival. Original plan/seal and runtime source remain unchanged.

After a Git commit, the original pilot control verify/summarize commands still
require the exact training HEAD. For completed archives, run in the development
worktree instead:
~~~bash
python -B -m scripts.verify_e23_archive
~~~
This read-only verifier requires descendant Git history, unchanged runtime and
frozen input hashes, and all 12 smoke plus 12 full successful receipts. It reuses
the original per-fit integrity and metric checks, without bypassing training
guards or loading a training worker. Weights, initial states, graph binaries and
process markers stay local; a fresh clone alone cannot run full verification.
Use the original main worktree's Stage C reporter for the old training archive.

#### 2026-10-14 Stage H1 independent plan and integration for all folds (modified by Codex)

- New code is limited to scripts/DFG/experiments/e23_cv/ in the development working tree. New output is under artifacts/paper_kfold/stage_h1_v1/. The existing e23_pilot and its plan/seal, DDG, HGT, tokenizer, graphs, labels, folds and numerical training rules are unchanged. See Section 21 of training_changes.
- The local and GitHub HEAD values matched at 44e7337. All 75 Stage G runtime source files matched the earlier seal exactly. Reuse of fold 0 after archival was recorded following verification of original receipts and initial states, preserving the existing seal.
- H1 covers 30 fold results each for E2 and E3b, reusing 8 Stage G fold 0 results and adding 52 fits. The CPU prepares fresh E2 → E3a → E3b initialization chains for all new fits. The 26 untrained E3a initial states are reserved for H2. H2 has a fixed plan only, with no automatic training.
- Settings retain seed 1 and the original per-fold derivation formula, 50 epochs, patience 7, delta 0.001 and selection by strictly lowest validation loss. Last checkpoints are reported separately. Primary scores are CV validation results with HCG nodes as the node-level scoring units.
- The new controller runs serially on a single GPU with two locks. It stops on failure, preserves the attempt and requires explicit retry. It directly reuses the original fit function without reducing graphs, changing parameters or falling back to the CPU.
- Before training, 607 distinct tests passed with 0 failures or skips. The earlier E0/E1 results serve as historical baselines on the same folds. Their different initialization version precludes treating them as controls with the same initialization as this batch.
- At this entry, CPU preparation and reuse checks were in progress and the 52 formal fits had yet to start. Outcomes and results would be appended separately. The initial protection scope included 14253 older files. Sealed source files must remain unchanged during training.

## 2026-10-14 Stage H1 completion and results across all folds (Codex)

This follows today's H1 preparation record. The development working tree ge-sc-llm-ddg-v11 retained HEAD 44e7337 and the original working tree retained HEAD 7fce3dd. The 52 new fits plus 8 reused Stage G fold 0 fits yielded 60 formal results, all passing on attempt_001 without failures, retries or OOM. No DDG/state, HGT, tokenizer, graph, label, fold, initialization or numerical training settings changed. All 607 distinct tests passed. H2 was not run. Only the fixed plan and initial states were retained for the 26 new E3a fits.

Equally weighted CV validation means at the best checkpoints (BF1/MF1)
- Reentrancy / contract — E2=E3b at 95.0140/95.0549, tied on all 5 folds.
- Access control / contract — E2=E3b at 91.5628/92.0657, tied on all 5 folds.
- Reentrancy / node — 96.0772/95.9052 → 96.2460/96.0506. BF1 rose by +0.1688 percentage points, with 6 increases, 1 tie and 3 decreases.
- Access control / node — 96.1983/96.9983 → 96.3495/97.1228. BF1 rose by +0.1512 percentage points, with 4 increases, 4 ties and 2 decreases.

The best node checkpoints yielded net reductions of 14/10 errors, respectively. Most changes still affected probabilities only. Neither task improved on the 275/94 errors in buggy_18.sol. All 1091 augmented canonical relation records with training support showed nonzero gradients. The 29 without support were reported separately. Successful integration alone does not establish a general semantic benefit. At the last checkpoint, mean BF1 for access control nodes fell by 1.3058 percentage points. Earlier E0/E1 baselines were compared as historical references only because initialization differed across batches. Access control contracts scored lower in this batch than in the earlier E0/E1 runs. An improvement across all tasks cannot be claimed.

In the development tree, see `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/`, especially H1_RESULT_REPORT.md, summary.csv, paired_statistics.csv, file_error_analysis.csv, baseline_statistics.csv, gradient_support_detail.csv, resource_folds.csv and H2_EXECUTION_PLAN.md. Details were appended to training_changes_2026-10-07 Sections 21.7–21.12. The new artifact directory also contains read-only analysis, reporting and protection-check scripts. Original documents received append-only updates. See protected_after.json for prior asset verification.

The controller took approximately 2.93 hours. The first new fit encountered GPU memory contention under Windows, with free memory falling to 14 MiB. The observed duration was retained but cannot support a fair speed comparison. The fit was never restarted, parameters were unchanged and no user application was closed. H1 has stopped. Review the limited gains and difficult cases before deciding whether to run the complete H2 ablation. No H2, additional seeds or expansion to seven categories was launched automatically. Modifications and analysis by Codex.


### Stage H1 Git archive follow-up (2026-10-15)

H1 code and text results are saved on ddg-v1.1-correctness; main receives
documentation only. Historical delivery HEADs remain provenance, not the current
archive HEAD. Do not rewrite H1, H2 or Stage G plans/seals after Git commits.

In the development worktree, verify the completed H1 archive after a commit:
~~~bash
python -B -m scripts.verify_h1_archive
~~~
Expected: 52 new fits, 8 Stage G reused fits, 60 complete.
This read-only entry checks descendant Git history, sealed runtime/input hashes,
the reserved unauthorized H2 plan and original per-fit receipt/metric checks.
The original H1 training controller still requires its exact training HEAD.
H2 is not executed. For Stage G use scripts.verify_e23_archive; for the older
training results use the Stage C reporter in the original main worktree.

Weights, initial states, graphs and process markers remain local; full validation
requires these local assets and cannot be performed from a fresh clone alone.


## 2026-10-15 Stage H2 integration and launch (Codex)

The user authorized the remaining 26 formal E3a fits and reuse of 4 Stage G fold 0 results, excluding E2/E3b training, expansion to seven categories and new seeds. The new scripts/DFG/experiments/e23_h2/ directory provides separate scheduling, initialization validation, three-variant summaries and necessary tests. It directly reuses the original model, fit and checkpoint logic. The prior H1 plan and seal and execution_authorized=false in the reserved h2_plan remain unchanged.

At development HEAD cef8fb9, the dedicated H1 read-only archive checks verified 82 runtime source files, 684 earlier assets and 60 H1 models. The 30 E3a initial states and four G fold 0 results passed verification. The separate H2 seal bound 89 runtime source files and 1525 assets. All 71 required tests passed with 0 failures or skips and 4 existing DGL warnings. The earlier G initialization format was bound using its original manifest without reconstructing initial states.

Configuration clarification for contracts — lr=.0005/max_lr=.01/weight_decay=5e-6. For nodes — lr=.0002/max_lr=.005/weight_decay=0. The general paragraph in the old H1 report lacked detail. H2 follows the actual task-specific manifests, leaving training unchanged. Scoring remains CV validation with HCG node units.

Artifacts are under stage_h2_v1, with live controller.log and per-fold attempt_001.log files. The 26 formal runs have started. Completed results will be added separately without predicting gains. See Section 22 of training_changes_2026-10-07. Modifications and analysis by Codex.


## 2026-10-15 Stage H2 completion across all folds and three-variant ablation (Codex)

The development working tree ge-sc-llm-ddg-v11 retained HEAD cef8fb9. All 26 new E3a fits completed on attempt_001, with 0 failures, retries or OOM events. Reuse of 4 Stage G fold 0 results brought the total to 30 E3a results and, together with H1's E2/E3b, 90 formal results. Neither E2 nor E3b was retrained. The DDG, HGT, tokenizer, labels, folds, initial states and training rules remained unchanged. All 71 required tests passed, as did final verification and independent aggregation. The original H1/G plan seals and reserved H2 execution_authorized=false were preserved. H2 received a separate authorized plan.

Equally weighted CV validation means at the best checkpoints (BF1/MF1)
- Reentrancy / contract — E2=E3a=E3b at 95.0140/95.0549.
- Access control / contract — E2=E3a=E3b at 91.5628/92.0657.
- Reentrancy / node — E2 96.0772/95.9052, E3a 96.0388/95.8613, E3b 96.2460/96.0506.
- Access control / node — E2 96.1983/96.9983, E3a 96.2631/97.0592, E3b 96.3495/97.1228.

For the two node tasks, E3a−E2 differences in BF1 were −0.0384/+0.0648 percentage points and E3b−E3a differences were +0.2072/+0.0865 percentage points. Most of the small reentrancy gain appeared when adding order relations and cannot be attributed to state def–use alone. Access control had no call-to-write edges. At the best contract checkpoints, probabilities changed while predicted classes remained identical. Best-checkpoint errors persisted on buggy_18.sol in both categories, buggy_36.sol for reentrancy and buggy_26.sol for access control. The direction at the last checkpoints was not fully consistent. For access control nodes the last-checkpoint E3b−E3a BF1 difference was −1.3236 percentage points. This cannot justify changing the best-checkpoint rule.

New fits took 4296.9452 seconds in total. The controller took 5521.9853 seconds. Minimum free GPU memory during the new fits was 54 MiB, without OOM or reduced settings. Of 1605 gradient records for augmented canonical relations, 1564 had training support and finite nonzero values. The 41 without training support were reported separately. Nonfinite values totaled 0. Node graphs contained only 3/4 STATE_DEF_USE edges, with validation support generally absent. This coverage is insufficient to establish complete state dependencies. The study used a single seed, the same validation split for selection and scoring, and HCG node units, without an independent test. Historical E0/E1 results have a different initialization and serve as references only.

Deliverables under `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/` include H2_RESULT_REPORT.md, E2_E3_COMPLETE_ABLATION_REPORT.md, per-fold best and last results and three sets of differences, out-of-fold and per-file errors, relation, gradient and resource data, and plans, seals and receipts. The new scheduling source is in e23_h2/. Details were appended to training_changes_2026-10-07 Sections 22.5–22.10. Read-only verification uses `python -B -m scripts.DFG.experiments.e23_h2.control verify` in the existing mando environment at the current HEAD. Preserve prior seals during subsequent archival.

This phase is complete and stopped. Categories, seeds, relations and models will not be extended automatically. The strongest basis for further work is a limited investigation of order-relation mechanisms, still requiring independent reliability evidence. General benefits across seven categories have yet to be established. Modifications, execution and analysis by Codex.


### Stage H2 Git archive follow-up (2026-10-15)

H2 source and text results are archived on ddg-v1.1-correctness; main receives
matching documentation. Earlier recorded HEADs remain historical provenance.
Do not rewrite H2/H1/G plans or seals to match an archive commit.

In the development worktree, use these read-only post-commit commands:
~~~bash
python -B -m scripts.verify_h2_archive
python -B -m scripts.verify_h1_archive
~~~
Expected complete populations: H2 = 26 new + 4 reused; H1 = 52 new + 8 reused.
The H2 archive verifier retains policy, ancestry, runtime/input hash, job matrix,
reserved-plan and original per-fit receipt checks without executing training.
Original execution commands retain their exact-HEAD guard.
Weights, initial states, graph binaries and process markers stay local.
A fresh clone lacks the local assets needed for complete verification.


## 2026-10-19 Stage I capability inventory and integration of state-message diagnostics (Codex)

In the development tree ge-sc-llm-ddg-v11 at HEAD 021a6f55, the separate stage_i_diagnostics module adds capability and entry-point documentation, explicit entry checks, a static evidence trail and message masking at fixed checkpoints. The original DDG/state logic, HGT, tokenizer, graphs, labels, training and prior seals are unchanged. Current E2/E3a/E3b identifiers are explicitly distinguished from the original high-level design identifiers. State graphs should use Stage F/e23_pilot. The new checks require explicit invocation and cannot intercept older scripts run directly. Limited modifier support remains a candidate for subsequent work. Current function-level fallback retains the original graph.

Static evidence shows only 3 reentrancy and 4 access control STATE_DEF_USE edges in the node tasks, all in constructors. For reentrancy, 96.13% of E2 node errors lie outside the local influence of the added edges. In access control, all 37 nodes within that region were already classified correctly. Inheritance accounts for a larger documented fallback category. Prioritizing modifiers cannot be assumed to address the main errors. Static tables are in stage_i_v1/static. The Stage F sidecar was sealed only as an observation in this phase and falls outside certification by the H2 seal.

A combined 126 tests passed with 4 existing DGL warnings. H1/H2 archive verification passed. The v1/v2 pre-execution plans and interface error records were retained. Version v3 performs frozen-weight diagnostics across all folds for the best and last checkpoints of 60 models. Fold 0 passed for all four tasks. Remaining runs were in progress, with no new formal training. A separate corrected version in the artifact directory addresses the postprocessing role error, preserving sealed inference. Final results will be recorded separately. See Section 23 of training_changes_2026-10-07. Modifications and analysis by Codex.


### 2026-10-19 Stage I steps 1 and 2 complete | State-message diagnostics (Codex)

- The inventory of capabilities, version identifiers and entry constraints is complete, as are read-only diagnostics of 60 E3a/E3b models, 120 best/last checkpoints and 720 conditions. New training runs totaled 0. The implementation is in scripts/DFG/experiments/stage_i_diagnostics in the development tree. The primary report is artifacts/paper_kfold/stage_i_v3/STAGE_I_RESULT_REPORT.md.
- Normal outputs reproduced all historical probabilities. Graphs, labels, features, parameters, schemas and aggregation denominators were preserved. All 1,020 state canonical relation–layer messages were nonzero under normal conditions, confirming that they entered HGT.
- Masking all state messages at E3b best checkpoints yielded 0 class changes for both contract tasks and the access control node task. In the reentrancy node task, 1331 probabilities changed, with only 1 new false negative and an equally weighted BF1 difference of −0.011342 percentage points. This intervention involved no ablation by retraining.
- The node tasks had only 3/4 state DU edges, all in constructors. In reentrancy, 96.13% of E2 errors lay outside the potential influence of the new relations. In access control, all E2 errors lay outside it. Difficult files still showed no class changes after intervention. The evidence supports limited overlap between coverage and the main errors. It cannot establish either that all DDGs are ineffective or that generalization has been demonstrated.
- The file case_review.md documents constructor compensation, joint order effects and a positive direct-target example in buggy_42. Single-relation and joint masking effects are nonadditive. Last checkpoints remain separate without changing the best-checkpoint criterion.
- All 162 tests passed. Input and restoration checks for 120 checkpoints and archive checks for 60 H1 and 30 H2 results passed. The old summarize scoring-role error is preserved. Use the standalone postprocessing script in the README. Earlier seals and data are unchanged.
- Limited modifier support remains unimplemented. The initial draft omitted expansion, and later integration analysis proposed adaptation and fallback. Function-level fallback remains in effect. One candidate subset requires unique binding, explicit arguments and a single placeholder with unambiguous execution order. Names such as onlyOwner cannot establish behavior, and this subset would not model control dependence by itself.
- See training_changes Section 23, STAGE_I_RESULT_REPORT.md and protected_after.json for changes, resources and limitations. The user's auto_version_solc.py changes in the original working tree were preserved. Modifications and analysis by Codex. Work stopped at completion without new training or relation extensions.


## 2026-10-19 Stage J integrated DDG construction entry point and limited coverage recovery (Codex)

- A separate entry point now covers source binding → semantic CFG → scalar/state facts → exact projection onto the original HCG → multi-relation fusion → schema, configuration and audit. New code is in scripts/DFG/state/stage_j/ in the development tree, with the batch entry point in experiments/stage_j_coverage/. The original DDG/Stage F, HGT, tokenizer, trainer, authors' labels and earlier experiments are unchanged.
- This phase added checks for unique resolution of base contracts in the same source, C3 multiple inheritance and diamond inheritance, plus support for one parameterless precondition modifier with a single final placeholder. Only previous fallback functions were retried. Successful analyses were reused. Unknown functions leave no partial facts, and original samples remain. Full modifier semantics, complex storage, imports, interprocedural analysis and control dependencies remain unsupported.
- The Stage I statement that modifiers were unimplemented describes an earlier snapshot. Stage J supports only the restricted subset above. Existing entry points retain their default behavior. The scalar DDG scope is unchanged and frozen E2 edges are retained. All four augmentation relations stay forward only. No new nodes or reverse edges were added.
- The stage_j_v1/build directory contains 12 graphs for four tasks across frozen/inheritance/modifiers modes. Baseline state relations exactly reproduce earlier E3b. Base nodes, attributes, labels, tokens, CFG and CG are unchanged. Recovered functions totaled 717 for reentrancy contracts, 746 for access control contracts, 473 for reentrancy nodes and 517 for access control nodes. Added state relations totaled 863/70/806/40, respectively.
- Additional runtime coverage does not establish performance gains. Among 425 previous E3b reentrancy errors, 39 came within two layers of the new edges and 6 gained new upstream nodes. All 196 prior access control errors remained outside the region. Each node task added 1 STATE_DEF_USE edge, still in a constructor. No new predictions, F1 scores or training were produced.
- In a real example, require reading owner in onlyOwner followed by a write to owner in the function body can produce STATE_ACCESS_ORDER. This does not establish implementation of authorization control dependence. Reentrancy file buggy_18 recovered some ordering context. Major errors in buggy_36 and two difficult access control files remain uncovered. See opportunity_v2 for full evidence.
- The DDG semantics/integration suite passed 377 tests (including 54 new tests) and the original project passed 25. Historical archive checks passed for 60 H1 and 30 H2 results. A name collision in initial pytest collection and mixed CSV columns in postprocessing were documented and corrected. Older failure logs were retained. No solc compilation was performed. Successful parsing cannot establish compilability.
- Documentation includes state/stage_j/README.md, DESIGN_AND_ACCEPTANCE.md and stage_j_coverage/README.md. Results are in artifacts/paper_kfold/stage_j_v1/STAGE_J_RESULT_REPORT.md. See training_changes Section 24 for details. Graphs are in `build/<task>/<mode>/enhanced.gpickle`.
- The earlier general training loader cannot guarantee state-edge direction. Avoid applying train_node/train_contractlevel directly. The original e23 adapter is reusable, but new graphs require their own plan, schema and initialization bindings. Disabling the DDG copies the input exactly. To restore the baseline, supply the original baseline graph.
- SHA digests of 183 original code and user files remained unchanged. Documentation changes were append-only. The user's changes to auto_version_solc.py were retained. Development HEAD remained 021a6f55. There were no Git writes, automatic training or expansion to seven categories. See the batch JSON files for protection and delivery inventories. Implementation, review and analysis by Codex.


## 2026-10-19 Stage K version-domain fix and single-fold training of the integrated DDG complete (Codex)

- At the user's request, fixes and the integrated experiment were implemented together without separate training for each small recovery. The development tree remained ge-sc-llm-ddg-v11/021a6f55, with new core code in state/stage_k/, the experiment entry point in experiments/stage_k_pilot/ and a separate batch in artifacts/paper_kfold/stage_k_v1. The earlier DDG/Stage F/J, HGT, tokenizer, labels, original training scripts and prior seals were unchanged.
- The fix addresses coverage loss when open-ended pragmas prevented confirmation of built-in calls over unbounded future versions. The original version, declaration and scope checks precede intersection with the analyzer's declared `[0.4.0,0.9.0)` range, retaining full evidence. No solc version is fabricated, source is unchanged and successful compilation is not required. Unknown bindings and versions crossing scope regimes still trigger fallback. The fix is confined to the separate state-analysis front end.
- New graphs were generated for all four tasks. Compared with Stage J, reentrancy contracts and nodes each gained 428 edges, and both access control tasks gained 7 each. Relative to the earlier E3b, final additions were 1291/77/1234/47 edges. Original node IDs, labels, features and base edges were preserved. Node STATE_DEF_USE counts remained 4/5. The version fix primarily added order relations.
- On the original fold 0 of both node tasks, B0 and B1 yielded 4 new formal fits, all on attempt_001 with 0 failures, retries or OOM events. B0 uses the old E3b graph with fresh paired initialization. It differs from both original MANDO without a DDG and historical H1 scores. B1 combines integrated Stage J recovery with the K version fix. Original 512-dimensional features, HGT, learning rates, early stopping, best-checkpoint selection and splits remained unchanged. All scores use CV validation and HCG node units.
- At the best checkpoints, reentrancy BF1 changed from 99.6487 to 99.5904 (−0.0583 percentage points) and MF1 from 99.5195 to 99.4391. Access control BF1 and MF1 remained at 99.1119 and 99.1635, respectively. Last-checkpoint access control BF1 rose from 99.1119 to 99.2883 but cannot replace the primary best-checkpoint score. Reentrancy gained 1 false positive at the best checkpoint. Access control predictions were identical. Most changes still affected probabilities only.
- New context coverage of historical reentrancy errors rose from 6 to 36. Access control remained at 0. This fold excluded the known difficult files and cannot establish correction of their errors. All additional access control state edges were in training, leaving validation state-edge counts unchanged. For 87 augmented canonical relations with training support, finite nonzero message gradients were observed. Reloading 8 checkpoints and independently recomputing metrics both passed.
- The combined suite recorded 421 passes and 31 existing warnings. Archive checks passed for 60 H1 and 30 H2 results. The 4 fits took 648.27 seconds in total. Peak allocation reached 1761.38 MiB and minimum device-wide free memory was 65 MiB. No configuration changes, CPU fallback, closure of user applications or solc compilation occurred.
- See STAGE_K_RESULT_REPORT.md for the main report, results.csv for full results, training_audit.json for training support and Section 25 of training_changes in both trees for itemized changes. All 197 prior code and user file SHA digests were unchanged. Documentation was append-only. The user's earlier auto_version_solc.py edits were preserved.
- The integrated design runs successfully, but the primary result for a single fold showed no improvement. Further evaluation need only compare the fixed, complete B0 and B1 configurations on the original 10 folds, without separate ablations for every detail. This phase did not automatically launch the remaining folds, all seven categories, additional seeds or control dependence analysis. Codex made the changes, ran the experiments and analyzed the results.


## 2026-10-19 | Integration of the full experiment comparing the original HCG with the complete DDG extension (Codex)

- The user authorized the next step. The development worktree now includes `scripts/DFG/experiments/overall_cv/` with separate outputs under `overall_cv_v1`. The comparison uses the authors' original CFG + CG (HCG) and the same graph with the complete frozen Stage K DDG (HCG_DDG). Two vulnerability categories, 5 contract-level folds and 10 node-level folds yield 60 new fits.
- The previous Stage K baseline B0 was E3b. The previous B1 initialization used E3b as its anchor, whereas the new shared initialization uses HCG. Identical graphs and fold 0 alone therefore do not justify reuse. Historical results remain intact. Initial parameter digests are compared and recorded. Both new experimental conditions share the existing training corrections.
- The DDG, HGT, tokenizer, labels, original folds, effective learning rates, early stopping and best-checkpoint rule are unchanged. Results refer to cross-validation (CV) validation scores, with nodes still evaluated as HCG nodes. The scope excludes additional categories, seeds, relations and ablations of individual details.
- All 23 new tests passed. The combined regression run had 727 passes and 1 failure tied to a historical path. That test passed in the original worktree associated with the resource report. The failure log was retained and the previous rules were unchanged. See Section 26 of training_changes.
- CPU preparation was in progress at the time of writing. No training scores were available. The first formal pair of fits for one fold was to undergo acceptance checks before sequential execution of the four tasks. Final results would follow separately. Codex implemented this phase.


### 2026-10-19 | Sealing the full comparison and completing the first pair (Codex)

- The overall_cv_v1 seal covers 30 pairs of initial parameter sets, 60 tasks, 186 source files and 503 assets. For all four tasks, the original HCG forward pass matched the existing model value for value. Nodes, author labels, tokens and original CFG + CG edges were unchanged. The only addition was the frozen DDG.
- Both reentrancy contract fits for fold 0 completed and passed acceptance checks. Both best checkpoints yielded BF1/MF1 of 84.6154/86.0577. The last checkpoints yielded BF1 of 92.8571/88.8889. The prespecified rule precluded substituting the higher score. All 4 checkpoints reloaded consistently. The added relations had valid gradients. There were no failures or out-of-memory (OOM) errors.
- The remaining 58 formal fits were started sequentially. These results cover only the first pair. The complete four-task results would follow separately. Initial node parameter digests from Stage K differed from this batch and were excluded. Only the first pair from this batch was reused.
- All 176 existing code and user files were unchanged. See Section 26.6 of training_changes for detailed graph counts, support and resources. Codex made the changes, ran the experiments and analyzed the results.


## 2026-10-20 | Full comparison of the original HCG and complete DDG extension completed (Codex)

- The overall_cv_v1 batch completed 60 new formal fits across 30 paired folds. All used attempt_001, with 0 training failures, retries or OOM errors. Reentrancy and access control each used 5 contract-level folds and 10 node-level folds. Both conditions shared fresh initial parameters anchored to the original HCG. No earlier Stage K B1 or H1/H2 scores were pooled with these results.

| Task | Folds | HCG BF1 | HCG_DDG BF1 | ΔBF1 (pp) | HCG MF1 | HCG_DDG MF1 | BF1 higher/tied/lower |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 5 | 94.1593 | 94.1593 | +0.0000 | 94.3452 | 94.3452 | 0/5/0 |
| Access control, contract | 5 | 93.5590 | 93.5590 | +0.0000 | 93.8316 | 93.8316 | 0/5/0 |
| Reentrancy, node | 10 | 96.0580 | 96.1027 | +0.0447 | 96.0088 | 96.0441 | 7/1/2 |
| Access control, node | 10 | 95.9723 | 95.8887 | -0.0837 | 96.8764 | 96.8063 | 2/4/4 |

- All primary results are CV validation scores at the best checkpoint selected by minimum validation loss. Node metrics use HCG nodes. Last-checkpoint and out-of-fold (OOF) results appear in separate tables. Best-checkpoint class predictions were identical in both contract tasks. For reentrancy nodes, mean BF1 increased by only +0.0447 pp, with 33 corrections and 34 new errors. Among difficult files, buggy_18 still had 252 errors, while buggy_36 fell from 60 to 57. For access control nodes, best BF1 changed by −0.0837 pp, with 2 corrections and 7 new errors. The error counts for buggy_18 and buggy_26 remained 87 and 42. Pooled OOF scores fell slightly for both node tasks. This batch did not establish a consistent gain. Last-checkpoint results and complete error analyses are reported separately.

- The original DDG algorithm, HGT, tokenizer, author labels, original folds, learning rates and early stopping were unchanged. Checks of all 60 training histories and configurations and reloads of 120 checkpoints passed. Node, feature and original base-edge invariants also passed. State DU links remain rare. Access control has no call-to-write edges. Probability shifts alone cannot establish classification gains or generalization across seven categories.

- An approximately 10-hour interval in UTC monitoring was inconsistent with the monotonic fit timers. The observation is preserved in `timing_gap_observation.json`. Its cause remains unknown. Affected fits completed normally without retraining or automatic configuration reductions. This duration is unsuitable as a fair speed benchmark.

- All 23 new tests passed. The combined suite had 727 passes and 1 historical-path failure that passed in the original worktree. See `protected_after.json` and `delivery_manifest.json` for preservation and delivery records. Original user files were retained and documentation changes were append-only. See Sections 26.7–26.10 of training_changes for details.

- The entry point is `scripts/DFG/experiments/overall_cv/README.md`. Outputs include `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/OVERALL_CV_RESULT_REPORT.md` and CSV files for folds, errors, relations and resources. This batch ended without automatically adding categories, seeds, relations or training runs. Codex implemented, executed and analyzed the experiment.


## 2026-10-20 | Focused review of tied contract-level F1 scores (Codex)

- After the user questioned whether the runs were erroneous, an independent review reloaded all 10 pairs of best checkpoints (20 models) for both contract tasks. Probabilities recomputed on the original CUDA backend matched the exports value for value. The graph and weight SHA digests differed between conditions, as did the trained values of parameters common to both models.
- Best-checkpoint probabilities changed for all 142 reentrancy and 114 access control contracts. None crossed the binary decision boundary. Mean absolute probability changes were 1.20915/0.73557 pp, respectively. Identical F1 scores therefore do not imply identical models or outputs.
- Setting the DDG `relation_msg` values to zero in memory changed logits in all 10 of the 10 enhanced models. Restoring the state_dict restored the original values exactly. This was an inference diagnostic only, with no new training or formal ablation. Predicted classes remained unchanged because the perturbation did not move any best-checkpoint decision across the boundary.
- The first CPU check produced a probability difference of 3.48e-5, exceeding the 1e-5 tolerance. The failure record was retained. Rechecking all 20 models on the original CUDA backend yielded 0 error without relaxing the tolerance. Original graphs, weight files, DDG, HGT, tokenizer, training and labels were unchanged. No new fit was performed.
- The report and scripts are under `artifacts/paper_kfold/overall_ddg_recheck_20261020_v1/`, including `README.md`, `recheck.json` and `probability_examples.csv`. See Section 27 of training_changes. The primary experiment still provides no evidence of a consistent gain. Neither thresholds nor checkpoint selection were adjusted to favor higher scores. Codex implemented and verified this review.

## 2026-10-20 | Data and experiment review before the next design stage (Codex)

- New artifacts in the development worktree are `scripts/DFG/experiments/artifacts/next_step_review_v1/{audit.py,audit.json,NEXT_STEP_DESIGN.md,verify.log}`. This review made no changes to algorithms, graphs, labels or training and performed no new fits.
- The original control verify procedure again passed for 60 fits in 30 pairs, 186 source files and 503 frozen assets. Independent recalculation matched the report for 120 sets of best/last metrics, 16 sets of means and standard deviations and 16 pooled OOF results. File splits, identities, configurations, bindings of initial parameters and model selection remained consistent. All 668 canonical relation × fold records with training support had positive message-gradient magnitudes. The 17 unseen relation records were retained.
- Cross-referencing prior label disagreements between the authors and the public annotations placed 199 of 428 HCG reentrancy errors and 125 of 211 access control errors at disputed nodes. The complete DDG condition retained the same counts of 199/125. For reentrancy buggy_18, 214 nodes were disputed and 197 of them counted as errors. The corresponding figures for access control were 93/83 for buggy_18 and 42/42 for buggy_26. These errors cannot all be attributed to missing DDG dependencies. The public labels cannot simply be assumed to be ground truth either.
- Positive-node text overlap with the training folds was 99.79% for reentrancy and 99.03% for access control. These are text overlap rates at the node level. They do not measure whole-contract duplication or independently demonstrate memorization. The primary results remain CV validation scores for nodes, without deduplication by source line.
- The next step is a targeted semantic review of 5 known category/file combinations with label disagreements, keeping the current DDG frozen. Only afterward should restricted control dependencies for guards be evaluated on undisputed cases. This proposed DDG plus control dependence extension has yet to be implemented. If all data, configurations and shared initial parameters remain fixed, the current baseline can be reused and the complete candidate requires only 30 new fits. Label or split changes require a separate experiment with no pooling of results.
- This was a design-only phase. No new training or expansion to seven categories began. The new review script initially miscounted attempt logs. The error was corrected and evidence retained. Formal training had no failures. See Section 28 of training_changes. The execution date was 2026-10-20 UTC and 2026-10-19 in the user's time zone. Codex made the changes and conducted the analysis.


## 2026-10-20 | Cross-version verification of the authors' buggy_18 annotations (Codex)

- New evidence is in `scripts/DFG/experiments/artifacts/buggy18_hgt_llm_comparison_v1/` in the development worktree. Six HGT source, CSV and JSON files matched commit f791a855 byte for byte. The local HGT and LLM source files matched for both categories. The HGT annotation sets equaled the unions of CSV injection intervals.
- Using identical preprocessed coordinates, reentrancy had 300 HGT and 82 LLM annotated lines, with 41 LLM annotations out of bounds. Access control had 148/46 lines, with 23 out of bounds. The respective maxima of 840/687 exceeded the 738/560 line positions in the current sources.
- Replaying the same LLM graph endpoints for reentrancy gave 35 positive nodes with author labels and 249 with HGT annotations, a difference of 214 nodes. Access control yielded 17 versus 110, with 93 differences. The counts of 249/110 refer to this projection and do not count native HGT Slither graph nodes. Replaying the authors' own endpoints yielded zero differences.
- The discrepancies predate the recent DDG changes. Resolving possible differences in historical source and annotation versions or in conversion requires checking the authors' generation inputs. Formal labels, graphs and code were unchanged. No retraining occurred. See Section 29 of training_changes. Codex conducted and documented the review.


## 2026-10-20 | Targeted label verification completed for five files (Codex)

- The development worktree contains the artifacts in `scripts/DFG/experiments/artifacts/targeted_label_review_v1/` and the report in `TARGETED_LABEL_REVIEW.md`. Formal graphs, labels and training remain unchanged.
- Of 1127 nodes, 1032 ordinary nodes matched on AST anchor, text and endpoints. Markers were checked for 95 synthetic nodes. All 353 disagreements matched the earlier audit node by node. Three SolidiFI author records contained out-of-bounds or missing entries. For 0x627, an unrelated unchecked_low_level_calls record was attached to changeOwner. For parity, the public annotations covered two function nodes, while all author labels were empty.
- The public CSV also contained 7 questionable ranges among 105 intervals. A separate candidate based on visible injection block boundaries changed only 3 nodes and could not explain the 353 disagreements. In access control buggy_18, an interval covered an ordinary `allowed` declaration. The candidate was excluded from formal ground truth.
- All 32 labeling tests passed without warnings. A syntax error in the new audit script was fixed and documented. Input SHA digests were unchanged. The data discrepancies have been located, while their historical origin and the minimal semantic extent of the vulnerabilities remain unresolved. No training or DDG extension was started. See Section 30 of training_changes. Codex reviewed and documented this work.

## 2026-10-20 | Consolidated design for further research on fixed author graphs (Codex)

- The user decided to suspend further label investigation. Primary experiments will retain the authors' CFG + CG, labels, tokens and original folds. Existing disputes will be documented as limitations. No samples will be removed and no edges will be derived from labels.
- The four-relation Stage K DDG is operational end to end, but the full results do not establish consistent gains. The next candidate retains all v1 relations and adds restricted CONTROL_DEPENDENCE. This combines a DDG with control dependence, a distinct concept from state Def–Use. Interprocedural, reverse-edge and HGT extensions are deferred.
- Source review showed that the earlier semantic IR lacks guard-failure exits, a unified EXIT and branch information. The directional adapter recognizes only four relations. The former verify command scans the entire DFG source set. The next stage will use a separate control IR, an explicit forward adapter and read-only archive verification against the earlier plan manifest. Reusing the old procedures unchanged or revising the earlier seal is inappropriate.
- After a single joint acceptance review of semantics, projection and coverage, the 60 existing fits can be reused if the original graphs, labels, features, folds, numerical training settings and shared untrained initial parameters pass binding checks. Only the candidate's 30 fits would be added. Fold 0 for all four fixed tasks counts toward the total. No separate F1 ablation is planned for each detail, and folds will not be selected by score gains.
- See `scripts/DFG/AUTHOR_GRAPH_NEXT_STAGE_DESIGN_2026-10-20.md` in the development worktree and Section 31 of the change log. This phase covered design and documentation only, without implementation, graph construction, testing or training. Codex made the changes and analyzed the design.
## 2026-10-20 | Implementation of DDG plus restricted control dependence on the authors' graphs (Codex)

- The development worktree adds separate modules in `control_dependency/` and `experiments/guard_extension/`. Only forward CONTROL_DEPENDENCE edges were appended. All original author nodes, labels, tokens, CFG/CG edges and the four Stage K DDG relation types remain intact. The SHA digests of 261 existing code files are unchanged. The HGT and original numerical training functions were untouched.
- The analysis uses a CFG with normal and exceptional exits and computes direct control dependence via postdominance. It covers guards, if statements, early exits and a subset of existing prefix modifiers whose behavior can be established reliably. Whole-function fallback leaves no residual facts. Projection is never guessed when the original graph lacks revert or emit nodes. This extension combines DDG and control dependence and goes beyond pure Def–Use.
- The four tasks gained 3086/1929/2421/1384 edges and 1690/1096/999/464 genuinely new two-layer pairs. Original graph invariants passed. Each graph gained 8 canonical relations, with training support in every fold. Complex unknown semantics, loops and full modifier behavior remain limited.
- All 413 existing regression tests and 73 new tests passed, totaling 486. An initial Path error in the summary was corrected and its log retained. The old grammar still falls back on ambiguous parsing of unparenthesized `!send`. No solc verification was performed.
- Read-only archive verification passed for the 60 earlier fits. The new candidate prepared 30 saved initial parameter sets. The four fold 0 runs count toward the 30. The remaining 26 were scheduled after the prerequisites passed. Execution is sequential on the GPU, with no baseline retraining and the original per-task configurations and best-checkpoint rules. This entry records implementation only. Formal results follow separately without assuming improvement.
- Outputs are in `artifacts/paper_kfold/guard_extension_v1/`. See `IMPLEMENTATION_REPORT.md` and Section 32 of training_changes. Codex implemented, reviewed and documented the work.
## 2026-10-20 | Acceptance of four fold 0 control dependence runs and authorization for all folds (Codex)

- The four formal fold 0 runs passed acceptance. Best BF1 values were 84.6154/90.0000/99.6487/99.4652 for reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, respectively. Three tied the earlier DDG and reentrancy nodes declined by 0.1757 pp. Under the frozen protocol the remaining 26 runs proceeded without score-based selection.
- Independent checks covered minimum loss for best, the final epoch for last, probabilities and classes, supervised gradients and reloads for best and last. The new relation gradients in `enhancement_relations` were nonzero. Execution used one model at a time on the GPU, reusing the earlier 60 fits and four fold 0 runs. Complete results would follow.
- A read-only cross-check identified a missed case involving calls nested in address receivers. An exact scan across the four tasks found only two matching functions, both of which had already fallen back and produced zero facts in this batch. The current graphs were unaffected. A fix is pending for the next version, with this batch's seal retained. Because the old `modifier_context` field is ambiguous, the new relation evidence governs interpretation.
- See `guard_extension_v1/{fold0_independent_review.json,readonly_receiver_review.json,full_controller_001.log}` and Sections 32.6–32.7 of training_changes. Codex implemented, verified and documented the work.
## 2026-10-20 | All folds completed for the authors' HCG plus DDG and control dependence (Codex)

- The guard_extension_v1 batch completed 30 formal candidate fits including the four fold 0 fits. Read-only reuse of 30 fits each from the earlier HCG and complete DDG conditions yielded 90 models in total. Every new task used attempt_001. There were 0 failures, retries or OOM errors. The authors' graphs, labels, tokens, previous DDG, HGT and original numerical training rules remained unchanged.
- The three configurations were the authors' HCG, the same graph with the complete DDG, and that enhanced graph with additional forward CONTROL_DEPENDENCE edges. The control relation was integrated while retaining the previous DDG. The combined design includes control dependence and cannot be described as pure Def–Use.

| Task | HCG best BF1 | Previous DDG best BF1 | Candidate best BF1 | Candidate − DDG (pp) | Higher/tied/lower vs. DDG |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 94.1593 | 94.1593 | 94.1593 | +0.0000 | 0/5/0 |
| Access control, contract | 93.5590 | 93.5590 | 93.5590 | +0.0000 | 0/5/0 |
| Reentrancy, node | 96.0580 | 96.1027 | 96.1210 | +0.0183 | 3/2/5 |
| Access control, node | 95.9723 | 95.8887 | 95.9171 | +0.0284 | 3/4/3 |

- All values are equally weighted fold means of CV validation scores at the checkpoints with minimum validation loss. Node metrics use HCG nodes. HCG denotes a local baseline rerun on the authors' graphs, distinct from the published figures. Last-checkpoint and OOF results are reported separately without substituting a more favorable checkpoint. The candidate's access control node score remained below HCG. There is no current evidence of consistent improvement.
- All contract-level probabilities changed in both tasks, with no class changes. For reentrancy nodes, 25 corrections and 19 regressions reduced total errors from 429 to 423. For access control, 7 corrections and 5 regressions reduced errors from 216 to 214. Both buggy_18 files and AC buggy_26 were unchanged. R buggy_36 gained 2 errors. The parity file gained no new control edges but had 2 corrections, so the overall changes cannot be attributed entirely to direct semantic effects of control edges.
- Across 30 folds, all 240 new canonical relation × fold entries had training support and actual supervised gradients. All 5464 per-epoch gradient records were nonzero. All 60 new best/last checkpoints reloaded exactly. Independent recomputation verified 180 sets of metrics and confusion matrices. The 261 earlier code SHA digests and HEAD were unchanged. The selected 413 regression tests and 73 new tests yielded 486 passes with 35 preexisting warnings. No solc verification was performed.
- The 30 fits took 4959.45 seconds in total, approximately 82.66 minutes. Peak allocated GPU memory was 2894.40 MiB and minimum free memory across the device was 29 MiB. GPU execution remained sequential with one model at a time. The nested receiver call issue awaits correction in the next version. Every affected function in this batch had already fallen back with zero facts. The batch seal remains unchanged.
- Final outputs include `artifacts/paper_kfold/guard_extension_v1/RESULT_REPORT.md`, `RESULT_TABLES.md`, `report.json`, CSV files for folds, paired comparisons, OOF, errors, relations and resources, and acceptance JSON files. Complete predictions and sparse change tables use separate reporting populations. The auxiliary summary denominator was corrected to use the complete sample, leaving formal F1 scores unchanged.
- Sections 32.8–32.11 of the training change log in both worktrees provide details. Earlier documents were extended by appending only. Implementation and all-fold experiments are complete. No further seeds, seven-category expansion, relations or training were initiated automatically. Codex implemented, executed, verified and documented the work.

## 2026-10-20 | Label context and contract readout diagnostics completed (Codex)

- The new standalone `readout_diagnostics/` module writes to `artifacts/readout_diagnostics_v1/`. Graphs, author labels, tokens, DDG, HGT, the original training procedure and previous seals remained unchanged, with 0 new fits. See the README, `DIAGNOSTIC_REPORT.md` and Section 33 of the training change log for source code, commands and reports.
- Nodes were stratified by agreement with reference labels, disagreement or absence of an audit. There were 1127 audited nodes, 353 disagreements and 18619 unaudited nodes. Best-checkpoint GUARD errors across those strata were 55/199/169 for reentrancy and 5/125/84 for access control. The three difficult files still had 252/87/42 errors, of which 197/83/42 involved label disagreements. The public projection is unverified as ground truth, so not all errors can be attributed to labels.
- Sequential replay passed for 30 existing best contract-level checkpoints, covering 768 files and 95232 contribution records. All 512 paired probabilities across configurations changed, with 0 class changes. Maximum discrepancy from historical probabilities was 1.1921e-7. The contracts corresponding to difficult node-level files were all true positives. The two granularities must be distinguished.
- All false negatives had positive local evidence, but the same was true for 65/68 correctly classified benign reentrancy contracts and 56/56 correctly classified benign access control contracts under HCG. Graphs for missed reentrancy cases averaged only 14.6 nodes. The findings do not support a simple explanation based on mean dilution in large graphs or direct adoption of the maximum node score.
- Diagnostic attempt001 failed because it mixed a high-precision reference with GPU margin checks. The failure was retained. Attempt002 passed with exact replay of the head on the original backend, a float64 reference identity and an independent numerical residual check. Historical prediction requirements and original precision were unchanged. All 33 tests passed with 0 failures or skips. There were 30 target forward passes plus 2 additional verification passes and 0 training runs.
- The successful diagnostics took 670.16 seconds in total, with peak allocated memory of 631.81 MiB. `NEXT_STAGE_DESIGN.md` proposes a single zero-initialized attention readout in a 2×2 comparison, requiring 20 additional contract fits if the prerequisites are met. This candidate was neither implemented nor launched in this phase. CV validation and HCG node evaluation were retained, without additional seeds or expansion to seven categories. The earlier receiver-binding issue remains a separate pending correction. The current frozen graphs were verified to be unaffected.
- The code and detailed results for this phase reside only in the development worktree. Documents in both worktrees were extended by appending only. Codex implemented, diagnosed, reviewed and documented the work.
## 2026-10-20 | Contract-level attention readout on fixed author graphs (Codex)

- The development worktree adds a separate `experiments/readout_attention/` implementation and an independent `paper_kfold/readout_attention_v1` batch. The only change replaces each file's mean with a weighted sum using `softmax(h @ a)`, with a 128-dimensional vector a initialized to zero. HGT layers, the original classification head, graphs, labels, tokens, DDG, control dependence, original folds and numerical training rules remain unchanged.
- Both tasks use 5 folds each. Attention on both HCG and GUARD requires 20 new fits, with 20 historical mean-pooling fits reused read-only. Existing weights are copied tensor by tensor from each fold's initial state at optimizer_steps=0, restoring the original fit_seed. No training resumes from a fitted checkpoint. Both HCG and GUARD in the new runs use attention. The graph_kind and readout fields are bound separately.
- All 36 new tests and 57 existing regression tests passed, totaling 93 passes and 4 existing warnings. Four actual zero-step GPU preflight checks passed, with exact HGT outputs, pooling error ≤2.384e-7 and logit error ≤2.1249e-5. HGT and readout gradients were valid, and initial parameters were unchanged. An independent review verified 917 file SHA digests, 20 initial parameter sets and 10 pairs of shared parameters.
- The first 4 formal fold 0 fits must pass the checks before the remaining 16 proceed. Advancement does not depend on F1 gains. The new plan freezes 692 assets, 207 existing code files and 15 new source files. Both reentrancy fold 0 fits are complete, with access control in progress. Full results will follow. Sequential execution on a single GPU reached a minimum of 34 MiB free, without automatic configuration reductions, graph changes or CPU fallback.
- See Section 34, the README and the independent preflight and initialization review JSON files. Documentation changes were append-only, preserving user edits and earlier seals. There were no new node fits, expansion to seven categories or additional seeds. Codex made, implemented and documented the changes.
### 2026-10-20 | Four attention fold 0 runs passed and full five-fold evaluation began (Codex)

- Acceptance checks passed for four candidate runs and 8 checkpoints, including per-epoch early stopping, learning rates, gradients, identity and independently computed metrics. Best BF1 was 84.6154 on both graphs for R and 90 on both for AC, tying mean pooling. Advancement was independent of scores.
- The remaining 16 formal fits proceeded with reuse of the four fold 0 fits. All retained the original configuration and were logged in `full_controller_001.log`. Complete results would follow. An independent review confirmed exact agreement of 7240 shared tensors in 20 initial parameter sets. No empty enhancement relation was inserted into HCG.
- Small discrepancies due to CPU reduction thread counts during review were checked with the original 2 threads. Training and tolerances remained unchanged. See training_changes 34.6 and `fold0_independent_review.json`. Codex executed and documented this work.
## 2026-10-20 | Full five-fold contract attention experiment completed (Codex)

- The readout_attention_v1 batch completed 20 new attention fits and reused 20 earlier mean-pooling fits read-only. The combined evaluation covered 40 models and 80 sets of best and last metrics. All runs used attempt_001, with 0 failures, retries or OOM errors. Verification passed for 40 new checkpoints, per-epoch early stopping and OneCycle, inputs, initial parameters, predictions and independent metrics.
- The sole model change was a within-file weighted readout using `softmax(h @ a)`, adding 128 zero-initialized parameters. Graphs, labels, 512 tokens, DDG, control dependence, HGT, original training rules and folds were unchanged. Both HCG and GUARD in the new directory use attention. Historical mean-pooling results remain intact.

| Contract task | HCG mean BF1 | HCG attention BF1 | Enhanced mean BF1 | Enhanced attention BF1 |
| --- | --- | --- | --- | --- |
| Reentrancy | 94.1593 | 93.5157 | 94.1593 | 94.1593 |
| Access control | 93.5590 | 92.7619 | 93.5590 | 90.5564 |

- All primary results are CV validation scores from the best checkpoints selected by minimum validation loss. For reentrancy, enhanced attention corrected 1 false positive and introduced 1 new false positive, yielding tied F1 despite different predictions. HCG attention introduced 1 false positive. For AC, both attention configurations added 1 false positive each, and enhanced attention also missed proxy.sol and rubixi.sol. None of the original 5 and 6 false negatives in the two tasks were corrected.
- The best-checkpoint interaction of +0.6437 pp for reentrancy arose from deterioration of HCG attention. Enhanced attention did not exceed mean pooling. The AC interaction was −2.2055 pp. In the same column order, last-checkpoint scores were 90.8867/93.0421/91.6169/92.3525 for R and 85.9247/80.7818/84.5429/82.5007 for AC. Higher scores were never substituted for best. No node model was trained, so this batch did not resolve the disputed node labels for buggy18/26.
- All 93 relevant tests passed with 4 existing warnings. Readout gradients were connected and nonzero in all 315 epochs. All 316 audited canonical relations with training support in the enhanced configurations had message gradients. The 9 unseen relations were retained. The 20 fits totaled 3285.44 seconds, with peak allocated memory of 2894.40 MiB and minimum free memory of 21 MiB during sequential GPU execution.
- Results and code reside in the ge-sc-llm-ddg-v11 development worktree. Main outputs include `artifacts/paper_kfold/readout_attention_v1/RESULT_REPORT.md`, `RESULT_TABLES.md`, all CSV files and independent audit JSON files. See Sections 34.7–34.10 of training_changes. Documentation was updated only by appending in both worktrees. Original code and input SHA digests were unchanged.
- This attention candidate yielded no consistent benefits. Mean pooling remains the primary design, and the negative result was archived separately. Work stopped after this batch, without extending seeds, categories to all seven or relations. These findings do not establish that the DDG as a whole is ineffective. Codex implemented, executed, analyzed and documented the experiment.
**Completion date addendum (2026-10-21, Codex).** This phase crossed midnight. The 2026-10-20 heading above marks its start. Acceptance of the full five-fold training and delivery of the final report were completed on 2026-10-21 US Eastern time. UTC and file timestamps are recorded separately in `delivery_manifest.json`. The cumulative fit time of 54.76 minutes excludes other stages and does not represent total wall time.
## 2026-10-21 | Review of the DDG design and completed experiments (Codex)

- The full report and independent evidence are in `scripts/DFG/experiments/artifacts/design_code_review_20261021_v1/REVIEW_REPORT.md` in the development worktree. The latest implementation remains in ge-sc-llm-ddg-v11. The original editing worktree lacks some later state, control and experiment entry points. No algorithms, graphs, labels, HGT or training procedures were changed. No new fit was performed. Earlier seals were retained.
- Graph enhancements for restricted scalar variables, state and simple mappings, access order, restricted inheritance and modifiers, and control dependence are complete, as is full K-fold evaluation for two categories. Outstanding work includes complete interprocedural and cross-transaction summaries, arbitrary storage aliases, full modifier and exception handling, integrated inference on arbitrary source code, seven categories, multiple seeds and independent evaluation. Reverse DDG edges were deliberately deferred.
- The review confirmed that control `cfg.py` misses calls nested inside address conversions used as receivers. A standalone example produced erroneous facts. All affected functions in the frozen data had already fallen back for other reasons. No effect on the released graphs was found. A minimal fix is planned for the next version. The legacy `modifier_context` value false is ambiguous.
- The primary CLI remains scalar-only. The older `reflect_graph` reflects all new relations except DATA_DEF_USE, making it unsuitable as the entry point for the full design. The current formal extension preserves the correct directions for all five relations. The previous overall verify command reports drift because of newly added files. Use the existing read-only archive checks while preserving the seal.
- New evidence on the mechanism shows that HGT averaging across canonical relations can rescale original messages at training nodes without new edges when a validation-only relation is introduced (1 → 0.5 in a small graph). This behavior does not constitute label leakage. The evidence is insufficient to establish it as the principal cause of limited gains. Score differences jointly reflect changes to semantics, aggregation, parameters and optimization.
- On the same primary sequence of experiments, best BF1 was identical across the three configurations for R contracts (94.1593) and AC contracts (93.5590). For R nodes, HCG/DDG/GUARD scored 96.0580/96.1027/96.1210. AC scores were 95.9723/95.8887/95.9171. Consistent gains remain unproven. Attention did not improve results, so mean pooling was retained. The node tasks had only 4 STATE_DEF_USE links for R and 5 for AC. This cannot establish that comprehensive state dependence modeling is ineffective.
- The selected pytest suite yielded 539 passes, 0 failures or skips and 43 preexisting deprecation warnings. The initial grammar environment failure was archived separately. The review included 9 scalar probes, receiver reproduction and direction and aggregation probes. Independent recalculation matched 380 sets of best/last metrics, and seals matched 222 execution source files. No solc checks, formal GPU training or exhaustive checkpoint reloads were run. See Section 35 of training_changes. Codex reviewed and documented this work.
## 2026-10-21 | Consolidation plan for the next stage (Codex)

- Based on the complete K-fold results and Section 35 review, first correct receiver binding, clarify modifier evidence and unify the full profile, forward adapter and archive entry point. Retain mean pooling, original graph labels and previous results. Do not extend relations or attention at this stage. See Section 36 of training_changes.
- After the correction, compare normalized graph, feature and label digests for all four tasks. Equivalent graphs and computations require no retraining. Earlier results remain attributed to their original run versions. If anything changes, document the impact separately and create a new batch, preserving historical seals.
- Then conduct one limited diagnostic of actual messages, the effects of averaging over canonical relations and additional context. Use at most 12 fixed source functions as positive, negative and fallback examples. Distinguish absent dependencies, out-of-scope cases, missing projections and integrated relations with no gain. Avoid separate K-fold runs for every detail. An intervention at inference time is distinct from a training ablation.
- The first two stages add 0 formal fits. Only after diagnostics clearly support a new methodological hypothesis should a single controlled candidate be designed. Do not automatically launch 60/90 runs, seven-category experiments or multiple seeds. This entry records a plan only. No code changes, new tests or training were performed. Codex designed and documented the plan.
## 2026-10-21 | Unified DDG implementation and acceptance completed (Codex)

- The current code in `ge-sc-llm-ddg-v11/scripts/DFG/integration/` adds graph construction for baseline/scalar/full/full_guard, exact projection invariants, a forward model adapter for five relations and a read-only archive entry point. The original worktree's code was not migrated. The READMEs in both worktrees identify the entry points. Section 37 of the training change log provides details. Codex implemented, reviewed and documented the work.
- The correction to nested receiver calls and side-effect handling applies whole-function fallback to control analysis involving unknown semantics, leaving no partial control facts. Under the same assertion, the old implementation failed with 2 facts and the new implementation passed with fallback and 0 facts. Modifier fields distinguish the legacy prefix stage. The three stages share max_iterations with a default of 100000. All 230 existing production Python SHA digests are unchanged. The user's auto_version_solc edits and earlier seals were preserved.
- All four real tasks were rebuilt from the authors' original HCG, with outputs under `artifacts/integration_release_v1/rebuilt/`. Node counts were 18312/13432/12036/7710 and final edge counts were 28605/21620/18638/13127. Node labels, tokens, original edges, schemas and actual ordered DGL endpoints were equivalent. The two node tasks differed only in renumbered ddg_fact_indices (1885/2455 edge attributes). This precludes claiming identical full fingerprints. Existing checkpoint bindings are unchanged. The default final control fingerprints were rechecked successfully for all four graphs.
- The 12-function oracle was sealed in advance and passed all checks, with 4 positive projections, 4 cases lacking the specified relation and 4 out-of-scope fallback cases. Codex reviewed the source. No independent human certification or solc execution occurred. Final results appear in `oracle/validation_v2/results.json`. The initial tool counting failure and correction were retained.
- CPU diagnostics used the saved, shared untrained initial parameters for the four tasks. In 6879/4350/4655/2006 nodes, the denominator for averaging over canonical relations changed without added incoming edges. Of those nodes, 6056/3866/3945/1647 exhibited an actual change in first-layer aggregation. For R expression nodes, the incoming canonical relation count rose from 18 to 31. The maximum error in the first-layer scaling formula was 9.5367e-7. This establishes a mechanism only. It cannot establish a post-training gain or explain the limited improvements conclusively.
- The final relevant pytest suite yielded 613 passes with 0 failures or skips and 31 preexisting warnings. Read-only verification of the original overall_cv batch covered 60 fits, 60 receipts and 689 recorded files. Checkpoints were verified by SHA without reloading every checkpoint. This phase produced 0 formal fits and 0 new F1 results. HGT, tokens, labels, folds and training rules remained unchanged. No expansion to seven categories or additional seeds was launched.
- The current restricted engineering workflow is operational end to end. It does not establish a complete Solidity DDG. Arbitrary interprocedural and cross-transaction analysis, storage aliases and complex modifiers and exceptions remain unsupported. Earlier integrated results showed no consistent improvement. Mean pooling remains in place and the negative attention results are retained. Any further research would consider only one incremental aggregation candidate supported by mechanistic evidence. Separate evaluation would be required, and improvement is uncertain.
- See `integration/README.md` for entry points and commands and `experiments/artifacts/integration_release_v1/IMPLEMENTATION_REPORT.md` for the complete report. Sections 35–36 retain the earlier review and plan. Handover and training documents were updated by appending only in both worktrees. This phase ended with implementation consolidation and diagnostics.


### Git archive and consistency check (2026-10-21)

The current integration/state/control/experiment implementations and text
evidence are archived on ddg-v1.1-correctness. Main retains historical code.
The DFG README first paragraphs deliberately differ: main points to the
development worktree; development links its local integration entry point.
HANDOVER and training_changes remain byte-identical across both worktrees.
The main-only auto_version_solc.py change consists of three leading blank lines.

Upload/local-only scope is recorded in docs/github_archive_2026-10-21.json.
Large raw text and binary graph/checkpoint assets stay local; original receipts
and manifests retain their binding identities. A fresh clone is not a complete
experiment-data backup. No historical plan/seal is rewritten.

After archival commits, validate each completed modern batch in development:
~~~bash
python -B -m scripts.DFG.integration.archive --batch scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1 --output /tmp/overall-archive-UNIQUE.json
python -B -m scripts.DFG.integration.archive --batch scripts/DFG/experiments/artifacts/paper_kfold/guard_extension_v1 --output /tmp/guard-archive-UNIQUE.json
python -B -m scripts.DFG.integration.archive --batch scripts/DFG/experiments/artifacts/paper_kfold/readout_attention_v1 --output /tmp/attention-archive-UNIQUE.json
~~~
Choose fresh output filenames. These verify recorded source/input/checkpoint
hashes and receipts without training or changing execution guards.

## 2026-10-23 DFG v2 Prompt 0完成及三文档补记（Codex）

- 当前开发树为 `ge-sc-llm-ddg-v11`，分支 `dfg-v2`。Prompt 0审计已提交为 `085eb86e14f9d13f19a4f6ba937fb3fce279e13b`；基础为 `29a9b4e`，保留既有DDG实现与实验。该提交只增加侦察脚本及报告，没有实现v2新算法、没有开始Prompt 1，也没有新增训练。
- 本轮按用户明确要求，补齐本交接文档、`docs/training_changes_2026-10-07.md`第38节（详细决策/实施/验证）及 `scripts/DFG/dfg_v2/PROGRESS.md`。旧正文保留；上一条“Prompt 0不修改旧文档”是当时的执行边界，本次授权后已完成追加，不再表示当前旧文档尚未更新。修改、审阅与记录AI：Codex。
- 唯一已批准的方案选择：v2后续统一复用已有 `state/stage_k/profile.py::SupportedSourceView` 与源码SHA绑定的既有版本元数据；未知版本继续回退，不新建状态节点、不猜编译器版本。原SourceView下AC合约锚点804/922=87.20%曾触发暂停；经用户批准后为872/922=94.58%。另外R合约2360/2369=99.62%，R节点1788/1788、AC节点403/403均100%。保留原视图失败证据，不改原始审计JSON为通过。
- 输入是作者CFG+CG结构/标签加本地已冻结的CodeT5p-770m tokenizer ID；节点任务是漏洞文件的HCG子集，不是下载的另一套CFG-only图。四任务文件/节点/边为R合约142/18312/19267、AC合约114/13432/15538、R节点71/12036/11710、AC节点57/7710/8840。token抽样800/800逐元素相同，float32[512]，未加载LLM encoder。
- 原标量对照仍调用未修改的 `integration.pipeline.build_graph(profile="scalar")`，没有套用新视图来改变对照。四任务支持函数/源码总函数为2035/3404、2128/3148、1210/2045、1550/1958；新增DATA_DEF_USE边3561/4032/1894/2836。新基线图只写入新产物目录，不替换任何旧图。
- Prompt 0回归223 passed、0 failed、29条现有弃用warning；5个审计/汇总脚本Python3.7语法与拒绝覆盖检查通过。原11063个受保护已跟踪文件SHA当时全部一致；本轮仅允许三个文档追加，不把历史保护快照改写成新时点结果。
- 已有四任务nested内层名单，在内存重新生成与冻结内容4/4一致。v2拟使用nested协议；历史paper_kfold仍是CV validation，不重命名历史成绩。G*外层测试选型问题及nested checkpoint绑定适配只是待确认建议，尚未实施；后续改方案先征求用户。
- 完整证据见 `scripts/DFG/dfg_v2/RECON.md`、`recon.json`、`PROGRESS.md` 和 `scripts/DFG/experiments/artifacts/dfg_v2/recon/`。下一步为Prompt 1，当前尚未启动。
- **GitHub同步待办**：WSL访问origin时DNS解析失败；Windows Git尝试也未取得有效认证，未成功读取远端引用、未推送。用户随后明确要求“先不推送，等解决后再推送”，本轮停止网络排查，仅保留本地提交。不声称本地与GitHub已一致。之后应先fetch核对远端分支，再正常推送 `dfg-v2` 并检查双方commit SHA相同；不force push，不把该分支合入main或ddg-v1.1-correctness。

### 2026-10-23 DFG v2推送恢复补记（Codex）

用户重新授权尝试后，已通过Windows Git＋WSL既有 `gh auth git-credential` 完成fetch与正常快进push：origin/dfg-v2由29a9b4e更新到e76eec1，包含Prompt 0代码085eb86和三文档补记e76eec1。没有force push，也没有GitHub分支保护/审批策略拒绝。此前障碍是WSL DNS解析失败，以及Windows Git无法直接找到WSL的凭据助手；WSL本身的DNS问题尚未修复。

凭据助手仅以本次Git命令的临时配置调用，不读取/输出token，不改全局Git、DNS或代理设置。原“待推送”条目保留为历史快照，当前P0与三文档更新已经上传；本次状态补记也纳入同一dfg-v2分支，最终以本地HEAD与实时ls-remote SHA相同验收。其他分支和本地实验二进制保持不变。修改与核验AI：Codex。


## 2026-10-23 DFG v2 Prompt 1完成（Codex）

- 开发树ge-sc-llm-ddg-v11、分支dfg-v2，从远端修订1f2a308开始，pull --ff-only确认最新。仅新增dfg_v2下5个模块和3个测试文件，旧DDG/HGT/tokenizer/训练脚本/图/标签/折/产物不改。
- 已打通G0–G3R输入→DGL→原节点/合约分类器。原边保留原reflect，新正向单向；G3R显式REV仅在模型输入生成。env_source有独立类型参数，排除节点监督和合约mean池化；标签哨兵不写回图。
- 默认mean仍用原HGT；可选nonempty_mean诊断只改变跨关系分母。复制来源有SHA，无FunctionType，主forward直接继承。
- “旧DATA_DEF_USE被反射”的测试预期已先征求用户并获同意，改为验证真实已修复行为，旧代码与PROMPTS不改。新PROMPTS的SupportedSourceView、G* inner选型及nested checkpoint决策已明确，后续阶段才实施。
- 新测试65通过，原DDG+graph_utils223通过，共288；0失败/跳过，分别8/29条DGL/NetworkX弃用警告。G0两任务初值/RNG/前向与旧模型精确一致，新关系在HGT中有实际message梯度，aux不监督/不池化和图不变量通过。
- 11060个冻结已跟踪文件SHA不变，三文档仅追加；证据artifacts/dfg_v2/prompt1_v1/，详细training_changes第39节及dfg_v2/PROGRESS.md。
- 只做CPU小图接口验收，无训练、程序分析、真实v2语义图生成或GPU预检。旧extend_forward未作为v2新图推理验收。Prompt 1本地提交后停止，未push、未开始Prompt 2。实施与记录AI：Codex。


## 2026-10-23 DFG v2 Prompt 1b双向主配置完成（Codex）

- 用户已明确采用双向，基于0449355执行最新Prompt 1b；pull --ff-only确认起点已同步。主配置变为G1R→G2R→G3R，G0原HCG、G3正向对照保留，默认G1/G2移除且不静默变义。旧P1记录和产物保持历史含义。
- 只修改dfg_v2/__init__.py、model_input.py及两个对应测试文件。REV按关系配置生成，不再只识别G3R名称；NetworkX只存正向，模型输入为独立REV canonical。env_source资格由ENV_FLOW决定。原DDG/HGT/tokenizer、模型forward、监督/池化和训练代码不变。
- 验证原reflect会混合同类型WRITES_STATE方向及异类型反射/真实反向；v2显式REV隔离该问题。当前原DATA_DEF_USE单向特判保留。G0初值/RNG/前向等价、错误输入拒绝、辅助节点不监督/不池化、新关系梯度均通过。
- 新验收86 passed，旧DDG+graph_utils223 passed，共309；0失败/跳过，8/29条已有弃用警告。两文件环境干预在同一profile同初值下执行：G3环境表示不受使用处改变，G3R实际收到使用上下文，且不跨文件传播。这不证明F1提升。
- 11072个受保护已跟踪文件SHA一致，三文档仅追加。证据artifacts/dfg_v2/prompt1b_v1/；详细方案选择、实现、数值、命令和限制见training_changes第40节及dfg_v2/PROGRESS.md。固定token不等于隐藏表示不学习，“环境收益最大”尚无效果证据。
- CPU小图接口验证，无新训练、真实v2语义图、GPU/solc验收；未开始Prompt 2。依共享约定本地提交后停止，本轮未push。修改、复核与记录AI：Codex。


## 2026-10-24 DFG v2 Prompt 2 L1扩展完成（Codex）

- 基于dfg-v2@5526009，pull --ff-only确认最新，新增v2内7个生产模块和4个测试文件；旧DDG/HGT/tokenizer、P1/P1b、标签、固定折和历史产物不改。无替代方案变更，沿用已批准SupportedSourceView。
- L1支持聚合局部/参数、legacy单变量var、强/弱定义以及Stage J受限modifier/继承。旧成功函数直接保留；仅回退函数重试。不同来源视图精确投影，函数级失败无残留，保留所有原HCG节点/属性/基础边，只加正向DATA_DEF_USE；G1R在模型输入加显式REV。
- 四任务支持数：R合约2035→3128/3404，AC合约2128→2791/3148，R节点1210→1960/2045，AC节点1550→1856/1958；对应DDG边3561→5659、4032→5713、1894→3419、2836→3889。6923个旧成功任务内函数实例solver全字段一致，原事实和边逐项保留；modifier事实过滤均0。
- 四个CPU G1R模型注册通过，512维特征保持。最终v2 182＋旧回归223＝405项通过，0失败/跳过，8/29条既有弃用warning。11077个受保护文件SHA不变，三文档只追加。
- 实际grammar的delete/前缀update下标形状做v2顶层AST适配；未改parser。无名称聚合声明的恢复route审计已修正；首轮产物不覆盖，最终图/报告在artifacts/dfg_v2/l1_build/final_route_audit/。两轮图计算摘要和投影事实相等，仅route证明信息变化。
- 详细记录见training_changes第41节与dfg_v2/PROGRESS.md；测试/构图/比较/保护收据在artifacts/dfg_v2/prompt2_v1/。依旧是基变量近似，ordinary call引用副作用不跟踪，复杂modifier/版本不明/assembly等仍回退；覆盖提升不代表F1提升。
- 未训练、未执行solc、未开始Prompt 3/L2或L3。按共享约定本地提交Prompt 2后停止，本轮未push。实施、复核与记录AI：Codex。


## 2026-10-24 DFG v2 Prompt 3 L2状态声明中转关系完成（Codex）

- 起点为dfg-v2@80afa66681ba46f848472895eae6871957a3c7ec，已核对远端同一提交。按最新版共享上下文与Prompt 3实施，新增8个生产文件、8个测试文件；既有代码只在v2/l1_access.py提取共享AST形状识别函数。旧DDG、HGT、tokenizer、标签、固定折和历史产物不变。
- L2在Prompt 2最终L1图上增加WRITES_STATE（语句→已有状态声明）与READS_STATE（声明→语句），不新建节点。G2R通过既有adapter生成显式REV；NetworkX只存正向。局部遮蔽按整个callable保守处理，同文件C3唯一声明绑定，有限storage别名取并集，不做调用摘要或跨函数到达定义。
- ProjectionView仅去掉词法作用域版本门槛，保留预处理token一致性与精确AST映射。四任务362个原SourceView成功文件实例映射一致；额外恢复8个文件的59个状态锚点，四任务锚点全部100%。L1仍使用既有视图；四任务L1完整图与计算fingerprint重建均相同。
- 用户明确批准收紧push/pop：仅确认接收者为动态数组或bytes时记录读＋写；合约对象同名方法和类型不明者按普通调用记录可确认读取，审计跳过写入原因。核验实际被访问的字段/元素类型与alias指向类型，不只看根变量名。修复前2项回归失败，修复后相关72项通过。

| 任务 | 原节点 | WRITES_STATE | READS_STATE | L1回退函数中有L2的数量/总数 | 来自回退函数的L2边 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 重入合约 | 18312 | 3108 | 4314 | 182/276 | 480 |
| 访问控制合约 | 13432 | 1609 | 2208 | 224/357 | 707 |
| 重入节点 | 12036 | 2254 | 3070 | 51/85 | 195 |
| 访问控制节点 | 7710 | 767 | 1091 | 72/102 | 284 |

- 四个CPU G2R模型构造/schema通过，512维特征保持；没有真实图前向、训练、优化器更新或F1结果。原节点顺序/属性/标签/token、原CFG/CG及L1边/key/证据全部保留。无对应节点的读写只审计丢弃，四任务unmapped出现数219/228/101/93。
- 新增162项测试；全部v2 344项＋旧DDG/graph_utils 223项＝567 passed，0失败/跳过；8/29条既有弃用warning。每任务seed=0抽20条，共80条边经独立Codex源码复核（85处出现、5条alias边），未发现具体错误；不等同专家标注或solc编译验证。
- 最终图和manifest/audit/acceptance/model_schema/edge_sample在artifacts/dfg_v2/l2_build/；前后证据、测试日志/XML、投影比较和复核在artifacts/dfg_v2/prompt3_v1/。旧push_pop_review顶层source字段误被后续语料覆盖，已保留原件并另写corrected审计，源码身份与70处语料出现重新核验；未因此改变图或标签。
- 详细文件、选择、命令和限制见training_changes第42节；20条完整端点源码见dfg_v2/PROGRESS.md。L2为流不敏感的基变量中转关系，不证明执行可达、别名精确或检测收益。未开展L3/Prompt 4、外部编译或训练；按共享约定本地提交后停止，本轮未push。实施、复核与记录AI：Codex。


## 2026-10-24 Prompt 4.0：L2三个正确性修订与独立重建（Codex）

按更新后的PROMPTS.md（47f3f2c）先完成Prompt 4第0部分，未改变方案，也未提前加入L3文件。修改state_access.py让struct_field_assignment只访问value字段，避免把call选项名value/gas误读为状态；state_binding.py把精确string/bytes类型计入有版本证据的legacy局部storage引用，bytes1…bytes32不纳入；units.py增加try_statement的attempt区域，缺HCG节点计unmapped，不挂函数节点。l2.py/projection_view.py/tests/test_l2.py仅删除末尾多余空行。

新增test_prompt4_zero.py共20项，实际grammar先行核验。相同测试修复前10 failed/10 passed；修复后连相关既有测试126 passed。最终全v2 364 passed、旧DDG+graph_utils 223 passed，共587项，0失败/跳过，8/29条既有弃用warning。测试包含版本不确定、显式memory/calldata、var字符串/字节引用、名字字段和接收者读取、try独立归属及图不变量。仅解析器/语义测试，未执行solc。

四任务已重建至artifacts/dfg_v2/l2_build_r1/，原l2_build/只读保留。逐任务新增/删除边均0，边属性变化均0，完整图fingerprint全部一致。unmapped仍219/228/101/93，alias绑定仍45/29/42/29，WRITES/READS仍3108/4314、1609/2208、2254/3070、767/1091。说明这些反例缺陷确实已由回归覆盖，但本批真实图未触发改变投影结果的情况；不能据“图相同”认为修复无效。

后续L3及G2R使用l2_build_r1/。不重跑L1：本次修改的units/state_binding/state_access不在L1导入路径，l1*.py与其旧依赖SHA均保持，EOF清理无计算改变。P2最终L1作为输入仅核验manifest/SHA，不覆盖。原标签/token、CFG/CG、HGT和训练逻辑保持。

实际命令（环境同§4.1）：
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_build --output scripts/DFG/experiments/artifacts/dfg_v2/l2_build_r1
~~~
输出已存在，禁止覆盖重跑。证据在artifacts/dfg_v2/prompt4_v1/p4zero/，包括grammar_probe、before/after、全回归日志/XML、rebuild.log和逐任务comparison.json（边差异证据列表为空）。本阶段单独本地提交“Prompt 4.0”，随后才实现第1–5部分；未push、未训练。实施、复核与记录AI：Codex。


## 2026-10-24 Prompt 4 L3实施中：等待一项已确认的AST适配决策（Codex）

阶段4.0已提交71f19dc，后续实现目前尚未提交、未封存L3正式产物。新增env.py/tokens.py/l3.py/l3_build.py/l3_forward.py及test_env.py/test_tokens.py/test_l3.py/test_l3_build.py。已完成14键/18写法、词法遮蔽和明确import别名、辅助节点旁路叠加、离线冻结token编码、L2链式绑定及隔离CPU前向验收入口。未修改HGT、tokenizer原逻辑、训练脚本或原图标签。

独立定向测试：env 63项、tokens 42项、archive/forward guards 24项通过；L3集成除下述待决策反例外23项通过（1项明确deselected，不计作全套通过）。重入合约原图token离线抽样20/20逐位一致。首次集成测试另有5项因共享合成夹具正例缺category而失败，现仅补齐新测试夹具schema；没有修改真实标签、模型或降低断言。真实L3四任务构图和8次CPU前向尚未执行，无训练。

阻断反例：实际grammar把msg.gas + gasleft()解析成call_expression(function=binary_expression(...,gasleft))；this.balance + address(this).balance的最外member对象也可能是binary_expression。按文档仅识别裸function/direct object会漏识别合法写法。完整20例探针在prompt4_v1/env/call_precedence_probe.json。保留test_spellings_merge_per_file_and_edge_not_per_occurrence的失败断言，没有用改写源码或删测试掩盖问题。

已通过异步问题请求用户批准“受限AST后缀适配”：仅沿已确认的未加括号binary右侧/unary参数恢复已知ENV调用/成员，继续检查遮蔽；不越过显式计算括号，不修改grammar、源码、HCG或模型。此项超出文档字面AST匹配规则，按用户“替代方案须先征求同意”要求暂未应用。备选是保留规则并明确漏识别限制。待答复后继续完成测试、真实图验收、详细记录和Prompt 4第二次提交。状态证据在prompt4_v1/pending_decision.json。实施与记录AI：Codex。


## 2026-10-24 DFG v2 Prompt 4 L3完成补记（Codex）

- 第0部分已单独提交71f19dc；第44节对应的待决策记录保留。用户已批准受限AST后缀适配：仅已确认的binary.right/unary.argument、保持遮蔽与显式复合括号边界；新增可审计原/leaf跨度。相同84项测试从13失败修复至全部通过。
- 新增env.py、tokens.py、l3.py、l3_build.py、l3_forward.py及4个测试文件。14键/18写法按文件合并env_source，只向精确投影的原Unit节点加ENV_FLOW；REV在模型adapter生成。原节点、标签/token、CFG/CG/L1/L2全部保持；aux不监督、不池化。离线固定tokenizer重编码80/80逐位一致。

| 任务 | 文件 | 原节点 | env节点 | ENV_FLOW | unmapped出现 | L1回退中有ENV的函数/回退总数 | 回退贡献ENV边 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 重入合约 | 142 | 18312 | 298 | 3857 | 288 | 56/276 | 108 |
| 访问控制合约 | 114 | 13432 | 261 | 2536 | 314 | 97/357 | 160 |
| 重入节点 | 71 | 12036 | 187 | 3200 | 126 | 26/85 | 42 |
| 访问控制节点 | 57 | 7710 | 182 | 1948 | 121 | 37/102 | 58 |

- 四任务8次CPU eval/no_grad前向全部finite；G3每层同键跨文件差异0，G3R确实获得使用上下文。不代表检测F1提升。部分不同邻域仍在1e-6内容差相同，已逐对记录并作静态解释；未确认原因明确保留，不宣称全部已解释。
- 最终v2 538＋旧DDG/graph_utils 223＝761 passed，0失败/跳过；8/29条既有弃用warning。独立验收365 runtime SHA、L2/L1绑定、不变量、80边/84处源码和8前向收据通过；11095个保护文件及历史文档prefix不变。
- 最终图：artifacts/dfg_v2/l3_build/；L2输入：l2_build_r1/；验收/审批/前后测试/只读静态复核：prompt4_v1/。详细选择和命令见training_changes第45节，PROGRESS附每任务20条共80条样本。
- 本轮只完成Prompt 4，不训练、不算F1、不测GPU、不执行solc、不开始Prompt 5；按共享要求本地提交后停止，未push。实施、复核与记录AI：Codex。


## 2026-10-25 DFG v2 Prompt 5.0 完成（Codex）

新增attention_probe/grammar_shape_audit及两份测试；旧分析器、HGT、特征、图、标签和训练逻辑保持。四次CPU诊断的8层重算误差全部0，1070对历史观测均重现。第一层多邻居注意力高度集中，第二层没有相同的饱和现象；731对实际是非零但1e-6容差内接近，不能将全部对称作one-hot导致完全相同，也未额外实测G0。grammar覆盖384文件实例：吞push/pop与表达式user_defined_type候选均0，无分析器修订阻断。新审计器补齐空白前缀及metadata资产校验，最终证据在prompt5_v1/grammar_shape_audit_r1/与attention_probe/。

用户已批准后续“清单加载一次、各层调用一次复用图”和“20个合成身份进行5/10折通用性测试”两项调整，真实fold和旧解析器不变。详细选择、指标与限制见training_changes第46节，测试执行结果见PROGRESS本轮记录。按要求先本地提交Prompt5.0，之后继续统一入口，未push/训练/solc。修改AI：Codex。


Final verification: v2 597 passed (8 existing warnings), legacy DDG/graph_utils 223 passed (29 existing warnings); 820 passed, 0 failed/skipped. Grammar targeted 42 passed, attention targeted 17 passed. Logs: prompt5_v1/phase0_final_v2.log and phase0_final_legacy.log. All 11114 protected tracked file SHAs and all three original document prefixes verified unchanged. Grammar r1 task JSON SHAs equal the prior scan; only audit input guards improved.


## 2026-10-25 DFG v2 Prompt 5 统一入口完成（Codex）

- 新增pipeline、tasks/inputs、store/cli及EXTENDING与测试，旧L1/L2/L3、HGT、tokenizer、标签、折和训练代码不变。两项用户批准选择已落实：每任务源码加载一次、各层调用一次复用；20合成身份验证原5/10折。额外固定source_metadata引用，保留原版本证据。
- 四任务12张新增图的完整/计算指纹全部与历史产物一致；4个F0原文件引用保持，4/4 F3去aux等于F2。新store登记16个图项与20个模型schema。源码384实例全部可用；原标签、token和fold没有改变。
- 最终699 v2＋223旧回归＝922 passed，0失败/跳过，8/29条既有弃用warning；三组新增定向43/31/28项。真实图构建只做20次CPU schema构造，未训练。F0原路径/SHA直引，F3供G3/G3R共用；REV只在adapter。
- 产物inputs/、graphs_v1/；验收日志与历史12图比较在prompt5_v1/；后续读新store。verify核验数据与schema，允许无关代码新增；build期间runtime必须一致。详细选择和实际命令见training_changes第47节与PROGRESS。按要求本地提交，未push/执行下一Prompt。修改AI：Codex。


Final acceptance: cli build exited 0; independent cli verify exited 0 (16 graph entries, 20 recorded schemas, 0 verification HGT constructions/forwards). Actual runtime SHA map still matches build-time; original 11114 protected files and historical document prefixes verified unchanged. Proof: prompt5_v1/final_acceptance.json.


## 2026-10-25 DFG v2 Prompt 6 正确性验证完成（Codex）

- 按要求先封存20组手写Oracle源码/期望（提交aded502），再新增oracle_check、validate_slither、review_sheet、score_review及测试（提交f80073f）。L1/L2/L3、HGT、tokenizer、图、标签和训练代码均未修改；11128个受保护文件SHA及三份历史文档前缀保持。
- 用户批准tuple按现有语句节点验证：检查定义→tuple→使用及声明身份/禁止边，明确未验证tuple内部逐元素值流，不增加节点或改分析器。此选择已详记training_changes第48节。
- 最终Oracle 20例全部执行，17例与封存期望完全一致；8个差异逐项分类为7个期望问题、1个L1实现覆盖缺口。for更新已有独立HCG节点；gasleft的实际拼写为gasleft()。真实缺口为call{value: x}中的struct_expression使L1函数级回退、漏掉x的读取。原函数/图仍保留，无部分DDG残留。本轮未修复，作为Prompt 6b输入；原期望未改。
- v2测试765＋旧DDG/graph_utils测试223＝988 passed，0失败/跳过，8/29条既有弃用warning。测试通过不代表Oracle全部匹配或完整Solidity语义已验证。
- 人工空表：scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv，R/AC各15文件、共512条边。只填写verdict（correct/wrong/unsure）和note；其他列、顺序和行数保持。空表/来源/封存均已保存，AI未填写判定。
- Slither可用，但无获准的离线solc，且部分清单缺精确版本；R 142/AC 114文件全部明确跳过，未执行编译、下载或安装。L1外部对照仅有已投影端点证据，不宣称完整事件级召回。
- 详细结论见scripts/DFG/dfg_v2/PROMPT6_REPORT.md；审计产物在artifacts/dfg_v2/prompt6_v1/。本轮新增中文段落曾受PowerShell管道编码影响，已按UTF-8重写并验证历史前缀未变。仅本地三阶段提交，未push、训练或开始Prompt 6b/7/8。实施、复核与记录AI：Codex。


## 2026-10-25 DFG v2 Prompt 6b 完成（Codex）

- 仅在v2的ExtendedAccessExtractor.reads补call选项与经用户批准的new_expression类型名处理；原分析器/HGT/tokenizer/标签/折不改。修复提交f270ed6，审计与新分类提交c09bbbc。
- 四任务重建通过verify与完整store_diff_r2：重入合约/节点、访问控制合约/节点分别恢复7/4/6/3个函数，新增DATA_DEF_USE 51/50/60/34条；旧边消失0，L2/L3、节点/标签/token保持。真实恢复均来自new_expression，不能全部归因于call选项语法。
- 两项验收调整均先获用户同意：只允许ddg_fact_indices编号重排且解析事实逐条相同；仍fallback且无事实/无残留的函数允许回退原因推进并单列。R两个任务各3个原因推进，未算恢复。其他属性和身份严格。
- 原review_v1的512条边全部保持语义，76行仅引用换号；合约任务新增111条不在旧抽样范围。空表仍未人工填写，评分已通过--equivalence绑定新store，不能据空表声称精确率。
- Oracle18/20匹配；16_call_option_fields已修复，剩余7项仍为原期望问题。CLASSIFICATIONS_v2绑定修复提交，原Oracle/CLASSIFICATIONS不改。最终共同回归886 v2+223旧=1109 passed；8/29条既有warning。
- 后续入口为scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json。首次graphs_v2因临时.py被runtime扫描导致封存失败，原件保留；同输入独立重建r1，387个运行文件摘要一致。不得使用失败目录或覆写旧graphs_v1。
- 详细选择、命令和SHA见training_changes第49节与PROGRESS；11,172个非授权修改的原跟踪文件SHA保持。未训练、未push。实施、复核和记录AI：Codex。


## 2026-10-25 DFG v2 Prompt 6c：真实Slither对照完成（Codex）

- 用户明确允许安装/下载solc，覆盖模板“仅用户自行安装”限制。新增solc-select 1.0.4、pycryptodome 3.20.0，原包版本保持；26个编译器逐个校验SHA256/Keccak和版本，未修改全局solc版本。源码版本来源为43 metadata、207 pragma_derived、6 fallback_default；最后一类经用户批准单列，不因编译失败换版本。
- 新增l1_occurrences.py及两份测试，扩展validate_slither.py；只读复用L1实际分析路由，导出未投影事件集合。入口初始化、回退、继承上下文及声明身份均可追溯；不能映射的整文件不报部分P/R。没有修改L2/L3、图、标签、HGT或训练。
- 256文件：239可比较，11 solc编译失败，6旧编译器CFG缺文件名不可比较；Slither分析失败/unknown/工具跳过均0。重入L1 P/R=72.946%/88.961%，L2=98.902%/86.946%；访问控制L1=60.526%/87.871%，L2=98.299%/85.417%。这是读写事件集合一致性，不是漏洞F1或DDG边召回。
- L1 extra主要是Slither集合没有对应项的入口DEF，missing主要来自保留的回退函数。支持函数内召回99.573%/99.646%仅作诊断，不替换主分母。已核验L2一例初始化范围差异及两例多行位置差异（实际边存在）；其余不一致尚未逐一人工判断。
- 实现提交7918427；最终886 v2＋223旧回归=1109通过，0失败/跳过，8/29条既有弃用警告。11,172个其他原跟踪文件及历史文档前缀不变。完整结果与封存位于prompt6c_v1/slither_full/，独立复核result_review.json；大报告和编译器保留本地，不纳入普通Git提交。
- 详细记录见training_changes第50节、PROGRESS及PROMPT6BC_REPORT.md。当前可用图仍为graphs_v2_r1/store.json；人工512边表未填写，Oracle样例未做编译验证。未启动Prompt7/8或模型训练，未push。实施、复核与记录AI：Codex。


## 2026-10-25 DFG v2 Prompt 6d 完成（Codex）

- 先核验更新文档、dfg-v2/f14194b、旧store及6c seal。新增slither_align/slither_mapping/slither_review/review_supplement和测试；唯一分析器改动为new_expression直接call_argument读取。四任务该形状均0，未重做6b或扩展DDG。
- 修正比较器的IR事件合并、Slither内部scope重命名、entry抢配和delete分类，保留v1/v2/v3。最终13,857差异逐条机械分类；773 other固定seed0抽172，逐条核对未发现支持范围内的v2_defect，不能推广为全部DDG正确。6c原指标不变；新增跨度P/R与漏洞F1无关。
- 6个缺filename文件254节点，仅76精确、98无独立文本、80文本不等，整文件门槛均未过，继续not_comparable。111条新增边已导出review_v1b（51/60），人工verdict/note全空，未报告人工precision。
- 临时cli build成功：四任务12张增强图完整/计算指纹均与graphs_v2_r1一致；16图项文件SHA相同，4个F0引用及20个schema不变。只删除本轮临时重复图约0.84GB，保留比较证明和日志；原图、标签、token、CFG/CG/HGT/训练代码不变。graphs_v2_r1继续作为Prompt7/8输入。
- 最终970项v2＋223项旧DDG/graph_utils＝1193 passed，0失败/跳过，8/29条已有弃用warning。详细选择、命令、全部分类和证据见training_changes第51节、PROMPT6D_REPORT.md与PROMPT6D_CATEGORY_EXAMPLES.md。
- 执行偏差如实保留：辅助复核超范围运行2文件共3次只读Slither，发现后停止，未并入正式统计；没有安装下载或改变样本。另5条modifier初读判断已撤回，封存产物未改。
- 本轮停在6d：未训练、未开始Prompt7/8、未push。实施、复核与记录AI：Codex。


## 2026-10-25 DFG v2 Prompt 6d.1 完成（Codex）

- 已读更新§4.1/6d.1并pull --ff-only确认最新；6b复用。本轮仅修改验证工具，不改分析器/pipeline/HGT/tokenizer/图/标签/划分/训练。新增slither_units、slither_patterns、slither_conventions及六个手写例/测试，扩展slither_align和slither_review。
- L2改为(Unit,变量,READ/WRITE)计数：R候选7658→7485、FP290→117；AC3994→3863、FP192→61，匹配/FN不变。明确消除同一已匹配Unit中的重复FP135/120，共255；净FP减少304还含49个未匹配alias Unit内的重复归并。L1完全不变，指标是事件一致性而非漏洞F1。
- 原773 other=255重复已解决+517新谓词+1 rubixi状态循环未解释。五类各5例谓词核查全部成立；旧172重分类+剩余1+新25共198审查记录：60artifact、50scope、72convention、16unclear，0确认v2_defect。16unclear对应15身份；另76绑定差异全部state_name_ambiguous→scope_limit，没有真实继承回退丢状态的命中。
- 已有可信solc0.5.11运行6手写文件，6/6成功；无真实语料Slither重跑/下载。局部标量循环Phi与L2状态循环证据不相同；storage/reference不以memory探针强推。241个状态成员链write_base_read尚缺对应最小机制实证，不能称全部convention。
- 最终1075 v2+223旧=1298 passed，0失败/跳过，8/29既有warning。中间转义/集成错误、Unit跨度分类修订及输入SHA绑定修订均留日志，不覆盖旧报告。最终alignment_v4_r2、review_r2、binding_review及final_acceptance在prompt6d1_v1/。
- 图仍是graphs_v2_r1。全部13553差异中203逐条审阅、13350未逐条语义判定；新谓词517中391未逐条审阅。剩余other未查0不等于所有差异已证明正确；review gate仍unresolved_analyst_findings。原512/111边人工表未填，不训练/不开始6e、7、8。详细见training_changes§52、PROMPT6D1_REPORT.md。实施、复核与记录AI：Codex。


## 2026-10-25 DFG v2 Prompt 6d.2 验证收尾（Codex）

修改与审查AI：Codex。开始95775d3，分支dfg-v2；仅新增验证工具、测试与记录，原分析器、HGT、图/特征/标签/折不变。详细选择、尝试和命令见training_changes§53及dfg_v2/PROMPT6D2_REPORT.md。

最终gate为passed_with_bounded_FN_residuals。28非空组固定随机242样本全部谓词成立；25组accepted、3组带残留。全量仍10个FN（9聚合loop＋rubixi1），按用户同意附加条件核查无真实body写遗漏、无定义覆盖/KILL及已有依赖污染（限当前抽象），不宣称机制全部查明。**graphs_v2_r1/store.json确定为Prompt7/8最终图存储**，SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。

alias178FP实际全为READ，0多根FP；4FN为callable内同名局部的保守范围。bare342、initializer771、fallback2402、aggregate25已全量身份/形状核验。批准补两版shape probe；总16尝试13成功3语法失败，失败保留且只重试失败项，无语料重编译/安装。旧分类和512/111人工表未改。

全部1159v2＋223旧＝1382 passed，0失败/跳过；16图20schema只读校验通过。新增7验证.py、5测试、9fixture及报告；三文档仅追加。运行产物在WSL的prompt6d2_v1，本地提交代码/报告，不自动push，不开始训练或Prompt7。


## 2026-10-26 DFG v2 Prompt 7：接入通过，GPU验收受显存阻断（Codex）

修改、复核与记录AI：Codex。新增dfg_v2/experiment/及5测试文件，保留旧实现。新协议dfg-v2-nested：inner_train监督、inner_val早停和strict-min best、outer_test训练后评分；完整固定图前向，env_source不进入监督/池化/指标。支持seal/初值/实际checkpoint/原节点预测身份核验及成功复用、失败显式retry。

用户批准两处选择：G0共同参数精确对齐，新增关系用各剖面原Xavier界限；原/新CPU及GPU各3轮短检查单列，先过G3R显存门槛。详见training_changes§54、PROGRESS和PROMPT7_REPORT.md。

1495测试通过（1272v2+223旧），0失败/跳过；真实R合约fold0两引擎CPU三轮train/val损失最大差0。4任务16图20schema核验通过，最终图仍graphs_v2_r1。

8job计划已封存于artifacts/dfg_v2/prompt7_v1/pilot。首个R合约G3R在第1轮后因最低空闲12MiB<100停止（allocated3299.85/reserved3536MiB；非OOM）。0/8成功，1失败，0重试；partial best及失败/资源记录保留。其余7job、GPU历史对照与完整GPU验收未执行，不报告F1提升，不进入Prompt8。未修改模型/图/超参，未自动切CPU/降配/关闭其他程序。

模板allocator方案在旧torch1.8.1上尚未确认支持；当前probe已独立进程。需用户决定资源措施后再显式重跑该失败fit。代码和记录本地提交，原始运行产物留WSL，不自动push。


## 2026-10-26 DFG v2 Prompt 7b：接入完成，CPU 数值验收未通过（Codex）

实施、复核与记录AI：Codex。基于60aa23e，新增共享K/Q/V层及nonempty_mean版本，默认original保留；layer_impl进入模型、plan、初值、checkpoint/result，跨实现恢复被拒绝。原HGT/DDG/tokenizer/图/标签/fold及优化器数值规则未改。

用户批准：相对梯度按参数张量尺度计算，同时报告逐元素差；小图近零梯度纯相对门槛失败后增加1e-8绝对容差。前向逐位一致、CPU三轮损失1e-6门槛未放宽。新增94项；全部1366v2+223旧=1589通过，0失败/跳过，8/29条既有警告。

四组mean真实CPU前向/梯度通过，三轮损失差均超过1e-6；R/G0/nonempty_mean前向一致，但一个query权重梯度差1.593e-8>允许1.023e-8，随后停止。共5组静态、4对/8次CPU三轮诊断（24epoch）；最后一组和nonempty轨迹未跑。CPU best/last重载一致；不混计为8次GPU pilot。

未发现AC/G0初值/监督/优化器混用；证据符合反向累加与Adam放大解释，但无逐步轨迹不能认定唯一原因。0次GPU诊断、0/8pilot，新pilot plan未封存，旧P7失败记录不改。不能宣称显存已解决，不开始Prompt8。

详见PROMPT7B_REPORT.md、training_changes§55；产物prompt7b_v1留WSL。冻结范围外11061个跟踪文件SHA一致，固定4任务16图校验通过；三文档旧正文仅追加。代码/报告本地提交，不自动推送。


## 2026-10-26 DFG v2 Prompt 7b.1：严格float64预检停止（修改AI：Codex）

在dfg-v2@c079e3a新增隔离数值验收入口及27测试；原HGT/shared层、trainer、优化器、特征、图、标签、折不改。DGL支持float64且小图前向逐位相同；但近零key bias残差的相对差0.13316>1e-10（绝对差2.76e-18），严格验收仍失败。未放宽门槛，未启动真实图fit/GPU/8次pilot。

漏关系负例可检出：两种reducer前向差0.0695/0.1032、各9个非bias梯度失败。新27测试、全v2 1393＋旧223＝1616通过；数值门槛失败和工具测试通过分别记录。11251旧跟踪文件、前批164文件SHA不变，旧文仅追加。最初诊断注入的shape错误与修正日志保留，未改关键断言。

详见scripts/DFG/dfg_v2/PROMPT7B1_REPORT.md、PROGRESS.md和training_changes§56；产物prompt7b1_v1留WSL。下一步须确认近零梯度的混合容差及隔离float64输入适配，不能直接宣布等价或进入Prompt8。本轮仅本地提交，不自动推送。


## 2026-10-26：DFG v2 Prompt 7b.2 数值验收与CPU OOM停止（修改AI：Codex）

- 新增3诊断模块/3测试；原HGT/model/trainer/优化器/DDG/token/图/标签/fold不改。按新模板登记全局尺度梯度容差，旧失败保留。
- 六真实静态前向逐位一致/梯度通过；R/G0/mean三轮差1.55431e-15通过。
- R/G3R/mean的float64原实现被WSL内核OOM杀死(-9，匿名RSS约7.24GiB；WSL7865MiB+2GiBswap)，这是CPU内存，不是RTX3050显存。剩余4轨迹对、全部GPU/pilot未跑；无新pilot计划，不进入Prompt8、不自动重试。
- 零梯度并非只有key bias；单来源/无监督末层/初始饱和均存在。两组额外项已取证，其余4组解释待完成。
- 新138含于全量：1531v2+223旧=1754通过，0失败/跳过。11,254旧文件、184旧产物、固定16图/20schema不变；新GPU验收另补best/last实际SHA检查。
- 详情PROMPT7B2_REPORT.md、PROGRESS.md、training_changes §57；产物prompt7b2_v1含resource_failure/kernel。先确认WSL资源方案再显式新attempt；本地commit，不自动push。


## 2026-10-26：DFG v2 Prompt 7b.3 数值通过、pilot显存门槛停止（修改AI：Codex）

- 新增RSS守护、新版CPU放行和近零梯度静态分类；原HGT/model/trainer/DDG/token/图/标签/fold不改。六静态复用，补跑AC/G0与AC/G3R float64三轮通过；R/G0nonempty实际RSS超6.5GiB主动终止。两R/G3R按更新模板不运行，旧OOM失败保留，新清单不覆盖旧政策。
- 7次GPU三轮诊断完成：G0/G3R共享相对原实现最大差7.6294e-6／3.5763e-7，历史重放差0；best/last验收通过。全部1884测试通过（1661v2＋223旧）。
- 新8项pilot计划/初值/输入已封存。第一项R合约G3R shared在第1轮后整卡最低空闲66MiB<100停止，allocated1824.086／reserved2048MiB，无CUDAOOM。0/8完成，其余7未跑，不修改门槛、不重试、不启动Prompt8。partial best不是完整成绩。
- 三份记录已追加，详见PROMPT7B3_REPORT.md、training_changes §58；运行产物prompt7b3_v1留现有WSL。旧246诊断产物、图/标签/折/源码绑定不变，本地提交但未自动push。下一步先由用户决定显存方案；单模型独立进程串行本轮已经使用。


## 2026-10-26：最终实验设备安排及Prompt 7b.4启动（修改AI：Codex）

用户明确最终实验会迁移到显存充足的服务器；当前4GiB RTX3050仅为本地开发/验收环境，不将本地显存限制作为最终实验规模约束。服务器型号/环境尚未核验，届时仍须绑定图、初值、配置和设备记录，不能仅凭计划宣称已经完成服务器验收。

Prompt 7b.4按用户批准增加启动基线与逐任务独立进程；原模型/图/训练数学不改，旧失败保留。统计名称改为“PyTorch分配器之外的未归属占用估计”，不能用整卡减reserved推断其他进程占用。详细选择与最终结果将追加到training_changes §59及PROGRESS；当前只是执行前登记。


## 2026-10-26：DFG v2 Prompt 7b.4资源核验与停止（修改AI：Codex）

- 新增启动前显存检查及资源计划，仅最小改run.py；旧HGT/model/trainer/DDG/图/特征/标签/fold/数值规则不改。用户批准逐任务独立进程与“未归属占用估计”名称，旧计划行为保持。新8项plan直接引用旧未训练初值。
- 实测CUDA前free3526MiB，初始化CUDA/DGL后2234MiB，1292MiB差额不在Torch reserved内。因此旧“约2GiB来自其他程序”的归因不成立。训练peak allocated1824.086/reserved2048，minimum free76<100，第1轮后按门槛停止；无CUDAOOM。
- pilot0/8：1失败、7未启动，无自动retry。partial best保留，无last/最终结果/完整梯度与重载验收；不进入Prompt8、不用单轮估计150fit时长。
- 全1725v2+223旧=1948测试通过；新增64包含其中。旧538产物、原计算文件/图/标签/初值/计划及三文档旧正文保留。详细见PROMPT7B4_REPORT.md、PROGRESS及training_changes §59。运行产物prompt7b4_v1留WSL，源码/报告本地commit，不自动push。
- **最终实验将放到显存充足的服务器；现在只是本地RTX3050 4GiB受限。** 尚未实际验收服务器，后续应先核验环境、路径和冻结输入身份，再继续验收；本轮不自动改模型或降低资源门槛。


## 2026-10-26：DFG v2 Prompt 7c 本机8项pilot完成（修改AI：Codex）

- 用户明确选择先留本机，并批准local_dev_v1：启动≥3000MiB不变；运行中<100MiB仅提醒，OOM/非有限/其他错误仍停止。旧策略与P7b4失败现场保留。新增local_dev及最小资源计划/入口/验收接入；HGT/model/trainer/DDG/图/token/标签/fold不改。
- 新plan 363814c88c3dd9e22aa61a9bf6e2f5ee5f59b7dfc7262d6685e671e287aa94e5，只读引用P7b4→P7b3的原8份未训练初值；shared_projection、fold0/seed1、nested协议与各任务参数不变。
- 8/8完成并验收、0失败/重试；best/last重载logits逐位一致、预测身份/env_source排除通过。G3R训练支持canonical共266个任务检查非零梯度，留出12个单列；G0不适用新增关系条件。
- R合约G3R最低81MiB，memory_tight=true；其余最低478–1447MiB。全部无OOM/非有限/采样错误，possible_memory_spill=false。时长提醒并不能证明换出。
- 全1792v2+223旧=2015测试通过（新增67包含其中），旧582产物与原计算文件不变。报告PROMPT7C_REPORT.md，详记training_changes §60；产物prompt7c_v1留现有WSL。
- 仅排期估计：Prompt8阶段A60次约5.83h、B90次约8.95h、总150次约14.79h；来自8次单折及canonical插值，不保证其他折耗时。没有启动Prompt8或比较F1优劣。
- **最终正式实验仍计划在显存充足服务器运行；本机4GiB只是当前开发限制。** 用户本轮暂不迁移，服务器环境尚未实际核验。等待后续确认再开展下一阶段；本地commit，不自动push。


## 2026-10-26：DFG v2 Prompt 8完整计划准备（修改AI：Codex）

- 新增批次计划/串行调度/统计/报告模块，最小接入v2 run；原DDG、HGT、tokenizer、trainer、图/标签/折/初始化及训练数学不变。用户批准独立准备授权及统计解释，旧8pilot批准和产物保留。
- 150个正式任务（A60 G0/G3R；B90 G1R/G2R/G3）、30家族及150份新初值完成封存；实际tensor摘要、零步数、共同G0参数全部通过。plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de。正式训练仍0/150，不复用pilot成绩。
- 最终1967 v2+223旧=2190测试通过，0失败/跳过；817旧产物及三文档原文保留。修复报告入口接口不匹配、完整汇总分发与失败恢复边界，未改训练数值。
- 总空间预计26.35GiB、门槛52.70GiB，E盘实际空闲248.15GiB；产物仍在E盘承载WSL。A约5.83h、B约8.95h是估计。阶段A须审阅计划后确认启动，A中间报告后再确认B；无自动重试/选折/扩展seed。
- 本轮使用nested协议：inner_val早停，结束后outer_test评分；全图前向、原HCG节点指标，不能直接比较旧paper_kfold。best主、last辅；节点zsplit，5折合约描述性，A的Holm等待B，G*只在完整矩阵后由inner选择。
- **最终实验计划在显存充足的服务器整批完成；当前4GiB只是本机开发限制。** 尚未部署服务器，未来整批重跑并核验环境，不混合本地/服务器成绩。
- 详见scripts/DFG/dfg_v2/PROMPT8_REPORT.md、PROGRESS.md和training_changes §61；本轮仅本地commit，不自动push。代码与计划准备完成不等于DDG有效性已得到证明。


## 2026-10-26：DFG v2 Prompt 8A 阶段 A 启动记录（修改AI：Codex）

- 本节是执行中登记，尚不代表60项训练或中间报告完成；最终状态另行追加。按更新§4.1/8A读取并pull同步至6dd5d986bf6fa1fade1bc8b247a9fd3035712385；生产代码不改。
- 继续使用prompt8_v1/batch1原150项计划和已保存初值。plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de、seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8保持。用户本轮8A请求已排他写入stage_A_authorization.json，只授权A的G0/G3R共60任务；B未授权，旧准备授权不修改。
- 前置图store核验通过；150份已存初值和30个初始化家族逐值验收通过。文档“初始batch verify报告0/150”与现有完整阶段CLI不符，改用已有run.verify(require_complete=False)只读清点，前置时0/150；未修改验证器或放宽结束验收。定向175包含于全部1967 v2，加223旧回归共2190通过，0失败/跳过。
- 已按冻结顺序启动独立子进程串行训练；60项全部验收通过之前只看进度、耗时和资源，不查看或汇总F1。local_dev_v1保持：启动free≥3000MiB，运行低于100MiB只记memory_tight；OOM、非有限值或校验错误停止整批，不自动重试。启动前GPU free3524MiB，Windows E盘实际free264104554496字节。
- 新辅助核验、测试与执行记录在prompt8a_v1；模型产物仍在原计划指定目录，不迁移或覆盖旧实验。详情见training_changes §62及PROGRESS。阶段A完成后生成固定G3R−G0中间报告并停止，不执行B、不计算G*。
- **最终实验将按用户安排在显存充足的服务器整批重跑；当前RTX3050 4GiB只是本机限制。** 服务器尚未实际部署或验收，不混合本机和未来服务器成绩。实施、核验与记录AI：Codex。


## 2026-10-27：DFG v2 Prompt 8A 阶段 A 完成与中间结果（修改AI：Codex）

- 阶段A的60项G0/G3R正式fit全部完成并验收，0失败、0重试，均为attempt_001；执行、独立verify和interim命令退出码均0。B的90项未执行，G*未计算，中间报告完成后停止。没有修改生产代码或冻结plan/seal/图/标签/初值；起点仍6dd5d98。
- 以下为nested outer_test、best主终点的Buggy-F1，单位百分数，均值±样本标准差；节点按原HCG节点，非源码行去重指标。

| 任务 | G0 Buggy-F1 | G3R Buggy-F1 | G3R−G0（pp） | 提升/持平/下降折 |
| --- | --- | --- | --- | --- |
| 重入合约 | 92.7326 ± 5.4566 | 94.1612 ± 6.3579 | +1.4286 | 1/4/0 |
| 重入节点 | 96.4276 ± 6.5918 | 96.9344 ± 6.6127 | +0.5068 | 10/0/0 |
| 访问控制合约 | 94.6066 ± 1.6532 | 95.4075 ± 3.2189 | +0.8009 | 1/3/1 |
| 访问控制节点 | 96.1753 ± 6.2062 | 95.9716 ± 6.1255 | -0.2037 | 2/5/3 |

- last辅助差值依次为：重入合约+3.5417pp、重入节点+0.0741pp、访问控制合约−1.7325pp、访问控制节点+0.7999pp；完整均值与标准差在training_changes §62及报告，不用last替换best。重入节点best的10折方向一致、原始p=0.001953125；访问控制节点best下降、p=0.6055766163。两项合约收益集中在个别折，不能宣称普遍稳定改善。
- 全60项checkpoint身份、原节点预测、env_source排除和best/last重载证据通过；1986条任务折级有训练支持的新增canonical首轮消息梯度>0，94条仅留出关系梯度0并保留。定向175含于v2 1967，加旧223共2190 distinct tests通过，0失败/跳过。
- 控制器实际33548.08秒（9.32h）；fit内累计16202.67秒（4.50h，含验证/保存/重载/导出）；另verify208.23秒、interim432.69秒。启动前重复核验所有已有成功任务，存在二次增长的CPU/I/O校验开销，不是打印短日志造成。前31项定点审计只说明该样本范围，不将其计时外推成全批精确归因；本批冻结流程未更改。
- 峰值allocated/reserved=1893.47/2148MiB，整卡最低free18MiB；5项memory_tight，1项possible_memory_spill（R合约G3R fold2），仅为提醒，未发生OOM/数值/验收失败，不据此断言换出。
- 中间报告：prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md，SHA 55933fa880ef9e4f26c6c1d502f4f959d469d0a8fc7aba734403d8a589443b51；15份CSV及JSON均由batch_records/interim_A.json绑定。详见dfg_v2/PROMPT8A_REPORT.md及training_changes §62.7起。
- 仍为单seed、共享训练数据的K折；全固定图前向，并非完全归纳测试，不直接与旧paper_kfold分数比较。人工512/111边表未填，Holm等待B，不归因到单独语义层，不修改争议标签。最终服务器显存充足是用户后续安排，尚未实际验收；需整批重跑，不混本机成绩。实施、复核与记录AI：Codex。

## 2026-10-27：Prompt 8A GitHub 结果归档（修改 AI：Codex）

按用户“将所有结果推送github”的要求，将Prompt8准备与Prompt8A阶段A的1721份文本结果/预测/日志/验收原样纳入Git；没有修改计算代码或原产物。270份.pt（约11.41GiB）与临时锁仍留本地，SHA及范围见docs/github_archive_prompt8a_2026-10-27.json，说明见同名.md。60项已完成，B未执行。只克隆仓库仍需另配输入图/token及模型资产才能重跑。


## 2026-10-27：DFG v2 Prompt 8B.0 性能修订完成（修改 AI：Codex）

- 仅新增/最小接入experiment编排与校验：完整验收缓存、可信父进程ticket、fit三次完整输入检查及保存/重载快速检查；原trainer/HGT/DDG/图/token/标签/folds/初值/早停/统计不改。用户批准增加DGL边索引副本内容比较，补足共享视图_version不联动的漏洞。
- 2个AC节点fold0证明（G0/G3R）与阶段A逐位一致：全部逐轮损失差0，best/last权重与inner/outer预测完全相同；不算正式训练。2108项v2＋223项旧回归通过，0失败/跳过；最终重新完整核验A的60/60通过，B仍0。
- 新证明进程100.26/136.50秒，旧A对应537.60/582.93秒；两者启动验收量不同，不能外推统一提速。真实缓存完整验收1.861秒→命中约2.2毫秒；新best保存均值0.443/0.549秒。旧函数计时缺失，报告明确代理与实测区别。
- 新独立prompt8b0_v1/stage_B_amendment.json及seal已封存，execution_authorized=false；原plan/seal/A结果不改。B暂作3–6小时工程预算，另留15–30分钟验收/报告（保守预留6–8小时），仍需独立授权。未跑B、未选G*，不自动push。
- 详见scripts/DFG/dfg_v2/PROMPT8B0_REPORT.md与training_changes §63。快速缓存有元数据局限，阶段结束仍做完整SHA；三份文档只追加。最终实验按用户安排在显存充足服务器整批运行，当前4GiB只是本机限制；服务器尚未实际验收，不混用本机成绩。


## 2026-10-28：Prompt 8B 阶段B授权与启动准备（修改 AI：Codex）

读取更新§4.1/8B并pull同步至220d258f284dacd52374ba95c7284f461005a23e。本轮明确授权原计划阶段B的G1R/G2R/G3共90项，独立stage_B_authorization.json绑定plan、seal、8B.0修订、中间报告receipt和用户请求原文；旧A授权与修订execution_authorized=false保持原样。准备记录prompt8b_v1/，冻结生产代码不改，先回归测试再原控制器逐任务独立进程串行；运行中只查进度/资源，不汇总F1。失败停止、不自动重试，不因分数挑折。

本节只登记启动，不代表90项完成。完成后按文档全量verify→inner_val select→summarize；A的60项只读复用，G*不看outer_test，额外seed即使触发也不执行。最终正式实验按用户安排在显存充足服务器整批运行，当前RTX3050 4GiB只是本机限制；服务器尚未实际验收，不混用本机成绩。


## 2026-10-28：DFG v2 Prompt 8B 完整结果与选型（修改 AI：Codex）

- 阶段B90项全成功，复用A60项，完整150/150通过完整验收，0失败、0重试；原计算代码298文件SHA及图/标签/特征/划分/初始化/超参保持不变。
- 预注册主对比仍为G3R−G0的best BF1，四任务差值+1.4286/+0.5068/+0.8009/−0.2037pp；重入节点该家族Holm p=.0078125，AC节点未改善。
- 内层验证选出G*=G2R（局部DDG+状态读写及显式REV），内层相对G0+0.831863pp；满足补seed条件但没有执行授权，本轮不继续训练。
- best主终点BF1均值（百分数，四任务顺序为重入合约/重入节点/AC合约/AC节点）：G0=92.7326/96.4276/94.6066/96.1753；G2R=94.8490/96.9420/95.4075/95.6227。重入节点10折全提升，AC节点反而下降；不能宣称全面有效。其余剖面与标准差、MF1/P/R、last、OOF、配对统计及敏感性表全部保留。
- 本轮为dfg-v2-nested-v1：inner_train更新参数，inner_val选择best和全局G*，outer_test只作结束评分；完整固定任务图前向，节点按原HCG节点计分且排除env_source。不是旧paper_kfold的CV validation，也不是新的外部独立数据测试。G0是作者下载图在本地冻结协议下训练所得基线，非论文表格原始数字。 last在部分任务与best方向相反，不替换预定主终点；G2R未解决AC buggy_18/26主要错误。
- 测试2331通过（2108v2+223旧，0失败/跳过）；150项best/last重载一致。独立复算及A历史结果不变性核验通过；新增Holm家族、方向消融和G*机制表属于完整报告预定内容。人工依赖边512/111条抽查仍未填，不宣称完整语义或泛化已验证。
- B执行4.614小时，fit内部2.429小时另计口径；峰值allocated/reserved1829.03/2026MiB、最低整卡free53MiB，7项memory_tight，均无OOM/失败。最终核验/报告耗时详见command.json，不混作额外训练。
- 报告scripts/DFG/dfg_v2/PROMPT8B_REPORT.md；完整CSV/JSON在scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/。详细记录training_changes§64、PROGRESS已追加；本地提交，尚未push，无新seed/其他类别/服务器迁移。
- 最终实验将按用户安排在显存充足的服务器整批运行；当前RTX3050 4GiB只约束本机。服务器尚未部署或实际验收，后续不能混合本机与服务器成绩。


### 2026-10-28 Prompt 8B GitHub结果归档（Codex）

用户要求推送GitHub。沿用阶段A方式，归档新增90个正式结果、完整150结果报告、预测/收据及8B.0与8B验收文本，原产物不变。共2811个文件（831.12 MiB）；两个超限JSON保留原文件并提供SHA一致的gzip副本；权重与输入图仍在本地。详见 docs/github_archive_prompt8b_2026-10-28.md / .json。生产代码没有改动，训练无需重跑。推送目标仅origin/dfg-v2，使用此前Windows Git＋WSL gh方式；最终推送是否成功以实时远端SHA核验为准。


## 2026-10-28/29：DFG v2 Prompt 8C完成（修改AI：Codex）


本轮新增diagnostics8c十模块、README、8组测试和PROMPT8C_REPORT.md。生产DDG/HGT/tokenizer/训练器、冻结图/标签/折/150结果/plan/seal/selection不改。三项已批准选择：100节点orig/C1/C2与50合约orig分开；Wilson仅P/R；G0P保留G0节点并限定逐层分母证明。

150结果验收和独立重评分全部通过。80CSV固定Git对象一致，128源码及19746节点身份核验通过。疑似缺失正例Rbuggy18=214，ACbuggy18/26=93/42；附带作者标注还有高行号，不能推断作者遇CSV重叠停止。参考脚本424项比较422一致，两处buggy35注释正则计数差异已解释。C1/C2仅诊断假设，不改真值。

最重要发现：不学习的名称规则在C1已有约99% BF1。100/100best名称置换前向完成，另1项不改名门槛与归档逐位一致；训练0次。R G0 BF1 96.43→35.61，G3R96.93→38.49；AC G0 96.18→10.70，G3R95.97→10.53，主要增加漏报。测试时置换含分布变化，不能宣称纯因果或部署性能。非SolidiFI分类/概率全部不变；D原指标80项与B完全一致。

两类buggy22/36均精确重复且跨折；38近重复对/22连通簇。实际图没有独立modifier调用节点，不能称不存在节点为孤立；结构两跳不等于守卫执行。G0P20fit计划/seal/授权模板及CPU分母证明已准备，execution_authorized=false；没有训练、没有把G0P接入训练CLI。当前折不改，未来分组折只写方案。

最终2455测试通过（2232v2+223旧，0失败/跳过），8/29条既有弃用警告。3480受保护引用和298历史计算SHA一致。100worker内部合计2324.03s，最大allocated/reserved572.07/588MiB，0正式失败/重试。开发期诊断接口修复和验证记录详见training_changes§65；产物在scripts/DFG/experiments/artifacts/dfg_v2/prompt8c_v1/。

最终正式实验按用户安排在显存充足服务器整批运行；当前RTX3050 4GiB只约束本机。服务器尚未部署/实测，不混合两地成绩。512/111条人工依赖审查仍未完成。仅本地提交，未push，停在E授权点，不自动开始新seed/其余五类/新关系。


## 2026-10-29：DFG v2 Prompt 8D完成（修改AI：Codex）

新增诊断与候选分组基准旁路，原算法/图/标签/历史折/150结果/8C不改。按用户批准完成300次best推断（全量同长标记名、匹配标记子集、匹配普通名，各100）；0正式训练。下表为orig节点BF1等权折均值（%），不是新特征重训成绩。

|任务|剖面|原特征|8C idN|B全量同长|B匹配标记|C匹配普通名|
|---|---|---:|---:|---:|---:|---:|
|重入节点|G0|96.4276|35.6136|60.1317|95.3652|96.3192|
|重入节点|G3R|96.9344|38.4866|67.7559|95.8106|96.9344|
|访问控制节点|G0|96.1753|10.7029|90.1299|95.9495|96.1753|
|访问控制节点|G3R|95.9716|10.5259|93.3903|95.7184|95.9526|

**正式训练前的阻断项：只把注入名改为idN仍保留可识别标记。** 原文本中idN为0；改名后无学习idN规则在SolidiFI C2上AC99.983625、R99.977786 BF1。已记录证据，未静默换方案或修改F seal；必须先征求用户对普通/注入名称一致处理等替代策略的意见。C1/C2本身也只是诊断假设。


A/D/E已完成；没有证据认定作者附带行列表来自buggy24。完整P/R/翻转/概率、独立复核及资源见PROMPT8D_REPORT。匹配覆盖不同，不作纯因果解读。

最终2643测试通过（2420v2+223旧），0失败/错误/跳过，8/29条既有弃用警告。4071历史引用和298计算文件SHA一致，三份文档旧正文只追加。F170计划、30个分组嵌套折、51490行特征复核与恒等视图证明已准备，execution_authorized=false。两分支各1CPU epoch共2次验收optimizer更新，正式fit=0；scheduler地址比较首份失败保留，数值复核未重训。详细结果/选择/命令见PROMPT8D_REPORT.md、training_changes§66及README。
最终正式实验将按用户安排在显存充足服务器整批运行，当前RTX3050 4GiB只是本机限制；服务器未部署/实测，不混合两地成绩。当前停在F，不执行170fit、加seed或扩展五类。512/111人工依赖核验仍未完成。本轮本地提交，不push。


### 2026-10-29 Prompt 8D GitHub结果归档（Codex）

按用户推送请求，在5f31a66代码/报告提交之后，追加1176个Prompt8D文本结果和证据文件（约431.50MiB），覆盖300推断、汇总、审计、测试、候选分组计划及idN命名风险；文件清单见docs/github_archive_prompt8d_2026-10-29.json，说明见同名.md。原文件逐字节保留，4个CPU验收checkpoint和14个特征NPZ留在本地，不修改旧seal/图/标签或重跑模型。三份文档只追加。本次WSL Git直接连接GitHub已成功，正常推送dfg-v2，最终以本地/远端SHA核验一致为完成依据。F170仍未授权，命名替代方案尚需讨论。最终实验使用显存充足服务器的安排保持，当前本机限制与服务器结果不混用。


## 2026-10-29：DFG v2 Prompt 8E 验收执行并按失败门槛停止（修改 AI：Codex）

新增 benchmark_v2 五个命名/探针/验收旁路模块、两组测试及 PROMPT8E_REPORT.md。原 DDG、HGT、tokenizer、训练器、图/标签/特征/折/旧结果不改。用户批准仅在内存 code 改写副本上复用分析器作事实与投影验收；正式图不改，临时结果丢弃。旧 8D/F 在新目录单独标记 superseded，原 plan/seal/特征保留。

128 源码、80 SolidiFI 文件、4807 个文件内标记名映射到同角色真实名；872 个不同替换拼写均有普通代码证据，语法/AST 拓扑检查通过。80 文件×合约/节点两粒度共160项 L1/L2/L3 证据/端点核验全部通过。

**命名门槛没有通过，不能称新基准已准备完可训练。** N-real P2 的 SolidiFI pooled BF1：重入 orig/C1=64.7050/67.8373，比全正低10.3122/8.6960pp；访问控制=67.7445/69.4994，比全正高9.4670/9.3613pp，超过5pp门槛。P3 N-real AUC=0.643159>0.60（原名0.999430、idN0.998474）。映射、协议事先封存，没有换种子/调名字/门槛后重测。指标已独立重算。

保存 acceptance_decision/seal 和 execution_authorized=false 模板；没有生成新的NPZ视图或可运行170计划，也未执行后续特征装配/恒等验收、N-anon或正式训练。P3有15次CPU逻辑回归诊断，HGT正式fit=0。不能把验收决定的seal当训练plan seal。

2678个唯一测试通过（2455 v2，其中8项验收测试在全套后单独执行；223旧回归），0失败/跳过，8/29条既有弃用警告。337绑定引用及8B.0修订后的298历史计算文件SHA一致。详细选择、限制、命令、结果见 training_changes §67 和 PROMPT8E_REPORT.md。

最终正式实验按用户安排在显存充足服务器运行；当前 RTX3050 4GiB 仅限制本机开发，服务器尚未实际验收，两地结果不混报。本轮本地提交、不自动push。后续先讨论新的命名协议/研究口径，不自动为追求过门槛反复试验。


### 2026-10-29 Prompt 8E GitHub 结果归档（修改 AI：Codex）

按用户推送请求，在 96aa7420 代码/报告提交之后，追加归档全部 64 个 Prompt 8E JSON/日志结果（97.11 MiB），包括名称映射、160 项语义核验、探针、验收决定和测试证据。清单与说明见 docs/github_archive_prompt8e_2026-10-29.{json,md}。原结果和 seal 字节不变；开发期失败检查及更正、推送前历史收据一并保留。当前命名门槛仍未通过，正式 HGT 训练 0 次，不自动启动新计划。使用 WSL Git 正常推送 origin/dfg-v2，最终以本地/远端 SHA 一致核验。最终服务器实验安排不变。


## 2026-10-29：DFG v2 Prompt 8F 绑定与投影核验完成，全量计划阻断（修改 AI：Codex）

- 新增声明绑定匿名化、内存 code 副本核验及停止入口（benchmark_v2/anon_binding.py、anon_parity.py、prepare_anon.py），新增35项测试、README和PROMPT8F_REPORT.md。原DDG/HGT/tokenizer/训练器、图/标签/折及旧产物不改。
- 两项用户批准：51处旧式构造函数与所属合约共用匿名名；存在整文件回退时先完成核验，阻止全量探针/特征/可运行170-fit计划封存。不能保留原名混入N-anon，也不能删掉回退样本。
- 256个类别/文件/源码身份中，97个绑定可改写（4025个声明级匿名映射、9594处替换），159个整文件回退；最终87个通过依赖/投影核验，另10个有合成节点来源歧义。四任务384个文件引用对应132通过、233回退、19投影阻断。通过子集不代表完整N-anon。
- 主要回退涉及接口/继承覆盖、重载、成员绑定、assembly和版本证据。10个投影阻断文件涉及36个end_if/end_loop合成节点：同文本对应不同声明，不能按最近行号猜映射。没有改原节点或删除原CFG边。
- 新检查器修正通用反向替换误把analysis_path中的v2当作匿名名的问题，只恢复明确声明字段；前两版检查记录和源码摘要保留。最终2490项v2＋223项旧回归＝2713通过，0失败/错误/跳过。首次测试临时父目录遗漏产生的setup errors也保留。
- acceptance_decision/seal为blocked_by_binding_or_semantic_gate，不是训练计划。P2/P3、特征NPZ、模型装配、新170-fit计划均未执行；本轮正式训练及诊断分类器拟合均0。未做solc编译验证。
- 清理本轮专用测试临时树和一个被正式清单取代的开发汇总，共约205.03MiB；重要日志、正式结果、旧实验和用户数据保留。产物仍在WSL的prompt8f_v1，不另写C盘。
- 详情见PROMPT8F_REPORT.md、PROGRESS.md和training_changes §68；三份旧文仅追加。先讨论同文件接口/覆盖绑定与合成节点来源的可靠解决办法，不自动扩展或重训。本轮本地提交，不自动push。
- **最终实验按用户安排在显存充足服务器整批运行；本机RTX3050 4GiB仅为开发限制。** 服务器尚未部署/实测，本轮停止是正确性门槛，与显存不足无关。


### 2026-10-29 Prompt 8F GitHub 代码与结果归档（修改 AI：Codex）

按用户“推送github”要求，在9ab9080a代码/报告提交之后追加归档322个Prompt8F JSON、日志和实现快照（18097340字节，约17.26MiB），含全量命名/投影/依赖核验、开发期失败及更正、测试、清理、最终停止决定和本地提交收据。清单与说明见docs/github_archive_prompt8f_2026-10-29.{json,md}。原结果/seal逐字节保持，其他阶段未跟踪数据不纳入；没有新权重或NPZ。历史pushed=false表示当时未推送，不改历史收据。

UTF-8/JSON、常见凭据模式、来源/最终实现SHA及旧8E文件核验通过；暂存范围与blob须逐项对照清单。实施阶段2713测试通过，本次不重跑。状态仍blocked_by_binding_or_semantic_gate（87通过、159绑定回退、10投影阻断），没有启动170-fit或解除门槛。三文档仅追加，正常推送origin/dfg-v2，最后核对本地/实时远端SHA一致。最终显存充足服务器实验安排不变。


## 2026-10-29/30：DFG v2 Prompt 8G准备完成，170项计划待授权（修改 AI：Codex）

- 按更新§4.1/8G新增六个benchmark_v2匿名化/语义/探针/特征/计划模块、六组83项测试、报告与README。用户明确指定由8F声明绑定改为文件内AST identifier拼写双射；不是补齐Solidity绑定器。旧DDG/HGT/tokenizer/训练、图/标签/fold/结果/8F代码与seal不改。
- 全256源码身份完成17159个文件内拼写映射、66213处identifier替换，0回退；384任务×文件的归档/原文/改名L1/L2/L3事实、证据、投影全部一致；此前36个合成节点歧义全部消除，未按最近行号猜来源。
- P2四项门槛通过；P3 AUC=0.52610144≤0.60，角色子集也完整记录，单类别角色不捏造AUC。关键词预测逐节点不变，SolidiFI AC原标签关键词BF1仍95.6238%，因此AC节点继续只作描述，不声称已消除全部捷径。P3为5次CPU逻辑回归诊断，正式HGT训练0。
- 51490行原token逐位复现，48527行匿名token改变；新旧共8个NPZ，env_source不变。最终model_proof_attempt2含20项剖面检查/28次CPU eval，四G0恒等logits逐位一致，全部参数不变。中断model_proof保留3任务旧收据/日志，新目录完整重验并确认旧三任务一致，不覆盖或冒称续训。
- plan/plan.json及seal、false授权模板已封存：170项=150五剖面+20节点G0P；继承8D grouped-nested分组折/标签选项/规则。标签、seed、位置尚未选择；旧CLI尚不支持新特征/标签mask/折绑定，后续须先接入验收并创建新零步初值。不是可直接启动的训练命令。历史本机估算约8.2791小时另加编排开销，非匿名特征实测。
- 最终2573v2+223旧回归=2796唯一测试通过，0失败/跳过；9/29条DGL/NetworkX弃用警告。690旧Python及4文档追加前SHA一致，322旧8F归档不变；三文档只追加。只清理本轮测试临时数据337.71MiB，重要日志/正式特征/用户文件保留。
- 39个enum_value、75个yul_identifier按预定规则不改，外部成员改名也不保证ABI；“全identifier改名”不等于全部语言名字、编译等价或完整DDG语义证明。人工512/111依赖审查仍待完成，无新HGT F1。
- 详见scripts/DFG/dfg_v2/PROMPT8G_REPORT.md、PROGRESS.md和training_changes§69；产物prompt8g_v1/，计划SHA be66792cbd43978588761393f354f1df89f1a181104bbee5d567252aae57536a。本轮本地提交，不自动push，停在标签/seed/位置授权点。
- **最终实验按用户安排在显存充足服务器整批运行；当前RTX3050 4GiB仅为本机开发限制。** 服务器尚未实际配置/验收，不混合本机与服务器结果；当前等待执行授权，与显存不足无关。


### 2026-10-30 Prompt 8G GitHub代码与结果归档（修改 AI：Codex）

按用户“推送github”请求，在68e6ce12实现提交之后，追加归档349份Prompt8G文本产物，118831490字节（约113.33MiB），含全部命名/语义/探针/特征清单、完成与中断验收、170项false授权计划、测试/清理/独立核验记录；原文件与seal字节不变。8个NPZ（约2.84MiB）沿用之前方式保留本地，路径/SHA在docs/github_archive_prompt8g_2026-10-30.json，同名.md说明范围。

归档前重新核验全部来源、计划及语义门槛、代码SHA、322份旧8F归档、UTF-8/JSON/常见凭据模式；暂存blob与清单逐项比对。本次不重跑2796测试或模型，正式HGT fit仍0，170计划尚未授权，不能将归档理解为开始训练。历史pushed=false收据保留其原始时间含义。

WSL直连DNS失败，使用Windows Git＋现有Windows代理＋WSL gh凭据助手正常连接，远端62b73866为本地祖先；未改持久配置、未受分支保护拒绝，不force push，目标仅origin/dfg-v2。推送完成以实时远端SHA与本地HEAD一致核验。最终显存充足服务器实验安排不变。


## 2026-10-30：Prompt 8H 执行器与开训验收（修改 AI：Codex；运行中记录）

- 从 dfg-v2@39801a87 开始；读取更新的共享上下文和8H。用户在文档明确授权：L-audit、seed=[1]、本机local_dev_v1、170项。新批次为 scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1，旧8G准备计划、旧图/标签/特征与seal不改。
- 新增benchmark_v2执行/监督/绑定/输入保护/归档验收/统计模块；原训练器、HGT和tokenizer未修改。节点主监督用C1且C2_include=false不进入loss、best选择和主指标；原标签辅助分数覆盖全部原HCG节点。屏蔽只作用于直接监督，保留完整图消息传播。
- 用户批准的唯一方案调整：旧8B.0的全目录运行清单不能接受新Python文件，因此采用只读归档核验，逐一校验历史绑定源码SHA、输入、计划/修订和收据；新代码单独绑定，旧训练入口及旧seal不放宽。已核验150个历史结果。
- 真实重入节点旧输入CPU两路径各2轮逐位一致；完整GPU历史复验best epoch和全部分类一致。真实C1/C2掩码梯度检查、G0P一轮CPU冒烟及按层分母证明通过；29项定向测试通过。首次CPU检查因缺少import失败（新分支零步），修复后在新目录重验；测试临时父目录漏建已修正，均无正式训练成绩冒用。
- 正在运行全套回归并准备170份新零步初值。随后先运行重入合约fold0 G0、重入节点fold0 G3R，作为正式结果复用，再按冻结顺序完成全矩阵；每项独立进程，失败停止，运行期间不汇总F1。此条不代表170项已完成，后续追加最终数量和结果。
- **最终实验按用户安排在显存充足服务器运行；本机RTX3050 4GiB只是当前开发资源限制。** 本轮170项明确授权在本机执行，服务器尚未部署/实测；不将两地成绩混合。本轮产物留WSL，不写C盘；只清理本轮可确认的测试临时数据，正式收据/权重/必要日志保留。


### 2026-10-30 Prompt 8H CPU准备优化补充（修改 AI：Codex）

用户新增批准：先证明参数逐位一致，再复用从未训练的CPU剖面结构。新增benchmark_v2/initial_preparation.py，仅缓存G1R/G2R/G3R/G3结构；每折G0仍按原constructor seed新建，所有增强参数通过原initialize_family完整重写，G0P保持逐折新建。正式worker仍独立进程、各自封存零步初值、恢复fit seed。以第一轮已保存的逐折新建初值作只读参照；比较证据保存acceptance/structure_reuse.json，通过后才能封存第三次准备。旧两次未封存准备与停止原因保留，均不是正式fit失败或epoch续训。

另修正新执行器锁路径为旧入口共用的.training.lock，回归验证能阻止跨协议同时训练。新增测试目前41通过，含原30项与11项结构复用测试；全套先前2602 v2+223旧回归已通过。复用测试首次错误使用不同原节点集合的独立fixture，按原已有同一HCG增强fixture修正，断言未放宽。正式170fit仍未开始，后续追加状态；最终服务器安排不变。


Prompt 8H CPU准备补充验收（Codex）：真实3折×5剖面共15项、5562张量/74068122参数值与逐折新建初值逐位一致，acceptance/structure_reuse.json通过。已开始prepared_attempt3最终准备，正式170fit尚未开始。该优化仅CPU结构装配，不改正式训练计算。


Prompt 8H最终回归补充（Codex）：2614 v2＋223旧回归＝2837唯一测试通过，0失败/跳过；703个原Python SHA不变（起始707项含4个md）。只清理本轮两个pytest临时树共444.72MiB，保留正式产物与必要证据。此时仍处最终初值准备，正式训练数量另行追加。


Prompt 8H计划已封存并启动正式试点（Codex）：170份初值/30折全部完成；新plan SHA cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c。六项开训验收通过。正在执行重入合约fold0 G0，随后重入节点fold0 G3R；通过后按计划串行完成170，任一失败停止并保留。源码/超参/数据已冻结，运行中不改代码或提交Git。正式完成数与结果另行追加。


### 2026-10-30 Prompt 8H试点后缓存阻断（修改 AI：Codex）

首个重入合约fold0 G0完成19轮，best第12轮、last第19轮；checkpoint/预测重载及重新执行完整verify_one均通过。正式完成1/170，第二个试点及169项未启动。控制器缓存失败并停止：旧cache读了采样仍运行时的result.json资源SHA，新执行器final_result.json与完整采样日志SHA一致；这是新增接口缺陷，非DDG/模型或OOM。最小free400MiB、allocated峰1230.84MiB、reserved1410MiB。

已保留现场和cache_failure_diagnosis.json，未修改封存代码/旧seal，未自动重训。已请求批准仅做8H final_result缓存适配并新增运行版本修订，补回归后复用首个fit继续169。当前等待确认，不能称完整8H完成；PROMPT8H_REPORT已明确状态与测试缺口。最终显存充足服务器安排保持，本次停止与本机显存不足无关。


### 2026-10-30 Prompt 8H缓存修复获批（修改 AI：Codex）

用户批准仅修复缓存接入并继续剩余169次。新增8H专用acceptance_cache/runtime_amendment，读取final_result而不更改中间result或原缓存，严格保留采样原文SHA/缓存库存校验。execution仅调整缓存导入与修订元数据，数值训练不改；旧plan/seal和首个成功fit保留，独立修订封存后复用首个结果。真实35依赖SHA与目录不变证明已通过；96定向/相关测试、223旧回归通过，完整v2回归进行中。批准与实施证据在cache_fix_v1，详细见training_changes§70.11。正式恢复尚待这些检查完成，最终服务器安排不变。


### 2026-10-30 Prompt 8H 缓存修复验收通过、获批恢复（修改 AI：Codex）

用户已明确批准“修复缓存接入并继续剩余169次”。定向/相关96通过（包含在全量内），v2全量2632通过、原项目223通过，共2855项唯一测试，0失败/跳过。警告分别为4/9/29条既有依赖/弃用警告，完整日志与SHA保存在cache_fix_v1/equivalence_proof.json。真实首个fit完整verify_one、final_result依赖缓存创建及缓存命中全部通过，new_fits=0；没有重训或修改该结果。

独立修订runtime_cache_fix_v1.json SHA：7a1e4ed3a280a40b881332ba0abbd01a5c9e5e3813c1c89c2b6660f4b37c0b22。原plan SHA仍为cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c，原seal、缓存及停止现场保留。修订仅允许execution.py五处接入/审计调整和两个新模块；数值循环及原模型/数据/初值未变。旧成功收据仅限清单中首个结果可没有新修订字段，后续fit必须绑定修订。

接下来串行执行pilots，再all，最后reporting。首个重入合约fold0 G0复用；第二试点重入节点fold0 G3R通过后进入剩余矩阵。总目标170，恢复时已完成1，不将恢复称为完成169。新控制器日志/状态使用resume_v1名称，旧停止记录不覆盖；失败停止且不自动重试。完整验收前只记录进度，不汇总F1。运行期间冻结Python文件，不自动push。

最终实验按用户安排在显存充足的服务器执行，本批仍按明确授权在本机local_dev_v1运行，不混用两个环境结果。


Prompt 8H正式恢复进度（Codex，2026-10-30）：独立修订和代码提交00c731e6生效；原首个成功fit完整复用，第二试点重入节点fold0 G3R通过，acceptance/pilots.json已封存。控制器已进入全部170项串行矩阵，目前2项完成；这是启动进度记录，不是最终结果。旧orchestration_status保留失败历史，新状态为orchestration_resume_v1_status.json。另清理本批cache_fix_v1/_test_tmp可重建临时树211615457字节（约201.81MiB），未跟随600个符号链接，不删除正式产物；cleanup_test_tmp.json留证。运行期无计算源码修改，尚未push。


### 2026-10-30 Prompt 8H 外部中断后的显式恢复准备（修改 AI：Codex）

用户在获知训练中断后明确要求“继续训练”。已完成71/170（重入合约25、重入节点46）全部重新完整verify_one通过；第72项重入节点fold7/G3的attempt_001停在第32轮，无成功receipt。Windows有约80分钟睡眠记录，末次采样仍有984MiB空闲；未找到OOM/Python异常/明确退出码，终止原因尚不确定，不将睡眠或显存认定为已证实根因。

现有执行器硬编码attempt_001并拒绝任何未完成尝试。为落实本次明确恢复指令，新增retry.py，最小调整execution的尝试选择、reporting的唯一成功收据定位、acceptance_cache依赖和runtime_amendment的修订链。原训练数值try主体、construct/binding_parts/prepared的AST保持一致；原trainer/DDG/HGT/tokenizer/特征/标签/折和初值不改。旧attempt_001及全部路径不迁移、不覆盖；仅指定失败任务可从封存零步初值重跑为attempt_002。已有71个成功结果复用，剩余99个正式结果待生成；不是从第32轮续训，也不是新seed。

resume_v2保留用户授权、71成功收据、全部中断文件SHA、4份修改前源码与精确编辑清单。将建立独立runtime_resume_v2.json与seal，引用原plan和旧cache修订，不重签旧文件。新尝试一旦再失败仍立即停止，无自动第三次尝试。80项定向测试通过，全套回归进行中；本条尚不是恢复训练已启动声明。最终显存充足服务器安排保持，本轮仍为已授权的本机批次。


Prompt 8H显式恢复验收完成（Codex，2026-10-30）：80项定向测试已含于2653项v2全量，原回归223项，总2876唯一通过，0失败/跳过；警告分别4/9/29条既有依赖警告。原71个成功结果完整核验通过；重试初值SHA和tensor digest匹配、optimizer_steps=0、原fit_seed=1010007，真实旧结果的新修订缓存创建/命中通过。runtime_resume_v2.json独立封存，SHA f18dd07d04d4cc00e5a232818a65febe6ea4d413e4e8e81d044504ae2e1d96b4；旧plan/cache修订及其seal未改。新增21项测试确保只有被授权的002可重跑，训练数值try主体和构造/监督绑定函数AST不变。即将启动独立会话控制器，先复用71，再重跑第72项与后续任务；不是已完成99次的声明。实际进度见orchestration_resume_v2_status.json和full_matrix_resume_v2.log。


Prompt 8H恢复控制器补记（Codex，2026-10-30）：本地提交02db061c后，首次恢复控制器在只读验收到16/170时退出；新fit尚未启动，attempt_002.start不存在。原因是我同时清理已结束pytest的临时树，旧_code_refs会先rglob遍历artifacts再过滤，遇到已删除目录触发FileNotFoundError。这是操作并发冲突，不是训练数值/缓存错误；已保留full_matrix_resume_v2.log及resume_v2/controller_scan_race.json，71成功receipt和全部中断文件SHA重新核对未变，运行版本核验通过。

清理仅涉及resume_v2/_test_tmp共211184809字节（约201.40MiB），599符号链接仅删除链接、未跟随目标，正式证据和用户文件均保留。清理已结束，后续运行期间不再删除任何目录。原runtime_resume_v2修订、计划和计算源码完全不变；根据本次“继续训练”授权重新执行只读验收并继续尚未消耗的一次attempt_002，不自动重试任何新失败fit。独立后台进程新日志/状态为orchestration_resume_v3_status.json、full_matrix_resume_v3.log，原v2停止现场保留。此处v3仅表示控制器启动记录，训练计算版本仍为runtime_resume_v2。


Prompt 8H已实际恢复训练（Codex，2026-10-30）：orchestration_resume_v3控制器完成71份历史结果复用验收后，已启动第72项reentrancy_node/fold7/seed1/G3，worker PID 1333914，输出attempt_002；新start绑定runtime_resume_v2，仍使用原fit_seed=1010007。原attempt_001及其32轮历史、best.pt和日志保留原路径。后台supervisor PID 1333862采用独立会话；后续99项按原矩阵顺序串行、每项独立进程，失败停止。新计算接入已提交本地02db061c，未push；训练期间不修改代码、不再清理目录。此条只确认恢复，不代表170项完成，最终统计仍须全部验收后生成。


### 2026-10-31 Prompt 8H 全部完成（修改 AI：Codex）

Prompt 8H本批已完成170/170并生成完整报告，重入/访问控制合约各25项、节点各60项；全部成功收据与16份汇总文件SHA复核通过，当前没有训练进程。71项历史成功结果复用，99项后续完成；获准的fold7/G3 attempt_002成功，原中断尝试保留。训练计算及原封存计划未变。

L-audit主口径、best等权折均值BF1：G0→G3R，重入合约93.6807→95.0159、访问控制合约91.0199→93.0075、重入节点98.0885→99.1246、访问控制节点97.7105→98.3536。节点分别10/10折提升、9升1平。预注册主终点重入节点+1.0361个百分点，Holm p=0.0078125；仅单seed，折统计有相关性。inner验证选出的G*为G3，不用outer结果改选型。访问控制关键词pooled BF1仍99.5114，高于G3R的98.3736；nonSolidiFI仍18/20正例漏报，不能宣称数据捷径或真实样本问题已解决。

这是匿名特征、分组nested CV、L-audit诊断视图结果，非论文同协议数字、非独立外部测试；节点仍按HCG节点计分。best/last、原标签辅助与pooled分别保存。报告：scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/reports/REPORT.md；详录见training_changes§70.14。完成核验记录final_review_2026-10-31.json。未启动额外训练或push。

最终实验仍计划使用显存充足的服务器；当前批次是在本机RTX3050 4GiB上运行，显存限制属于本地开发条件。恢复前2876项唯一测试通过，完成后仅文档追加和SHA核验，未重跑整套训练。


### 2026-10-31 Prompt 8H GitHub archive (Codex)

User authorized pushing the completed work. Archive all 4959 text result
and evidence files, including 170 successful fits, together with the three
implementation/fix commits. Two oversized reports have verified lossless
gzip copies; 542 .pt files and one runtime lock remain local. Original
artifacts and seals are unchanged. Scope, SHA inventory and binary
limitations: docs/github_archive_prompt8h_2026-10-31.md and adjacent JSON.
Use existing Windows Git/proxy plus WSL credentials for a normal push to
origin/dfg-v2, then verify remote HEAD. No extra training, deletion or model
changes. Final sufficient-VRAM server plans remain; this batch is local.


### 2026-11-01 NodeSem NS-P0完成（修改 AI：Codex）

在node-sem分支完成只读侦察，已读更新后的设计介绍和5.1共享上下文。新增scripts/node_sem/RECON.md、recon.json及5份recon脚本，追加PROGRESS与训练变化§71；原DFG/HGT/tokenizer和所有冻结输入/结果未修改。

60份G0/G3R收据、2137个不同文件SHA通过；600维token载体、17个适配Linear替换后的注册/binding、G0零层节点和合约前向反向均通过。四任务原节点匿名文本全覆盖。已有回归2653+223=2876通过，0失败/跳过；按用户批准用探针断言完成NS-P0自检，专用测试目录留NS-P1。

下一阶段先澄清：结构性label只作身份的边界、M2标量变量名来自已封存L1 sidecar、普通条件支配不能等同守卫通过。仅提出建议，未自行替换方案。8H原plan/seal保留，实际运行版本按此前获批runtime_resume_v2核对，execution.load通过。自动审批拒绝torch.load后改用SHA/静态ZIP头核验，未重载历史模型或独立重算tensor digest。

最终实验按用户安排使用显存充足的服务器；当前RTX3050 4GiB限制只是本机开发条件。本轮没有新的真实训练、下载或安装；停止于NS-P0，本地提交但不自动push。详见RECON与training_changes§71。


### 2026-11-01 NodeSem NS-P1 完成（修改 AI：Codex）

在node-sem、27ea6617输入上完成r4的NS-P1。新增逻辑均在scripts/node_sem：FeatureSpec、S0/S1配置、严格载体、模型共享EmbeddingBag、适配器、初值、SHA限制加载、独立执行器及CPU等价验收。原DFG/HGT/tokenizer、图/特征/标签/划分、8H计划和结果均未改。S0保留原512维Linear；S1仅一张V=32100、64维共享表，逐类型Linear，不提前实现M1/M2、LLM或多模态融合。

用户批准SHA边界内torch.load后，60/60历史零步初值独立张量摘要通过；60/60历史S0收据完整只读验收通过。真实四任务16组载体通过。两个指定任务（重入节点fold0/G3R、访问控制合约fold0/G0）各旧/新入口2轮，共4次CPU检查：初值、输入、每轮损失、最终/best/last参数、Adam、scheduler数值和预测一致；不是新增正式成绩。

批准的验收调整均有记录：扰动测试仅在临时manifest重绑图指纹，生产校验保持；scheduler的绑定方法核验同类同实现，其余零容差。首组比较曾因Python方法对象身份停止；旧seal/failure/重入产物保留，独立acceptance_revision1复核后只补访问控制，没有重训重入。另修复两个父目录创建接入问题并补回归。详细选择、证据与命令见training_changes§72及scripts/node_sem/NS_P1_REPORT.md。

最终184 NodeSem＋2653 DFG v2＋223原回归＝3060项唯一通过，0失败/跳过。原/新CPU构造秒：重入15.969/30.813、访问控制15.040/31.461。机器证据见artifacts/ns_p1_equivalence/equivalence.json；现行验收计划在acceptance_revision1/batch，旧batch仅归档。二进制载体/短检查权重保留本地，源码与文本验收记录随本轮本地提交；未自动push。

最终实验按用户安排在显存充足服务器执行；目前RTX3050 4GiB仅是本机开发限制，服务器尚未部署实测。尚无S1正式效果或GPU显存结论。停止在NS-P1，不自动推进NS-P2。


### 2026-11-01 NodeSem NS-P1b完成（修改 AI：Codex）

按r5修正两点：显式8模块训练runtime，execute严格核当前代码、verify核历史启动/收据/产物；新计划v2，旧v1只读保留，S0仍核8H有效运行版本。S1改为N(0,1)共享EmbeddingBag＋仅作用非空行的共享LayerNorm(64)，仅增加128参数；S0原路径不变。代码与新产物全部在scripts/node_sem，旧DFG/作者代码/图/标签/折/8H及NS-P1产物未改。

3074项测试通过。重入节点fold0/G3R的r5 h0逐类型std 0.433–0.540，通过尺度门槛；S0旧/新各两轮CPU严格等价，S1单轮CPU的37个输入参数张量梯度有限且非零、checkpoint重载通过。合计3次CPU fit/5轮，非正式结果。60个旧S0结果只读核验通过，原118个产物SHA未改。

用户批准保留冻结装配中的标签完整性读取，诊断统计与门槛不使用标签/评分，详见diagnostic_scope_approval.json。r4输入小但第一层归一化后std也接近1，本轮不据此断言其无法学习或宣称S1提升。完整实施/选择见training_changes§73、PROGRESS及NS_P1B_REPORT.md。新空行单测的矩阵形状舍入问题已修，未放宽逐位断言。

最终实验按用户安排使用显存充足服务器，本机RTX3050 4GiB仅为当前开发限制，未部署实测服务器。本轮仅本地NS-P1b提交，不自动push或推进NS-P2；权重和NPZ留本地WSL，代码与文本证据提交。


### 2026-11-01 NodeSem NS-P2 完成（2026-11-02 NS-P2b 校正，修改 AI：Codex）

本节原中文损坏，已归档原始字节后替换；该节前后内容保持不变。实现 AST 节点文本、独立 CodeT5 离线编码、F3 全集 manifest 对 F0/F3 的载体超集对齐与 S2 配置。代码、测试、资产清单与说明均在 scripts/node_sem；原 DFG/HGT、标签、折和 8H 产物未改。

用户已批准创建独立 nodesem，实际 Python 3.10.21/torch 2.6.0+cu118/transformers 4.46.3，mando 不变。安装时涉及的 user-site 三包已按原版本恢复，后续 python -s/PYTHONNOUSERSITE=1；官方资产、revision 与 SHA 清单和副作用记录完整保留。

四任务×原名/匿名共 8 组，F3 行数为 12223/7892/18610/13693；共 104836 行向量，0 截取回退。两遍独立编码逐位一致，max error=0，编码墙钟合计 218.936 秒，peak allocated 最大 419.496 MiB。24 项生产者检查、8 模态加载/16 行对齐通过；原验收 3110 测试通过。逐任务截取分布、去重率、截断、显存、耗时与命令见 NS_P2_REPORT.md 及 training_changes 第 74 节。

本阶段不训练 HGT，S2 concat 在 NS-P4 实现；未完成 M2、LLM 或蒸馏。最终实验拟在显存充足服务器进行，本机 RTX3050 4 GiB 仅为开发限制，未部署实测服务器。


### 2026-11-02 NodeSem NS-P2 编码问题核验与更正（修改 AI：Codex）

前一条 NS-P2 记录和独立报告的中文已写成 ASCII 问号，f049d18e 推送的版本同样受影响；不是仅终端显示问题。已复现 PowerShell ASCII 管道替换，原报告为 2,058 个问号、0 中文字符。此前字节一致性检查未检查可读性，属于 Codex 文档验收遗漏。本条保留旧文，补充可读记录；独立 NS_P2_REPORT.md 根据源码/JSON/CSV 重写，原报告保留在 Git 历史中。

NS-P2 实际完成 8 组文本/CodeT5 256 维向量，104,836 行、0 截取回退、两次编码逐位一致；原验收 3110 测试通过。独立 nodesem 安装获用户批准，mando 不变；安装时涉及的 3 个 user-site 包已按原版本恢复，详细选择与副作用记录见 training_changes 第 75 节及 environment/installation_scope.json。未运行 HGT 训练，S2 concat 尚待 NS-P4。

本次 75 个 JSON/JSONL、33 个封存引用、全部文本行及 8 个向量文件 SHA 核验通过；跨任务 19,746 组相同源码节点无文本冲突。跨文件同语句的匿名编号不同是冻结 8G 文件级规则的结果，未修改方案；这仍是特征可比较性的限制，不能推断模型收益。审计见 scripts/node_sem/artifacts/ns_p2_review_20261102/；本轮只改文档与新增审计记录，未改代码或封存产物，未自动推送。

最终实验按用户计划在显存充足服务器执行；本机 RTX 3050 4 GiB 仅为当前开发限制，服务器尚未部署实测。


### 2026-11-02 NodeSem NS-P2b 完成（修改 AI：Codex）

四处损坏文档已归档原字节并原位重写；用户批准保留三份历史文档损坏节前后的全部字节。新增 doc_check（不进入训练 runtime），对 UTF-8、连续问号、替换字符及显式 --expect-cjk 做校验，21 项定向测试通过。保护写入采用纯 ASCII 转义载荷＋Python UTF-8，不再将中文直接经 Windows stdin 传输。

CPU 编号诊断：四任务同语句匿名变体余弦均值依次 0.903835/0.922279/0.902175/0.912641，同类型不同原文随机对照 0.601283/0.624942/0.615706/0.637461；原名同语句向量逐位相同、余弦为 1。编号有可量化影响，但不足以推断 F1 或改变冻结 8G 决定。

残留词统计：四任务的非 vN、非保留代码名称均为 0，没有 re_ent/txorigin 标记；data/number/min/max/sig/interfaceId 实际是 identifier 且位于保留表，并非模板所说的“不是 identifier”，已在报告更正。字符串词汇单列。

3113 passed; 0 failed; 0 skipped; 42 warnings. 8 个旧模态与 8H 只读核验通过，原代码/特征/计划保持不变；本地提交、不自动推送、不推进 NS-P3。详细记录见 training_changes 第 76 节、NS_P2B_REPORT.md 和 artifacts/ns_p2b/。最终实验拟在显存充足服务器开展；本机 RTX3050 4 GiB 仅为当前开发限制。


提交前补充：通用 `git diff --cached --check` 对原始 `preexisting_document_edits.patch` 的空白上下文行报尾空格。这是原始 diff 语法的一部分；为保留归档字节，仅该历史归档免于尾空格格式检查，其 SHA 与暂存字节仍严格核验。其余新增代码、可读文档和 JSON 的暂存格式检查通过。原失败与限定复核记录保存于 artifacts/ns_p2b/commit_validation.json；未改算法或实验产物。


### 2026-11-02 NodeSem NS-P3a 完成（修改 AI：Codex）

完成原名 StatementFacts：AST声明/作用域、通用行为、词法守卫、一层运算检查、冻结L1/L2/L3精确证据、语义CFG顺序和声明/函数/合约汇总。新代码和测试仅在scripts/node_sem；原DFG/HGT/tokenizer、图、标签、折、8H计划/结果不变。用户明确后续用original，旧匿名结果仅留历史；后续需原名S0配对基线。详情及批准选择见training_changes§77、EXPERIMENT_POLICY.md。

最终事实路径为scripts/node_sem/artifacts/facts_v1/accepted_attempt2/，由CURRENT.json指向；根original/首次产物已被替代但保留。四任务52418行与原名text_v1身份/顺序/SHA一致；另外五类50源码、2098函数冒烟0异常。全套3372测试通过，42条既有警告；22813冻结文件与8H生效runtime核验通过。报告：NS_P3A_REPORT.md。

修复了共享继承授权与完整性、未知modifier、库调用分类、缺失状态写和别名导致的顺序误判。未知仍明确保留，不能声称完整Solidity分析；未执行编译验证、向量编码或训练，无F1结论，不推进NS-P3b。最终实验按用户安排在显存充足服务器执行，本机RTX3050 4GiB仅是开发限制；服务器尚未部署实测。本轮CPU、本地提交、不自动推送。

### 2026-11-02 NodeSem NS-P3a2 完成（修改 AI：Codex）

修复 L2 非状态诊断导致整函数未知、未投影节点导致整组汇总未知的问题；加入逐字段 unknown_fields、全 AST 汇总和析取发送者守卫。冻结 DFG/HGT/tokenizer、原图/标签/折/8H保持不变，后续仍用original。三项用户批准调整详见 training_changes§78、NS_P3A2_REPORT.md。

accepted_attempt3 四任务52418行验收通过，非允许差异0；state unknown分别降至78/10067、32/6635、75/7858、29/4664（重入合约/节点、访问控制合约/节点）。CURRENT已切换，旧attempt2的36文件SHA保持原样。3463测试通过，另五类50文件冒烟0异常；22813冻结文件、8H运行版本与所有输入身份通过核验。

NS-P3b需按unknown_fields逐字段编码；未知别名、声明歧义、缺失投影、assembly仍保守保留。没有训练/GPU/编译或新F1，不自动推进下一阶段或推送。最终实验将在用户安排的显存充足服务器执行；当前RTX3050 4GiB限制仅来自本机开发环境，服务器尚未部署实测。

### 2026-11-02 NodeSem NS-P3a3 完成（修改 AI：Codex）

修复正极性合取漏识别发送者守卫、throw 被误计未知状态读取、K/L/M 已知证据被未知贡献覆盖，以及 K 未知作用域过宽；补齐缺少 entry 的支配树返回值兼容。用户批准保留原有非发送者有效相等组合，并将数组 base 跨布尔运算纳入误解析判据；原判据差异和源码证据均保留。

accepted_attempt4 四任务52,418行验收通过，1,400个任务内行实例有授权范围内变化，非允许差异0。state unknown变为68/22/43/21，K unknown变为105/85/33/15（重入合约/节点、访问控制合约/节点，分母同前）；buggy_2/3 changeOwner 的未保护写入函数数2→1，未改标签。CURRENT已切换，旧attempt3的23文件SHA不变。

650+2653+223=3526测试通过，0失败/跳过，42条既有警告；52 Oracle、五类50文件冒烟通过，正确分组条件一致性差异0。22,813冻结文件及8H运行版本只读验收通过。详细分母、每项影响、选择和命令见NS_P3A3_REPORT.md与training_changes§79。

后续仍使用original，NS-P3b需消费逐字段unknown_fields，原匿名8H成绩不是原名实验的配对基线。无训练/GPU/编码/编译，不自动推进下一阶段或推送。最终实验按用户安排使用显存充足服务器，RTX3050 4GiB只是本机开发限制；本轮未部署服务器。


### 2026-11-02 NodeSem NS-P3b 完成（修改 AI：Codex）

原名accepted_attempt4事实生成原名/局部masked CTX各52,418行，8套256维编码；STATIC四套243维。用户批准独立encode_ctx保留旧CODE源码SHA、只读AST签名/标识符辅助对齐、保留标签的最终限长兜底。中断后获准保留现场、复用首份成功并在新attempt完成余7项，未换模型/参数。详情见training_changes§80、decisions.json。

8套两遍编码逐位一致、max error=0；全量masked标识符残留0。S3/S4=514/758维，G0/G3R两种CTX共32次真实装配通过；3609测试通过，42条既有警告。旧CODE、8H及22,813冻结文件核验通过。报告NS_P3B_REPORT，产物CURRENT连接明确的复用/新编码索引。

仍以original为主，保留匿名接口供以后比较，masked仅局部CTX对照。checked_call摘要未在本轮字段表中、尚未消费；没有HGT训练/F1/NS-P4。最终实验按用户安排使用显存充足服务器，4GiB只是本机开发限制；本轮未部署服务器。本地提交、不自动推送。


### 2026-11-02 NodeSem NS-P3b2完成（修改 AI：Codex）

按r13完成STATIC检查运算两列与B/C/D三值修正，243→245维；CTX函数入口及参数来源unknown→entry。原名与局部masked各52418行重编码，8份均两遍逐位一致；旧facts/图/标签/DFG/HGT/tokenizer/8H不改。4任务helper=214/103/271/105，所有非授权列/文本差异为0。

3628测试通过，42条既有警告；32组合真实载体验收，S3/S4=514/760，旧CODE与8H有效runtime、22813冻结文件核验通过。新CURRENT指向ns_p3/attempt_b2，旧产物保留，详细选择、命令和失败夹具记录见training_changes§81及NS_P3B2_REPORT。重入FROM剩余468未知中439为L1回退、29为循环更新无相对距离，未伪造entry。

仍以original为主，masked仅CTX名字对照；本轮无HGT训练/新F1，不推进NS-P4，仅本地提交、不自动推送。最终实验将在用户安排的显存充足服务器执行，RTX3050 4GiB仅当前本机限制，服务器未实测。


### 2026-11-03 NodeSem NS-P4 融合与单轮验收（修改 AI：Codex）

完成原名融合配置S2/S3/S4/S4g/S4-noG、局部masked CTX对照S3m/S4m，以及原名S0o/S1o登记。concat/gated、缺失掩码、局部RNG模态dropout与layers=0已接入；旧S0/S1参数和前向路径保留。STATIC沿用NS-P3b2的245维，S3/S4载体为514/760维。

用户批准浮点数学等价与同实现逐位确定性分开验收，并授权CPU通过后的两次GPU单轮探针。四任务G0/G3R共8次原token逐位核验通过；重入节点S0o全部初值与8H S0逐位相同。7个真实重入节点fold0配置的CPU单轮检查均通过，loss有限、各模态有非零投影梯度、共同初值和best/last重载预测一致。正式拟合0次。

本轮GPU验收未通过：S1o已完成1轮训练/inner_val计算并保存best，但在随后资源检查处因最低空闲88MiB停止；last、最终评分及重载一致性验收尚未完成。PyTorch峰值allocated=1852.972MiB、reserved=2074MiB，启动前空闲3456MiB；未发生已记录的OOM。S4按规则未启动，未重试。完整现场和111次采样保留，gpu_stop_audit.json只证明停止规则正确，不代表GPU模型验收通过。

因此当前结论是“代码和CPU验收完成，GPU资源验收受阻”，不能称NS-P4全部验收通过；后续在合适资源环境中经明确安排补验，本轮不解除阈值或自动重跑。


GPU resource probes accepted 0/2. S1o: min_free=88.0 MiB; stopped: MemoryGateError('Whole-card free memory below 100 MiB: 88.0 MiB'); S4: min_free=not run MiB;

最终784+2653+223=3660测试通过，0失败/跳过，42条既有警告。夹具list+tuple错误与prepare缺少目录的失败记录保留；准备错误发生于fit之前，修复后新建attempt2。详细文件、批准选择、耗时/内存/梯度/收据和命令见NS_P4_REPORT及training_changes第82节。

原DFG/HGT/tokenizer、图、标签、划分及既有特征不改。本轮为实现验收，不据一轮结果判断提升。S4-noG仅无HGT消息传递，CTX/STATIC仍含语义信息；S3m/S4m只对CTX局部masked，CODE仍原名。正式原名计划和基线接入留给NS-P5，旧匿名8H成绩不能充当原名配对基线，不自动推进下一阶段。

最终实验将在用户安排的显存充足服务器执行；RTX3050 4GiB仅是当前本机开发限制，服务器本轮未部署或实测。产物在WSL工作树，不额外复制到C盘。三份记录仅追加，UTF-8/CJK和旧前缀SHA核验；本地提交，不自动推送。


## 2026-11-03 NS-P4b dropout修正及GPU验收（修改 AI：Codex）

按PROMPTS r15执行，输入48d83d1b。dropout种子加入ntype，保留同类型可复现/eval计数/全局RNG不变。原attempt2全部274文件保持SHA不变；新入口复用冻结fit和零步初值，不改DFG/HGT/tokenizer/原图/标签/特征/划分。旧100MiB停止门槛仅在新计划取消，改为local_dev提醒；启动仍≥3000MiB，reserved超过对应8H的1.25倍只提示，错误仍停止。

用户批准logits张量尺度相对差公式并另报逐元素差；首次S3因阶段日志create-only接入失败，训练前0步。修复JSONL追加并经明确批准在attempt3/resume2恢复，原计划/失败/初值不覆盖。6项CPU和6项节点GPU单轮全部验收通过，共同初值、模态梯度、best/last和两评分分区重载一致；S4/S4g在GPU临时关闭TF32的eval中通过两项1e-4门槛，last_gates在CPU且有效行归一化。

Contract GPU passed: 2; OOM: 0. Tests: 805+2653+223=3681 passed; 0 failed/skipped; 42 existing warnings.

完整资源差值、参数量、耗时、原始记录和命令见NS_P4B_REPORT.md、attempt3/resume2及training_changes§83。历史资源CSV与原收据SHA一致，8H生效354源码及load只读通过；启动显存并不证明无其他进程，历史资源差值也不是纯特征因果比较。仅非正式1epoch功能验收，不选择模型、不推进NS-P5。

主视图仍original，局部masked仅CTX对照，旧匿名8H成绩不是原名配对基线。最终实验按用户安排在显存充足服务器运行，RTX3050 4GiB只是本机开发限制；本轮未部署/实测服务器。三文档仅追加；WSL产物不另复制到C盘。本地提交，不自动推送。


## TF32 诊断与第二次明确恢复

恢复1的S1o/S2 GPU已成功；S4在零步默认精度前向验收失败，最大绝对差0.00106704235、张量尺度相对差0.000577034082，尚未执行训练，后五项未启动。用户授权独立诊断：1次CPU和3次GPU eval，无优化器。默认GPU重复结果逐位一致；关闭TF32后绝对差8.34465027e-7、相对差4.51261152e-7，参数digest不变，原TF32设置已恢复。这支持本例差异主要来自精度设置，不能据此宣称所有CUDA运算逐位等价。

用户先误选“停止”，随后明确更正“刚才点错了，按照你推荐的方式进行”。依据更正授权，新resume2计划保留旧失败、plan/seal及精确旧driver源码，复用6CPU和2GPU成功收据，只继续6项剩余GPU。1e-4的绝对/张量相对门槛仍保持，但验收前提改为同初值CPU与临时关闭TF32的GPU eval。默认TF32下的差异单列，不能称默认GPU也通过该门槛。训练前用finally恢复matmul/cudnn的原TF32设置（均true），完整fit后再次核验；训练计算、参数、随机种子、模型及数据保持原样，未把训练改成禁用TF32。

独立诊断入口p4b_parity_diagnostic.py未调用训练器。参数、原计划和证据保留；零步诊断与单轮fit分别计数，不作为新的seed实验。若诊断或fit出错仍停止，未自动放宽容差。


## 2026-11-03 NodeSem NS-P5：N-A原名计划完成（修改 AI：Codex）

按r16封存artifacts/batch_NA_v1：{S0o,S1o,S2,S4}×{G0,G3R}×30折=240个新fit计划；本轮训练0次、CUDA未初始化。32套载体、240份零步初值逐一CPU严格重载；32组fresh fold1证明参数逐位一致，16组原token一致。S0o全参数及其他配置共同参数取对应8H零步锚点，旧匿名分数不作原名配对基线。

用户批准本机RTX3050先导、服务器另建，以及先证明再复用未训练结构。保留分组嵌套协议、inner_val选best/outer_test最终评分、L-audit/seed1/默认TF32，同一比较族不混设备。G0+S4仍含DFG派生特征，不是无DFG对照。非SolidiFI节点正例32/20核对通过。

3722测试通过，0失败/跳过，42既有警告；8H、旧P4和三文档前缀核验通过。准备52.6分钟，正式fit名义估算8.03–8.68小时，仅假设估算；合约S4单轮最低空闲44MiB，不能保证全量稳定。

新增batch_na.py/p5_prepare.py/test_batch_na.py，旧执行器/冻结代码不变；授权模板false，NS-P5A另绑worker与授权，不改旧seal。报告NS_P5_REPORT、详细选择/命令见training_changes§84。最终实验使用用户安排的显存充足服务器，本机4GiB仅开发限制，服务器未部署实测。重产物留WSL、不额外写C盘；本地提交，不自动推送、不启动训练。


## 2026-11-03 NodeSem NS-P5A 接入与开训前检查进行中（修改 AI：Codex）

按PROMPTS r18新增原名N-A worker、封存载体直接加载、独立进程串行控制器及最终统计/注意力入口；旧plan/seal、初值、图、特征、DFG/HGT/tokenizer/训练器不改。240项是本轮目标，尚不能称训练完成。

用户批准两个正式pilot先行，再补完主比较40项；仅确认的外部SIGTERM/SIGHUP允许保留现场后同初值重跑一次，其他错误或原因不明中断停止。决策原文在decisions_P5A.json，详细实现与命令见training_changes§85。正式配置没有P4的1epoch覆盖。

3759单元回归通过，0失败/跳过，42既有警告；32组载体及6次非正式CPU拟合验收仍在进行，正式GPU训练尚未开始。Windows已接电且自动睡眠/休眠为从不，未改电源设置。后续由tmux后台执行，status/progress保留进度，不依赖对话或网络。

最终实验按用户安排在显存充足服务器开展；本机RTX3050 4GiB仅当前开发限制。本机与服务器另建批次、不合并、不择优；服务器本轮未部署实测。原名为主，匿名8H仅零步锚点和历史参考，不作配对基线；产物留WSL，不另复制C盘。


## 2026-11-04 NS-P5A 正式批次运行中（修改 AI：Codex）

开训门槛现已全部通过：32/32 封存载体与现算载体、同种子模型逐位一致，6/6 非正式 CPU 等价 fit 通过；3759 单元回归通过，0 失败/跳过，42 既有警告。此记录补充前一时间点“尚未开训”的状态，不改旧文。

正式运行已封存 execution_revision 与独立 authorization；旧 plan/seal 未改。两个正式 pilot 均验收通过：重入节点 G3R/S4/fold0 约179.5秒，22轮，最小空闲397MiB；重入合约 G3R/S4/fold0 约218.2秒，17轮，最小空闲74MiB。两者 best/last 重载预测一致，默认TF32保持开启，计入240次。74MiB按local_dev_v1记录memory_tight，不触发未经批准的降配或停止。

截至本次追加，控制器已验收40/240次，正在重入节点G3R/S1o/fold9；进度以batch_NA_v1/controller_status.json为准。前4个重入节点fit平均约162.66秒，外推整批拟合10.84小时仅为初期估计，不包括120次训练后注意力eval；不得据此保证完成时间。训练期间不汇总F1。

训练在tmux nodesem-na-v1中单GPU串行执行，与Codex会话和网络独立；Windows已接电、交流睡眠/休眠为从不，设置未被修改。失败停止且保留现场；仅已批准并确认的外部SIGTERM/SIGHUP最多重跑一次。当前没有训练失败记录。

新增独立finish_delivery.py仅在controller complete、240个正式收据、120个注意力结果及全部引用SHA通过后写NS_P5A_REPORT并追加三份最终记录、按显式小文件清单本地提交；不启动训练、不读取中途F1、不push。收尾源码和文档前缀另由delivery_revision记录；若用户随后改变文档、HEAD或暂存区，收尾拒绝自动提交，保留结果供核对。该脚本不属于正式计算路径，不改变已封存运行源码。

最终服务器实验使用用户安排的充足显存设备，另建批次并保持相同预登记；本机RTX3050 4GiB只是当前开发限制，两批不合并、不择优。原名为主，匿名8H仅历史参考和零步锚点；本轮不运行N-B、多seed或服务器实验。产物留WSL，不另复制到C盘。


## NS-P5A N-A 全量完成（修改 AI：Codex）

<!-- NS-P5A_FINAL_DELIVERY_V1 -->

240/240 原名正式 fit、120/120 G3R best 注意力 eval 已验收；两个正式 pilot 计入 240，不重复训练。32 组载体/模型逐位证明和 6 次 CPU 等价 fit 已通过；3759 单元回归通过，0 失败/跳过，42 既有警告。正式配置与计划逐字段相同，全部 checkpoint/预测重载和设备/TF32 一致性通过。

主终点重入节点 G3R 的 S4−S0o 为 +0.1474 个百分点，提升/持平/下降 8/0/2 折；Holm 校正 p=0.0742188。S*=S2 仅按 inner_val 选择；best/last、折均值/OOF、原标签与 L-audit 分开。完整表、统计边界和命令见 NS_P5A_REPORT.md 与 batch_NA_v1/reports。

最终服务器另建批次并按相同预登记复现；本机 4GiB 仅当前限制，两批不混合、不择优。本轮没有 N-B、多 seed、七类扩展或服务器运行；没有自动 push。


## 2026-11-04 NS-P5A 收尾核验补充（修改 AI：Codex）

240次正式训练和120次注意力eval全部完成，失败/外部中断/重试均为0。独立收尾脚本已经生成报告及三文档最终记录，但本地提交在git diff --cached --check处退出：冻结CSV使用标准CRLF，Git默认将行末CR提示为trailing whitespace。使用仅本次命令的git -c core.whitespace=cr-at-eol diff --cached --check复查通过；未转换CSV、未修改训练/报告统计源码、旧seal或结果字节，也未重训。保留delivery_failure_295895.json和旧日志，另写delivery_recovery.json，再完成本地提交；不自动push。

结果解读：G3R上的S4相对S0o，重入合约/访问控制合约/重入节点/访问控制节点best折均BF1分别增加1.6789/0.3284/0.1474/0.0076个百分点。主终点重入节点8升2降，Holm p=0.07421875，不能声称通过0.05的校正显著性标准。仅CODE的S2在重入节点达到99.8265%，高于S4的99.7721%；inner_val选出的参考S*也是S2，因此现有证据未证明CTX+STATIC联合增强优于CODE。

非SolidiFI节点pool单列：重入S0o→S4为TP20→25、FP11→7、FN12→7，BF1 63.49%→78.13%；访问控制为TP0→2、FP3→10、FN20→18，BF1 0%→12.5%，仍然漏掉18/20个正例。总体99%以上不能等同真实来源文件已解决。该分层是小样本诊断，并非独立重复。best预登记主结果不因last更好而替换；重入节点last的S4−S0o为-0.0326个百分点，与best的小正向不同。


## 2026-11-04 NodeSem NS-P6计划封存完成（修改 AI：Codex）

N-B准备门槛完成：S3/S4g/S4m×G3R、S4-noG×G0（0层）共120项，16套载体与120份零步初值已CPU严格重载；16组新建/复用未训练结构和16组装配快路径逐位证明通过。N-A240份正式收据及引用只读验收；旧源码、计划、结果不改。3801测试通过，0失败/跳过，42既有警告；8H354冻结源码及生效修订保持一致。

用户已同意独立N-B调度适配，复用原construct/run_core/收据核验；S3−S2整体与r19新增事后分层按历史来源区分。主视图original，S4m仅CTX masked，S4-noG仍含依赖派生特征。详细实现和选择见training_changes§86、NS_P6_REPORT及NS_P6_README。

新批次artifacts/batch_NB_v1已保存plan/seal，授权模板false；正式fit与GPU前向均0。按PROMPTS §5.9需另行授权再开训；后续门控/注意力和N-B专用汇总仍须接入，不把120fit齐备冒充报告完成。按N-A估算拟合4.93–9.25小时，仅供资源规划。

最终实验会按用户安排在显存充足服务器开展；当前RTX30504GiB仅本机开发限制，服务器尚未实测并须另建批次，不混用结果。PT/NPZ留WSL，三文档只追加，本轮本地提交、不自动push、不推进NS-P7。


## 2026-11-05 N-A 测试权重定向清理（修改 AI：Codex）

用户要求按建议删除不需要的权重。核对后仅删除 batch_NA_v1/acceptance/cpu 下6次已完成、非正式CPU短检查的12个best/last文件，共984,787,764字节（约939.17 MiB）。删除前逐文件核验SHA、路径和完成状态；N-A/N-B JSON中没有这些文件的结构化路径引用。保留cpu_proof、预测、日志、摘要和原验收记录，原计划/执行修订不变。原CPU测试权重已释放，不能直接重载这些旧短检查；正式结果不受影响。

N-A正式best240、last240、零步初值240全部保留；N-B权重及其他数据未删除。清理后N-B仍运行，检查时48/120完成，无错误；用户此前已明确授权“训练”，启动记录在batch_NB_v1/execution_decisions、authorization及launch_execution.json。此处不是完整训练或最终报告验收。清理清单及验证见scripts/node_sem/artifacts/cleanup_NA_cpu_weights_20261105/。

空间释放发生在WSL文件系统内，未关闭WSL或压缩VHD；宿主磁盘空闲不保证立即增加。最终服务器另建批次，本机4GiB只是当前开发限制；训练期间不改计算版本、不提交或推送。


## 2026-11-05 N-A/N-B对照设计独立复核（修改 AI：Codex）

本次只评估并记录方案，不改变正在运行的N-B、配置、划分、训练计算或既有结论。依据已完成N-A的reports/report.json、NS_P5A_REPORT、两批plan/spec及init.py/adapter.py；未读取N-B中途评分作选型。

判断：S0o原输入基线、S1o简单可学习token基线、S2仅CODE强基线和S4完整方案均有独立作用；当前S3能拆解CTX与STATIC的条件增量，S4g检验融合方式，S4-noG检验消息传递必要性，S4m为局部CTX名称诊断。问题主要是对照用途层级和比较解释，而非配置数量本身。全部变体同时交叉全部图/任务会提高成本，未来不必机械扩展；本批已冻结的完整折与任务继续保留。

已核实的重要边界：S2 modality_dropout=0，S3/S4=0.1，故S3−S2同时改变输入和模态正则化；不能写成纯CTX因果贡献。HGT/分类器共用初值，但新增适配器种子包含spec.digest，不保证跨配置共同适配器逐位相同，单seed微小差异须谨慎。S4-noG仍保留DFG派生CTX/STATIC，只去除消息传递；S4m只mask CTX，CODE原名保留，不能证明整个模型不依赖名称。S4−S3仅是已有CTX条件下加入STATIC的增量，不测STATIC单独或与CTX的完整交互；目前无需自动补齐所有组合。

N-A的G3R best折均BF1中，S4−S2：重入合约−0.6371、访问控制合约−0.7333、重入节点−0.0544、访问控制节点−0.0520个百分点。这些是单seed描述，尚不能认定STATIC或CTX本身有害；但不能只报S4胜S0o而忽略强基线S2。主终点S4−S0o Holm p=0.07421875，不能声称校正显著。

建议完成本批120项并关闭扩展入口，集中判断S2→S3→S4及S4g是否有稳定、可解释的收益，原标签辅助与L-audit、best/last、两来源分层继续分开。后续服务器计划先区分主结果、组件消融、诊断附表；只在需要语义归因时申请统一相关正则化和共同适配器初始化，再独立封存，不能在当前批次静默修改。最终模型选择须基于inner_val；不可看同一outer结果不断改进后仍称独立确认。未来资源优先用于少量关键方法的复现和更有区分度的评估，任何新seed/数据或方案变更均另行授权。


## 2026-11-05 NS-P6 N-B完成汇报（修改 AI：Codex）

N-B120/120正式结果验收，引用N-A240项，共360结果；新增90次只读best诊断（含30份S4g门控），本轮新增训练0。3837项回归通过，8H354冻结源码不变。详细结果、命令和限制见scripts/node_sem/NS_P6_REPORT.md及batch_NB_v1/reports/。

S3相对S2收益很小；S4相对S3四任务best均下降；门控不一致改善；重入节点S4相对零层版提高1.5981pp，10折均升。S4m节点微升、合约下降，不代表全量匿名更优。best/last、非SolidiFI子集单列，不按outer分数重新选型。保留dropout与adapter种子混杂边界，暂停扩展。

正式唯一失败为访问控制节点S4m fold8显存采样失败，经单独授权同初值重跑一次成功，旧attempt与115项前序成功保留。当前N-A480个正式best/last权重缺失、原因未查明；收据及非权重产物SHA通过，指标据封存预测复算，不能宣称当前可重载N-A。此前12个CPU测试权重清理记录不能解释此缺失。N-B240正式checkpoint核验通过。

原计划/输入/训练计算不改，新增分析单独封存。最终服务器显存充足安排保留，但另建批次、不混合本机结果；本轮不进入NS-P7或新训练，不自动push。

补充：S4g的CODE平均门控为0.357–0.495，没有普遍退化为CODE-only；多邻居首层注意力比例已按同口径汇总，N-A部分只读历史摘要。360份训练日志再次核实best严格按最低inner_val loss选择，未按外层F1选checkpoint。详细表见NS_P6_REPORT完成节第12项。


## 2026-11-05 NS-P6c 权重来源更正（修改 AI：Codex）

根据用户提供的 PROMPTS.md r20 §5.9c 中的说明，N-A 的480个正式 best.pt/last.pt 是用户本人为节省空间主动删除的。此前“原因未查明”记录保留为当时检查事实，本条补充后续确认的原因，不追溯修改旧文。删除的具体时刻未提供，不编造时间。N-A的收据、预测和指标仍有SHA绑定，已报告数值不因删除权重而改变；注意力诊断在删除前已完成并封存。当前不能重载N-A模型，服务器批次需重新训练。batch_NB_v1/historical_weight_availability.json保持原样，新说明在artifacts/ns_p6c/na_checkpoint_note.json。

### 后续权重保留和 Git 固定规则

N-B best 权重至少保留到 NS-P6c 诊断完成，完成后仍由用户决定是否删除；本轮不删除。删除前必须生成逐文件路径、大小、SHA256索引并核对，删除后追加实际范围和不可重载的限制。当前120份成功N-B best已索引，旧失败attempt中的文件仍保留，不当作新的正式模型。

以后Git只归档代码、计划/封存、收据、报告与SHA索引。逐行载体manifest、百万行索引等可重建大JSON保留本地，Git记录其SHA和生成命令；权重、NPZ和预训练模型不上传。不改写既有Git历史、不自动清理旧产物。检查时共享.git实际体积809,223,604字节（约771.74 MiB），这不是本工作树全部运行产物的大小。

最终正式实验按用户安排在显存充足的服务器开展；本机RTX3050 4GiB只限制当前本地开发与先导实验。服务器仍须另行核验并封存独立批次，不将本机和服务器结果混合或择优。


## 2026-11-08 NS-P6c 完成（修改 AI：Codex）

门控机制在工作，门控权重与投影范数的乘积已逐模型核验。同时去掉CTX和STATIC时，四任务共改变476个外层预测，其中非SolidiFI正例节点改变9个；是否使用这些输入应看各任务干预敏感性，不能只看门控权重。STATIC与CODE/CTX的可线性预测程度、非SolidiFI额外信号见下表；这些是条件性描述证据，不是语义因果证明。 STATIC位的折均AUC≥0.95数/可估位数为重入合约: code 92/118, ctx 107/118；访问控制合约: code 84/119, ctx 99/119；重入节点: code 89/115, ctx 103/115；访问控制节点: code 75/111, ctx 87/111。非SolidiFI的CODE+STATIC相对CODE平均BF1差为重入节点: 2.1818pp (10/10可估折)；访问控制节点: -0.3968pp (9/10可估折)；不能用少量可估折证明稳定增益。

30个S4g best完成120次只读前向，原full预测复现、SHA/state/binding及前后参数一致；S4权重不可用按批准跳过。四任务冗余探针及两个节点任务非SolidiFI信号探针完成，空/单类别折明确标记，未修改划分。3853测试通过、42既有警告，8H354冻结源码不变。新增代码/命令/逐折结果和限制见scripts/node_sem/NS_P6C_REPORT.md、artifacts/ns_p6c/。用户确认的三项澄清与N-A权重删除原因已留证。

HGT新增训练0，不进入NS-P7；权重未删除，保留120份成功N-B best的SHA索引。服务器实验按用户安排另建显存充足批次，本机4GiB只属开发限制，不混合结果。


报告拼装修订（2026-11-08，Codex）：首个报告入口因metrics和预测变化统计都含样本数n而报重复关键字错误。失败发生在写出汇总前，不涉及评估或探针。原入口、原plan/seal与finalization_binding保留；v2报告入口先断言两边n相同，再合并字段，对样本数不一致及意外重叠字段补回归。仅重新执行报告生成，未重跑任何模型或探针。报告修订绑定见reporting_revision.json。


CPU调度修订：用户批准保留首轮现场，复用已完成的访问控制节点fold0，其余29折并行执行。原plan/seal与p6c_core.logistic_probe不变；特征缓存逐位相同，调度入口输出与原函数逐项相同测试通过。旧4个串行CPU进程经明确授权终止，未完成的中间计算不进入结果；表中探针拟合次数仅指进入最终报告的已完成C候选。修订、原进程与文件SHA、日志在cpu_parallel_revision/，不称新seed重复或HGT续训。


## 2026-11-08 NS-P6c2 完成（修改 AI：Codex）

按适用节点计算，CODE折均AUC≥0.95的STATIC位数/可估位数为：访问控制合约 66/136（48.53%，合格136位）；访问控制节点 67/134（50.00%，合格137位）；重入合约 81/142（57.04%，合格142位）；重入节点 85/136（62.50%，合格137位）。当前探针较弱的语义父组（组内位的折均AUC中位数最低三组）为重入合约: H=0.8214, D=0.8641, M=0.9001；访问控制合约: H=0.7761, I=0.8771, D=0.8787；重入节点: H=0.8613, D=0.9023, I=0.9106；访问控制节点: H=0.8331, C=0.8678, D=0.8921。这些低值不能证明CODE中不存在该信息；不可估组也不能称为无法预测。只保留非SolidiFI语句/条件节点后，重入节点 static minus code：BF1 2.1429pp，AUC 0.0681（10/10折）；重入节点 code_static minus code：BF1 4.1429pp，AUC 0.0442（10/10折）；访问控制节点 static minus code：BF1 -1.8519pp，AUC 0.0485（9/10折）；访问控制节点 code_static minus code：BF1 -1.0582pp，AUC 0.0650（9/10折）。这是小样本、固定seed的描述性诊断，不能直接当作HGT增益或确定的因果结论。

按schema.applicable修正旧全部行探针的节点种类混杂；CTX改称facts编码保真度。30折CPU诊断完成，未加载HGT、未新增HGT训练；旧图、特征和NS-P6c结果保持不变。3973项测试通过；详情见scripts/node_sem/NS_P6C2_REPORT.md与artifacts/ns_p6c2。最终实验在显存充足服务器另建批次，本机显存只属开发限制。NS-P7暂缓。


## 2026-11-08 NS-P7 50函数试点完成、门槛未通过（修改 AI：Codex）

在原名源码上实现LLM提示层a_k编号，原图/CODE/CTX/STATIC/HGT/标签/划分不变。254个源码SHA、7,670个唯一函数形成4,485个唯一提示。固定50函数（26非SolidiFI，含10个正例所在函数）使用本地Qwen2.5-Coder-3B-Instruct Q4_K_M完成，约242.35秒、50/50 JSON成功、0重试/0OOM。faithfulness中位0.6667、≥0.5为80/123=65.04%，external_call精确率75%、state_update72.34%，未达预定门槛，停止全量生成和后续教师/学生工作。

用户批准后端最小安装、role分母及unknown保守处理；只新增nodesem后端与本批独立CUDA库，原包与mando不变。access_check原诊断误用了保护范围guards，0%不可解释为识别准确率；更正状态见NS_P7_REPORT.md及独立审核记录。3993项最终回归通过、42条既有警告，8H及354冻结源码一致。详见scripts/node_sem/NS_P7_REPORT.md、artifacts/llm_v1。最终实验仍在显存充足服务器另建批次，本机显存只是开发限制；没有启动NS-P8。


## 2026-11-08 NS-P7b 第二次50函数试点（修改 AI：Codex）

未通过预先封存门槛。原50函数响应只作事后诊断，不改第一次未通过；新seed=2样本无源码函数SHA重叠，保持模型/后端/推理参数。新度量处理下标读取、external布尔主指标与self_condition；describe_v2补根变量口径及合约头，judge_v2仅登记。详见scripts/node_sem/NS_P7B_REPORT.md。

最终测试4033通过，旧256份产物及354份冻结源码核验一致。没有全量生成、教师编码或训练；最终实验仍在显存充足服务器另建批次，本机4GiB仅开发限制。


## 2026-11-08 NS-P7c 全量执行中（修改 AI：Codex）

按 PROMPTS r26 和用户“暂时继续当前的训练”的指令，继续现有 NS-P7c 批次，保留当前分组内外层划分、L-audit 和原名主输入设置。当前 GPU 工作为冻结 3B LLM 的 describe_v2 推理，不是 HGT 或 LLM 参数训练。两次试点未通过的结论保持，用户知情后决定全量运行。

独立后台生成 PID 718695；后续控制器 PID 719581 等待生成正常结束，再串行完成后处理、BGE 教师向量编码、CPU 岭回归与逻辑回归诊断和报告。失败停止，不自动重试、不进入 NS-P8a。当前尚未完成全量结果，不提前报告诊断分数。

本轮回归：NodeSem 1190、DFG v2 2653、旧 DDG/graph_utils 223，共4066项通过；8H只读装载与354份冻结源码核验通过。用户已批准岭回归alpha网格和逐任务teacher.npz/manifest＋总索引的接入方式。最终实验将在显存充足服务器另建批次，本机RTX3050 4GiB是当前开发限制。


## 2026-11-08 NS-P7c 完成（修改 AI：Codex）

access_control_contract 岭回归余弦 0.8790 / 同类型均值 0.8181；access_control_node 岭回归余弦 0.8772 / 同类型均值 0.8298；reentrancy_contract 岭回归余弦 0.8784 / 同类型均值 0.8162；reentrancy_node 岭回归余弦 0.8854 / 同类型均值 0.8254。access_control_node STATIC+TEACHER−STATIC：BF1 1.4815pp，AUC 0.0730；reentrancy_node STATIC+TEACHER−STATIC：BF1 2.7143pp，AUC -0.0196。

两次试点未通过的结论保持；本次按用户r26决定完成3B全量describe_v2、无role教师向量及必要CPU诊断。未训练HGT或学生，未运行judge，不进入NS-P8a。详细记录见scripts/node_sem/NS_P7C_REPORT.md。用户确认岭回归网格和逐任务教师产物布局。最终实验将在显存充足服务器另建批次，本机4GiB只属开发限制。


## 2026-11-08 NS-P8a N-C1准备与封存完成（修改 AI：Codex）

已准备30个S6/G3R任务（重入节点10、访问控制节点10、访问控制合约5、重入合约5），原名S4基础上增加384维TEACHER及存在位，载体760→1145维。30份N-A S4零步初值均存在、SHA及摘要通过；全部共同参数逐位复制核验，4组载体/快路径与新建结构证明通过。已删除的60份历史best/last仅按封存预测和收据作指标参照，不宣称可重载。

独立N-C1接入获用户批准，复用冻结训练核心；继续条件未变，未达时仅说明预登记资源停止，不称学生不可能更好。4115测试通过，8H和354份冻结源码不变。本轮正式训练0/30，authorization.template=false，按PROMPTS §5.11等待单独训练授权；NS-P8b不自动运行。详细设计、选择、限制及实际命令见scripts/node_sem/NS_P8A_REPORT.md与NS_P8A_README.md。

历史30次S4共约1.60小时，S6尚未实测；重入合约历史最低空闲44MiB，OOM按原规则停止，不调整计算。最终实验将在显存充足服务器另建批次，本机4GiB仅属当前开发限制，不混合设备结果。本轮不自动push。


## 2026-11-08 NS-P8a N-C1获授权并后台启动（修改 AI：Codex）

用户明确授权“授权训练，可以在后台训练就行”。已新建execution_decisions、execution_revision与authorization，绑定原30项plan/seal；原authorization.template=false保持不变。后台控制器PID 725002，独立WSL会话、日志重定向、单GPU锁串行；已进入重入节点G3R/S6 fold0。此处记录为启动状态，尚非30项完成或效果结论。

启动前确认插电、禁睡眠、禁休眠，GPU空闲约3391MiB；没有修改Windows电源设置。训练沿用冻结配置和零步初值，OOM等错误停止并保留attempt，不自动重试、不启动NS-P8b。进度看scripts/node_sem/artifacts/batch_NC1_v1/controller_status.json，逐项日志与收据在runs/。正式服务器实验仍另建显存充足批次，本机限制不改变本轮计算。


## 2026-11-09 NS-P8a N-C1完成（修改 AI：Codex）

30/30次S6正式训练与收据验收完成，失败0、重试0；只读引用30个S4，60份S6 best/last完整。总墙钟约1小时46分钟。best BF1折均S6−S4：重入节点−0.0490pp（主比较p=0.9592）、访问控制节点+0.1617pp、访问控制合约−0.0638pp、重入合约+0.6437pp。

预登记继续条件由重入非SolidiFI pooled BF1的+0.6629pp触发：TP25→26且FP7→8，FN7→6；错误总数不变，不能宣称稳定增益，last该子集反降2.4420pp。访问控制非SolidiFI节点BF1 12.50%→34.48%，TP2→5、FP10→4，但仍漏15/20正例。32/20正例已按源码SHA和节点身份逐一对齐，学生阶段未启动。

只读报告入口与24项回归新增，全套4139项通过；375份运行源码、旧图/输入/计划不变，UTF-8记录检查继续执行。完整数字与边界见scripts/node_sem/NS_P8A_REPORT.md及batch_NC1_v1/reports/。最终服务器实验另建显存充足批次，不混合本机结果。准备报告已原样归档；本轮本地提交，不自动push或NS-P8b。


## 2026-11-09 NS-P8b N-C2学生与计划准备完成（修改 AI：Codex）

30/30个CPU学生蒸馏、全节点导出和诊断已完成；30项S5＋30项条件S8的逐折载体、零步初值和plan/seal已封存。正式HGT训练0次，授权模板false，按PROMPTS §5.11b等待本批独立训练授权。原名视图、S4/G3R、冻结标签/划分/配置保持。

学生outer教师余弦均值：重入节点0.895862、访问控制节点0.890985、访问控制合约0.890789、重入合约0.888804，均略高于原岭回归；这是向量拟合诊断，不是漏洞检测提升。学生全部节点存在，教师仅有效描述节点存在，后续S5/S6差异含覆盖变化。

用户批准3文件两折防泄漏测试、S5/S8共享全部初值与随机起点、完整验收后复用冻结S4载体与未训练结构。4196项回归通过，8H354与N-C1原375份源码不变；失败0/重试0。S8只在重入节点best的S5−S4等权折均差>0时全体运行，否则全体跳过。详情见scripts/node_sem/NS_P8B_REPORT.md、NS_P8B_README.md及batch_NC2_v1。

最终服务器实验另建显存充足批次；本机RTX3050 4GiB仅开发限制。本轮不启动下一阶段、不自动推送。


## 2026-11-09 NS-P8b N-C2获授权并后台启动（修改 AI：Codex）

用户明确回复“授权执行”。新增execution_decisions、execution_revision、authorization，绑定原plan/seal，原准备授权模板false保留。独立WSL后台控制器PID 743872，首项为重入节点G3R/S5 fold0；此处记录启动，不代表30项已经完成。

执行30项S5，全部验收后仅当重入节点best外层BF1的S5−S4等权折均差严格大于0时执行全部30项S8，否则全部跳过。保持原名视图、冻结初值/图/划分/训练配置，单GPU串行，错误停止保留现场且不自动重试。运行状态见scripts/node_sem/artifacts/batch_NC2_v1/controller_status.json。

启动前确认插电、睡眠及休眠超时均禁用，GPU空闲3514MiB；没有修改Windows设置或关闭其他程序。最终实验仍将在显存充足服务器另建批次，本机4GiB仅开发限制，不混合设备结果。


## 2026-11-09 NS-P8b N-C2完整训练与汇总完成（修改 AI：Codex）

60/60次正式拟合及验收完成（S5/S8各30），失败0、重试0，后台墙钟约3小时35分钟。原名G3R/L-audit，30个S4及30个S6只读参照；best折均BF1的S5−S4：重入节点+0.008145pp、访问控制节点+0.177842pp、访问控制合约−0.948617pp、重入合约−0.045977pp。主比较Holm p=0.645603，S5−S8为0.273677，没有稳定主任务改善的证据。

非SolidiFI节点best：重入TP仍25、FP7→9，BF1下降；访问控制TP仍2/20、FP10→0，主要减少误报，仍漏18/20。S5未保留教师的召回收益；best与last部分方向不同。完整表、逐节点变化及资源见NS_P8B_REPORT.md和batch_NC2_v1/reports/，原准备报告已原字节归档。

新增只读nc2_reporting.py及21项报告测试；完整4217测试通过。8H/N-C1/N-C2冻结源码及旧计划不变，S4删除的60份历史权重不宣称可重载。最终显存充足服务器另建批次，本机4GiB仅开发限制；本轮停止，不自动下一阶段或push。


## 2026-11-09 NS-P9 本机NodeSem只读汇总完成（修改 AI：Codex）

汇总450次已有正式拟合、900条best/last折记录，660条历史重复引用和来源聚合逐位一致；无新训练/正式推理/LLM/特征。按用户批准将S3m标为未运行，S4-noG保留G0、零HGT层真实身份。报告见scripts/node_sem/NODESEM_REPORT.md，机器表与SHA见scripts/node_sem/artifacts/summary_NS_v1/。

六配置共同漏报：重入6、访问控制15个HCG正例；访问控制S5相对S4去掉10个非SolidiFI误报但仍漏18/20正例。21例均核对源码AST、STATIC/facts、标签来源、G3R消息路径及每折训练支持，不能统一归因于缺边：有的缺modifier/调用效果，有的已有敏感操作和状态信息。初步分类不是因果结论，也不改标签。

S2对S0o在原主终点Holm p=0.03906；S4对S0o p=0.07422；S5对S4 p=0.64560，未证明稳定学生增益。保留原家族，不新增检验；S0o/S2/S4/S5/S6仅列为下一基线候选，由用户决定。三套回归、冻结8H/354计算源码与UTF-8检查记录随批次交付。

最终实验将在显存充足服务器另建批次；当前4GiB限制仅属本机。N-A权重已删除，只引用封存预测。本轮本地提交后停止，不自动push、训练或扩展关系。

验收补记（Codex）：最终1353+2653+223=4229项回归通过，新增NS-P9测试12项；独立summary_verify.py重新核对899份来源（1,982,269,021字节）、原节点身份及折、概率、旧文档前缀和354份冻结计算源码。新增验证入口未加载任何正式模型；合成回归中的前向不计为新增正式实验。


## 2026-11-10 EdgeSem EP0侦察完成（修改 AI：Codex）

按scripts/edge_sem/PROMPTS.md r3完成输入、四任务语义覆盖和CPU接入侦察；已获用户授权快进同步edge-sem至ce8fa93a。EP0仅新增侦察脚本/报告与记录，无正式训练、GPU运行、optimizer step或F4图生成；DFG、NodeSem、作者代码和旧产物保持。

重入/访问控制节点：merge→typed关系数212→220、225→234；每层增加32832/36936参数。可投影next_line回边26/29，按50门槛均不启用cf_back；L1无strong/weak字段，第15位保持0。MOD_APPLY预计178/195正向边，CALL_SITE180/186；当前可映射GUARDS6305/3787。modifier守卫616/715条全部无法映射：冻结_anchor实际指向modifier_invocation，非修饰器体内守卫。

A原样重建state/前向逐位一致；B typed前后向和梯度通过，但旧checkpoint深验不接受typed拓扑；C随机同文件边仅估算CPU规模，峰值RSS约2878.14MiB，不代表GPU显存或完整G4R上界。384/384匿名临时代码副本映射一致，未改变主视图政策。

报告RECON.md/recon.json列出六项接口/来源差异；后续需确认modifier来源、独立绑定适配和属性来源规则，本轮停在EP0，不自动进入EP1。D1匿名主视图、D2跑满50轮、D3七类冻结仍未获本轮批准。测试与哈希见artifacts/ep0_v1/verification.json；本地提交，不自动push。

最终实验将在显存充足的服务器另建批次；当前RTX3050 4GiB只限制本机开发，服务器尚未在本轮部署或验收，不混合两处成绩。


## 2026-11-10 EdgeSem EP0b完成，CALL_SITE门槛未通过（修改 AI：Codex）

按PROMPTS r4完成modifier内层来源、调用覆盖和属性计数。guard_source.py与冻结_modifiers在四任务12285个函数实例上记录序列、unresolved/audit完全一致；两节点任务616/715条modifier守卫均精确映射，预计GUARDS正向总数6921/4502（只计数）。

internal_call覆盖178/464、197/591；扣除无表达式76/76后45.88%/38.25%，低于预登记80%。停在EP0b，不自动实现后续调用边或训练；需审查范围排除、AST形状和HCG对应关系。诊断分类修正了取反/组合上下文调用的定位，首轮输出、源码与逐条变化均保留，EP0候选和门槛不改。

r4类型解析成功率89.57%–99.03%，未确认项保留unknown；真实shape_safe差异为空，反例测试通过。34+1353+2653=4040项测试通过，冻结代码/输入与EP0产物保持。详见RECON.md§9、ep0b_v1/summary.json与verification.json。

最终实验在显存充足服务器另建批次，本机RTX3050 4GiB仅限制开发；本轮未部署服务器、未训练。本地提交，不自动推送。


## 2026-11-10 EdgeSem EP0c完成，未知比例门槛未通过（修改 AI：Codex）

按 PROMPTS r5 完成 call_resolve.py（冻结绑定＋库函数＋裸标识符重载参数个数消歧）及两个节点任务的只读参照集审计。独立产物 scripts/edge_sem/artifacts/ep0c_v1；RECON.md §10 给出完整口径。未生成 F4、属性向量或训练结果。

重入/访问控制：参照集 internal_confirmed 221/229，r5 投影覆盖 219/221=99.10%、227/229=99.13%；但 unknown 占比 54/221=24.43%、53/229=23.14%，超过20%，因此停止 EP1 准入。约99%只是已解析集合内的投影覆盖，不是语义召回。主要缺口是复合 callee、同参数数目重载及 super；没有自行扩大解析或改门槛。

语句级候选322/321，较EP0增加142/135（库139/132＋重载3/3）；只计数不写边。各2条已绑定调用在emit语句缺精确投影。r5粗分类208/329未完整复现，严格对照181/301；原粗分类逐边清单未提供，报告保留全部1055条新旧类别与身份，不虚构对应差异。

59+1353+2653=4065项CPU回归通过，旧DFG、NodeSem、作者代码和历史输入/产物保持。开发AST接口失败日志与初版源码保留；正式核验无自动重试。详细选择、限制和命令见训练变更文档§101与verification.json。本轮本地提交，不自动推送。

最终实验将在显存充足的服务器另建批次；RTX3050 4GiB仅是当前本机限制，本轮未部署服务器。D1/D2/D3及进一步解析扩展仍须后续审查。


## 2026-11-10 EdgeSem EP0d完成，调用覆盖门槛通过（修改 AI：Codex）

按PROMPTS r6完成复合callee后缀绑定，并按用户批准增加受限address_builtin接收者适配。冻结NodeSem/DFG/作者代码未改，EP0c产物保留，新证据写入scripts/edge_sem/artifacts/ep0d_v1，报告RECON.md §11。

重入/访问控制分别有38/39条原未确定HCG调用边得到准确目标；已确认参照集259/268，投影覆盖257/259=99.23%、266/268=99.25%，未确定比例16/259=6.18%、14/268=5.22%。80%/20%两项原门槛均通过。候选360/354，较EP0c新增38/33；旧候选与旧成功绑定全部保留。99%是已确认集合内的投影覆盖，不是语义召回或检测F1。

6707项普通callee绑定与冻结解析器完全一致；完整CPU回归75+1353+2653=4081通过。首次receiver测试失败及获批修复保留，详细选择见训练变更文档§102。剩余同参数个数重载、super、少量接收者不确定项和emit投影缺口没有猜测补边。

本轮没有建图/属性向量/正式训练，完成本地提交后停止，不自动EP1或push。最终实验在显存充足服务器另建批次，本机RTX3050 4GiB仅限制当前开发。


## 2026-11-10 EdgeSem EP0e实现与审计完成，库召回门槛未通过（修改 AI：Codex）

按 edge-sem 最新 r7（起点 `6e95c9d7`）实现受限接收者类型、using-for 解析、call_option 和 ABI 分类。用户批准只修正 `using L for *` 的 source 比较，首参数类型等约束不变，冻结 NodeSem/DFG 未改；授权与例外均已记录。

两个节点任务各绑定 **312/347＝89.9135%**，未达预登记 90%，候选集外绑定均为 0。各新增 188 个语句级 CALL_SITE 候选，旧已解析目标保持不变，EP0d 两项覆盖门槛仍通过。停止在 EP0e，不自动进入 EP1；不能把本轮称为阶段准入通过。

三套 CPU 回归共 **4,121 passed**。详细结果与剩余 35 项原因见 `scripts/edge_sem/RECON.md` §12，证据见 `scripts/edge_sem/artifacts/ep0e_v1/`。本轮无训练、无生产图或属性向量，历史产物、输入与四份旧文档内容保持不变；按共享流程本地提交，本轮不推送。

最终实验将使用显存充足的服务器；当前 RTX3050 4GiB 仅为本机开发限制。本轮产物仍在 WSL，不向 C 盘另存大文件。


## 2026-11-10 EdgeSem EP1结构接入与等价闸门完成（修改 AI：Codex）

依据 PROMPTS r8、起点 a71b2bc1，实现8剖面注册、typed显式REV_、语义参数复制与独立模型深校验。重入节点fold0/9关闭增强时，规范键、端点、全部参数和eval前向逐位复现原G3R；两任务G3R-T均完成CPU前后向且有限，未训练、optimizer step=0、未用GPU。

重入typed关系220、参数5,176,676；访问控制234、参数5,291,588。三套回归149+1353+2653=4155通过。详见scripts/edge_sem/EP1_REPORT.md、artifacts/ep1_v1及PROGRESS中的完整低支持关系清单。首次新registry漏if_true/if_false的失败日志保留，修复仅增加control别名。

旧DFG/NodeSem/作者代码、输入和历史产物不改；三文档只追加。8H N-anon-s仅作为本次等价验收的历史夹具，不决定后续主视图。dfg_profile=G3R记录锚来源，edge_profile记录实际结构；typed不绕过冻结checkpoint，正式绑定留EP7。

EP0e 312/347的历史库召回门槛仍未通过；r8允许独立EP1，本轮没有实施或批准EP2的解析调整。属性/安慰剂模型仅注册且当前入口拒绝构造，cf_back仍禁用。按流程本地提交，停在EP1，不自动push或训练。

最终实验将在显存充足服务器进行；RTX3050 4GiB仅为当前本机开发限制，本轮不部署服务器。产物保留WSL，不向C盘另写大型缓存。


## 2026-11-10 EdgeSem EP2完成：修饰器应用与调用站点边（修改AI：Codex）

按PROMPTS r9完成调用解析修正及MOD_APPLY/CALL_SITE构建，报告scripts/edge_sem/EP2_REPORT.md，独立证据artifacts/ep2_v1。重入71个文件实例生成178+570=748条正向边；访问控制57个文件实例生成195+564=759条。原节点、原边、属性、F3文件和所有冻结代码/历史产物保持。

冻结using候选各从312/347增至334/347（96.2536%），候选集外绑定0，旧成功绑定558/558及552/552不变；EP0d两项门槛继续通过。r9预计18个直接修复，既有递归类型推断自然另恢复4个链式调用，用户已批准保留实际22个新增与13个剩余。历史EP0e门槛仍记失败，新值只作事后描述。

用户另批准冻结Projector仅读取label中的AST结构身份；建边不使用漏洞标签或预测。add_edges返回独立深拷贝，JSONL保留精确锚点、kind与重复调用证据。每任务2个绑定调用缺图节点、9个modifier绑定失败等均留审计，不猜测补边。三次开发测试失败现场与修正记录保留，详见训练变更文档§105。

两任务G4R空E1与G3R-T逐位等价；加边后canonical数232/246、参数5,275,172/5,390,084，共享参数与新关系语义种子均通过，CPU前后向有限、optimizer step=0。三套回归177+1353+2653=4183通过。8H特征只作历史等价夹具，不重新决定匿名主视图。

本轮没有训练或GPU运行，尚不判断检测改善；GUARDS、边属性与后续模型/训练接入待各自Prompt，停在EP2。本地提交，不自动push。最终实验将在显存充足服务器另建批次；当前RTX3050 4GiB仅为本机开发限制。本轮产物留WSL，未另占C盘大文件。


## 2026-11-10 EdgeSem EP3完成：GUARDS接入（修改AI：Codex）

按PROMPTS r10完成GUARDS构建。重入71个文件实例得到6921条GUARDS，访问控制57个文件实例得到4502条；6956/4537条记录逐文件复现EP0/RECON，非修饰器和修饰器均100%精确映射，无自环或映射缺失。EP2的MOD_APPLY/CALL_SITE逐行不变，完整E1共7669/5261条正向边。

每任务31条多证据边均为internal_check，35条重复记录保留在evidence。12个unknown目标未被过滤，其中2个仍保留已确认边；9个未解析modifier应用均确认为基类构造调用，只补描述。全部F3节点GUARDS平均入度0.566228/0.570451，中位0，最大13；最大值都在各任务buggy_24.sol的invest，source SHA不同，报告已分开列出。

用户批准显式EP2归档核验（call_77a0cd9dcd464ce3b3ab20d7ad8bb54f），核对旧收据与改动前源码快照，旧manifest/seal不改，默认生产加载仍严格检查当前源码SHA。第一次小测试的构造函数描述查询错误已修正，失败现场保留；冻结解析器及边选择规则未变。

两任务G4R规范关系274/292、参数5,619,908/5,767,652；空E1逐位等价、共享参数、新关系语义种子和有限前后向全部通过。完整CPU回归共4204项通过，optimizer step=0，未用GPU。旧图、标签、特征、DFG/NodeSem/作者代码及历史产物保持。

详见scripts/edge_sem/EP3_REPORT.md、artifacts/ep3_v1和训练变更文档§106。GUARDS仍是有界词法证据，不证明访问控制或检测收益；边属性与EdgeAware层留后续，停在EP3。本地提交，不自动push。最终实验将在显存充足服务器另建批次，当前RTX3050 4GiB仅为本机开发限制；本轮产物留WSL。


## 2026-11-10 EdgeSem EP4完成：通用F4与74维属性（修改AI：Codex）

按PROMPTS.md r11完成EP4：通用F4构建、74维边属性、两任务端点检验与共同核心位。属性从原名源码、冻结事实和封存L1–L3证据计算；反向边留模型接入时复制正向向量。本轮未训练、未用GPU，没有检测性能或显存结论。旧图、标签、折、特征、初值、checkpoint和计划不改。

| 任务 | 属性行 | 全零行 | 全零比例 | 诊断行 |
|---|---|---|---|---|
| access_control_node | 21830 | 2728 | 12.497% | 9530 |
| reentrancy_node | 31372 | 2786 | 8.881% | 14562 |

核心46维，上下文26维，unknown位可共享。两个节点任务F4与EP3逐字节一致，两合约任务只作构建冒烟。两次属性失败保留，用户批准后在第三目录完成；全部调整、统计与命令见scripts/edge_sem/EP4_REPORT.md及训练变更文档§107。

冻结代码/历史产物、8H load与DFG引用核验通过，三套CPU回归和文档检查完成。后续EP5/EP6未执行，D1–D3尚待训练前确认。最终实验将在显存充足服务器另建批次，RTX3050 4GiB仅为当前本机限制；产物留WSL。本地提交，不自动push。


## 2026-11-11 EdgeSem EP5完成：不变性、可达性与安慰剂（修改AI：Codex）

完成EP5，未训练或用GPU。第20位重入311→61、访问控制322→68；edge_keys及其他73列严格不变。核心46→50，新增全零候选6/14/33/38，上下文26维不变；后续EP6–EP9读取ep5_v1/attributes。

128个实例均检查通过：54个实际改名、74个原文回退；回退不作为非平凡不变性证据。用户批准状态初始化callable和唯一neg_next/AST锚定end_if适配，冻结模块未改。49条循环头上下文例外保留；统计按历史store双摘要修复后在新目录恢复。所有失败、快照和批准记录保留。

21例中，重入modifier_reentrancy.sol节点8498及reentrancy_bonus.sol节点12各增加2个两跳证据节点；其余19个不变，访问控制15个均无增量。仅为路径诊断，不证明检测改善。两种安慰剂分别保持逐节点canonical度数和关系内属性多重集，未变化的分组和向量均披露。

三套CPU回归4274项通过。详见EP5_REPORT.md、训练变更§108及ep5_v1/verification.json。最终实验在显存充足服务器另建批次，RTX3050 4GiB仅为当前本机限制；产物留WSL。停在EP5，本地提交，不自动push。


### EP5 收尾验收修正与恢复批准（2026-11-11，Codex）

报告写入曾两次遇到自动审批服务超时；经正常审批的短WSL命令及临时文件写入/回读/删除成功，改为分段写入后已恢复。未修改审批、沙箱或代理设置，服务端根因没有证据，不能称审批服务本身已修复。

最终验收首次因逐文件数字摘要的行顺序不同而停止：原闸门使用文件子图遍历顺序，验收器错误使用整图过滤顺序。只读核对发现80/128个文件顺序不同；恢复原生成顺序后128/128份封存摘要全部匹配，边身份和向量不变。新增3项定向回归通过，覆盖顺序差异、向量篡改/缺失及空文件。原三套回归4274项通过记录保留。

用户批准保留首次验收收据、旧验收器及诊断，在verify_attempt2收据下继续最终验收和本地提交。批准见ep5_v1/verification_resume1.json；最终结果见execution/verify_attempt2.json和verification.json。未重算属性、未重跑匿名闸门、未训练。EP5_REPORT.md及initial summary保持写入时字节；本段补充其后发生的验收修正。


## EP6完成：r14前置修正与边感知HGT（2026-11-11）

已完成四任务f4_v2、两节点任务新属性和名字不变性核验，接通G4R-A / G4R-Api / G4R-AC / G3R-TA。用户批准call_1c4fc0064fb94266be56b656e6399928，按封存符号调用冻结sink补齐参数入口，已有记录严格比对。原图、旧产物与冻结实现保留。报告：scripts/edge_sem/EP6_REPORT.md。

四任务F4边集合均不变；访问控制合约的1个fallback修饰器绑定成功，但冻结投影为not_in_graph，因此未加边。补齐重入1,727条、访问控制2,941条边；仅指定列0→1，其余逐位相同。实际改名54文件通过，74回退只作原文对照；core/context仍50/26位。

真实重入fold0 CPU：新增92,784参数、零初值最大差0、前向1.43秒、反向2.28秒，共享参数逐位一致，optimizer_steps=0，未用GPU。最终4,300项测试通过（EdgeSem294、NodeSem1353、DFG2653）；归档SHA失败保留，修复只读快照核验后定向复核。没有正式训练或检测收益结论。

最终实验将在显存充足的服务器运行；当前限制仅来自本机。EP7须独立计划与授权，本轮本地提交，不自动推送。


## 2026-11-11 — EdgeSem EP7 实现与训练前封存

已完成 G4R-P、P2 执行器及训练前 CPU 验收；报告 scripts/edge_sem/EP7_REPORT.md，命令 scripts/edge_sem/EP7_README.md。尚未启动 GPU：探针0/8、范数试点0/1、正式G3R 0/20，D1–D3和本轮训练授权待确认。registration.json须先提交；计划保持execution_authorized=false，批准后另建decisions和执行授权，不修改旧seal。

用户批准call_fa9553b4bee0410b8b1dfa2fcc7c490b的两项接入调整：冻结trainer无校验替换接口，允许EdgeSem中带来源SHA的最小适配副本（只换校验/审计导入）；范数试点另设train_only，禁止验证/测试评分及best选择。正式_fit/fit的AST与原版相同，小图CPU三轮参数、损失、预测、Adam及OneCycle状态逐位一致。冻结源码、图、标签、折和历史产物未改。

三套回归4318通过（EdgeSem312、NodeSem1353、DFG2653）。两任务G4R-P逐节点规范度数保持，初值与G4R逐位相同；改边5834/7669与3487/5261。26份零步初值已封存并重载，约524.6 MiB，本地权重不纳入普通Git上传。核验750份冻结源码、1134份历史产物，8H入口仍通过，历史文档前缀不变。

本轮新鲜G3R锚初值与8H配对初值不同，按原设计保留；将来与8H只作描述性对照，不能把差异全归因于P2取消早停。P2有效配置只改patience 7→51，完整50轮、严格最低inner_val loss选best。D1提案为N-anon-s主视图（不是沿用NodeSem原名主视图的授权）；D2为P2及新G3R基线；D3为EP9后冻结并供七类复用。

最终实验将在显存充足的服务器运行，当前限制仅来自本机RTX3050 4GiB。后续若获授权，依次运行8个单轮显存探针、1个50轮仅训练范数试点、20个G3R正式fit；资源/数值/输入错误即停，不自动重试，不自动进入EP8/9。只进行本地提交，未获推送指令。


## 2026-11-11 — EP7改为原名主视图并获顺序训练授权

用户在call_f3878be032dc4782ae2d23b4a5711b9b选择“先调整主视图，再封存执行方案”，同时授权8个GPU探针→1个50轮范数试点→20个G3R正式fit。结合此前明确的原名主视图要求，D1改为original S0；D2的P2与D3的EP9冻结规则保留。匿名接口保留，本轮不执行匿名计划。原始答复与解释见ep7_original_v1/user_decision.json。

新建scripts/edge_sem/artifacts/ep7_original_v1，保留ep7_v1及旧registration/plan/seal/初值不变。原名特征从8H封存source_preparation索引取得，复用冻结assemble；两任务分别12036/7710行，其中11224/7436行向量相对匿名视图改变。图、节点、标签、划分、边属性、配置和种子不变。26项原名准备全部证明新构造参数与旧零步初值逐位一致，直接复用26份旧初值，没有新增权重文件。

原4318项回归保留，本轮26项定向测试通过；封存后G3R和G4R-A真实CPU装配/绑定通过。旧3个匿名计划只读核验通过，299份旧EP7文件、750份冻结源码和1134份更早产物均不变。新runtime共382项（28 EdgeSem+354冻结）。新P2登记提交后另写decisions/执行授权，再实际启动；不需要重复索取本轮顺序训练授权。

报告：scripts/edge_sem/EP7_ORIGINAL_REPORT.md。与8H比较同时涉及视图、初值、停止规则差异，只能描述，不作单因素归因。最终实验在显存充足的服务器运行，当前限制仅来自本机；未自动授权EP8/9或GitHub推送。


## EP7 原名主视图执行完成（2026-11-11）

8/8显存探针、1/1 G4R-A 50轮范数试点、20/20正式G3R全部完成验收。正式各50轮，共1000轮，无训练失败/重试。原名S0主视图，匿名接口备用。best BF1十折均值±样本SD：重入99.729±0.206%、访问控制99.203±1.080%；last分别99.788±0.171%、99.568±0.269%，主结果仍取best。

报告：scripts/edge_sem/EP7_ORIGINAL_REPORT.md；逐折/OOF：scripts/edge_sem/artifacts/ep7_original_v1/results/；资源、独立复算和完整性收据：同批次completion_attempt2/。当前是后续边增强需要的新G3R基线，尚未证明边增强分类收益。与8H差值同时受原名/匿名、初值和停止规则影响，仅描述。最终实验上显存充足的服务器，本机限制仅属本地试验。未启动EP8/EP9，未推送GitHub。


## 2026-11-11 — EP8 原名主批与匿名敏感性批：登记及准备恢复

按用户更新的 PROMPTS r16 继续 EP8。原名是唯一主终点：2个节点任务×3个剖面（G3R-T、G4R、G4R-P）×10折，新增60次；复用EP7原名G3R的20次。N-anon-s为描述性敏感性批：2×4剖面×10折，新增80次，不进入Holm族。先主批再敏感性批，独立plan/seal/authorization，不自动进入EP9。选择原文“Original + anonymized check”及来源已写入ep8_v1/decisions.json，新登记在protocol_p2/registration.json，历史EP7文件不改。

用户已批准两项接入：call_068df1e5a5b44c43930a9e7fb1018a34允许显式区分E-A主批/敏感性批，保留旧EP7校验分支；call_545e729cd68640a39272d166dc807d0e允许仅在CPU准备中从未训练原名模型安装封存匿名token，每个任务/剖面先对比完整装配，逐位核对参数、特征、边张量、图指纹、绑定及support。正式训练仍独立进程、使用原完整装配和冻结数值路径。

当前已验收EP7的20个原名基线，三套CPU回归通过：EdgeSem 340、NodeSem 1353、DFG 2653；优化后的定向测试37项通过。初始准备目录保留16份完整job记录，其中6对双视图已完成；经用户批准停止旧CPU准备，在preparation_attempt2继续，绝不覆盖旧产物。首个重入G3R-T真实装配一致性已通过，其余证明及140项准备仍在运行，尚无EP8正式fit结果。

恢复入口：python -B -m scripts.edge_sem.recon.ep8_run prepare --root scripts/edge_sem/artifacts/ep8_v1 --preparation-name preparation_attempt2。该命令已在独立后台进程运行，勿重复启动；查preparation_attempt2_process.json与同名log。完成后将写preparation_index.json指向验收通过的新索引，再封存两批计划。任何失败保留现场并停止，不自动重试。

最终实验将使用显存充足的服务器；当前显存限制仅来自本机RTX3050 4GiB。本批只做两个节点先导任务，不自动扩展合约任务、其余类别、seed或模型。当前未推送GitHub。


EP8恢复补记：同一recon入口增加finish-preparation后台衔接，等待已批准的CPU准备结束；只有六组逐位证明、80份唯一零步初值、三套回归、39项最终定向检查和冻结文件核验通过，才封存并按本轮“实现EP8、继续中断任务”的指令生成独立执行授权。登记提交在授权之前。衔接直接调用既有seal/authorize/run与执行器，不另造训练路径；失败与重复启动反例通过。全部初值及准备记录完成前不启动GPU拟合。此处记录的是执行顺序，不是结果已完成。


## EP8 GitHub 同步快照（2026-11-12 06:01 UTC）

140项初值准备及CPU验收已完成，6组真实任务/剖面的快捷装配与完整装配逐位一致。两个计划分别封存为原名主批60次和匿名敏感性批80次。后台当前正在执行原名主批；本次固定快照收录11个已完成正式拟合，匿名批为0个。该数量仅表示快照时刻，不是EP8完成结论；最终报告尚未生成。

同步范围包括已提交的EP8实现、测试及文档，以及准备索引、初值身份摘要、独立计划/seal、执行授权和上述11次的完整文本收据、预测、指标与资源记录。逐份核对收据/seal、任务归属和所有收据产物SHA（含仅留本地的权重）；没有重训或修改运行代码。未完成attempt、活动日志和锁不纳入快照；pt权重/初值张量仍保留本地，不上传。明细见 scripts/edge_sem/artifacts/ep8_v1/github_sync_20261112T060127Z.json。

后台仍按原名60次验收后再执行匿名80次的既定顺序运行，失败停止，不自动重试。最终实验将在显存充足的服务器运行；当前资源限制仅来自本机，本次未更改模型、训练设置或批次身份。


## EP8 E-A 完成验收（2026-11-13 UTC）

训练与汇总均已完成：原名主批60/60、N-anon-s敏感性批80/80，另只读复用EP7原名G3R的20份结果，总计160份正式结果。两批complete、pipeline_complete与followup_complete均为passed=true，后台进程已退出；最终报告于2026-11-12 20:27 UTC生成。本节取代前文“仍在训练”的时点状态，不改历史记录。

结果采用节点级L-audit、10折seed1、P2完整50轮，best主终点、last辅助，不是合约级或论文同协议复现。原名G4R−G3R-T的best BF1：重入+0.0188pp、访问控制+0.3986pp；匿名分别+0.3083pp、+0.1328pp。重入H1两项均值均正，但原名H1原始p=0.1996767915，匿名描述性p=0.16015625；均不能宣称H1显著，Holm等待EP9的H2，匿名不进入检验族。访问控制last不保持全部优势。匿名nonSolidiFI重入G4R pooled best BF1=63.1579，低于G3R的72.7273和G4R-P的75.0000；不能以整体高分宣称困难样本或泛化已解决。

交付：scripts/edge_sem/EP8_REPORT.md；ep8_v1/results/内的逐折、均值、配对、零差折、错误变化、pooled混淆矩阵、SolidiFI分层及Wilson P/R区间、词法与两条无学习边规则、非SolidiFI逐节点、持续案例与资源表（JSON/CSV），以及封存summary。新增最终复核记录保存本轮完成链和报告SHA；已核验160份收据/seal、汇总表及分析/评分源码SHA。CPU执行 ep8_run frozen 成功，冻结源码、历史产物、旧_code_refs及文档前缀仍保持。此前340项EdgeSem、1353项NodeSem、2653项DFG回归及39项最终定向测试的证据保留；本次收尾只追加文档和验收记录，没有改变训练代码或重复拟合。

保留所有历史attempt和已批准调整。此处停止在EP8，不自动启动EP9；EP9视图安排等待用户确认。最终七类实验将另建显存充足的服务器批次，当前资源限制仅属于本机。权重保留本地，完成报告与收尾记录本地提交，尚未进行新的GitHub推送。


## EP8 最终同步与 r17 记录更正（2026-11-13 UTC）

已合并远端PROMPTS r17审查更新。按其要求新增 github_sync_20261112T060127Z.correction.json，逐一核验并更正早期11条同步索引的剖面身份：原profile字段是DFG基础剖面job.profile，实际EdgeSem剖面为job.edge_profile。原快照字节保持不变，正式收据和分析本来即使用正确的edge_profile，因此训练与结果均不受影响。最终同步清单统一明确记录edge_profile与base_profile。

本次补齐此前未同步的129次完整文本结果，覆盖原名60次和匿名80次全部完成训练；2800份收据绑定的文本产物SHA核验通过。最终清单见 ep8_v1/github_sync_final_20261113T010949Z.json，包含剩余预测、best/last指标、审计、history、资源记录及上述更正。权重、零步张量、锁和空进程日志仍留本地；没有启动训练或修改已有计划/seal。此次仅记录层更新，不重复运行训练回归。


## EP9 启动：E-B 原名主批与匿名敏感性批

2026-11-13 UTC，按用户“完成EP9”及 PROMPTS r18 开始。起点 HEAD 为 65034b16f6c2013d56b9431ba74bb21dfc0817b2，edge-sem 快进同步已确认最新。用户登记选择原文为“Original + anonymized (Recommended)”：原名为唯一主终点，匿名是预登记描述性敏感性检验。两个节点任务、G4R-A/G4R-Api/G3R-TA，各视图60次新拟合；旧G3R/G3R-T/G4R按各自原计划复用，不补训。

已新增 analysis_eb.py 与 recon/ep9_run.py，复用 analysis_ea/ep8_run 的辅助函数，原文件不改；现有 execution/feature_views/protocol_p2/runtime 只扩展 E-B 身份、60+60矩阵及源码封存。训练数值函数的AST与原版一致。H2按原名重入节点best BF1的两项对比取较大p，与EP8封存H1组成两项Holm族；H1原始p=0.19967679150643913，已不显著，后续不会改写。机制描述读取各fit的best权重，按outer_test目标节点入边的关系族/头/标签汇总偏置；无节点独立性显著性判断。

截至本记录：120个旧基线结果已只读验收；重入fold0的A/G4R和TA/G3R-T在两视图下初始logits均逐位一致，最大差0；首轮59项定向测试通过。其余CPU准备与完整EdgeSem/NodeSem/DFG回归正在运行，尚未启动正式拟合，尚未宣称EP9完成或创建最终冻结schema。每次失败保留现场并停止，不自动重试或降配。

三份记录只追加；旧代码/产物及文档前缀指纹保存在 scripts/edge_sem/artifacts/ep9_v1/before.json。Windows命令长度限制由分段/base64标准输入写文件解决，不改变实验；正在运行的准备函数在补齐CLI前保存原始源码，验收比较准备调用路径的AST。新权重和checkpoint留在本地，不纳入Git。

运行：python -B -m scripts.edge_sem.recon.ep9_run register / prepare / tests；后续 accept → seal → 本地提交登记 → authorize → run。独立用户授权记录绑定“完成EP9”的本轮120次任务及串行顺序，旧授权不复用作本批授权。最终七类实验将在显存充足的服务器另建批次；当前显存限制仅由本机造成，本轮不自动进入服务器阶段。


## EP9 补充：已批准的无损压缩交付（2026-11-12）

用户已明确选择“同意压缩交付，保留完整内容（推荐）”（call_f85c9465a8e84af5809fb817c3ae9a67）。实际原因是边属性绑定使单项任务 JSON 达约4–7MB，聚合计划和准备索引可达数百MB。仅 Git 交付规则调整：大于等于1MiB的 JSON 生成确定性 gzip（level 6、mtime=0、无内嵌文件名），逐文件校验解压后的原始 SHA256 和字节数，记录压缩件 SHA、原路径与恢复命令；本地原文件、plan/seal、初值和训练计算不变。

恢复入口为 python -B -m scripts.edge_sem.recon.ep9_run restore-delivery --manifest <github_delivery/manifest_*.json>；只恢复缺失的 JSON，已有且内容相同则只验收，已有且内容不同则拒绝覆盖，并拒绝越界路径和符号链接。权重、NPZ、NPY不进入交付。仓库忽略了JSON等扩展名，因此仅对列明的交付路径使用 git add -f，不使用全仓库强制添加。实时监督日志留在本地；逐次任务、回归日志及审计记录仍按原规则保存。

为接入这项已批准变化，仅终止了尚在等待CPU准备的旧调度进程，保留旧进程记录和源码；初值准备没有中断，没有执行或重跑任何正式fit。新调度与来源见 ep9_v1/delivery_revision1/，继续等待完整CPU验收后提交登记并按已授权顺序执行。

交付修订前的完整CPU回归：EdgeSem 368、NodeSem 1353、DFG 2653，共4374项通过。修订后 EP9 初值/统计/交付的36项定向测试通过；修订版本的完整三套回归正在 cpu_tests_delivery1/ 独立执行，不覆盖首轮记录。准备函数及其调用的初始化/基线核验算法经AST对比不变，所有冻结源码仍按原SHA核验。

本条是进行中的接入记录，不代表120次正式训练已完成。最终七类实验将在显存充足的服务器另建批次，当前显存限制仅来自本机；本轮不自动启动服务器实验，也不推送GitHub。


## EP9 交付停止定位与修正（2026-11-13）

CPU准备已完成120个任务；8项真实fold0零步logits与6项跨视图完整/快捷装配均逐位通过。当前运行版本三套回归为 EdgeSem 381、NodeSem 1353、DFG 2653，共4387项通过。两个60任务的plan/seal已生成。

训练前的本地登记提交被新交付入口的 git diff --cached --check 拦下：10份归档文本存在末尾空行，包括9份封存源码快照和1份本轮实现草稿。原因是交付检查误将必须逐字保留的归档当成新编写源码检查。这属于交付配置错误；当时尚未提交登记、生成执行授权或启动任何正式fit（0/120），不是训练结果。

修正仅增加本批 artifacts/ep9_v1/.gitattributes，对明确列出的10份文件设置 whitespace=-blank-at-eof。9份封存快照均与引用SHA、原源码及暂存内容完全一致；实现草稿也与当前实现中的完整片段一致，所有归档字节保持不变。其余文件仍接受完整Git空白检查。独立临时仓库的3项验证通过：普通源码末尾空行仍被拒绝、归档行尾空格仍被拒绝、精确归档的末尾空行可提交。当前暂存内容检查已通过。

未修改模型、训练器、运行版本、初值、plan/seal或数值规则；此前完整回归结果仍对应当前运行版本，不重建初值、不重复训练。原失败收据与日志保留于 delivery_revision1，修正证据及恢复就绪检查见 delivery_revision2。按 PROMPTS.md §4.1“失败就停，保留现场，不自动重试”，本条记录时正式训练仍停止，待用户确认后从已有计划继续。最终服务器实验显存充足的安排不变；不自动进入服务器阶段，不推送GitHub。


## EP9 明确授权恢复（2026-11-13）

用户在 call_fe100bc6a54f421ca3bcc890d744e8b9 明确选择“同意保留现场，恢复原计划（推荐）”。旧交付失败、计划、初值及既有CPU验收全部保留；恢复记录见 ep9_v1/delivery_revision2/resume1/authorization.json。登记与修正已本地提交 0aa2327564a444ebd7c185642a175315b68b1145。

已使用原 recon/ep9_run.py 的 authorize 入口生成原名与匿名两批各60项的独立执行授权，绑定本次确认及原登记提交。随后启动独立后台 run 进程（记录见同目录 pipeline_process.json）：原名60次全部验收后再运行匿名60次，之后执行配对统计、机制描述、报告与版本冻结。本条只表示已恢复调度，不表示训练完成。运行版本SHA保持 a90a8ea587964eff8a6682217cfc31d638405693692059491449107e3d84ef19，未重复初值准备或改变模型/训练参数。任何新的失败仍停止，不自动重试。

实际命令：
python -B -m scripts.edge_sem.recon.ep9_run authorize --commit 0aa2327564a444ebd7c185642a175315b68b1145 --request scripts/edge_sem/artifacts/ep9_v1/delivery_revision2/resume1/authorization.json
python -B -m scripts.edge_sem.recon.ep9_run run

执行前GPU检查：RTX3050 Laptop，整卡4096MiB，空闲3480MiB；正式worker仍执行自己的资源采样与闸门。最终七类实验仍在显存充足的服务器另建批次；当前限制仅来自本机，不自动启动服务器阶段。



## EP9：显存采样故障修复与恢复登记（2026-11-13）

用户明确要求：“当前的训练是在EP9的任务中吗，如果不是就停止，如果是就修复失败完成EP9”。核对确认当前为 EP9 / E-B，原名60次后匿名60次；本轮按该授权修复并恢复，未切换实验。恢复前已有4份正式成功收据，第5项为原名 reentrancy_node / fold1 / G4R-Api，完成14轮后在下一轮开始前的显存监控检查停止。

已知原因仅为监控没有取得当次有效读数；此前170条成功采样最低185 MiB、最后191 MiB。旧采样器将底层错误只保存在进程内存，失败文件没有保存该列表，因此不能确证为超时，也没有 OOM 证据。查询变慢支持“可能超时”的推测，不作为已证实根因。

修复限于 EdgeSem 的 execution.py、runtime.py、recon/ep9_run.py，冻结 DFG / NodeSem / 原作者代码不改。仅对 nvidia-smi 查询的 TimeoutExpired / CalledProcessError 最多尝试3次，保留原5秒查询超时，间隔0.5/1秒；错误类型、原始异常、stderr及恢复事件即时落盘。格式或GPU身份错误、日志写入错误不重试，连续查询失败停止。监控线程退出后才封存日志，防止后台线程继续写入已封存文件。训练、OOM、非有限值及输入错误仍停止，不自动重跑 fit。

旧 plan/seal、初值和失败产物不变；独立恢复记录在 scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1。显式运行修订绑定两个原计划、仅允许上述3个源码变更、三套回归和旧成功收据。4份成功结果核验后复用；仅已失败的第5项使用新的 attempt_002，从同一封存零步初值重跑50轮，不从中途 best.pt 续训；其余任务按原顺序。原名批60次通过后才启动匿名60次，最后执行分析、两份报告与版本冻结。本轮未授权自动启动其他阶段或推送GitHub。

针对性CPU测试80项已通过，三套完整回归及恢复封存仍在执行，最终状态以 recovery_sampling_v1/cpu_tests、runtime_revision.json 和 pipeline记录为准。本节不宣称120次训练已完成。最终七类实验仍将在显存充足的服务器另建批次，当前显存约束仅来自本机。


## EP9：监控修复验收通过并恢复原批次（2026-11-13）

recovery_sampling_v1 的完整回归保留为失败现场：409项通过，唯一失败是旧EP8测试要求监控包装函数也完全不变。按本轮已授权的监控修复更新该测试边界，训练块、模型构造与所有旧结果校验继续严格比对；修正后相关31项定向检查通过。自动审批曾将第二个CPU验收目录误判为另需授权，补充用户本轮原文和只读证据后已放行，未绕过审批。

最终采用 recovery_sampling_v2。完整CPU回归：{"scripts/edge_sem/tests": 411, "scripts/node_sem/tests": 1353, "scripts/DFG/dfg_v2/tests": 2653}；4份成功fit的收据、权重、预测及指标已复核并复用；冻结源码、旧产物和文档前缀核验通过。独立 runtime_revision.json / seal 绑定新的监控实现与原120个任务，只有失败的第5项登记 attempt_002，从同一零步初值重跑。本地提交后按原名60次→匿名60次执行；不重跑已成功项，不修改模型、初值、图、标签、折或P2训练规则。此处是恢复记录，完整完成以 ep9_v1/pipeline_complete.json、EP9_REPORT.md 和 EDGESEM_REPORT.md 为准。

实际命令：python -B -m scripts.edge_sem.recon.ep9_run tests --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2；seal-recovery 同 --recovery；run 同 --recovery。最终实验仍在显存充足的服务器另建批次，本轮仅本机EP9。


EP9 恢复封存后，本地交付检查因3份冻结源码副本的既有末尾空行、首次失败pytest日志的既有行尾空格而停止（尚未重启GPU）。核对SHA确认归档与原文件完全相同，仅在 ep9_v1/.gitattributes 为这4个精确归档路径登记对应空白例外，保留全部原始字节和失败记录。运行源码、plan/seal、零步初值、4417项回归及4份成功结果的验收均未变化；继续执行同一已批准的 recovery_sampling_v2，不新增训练任务。


EP9 后台恢复已实际进入训练（本地修复提交9ccdc5f2）：recovery_sampling_v2/training_process.json 记录当前主管进程；早先 followup_failure.json 只是Git归档空白检查的已处理历史错误。原名 reentrancy_node/fold1/G4R-Api 的 attempt_002 已完成至少1轮，实测一次 nvidia-smi 5秒 TimeoutExpired 后第2次查询成功，匹配到了新的实时读数，训练继续；证据见 live_recovery_check.json。旧失败的具体底层原因仍不能从历史记录确定，不因本次超时而追认。当前仍为4/120份正式完成结果，其余在原顺序后台执行，未宣称EP9全部完成。


EP9 监控修复已完成真实任务闭环验证：原名重入节点 fold1/G4R-Api 的 attempt_002 跑满50轮并通过完整收据验收，best/last 在 inner_val/outer_test 的重载均逐位一致。该fit记录1次查询超时且成功恢复，无终止采样错误；控制器已自动启动第6次 reentrancy_node/fold1/G3R-TA。此时正式完成5/120，EP9仍在后台继续；证据见 recovery_sampling_v2/recovered_fit_acceptance.json，不把阶段性恢复验收当作EP9全批完成。


## 2026-11-14 EP9 显存采样与加载效率恢复（v3）
用户授权：“修复同时优化训练的时间，不要再出现中途停止的问题”。已完成39/120个正式结果；第40项 access_control_node/fold_3/G4R-A 在6轮后因 nvidia-smi 连续3次5秒超时停止，最后有效空闲694 MiB，无已记录OOM。失败与旧收据完整保留。
新执行修订采用10秒后台查询：TimeoutExpired/CalledProcessError只记录显式监控缺口，轮内检查不调用或等待外部查询；不将上下文读数伪装成训练期间的新观测。监控结果披露缺口、覆盖数及采样周期。设备身份、记录写入、输入、非有限数值与真实CUDA错误仍报错。保持原名60→匿名60的120项矩阵、原初值与P2训练核心。
一次plan加载内共享文件首次SHA核验，复用时及结束时核对inode/大小/mtime/ctime；冻结历史loader在两端核验。checkpoint反序列化仍即时SHA核验。真实两组60项均通过原/新校验：原名24.53→6.62秒，匿名13.88→3.12秒；这是加载环节顺序实测，不宣称整次拟合同比提速。
新运行121项定向测试通过（含3轮CPU数值等价）；NodeSem 1353项与DFG 2653项沿用上一轮通过记录并核验冻结源码未变，明确没有重跑。生产修改仅execution.py、runtime.py、recon/ep9_run.py；构造、binding与完整guarded训练块AST一致，trainer SHA不变。
本轮证据目录：scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/。39个成功结果继续复用，失败项从封存初值进入attempt_002；余81次按原计划后台串行。此记录为恢复准备，实际启动与完成状态以新training_process、pipeline_started/complete和正式收据为准。
最终七类实验将另建显存充足的服务器批次；当前显存限制仅来自本地电脑。

恢复实测补记：首个恢复项 access_control_node/fold_3/G4R-A 的50轮及best/last重载验收均通过，控制器已启动第41项 G4R-Api；目前40/120个正式结果完成。fit函数耗时236.39秒，之前同任务同剖面三个折平均436.34秒，下降45.8%；启动至收据写入295.59秒，原平均524.44秒，下降43.6%（不包含随后控制器验收与下项切换）。不同折/选best次数可能影响耗时，此处是描述性实测，非同折受控重跑。新任务记录24次后台查询、0个监控缺口、0个终止错误。证据：recovery_sampling_v3/live_recovery_acceptance.json。余80项继续后台运行；EP9尚未全部完成。代码提交b1d324fd，恢复证据提交b11e7b11，均未推送。


### EP9：重启中断恢复（2026-11-14）

用户明确要求“启动之前因为重启造成的训练中断”。恢复检查发现原名主批60/60、匿名敏感性批17/60已生成封存收据，共77/120；原后台进程均不存在。匿名 reentrancy_node/fold_5/G3R-TA 的 attempt_001 开始时间早于当前 WSL 启动时间，没有 history.jsonl 或完成收据，也没有 Python 异常文件。该现场完整保留，另增 attempt_001.interruption.json：记录用户报告的重启、启动时间、旧PID、全部现场文件SHA；遥测缺口不当作重启原因的证明。

恢复目录为 scripts/edge_sem/artifacts/ep9_v1/recovery_reboot_20261114T133748Z。新建独立恢复授权与 retry 审批，从原封存零步初值启动 attempt_002；成功的77次不重训，原120次计划仍剩43次。运行代码及配置无变化，复用 recovery_sampling_v3 已验收的异步显存监测和计划加载优化；新目录中的 runtime_revision.json 与 v3 原文件字节完全相同，单独生成路径对应的 seal，并用 resume_authorization.json 绑定本次恢复。旧版本中的39次历史验收仅表示当时的验收范围，本次77份收据先核对收据seal/SHA，完整产物、指标与权重仍由原 controller.verify_one 在复用前逐项验收。

原 plan/seal、初值、图、特征、折、50轮训练、P2选 best 与评分规则均保持不变。不新增算法、执行器、对照或GPU并行；本次为明确授权的外部中断恢复，不设置自动训练重试。最终七类实验仍计划在有充足显存的服务器执行，本机4GiB限制仅影响当前先导批次。


## EP9：E-B 完成与 EdgeSem v1 冻结

本轮按 PROMPTS r18 完成原名60次、匿名60次 P2 正式拟合；只读复用120个基线结果。原名为唯一主终点，匿名只作预登记描述性敏感性分析。H2采用两项配对p的较大者，与封存H1组成两项Holm族；H1原始p约0.1997，仍不显著。

所有初值共享参数逐位核验，A/Api全部初值相同，u/U为零；8项真实fold0零步输出与6项跨视图装配核验通过。训练计算不变；新增 analysis_eb.py 和 recon/ep9_run.py，现有入口增加E-B身份、矩阵核验及显式监控恢复修订。三套CPU回归和全部收据核验见 ep9_v1/cpu_tests 与 cpu_tests_delivery1、cpu_acceptance.json 与 results/summary.json。

结果报告：scripts/edge_sem/EP9_REPORT.md；综合报告：scripts/edge_sem/EDGESEM_REPORT.md；冻结：scripts/edge_sem/artifacts/frozen_schema/schema.json。机制描述只读取best权重，按outer_test目标入边汇总，不把节点/边当作独立实验。原图、标签、折、旧产物及冻结DFG/NodeSem均保持原SHA。

最终七类实验将在显存充足的服务器另建批次；当前限制仅因本机，不自动启动服务器阶段。已批准的交付调整：大于等于1MiB的JSON以确定性gzip副本交付，原文件、SHA、恢复入口完整保留；本地训练继续读取原JSON，plan/seal与计算不变。Windows长命令写入改用base64标准输入，仅为文件传输方式。

采样恢复修订见 ep9_v1/recovery_sampling_v2：原计划不变，已完成4次结果复用，第5次从封存初值重跑；查询失败保存原异常，最多3次查询，持续失败停止；修订后三套回归在 recovery_sampling_v2/cpu_tests。实际恢复命令：python -B -m scripts.edge_sem.recon.ep9_run run --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2；初值 prepare，登记 register，验收 accept，封存 seal，授权 authorize，各在独立记录中。


## 2026-11-14：RTX 5080 全创新整合分支（Codex）

用户要求新建包含所有既有创新的分支。已在独立工作树 /home/zhao/SmartContract/ge-sc-llm-rtx5080 创建 rtx5080-rebuild，以 edge-sem@88cc13a7 为基，合入 DFG v2 最新方案、compile-repair@0e6830ed（CP2.2）和 main 历史；NodeSem 最新远程提交及 DDG v1.1 已在祖先链内。来源完整 SHA、逐文件对象核验和冲突处理见 docs/rtx5080_branch_manifest.json，入口 MIGRATION_5080.md。

原分支保留。main 的两个历史交接正文已完整包含在当前文档中；README 保留当前集成入口，原 auto_version_solc.py 字节保留。没有修改算法或训练计算。compile_repair 子树与其原分支一致；本轮仅完成整合，不表示 5080 环境或从源码到训练已验收，也不自动推进 CP3。外部基础模型按固定版本另行准备，项目权重在新批次重训；原名主视图与匿名对比接口按后续新计划登记。最终服务器实验独立建批次，原本机显存限制不继承为新机器固定规则。


## 2026-11-15：hcg 上游构图包（Claude）

新增根目录包 `hcg/`（入口 `python -m hcg build`，说明见 hcg/README.md），从原始 .sol 为 Dataset A 七类构建合约级/行级图、合约标签和 512 维 tokenizer 特征。七类重建结果在按合约名对齐后与 data/upstream_mando_llm 的作者图逐节点、逐边、逐属性完全一致，合约标签也一致；节点标签采用 Test_code/label_pipeline（2026-10-10）的公开标注政策，七类 annotations_preprocessed 与 label_differences 均逐项复现。作者边名依据 CFG_solidity.py 的边创建位置映射（表在 hcg/cfg/author_schema.py，绑定该文件 SHA-256）。process_graphs、DFG v2、NodeSem、EdgeSem、compile_repair、sco_models 未修改。

删除 scripts/ 下被 hcg 取代的构图脚本和一次性诊断脚本（共 46 个文件）以及 access_control_test、author_label_audit_20261009、reentrancy_ablation 三个实验目录；删除前后全部测试套件的失败集合逐项相同。被引用的 encode_tokenizer_features.py、line_mapping.py、labeling_v2、verify_*_archive.py 保留。下游模块接入新图与其余五类登记为第二阶段，未进行。


## 2026-12-13 | English translation and terminology review

Modified by Codex. This revision translates the following files or updates their references. The original text and historical file hashes remain available in the parent commit. No training was performed. The model architecture, split definitions, labels and reported metrics are unchanged.

- `compile_repair/REPORT_TEMPLATE.md`
- `compile_repair/artifacts/cp2_6c_v1/README.md`
- `compile_repair/artifacts/cp2_6c_v2/README.md`
- `compile_repair/artifacts/cp2_6c_v3/README.md`
- `compile_repair/artifacts/cp2_desc_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v2/README.md`
- `compile_repair/artifacts/cr_store_mando_v3/README.md`
- `compile_repair/artifacts/cr_store_mando_v4/README.md`
- `compile_repair/docs/README.md`
- `compile_repair/pipeline.py`
- `compile_repair/tests/test_core.py`
- `compile_repair/tests/test_pipeline.py`
- `docs/github_archive_prompt8a_2026-10-27.md`
- `docs/github_archive_prompt8b_2026-10-28.md`
- `docs/github_archive_prompt8d_2026-10-29.md`
- `docs/github_archive_prompt8e_2026-10-29.md`
- `docs/github_archive_prompt8f_2026-10-29.md`
- `docs/github_archive_prompt8g_2026-10-30.md`
- `scripts/DFG/DDG_INTEGRATION_ANALYSIS_2026-10-11.md`
- `scripts/DFG/MANDO_LLM_DDG_Code_Design_Guide.md`
- `scripts/DFG/MANDO_LLM_Phase_I_Statement_Level_Data_Dependencies.md`
- `scripts/DFG/dfg_v2/PROMPTS.md`
- `scripts/DFG/experiments/stage_i_diagnostics/modifier_scope.md`
- `scripts/encode_tokenizer_features.py`

The Phase I proposal now has an English filename. The proposal describes intended behavior. Its hypotheses are distinct from subsequent implementation and evaluation results.


## 2026-12-13 | Methodology and label provenance in English

Modified by Codex. This pass preserves the distinction between label reconstruction and alignment with the reference graphs. The source annotations, training data, graph files and numerical results are unchanged. No training was run. The following paths were translated.

- `Test_code/label_pipeline/DESIGN.txt`
- `Test_code/labeling_v3/README.md`
- `scripts/DFG/experiments/README.md`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/README.md`
- `scripts/labeling_v2/README.md`
- `scripts/mando-llm.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.


## 2026-12-13 | English methods and research records

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`a80b6581b30b`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/a80b6581b30ba41ae8e43a03b75ada28b2a3a5be). No model was trained during this revision.

- `MIGRATION_5080.md`
- `compile_repair/CP0_1_REPORT.md`
- `compile_repair/CP0_REPORT.md`
- `compile_repair/CP1_REPORT.md`
- `compile_repair/CP2_REPORT.md`
- `compile_repair/PROGRESS.md`
- `compile_repair/RECON.md`
- `compile_repair/artifacts/cp0_1_compilers_v1/README.md`
- `compile_repair/artifacts/cp0_1_compilers_v1/authorization.json`
- `compile_repair/artifacts/cp0_1_compilers_v2/README.md`
- `compile_repair/artifacts/cp0_1_development_v1/README.md`
- `compile_repair/artifacts/cp0_1_env_v1/README.md`
- `compile_repair/artifacts/cp0_1_env_v1/authorization.json`
- `compile_repair/artifacts/cp0_1_env_v1/baseline.json`
- `compile_repair/artifacts/cp0_1_env_v1/environment_installation_request.json`
- `compile_repair/artifacts/cp0_1_env_v2/README.md`
- `compile_repair/artifacts/cp0_1_env_v2/baseline.json`
- `compile_repair/artifacts/cp0_1_review_v1/README.md`
- `compile_repair/artifacts/cp0_1bc_review_v1/README.md`
- `compile_repair/artifacts/cp0_1c2_review_v1/README.md`
- `compile_repair/artifacts/cp0_compatibility_install_v1/authorization.json`
- `compile_repair/artifacts/cp0_compiler_install_v1/authorization.json`
- `compile_repair/artifacts/cp0_continue_v1/README.md`
- `compile_repair/artifacts/cp0_development_v1/authorization.json`
- `compile_repair/artifacts/cp0_development_v1/metadata_read_authorization.json`
- `compile_repair/artifacts/cp0_review_v1/README.md`
- `compile_repair/artifacts/cp1_1_review_v1/README.md`
- `compile_repair/artifacts/cp1_1_v1/README.md`
- `compile_repair/artifacts/cp1_1_v1/baseline.json`
- `compile_repair/artifacts/cp1_development_v1/README.md`
- `compile_repair/artifacts/cp1_development_v1/baseline.json`
- `compile_repair/artifacts/cp1_historical_v1/README.md`
- `compile_repair/artifacts/cp1_review_v1/README.md`
- `compile_repair/artifacts/cp1_review_v1/verify_cp1_cases.json`
- `compile_repair/artifacts/cp1_sample_v1/README.md`
- `compile_repair/artifacts/cp1_sample_v1/acceptance.jsonl`
- `compile_repair/artifacts/cp1_sample_v1/acceptance_summary.json`
- `compile_repair/artifacts/cp2_1_review_v1/README.md`
- `compile_repair/artifacts/cp2_1_v1/README.md`
- `compile_repair/artifacts/cp2_1_v1/ascending1_acceptance.jsonl`
- `compile_repair/artifacts/cp2_1_v1/ascending2_acceptance.jsonl`
- `compile_repair/artifacts/cp2_1_v1/authorization.json`
- `compile_repair/artifacts/cp2_1_v1/baseline.json`
- `compile_repair/artifacts/cp2_2_v1/README.md`
- `compile_repair/artifacts/cp2_2_v1/authorization.json`
- `compile_repair/artifacts/cp2_2_v1/baseline.json`
- `compile_repair/artifacts/cp2_2_v1/descending_acceptance.jsonl`
- `compile_repair/artifacts/cp2_2_v1/descending_comparison.json`
- `compile_repair/artifacts/cp2_development_v1/README.md`
- `compile_repair/artifacts/cp2_development_v1/ascending1_acceptance.jsonl`
- `compile_repair/artifacts/cp2_development_v1/ascending2_acceptance.jsonl`
- `compile_repair/artifacts/cp2_development_v1/attribution_authorization.json`
- `compile_repair/artifacts/cp2_development_v1/baseline.json`
- `compile_repair/artifacts/cp2_development_v1/cp2_summary.json`
- `compile_repair/artifacts/cp2_review_v1/README.md`
- `compile_repair/artifacts/cr_pre_v1/README.md`
- `compile_repair/artifacts/cr_pre_v2/README.md`
- `compile_repair/artifacts/cr_pre_v2/dappscan_stats.json`
- `compile_repair/docs/DECISIONS.md`
- `compile_repair/docs/HANDOVER.md`
- `scripts/DFG/B1_FIX_2026-10-12.md`
- `scripts/DFG/DDG_INTEGRATION_ANALYSIS_2026-10-11.md`
- `scripts/DFG/IMPLEMENTATION_NOTES.md`
- `scripts/DFG/audit/b1_fix_2026-10-12/before.json`
- `scripts/DFG/audit/handover_entry_2026-10-12.md`
- `scripts/DFG/audit/implementation_after_2026-10-12.json`
- `scripts/DFG/audit/implementation_before_2026-10-12.json`
- `scripts/DFG/audit/review_manifest_2026-10-11.json`
- `scripts/DFG/audit/training_entry_2026-10-12.md`
- `scripts/DFG/dfg_v2/RECON.md`
- `scripts/DFG/dfg_v2/experiment/reporting.py`
- `scripts/DFG/dfg_v2/recon.json`
- `scripts/DFG/dfg_v2/recon_report.py`
- `scripts/DFG/dfg_v2/tests/test_batch.py`
- `scripts/DFG/dfg_v2/tests/test_l1_occurrences.py`
- `scripts/DFG/dfg_v2/tests/test_prompt8e_real_names.py`
- `scripts/DFG/dfg_v2/tests/test_prompt8f_anon_parity.py`
- `scripts/DFG/dfg_v2/tests/test_prompt8g_spelling.py`
- `scripts/DFG/dfg_v2/tests/test_reporting.py`
- `scripts/DFG/dfg_v2/tests/test_review_sheet.py`
- `scripts/DFG/dfg_v2/tests/test_validate_slither.py`
- `scripts/DFG/experiments/FORMAL_EXPERIMENT_REPORT_2026-10-12.md`
- `scripts/DFG/experiments/PAPER_KFOLD_REPORT_2026-10-12.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/manual_dependency_review.csv`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/report.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/manual_dependency_review.csv`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/report.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch_authorization.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/before_tracked.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/legacy_final.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/legacy_tests.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/before_tracked.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/documentation_start_receipt.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/legacy_tests.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/before.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/legacy.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/legacy_frozen.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/user_decisions.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b_v1/before.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b_v1/legacy_final.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b_v1/legacy_preflight.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/BC_final_summary_review/audit.py`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/tests/legacy.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/cache_fix_v1/approval.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/resume_v2/approval.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/protected_after.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/protected_before.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/protected_before.json`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/archive/before.json`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/diagnostic_report.md`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/write_report.py`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/projection/before_targeted.log`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/protected_before.json`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/documentation_final_update.json`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/protected_before.json`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/protected_before.json`
- `scripts/DFG/tests/test_frontend.py`
- `scripts/DFG/tests/test_projection_v11.py`
- `scripts/edge_sem/EDGESEM_REPORT.md`
- `scripts/edge_sem/EP8_REPORT.md`
- `scripts/edge_sem/EP9_REPORT.md`
- `scripts/edge_sem/analysis_ea.py`
- `scripts/edge_sem/analysis_eb.py`
- `scripts/edge_sem/artifacts/ep0d_v1/adjustment_approval.json`
- `scripts/edge_sem/artifacts/ep0e_v1/wildcard_approval.json`
- `scripts/edge_sem/artifacts/ep5_v1/verification_resume1.json`
- `scripts/edge_sem/artifacts/ep6_v1/decisions.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/formal/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/gpu_probes/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/norm_pilot/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/protocol_p2/decisions.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/protocol_p2/registration.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/user_decision.json`
- `scripts/edge_sem/artifacts/ep7_v1/approved_adaptations.json`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep6_common.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/development_checks.json`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep6_common.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep7_original.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/decisions.json`
- `scripts/edge_sem/artifacts/ep8_v1/execution_request.json`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.final.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.py.final.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/approval.json`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/recon__ep8_run.py.final.txt`
- `scripts/edge_sem/artifacts/ep8_v1/primary/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/primary/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/protocol_p2/registration.json`
- `scripts/edge_sem/artifacts/ep8_v1/sensitivity/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/sensitivity/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep6_common.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep7_original.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/decisions.json`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/approval.json`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/tests_proposed.txt`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision2/resume1/authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/primary/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/protocol_p2/registration.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_reboot_20261114T133748Z/resume_authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1/request.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/request.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/request.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runs/reentrancy_node/fold_5/G3R-TA/attempt_001.interruption.json`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/recon/ep6_common.py`
- `scripts/edge_sem/recon/ep7_original.py`
- `scripts/edge_sem/recon/ep8_run.py`
- `scripts/edge_sem/recon/ep9_run.py`
- `scripts/edge_sem/tests/test_ep9_delivery.py`
- `scripts/labeling_v2/history/handover_append.txt`
- `scripts/labeling_v2/history/readme_content.txt`
- `scripts/labeling_v2/history/training_append.txt`
- `scripts/node_sem/NS_P6C2_REPORT.md`
- `scripts/node_sem/NS_P6C_REPORT.md`
- `scripts/node_sem/NS_P7B_REPORT.md`
- `scripts/node_sem/NS_P7C_REPORT.md`
- `scripts/node_sem/NS_P7_REPORT.md`
- `scripts/node_sem/artifacts/batch_NA_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NA_v1/decisions_P5A.json`
- `scripts/node_sem/artifacts/batch_NA_v1/power_check.json`
- `scripts/node_sem/artifacts/batch_NA_v1/runtime_archive/scripts/DFG/dfg_v2/experiment/reporting.py`
- `scripts/node_sem/artifacts/batch_NA_v1/runtime_archive/scripts/DFG/dfg_v2/recon_report.py`
- `scripts/node_sem/artifacts/batch_NA_v1/runtime_archive/scripts/DFG/experiments/audit/ddg_diagnostics_v1/write_report.py`
- `scripts/node_sem/artifacts/batch_NB_v1/analysis_checks/attention_summary.py`
- `scripts/node_sem/artifacts/batch_NB_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NB_v1/execution_decisions.json`
- `scripts/node_sem/artifacts/batch_NB_v1/manual_resume_20261105_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NB_v1/manual_resume_20261105_v1/recovery_common.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/DFG/dfg_v2/experiment/reporting.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/DFG/dfg_v2/recon_report.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/DFG/experiments/audit/ddg_diagnostics_v1/write_report.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/node_sem/reporting.py`
- `scripts/node_sem/artifacts/batch_NC1_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NC1_v1/execution_decisions.json`
- `scripts/node_sem/artifacts/batch_NC1_v1/execution_power_check.json`
- `scripts/node_sem/artifacts/batch_NC2_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NC2_v1/execution_decisions.json`
- `scripts/node_sem/artifacts/batch_NC2_v1/execution_power_check.json`
- `scripts/node_sem/artifacts/facts_v1/accepted_attempt4/precision_summary.json`
- `scripts/node_sem/artifacts/facts_v1/started.json`
- `scripts/node_sem/artifacts/llm_v1/REPORT.md`
- `scripts/node_sem/artifacts/llm_v2/REPORT.md`
- `scripts/node_sem/artifacts/llm_v3/REPORT.md`
- `scripts/node_sem/artifacts/ns_p1_acceptance/decisions.json`
- `scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/approval.json`
- `scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/batch/authorization.json`
- `scripts/node_sem/artifacts/ns_p1b/diagnostic_scope_approval.json`
- `scripts/node_sem/artifacts/ns_p2b/started.json`
- `scripts/node_sem/artifacts/ns_p3/attempt_b2/started.json`
- `scripts/node_sem/artifacts/ns_p3/started.json`
- `scripts/node_sem/artifacts/ns_p3a3/original_tests.xml`
- `scripts/node_sem/artifacts/ns_p6_checks/decisions_verbatim.json`
- `scripts/node_sem/artifacts/ns_p6c/REPORT.md`
- `scripts/node_sem/artifacts/ns_p6c/cpu_parallel_revision/interruption.json`
- `scripts/node_sem/artifacts/ns_p6c/decisions.json`
- `scripts/node_sem/artifacts/ns_p6c/na_checkpoint_note.json`
- `scripts/node_sem/artifacts/ns_p6c2/REPORT.md`
- `scripts/node_sem/artifacts/ns_p6c2/checks/finalizer_before_inventory_fix.py`
- `scripts/node_sem/artifacts/ns_p8a_checks/decisions.json`
- `scripts/node_sem/artifacts/ns_p8a_checks/power_check.json`
- `scripts/node_sem/artifacts/summary_NS_v1/collection_attempt2/decisions.json`
- `scripts/node_sem/artifacts/summary_NS_v1/collection_attempt3/decisions.json`
- `scripts/node_sem/artifacts/summary_NS_v1/decisions.json`
- `scripts/node_sem/offline/test_ctx_budget.py`
- `scripts/node_sem/p6c2_finalize.py`
- `scripts/node_sem/p6c_finalize.py`
- `scripts/node_sem/p6c_finalize_v2.py`
- `scripts/node_sem/p6c_run.py`
- `scripts/node_sem/p7_finalize.py`
- `scripts/node_sem/p7b_finalize.py`
- `scripts/node_sem/p7c_report.py`
- `scripts/node_sem/reporting.py`
- `scripts/node_sem/summary.py`
- `scripts/node_sem/tests/test_llm_inputs.py`
- `scripts/node_sem/tests/test_llm_inputs_v2.py`


## 2026-12-13 | English research histories and specifications

Modified by Codex. This revision translates the following files or shared sections, preserving the sequence of proposals, corrections, acceptance checks and reported results. The histories describe the original experiments. Earlier hashes and byte offsets refer to the source versions. The pip metadata examples use fullwidth Latin letters to retain two-cell display widths where applicable. Translated audit commands and local paths describe past runs and require the corresponding source environment for exact replay. No training was rerun for this documentation update.

English document emitters still run the UTF-8 checks without requiring Chinese characters in the translated output.

- `HANDOVER.md` (shared sections only)
- `compile_repair/PROMPTS.md`
- `compile_repair/artifacts/cp0_1_env_v1/pip_install_report.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution_isolated.json`
- `compile_repair/artifacts/cp0_1_env_v2/final_audit_command.txt`
- `compile_repair/docs/CHANGE_LOG.md`
- `docs/training_changes_2026-10-07.md` (shared sections only)
- `scripts/DFG/audit/HANDOVER.md.before_2026-10-12`
- `scripts/DFG/audit/training_changes_2026-10-07.md.before_2026-10-12`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/stage_B_amendment.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/implementation.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/emit_final_docs.py`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/naming/access_control/0x0be4a987fd8dcbd2fff64ba4131d3a208307f667.sol.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/naming/reentrancy/0x6064997937870a11b97490350dfc68e18685f8b1.sol.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/original_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/worktree_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/OVERALL_CV_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/append_completion_docs.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/render_report.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/H1_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/original_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/render_h1_report.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/worktree_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/E2_E3_COMPLETE_ABLATION_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/H2_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/interpretation.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/render_reports.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/STAGE_I_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/render_report.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/report_sections.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/handover_append.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/training_changes_append.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/change_record.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/handover_record.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/result_record.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/HANDOVER.md.before`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/handover_append.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/training_append.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/formal_20261012_v1/HANDOVER.md.before`
- `scripts/DFG/experiments/audit/formal_20261012_v1/documentation_payload.json`
- `scripts/DFG/experiments/audit/formal_20261012_v1/training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/paper_kfold_v1/HANDOVER.before.bin`
- `scripts/DFG/experiments/audit/paper_kfold_v1/training_changes.before.bin`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/HANDOVER.md.before`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/HANDOVER.md.pre_final_append`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/documentation_final_payload.json`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/training_changes_2026-10-07.md.pre_final_append`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/progress_documentation_payload.json`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/original_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/worktree_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/original_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/worktree_training_changes_2026-10-07.md.before`
- `scripts/edge_sem/EP4_REPORT.md`
- `scripts/edge_sem/EP5_REPORT.md`
- `scripts/edge_sem/EP6_REPORT.md`
- `scripts/edge_sem/EP7_ORIGINAL_REPORT.md`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/HANDOVER.md` (shared sections only)
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/docs/training_changes_2026-10-07.md` (shared sections only)
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/EP6_REPORT.md`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/recon/ep6_report.py`
- `scripts/edge_sem/artifacts/ep7_original_v1/completion_attempt2/report_writer.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep0b_report.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep4_document.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep5_report.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep6_report.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/analysis_input_check_attempt1/analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep0b_report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep4_document.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep5_report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep6_report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.py.after.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.py.before.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/ep8_run.py.before.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/recon__ep8_run.py.after.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep0b_report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep4_document.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep5_report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep6_report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/driver_before_delivery.txt`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/driver_proposed.txt`
- `scripts/edge_sem/artifacts/ep9_v1/preparation_source_initial.txt`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1/before_sources/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/followup_commands.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/before/recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/recon/ep0b_report.py`
- `scripts/edge_sem/recon/ep4_document.py`
- `scripts/edge_sem/recon/ep5_report.py`
- `scripts/edge_sem/recon/ep6_report.py`
- `scripts/edge_sem/recon/report.py`
- `scripts/labeling_v2/history/HANDOVER.md.before`
- `scripts/labeling_v2/history/training_changes_2026-10-07.md.before`
- `scripts/node_sem/NODESEM_REPORT.md`
- `scripts/node_sem/NS_P3B2_REPORT.md`
- `scripts/node_sem/NS_P3B_REPORT.md`
- `scripts/node_sem/NS_P5A_REPORT.md`
- `scripts/node_sem/NS_P6_REPORT.md`
- `scripts/node_sem/NS_P8B_REPORT.md`
- `scripts/node_sem/artifacts/batch_NA_v1/finish_delivery.py`
- `scripts/node_sem/artifacts/batch_NB_v1/analysis_checks/write_final_docs.py`
- `scripts/node_sem/artifacts/batch_NC2_v1/checks/finalize_preparation.py`
- `scripts/node_sem/artifacts/batch_NC2_v1/preparation_report.md`
- `scripts/node_sem/artifacts/ns_p3/attempt_b2/finalize_docs.py`
- `scripts/node_sem/artifacts/ns_p3/finalize_docs.py`
- `scripts/node_sem/artifacts/ns_p4/attempt3/resume2/build_report.py`
- `scripts/node_sem/summary_report.py`


## English research documentation | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/ee7dcfc47bbd98bd26d59ccbba5d28c425127b87).

- `scripts/DFG/AUTHOR_GRAPH_NEXT_STAGE_DESIGN_2026-10-20.md`
- `scripts/DFG/README.md`
- `scripts/DFG/dfg_v2/benchmark_v2/PROMPT8G_README.md`
- `scripts/DFG/experiments/artifacts/buggy18_hgt_llm_comparison_v1/README.md`
- `scripts/DFG/experiments/artifacts/design_code_review_20261021_v1/REVIEW_REPORT.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/REPORT.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/BC_final_summary_review/REVIEW.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F_naming_risk/CAVEAT.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/result_interpretation.md`
- `scripts/DFG/experiments/artifacts/integration_release_v1/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/artifacts/next_step_review_v1/NEXT_STEP_DESIGN.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/guard_extension_v1/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/guard_extension_v1/RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_ddg_recheck_20261020_v1/README.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/readout_attention_v1/RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/github_latest_report.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/STAGE_J_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/STAGE_K_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/readout_diagnostics_v1/DIAGNOSTIC_REPORT.md`
- `scripts/DFG/experiments/artifacts/readout_diagnostics_v1/NEXT_STAGE_DESIGN.md`
- `scripts/DFG/experiments/artifacts/targeted_label_review_v1/TARGETED_LABEL_REVIEW.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D1_FIX_REPORT.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D2_CONTEXT_REVIEW.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D2_LABEL_AMBIGUITY.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D3_STATE_AWARE_DDG_DESIGN.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/README.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/D2_CONTEXT_REVIEW.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/D2_LABEL_AMBIGUITY.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/D3_STATE_AWARE_DDG_DESIGN.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/README.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/ORACLE_REVIEW.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/README.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/STATE_ALIAS_AND_HAVOC_AUDIT.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/STATE_LOCATION_SPEC.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/TWO_PILOT_EXPERIMENT_PLAN.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F0_SUMMARY.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F1_BINDING_CHANGELOG.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F2_LIMITATIONS.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F2_RELATION_SPEC.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F3_E3_READINESS.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F4_MODEL_INTEGRATION.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/ORACLE_SOURCE_REVIEW.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/README.md`
- `scripts/DFG/experiments/e23_pilot/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/e23_pilot/README.md`
- `scripts/DFG/experiments/readout_attention/README.md`
- `scripts/DFG/experiments/readout_diagnostics/README.md`
- `scripts/DFG/experiments/stage_i_diagnostics/CAPABILITIES.md`
- `scripts/DFG/experiments/stage_i_diagnostics/ENTRY_POINTS.md`
- `scripts/DFG/experiments/stage_j_coverage/README.md`
- `scripts/DFG/experiments/stage_k_pilot/README.md`
- `scripts/DFG/integration/README.md`
- `scripts/DFG/state/stage_j/DESIGN_AND_ACCEPTANCE.md`
- `scripts/DFG/state/stage_j/README.md`
- `scripts/DFG/state/stage_k/README.md`
- `scripts/edge_sem/EP7_README.md`
- `scripts/edge_sem/artifacts/ep2_v1/call_fix/REPORT.md`
- `scripts/edge_sem/artifacts/ep6_v1/README.md`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/artifacts/ep6_v1/README.md`
- `scripts/edge_sem/artifacts/ep8_v1/README.md`
- `scripts/edge_sem/artifacts/ep9_v1/README.md`
- `scripts/node_sem/EXPERIMENT_POLICY.md`
- `scripts/node_sem/behavior_coverage.md`


## Additional English methods and results | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/ab96a13304edcc519343e90f26acded7e4e94386).

- `scripts/DFG/dfg_v2/PROMPT6BC_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT6D1_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT6D2_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT6_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B1_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B2_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B3_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B4_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7C_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8A_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8B0_REPORT.md`
- `scripts/edge_sem/EP1_REPORT.md`
- `scripts/edge_sem/EP2_REPORT.md`
- `scripts/edge_sem/EP3_REPORT.md`
- `scripts/edge_sem/EP7_REPORT.md`
- `scripts/node_sem/NS_P1B_REPORT.md`
- `scripts/node_sem/NS_P1_REPORT.md`
- `scripts/node_sem/NS_P2B_REPORT.md`
- `scripts/node_sem/NS_P2_REPORT.md`
- `scripts/node_sem/NS_P3A2_REPORT.md`
- `scripts/node_sem/NS_P3A3_REPORT.md`
- `scripts/node_sem/NS_P3A_REPORT.md`
- `scripts/node_sem/NS_P4B_REPORT.md`
- `scripts/node_sem/NS_P4_REPORT.md`
- `scripts/node_sem/NS_P5_REPORT.md`
- `scripts/node_sem/NS_P6_README.md`
- `scripts/node_sem/NS_P8A_README.md`
- `scripts/node_sem/NS_P8A_REPORT.md`
- `scripts/node_sem/NS_P8B_README.md`
- `scripts/node_sem/artifacts/batch_NA_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/batch_NA_v1/reports/REPORT.md`
- `scripts/node_sem/artifacts/batch_NB_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/batch_NC1_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/batch_NC2_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/ns_p5/handover.template.md`
- `scripts/node_sem/artifacts/ns_p5/progress.template.md`
- `scripts/node_sem/artifacts/summary_NS_v1/README.md`


## English translations of technical specifications and verification reports | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/08bd33a443b7c60fe55f5e9f52d17862715ba012).

- `scripts/DFG/dfg_v2/PROMPT6D_CATEGORY_EXAMPLES.md`
- `scripts/DFG/dfg_v2/PROMPT6D_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8B_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8C_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8D_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8E_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8F_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8G_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8H_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8_REPORT.md`
- `scripts/DFG/dfg_v2/REVIEW_8B_LABELS_AND_LEAKAGE.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/ADE.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/report_fixed.md`
- `scripts/node_sem/RECON.md`
- `scripts/node_sem/artifacts/batch_NC1_v1/final_checks/report_before_finalization.md`
- `scripts/node_sem/artifacts/ns_p5/detail.template.md`
- `scripts/node_sem/artifacts/ns_p5/report.template.md`


## English translations of research histories and compilation studies | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/1399905db8d9be0b047cab0694f326b646922a25).

- `scripts/DFG/dfg_v2/PROGRESS.md`
- `scripts/node_sem/PROGRESS.md`


## English translations of NodeSem and DFG experimental records (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/62b50fecf5617c836a8206b489766f11f3ad6d70).

- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/documentation_draft.json`
- `scripts/node_sem/artifacts/ns_p2b/document_prose.json`
- `scripts/node_sem/artifacts/ns_p2b/document_rewrite.json`
- `scripts/node_sem/artifacts/ns_p2b/document_templates.json`
- `scripts/node_sem/artifacts/ns_p2b/preexisting_document_edits.patch`
- `scripts/node_sem/artifacts/ns_p4/report_sections.json`
- `scripts/node_sem/artifacts/ns_p6_checks/delivery_text.json`
- `scripts/node_sem/artifacts/summary_NS_v1/case_review_notes.json`
- `scripts/node_sem/artifacts/summary_NS_v1/reports/reviewed_cases.csv`
- `scripts/node_sem/artifacts/summary_NS_v1/reports/reviewed_cases.json`


## English translations of EdgeSem protocols and historical records (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. The historical EP0 verification log preserves both the 73-dimensional specification and the separate assertion of length 68 as recorded. Do not interpret those two figures as a single consistent schema. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/2681178cf18fae85d67c2582f40289ed79819863).

- `scripts/edge_sem/PROGRESS.md`
- `scripts/edge_sem/PROMPTS.md`
- `scripts/edge_sem/RECON.md`
- `scripts/edge_sem/artifacts/ep0_v1/execution/final_verification.log`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/PROGRESS.md`


## DFG v2 research protocol | 2026-12-13

Modified by Codex. Translated `scripts/DFG/dfg_v2/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/7070eeba70832120121d61b0f3e4d03136fdec14) for the original text.


## NodeSem research protocol and four input snapshots | 2026-12-13

Modified by Codex. Translated `scripts/node_sem/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NA_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NB_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NC1_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NC2_v1/inputs/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/6a35ad117c668920c8dfdde5222b4882f97c3a71) for the original text.
