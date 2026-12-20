# MANDO-LLM reproduction handover

## 2026-12-20 · Paired N2 identifier ablation

[Runbook and output guide](../stage2_n2_original.md). The independent branch
`stage2-n2-original` keeps C for file classification and C-nofile for line
localization. It preserves the normalized stores, prepares original-name N2 from
the same source spans and refits both conditions. All 70 control configurations
are pinned to the historical fold digests. The schedule is 140 outer jobs,
including 280 graph fits counting inner calibration. There is no teacher loss.

[Verified results and decision](../stage2_n2_original.md#paired-results-and-decision).
All 140 B2R results and 700 prediction tables passed validation. Retaining names
changed D+L file AP by +0.40 pp [−1.62, +2.51] and unexposed within-file AP by
+1.36 pp [+0.04, +2.68]. Front running contributes most of the latter difference.
The crossed locator comparison gave the same number of D+L Top-3 hits under
the normalized file gate. Keep the mixed policy for independent evaluation.
Resume [Step D](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/stage2-n3/docs/stage2_n3.md)
with normalized inputs in both tasks. Keep the worker count and hardware fixed
across comparisons to avoid changes in frozen local scores.

## Step C archive verified · 2026-12-19

Run `cd84443f6fcb5067` is complete. [Published scores and report](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/8f5f9b1f12cffac9e8199009314e21fa17772c3b) match the exported file tree. Both planned screening comparisons failed. Keep C for file classification and keep the separate line ranker unchanged. The [supplementary review](../stage2_file.md#verified-results-and-secondary-analysis) finds that the C-b0 file F1 improvement is concentrated in front running and unchecked low-level calls. Review false positives and missed positives by source before considering further training.

## Step C upload recovery · 2026-12-19

The AutoDL Git client timed out after writing its pack for `cd84443f6fcb5067`. Both subsequent remote probes failed before a new upload started. Use the [API recovery instructions](../stage2_file.md#resume-over-the-github-api) with the existing disk. A branch containing an incomplete README is still in progress. Record the final commit from UPLOAD_OK and check the published report before interpreting the full results. No GPU is needed.

## Step C file results · 2026-12-19

Run `cd84443f6fcb5067` reached FILE_DONE with 105 new folds and 140 verified results according to the training log. D+L file AP changes were −0.55 pp for C-b0 and −0.82 pp for C-dl. Both missed the exploratory screen. The interaction was +0.60 pp. Keep the historical reference pending review of the full report. Use the [Step C publisher](../stage2_file.md#publish-and-inspect) on the completed data disk. Verify the remote commit before treating the results as published.

## Stage 2 Step C on `stage2-file-loss` · 2026-12-19

**Decision.** Retain the two-model system chosen by Step A. Investigate C's file supervision while leaving C-nofile and its ranking fixed. All seven categories have been examined, so the next study is exploratory. [Runbook and verified pull command](../stage2_file.md) · [File protocol](../../semgraph/stage2/protocol_file.json) · [Training changes](training_changes_semgraph_stage2.md).

- Step B completed on view `fa237eb2e50f7439`. H1 gained 2.48 points [0.75, 4.32] with only 3/5 categories positive and failed the prespecified rule. H2 gained 7.23 [5.75, 8.80] with 5/5 positive and remains descriptive. The original DoS replay failure is preserved. The reference comes from the 35 original C folds in the [published validation inventory](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1d6ecaeed00e6e0804e1aac3becd11b7994233f7/reports/validation.json).
- Replaying the seven-category D+L archive gave C file AP 76.49% and DAppSCAN file AP 65.12%. A separate ranking analysis obtained within-file node AP 56.21% at full correction, 58.29% at 20% and 59.09% with inner-selected strength. Keep the difference between these endpoints explicit.
- Run `auto` on the full Step B disk. The first 35 new outer tasks remove direct node BCE. After integrity checks, 70 more isolate the file-source mask and its interaction with node supervision. Skip extra DoS reference fits, localisation retraining, new graph controls, multi-label outputs and teachers. No extra run follows the report.
- The launcher verifies all 140 results before printing `FILE_DONE`. Optional shutdown requires successful verification and an idle GPU. Keep the input directories and original links for any follow-up. No Step C outcome, GPU run or upload of new results is claimed here.

## Stage 2 Step B on `stage2-confirm` · 2026-12-19

Step A run `5bdc8163314105ba` selected C as the file gate and C-nofile as the node ranker. Step B tests the frozen choice on five additional categories. The [runbook](../stage2_confirm.md) covers the exact data dependencies, losses, pull command, resume and separate export. See the [training change record](training_changes_semgraph_stage2.md) and [version 2 protocol](../../semgraph/stage2/protocol_stepB.json).

- **Scope.** Fit 150 confirmatory results, 20 development controls and 20 development replays. Reuse 40 published results. Keep DoS and arithmetic exploratory. Training seed 1, five outer folds, one repeat, original node policy, batch 256 and four graph workers by default. Rewiring seeds 0, 1 and 2 apply only to the edge controls.
- **Review.** The submitted patch applied to `9b51e37c` and passed its seven tests. Independent fixtures exposed ignored inner replay drift, incomplete or non-finite category-negative node exports, unpaired split and rewiring records, and a missing protocol in the staged export. The corrected runner verifies the protocol, archived inputs, both partitions, all node populations and report integrity. The draft power calculation lacks a reproducible shared-group simulation. Treat it as unverified planning information.
- **Evidence.** Stage 2 CPU tests and a synthetic seven-category run exercised the 190 new results, 40 reused results, 5,000 draws and a verified export. The real manifest has 660 candidate D+L records before rankability filtering. No Step B benchmark results were generated, no paid instance was started and no results were published in this review.
- **Next action.** Use the complete data disk from Step A or its clone. Run `auto` once. It checks the seven real stores, the 25 primary cells and rewiring retention before fitting. Wait for `CONFIRM_DONE` and keep `stage2-confirm.log`. Optional shutdown runs only after successful report verification. Publishing is separate.

## Stage 2 split-loss Step A code · 2026-12-18

Branch `stage2-split-loss` starts from [stage2-control at 5bf7474](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/5bf747423288239472a964f24c7d30f2716d80d3). The [runbook](../stage2_split.md) implements an exploratory choice on DoS and arithmetic. Preserve the V2s graph, semantic inputs, category-specific folds, batch 256 and training seed 1. Compare six configurations over 60 outer folds including their inner fits. The additional C-nofile smoke repeat checks numerical drift. No GPU training or public result upload has been performed for this step.

- **Why this run matters.** A replay of the archived follow-up on 881 eligible D+L records reproduced 611 Top-1 hits for C gate plus C-nofile ranking against 545 for C alone. Exactly 743 passed the same gate. The target is a single system that preserves the ranking and the file decisions. Keep the two-model fallback available.
- **Review changes.** Keep the file head fully trained and gate only the encoder gradient. Check mean, LogAvgExp and the file-only comparator against DGL. Keep observed negatives in positive files separate from weak zero labels in target-negative files. Verify node identities from the store, both sets of thresholds, the dedicated detector, inner and outer audits and the matched historical folds. Recheck cached smoke results and all ten detach folds. A failed smoke check blocks resume. An inconclusive completed run returns SPLIT_REVIEW without choosing a model.
- **Verification.** CPU tests covered the routing, solver population, worker budget, paired metrics, tampered tables and export. A synthetic two-category 50-epoch workflow finished all 60 folds. Resume preserved their hashes, the serial and two-worker reports matched byte for byte and a local filtered Git checkout passed the launcher test. Synthetic outcomes have no role in model choice. See [training changes](training_changes_semgraph_stage2.md) for scope and test counts.
- **Next step.** Use the existing AutoDL disk with the joint and control views. Pull both scripts with the [verified commands](../stage2_split.md#autodl) and run `auto` once. It includes preflight, memory budgeting, device parity and smoke. Review the reported time, selected workers, per-fold deviations, decision and result ID. Keep automatic shutdown and publication off by default. Resume with the same command. The exporter verifies without publishing unless explicitly requested.
- **Still open.** Step B remains disabled. Freeze the Step A decision and independent five-category protocol before implementing the run. Include rewire seeds 1 and 2 and sensitivity checks for origin and split-group overlap (310 and 383 of 660 D+L entries respectively). Keep the two exploratory categories separate in the seven-category summary.

## Stage 2 control publication verified · 2026-12-18

GitHub branch `results/b2r-stage2-control-57a9238e22a552b5` now points to [`374b5997`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/374b5997beaeb0ea8a8d85651c53d3ff061fac86). All 57 tracked files matched their Git object IDs. All 56 entries in the [checksum list](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/374b5997beaeb0ea8a8d85651c53d3ff061fac86/SHA256SUMS) passed. The run includes ten new fold results, 40 prediction tables, the filtered training log, the execution record and the [completed report](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/374b5997beaeb0ea8a8d85651c53d3ff061fac86/reports/report.md). The report contains 440 standard comparisons and 20 within-file contrasts.

Recomputation from predictions confirmed that original V2s edges with their attributes ranked vulnerable nodes higher than both the rewired graph and L-full on DAppSCAN plus LLMAV in every category-fold cell. The gains were +3.21 and +2.98 within-file AP points. After excluding records with a split group seen in training, the gains were +3.13 and +3.14 points. See the [training record](training_changes_semgraph_stage2.md) for definitions and limitations. Preserve the existing five-fold runs. Before evaluating the other five categories, fix the primary comparison, decision rule, seeds and separate file-classification baseline. No new training started during this verification.

## Stage 2 structure control completed · 2026-12-18

The operator's terminal reached `CONTROL_FOLDS_DONE` for 10 new folds and `CONTROL_DONE` for `57a9238e22a552b5`. The two development categories and report are complete. No further training is needed to publish them. Use the [verified export and upload steps](../stage2_control.md#publish-the-completed-control). The new results branch was absent when checked. Confirm the remote SHA before recording publication. See the [training record](training_changes_semgraph_stage2.md) for the exploratory finding.

## Stage 2 launcher recovery · 2026-12-18

The A51 terminal reported two GitHub API 403 responses and Raw connection timeouts during bootstrap at `4ce0daa9`. That command exited before starting the trainer. Use the [filtered Git download and launch command](../stage2_control.md#recovery-for-http-403-and-raw-timeouts) on the existing data disk. The verified launcher now reads pinned modules from the checkout and stages them in the existing control cache. A local filtered Git fixture passed CPU preflight with HTTP retrieval disabled. The real instance still needs to confirm launch. Keep model, data, folds, loss, worker policy and output paths as recorded in the [training changes](training_changes_semgraph_stage2.md).

## Stage 2 structure control · 2026-12-18

**Ongoing project practice.** Record every requested change and completed action in both this handover and the [Stage 2 training change record](training_changes_semgraph_stage2.md). Include the reason, affected data or settings, actual verification, outstanding work and the next step. Keep requests distinct from confirmed run status.

- The active experiment branch is `stage2-control`, based on `stage2-followup` at `ff6701f69714e0b8ad90fa20a53a03c14738bd41`. Use the [control runbook](../stage2_control.md) and [updated plan](../semgraph_stage2_plan.md). Earlier sections below describe prior stages.
- The pilot, joint and follow-up used V2s. Keep the same V2s contract store for the paired experiment, and keep the V2s line store for alignment. Defer V3s, teacher work and the five unseen categories. DoS and arithmetic remain exploratory.
- The new arm is C-nofile-rewire with the corrected `rewire-v2` transformation. It freezes loops and repeated pairs, checks per-relation degrees, and audits changed edges on the ranking population. Pair both held-out score tables with C-nofile, verify R admission and cross-fit provenance, and reject missing primary data. The report gives separate differences with no causal percentage. The exporter checks run IDs, fingerprints and log matching.
- The last verified real views are joint `f14b43441340fec3` and follow-up `91c544cd61a12235`. The original C-nofile versus L-full result on D+L within-file node AP was +2.98 points. It motivates testing the graph with equal capacity. C-node is a descriptive local comparator. The earlier fixed-file-decision replay gave 611 versus 545 Top-1 hits among 881 positive records.
- Local validation covered 142 Stage 2 tests and an isolated CPU fixture with ten folds, resume, report rebuild and a checked dry export including its log. The real ten-fold GPU experiment was requested. At code release, its launch and outcome have yet to be verified on AutoDL. Synthetic metrics must stay out of result tables.
- Use the disk holding the two previous auto views and `.n2-ready`. The verified launcher runs CPU checks first, resumes completed folds, and writes under `semgraph-stage2-control-v2/auto`. Confirm ten new folds and `CONTROL_DONE` before interpreting the report. Leave existing results intact. Publication of new predictions requires a separate action.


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

## 2026-10-23 DFG v2 Prompt 0 completed and three documents supplemented (Codex)

- The current development tree is `ge-sc-llm-ddg-v11` on branch `dfg-v2`. The Prompt 0 audit was committed as `085eb86e14f9d13f19a4f6ba937fb3fce279e13b` on top of `29a9b4e`, retaining the existing DDG implementation and experiments. The commit added only inspection scripts and reports. No new v2 algorithm was implemented, Prompt 1 did not begin and no additional training occurred.
- At the user’s explicit request, this round supplemented the present handover, section 38 of `docs/training_changes_2026-10-07.md` (detailed decisions, implementation and verification) and `scripts/DFG/dfg_v2/PROGRESS.md`. Previous text was preserved. The preceding statement that “Prompt 0 does not modify existing documents” described the scope at that time. The authorized additions are now complete, superseding the earlier indication that existing documents remained to be updated. Modified, reviewed and documented by Codex.
- The sole approved design choice is to consistently reuse the existing `state/stage_k/profile.py::SupportedSourceView` and existing version metadata bound to source SHA digests for subsequent v2 work. Unknown versions retain fallback behavior. Do not add state nodes or guess compiler versions. Under the original SourceView, AC contract anchor coverage of 804/922=87.20% triggered a pause. After user approval, coverage reached 872/922=94.58%. R contracts achieved 2360/2369=99.62%. R nodes at 1788/1788 and AC nodes at 403/403 both achieved 100%. Preserve evidence of failure under the original view and leave the original audit JSON failure status intact.
- Inputs comprise the authors’ CFG+CG structure and labels with locally frozen CodeT5p-770m tokenizer IDs. Node tasks use the HCG subset for vulnerable files, distinct from a separate downloaded set of CFG-only graphs. File/node/edge counts were 142/18312/19267 for R contracts, 114/13432/15538 for AC contracts, 71/12036/11710 for R nodes and 57/7710/8840 for AC nodes. All 800/800 sampled tokens matched element by element, with format float32[512]. No LLM encoder was loaded.
- The original scalar control still calls the unmodified `integration.pipeline.build_graph(profile="scalar")` without applying the new view. Supported functions/total source functions across the four tasks were 2035/3404, 2128/3148, 1210/2045 and 1550/1958. Added DATA_DEF_USE edges numbered 3561/4032/1894/2836. New baseline graphs were written exclusively to a new artifact directory, preserving all earlier graphs.
- Prompt 0 regression testing recorded 223 passed, 0 failed and 29 pre-existing deprecation warnings. All 5 audit/summary scripts passed Python 3.7 syntax and overwrite-rejection checks. At the time, SHA digests matched for all 11063 protected tracked files. Only additions to the three documents were permitted this round. The historical protection snapshot remains a record of its original time.
- Nested inner split lists already exist for all four tasks. In-memory regeneration matched frozen contents in 4/4 cases. The proposed v2 protocol uses nested validation. Historical paper_kfold results retain their CV validation designation. The issue of using outer test results for G* selection and adaptation of nested checkpoint binding remain proposals awaiting confirmation. Neither has been implemented. Consult the user before subsequent design changes.
- See `scripts/DFG/dfg_v2/RECON.md`, `recon.json`, `PROGRESS.md` and `scripts/DFG/experiments/artifacts/dfg_v2/recon/` for complete evidence. Prompt 1 is next and has yet to begin.
- **GitHub synchronization pending**. DNS resolution failed when accessing origin from WSL. Windows Git also failed to obtain valid authentication. No remote references were successfully read and no push occurred. The user then explicitly requested, “Hold off on pushing for now and push once the issue is resolved.” Network troubleshooting stopped for this round, leaving only local commits. Synchronization between the local copy and GitHub is unconfirmed. Later, fetch and verify the remote branch, push `dfg-v2` normally and check that both commit SHA digests match. Do not force-push or merge this branch into main or ddg-v1.1-correctness.

### 2026-10-23 Addendum on restoring DFG v2 pushes (Codex)

After the user reauthorized the attempt, Windows Git and the existing WSL `gh auth git-credential` helper completed a fetch and a normal fast-forward push. The origin/dfg-v2 branch advanced from 29a9b4e to e76eec1, including Prompt 0 code in 085eb86 and the three document additions in e76eec1. There was no force-push or rejection by GitHub branch protection or approval policies. The earlier obstacles were WSL DNS resolution failure and Windows Git’s inability to locate the WSL credential helper directly. The WSL DNS issue itself remains unresolved.

The credential helper ran only through temporary configuration for these Git commands. No token was read or printed and no global Git, DNS or proxy settings changed. The earlier “push pending” entry remains as a historical snapshot. P0 and the three document updates have now been uploaded. This status addendum also belongs to the same dfg-v2 branch. Final acceptance requires the local HEAD to match the live ls-remote SHA. Other branches and local experimental binaries remain unchanged. Modified and verified by Codex.


## 2026-10-23 DFG v2 Prompt 1 completed (Codex)

- Work in the ge-sc-llm-ddg-v11 development tree on branch dfg-v2 began at remote revision 1f2a308. The pull --ff-only check confirmed that the branch was current. Only 5 modules and 3 test files were added under dfg_v2. Earlier DDG/HGT/tokenizer components, training scripts, graphs, labels, folds and artifacts were preserved.
- The G0–G3R input → DGL → original node/contract classifier path is operational. Existing edges retain the original reflection behavior. New forward edges are unidirectional. Explicit G3R REV relations are generated only at model input. The env_source type has its own parameters and is excluded from node supervision and contract mean pooling. Label sentinels are never written back to the graph.
- The default mean still uses the original HGT. The optional nonempty_mean diagnostic changes only the denominator across relations. Copied code has source SHA digests. No FunctionType is used. The main forward method is inherited directly.
- The user was consulted and approved replacing the expectation that “legacy DATA_DEF_USE is reflected” with verification of the actual corrected behavior. Earlier code and PROMPTS remained unchanged. The revised PROMPTS now specifies decisions on SupportedSourceView, inner validation selection of G* and nested checkpoints. Implementation is deferred to later stages.
- The new suite passed 65 tests and the original DDG+graph_utils suite passed 223, totaling 288, with 0 failures or skips and 8/29 DGL/NetworkX deprecation warnings, respectively. G0 initial values, RNG and forward outputs for both tasks matched the earlier model exactly. New relations received actual message gradients in HGT. Checks passed for exclusion of auxiliary nodes from supervision and pooling and for graph invariants.
- All 11060 frozen tracked file SHA digests were unchanged. The three documents received append-only updates. Evidence is in artifacts/dfg_v2/prompt1_v1/. See section 39 of training_changes and dfg_v2/PROGRESS.md for details.
- Acceptance was limited to small-graph interface tests on CPU. No training, program analysis, real v2 semantic graph generation or GPU preflight occurred. The original extend_forward was excluded from inference acceptance for new v2 graphs. Work stopped after the local Prompt 1 commit without pushing or starting Prompt 2. Implemented and documented by Codex.


## 2026-10-23 DFG v2 Prompt 1b bidirectional primary profiles completed (Codex)

- The user explicitly selected bidirectionality. The latest Prompt 1b was executed from 0449355, with pull --ff-only confirming synchronization at the outset. Primary profiles now progress from G1R → G2R → G3R. G0 retains the original HCG and G3 remains the forward-only control. Default G1/G2 names were removed without silently changing their meanings. Previous P1 records and artifacts retain their historical interpretation.
- Changes were confined to dfg_v2/__init__.py, model_input.py and the two corresponding test files. REV generation now follows relation configuration rather than checking only for the G3R name. NetworkX stores forward relations only, and model inputs use separate REV canonical relations. ENV_FLOW determines eligibility for env_source. Earlier DDG/HGT/tokenizer components, model forward, supervision/pooling and training code remain unchanged.
- Verified that the original reflection merges directions for same-type WRITES_STATE edges and mixes reflected edges with genuine reverse edges for different types. Explicit v2 REV relations prevent this mixing. The original special case for unidirectional DATA_DEF_USE remains. Checks passed for G0 initialization/RNG/forward equivalence, rejection of invalid inputs, exclusion of auxiliary nodes from supervision and pooling, and new relation gradients.
- New acceptance testing recorded 86 passed and earlier DDG+graph_utils testing recorded 223 passed, totaling 309, with 0 failures or skips and 8/29 pre-existing deprecation warnings. The two-file environment intervention used identical initial values within each profile. G3 environment representations were unaffected by changes at use sites. G3R received usage context without cross-file propagation. This provides no proof of improved F1.
- SHA digests matched for 11072 protected tracked files. The three documents received append-only updates. Evidence is in artifacts/dfg_v2/prompt1b_v1/. See section 40 of training_changes and dfg_v2/PROGRESS.md for detailed design choices, implementation, values, commands and limitations. Fixed tokens do not preclude learning hidden representations. No performance evidence yet supports the claim that “environment features benefit most.”
- Small-graph interfaces were verified on CPU. No new training, real v2 semantic graph construction or GPU/solc acceptance occurred. Prompt 2 did not begin. Under the shared procedure, work stopped after a local commit without pushing. Modified, reviewed and documented by Codex.


## 2026-10-24 DFG v2 Prompt 2 L1 extension completed (Codex)

- Starting from dfg-v2@5526009, pull --ff-only confirmed that the branch was current. Added 7 production modules and 4 test files in v2. The earlier DDG/HGT/tokenizer components, P1/P1b, labels, fixed folds and historical artifacts remain unchanged. No alternative design was introduced. The approved SupportedSourceView was retained.
- L1 supports aggregate local variables/parameters, legacy single-variable var, strong/weak definitions and Stage J restricted modifiers/inheritance. Previously successful functions are retained directly. Only functions that fell back are retried. Projection is exact across different source views. Function-level failures leave no residual facts. All original HCG nodes, attributes and base edges are retained. Only forward DATA_DEF_USE edges are added. G1R adds explicit REV relations at model input.
- Supported function counts across the four tasks changed from 2035→3128/3404 for R contracts, 2128→2791/3148 for AC contracts, 1210→1960/2045 for R nodes and 1550→1856/1958 for AC nodes. Corresponding DDG edge counts changed from 3561→5659, 4032→5713, 1894→3419 and 2836→3889. All solver fields matched for 6923 previously successful within-task function instances. Original facts and edges were retained individually. Modifier fact filtering counts were all 0.
- All four CPU G1R models passed registration with 512-dimensional features intact. Final results were 182 v2 passes + 223 legacy regression passes = 405 passes, 0 failures or skips and 8/29 pre-existing deprecation warnings. SHA digests of 11077 protected files remained unchanged. Only additions were made to the three documents.
- Added a top-level v2 AST adaptation for the subscript forms of delete/prefix update in the actual grammar. The parser remains unchanged. Corrected the recovery route audit for unnamed aggregate declarations. First-round artifacts remain intact. Final graphs and reports reside in artifacts/dfg_v2/l1_build/final_route_audit/. Graph computation digests and projected facts were identical across the two rounds. Only the route evidence changed.
- See section 41 of training_changes and dfg_v2/PROGRESS.md for details. Test, construction, comparison and protection receipts are in artifacts/dfg_v2/prompt2_v1/. The base-variable approximation remains. Reference side effects of ordinary calls are untracked. Complex modifiers, unknown versions, assembly and related cases still trigger fallback. Increased coverage does not imply increased F1.
- No training or solc execution occurred. Prompt 3/L2 and L3 did not begin. Under the shared procedure, work stopped after the local Prompt 2 commit without pushing. Implemented, reviewed and documented by Codex.


## 2026-10-24 DFG v2 Prompt 3 L2 relations through state declarations completed (Codex)

- The starting point was dfg-v2@80afa66681ba46f848472895eae6871957a3c7ec, verified against the same remote commit. Following the latest shared context and Prompt 3, we added 8 production files and 8 test files. The only change to existing code extracted a shared AST shape recognition function in v2/l1_access.py. Earlier DDG, HGT, tokenizer, labels, fixed folds and historical artifacts remain unchanged.
- L2 adds WRITES_STATE (statement → existing state declaration) and READS_STATE (declaration → statement) to the final L1 graphs from Prompt 2 without adding nodes. G2R generates explicit REV relations through the existing adapter. NetworkX stores forward relations only. Local shadowing is handled conservatively across each callable. Binding requires a unique declaration in the same-file C3 hierarchy. Finite storage alias sets are combined by union. No call summaries or interprocedural reaching definitions are computed.
- ProjectionView removes only the version restriction for lexical scope, preserving token consistency after preprocessing and exact AST mapping. Across the four tasks, mappings matched for all 362 file instances previously handled by SourceView. Another 59 state anchors were recovered from 8 files, bringing anchor coverage to 100% for all four tasks. L1 retains the existing view. Rebuilt full L1 graphs and computation fingerprints matched across all four tasks.
- The user explicitly approved stricter push/pop handling. Record both a read and a write only for receivers confirmed to be dynamic arrays or bytes. For methods of the same name on contract objects and for unknown types, record verifiable reads as ordinary calls and audit the reasons for skipping writes. Verify the types of the fields/elements actually accessed and the alias targets beyond the root variable name. Before correction, 2 regression tests failed. After correction, all 72 relevant tests passed.

| Task | Original nodes | WRITES_STATE | READS_STATE | L1 fallback functions with L2 / total | L2 edges from fallback functions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reentrancy contracts | 18312 | 3108 | 4314 | 182/276 | 480 |
| Access control contracts | 13432 | 1609 | 2208 | 224/357 | 707 |
| Reentrancy nodes | 12036 | 2254 | 3070 | 51/85 | 195 |
| Access control nodes | 7710 | 767 | 1091 | 72/102 | 284 |

- All four CPU G2R models passed construction/schema checks with 512-dimensional features preserved. No real-graph forward pass, training, optimizer update or F1 result was obtained. Original node order, attributes, labels, tokens and all original CFG/CG and L1 edges, keys and evidence were preserved. Reads and writes without corresponding nodes were audited and discarded. Unmapped occurrence counts across the four tasks were 219/228/101/93.
- Added 162 tests. All 344 v2 tests + 223 legacy DDG/graph_utils tests = 567 passed, with 0 failures or skips and 8/29 pre-existing deprecation warnings. Using seed=0, we sampled 20 edges per task. Independent Codex source review of all 80 edges (85 occurrences, 5 alias edges) found no specific errors. This review is distinct from expert annotation and solc compilation verification.
- Final graphs and manifest/audit/acceptance/model_schema/edge_sample are in artifacts/dfg_v2/l2_build/. Before-and-after evidence, test logs/XML, projection comparisons and review records are in artifacts/dfg_v2/prompt3_v1/. Later corpus data inadvertently overwrote the top-level source field of the earlier push_pop_review. We preserved the original, wrote a separate corrected audit and rechecked source identity and 70 corpus occurrences. No graph or label changed as a result.
- See section 42 of training_changes for detailed files, choices, commands and limitations. See dfg_v2/PROGRESS.md for complete endpoint source text for 20 edges. L2 provides flow-insensitive connections through base variables. It establishes neither execution reachability, alias precision nor detection gains. L3/Prompt 4, external compilation and training did not begin. Under the shared procedure, work stopped after a local commit without pushing. Implemented, reviewed and documented by Codex.


## 2026-10-24 Prompt 4.0: three L2 correctness revisions and independent reconstruction (Codex)

Under the updated PROMPTS.md (47f3f2c), Prompt 4 part 0 was completed first, preserving the design and deferring L3 files. In state_access.py, struct_field_assignment now visits only the value field to avoid interpreting call option names value/gas as state. In state_binding.py, exact string/bytes types count as legacy local storage references with version evidence. bytes1…bytes32 are excluded. In units.py, try_statement gains an attempt region. Missing HCG nodes count as unmapped without attachment to a function node. Only redundant trailing blank lines were removed from l2.py/projection_view.py/tests/test_l2.py.

The 20 new tests in test_prompt4_zero.py followed verification of the actual grammar. The same tests produced 10 failures/10 passes before correction. Afterward, 126 passed including related existing tests. The final full v2 suite yielded 364 passes and legacy DDG+graph_utils 223, totaling 587, with 0 failures/skips and 8/29 existing deprecation warnings. Coverage includes uncertain versions, explicit memory/calldata, var string/byte references, name fields and receiver reads, separate ownership of try and graph invariants. These were parser/semantic tests only, without solc execution.

All four tasks were rebuilt under artifacts/dfg_v2/l2_build_r1/, preserving the original l2_build/ read-only. Each task had 0 added/deleted edges and 0 changes to edge attributes. Full graph fingerprints matched exactly. Unmapped counts remained 219/228/101/93, alias bindings 45/29/42/29 and WRITES/READS 3108/4314, 1609/2208, 2254/3070 and 767/1091. Regression tests demonstrate coverage of these counterexamples. The actual graphs in this batch encountered no cases changing projection results. Identical graphs alone do not invalidate the fixes.

Subsequent L3 and G2R work will use l2_build_r1/. L1 was not rerun because the modified units/state_binding/state_access modules fall outside the L1 import path. SHA digests of l1*.py and earlier dependencies remained unchanged and EOF cleanup had no computational effect. Only the manifest and SHA of the final P2 L1 inputs were verified, preserving them without overwriting. Original labels/tokens, CFG/CG, HGT and training logic remained intact.

Executed commands (environment as in §4.1):
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_build --output scripts/DFG/experiments/artifacts/dfg_v2/l2_build_r1
~~~
Outputs already exist and must not be overwritten. Evidence in artifacts/dfg_v2/prompt4_v1/p4zero/ includes grammar_probe, before/after, full regression logs/XML, rebuild.log and per-task comparison.json files with empty edge-difference evidence lists. This phase received a separate local “Prompt 4.0” commit before implementation of parts 1–5. No push or training occurred. AI responsible for implementation, review and documentation: Codex.


## 2026-10-24 Prompt 4 L3 implementation in progress: decision pending on a verified AST adaptation need (Codex)

Phase 4.0 was committed as 71f19dc. Subsequent implementation remains uncommitted and formal L3 outputs are unsealed. Added env.py/tokens.py/l3.py/l3_build.py/l3_forward.py and test_env.py/test_tokens.py/test_l3.py/test_l3_build.py. Completed 14 keys/18 spellings, lexical shadowing and explicit import aliases, separate auxiliary-node augmentation, frozen offline token encoding, chained L2 binding and an isolated CPU forward acceptance entry point. HGT, original tokenizer logic, training scripts and original graph labels remain unchanged.

Independent targeted tests passed for env (63), tokens (42) and archive/forward guards (24). L3 integration had 23 passes excluding the pending counterexample below (1 explicitly deselected, precluding a full-suite pass). Offline token samples from the original reentrancy contract graph matched bitwise in 20/20 cases. Another 5 initial integration tests failed because the shared synthetic positive fixture lacked category. Only the new fixture schema was completed. Actual labels, models and assertion strength were preserved. Four-task graph construction for real L3 inputs and 8 CPU forward passes remain pending. No training occurred.

Blocking counterexample: the actual grammar parses msg.gas + gasleft() as call_expression(function=binary_expression(...,gasleft)). The outermost member object in this.balance + address(this).balance can also be a binary_expression. Restricting recognition to a bare function/direct object as documented misses valid forms. The complete 20-case probe is in prompt4_v1/env/call_precedence_probe.json. The failing assertion in test_spellings_merge_per_file_and_edge_not_per_occurrence was preserved without rewriting source or deleting tests.

An asynchronous question requested user approval for restricted AST suffix adaptation. Recover known ENV calls/members only via confirmed unparenthesized binary right operands or unary arguments, retaining shadowing checks. Never cross explicit computation parentheses or change the grammar, source, HCG or model. This exceeds the literal AST matching rules and awaits the user’s required approval for alternatives. The alternative is to keep those rules and document the missed forms. After a reply, continue tests, real graph acceptance, detailed documentation and the second Prompt 4 commit. See prompt4_v1/pending_decision.json for status. AI responsible for implementation and documentation: Codex.


## 2026-10-24 DFG v2 Prompt 4 L3 completion addendum (Codex)

- Part 0 was committed separately as 71f19dc. The corresponding pending-decision record in section 44 was preserved. The user approved a restricted AST suffix adaptation limited to confirmed binary.right/unary.argument cases, preserving shadowing and explicit compound parenthesis boundaries. Auditable original/leaf spans were added. The same 84 tests went from 13 failures to all passing.
- Added env.py, tokens.py, l3.py, l3_build.py, l3_forward.py and 4 test files. The 14 keys/18 spellings are consolidated into env_source nodes per file. ENV_FLOW connects only to exactly projected original Unit nodes. The model adapter generates REV relations. Original nodes, labels/tokens and CFG/CG/L1/L2 are intact. Auxiliary nodes are excluded from supervision and pooling. Offline re-encoding with the fixed tokenizer produced bitwise matches for 80/80 cases.

| Task | Files | Original nodes | env nodes | ENV_FLOW | Unmapped occurrences | L1 fallback functions with ENV/total fallbacks | ENV edges from fallbacks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reentrancy, contract | 142 | 18312 | 298 | 3857 | 288 | 56/276 | 108 |
| Access control, contract | 114 | 13432 | 261 | 2536 | 314 | 97/357 | 160 |
| Reentrancy, node | 71 | 12036 | 187 | 3200 | 126 | 26/85 | 42 |
| Access control, node | 57 | 7710 | 182 | 1948 | 121 | 37/102 | 58 |

- All 8 CPU eval/no_grad forward passes across the four tasks produced finite results. In G3, cross-file differences for the same key were 0 at every layer. G3R did receive usage context. This does not establish improved detection F1. Some distinct neighborhoods still yielded equal representations within a tolerance of 1e-6. Pairwise records and static explanations are available. Unconfirmed causes remain explicit, without claiming that all cases are explained.
- Final results were 538 v2 + 223 legacy DDG/graph_utils = 761 passed, with 0 failures or skips and 8/29 pre-existing deprecation warnings. Independent acceptance checks passed for 365 runtime SHA digests, L2/L1 binding, invariants, source evidence for 80 edges/84 occurrences and 8 forward receipts. The 11095 protected files and historical document prefixes remained unchanged.
- Final graphs reside in artifacts/dfg_v2/l3_build/ and L2 inputs in l2_build_r1/. Acceptance, approvals, tests before and after changes and read-only static review are in prompt4_v1/. See section 45 of training_changes for detailed choices and commands. PROGRESS includes 20 samples per task, totaling 80.
- Only Prompt 4 was completed this round. No training, F1 computation, GPU testing or solc execution occurred, and Prompt 5 did not begin. Under the shared requirements, work stopped after a local commit without pushing. Implemented, reviewed and documented by Codex.


## 2026-10-25 DFG v2 Prompt 5.0 completed (Codex)

Added attention_probe/grammar_shape_audit and two test files. Earlier analyzers, HGT, features, graphs, labels and training logic remain unchanged. All 8 layer recomputation errors across four CPU diagnostics were 0. All 1070 historical observation pairs were reproduced. First-layer attention across multiple neighbors was highly concentrated. The second layer showed no comparable saturation. For 731 pairs, the differences were nonzero but within the 1e-6 tolerance. Exact identity due to one-hot attention cannot be attributed to all pairs. No additional G0 measurements were made. Grammar checks covered 384 file instances. Counts of absorbed push/pop and expression user_defined_type candidates were both 0. No analyzer revision blocked progress. The new auditor now checks whitespace prefixes and metadata assets. Final evidence is in prompt5_v1/grammar_shape_audit_r1/ and attention_probe/.

The user approved two subsequent adjustments — “load the manifest once and call each layer once to reuse the graph” and “test generality across 5/10 folds with 20 synthetic identities.” Actual folds and the earlier parser remain unchanged. See section 46 of training_changes for detailed choices, metrics and limitations, and the current PROGRESS entry for test results. As requested, first commit Prompt 5.0 locally, then continue with the unified entry point. No push, training or solc execution occurred. Modified by Codex.


Final verification: v2 597 passed (8 existing warnings), legacy DDG/graph_utils 223 passed (29 existing warnings); 820 passed, 0 failed/skipped. Grammar targeted 42 passed, attention targeted 17 passed. Logs: prompt5_v1/phase0_final_v2.log and phase0_final_legacy.log. All 11114 protected tracked file SHAs and all three original document prefixes verified unchanged. Grammar r1 task JSON SHAs equal the prior scan; only audit input guards improved.


## 2026-10-25 DFG v2 Prompt 5 unified entry point completed (Codex)

- Added pipeline, tasks/inputs, store/cli, EXTENDING and tests. Earlier L1/L2/L3, HGT, tokenizer, labels, folds and training code remain unchanged. Implemented both approved choices. Load sources once per task and call each layer once for reuse. Verify the original 5/10-fold procedures with 20 synthetic identities. Also pinned source_metadata references and preserved original version evidence.
- Full and computation fingerprints for all 12 new graphs across four tasks matched historical artifacts. All 4 original F0 file references were preserved. Removing auxiliary nodes from F3 reproduced F2 in 4/4 cases. The new store registers 16 graph entries and 20 model schemas. All 384 source instances were available. Original labels, tokens and folds remained unchanged.
- Final results were 699 v2 + 223 legacy regressions = 922 passed, 0 failures or skips and 8/29 pre-existing deprecation warnings. The three new targeted groups comprised 43/31/28 tests. Real graph construction involved only 20 CPU schema constructions without training. F0 directly references the original paths/SHA digests. G3/G3R share F3. REV relations appear only in the adapter.
- Artifacts reside in inputs/ and graphs_v1/. Acceptance logs and comparisons against 12 historical graphs are in prompt5_v1/. Use the new store in subsequent steps. The verify operation checks data and schemas, allowing unrelated code additions. The runtime must match during build. See section 47 of training_changes and PROGRESS for detailed choices and actual commands. Committed locally as requested without pushing or executing the next prompt. Modified by Codex.


Final acceptance: cli build exited 0; independent cli verify exited 0 (16 graph entries, 20 recorded schemas, 0 verification HGT constructions/forwards). Actual runtime SHA map still matches build-time; original 11114 protected files and historical document prefixes verified unchanged. Proof: prompt5_v1/final_acceptance.json.


## 2026-10-25 DFG v2 Prompt 6 correctness validation completed (Codex)

- As requested, 20 sets of handwritten oracle sources and expectations were sealed first (commit aded502). Then oracle_check, validate_slither, review_sheet, score_review and tests were added (commit f80073f). L1/L2/L3, HGT, tokenizer, graphs, labels and training code remained unchanged. SHA digests for 11128 protected files and three historical document prefixes were preserved.
- The user approved tuple verification using existing statement nodes. Check definition → tuple → use, declaration identities and prohibited edges. Element-wise value flow inside tuples remains explicitly unverified. No nodes were added or analyzers changed. Section 48 of training_changes documents this choice in detail.
- All 20 oracle cases ran, and 17 matched the sealed expectations exactly. The 8 discrepancies were individually classified as 7 expectation issues and 1 gap in L1 implementation coverage. The for update already has a separate HCG node. The actual spelling of gasleft is gasleft(). The genuine gap is a struct_expression in call{value: x} that triggers function-level L1 fallback and misses the read of x. Original functions and graphs remain intact without partial DDG remnants. The issue was deferred to Prompt 6b. Original expectations were preserved.
- Results were 765 v2 tests + 223 legacy DDG/graph_utils tests = 988 passed, 0 failures or skips and 8/29 pre-existing deprecation warnings. Passing tests establish neither complete oracle agreement nor full verification of Solidity semantics.
- The blank manual review form is scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv. It covers 15 files each for R/AC and 512 edges in total. Fill in only verdict (correct/wrong/unsure) and note. Preserve all other columns, ordering and row count. The blank form, provenance and seal were saved. AI supplied no judgments.
- Slither was available, but no offline solc was approved, and some manifests lacked exact versions. All R 142/AC 114 files were explicitly skipped. No compilation, download or installation occurred. The L1 external comparison provides evidence only for projected endpoints. No claim of complete event-level recall is made.
- See scripts/DFG/dfg_v2/PROMPT6_REPORT.md for detailed conclusions. Audit artifacts reside in artifacts/dfg_v2/prompt6_v1/. PowerShell pipeline encoding affected Chinese paragraphs added this round. They were rewritten in UTF-8, and historical prefixes were verified unchanged. Only local commits in three stages were made. No push, training or work on Prompt 6b/7/8 occurred. Implemented, reviewed and documented by Codex.


## 2026-10-25 DFG v2 Prompt 6b completed (Codex)

- Changes were limited to call options and user-approved new_expression type name handling in v2 ExtendedAccessExtractor.reads. The original analyzer/HGT/tokenizer/labels/folds remained unchanged. The fix was committed as f270ed6 and the audit and updated classifications as c09bbbc.
- Rebuilds for four tasks passed verify and the full store_diff_r2 comparison. Reentrancy contracts/nodes and access control contracts/nodes recovered 7/4/6/3 functions, respectively, adding 51/50/60/34 DATA_DEF_USE edges. Earlier edges lost totaled 0. L2/L3, nodes, labels and tokens were preserved. All actual recoveries came from new_expression, precluding attribution of all gains to call option syntax.
- Both acceptance adjustments received prior user approval. Only renumbering of ddg_fact_indices was allowed, with identical resolved facts record by record. Functions still falling back with no facts or remnants could progress to a later fallback reason, reported separately. Each R task had 3 such changes, excluded from recovery counts. Other attributes and identities were checked strictly.
- All 512 edges in the original review_v1 retained their semantics. Only references were renumbered in 76 rows. The 111 added contract-task edges fall outside the earlier sample. The manual form is still blank. Scoring is bound to the new store via --equivalence. No precision claim can be based on the blank form.
- Oracle agreement reached 18/20. Case 16_call_option_fields was corrected. The remaining 7 discrepancies still reflect original expectation issues. CLASSIFICATIONS_v2 binds the corrective commit. The original Oracle/CLASSIFICATIONS remain unchanged. Final joint regression results were 886 v2 + 223 legacy = 1109 passed, with 8/29 pre-existing warnings.
- The subsequent entry point is scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json. Sealing the first graphs_v2 failed because the runtime scan included a temporary .py file. The original was preserved. An independent r1 rebuild from the same inputs matched digests for 387 runtime files. Do not use the failed directory or overwrite graphs_v1.
- See section 49 of training_changes and PROGRESS for detailed choices, commands and SHA digests. SHA digests remained unchanged for 11,172 originally tracked files outside the authorized change scope. No training or push occurred. Implemented, reviewed and documented by Codex.


## 2026-10-25 DFG v2 Prompt 6c comparison with actual Slither completed (Codex)

- The user explicitly authorized installing/downloading solc, superseding the template’s “installation by the user only” restriction. Added solc-select 1.0.4 and pycryptodome 3.20.0 while preserving earlier package versions. Verified SHA256/Keccak and version for each of 26 compilers. The global solc version remained unchanged. Source version provenance comprised 43 metadata, 207 pragma_derived and 6 fallback_default cases. The last category was reported separately with user approval. Compilation failure did not trigger any version change.
- Added l1_occurrences.py and two test files, and extended validate_slither.py. Read-only reuse of the actual L1 analysis routes exports unprojected event sets. Entry initialization, fallback, inheritance context and declaration identity are traceable. No partial P/R is reported for files that cannot be mapped in full. L2/L3, graphs, labels, HGT and training remained unchanged.
- Of 256 files, 239 were comparable, 11 failed solc compilation and 6 were incomparable because older compiler CFGs lacked filenames. Slither analysis failures, unknown cases and tool skips were all 0. Reentrancy L1 P/R=72.946%/88.961%, L2=98.902%/86.946%. Access control L1=60.526%/87.871%, L2=98.299%/85.417%. These measure agreement between read/write event sets. They do not measure vulnerability F1 or DDG edge recall.
- Most L1 extra events were entry DEF events without counterparts in the Slither set. Most missing events arose from retained fallback functions. Recall within supported functions of 99.573%/99.646% is diagnostic only. The primary denominator remains unchanged. Verified one L2 initialization scope discrepancy and two multiline position discrepancies (the edges actually exist). Other discrepancies await individual manual adjudication.
- Implementation commit 7918427. Final results were 886 v2 + 223 legacy regressions = 1109 passes, 0 failures or skips and 8/29 pre-existing deprecation warnings. The other 11,172 originally tracked files and historical document prefixes were unchanged. Full results and seals are in prompt6c_v1/slither_full/, with independent review in result_review.json. Large reports and compilers remain local and outside ordinary Git commits.
- See section 50 of training_changes, PROGRESS and PROMPT6BC_REPORT.md for detailed records. The current usable graph store remains graphs_v2_r1/store.json. The 512-edge manual review form is blank, and oracle examples have yet to undergo compilation verification. No Prompt 7/8 work, model training or push occurred. Implemented, reviewed and documented by Codex.


## 2026-10-25 DFG v2 Prompt 6d completed (Codex)

- First verified the updated documentation, dfg-v2/f14194b, the earlier store and the 6c seal. Added slither_align/slither_mapping/slither_review/review_supplement and tests. The sole analyzer change covered reads of direct call_argument nodes in new_expression. This shape occurred 0 times across all four tasks. No 6b rerun or DDG extension occurred.
- Corrected IR event merging, internal Slither scope renaming, premature matching of entry events and delete classification in the comparator. Preserved v1/v2/v3. All 13,857 final discrepancies were classified mechanically. A fixed seed of 0 sampled 172 of 773 other cases. Individual checks found no v2_defect within the supported scope. This cannot establish correctness of the entire DDG. Original 6c metrics are unchanged. The new span P/R is unrelated to vulnerability F1.
- Across 6 files lacking filename, only 76 of 254 nodes matched exactly, 98 lacked independent text and 80 had unequal text. All failed the whole-file threshold and remain not_comparable. The 111 new edges were exported to review_v1b (51/60). All manual verdict/note fields are empty. No manual precision was reported.
- The temporary cli build succeeded. Full and computation fingerprints for the 12 augmented graphs across four tasks matched graphs_v2_r1. File SHA digests matched for 16 graph entries. All 4 F0 references and 20 schemas remained unchanged. Only temporary duplicate graphs generated this round (approximately 0.84 GB) were deleted. Comparison evidence and logs were retained. Original graphs, labels, tokens and CFG/CG/HGT/training code were preserved. The graphs_v2_r1 store remains the input for Prompt 7/8.
- Final results were 970 v2 + 223 legacy DDG/graph_utils = 1193 passed, 0 failures or skips and 8/29 pre-existing deprecation warnings. See section 51 of training_changes, PROMPT6D_REPORT.md and PROMPT6D_CATEGORY_EXAMPLES.md for detailed choices, commands, all classifications and evidence.
- Execution deviations were recorded in full. Auxiliary review exceeded scope by invoking Slither in read-only mode 3 times across 2 files. It stopped upon discovery. These results were excluded from formal statistics. There were no installations, downloads or sample changes. Initial judgments on another 5 modifier cases were withdrawn. Sealed artifacts remained unchanged.
- This round stopped at 6d. There was no training, work on Prompt 7/8 or push. Implemented, reviewed and documented by Codex.


## 2026-10-25 DFG v2 Prompt 6d.1 completed (Codex)

- Reviewed updated §4.1/6d.1 and confirmed the latest revision via pull --ff-only. Reused 6b. Only verification tools changed. The analyzer, pipeline, HGT, tokenizer, graphs, labels, splits and training remained unchanged. Added slither_units, slither_patterns, slither_conventions and six handwritten examples/tests. Extended slither_align and slither_review.
- L2 now counts (Unit, variable, READ/WRITE). R candidates fell from 7658→7485 and FP from 290→117. AC candidates fell from 3994→3863 and FP from 192→61. Matches and FN were unchanged. Removing duplicate FP in already matched Units eliminated 135/120 cases, totaling 255. The net reduction of 304 FP also includes consolidation of 49 duplicates within unmatched alias Units. L1 is unchanged. Metrics measure event agreement rather than vulnerability F1.
- The original 773 other events comprised 255 resolved duplicates, 517 covered by new predicates and 1 unexplained rubixi state loop. All predicate checks passed for 5 examples in each of five categories. Reclassification of the previous 172 plus the remaining 1 and 25 new cases yielded 198 review records, comprising 60 artifact, 50 scope, 72 convention and 16 unclear with 0 confirmed v2_defect. The 16 unclear entries correspond to 15 identities. All 76 additional binding differences mapped from state_name_ambiguous to scope_limit. None involved actual state loss through inheritance fallback.
- Existing trusted solc 0.5.11 ran 6 handwritten files, with 6/6 successful. No Slither reruns on the actual corpus or downloads occurred. Evidence for local scalar loop Phi differs from that for L2 state loops. Memory probes cannot establish storage/reference behavior. The 241 state member-chain write_base_read cases still lack corresponding minimal mechanism evidence and cannot all be classified as convention.
- Final results were 1075 v2 + 223 legacy = 1298 passes, 0 failures or skips and 8/29 existing warnings. Logs preserve intermediate escaping/integration errors, Unit span classification revisions and input SHA binding revisions. Prior reports remain intact. Final alignment_v4_r2, review_r2, binding_review and final_acceptance reside under prompt6d1_v1/.
- Graphs remain graphs_v2_r1. Of 13553 differences, 203 received individual review and 13350 lack individual semantic assessment. Of 517 cases covered by new predicates, 391 were not individually reviewed. Having 0 unexamined other events does not establish correctness across all differences. The review gate remains unresolved_analyst_findings. Original human review sheets for 512/111 edges are blank. No training or progression to 6e, 7 or 8 occurred. See training_changes §52 and PROMPT6D1_REPORT.md. Implementation, review and documentation by Codex (AI).


## 2026-10-25 DFG v2 Prompt 6d.2 final verification (Codex)

Modified and reviewed by Codex. Starting point 95775d3 on branch dfg-v2. Additions were limited to verification tools, tests and records. The original analyzer, HGT, graphs, features, labels and folds were preserved. See training_changes §53 and dfg_v2/PROMPT6D2_REPORT.md for detailed choices, attempts and commands.

The final gate status was passed_with_bounded_FN_residuals. All predicates held for the fixed random sample of 242 cases across 28 nonempty groups. Of these groups, 25 were accepted and 3 had residual discrepancies. The full set still contained 10 FNs (9 aggregate loop + 1 rubixi). Additional user-approved conditions confirmed no missed actual body writes, no definition overwrites/KILL and no contamination of existing dependencies within the current abstraction. The mechanisms remain incompletely understood. **graphs_v2_r1/store.json is the definitive graph store for Prompt 7/8**, SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4.

All 178 alias FPs were READ events, with 0 multiple-root FPs. The 4 FNs reflected conservative treatment of same-name locals within a callable. Exhaustive identity/shape checks covered bare 342, initializer 771, fallback 2402 and aggregate 25. Two additional shape probe versions were approved. Of 16 attempts, 13 succeeded and 3 failed on syntax. Failures were preserved and only failed items were retried. No corpus recompilation or installation occurred. Earlier classifications and the 512/111 manual review forms were unchanged.

All 1159 v2 + 223 legacy = 1382 tests passed, with 0 failures or skips. Read-only verification passed for 16 graphs and 20 schemas. Added 7 verification .py files, 5 tests, 9 fixtures and a report. The three documents received append-only updates. Runtime artifacts reside in prompt6d2_v1 in WSL. Commit code and reports locally without automatically pushing or starting training or Prompt 7.


## 2026-10-26 DFG v2 Prompt 7 integration passed, GPU acceptance blocked by memory limits (Codex)

Modified, reviewed and documented by Codex. Added dfg_v2/experiment/ and 5 test files while retaining earlier implementations. The new dfg-v2-nested protocol uses inner_train for supervision, inner_val for early stopping and strict-minimum best selection, and outer_test for scoring after training. Forward passes use the full fixed graph. Exclude env_source from supervision, pooling and metrics. The implementation supports identity verification of seals, initial values, actual checkpoints and original-node predictions, reuse of successful results and explicit retry after failure.

The user approved two choices. Align shared G0 parameters exactly and use each profile’s original Xavier bounds for new relations. Report short 3-epoch checks separately for the original/new implementations on CPU and GPU, first requiring G3R to pass the memory threshold. See training_changes §54, PROGRESS and PROMPT7_REPORT.md.

All 1495 tests passed (1272 v2 + 223 legacy), with 0 failures or skips. On the actual R contract fold 0, the two CPU engines had a maximum train/val loss difference of 0 over three epochs. Verification passed for 4 tasks, 16 graphs and 20 schemas. The final graphs remain graphs_v2_r1.

The 8-job plan is sealed in artifacts/dfg_v2/prompt7_v1/pilot. The first R contract G3R run stopped after epoch 1 because minimum free memory was 12 MiB < 100 (allocated 3299.85/reserved 3536 MiB, no OOM). Results were 0/8 successes, 1 failure and 0 retries. The partial best checkpoint and failure/resource records were preserved. The remaining 7 jobs, historical GPU comparison and full GPU acceptance were not run. Do not report improved F1 or proceed to Prompt 8. No model, graph or hyperparameter changes occurred. There was no automatic switch to CPU, configuration reduction or closure of other programs.

Support for the template’s allocator approach on legacy torch 1.8.1 remains unconfirmed. The current probe already runs in a separate process. Await the user’s decision on resource measures before explicitly rerunning the failed fit. Commit code and records locally, retain raw runtime artifacts in WSL and do not push automatically.


## 2026-10-26 DFG v2 Prompt 7b — integration complete, CPU numerical verification failed (Codex)

Implementation, review and documentation by Codex (AI). Starting at 60aa23e, added a shared K/Q/V layer and nonempty_mean variant. The default remains original. The model, plan, initialization, checkpoint/result now carry layer_impl. Cross-implementation restores are rejected. Prior HGT, DDG, tokenizer, graphs, labels, folds and numerical optimizer rules are unchanged.

The user approved tensor-scale relative gradients with additional elementwise reporting. After the purely relative criterion failed on near-zero small-graph gradients, an absolute tolerance of 1e-8 was added. Bitwise forward agreement and the 1e-6 CPU three-epoch loss threshold remain unchanged. The 94 new tests are included in 1366 v2 + 223 legacy = 1589 passes, 0 failures or skips and 8/29 existing warnings.

Four actual mean CPU groups passed forward and gradient checks. All three-epoch loss differences exceeded 1e-6. R/G0/nonempty_mean matched in the forward pass, but one query weight gradient differed by 1.593e-8, exceeding the allowed 1.023e-8 and halting execution. In total, 5 static groups and 4 pairs/8 three-epoch CPU diagnostics ran (24 epochs). The final group and nonempty trajectories remained pending. CPU best/last reloads matched. These diagnostics do not count toward the 8 GPU pilots.

No mixing of AC/G0 initializations, supervision or optimizer settings was found. The evidence is consistent with backward accumulation and Adam amplification, but without stepwise trajectories the sole cause remains unconfirmed. GPU diagnostics totaled 0 and pilots 0/8. No new pilot plan was sealed. The previous P7 failure remains unchanged. GPU memory issues remain unresolved and Prompt 8 has not started.

See PROMPT7B_REPORT.md and training_changes §55. Artifacts under prompt7b_v1 remain in WSL. The 11061 tracked files outside the frozen scope matched by SHA. Checks passed on 4 fixed tasks and 16 graphs. Three historical documents received append-only updates. Code and reports were committed locally without automatic push.


## 2026-10-26 DFG v2 Prompt 7b.1 stopped at strict float64 preflight (modified by Codex)

Added an isolated numerical acceptance entry point and 27 tests at dfg-v2@c079e3a. The original HGT/shared layer, trainer, optimizer, features, graphs, labels and folds were preserved. DGL supports float64, and small-graph forward outputs matched bitwise. However, the near-zero key bias residual showed a relative difference of 0.13316>1e-10 (absolute difference 2.76e-18), failing strict acceptance. Thresholds were retained. No real-graph fit, GPU run or 8-run pilot began.

The missing-relation negative control was detectable. Forward differences for the two reducers were 0.0695/0.1032, with 9 non-bias gradient failures each. The 27 new tests passed. Overall, 1393 v2 + 223 legacy = 1616 tests passed. Numerical threshold failure and successful tool tests were recorded separately. SHA digests of 11251 earlier tracked files and 164 files in the previous batch remained unchanged. Earlier documents received append-only updates. The initial diagnostic injection shape error and correction logs were retained. Key assertions remained unchanged.

See scripts/DFG/dfg_v2/PROMPT7B1_REPORT.md, PROGRESS.md and training_changes §56. Artifacts remain in prompt7b1_v1 in WSL. Next, confirm mixed tolerance for near-zero gradients and isolated float64 input adaptation before declaring equivalence or advancing to Prompt 8. This round involved a local commit only, without an automatic push.


## 2026-10-26 DFG v2 Prompt 7b.2 numerical acceptance and CPU OOM stop (modified by Codex)

- Added 3 diagnostic modules/3 tests. Original HGT/model/trainer/optimizer/DDG/token/graph/label/fold components were preserved. Registered the global-scale gradient tolerance under the new template and retained earlier failures.
- Six static forward passes on real inputs matched bitwise and gradients passed. R/G0/mean passed over three epochs with a difference of 1.55431e-15.
- The WSL kernel OOM killer terminated the original float64 implementation of R/G3R/mean (-9, anonymous RSS approximately 7.24 GiB, WSL 7865 MiB + 2 GiB swap). This involved CPU memory rather than RTX 3050 GPU memory. The remaining 4 trajectory pairs and all GPU/pilot runs were omitted. No new pilot plan, progression to Prompt 8 or automatic retry occurred.
- Zero gradients extended beyond key bias to single-source cases, unsupervised final layers and initial saturation. Evidence was obtained for two additional groups. Explanations for the other 4 remain outstanding.
- The 138 new tests are included in the total of 1531 v2 + 223 legacy = 1754 passes, with 0 failures or skips. The 11,254 earlier files, 184 earlier artifacts and fixed 16 graphs/20 schemas remained unchanged. New GPU acceptance checks also verify actual best/last SHA digests.
- See PROMPT7B2_REPORT.md, PROGRESS.md and training_changes §57. Artifacts in prompt7b2_v1 include resource_failure/kernel. Confirm the WSL resource plan before explicitly starting a new attempt. Commit locally without pushing automatically.


## 2026-10-26 DFG v2 Prompt 7b.3 numerical checks passed, pilot stopped at GPU memory threshold (modified by Codex)

- Added RSS monitoring, revised CPU clearance checks and static classification of near-zero gradients. The original HGT/model/trainer/DDG/token/graph/label/fold components remained unchanged. Reused six static results and completed three additional float64 epochs for AC/G0 and AC/G3R successfully. R/G0 nonempty was deliberately terminated when actual RSS exceeded 6.5 GiB. The updated template excluded both R/G3R runs. The earlier OOM failure was preserved, and the new manifest did not overwrite the earlier policy.
- Completed 7 three-epoch GPU diagnostics. Maximum differences between shared and original implementations were 7.6294e-6/3.5763e-7 for G0/G3R, respectively. Historical replay difference was 0. Best/last acceptance passed. All 1884 tests passed (1661 v2 + 223 legacy).
- The new 8-item pilot plan, initial values and inputs were sealed. The first job, R contract G3R shared, stopped after epoch 1 at a minimum device-wide free memory of 66 MiB < 100, with 1824.086 MiB allocated and 2048 MiB reserved. No CUDA OOM occurred. Completion was 0/8, with the other 7 unexecuted. No threshold change, retry or Prompt 8 launch occurred. The partial best checkpoint cannot represent a complete result.
- All three records were updated by appending. See PROMPT7B3_REPORT.md and training_changes §58. Runtime artifacts remain in prompt7b3_v1 in the existing WSL environment. The 246 historical diagnostic artifacts and graph/label/fold/source bindings remained unchanged. Committed locally without an automatic push. The next step requires the user’s GPU memory decision. Serial execution with one independent process per model was already used this round.


## 2026-10-26 Final experiment hardware arrangements and launch of Prompt 7b.4 (modified by Codex)

The user specified that final experiments will move to a server with sufficient GPU memory. The current 4 GiB RTX 3050 is solely for local development and acceptance testing. Local GPU memory must not constrain the scale of final experiments. Server model and environment remain unverified. Graphs, initial values, configurations and device records must still be bound at execution. Plans alone cannot establish server acceptance.

With user approval, Prompt 7b.4 adds a startup baseline and an independent process per task. Original model, graph and training mathematics remain unchanged. Earlier failures are preserved. The statistic is renamed “estimated unattributed usage outside the PyTorch allocator.” Subtracting reserved memory from total device usage cannot determine memory occupied by other processes. Detailed choices and final results will be appended to training_changes §59 and PROGRESS. This is only a pre-execution registration.


## 2026-10-26 DFG v2 Prompt 7b.4 resource verification and stop (modified by Codex)

- Added pre-launch GPU memory checks and resource planning with minimal changes to run.py. Earlier HGT/model/trainer/DDG/graph/feature/label/fold components and numerical rules remained unchanged. The user approved independent processes per task and the name “estimated unattributed usage.” Earlier plans retain their behavior. The new 8-item plan directly references the previous untrained initial values.
- Measured free memory was 3526 MiB before CUDA and 2234 MiB after CUDA/DGL initialization. The 1292 MiB difference fell outside Torch reserved memory. This invalidates the previous attribution of “approximately 2 GiB to other programs.” Training reached peak allocated memory of 1824.086 MiB and reserved memory of 2048 MiB. Minimum free memory of 76 < 100 triggered the threshold stop after epoch 1. No CUDA OOM occurred.
- Pilot completion was 0/8, with 1 failure, 7 unstarted and no automatic retry. The partial best checkpoint was retained. There was no last checkpoint, final result, full gradient acceptance or reload acceptance. Do not proceed to Prompt 8 or estimate the duration of 150 fits from a single epoch.
- All 1725 v2 + 223 legacy = 1948 tests passed, including 64 new tests. Preserved the 538 earlier artifacts, original computation files, graphs, labels, initial values, plans and prior text of all three documents. See PROMPT7B4_REPORT.md, PROGRESS and training_changes §59. Runtime artifacts remain in prompt7b4_v1 in WSL. Source code and reports were committed locally without an automatic push.
- **Final experiments will use a server with sufficient GPU memory. The current limitation applies only to the local RTX 3050 with 4 GiB.** Server acceptance remains outstanding. Verify the environment, paths and frozen input identities before resuming acceptance. No automatic model change or reduction in resource thresholds occurred this round.


## 2026-10-26 DFG v2 Prompt 7c local 8-job pilot completed (modified by Codex)

- The user explicitly chose to stay local initially and approved local_dev_v1. The startup requirement remains ≥3000 MiB. During execution, <100 MiB triggers a warning only. OOM, nonfinite values and other errors still halt execution. The earlier policy and P7b4 failure evidence were preserved. Added local_dev with minimal integration into resource planning, entry points and acceptance. HGT/model/trainer/DDG/graphs/tokens/labels/folds remained unchanged.
- The new plan 363814c88c3dd9e22aa61a9bf6e2f5ee5f59b7dfc7262d6685e671e287aa94e5 references the original 8 untrained initializations via P7b4→P7b3 in read-only mode. The shared_projection setting, fold 0/seed 1, nested protocol and task parameters remain unchanged.
- All 8/8 jobs completed and passed acceptance, with 0 failures or retries. Best/last checkpoint reloads yielded bitwise-identical logits. Prediction identities and env_source exclusion passed verification. Across tasks, 266 G3R canonical relations with training support underwent nonzero gradient checks. Another 12 held-out cases were reported separately. The new-relation condition does not apply to G0.
- R contract G3R reached a minimum of 81 MiB, with memory_tight=true. Other minima ranged from 478–1447 MiB. No OOM, nonfinite values or sampling errors occurred. All had possible_memory_spill=false. A duration warning alone cannot establish swapping.
- All 1792 v2 + 223 legacy = 2015 tests passed (including 67 new cases). The 582 earlier artifacts and original computation files remained unchanged. See PROMPT7C_REPORT.md and training_changes §60 for details. Artifacts remain in prompt7c_v1 in the existing WSL environment.
- Scheduling estimates only. Prompt 8 phase A, 60 runs, approximately 5.83 h. Phase B, 90 runs, approximately 8.95 h. Total, 150 runs, approximately 14.79 h. These estimates use 8 single-fold runs and interpolation by canonical relations. They do not guarantee durations for other folds. Prompt 8 did not begin, and no F1 comparison was made.
- **Final formal experiments remain planned on a server with sufficient GPU memory. The local 4 GiB limit applies only to current development.** The user deferred migration this round. The server environment remains unverified. Await further confirmation before advancing. Commit locally without an automatic push.


## 2026-10-26 DFG v2 Prompt 8 preparation of the full plan (modified by Codex)

- Added batch planning, serial scheduling, statistics and reporting modules with minimal integration into v2 run. Original DDG, HGT, tokenizer, trainer, graphs, labels, folds, initialization and training mathematics remained unchanged. The user approved separate preparation authorization and the statistical interpretation. The earlier authorization and artifacts for the 8 pilot jobs were preserved.
- Sealed 150 formal jobs (A 60 G0/G3R, B 90 G1R/G2R/G3), 30 families and 150 new initializations. Actual tensor digests, zero step counts and shared G0 parameters all passed verification. Plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de. Formal training remains at 0/150. Pilot scores are excluded.
- All 1967 v2 + 223 legacy = 2190 tests passed, with 0 failures or skips. The 817 earlier artifacts and original text of the three documents were retained. Corrected the report entry-point interface mismatch, full-summary dispatch and failure recovery boundaries without changing training numerics.
- Estimated total storage is 26.35 GiB, with a threshold of 52.70 GiB and actual free space on drive E of 248.15 GiB. Artifacts remain in WSL on drive E. Estimated durations are approximately 5.83 h for A and 8.95 h for B. Confirm phase A launch after reviewing the plan, then confirm B after the interim report for A. No automatic retries, fold selection or seed expansion are permitted.
- This round uses the nested protocol with inner_val early stopping, outer_test scoring after training, full-graph forward passes and metrics on original HCG nodes. Direct comparison with earlier paper_kfold results is inappropriate. Best is primary and last supplementary. Node tasks use zsplit. The 5-fold contract results are descriptive. Holm adjustment for A awaits B. Select G* by inner validation only after the complete matrix is available.
- **Final experiments are planned as one complete batch on a server with sufficient GPU memory. The current 4 GiB limit applies only to local development.** The server has yet to be deployed. Verify the environment and repeat the entire batch in future without combining local and server results.
- See scripts/DFG/dfg_v2/PROMPT8_REPORT.md, PROGRESS.md and training_changes §61. This round involved only a local commit without an automatic push. Completion of the code and plan does not establish DDG effectiveness.


## 2026-10-26 DFG v2 Prompt 8A phase A launch record (modified by Codex)

- This entry records work in progress. Completion of all 60 training jobs and the interim report remains unconfirmed. Final status will be appended separately. Following updated §4.1/8A, the instructions were read and the branch synchronized by pull to 6dd5d986bf6fa1fade1bc8b247a9fd3035712385. Production code remained unchanged.
- Continue using the original 150-job plan and saved initializations in prompt8_v1/batch1. The plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de and seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8 are unchanged. The user’s current 8A request was written to stage_A_authorization.json using exclusive creation. It authorizes only the 60 G0/G3R jobs in A. B remains unauthorized. The earlier preparation authorization is unchanged.
- The graph store passed preflight verification. All 150 saved initializations and 30 initialization families passed value-by-value acceptance. The documented expectation that “initial batch verify reports 0/150” conflicted with the existing full-phase CLI. The existing run.verify(require_complete=False) provided a read-only preflight count of 0/150. The verifier and final acceptance criteria remain unchanged. The 175 targeted tests are included in the 1967 v2 tests. Together with 223 legacy regressions, 2190 passed, with 0 failures or skips.
- Serial training began in independent subprocesses in the frozen order. Until all 60 jobs pass acceptance, inspect only progress, durations and resources. Do not inspect or aggregate F1. Under local_dev_v1, startup requires free memory ≥3000 MiB. During execution, free memory below 100 MiB only sets memory_tight. OOM, nonfinite values or verification errors halt the entire batch without automatic retry. Before launch, GPU free memory was 3524 MiB and Windows drive E had 264104554496 free bytes.
- New auxiliary verification, tests and execution records are in prompt8a_v1. Model artifacts remain in the directories specified by the original plan. No previous experiments were moved or overwritten. See training_changes §62 and PROGRESS. After phase A, generate the fixed G3R−G0 interim report and stop without running B or computing G*.
- **As arranged by the user, the full batch of final experiments will be repeated on a server with sufficient GPU memory. The current RTX 3050 4 GiB constraint is local only.** No actual server deployment or acceptance has occurred. Keep local results separate from future server results. Implemented, verified and documented by Codex.


## 2026-10-27 DFG v2 Prompt 8A phase A completion and interim results (modified by Codex)

- All 60 formal G0/G3R fits in phase A completed and passed acceptance, with 0 failures and 0 retries. All used attempt_001. Execution, independent verify and interim commands all returned exit code 0. The 90 jobs in B were not executed and G* was not computed. Work stopped after the interim report. Production code and the frozen plan, seal, graphs, labels and initializations were unchanged. The starting point remained 6dd5d98.
- The following Buggy-F1 results for the nested outer_test best primary endpoint are percentages reported as mean ± sample standard deviation. Node metrics use original HCG nodes without deduplication by source line.

| Task | G0 Buggy-F1 | G3R Buggy-F1 | G3R−G0 (pp) | Improved/tied/declined folds |
| --- | --- | --- | --- | --- |
| Reentrancy contracts | 92.7326 ± 5.4566 | 94.1612 ± 6.3579 | +1.4286 | 1/4/0 |
| Reentrancy nodes | 96.4276 ± 6.5918 | 96.9344 ± 6.6127 | +0.5068 | 10/0/0 |
| Access control contracts | 94.6066 ± 1.6532 | 95.4075 ± 3.2189 | +0.8009 | 1/3/1 |
| Access control nodes | 96.1753 ± 6.2062 | 95.9716 ± 6.1255 | -0.2037 | 2/5/3 |

- Supplementary last differences were +3.5417 pp for reentrancy contracts, +0.0741 pp for reentrancy nodes, −1.7325 pp for access control contracts and +0.7999 pp for access control nodes, respectively. See training_changes §62 and the report for full means and standard deviations. Retain best as the primary endpoint. Reentrancy node best results had a consistent direction across 10 folds, with unadjusted p=0.001953125. Access control node best declined, p=0.6055766163. Gains in both contract tasks were concentrated in individual folds and do not support a claim of consistently broad improvement.
- All 60 jobs passed checkpoint identity checks, original-node prediction checks, env_source exclusion and best/last reload verification. For 1986 new canonical relations with training support at the task-fold level, first-epoch message gradients were >0. The 94 held-out-only relations had gradient 0 and were retained. The 175 targeted tests were included in the v2 total of 1967. Together with 223 legacy tests, 2190 distinct tests passed with 0 failures/skips.
- Actual controller time was 33548.08 seconds (9.32 h). Cumulative time within fits was 16202.67 seconds (4.50 h, including validation/saving/reloading/export). Additional verification took 208.23 seconds and interim reporting 432.69 seconds. Rechecking all prior successful jobs before each launch introduced quadratic CPU/I/O verification overhead. Printing short logs did not cause it. The targeted audit of the first 31 jobs characterizes only that sample. Its timings were not extrapolated to derive exact attribution for the full batch. The frozen procedure remained unchanged.
- Peak allocated/reserved memory was 1893.47/2148 MiB, with minimum device-wide free memory of 18 MiB. There were 5 memory_tight alerts and 1 possible_memory_spill alert (R contracts G3R fold2). These were warnings only. No OOM, numerical or acceptance failure occurred, and the alerts do not establish that swapping occurred.
- Interim report prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md, SHA 55933fa880ef9e4f26c6c1d502f4f959d469d0a8fc7aba734403d8a589443b51. All 15 CSV and JSON files are bound by batch_records/interim_A.json. See dfg_v2/PROMPT8A_REPORT.md and training_changes §62.7 onward.
- This remains single-seed K-fold evaluation with overlapping training data. Forward passes use the entire fixed graph, precluding fully inductive testing or direct comparison with earlier paper_kfold scores. The manual 512/111 edge tables remain unfilled. Holm correction awaits B. No effect is attributed to an individual semantic layer, and disputed labels remain unchanged. The user plans a server with sufficient GPU memory for final experiments. Actual acceptance is pending. Rerun the entire batch without mixing in local scores. Implementation, verification and documentation by Codex.

## 2026-10-27 Prompt 8A GitHub results archive (edited by Codex)

At the user’s request to “push all results to GitHub”, the Prompt 8 preparation and Prompt 8A stage A archive added 1721 textual result, prediction, log and acceptance files to Git unchanged. Computational code and original artifacts were untouched. The 270 .pt files (approximately 11.41 GiB) and temporary lock remain local. See docs/github_archive_prompt8a_2026-10-27.json for SHA digests and scope and the corresponding .md file for details. All 60 jobs are complete. B was not executed. A repository clone still requires separately provisioned input graphs/tokens and model assets for reruns.


## 2026-10-27 DFG v2 Prompt 8B.0 performance amendment completed (edited by Codex)

- Additions and minimal integration were confined to experiment orchestration and verification, covering a full acceptance cache, trusted parent-process tickets, three full input checks per fit and fast save/reload checks. The original trainer/HGT/DDG/graphs/tokens/labels/folds/initial states/early stopping/statistics remained unchanged. The user authorized comparing DGL edge index copy contents to address the gap caused by unsynchronized _version values across shared views.
- The 2 AC node fold0 verification runs (G0/G3R) were bitwise identical to stage A. Every epoch loss difference was 0, and best/last weights and inner/outer predictions matched exactly. These runs are excluded from formal training counts. All 2108 v2 + 223 legacy regression tests passed, with 0 failures/skips. Final full reverification of A passed for 60/60. B remains at 0.
- The new verification processes took 100.26/136.50 seconds, compared with 537.60/582.93 seconds for the corresponding original A runs. Different startup acceptance workloads preclude extrapolating a uniform speedup. Full acceptance with the actual cache took 1.861 seconds → approximately 2.2 milliseconds on a hit. Mean new best-checkpoint save times were 0.443/0.549 seconds. Historical function timings were unavailable. The report distinguishes proxy measures from direct measurements.
- The new separate prompt8b0_v1/stage_B_amendment.json and seal were finalized with execution_authorized=false. Original plan/seal/A results remain unchanged. The provisional engineering budget for B is 3–6 hours plus 15–30 minutes for acceptance/reporting (conservative allowance 6–8 hours). Separate authorization remains necessary. B was not run and G* was not selected. No automatic push.
- See scripts/DFG/dfg_v2/PROMPT8B0_REPORT.md and training_changes §63. The fast cache has metadata limitations. Full SHA verification still occurs at stage completion. Updates to the three documents were append-only. The user plans to run the full final batch on a server with sufficient GPU memory. The current 4 GiB constraint is local only. Server acceptance remains pending. Keep local scores separate.


## 2026-10-28 Prompt 8B stage B authorization and launch preparation (edited by Codex)

Read updated §4.1/8B and synchronized by pull to 220d258f284dacd52374ba95c7284f461005a23e. Explicit authorization covers G1R/G2R/G3 in stage B of the original plan, totaling 90 jobs. A separate stage_B_authorization.json binds the plan, seal, 8B.0 amendment, interim report receipt and verbatim user request. The prior A authorization and the amendment’s execution_authorized=false remain unchanged. Preparation records are in prompt8b_v1/. Preserve frozen production code. Run regression tests first, then use the original controller to execute jobs serially in separate processes. Monitor only progress and resources during execution, without aggregating F1. Stop on failure without automatic retries. Do not select folds by score.

This section records launch only and does not establish completion of 90 jobs. After completion, follow the documented sequence of full verify → inner_val select → summarize. Reuse the 60 A jobs read-only. G* selection excludes outer_test. Do not run additional seeds even if triggered. The user plans to run the full formal final batch on a server with sufficient GPU memory. The current RTX3050 4 GiB constraint is local only. Server acceptance remains pending. Keep local scores separate.


## 2026-10-28 DFG v2 Prompt 8B full results and selection (edited by Codex)

- All 90 stage B jobs succeeded. Reusing 60 A jobs brought full acceptance to 150/150 with 0 failures and 0 retries. The original 298 computational file SHA digests and graphs/labels/features/splits/initialization/hyperparameters remained unchanged.
- The preregistered primary contrast remains G3R−G0 for best BF1, with four-task differences of +1.4286/+0.5068/+0.8009/−0.2037 pp. For reentrancy nodes, Holm-adjusted p=.0078125 in this family. AC nodes showed no improvement.
- Inner validation selected G*=G2R (local DDG + state reads/writes and explicit REV), with an inner gain over G0 of +0.831863 pp. Additional seeds met the trigger condition but lacked execution authorization. No further training this round.
- Best-checkpoint primary endpoint BF1 means (percentages in the order reentrancy contracts/reentrancy nodes/AC contracts/AC nodes) were G0=92.7326/96.4276/94.6066/96.1753 and G2R=94.8490/96.9420/95.4075/95.6227. Reentrancy nodes improved across all 10 folds, while AC nodes declined. Broad efficacy cannot be claimed. All other profiles, standard deviations, MF1/P/R, last, OOF, paired statistics and sensitivity tables were retained.
- This round used dfg-v2-nested-v1. The inner_train split updates parameters, inner_val selects best and global G*, and outer_test serves only for final scoring. Forward passes use the entire fixed task graph. Nodes are scored by original HCG node, excluding env_source. This differs from legacy paper_kfold CV validation and does not constitute an independent external test. G0 is the baseline trained on downloaded author graphs under the frozen local protocol. Its values are distinct from the original paper tables. Some tasks show opposite directions under last and best. Retain the prespecified primary endpoint. G2R did not resolve the main errors in AC buggy_18/26.
- All 2331 tests passed (2108 v2 + 223 legacy, 0 failures/skips). Best/last reloads matched across 150 jobs. Independent recomputation and checks for unchanged historical A results passed. The additional Holm family, direction ablation and G* mechanism tables were planned components of the full report. Manual spot-check tables for 512/111 dependency edges remain unfilled. Full semantics and generalization cannot be claimed as verified.
- B ran for 4.614 hours. Time within fits was 2.429 hours under a separate definition. Peak allocated/reserved memory was 1829.03/2026 MiB, minimum device-wide free memory was 53 MiB and 7 jobs triggered memory_tight. There were no OOM events or failures. See command.json for final verification/reporting durations, which are excluded from additional training time.
- Report scripts/DFG/dfg_v2/PROMPT8B_REPORT.md. Full CSV/JSON outputs reside in scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/. Detailed records were appended to training_changes §64 and PROGRESS. Committed locally without a push. No additional seeds, categories or server migration.
- The user plans to run the full final batch on a server with sufficient GPU memory. The current RTX3050 4 GiB limitation applies only locally. Server deployment and acceptance remain pending. Keep local and server scores separate.


### 2026-10-28 Prompt 8B GitHub results archive (Codex)

The user requested a GitHub push. Following the stage A procedure, archive the 90 additional formal results, complete report covering 150 results, predictions/receipts and 8B.0 and 8B acceptance text, preserving original artifacts. The archive contains 2811 files (831.12 MiB). Two oversized JSON files retain their originals with gzip copies verified by matching SHA digests after decompression. Weights and input graphs remain local. See docs/github_archive_prompt8b_2026-10-28.md / .json. No production code changed and training need not be repeated. The sole push target is origin/dfg-v2, using the earlier Windows Git + WSL gh method. Verify the live remote SHA to determine final push success.


## 2026-10-28/29 DFG v2 Prompt 8C completed (edited by Codex)


We added ten diagnostics8c modules, a README, 8 test groups and PROMPT8C_REPORT.md. The production DDG/HGT/tokenizer/trainer, frozen graphs, labels, folds, 150 results, plan/seal and selection were unchanged. Three approved decisions applied. We separated 100 node results under orig/C1/C2 from 50 contract results under orig, used Wilson intervals only for P/R and retained G0 nodes in G0P while limiting the denominator proof to individual layers.

Verification and independent rescoring passed for all 150 results. All 80 CSV files matched pinned Git objects. We verified 128 source files and 19746 node identities. Suspected missing positives for R buggy18 totaled 214 and for AC buggy18/26 totaled 93/42. High line numbers persist in attached author annotations. We cannot infer that the authors stopped at overlapping CSV records. Of 424 comparisons with the reference script, 422 agreed. Both buggy35 discrepancies were explained by the comment regex count. C1/C2 are diagnostic hypotheses only. Ground truth remains unchanged.

Key finding. Under C1, a nonlearned name rule already attained approximately 99% BF1. All 100/100 best-checkpoint forward passes with identifier substitutions completed. An additional 1 unchanged-name verification pass matched the archive bitwise. Training runs=0. For R, G0 BF1 changed from 96.43 to 35.61 and G3R from 96.93 to 38.49. For AC, G0 changed from 96.18 to 10.70 and G3R from 95.97 to 10.53, predominantly through additional false negatives. Test-time substitution introduces distribution shift, limiting causal interpretation and claims about deployment performance. All non-SolidiFI classes and probabilities remained unchanged. The 80 original metrics from D matched B exactly.

Both classes contain exact duplicates buggy22/36 spanning folds. There were 38 near-duplicate pairs and 22 connected clusters. Actual graphs lack separate modifier invocation nodes. An absent node cannot be classified as isolated, and a structural two-hop path cannot establish guard execution. G0P has a 20-fit plan, seal, authorization template and CPU denominator proof, with execution_authorized=false. No training occurred and G0P was not integrated into the training CLI. Current folds remain fixed. Grouped folds for future use remain a proposal.

Final results yielded 2455 tests passed (2232 v2 + 223 legacy, 0 failures/skips) with 8/29 existing deprecation warnings. SHA checks matched for 3480 protected references and 298 historical computation files. Time within 100 workers totaled 2324.03 s. Peak allocated/reserved memory reached 572.07/588 MiB, with 0 formal failures/retries. See training_changes §65 for development fixes to diagnostic interfaces and verification records. Artifacts are in scripts/DFG/experiments/artifacts/dfg_v2/prompt8c_v1/.

The user plans a complete final batch on a server with sufficient GPU memory. The RTX 3050 with 4 GiB limits local work only. The server awaits deployment and measurement, and results must remain separate. Manual dependency review of 512/111 entries remains incomplete. Local commit only, no push. We stopped at authorization for E without automatically adding seeds, the remaining five classes or new relations.


## 2026-10-29 DFG v2 Prompt 8D completed (edited by Codex)

Added separate diagnostics and a candidate grouped benchmark path, preserving the original algorithms/graphs/labels/historical folds/150 results/8C. With user approval, completed 300 best-checkpoint inference passes (equal-length renaming of all marked names, matched marked subset and matched ordinary names, 100 each). Formal training runs totaled 0. The following table presents equally weighted orig node BF1 fold means (%). These scores exclude retraining with new features.

|Task|Profile|Original features|8C idN|B full length-matched|B matched markers|C matched ordinary names|
|---|---|---:|---:|---:|---:|---:|
|Reentrancy nodes|G0|96.4276|35.6136|60.1317|95.3652|96.3192|
|Reentrancy nodes|G3R|96.9344|38.4866|67.7559|95.8106|96.9344|
|Access control nodes|G0|96.1753|10.7029|90.1299|95.9495|96.1753|
|Access control nodes|G3R|95.9716|10.5259|93.3903|95.7184|95.9526|

**Blocker before formal training. Replacing only injected names with idN leaves an identifiable marker.** The original text contained 0 idN identifiers. After renaming, the nonlearned idN rule on SolidiFI C2 yielded AC 99.983625 and R 99.977786 BF1. We recorded the evidence without silently changing the design or the F seal. Consult the user first on alternatives such as treating ordinary and injected names consistently. C1/C2 are themselves diagnostic hypotheses only.


A/D/E were completed. No evidence establishes that the authors’ supplementary line lists came from buggy24. See PROMPT8D_REPORT for complete P/R, flips, probabilities, independent verification and resources. Matching coverage differs, precluding a strictly causal interpretation.

Final checks yielded 2643 passes (2420 v2 + 223 legacy), 0 failures/errors/skips and 8/29 existing deprecation warnings. SHA checks matched for 4071 historical references and 298 computation files. The three documents retained their original contents as prefixes. We prepared the F plan for 170 jobs, 30 grouped nested folds, verification of 51490 feature rows and an identity-view demonstration. execution_authorized=false. Each branch ran 1 CPU epoch for 2 verification optimizer updates in total. Formal fits=0. We retained the initial scheduler address comparison failure. Numerical rechecking required no retraining. See PROMPT8D_REPORT.md, training_changes §66 and the README for results, decisions and commands.
The user plans a full final batch on a server with sufficient GPU memory. The RTX 3050 with 4 GiB limits only the local system. The server awaits deployment and testing. Keep results separate. Work stopped at F without executing the 170 fits, adding seeds or expanding to the remaining five classes. Manual dependency verification of 512/111 records remains incomplete. Local commit only, no push.


### 2026-10-29 Prompt 8D — GitHub results archive (Codex)

At the user's request to push, following code/report commit 5f31a66 we archived 1176 Prompt 8D text results and evidence files (approximately 431.50 MiB), covering 300 inference runs, summaries, audits, tests, a candidate grouped plan and idN naming risks. The manifest is docs/github_archive_prompt8d_2026-10-29.json, with scope documented in the corresponding .md. All original bytes were preserved. The 4 CPU verification checkpoints and 14 feature NPZ files remained local. We left earlier seals, graphs and labels unchanged and did not rerun the model. Three documents received append-only updates. WSL Git connected directly to GitHub successfully. We used a normal push to dfg-v2, with completion verified by matching local and remote SHA digests. The 170 F jobs remain unauthorized pending discussion of alternative naming strategies. The plan for final experiments on a server with sufficient GPU memory stands. Local constraints and server results remain separate.


## 2026-10-29 DFG v2 Prompt 8E acceptance checks performed and halted at failed thresholds (edited by Codex)

Added five auxiliary naming/probe/acceptance modules under benchmark_v2, two test groups and PROMPT8E_REPORT.md. The original DDG, HGT, tokenizer, trainer, graphs/labels/features/folds and previous results were unchanged. The user authorized reuse of the analyzers only on in-memory copies with rewritten code for fact and projection acceptance. Formal graphs were unchanged and temporary results discarded. The earlier 8D/F was marked superseded separately in a new directory, preserving the original plan/seal/features.

Across 128 source files, including 80 SolidiFI files, 4807 file-specific marked names were mapped to real names in the same roles. All 872 distinct replacement spellings had evidence from ordinary code. Syntax/AST topology checks passed. All 80 files × contract/node granularities, totaling 160 L1/L2/L3 evidence and endpoint checks, passed.

**Naming thresholds failed. The new benchmark cannot be declared ready for training.** N-real P2 SolidiFI pooled BF1 for reentrancy was orig/C1=64.7050/67.8373, below the all-positive baseline by 10.3122/8.6960 pp. Access control scored 67.7445/69.4994, exceeding the all-positive baseline by 9.4670/9.3613 pp, above the 5 pp threshold. P3 N-real AUC=0.643159>0.60 (original names 0.999430, idN 0.998474). The mapping and protocol were sealed in advance. No retesting followed changes to seeds, names or thresholds. Metrics were independently recomputed.

Saved the acceptance_decision/seal and execution_authorized=false template. No new NPZ view or executable 170-job plan was generated. Subsequent feature assembly/identity acceptance, N-anon and formal training were not executed. P3 included 15 CPU logistic regression diagnostics. Formal HGT fits=0. The acceptance decision seal cannot serve as the training plan seal.

All 2678 distinct tests passed (2455 v2, including 8 acceptance tests executed separately after the full suite, and 223 legacy regression tests), with 0 failures/skips and 8/29 existing deprecation warnings. The 337 bound references and the 8B.0 amendment’s 298 historical computational file SHA digests matched. See training_changes §67 and PROMPT8E_REPORT.md for detailed decisions, limitations, commands and results.

The user plans to run final formal experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. Server acceptance remains pending. Keep results from the two locations separate. This round uses a local commit without an automatic push. Discuss a new naming protocol/research definition first. Do not automatically repeat experiments in pursuit of passing thresholds.


### 2026-10-29 Prompt 8E — GitHub results archive (modified by Codex)

At the user's request to push, following code/report commit 96aa7420 we archived all 64 Prompt 8E JSON/log results (97.11 MiB), including name mappings, 160 semantic checks, probes, the acceptance decision and test evidence. See docs/github_archive_prompt8e_2026-10-29.{json,md} for the manifest and documentation. Original results and seal bytes remained unchanged. Development failures, corrections and historical pre-push receipts were retained. The naming criterion remains unmet. Formal HGT training runs=0. No new plan starts automatically. We pushed normally to origin/dfg-v2 using WSL Git and verified local/remote SHA agreement. The final server experiment plan is unchanged.


## 2026-10-29 DFG v2 Prompt 8F binding and projection verification completed, full plan blocked (edited by Codex)

- Added declaration-binding anonymization, in-memory code copy verification and a stopping entry point (benchmark_v2/anon_binding.py, anon_parity.py, prepare_anon.py), along with 35 tests, a README and PROMPT8F_REPORT.md. The original DDG/HGT/tokenizer/trainer, graphs/labels/folds and previous artifacts remain unchanged.
- Two user approvals. For 51 legacy constructors, share an anonymized name with the enclosing contract. If any whole-file fallback occurs, first complete verification, then block full probes/features and sealing of the executable 170-fit plan. Neither mixing retained original names into N-anon nor deleting fallback samples is permitted.
- Of 256 category/file/source identities, 97 could be rewritten by binding (4025 declaration-level anonymized mappings and 9594 replacements) and 159 required whole-file fallback. Ultimately, 87 passed dependency and projection verification. Another 10 had ambiguous synthetic node provenance. The 384 file references across four tasks corresponded to 132 passes, 233 fallbacks and 19 projection blocks. The passing subset does not represent complete N-anon.
- Principal fallback causes included interface/inheritance overrides, overloads, member bindings, assembly and version evidence. The 10 files blocked by projection involved 36 synthetic end_if/end_loop nodes. Identical text corresponded to different declarations, precluding guesses based on nearest line number. Original nodes remained unchanged and no original CFG edges were deleted.
- The new checker corrects generic reverse substitution that treated v2 in analysis_path as an anonymized name. It restores only explicit declaration fields. The first two checker records and source digests were retained. Final testing yielded 2490 v2 + 223 legacy regressions = 2713 passes, with 0 failures/errors/skips. Setup errors caused by a missing temporary parent directory in the initial tests were also retained.
- The acceptance_decision/seal records blocked_by_binding_or_semantic_gate and does not constitute a training plan. P2/P3, feature NPZ generation, model assembly and the new 170-fit plan were not executed. Formal training and diagnostic classifier fits both totaled 0. No solc compilation verification was performed.
- Removed only this round’s dedicated temporary test tree and a development summary superseded by the formal inventory, totaling approximately 205.03 MiB. Important logs, formal results, previous experiments and user data were preserved. Artifacts remain in prompt8f_v1 under WSL, with no separate copy on drive C.
- See PROMPT8F_REPORT.md, PROGRESS.md and training_changes §68. The three existing documents received append-only updates. First discuss reliable approaches to same-file interface/override bindings and synthetic node provenance. Do not automatically extend the approach or retrain. Local commit this round, without an automatic push.
- **The user plans to run the full final batch on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development.** Server deployment and empirical testing remain pending. This halt arose from a correctness criterion and was unrelated to memory capacity.


### 2026-10-29 Prompt 8F — GitHub code and results archive (modified by Codex)

At the user's request to “push to GitHub,” following code/report commit 9ab9080a we archived 322 Prompt 8F JSON files, logs and implementation snapshots (18097340 bytes, approximately 17.26 MiB). They include full naming, projection and dependence checks, development failures and corrections, tests, cleanup, final stopping decision and local commit receipt. The manifest and scope appear in docs/github_archive_prompt8f_2026-10-29.{json,md}. Original results and seals were retained byte for byte. The archive excludes untracked data from other phases. There were no new weights or NPZ files. Historical pushed=false records reflect the absence of a push at that time and remain unchanged.

UTF-8/JSON checks, common credential-pattern scans, source/final implementation SHA verification and checks of previous 8E files passed. Compare the staging scope and each blob with the manifest. The implementation phase passed 2713 tests, which we did not repeat here. Status remains blocked_by_binding_or_semantic_gate (87 passes, 159 binding fallbacks, 10 projection blocks). We neither launched the 170 fits nor lifted the prerequisite. We appended to three documents, pushed normally to origin/dfg-v2 and verified that the local SHA matched the live remote SHA. The final experiment plan for a server with sufficient GPU memory is unchanged.


## 2026-10-29/30 DFG v2 Prompt 8G preparation complete, 170-job plan awaiting authorization (edited by Codex)

- Under updated §4.1/8G, added six benchmark_v2 modules for anonymization/semantics/probes/features/planning, six groups totaling 83 tests, a report and README. The user explicitly replaced 8F declaration binding with a within-file bijection of AST identifier spellings. This does not complete a Solidity binder. Legacy DDG/HGT/tokenizer/training, graphs/labels/folds/results and 8F code and seals remain unchanged.
- All 256 source identities underwent 17159 within-file spelling mappings and 66213 identifier replacements with 0 fallbacks. For 384 task×file combinations, archived, original and renamed L1/L2/L3 facts, evidence and projections matched exactly. All 36 previously ambiguous synthetic nodes were resolved without guessing provenance from nearest line numbers.
- All four P2 thresholds passed. P3 AUC=0.52610144≤0.60. All role subsets were recorded, without fabricating AUC for single-class roles. Keyword predictions were unchanged node by node. SolidiFI AC keyword BF1 under original labels remained 95.6238%, so AC node results remain descriptive. No claim is made that all shortcuts were removed. P3 involved 5 CPU logistic regression diagnostics. Formal HGT training runs totaled 0.
- Reproduced 51490 original token rows bitwise. Anonymization changed 48527 token rows. There were 8 NPZ files across old and new views, with env_source unchanged. Final model_proof_attempt2 included 20 profile checks/28 CPU eval passes. All four G0 identity logits matched bitwise and all parameters were unchanged. The interrupted model_proof retains receipts/logs for 3 tasks. A full recheck in a new directory confirmed agreement for the three earlier tasks, without overwriting or misrepresenting the check as resumed training.
- Sealed plan/plan.json, its seal and the false authorization template. The 170 jobs comprise 150 across five profiles + 20 node G0P jobs, inheriting 8D grouped nested folds, label options and rules. Labels, seed and location remain unselected. The legacy CLI still lacks new feature, label mask and fold bindings. Integrate and verify these first, then create new zero-step initial states. This plan cannot directly launch training. Historical local estimates suggest about 8.2791 hours plus orchestration overhead. Runtime with anonymized features has yet to be measured.
- Final regression yielded 2573 v2 + 223 legacy = 2796 distinct passes, 0 failures/skips and 9/29 DGL/NetworkX deprecation warnings. SHA digests for 690 previous Python files and 4 documents before appending matched. All 322 earlier 8F archives were unchanged. Updates to three documents were append-only. Only 337.71 MiB of this round’s temporary test data was removed. Important logs, formal features and user files were retained.
- Under the prespecified rules, 39 enum_value and 75 yul_identifier occurrences were unchanged. Renaming external members also offers no ABI guarantee. “Renaming all identifiers” establishes neither coverage of every language-level name nor compilation equivalence or complete DDG semantics. The manual 512/111 dependency review remains pending. No new HGT F1 was obtained.
- See scripts/DFG/dfg_v2/PROMPT8G_REPORT.md, PROGRESS.md and training_changes §69. Artifacts are in prompt8g_v1/. Plan SHA be66792cbd43978588761393f354f1df89f1a181104bbee5d567252aae57536a. Commit locally without an automatic push and stop pending label/seed/location authorization.
- **The user plans to run the full final batch on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development.** Server configuration and acceptance are pending. Keep local and server results separate. The present wait concerns execution authorization and is unrelated to insufficient GPU memory.


### 2026-10-30 Prompt 8G — GitHub code and results archive (modified by Codex)

At the user's request to “push to GitHub,” following implementation commit 68e6ce12 we archived 349 Prompt 8G text artifacts totaling 118831490 bytes (approximately 113.33 MiB). These include full naming, semantic, probe and feature manifests, completed and interrupted validation records, the 170-job plan with authorization set to false, tests, cleanup and independent verification. Original files and seals remained byte-identical. As before, 8 NPZ files (approximately 2.84 MiB) remain local. See docs/github_archive_prompt8g_2026-10-30.json for paths and SHA digests and the corresponding .md for scope.

Before archiving, we rechecked all sources, plan and semantic prerequisites, code SHA digests, 322 previous 8F files, UTF-8/JSON and common credential patterns. We compared each staged blob with the manifest. We did not repeat the 2796 tests or rerun models. Formal HGT fits remain at 0. The 170-job plan remains unauthorized. Archiving did not start training. Historical pushed=false receipts retain their original temporal meaning.

Direct WSL access failed during DNS resolution. A normal connection succeeded using Windows Git, the existing Windows proxy and WSL gh credential helper. Remote 62b73866 was an ancestor of local HEAD. We made no persistent configuration changes, encountered no branch protection rejection and did not force-push. The sole target was origin/dfg-v2. Completion was verified by matching the live remote SHA to local HEAD. The final experiment plan for a server with sufficient GPU memory stands.


## 2026-10-30 Prompt 8H executor and training readiness checks (edited by Codex, interim record)

- Started at dfg-v2@39801a87 and read the updated shared context and 8H. The user explicitly authorized L-audit, seed=[1], local execution under local_dev_v1 and 170 jobs in the document. The new batch is scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1. The previous 8G preparation plan, graphs/labels/features and seals remain unchanged.
- Added benchmark_v2 modules for execution/supervision/binding/input protection/archive acceptance/statistics. The original trainer, HGT and tokenizer were unchanged. Primary node supervision uses C1 and excludes C2_include=false from loss, best selection and primary metrics. Auxiliary original-label scores cover all original HCG nodes. Masking affects only direct supervision, preserving full graph message passing.
- The sole user-approved plan adjustment addresses the legacy 8B.0 full-directory runtime inventory’s rejection of new Python files. Read-only archive verification checks each historical bound source SHA, input, plan/amendment and receipt. New code is bound separately, with no relaxation of the legacy training entry point or seals. Verified 150 historical results.
- Both CPU paths with historical real reentrancy node inputs matched bitwise for 2 epochs each. Full historical GPU verification matched the best epoch and all classifications. Actual C1/C2 mask gradient checks, a one-epoch G0P CPU smoke test and a layer-level denominator demonstration passed. All 29 targeted tests passed. The initial CPU check failed due to a missing import (zero steps on the new branch). After correction, verification ran in a fresh directory. A missing temporary test parent directory was also corrected. No check was misrepresented as a formal training result.
- Full regression is underway alongside preparation of 170 new zero-step initial states. First run reentrancy contracts fold0 G0 and reentrancy nodes fold0 G3R. Reuse them as formal results, then complete the full matrix in frozen order. Each job runs in an independent process. Stop on failure and do not aggregate F1 during execution. This entry does not establish completion of 170 jobs. Append final counts and results later.
- **The user plans final experiments on a server with sufficient GPU memory. The local RTX3050 4 GiB is only a current development constraint.** The user explicitly authorized the 170 jobs in this round for local execution. Server deployment/testing remain pending. Keep scores from the two locations separate. Artifacts remain in WSL without writing to drive C. Remove only verified temporary test data from this round. Retain formal receipts, weights and essential logs.


### 2026-10-30 Prompt 8H CPU preparation optimization addendum (edited by Codex)

Additional user approval covers reuse of never-trained CPU profile structures after proving bitwise parameter identity. Added benchmark_v2/initial_preparation.py, which caches only G1R/G2R/G3R/G3 structures. Each fold constructs G0 anew with the original constructor seed. The original initialize_family rewrites all augmented parameters. G0P remains freshly constructed per fold. Formal workers still run in independent processes, each sealing its zero-step initial state and restoring the fit seed. The first round’s saved fresh per-fold initial states serve as read-only references. Comparison evidence is saved to acceptance/structure_reuse.json. The third preparation may be sealed only after verification passes. Both earlier unsealed preparations and their stopping reasons were retained. Neither involved formal fit failure or resumption from an intermediate epoch.

The new executor’s lock path was also corrected to share .training.lock with the legacy entry point. Regression testing confirmed that this prevents concurrent training across protocols. The new suite currently has 41 passes, including the original 30 tests and 11 structure reuse tests. The previous full suite passed with 2602 v2 + 223 legacy regressions. The first reuse test incorrectly used independent fixtures with different original node sets. We corrected it with the existing augmented fixture sharing the same HCG, retaining all assertions. The formal 170 fits have yet to start. Append status later. Final server plans remain unchanged.


Prompt 8H additional CPU preparation acceptance (Codex). Actual data from 3 folds × 5 profiles yielded 15 cases with 5562 tensors/74068122 parameter values matching fresh per-fold initial states bitwise. The acceptance/structure_reuse.json check passed. Final preparation in prepared_attempt3 has started. The formal 170 fits have yet to begin. This optimization affects only CPU structure assembly, preserving formal training computations.


Prompt 8H final regression addendum (Codex). All 2614 v2 + 223 legacy regressions = 2837 distinct tests passed with 0 failures/skips. SHA digests for 703 original Python files remained unchanged (the starting 707 entries included 4 md files). Only two temporary pytest trees from this round totaling 444.72 MiB were removed. Formal artifacts and essential evidence were retained. Final initialization is still in progress. Formal training counts will be appended separately.


Prompt 8H plan sealed and formal pilots launched (Codex). All 170 initial states across 30 folds are ready. New plan SHA cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c. All six training readiness checks passed. Reentrancy contracts fold0 G0 is running, followed by reentrancy nodes fold0 G3R. If both pass, complete all 170 serially as planned. Halt on any failure and preserve the state. Source code, hyperparameters and data are frozen. Do not change code or commit to Git during execution. Append formal completion counts and results separately.


### 2026-10-30 Prompt 8H cache failure after pilot execution (edited by Codex)

The first reentrancy contract pilot, fold0 G0, completed 19 epochs, with best at epoch 12 and last at epoch 19. Checkpoint and prediction reloads passed, as did a full rerun of verify_one. Formal completion stands at 1/170. The second pilot is among the 169 jobs yet to start. The controller stopped after a cache failure. The legacy cache read the resource SHA from result.json while sampling was still in progress. The new executor’s final_result.json matched the SHA of the complete sampling log. The fault lay in the new interface. Neither the DDG nor the model was implicated, and no OOM occurred. Minimum free memory was 400 MiB, peak allocated memory was 1230.84 MiB and reserved memory was 1410 MiB.

The execution state and cache_failure_diagnosis.json have been preserved. Sealed code and the prior seal remain unchanged. No automatic retraining occurred. Approval was requested to adapt caching solely for the 8H final_result interface, record a new runtime revision, add regression coverage and then reuse the first fit and continue the remaining 169 jobs. Confirmation is pending. Full 8H completion cannot be claimed. PROMPT8H_REPORT documents the status and testing gaps. The plan to use a server with sufficient GPU memory for the final experiments stands. Local GPU memory capacity did not cause this stop.


### 2026-10-30 Prompt 8H cache fix approved (AI editor: Codex)

The user approved correcting only cache integration and continuing the remaining 169 fits. The new 8H-specific acceptance_cache/runtime_amendment modules read final_result without modifying the intermediate result or legacy cache. Strict SHA verification of raw samples and cache inventory checks remain. Only the cache import and amendment metadata changed in execution. Numerical training was unchanged. The earlier plan/seal and first successful fit remain intact. The first result will be reused after sealing the independent amendment. Verification of the 35 actual dependency SHA digests and the unchanged directory passed. All 96 targeted/related tests and 223 earlier regressions passed. Full v2 regression testing is in progress. Approval and implementation evidence is in cache_fix_v1, with details in training_changes §70.11. Formal resumption awaits these checks. The final server arrangement is unchanged.


### 2026-10-30 Prompt 8H cache correction accepted and resumption authorized (AI editor: Codex)

The user explicitly authorized “fix cache integration and continue the remaining 169 fits.” The 96 targeted/related tests passed and are included in the full suite. Full v2 had 2632 passes and the original project 223, totaling 2855 distinct tests with 0 failures/skips. The corresponding 4/9/29 warnings were existing dependency or deprecation warnings. Complete logs and SHA digests are preserved in cache_fix_v1/equivalence_proof.json. Full verify_one on the first actual fit, creation of the final_result dependency cache and a subsequent cache hit all passed, with new_fits=0. The result was neither retrained nor modified.

Separate runtime_cache_fix_v1.json amendment SHA: 7a1e4ed3a280a40b881332ba0abbd01a5c9e5e3813c1c89c2b6660f4b37c0b22. The original plan SHA remains cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c. The original seal, cache and stopped state were preserved. The amendment permits only five integration/audit adjustments in execution.py and two new modules. The numerical loop, original model, data and initializations remain unchanged. Only the first listed successful receipt may omit the new amendment fields. Every subsequent fit must bind the amendment.

The next steps are pilots, then all, then reporting, run sequentially. Reuse the first reentrancy contract fold0 G0 result. Proceed to the remaining matrix after the second pilot, reentrancy node fold0 G3R, passes. The target is 170, of which 1 was complete at resumption. Resumption does not imply completion of 169 fits. New controller logs and status use resume_v1, preserving the old stop record. Stop on failure without automatic retry. Record progress only until full acceptance, without aggregating F1. Freeze Python files during execution. Do not push automatically.

The user’s final experiments remain scheduled for a server with sufficient GPU memory. This explicitly authorized batch runs locally under local_dev_v1. Keep results from the two environments separate.


Prompt 8H formal resumption progress (Codex, 2026-10-30): the independent amendment and code commit 00c731e6 are active. The first successful fit was reused in full, the second reentrancy node fold0 G3R pilot passed and acceptance/pilots.json was sealed. The controller entered the serial matrix of 170 jobs with 2 complete. This entry records startup progress only. The original orchestration_status preserves the failure history. New status is in orchestration_resume_v1_status.json. Cleanup also removed the reproducible temporary cache_fix_v1/_test_tmp tree for this batch, totaling 211615457 bytes (approximately 201.81 MiB), without following 600 symbolic links or deleting formal artifacts. See cleanup_test_tmp.json. Computational code remained unchanged during execution and no push occurred.


### 2026-10-30 Prompt 8H: preparing explicitly authorized recovery after external interruption (AI editor: Codex)

After learning that training was interrupted, the user explicitly requested “continue training.” All 71/170 completed fits (25 reentrancy contracts and 46 reentrancy nodes) passed full verify_one again. For job 72, reentrancy node fold7/G3, attempt_001 stopped at epoch 32 without a successful receipt. Windows recorded about 80 minutes of sleep. The last sample still showed 984 MiB free. No OOM event, Python exception or definite exit code was found. The cause of termination remains uncertain. Neither sleep nor GPU memory can be identified as the confirmed cause.

The current executor hardcodes attempt_001 and rejects any unfinished attempt. To implement the explicit resumption request, retry.py was added with minimal changes to attempt selection in execution, unique success receipt location in reporting, acceptance_cache dependencies and the runtime_amendment revision chain. The ASTs of the original numerical training try body and construct/binding_parts/prepared remain identical. The original trainer, DDG, HGT, tokenizer, features, labels, folds and initializations remain unchanged. The original attempt_001 and all paths remain in place without migration or overwriting. Only the designated failed job may restart from the sealed step-zero initialization as attempt_002. Reuse 71 successful results, leaving 99 formal results to generate. This neither resumes at epoch 32 nor introduces a new seed.

resume_v2 retains user authorization, 71 success receipts, all interrupted file SHA digests, 4 pre-change source files and the exact edit list. A separate runtime_resume_v2.json and seal will reference the original plan and the earlier cache amendment without resealing earlier files. If the new attempt fails, stop immediately without an automatic third attempt. All 80 targeted tests passed. Full regression testing continues. This entry does not establish that training has resumed. The final server arrangement with sufficient GPU memory stands. The current batch retains its local authorization.


Prompt 8H explicit recovery acceptance complete (Codex, 2026-10-30): the 80 targeted tests are included in 2653 full v2 tests. Together with 223 original regressions, 2876 distinct tests passed with 0 failures/skips. Existing dependency warnings numbered 4/9/29, respectively. All 71 previous successes passed full verification. Retry initialization SHA and tensor digest matched, optimizer_steps=0 and original fit_seed=1010007. Creation and reuse of the revised cache for actual prior results passed. runtime_resume_v2.json was sealed separately with SHA f18dd07d04d4cc00e5a232818a65febe6ea4d413e4e8e81d044504ae2e1d96b4. The original plan, cache amendment and seals are unchanged. The 21 new tests ensure only authorized attempt 002 can rerun and preserve the ASTs of the numerical training try body and construction/supervision binding functions. An independent session controller will reuse 71 results before rerunning job 72 and subsequent jobs. This entry does not imply that 99 fits have completed. See orchestration_resume_v2_status.json and full_matrix_resume_v2.log for progress.


Prompt 8H recovery controller addendum (Codex, 2026-10-30): after local commit 02db061c, the first recovery controller exited during read-only verification at 16/170. No new fit had started and attempt_002.start was absent. I concurrently cleaned the temporary tree of a completed pytest run. Legacy _code_refs uses rglob to traverse artifacts before filtering, so it encountered a removed directory and raised FileNotFoundError. This operational race was unrelated to numerical training or cache errors. The full_matrix_resume_v2.log and resume_v2/controller_scan_race.json records were preserved. Reverification confirmed that the 71 success receipts and all interrupted file SHA digests were unchanged. Runtime version verification passed.

Cleanup affected only resume_v2/_test_tmp, totaling 211184809 bytes (approximately 201.40 MiB). Only the 599 links were removed, without following their targets. Formal evidence and user files were preserved. Cleanup is complete and no directories will be removed during subsequent execution. The original runtime_resume_v2 amendment, plan and computational code are entirely unchanged. Under the “continue training” authorization, rerun read-only verification and proceed with the one unused attempt_002. Do not automatically retry any newly failed fit. New status and logs for the independent background process are orchestration_resume_v3_status.json and full_matrix_resume_v3.log. The previous v2 stop record remains intact. Here v3 identifies only the controller launch. Training still uses runtime_resume_v2.


Prompt 8H training resumed (Codex, 2026-10-30): after accepting 71 historical results for reuse, the orchestration_resume_v3 controller started job 72, reentrancy_node/fold7/seed1/G3, worker PID 1333914, output attempt_002. Its start record binds runtime_resume_v2 with the original fit_seed=1010007. The original attempt_001, its 32 epochs of history, best.pt and logs remain at their original paths. Background supervisor PID 1333862 runs in a separate session. The 99 remaining jobs run serially in the original matrix order, each in an independent process, stopping on failure. The revised computational integration was committed locally as 02db061c without a push. Neither code changes nor directory cleanup will occur during training. This entry confirms resumption only. Completion of all 170 jobs and final statistics require full acceptance.


### 2026-10-31 Prompt 8H fully completed (edited by Codex)

Prompt 8H completed 170/170 jobs in this batch and generated a full report. Reentrancy and access control each accounted for 25 contract jobs and 60 node jobs. SHA reverification passed for all success receipts and 16 aggregate files. No training process is active. We reused 71 successful historical results and subsequently completed 99 jobs. The approved fold7/G3 attempt_002 succeeded. The interrupted attempt was preserved. The training computations and original sealed plan remain unchanged.

Under the primary L-audit evaluation, the equally weighted fold mean of best-checkpoint BF1 changed from G0 to G3R as follows. Reentrancy contracts 93.6807→95.0159, access control contracts 91.0199→93.0075, reentrancy nodes 98.0885→99.1246 and access control nodes 97.7105→98.3536. Node performance improved in 10/10 folds for reentrancy and improved in 9 with 1 tie for access control. The preregistered primary endpoint, reentrancy node performance, increased by +1.0361 percentage points, Holm-adjusted p=0.0078125. Only a single seed was used, and fold statistics are correlated. Inner validation selected G* as G3. Outer results were excluded from model selection. The access control keyword baseline still achieved a pooled BF1 of 99.5114, exceeding G3R at 98.3736. For nonSolidiFI, 18/20 positives were still missed. These results do not establish that dataset shortcuts or issues with real-world samples have been resolved.

These results use anonymized features, grouped nested CV and the L-audit diagnostic view. They neither reproduce the paper’s evaluation protocol nor constitute independent external testing. Node scores still use HCG nodes as the unit of evaluation. Best/last results, auxiliary evaluations with original labels and pooled results are stored separately. See scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/reports/REPORT.md and the detailed record in training_changes §70.14. The completion verification record is final_review_2026-10-31.json. No additional training or push was initiated.

Final experiments are still planned on a server with sufficient GPU memory. This batch ran locally on an RTX3050 with 4 GiB. The GPU memory constraint applies to local development. Before resumption, 2876 distinct tests passed. After completion, only documentation updates and SHA checks were performed. The full training procedure was not repeated.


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


### 2026-11-01 NodeSem NS-P0 completed (edited by Codex)

Completed the read-only assessment on node-sem after reading the updated design introduction and shared context in 5.1. Added scripts/node_sem/RECON.md, recon.json and 5 assessment scripts. Appended to PROGRESS and training changes §71. The original DFG/HGT/tokenizer and all frozen inputs/results remain unchanged.

Verified 60 G0/G3R receipts and 2137 distinct file SHA digests. Checks passed for the 600-dimensional token carrier, registration/binding after replacement of 17 adapter Linear modules and G0 zero-layer forward and backward passes for nodes and contracts. Anonymized text covers every original node across all four tasks. Existing regressions yielded 2653+223=2876 passes, 0 failures/skips. As approved by the user, probe assertions completed NS-P0 self-checks. A dedicated test directory is deferred to NS-P1.

Clarify three issues before the next stage. Structural label use is restricted to identity. M2 scalar variable names derive from the sealed L1 sidecar. Ordinary conditional dominance does not establish that a guard passed. Recommendations only, with no independent design replacement. The 8H original plan/seal were retained. Actual runtime verification used the previously approved runtime_resume_v2, and execution.load passed. After automatic approval review rejected torch.load, verification switched to SHA/static ZIP headers. Historical models were not reloaded and tensor digests were not independently recomputed.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. No new real training, downloads or installations occurred. Work stopped at NS-P0 with a local commit and no automatic push. See RECON and training_changes §71.


### 2026-11-01 NodeSem NS-P1 completed (edited by Codex)

On node-sem at input 27ea6617, completed the r4 specification for NS-P1. All new logic resides in scripts/node_sem, including FeatureSpec, S0/S1 configurations, strict carriers, a model-wide shared EmbeddingBag, adapters, initialization, SHA-restricted loading, an independent executor and CPU equivalence acceptance. The original DFG/HGT/tokenizer, graphs/features/labels/splits and 8H plan and results remain unchanged. S0 retains the original 512-dimensional Linear. S1 uses only one shared V=32100 table of dimension 64 and per-type Linear modules. M1/M2, LLM and multimodal fusion were not implemented ahead of schedule.

After user approval of SHA-bounded torch.load, 60/60 historical zero-step initial states passed independent tensor digest checks. All 60/60 historical S0 receipts passed full read-only acceptance. All 16 carrier groups across the four real tasks passed. For the two designated tasks (reentrancy nodes fold0/G3R and access control contracts fold0/G0), the old and new entry points each ran 2 epochs, totaling 4 CPU checks. Initial states, inputs, per-epoch losses, final/best/last parameters, Adam and scheduler values and predictions matched. These are checks only, excluded from formal scores.

All approved acceptance adjustments are documented. The perturbation test rebinds graph fingerprints only in a temporary manifest, preserving production validation. Scheduler bound methods are checked for the same class and implementation, with zero tolerance elsewhere. The first comparison stopped on Python method object identity. Previous seal/failure/reentrancy artifacts were preserved. Independent acceptance_revision1 verification was followed by completion of access control only, without retraining reentrancy. Two parent-directory creation integration issues were corrected and covered by regression tests. See training_changes §72 and scripts/node_sem/NS_P1_REPORT.md for detailed decisions, evidence and commands.

Final testing recorded 184 NodeSem + 2653 DFG v2 + 223 original regressions = 3060 distinct passes with 0 failures/skips. Original/new CPU construction times in seconds were reentrancy 15.969/30.813 and access control 15.040/31.461. See artifacts/ns_p1_equivalence/equivalence.json for machine-readable evidence. The current acceptance plan is in acceptance_revision1/batch. The earlier batch is archived only. Binary carriers and short-check weights remain local. Source and textual acceptance records accompany the local commit. No automatic push.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB constraint applies only to local development. Server deployment and empirical testing remain pending. Formal S1 performance and GPU memory conclusions are unavailable. Stop at NS-P1 without automatically advancing to NS-P2.


### 2026-11-01 NodeSem NS-P1b completed (edited by Codex)

Two corrections under r5. An explicit 8-module training runtime lets execute strictly verify current code and verify check historical launches/receipts/artifacts. The new plan is v2. Previous v1 remains read-only. S0 still verifies the effective 8H runtime. S1 now uses a shared N(0,1) EmbeddingBag + shared LayerNorm(64) applied only to nonempty rows, adding only 128 parameters. The original S0 path is unchanged. All code and new artifacts reside in scripts/node_sem. Legacy DFG/author code, graphs/labels/folds, 8H and NS-P1 artifacts remain unchanged.

All 3074 tests passed. For reentrancy nodes fold0/G3R, r5 h0 per-type std was 0.433–0.540, meeting the scale threshold. Old and new S0 CPU runs of two epochs each were strictly equivalent. In one S1 CPU epoch, gradients for all 37 input parameter tensors were finite and nonzero, and checkpoint reload passed. The total was 3 CPU fits/5 epochs, excluded from formal results. Read-only checks passed for 60 historical S0 results, with SHA digests unchanged for all 118 original artifacts.

The user approved retaining label integrity reads in frozen assembly. Diagnostic statistics and thresholds exclude labels/scores. See diagnostic_scope_approval.json. Although r4 inputs were small, std after first-layer normalization was also close to 1. This round does not infer inability to learn or claim S1 improvement. See training_changes §73, PROGRESS and NS_P1B_REPORT.md for implementation and choices. A matrix-shape rounding issue in the new empty-row unit test was corrected without relaxing bitwise assertions.

The user plans final experiments on a server with sufficient GPU memory. The local RTX3050 4 GiB is only a current development constraint. The server has yet to be deployed or tested. This round includes only a local NS-P1b commit without an automatic push or transition to NS-P2. Weights and NPZ remain in local WSL. Code and textual evidence are included in the commit.


### 2026-11-01 NodeSem NS-P2 completed (corrected 2026-11-02 in NS-P2b, edited by Codex)

The original Chinese in this section was corrupted. After archiving its original bytes, we replaced the section while preserving all preceding and following content. Implemented AST node text, separate CodeT5 offline encoding, carrier superset alignment of the complete F3 manifest with F0/F3 and the S2 configuration. Code, tests, asset inventories and documentation reside in scripts/node_sem. Original DFG/HGT, labels, folds and 8H artifacts were unchanged.

The user approved a separate nodesem environment. Actual versions are Python 3.10.21/torch 2.6.0+cu118/transformers 4.46.3. The mando environment remains unchanged. Three affected user-site packages were restored to their original versions. Subsequent execution uses python -s/PYTHONNOUSERSITE=1. Official asset, revision and SHA inventories and side effect records were retained in full.

Four tasks × original/anonymized names yielded 8 sets, with F3 row counts of 12223/7892/18610/13693. The total was 104836 vector rows with 0 extraction fallbacks. Two independent encoding passes were bitwise identical, max error=0. Total encoding wall time was 218.936 seconds and maximum peak allocated memory was 419.496 MiB. All 24 producer checks, 8 modality loads/16 row alignment checks and 3110 original acceptance tests passed. See NS_P2_REPORT.md and training_changes section 74 for per-task extraction distributions, deduplication rates, truncation, GPU memory, timings and commands.

This stage excludes HGT training. S2 concat will be implemented in NS-P4. M2, LLM and distillation remain incomplete. Final experiments are planned on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development. Server deployment and empirical testing remain pending.


### 2026-11-02 NodeSem NS-P2 character encoding issue verified and corrected (edited by Codex)

The Chinese text in the preceding NS-P2 entry and the standalone report was written as ASCII question marks. The version pushed at f049d18e was also affected, ruling out a display-only issue in the terminal. We reproduced the substitution in the PowerShell ASCII pipeline. The original report contained 2,058 question marks and 0 Chinese characters. The previous byte consistency check omitted readability, an oversight in Codex’s document acceptance review. This entry retains the earlier text and adds a readable account. NS_P2_REPORT.md was rewritten from source code, JSON and CSV evidence. The original report remains in Git history.

NS-P2 completed 8 sets of text and CodeT5 vectors of dimension 256, covering 104,836 rows with 0 extraction fallbacks and bitwise-identical results across two encoding runs. The original acceptance suite recorded 3110 passing tests. The user approved a separate nodesem installation. The mando environment remained unchanged. The 3 user-site packages affected during installation were restored to their original versions. See training_changes section 75 and environment/installation_scope.json for detailed decisions and side effects. No HGT training ran. S2 concatenation awaits NS-P4.

SHA verification passed for 75 JSON/JSONL files, 33 sealed references, all text rows and 8 vector files. No text conflicts occurred across 19,746 groups of identical source nodes shared across tasks. Differences in anonymized numbering for identical statements across files follow the frozen 8G file-level rule. The plan remained unchanged. This still limits feature comparability and provides no basis for inferring model gains. See scripts/node_sem/artifacts/ns_p2_review_20261102/ for the audit. This round changed only documentation and added audit records. Code and sealed artifacts remained unchanged. No automatic push occurred.

The user plans to conduct the final experiments on a server with sufficient GPU memory. The local RTX 3050 with 4 GiB constrains only current development. Deployment and empirical testing on the server remain pending.


### 2026-11-02 NodeSem NS-P2b completed (edited by Codex)

Archived the original bytes of four corrupted document sections and rewrote them in place. The user approved preserving all bytes before and after damaged sections in three historical documents. Added doc_check outside the training runtime to validate UTF-8, consecutive question marks, replacement characters and explicit --expect-cjk. All 21 targeted tests passed. Protected writes now use ASCII-only escaped payloads + Python UTF-8, eliminating direct transmission of Chinese through Windows stdin.

CPU numbering diagnostics. Across four tasks, mean cosine similarities for anonymized variants of identical statements were 0.903835/0.922279/0.902175/0.912641. Random controls of the same type with different original text yielded 0.601283/0.624942/0.615706/0.637461. Original-name vectors for identical statements matched bitwise with cosine similarity 1. Numbering has a measurable effect, but this evidence is insufficient to infer F1 or revise the frozen 8G decision.

Residual vocabulary statistics. All four tasks had 0 non-vN, non-reserved code names and no re_ent/txorigin markers. The report corrects the template’s “not an identifier” description of data/number/min/max/sig/interfaceId. These are identifier nodes on the reserved list. String vocabulary is reported separately.

3113 passed, 0 failed, 0 skipped, 42 warnings. Read-only verification of 8 previous modalities and 8H passed. Original code/features/plans remain unchanged. Local commit only, with no automatic push or progression to NS-P3. See training_changes section 76, NS_P2B_REPORT.md and artifacts/ns_p2b/. Final experiments are planned on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to current development.


Precommit note. The generic `git diff --cached --check` flagged trailing spaces on blank context lines in the original `preexisting_document_edits.patch`. These spaces are part of the diff syntax. Only this historical archive was exempted from the trailing-space check to preserve the original bytes. Its SHA digest and staged bytes remained subject to strict checks. All other new code, readable documents and JSON passed staged formatting checks. The initial failure and restricted recheck are recorded in artifacts/ns_p2b/commit_validation.json. No algorithm or experimental output changed.


### 2026-11-02 NodeSem NS-P3a completed (edited by Codex)

Completed original-name StatementFacts, covering AST declarations/scopes, general behavior, lexical guards, one-level operation checks, exact frozen L1/L2/L3 evidence, semantic CFG order and declaration/function/contract summaries. New code and tests are confined to scripts/node_sem. The original DFG/HGT/tokenizer, graphs, labels, folds and 8H plan/results remain unchanged. The user specified original for future work. Previous anonymized results remain historical only. A paired original-name S0 baseline is required. See training_changes §77 and EXPERIMENT_POLICY.md for details and approved choices.

The final fact path is scripts/node_sem/artifacts/facts_v1/accepted_attempt2/, referenced by CURRENT.json. Initial artifacts in the root original/ were superseded and retained. Across four tasks, 52418 rows matched original-name text_v1 identities/order/SHA. Smoke testing on five additional categories with 50 source files and 2098 functions yielded 0 exceptions. All 3372 tests passed with 42 existing warnings. Verification of 22813 frozen files and the effective 8H runtime passed. Report NS_P3A_REPORT.md.

Corrected shared inheritance authorization and integrity, unknown modifiers, library call classification, missing state writes and ordering errors caused by aliases. Unknowns remain explicit. No claim of complete Solidity analysis is warranted. No compilation verification, vector encoding or training occurred. There are no F1 conclusions or progression to NS-P3b. The user plans final experiments on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to development. Server deployment and testing remain pending. CPU-only execution and a local commit this round, without automatic push.

### 2026-11-02 NodeSem NS-P3a2 completed (edited by Codex)

Fixed L2 non-state diagnostics marking entire functions unknown and unprojected nodes rendering whole summary groups unknown. Added per-field unknown_fields, full AST summaries and disjunctive sender guards. Frozen DFG/HGT/tokenizer, original graphs/labels/folds and 8H remain unchanged. Continue using original. See training_changes §78 and NS_P3A2_REPORT.md for three user-approved adjustments.

The accepted_attempt3 acceptance checks passed for 52418 rows across four tasks, with 0 unauthorized differences. State unknown counts fell to 78/10067, 32/6635, 75/7858 and 29/4664 (reentrancy contracts/nodes, access control contracts/nodes). CURRENT was switched. The earlier attempt2 retains unchanged SHA digests for all 36 files. All 3463 tests passed. Smoke testing on 50 files from five other categories yielded 0 exceptions. Verification passed for 22813 frozen files, the 8H runtime version and all input identities.

NS-P3b must encode each field according to unknown_fields. Unknown aliases, ambiguous declarations, missing projections and assembly retain conservative handling. No training/GPU use/compilation or new F1. Do not advance automatically or push. The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB constraint is local to development. Server deployment and testing remain pending.

### 2026-11-02 NodeSem NS-P3a3 completed (edited by Codex)

Corrected missed sender guards in positive-polarity conjunctions, erroneous counting of throw as an unknown state read, overwriting of known K/L/M evidence by unknown contributions and excessive scope of K unknowns. Added compatibility for dominator tree returns lacking entry. The user approved retaining valid existing non-sender equality combinations and treating array bases spanning Boolean operations as misparsing criteria. Differences under the earlier criteria and source evidence were retained.

The accepted_attempt4 checks passed for 52,418 rows across four tasks. Changes affected 1,400 within-task row instances, with 0 unauthorized differences. State unknown counts became 68/22/43/21 and K unknown counts 105/85/33/15 (reentrancy contracts/nodes, access control contracts/nodes, same denominators as before). For buggy_2/3 changeOwner, unprotected write function counts changed from 2→1. Labels were unchanged. CURRENT was switched. The earlier attempt3 retains unchanged SHA digests for all 23 files.

All 650+2653+223=3526 tests passed with 0 failures/skips and 42 existing warnings. The 52 Oracle cases and smoke tests across five categories and 50 files passed, with 0 consistency differences for correctly grouped conditions. Read-only verification passed for 22,813 frozen files and the 8H runtime. See NS_P3A3_REPORT.md and training_changes §79 for detailed denominators, individual effects, decisions and commands.

Continue using original. NS-P3b must consume per-field unknown_fields. Earlier anonymized 8H scores cannot serve as the paired baseline for original-name experiments. No training/GPU use/encoding/compilation or automatic progression or push. The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. No server deployment this round.


### 2026-11-02 NodeSem NS-P3b completed (edited by Codex)

Original-name accepted_attempt4 facts yielded 52,418 rows each for original-name and locally masked CTX, with 8 sets of 256-dimensional encodings. STATIC comprised four sets of dimension 243. The user approved separate encode_ctx to preserve the previous CODE source SHA, read-only auxiliary alignment of AST signatures/identifiers and a final length fallback retaining tags. Following interruption, approval covered preserving the state, reusing the first success and completing the remaining 7 items in a new attempt without changing models or parameters. See training_changes §80 and decisions.json.

All 8 sets matched bitwise across two encoding passes, max error=0. Residual masked identifiers totaled 0 in the full scan. S3/S4 dimensions were 514/758. Across G0/G3R and both CTX variants, all 32 actual assembly checks passed. All 3609 tests passed with 42 existing warnings. Verification of prior CODE, 8H and 22,813 frozen files passed. See NS_P3B_REPORT. The artifact CURRENT links to an explicit index of reused/new encodings.

The primary view remains original, with the anonymized interface retained for future comparisons. Masked is only a local CTX control. The checked_call summary was absent from this round’s field table and remains unused. No HGT training/F1/NS-P4. The user plans final experiments on a server with sufficient GPU memory. The 4 GiB limit applies only to local development. No server deployment this round. Local commit without automatic push.


### 2026-11-02 NodeSem NS-P3b2 completed (edited by Codex)

Following r13, two STATIC columns for checked operations and three-valued corrections for B/C/D increased dimensionality from 243→245. CTX function entries and parameter origins changed from unknown→entry. Original-name and locally masked views each had 52418 rows re-encoded. All 8 sets matched bitwise over two passes. Existing facts, graphs, labels, DFG, HGT, tokenizer and 8H remained unchanged. For the 4 tasks, helper counts were 214/103/271/105, with 0 unauthorized column or text differences.

Tests yielded 3628 passes and 42 existing warnings. All 32 real carrier combinations passed, with S3/S4=514/760. Previous CODE, the effective 8H runtime and 22813 frozen files passed verification. The new CURRENT points to ns_p3/attempt_b2 and prior artifacts remain intact. See training_changes §81 and NS_P3B2_REPORT for decisions, commands and failed fixtures. Of 468 remaining unknown FROM values for reentrancy, 439 reflected L1 fallback and 29 were loop updates without relative distances. None was arbitrarily labeled entry.

The primary view remains original. The masked view controls only CTX names. There was no HGT training, new F1 result or progression to NS-P4. Changes were committed locally without automatic push. Final experiments will use a server with sufficient GPU memory arranged by the user. The RTX3050 4 GiB limit is local only. The server remains untested.


### 2026-11-03 NodeSem NS-P4 fusion and single-epoch acceptance (edited by Codex)

Completed original-name fusion configurations S2/S3/S4/S4g/S4-noG, locally masked CTX controls S3m/S4m and registration of original-name S0o/S1o. Integration covers concat/gated fusion, missingness masks, modality dropout with local RNG and layers=0. Existing S0/S1 parameters and forward paths remain intact. STATIC retains the 245 dimensions from NS-P3b2. S3/S4 carriers have 514/760 dimensions.

The user approved separate acceptance checks for mathematical equivalence under floating-point arithmetic and bitwise determinism within the same implementation. Two single-epoch GPU probes were authorized after CPU acceptance. All 8 original-token bitwise checks passed across four tasks with G0/G3R. Reentrancy node S0o initializations matched 8H S0 bitwise. All 7 real reentrancy node fold 0 configurations passed single-epoch CPU checks with finite losses, nonzero projection gradients in each modality, matching shared initializations and matching predictions after best/last reload. Formal fits totaled 0.

GPU acceptance failed at this stage. S1o completed 1 training epoch and inner_val computation and saved best. The next resource check stopped execution when minimum free memory reached 88 MiB. Last checkpoint, final scoring and reload consistency checks remain pending. PyTorch peak allocated=1852.972 MiB and reserved=2074 MiB, with 3456 MiB free before launch. No OOM was recorded. S4 did not start under the rules and no retry occurred. The complete state and 111 samples are preserved. The gpu_stop_audit.json record verifies only that the stopping rule worked. GPU model acceptance remains outstanding.

Implementation and CPU acceptance are complete, while GPU resource constraints block full NS-P4 acceptance. Further verification requires explicit scheduling in an appropriate resource environment. This stage retained the thresholds and performed no automatic retries.


GPU resource probes accepted 0/2. S1o: min_free=88.0 MiB; stopped: MemoryGateError('Whole-card free memory below 100 MiB: 88.0 MiB'); S4: min_free=not run MiB;

Final tests yielded 784+2653+223=3660 passes, 0 failures or skips and 42 existing warnings. Failure records for the fixture list+tuple error and missing prepare directory were retained. The preparation error preceded fitting. A new attempt2 was created after correction. See NS_P4_REPORT and training_changes Section 82 for detailed files, approved choices, timings, memory, gradients, receipts and commands.

Original DFG/HGT/tokenizer, graphs, labels, splits and existing features remain unchanged. Single-epoch implementation checks provide no basis for claiming improvement. S4-noG disables only HGT message passing, while CTX/STATIC retain semantic information. S3m/S4m mask only local CTX and CODE retains original names. Formal original-name planning and baseline integration are deferred to NS-P5. Previous anonymized 8H results cannot serve as a paired original-name baseline. No automatic progression occurred.

Final experiments will use a server with sufficient GPU memory arranged by the user. The RTX3050 4 GiB limit applies only to local development. This stage included no server deployment or testing. Artifacts remain in the WSL worktree without extra copies on drive C. The three records received append-only updates, UTF-8/CJK checks and verification of prior prefix SHA digests. Changes were committed locally without automatic push.


## 2026-11-03 NS-P4b dropout correction and GPU acceptance (modified by Codex)

Execution followed PROMPTS r15 with input 48d83d1b. Adding ntype to the dropout seed preserved reproducibility within types, evaluation counters and the global RNG state. All 274 previous attempt2 files retained their SHA digests. The new entry point reuses the frozen fit procedure and step-zero initializations without changing DFG/HGT/tokenizer, original graphs, labels, features or splits. Only the new plan replaces the earlier 100 MiB stop threshold with a local_dev warning. Launch still requires ≥3000 MiB. Reserved memory above 1.25 times the corresponding 8H value triggers only a warning. Errors still halt execution.

The user approved a tensor-scale relative difference formula for logits, with elementwise differences separately reported. The first S3 attempt failed at step 0 before training because stage logging used create-only writes. JSONL appending was fixed and execution resumed in attempt3/resume2 with explicit approval. The original plan, failure and initializations remain intact. All 6 CPU and 6 node-level GPU single-epoch checks passed, covering shared initializations, modality gradients, best/last checkpoints and matching reloads on both scoring splits. S4/S4g passed both 1e-4 thresholds in GPU evaluation with TF32 temporarily disabled. The last_gates tensor resided on CPU and valid rows were normalized.

Contract GPU passed: 2; OOM: 0. Tests: 805+2653+223=3681 passed; 0 failed/skipped; 42 existing warnings.

See NS_P4B_REPORT.md, attempt3/resume2 and training_changes §83 for full resource differences, parameter counts, timings, raw records and commands. Historical resource CSV hashes matched original receipts. Read-only checks passed for 354 effective 8H source files and load. Free memory at launch cannot rule out other processes. Historical resource differences cannot isolate causal feature effects. These were informal 1-epoch functional checks only, without model selection or progression to NS-P5.

The primary view remains original. Local masking controls only CTX. Historical anonymized 8H scores cannot serve as paired original-name baselines. The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB constraint applies only to local development. This stage included no server deployment or testing. Three documents received append-only updates. WSL artifacts were not copied separately to drive C. Changes were committed locally without automatic push.


## TF32 diagnostics and second explicitly authorized resumption

During resumption 1, S1o/S2 GPU runs succeeded. S4 failed step-zero forward acceptance at default precision with maximum absolute difference 0.00106704235 and tensor-scale relative difference 0.000577034082. Training had not begun and the next five tasks remained unstarted. The user authorized independent diagnostics with 1 CPU and 3 GPU evaluations and no optimizer. Default GPU repetitions agreed bitwise. Disabling TF32 yielded absolute difference 8.34465027e-7 and relative difference 4.51261152e-7. Parameter digests remained unchanged and original TF32 settings were restored. Precision settings therefore appear to explain most of this discrepancy, without establishing bitwise equivalence for all CUDA operations.

The user initially selected “Stop” by mistake and then explicitly corrected the choice to “I clicked the wrong option. Proceed as you recommended.” Under this corrected authorization, the new resume2 plan preserved the earlier failure, plan/seal and exact previous driver sources. It reused 6 CPU and 2 GPU success receipts and continued only the remaining 6 GPU tasks. Both absolute and tensor-relative thresholds remained 1e-4, but acceptance now compared identical initializations during CPU evaluation and GPU evaluation with TF32 temporarily disabled. Default TF32 differences are reported separately. Default GPU precision did not pass this threshold. A finally block restored the original matmul/cudnn TF32 settings (both true) before training. The settings were rechecked after the complete fit. Training computations, parameters, seeds, model and data remained unchanged, with TF32 enabled for training.

The independent p4b_parity_diagnostic.py entry point never called the trainer. Parameters, the original plan and evidence remain available. Step-zero diagnostics and single-epoch fits were counted separately and excluded from new seed experiments. Diagnostic or fit errors still halt execution without automatic tolerance relaxation.


## 2026-11-03 NodeSem NS-P5 original-name N-A plan completed (modified by Codex)

Under r16, artifacts/batch_NA_v1 was sealed with {S0o,S1o,S2,S4} × {G0,G3R} × 30 folds = 240 planned new fits. Training runs totaled 0 and CUDA was never initialized. Strict CPU reloading covered 32 carrier sets and 240 step-zero initializations. For 32 fresh fold1 comparisons, parameters matched bitwise. Original tokens matched in 16 comparisons. All S0o parameters and parameters shared by other configurations used the corresponding 8H step-zero anchors. Earlier anonymized scores do not serve as paired original-name baselines.

The user authorized a local RTX 3050 pilot, a separate server batch and reuse of untrained structures after demonstrating equivalence. The plan retains the grouped nested protocol, inner_val selection of best, final outer_test scoring, L-audit, seed 1 and default TF32. Devices remain fixed within comparison families. G0+S4 includes DFG-derived features, precluding its use as a DFG-free control. Non-SolidiFI positive node counts of 32/20 were verified.

All 3722 tests passed with 0 failures/skips and 42 existing warnings. Verification of 8H, earlier P4 and three document prefixes passed. Preparation took 52.6 minutes. The nominal formal fit estimate of 8.03–8.68 hours depends on assumptions only. For contracts, S4 minimum free memory during one epoch was 44 MiB. Full-run stability cannot be guaranteed.

New files include batch_na.py, p5_prepare.py and test_batch_na.py. Earlier runners and frozen code remain unchanged. The authorization template defaults to false. NS-P5A binds its worker and authorization separately without changing earlier seals. See NS_P5_REPORT and training_changes §84 for choices and commands. The user plans to use a server with sufficient GPU memory for final experiments. The local 4 GiB limit applies to development. The server has yet to be deployed and tested. Large artifacts stay in WSL without extra writes to drive C. The commit is local with no automatic push or training.


## 2026-11-03 NodeSem NS-P5A integration and pretraining checks in progress (modified by Codex, AI)

Under PROMPTS r18, additions include an original-name N-A worker, direct loading of sealed carriers, a serial controller with separate processes, and entry points for final statistics and attention analysis. Earlier plan/seal, initializations, graphs, features, DFG/HGT/tokenizer and trainer remain unchanged. The target is 240 jobs. Training remains incomplete.

The user approved running two formal pilots first and then completing the 40 primary comparison jobs. Only a confirmed external SIGTERM/SIGHUP permits one rerun from the same initialization after preserving the original state. Stop for any other error or interruption of unknown cause. decisions_P5A.json records the original decisions. See training_changes §85 for the implementation and commands. The formal configuration excludes the P4 override of 1 epoch.

Unit regression tests recorded 3759 passes, 0 failures/skips and 42 existing warnings. Verification of 32 carrier groups and 6 nonformal CPU fits continues. Formal GPU training has yet to start. The Windows machine is plugged in with automatic sleep and hibernation set to Never. Power settings were unchanged. Subsequent execution will run in the background under tmux, with status/progress records independent of the conversation and network.

The user plans to run final experiments on a server with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns development only. Local and server batches will remain separate without pooling or selection by performance. The server was neither deployed nor tested here. Original names are primary. Anonymized 8H provides only a step-zero anchor and historical reference, outside the paired comparison. Artifacts remain in WSL without additional copies on drive C.


## 2026-11-04 NS-P5A formal batch in progress (modified by Codex, AI)

All training prerequisites now pass. In 32/32 groups, sealed and freshly computed carriers matched bitwise, as did models initialized with the same seed. All 6/6 nonformal CPU equivalence fits passed. Unit regression tests recorded 3759 passes, 0 failures/skips and 42 existing warnings. This entry updates the earlier prelaunch status without altering the original text.

The formal run has a sealed execution_revision and separate authorization. The earlier plan/seal remains unchanged. Both formal pilots passed verification. Reentrancy node G3R/S4/fold0 took approximately 179.5 seconds over 22 epochs with at least 397 MiB free. Reentrancy contract G3R/S4/fold0 took approximately 218.2 seconds over 17 epochs with at least 74 MiB free. Reloading best/last reproduced both sets of predictions. Default TF32 remained enabled. Both pilots count toward the 240 fits. Under local_dev_v1, 74 MiB triggered memory_tight without an unauthorized configuration reduction or stop.

At this update, the controller has accepted 40/240 fits and is running reentrancy node G3R/S1o/fold9. See batch_NA_v1/controller_status.json for authoritative progress. The first 4 reentrancy node fits averaged about 162.66 seconds. Extrapolating to 10.84 hours for the batch provides only an early estimate, excluding 120 post-training attention evaluations. No completion time is guaranteed. No F1 aggregation occurs during training.

Training runs serially on one GPU in the nodesem-na-v1 tmux session, independently of the Codex session and network. The Windows machine is plugged in with AC sleep and hibernation set to Never. No settings were changed. Failures stop execution and preserve the current state. Only an approved, confirmed external SIGTERM/SIGHUP permits at most one rerun. No training failure has been recorded so far.

The new standalone finish_delivery.py writes NS_P5A_REPORT, appends three final records and commits an explicit list of small files locally only after controller completion and successful verification of 240 formal receipts, 120 attention results and all referenced SHA digests. It cannot initiate training, read interim F1 or push. delivery_revision separately records finalization source files and document prefixes. If the user subsequently changes documents, HEAD or the staging area, finalization refuses to commit automatically and retains results for review. The script operates outside formal computation and preserves the sealed runtime sources.

The final server experiment will use a separate batch on a device with sufficient GPU memory under the same preregistration. The RTX 3050 4 GiB constraint applies to current local development only. The two batches will remain separate without pooling or selective reporting. Original names are primary. Anonymous 8H serves only as historical reference and step-zero anchor. N-B, multiple seeds and server experiments are outside this stage. Artifacts remain in WSL with no additional copies on drive C.


## NS-P5A N-A complete (modified by Codex, AI)

<!-- NS-P5A_FINAL_DELIVERY_V1 -->

All 240/240 original-name formal fits and 120/120 G3R best-checkpoint attention evaluations passed verification. The two formal pilots counted toward the 240 without retraining. Bitwise comparisons of 32 carrier/model groups and 6 CPU equivalence fits passed. Unit regression tests recorded 3759 passes, 0 failures/skips and 42 existing warnings. Every formal configuration field matched the plan. All checkpoint/prediction reload and device/TF32 consistency checks passed.

For the primary endpoint, reentrancy node G3R, S4−S0o was +0.1474 percentage points, with 8/0/2 improved/tied/declined folds and Holm-adjusted p=0.0742188. Selection of S*=S2 used only inner_val. Reporting distinguishes best from last, fold means from OOF, and original labels from L-audit. See NS_P5A_REPORT.md and batch_NA_v1/reports for full tables, statistical limitations and commands.

The final server replication will use a separate batch under the same preregistration. The local 4 GiB constraint applies only to current development. Results will remain separate without pooling or selection by performance. No N-B run, multiple seeds, seven-category extension, server run or automatic push occurred.


## 2026-11-04 NS-P5A supplementary finalization checks (modified by Codex, AI)

All 240 formal fits and 120 attention evaluations completed with 0 failures, external interruptions or retries. The independent finalization script generated the report and final entries in three documents. The local commit stopped at git diff --cached --check because the frozen CSV uses standard CRLF and Git flags the final CR as trailing whitespace by default. The command-specific check git -c core.whitespace=cr-at-eol diff --cached --check passed. No CSV conversion, training or reporting code changes, changes to existing seals or result bytes, or retraining occurred. delivery_failure_295895.json and earlier logs were retained. delivery_recovery.json was written separately before the local commit was completed. There was no automatic push.

Interpretation. On G3R, S4 increased mean best BF1 relative to S0o by 1.6789/0.3284/0.1474/0.0076 percentage points for reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, respectively. The primary reentrancy node endpoint improved on 8 folds and declined on 2. Holm p=0.07421875 fails the adjusted significance criterion of 0.05. CODE-only S2 achieved 99.8265% on reentrancy nodes, exceeding the S4 score of 99.7721%. The reference S* selected by inner_val was also S2. The evidence therefore does not establish that joint CTX+STATIC augmentation outperforms CODE.

Pooled non-SolidiFI nodes are reported separately. For reentrancy, S0o→S4 changed TP 20→25, FP 11→7, FN 12→7 and BF1 63.49%→78.13%. Access control changed TP 0→2, FP 3→10, FN 20→18 and BF1 0%→12.5%, still missing 18/20 positives. Overall scores above 99% do not establish adequate performance on real-world source files. This stratum provides small-sample diagnostic evidence without independent replication. The preregistered primary best result stands even when last scores higher. At last, reentrancy node S4−S0o was -0.0326 percentage points, reversing the small positive change at best.


## 2026-11-04 NodeSem NS-P6 plan sealing completed (edited by Codex)

N-B preparation criteria were met. S3/S4g/S4m×G3R and S4-noG×G0 (0 layers) total 120 jobs. All 16 carrier sets and 120 zero-step initial states underwent strict CPU reloads. Bitwise verification passed for 16 sets comparing fresh/reused untrained structures and 16 sets checking fast assembly paths. All 240 N-A formal receipts and references passed read-only acceptance. Earlier source code, plans and results were unchanged. All 3801 tests passed with 0 failures/skips and 42 existing warnings. For 8H, 354 frozen source files and the effective amendment remained consistent.

The user approved separate N-B scheduling adaptation reusing the original construct/run_core/receipt verification. Overall S3−S2 and the additional post hoc stratification in r19 are distinguished by historical provenance. The primary view is original. S4m masks only CTX, and S4-noG still contains dependency-derived features. See training_changes §86, NS_P6_REPORT and NS_P6_README for detailed implementation and decisions.

The new batch artifacts/batch_NB_v1 contains the plan/seal with a false authorization template. Formal fits and GPU forward passes both totaled 0. PROMPTS §5.9 requires separate authorization before training. Gate/attention reporting and N-B-specific aggregation still require integration. Readiness of 120 fits cannot establish report completion. The N-A-based fit estimate of 4.93–9.25 hours serves only for resource planning.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. The server remains untested and requires a separate batch. Do not combine results. PT/NPZ remain in WSL. Updates to three documents were append-only. Local commit this round without automatic push or advancement to NS-P7.


## 2026-11-05 Targeted cleanup of N-A test weights (edited by Codex)

The user requested deletion of unnecessary weights as recommended. After verification, under batch_NA_v1/acceptance/cpu, the 6 completed informal CPU short checks had only their 12 best/last files removed, totaling 984,787,764 bytes (approximately 939.17 MiB). Verified SHA, path and completion status per file before deletion. N-A/N-B JSON contained no structured path references to these files. Retained cpu_proof, predictions, logs, summaries and original acceptance records. Original plans/execution amendments remain unchanged. Storage used by the original CPU test weights has been released. Those short checks can no longer be reloaded directly. Formal results are unaffected.

All N-A formal best 240, last 240 and zero-step initial states 240 were retained. No N-B weights or other data were deleted. N-B remained active after cleanup, with 48/120 complete at inspection and no errors. The user had explicitly authorized “training”. Launch records appear in batch_NB_v1/execution_decisions, authorization and launch_execution.json. This entry does not establish full training or final report acceptance. See scripts/node_sem/artifacts/cleanup_NA_cpu_weights_20261105/ for the cleanup inventory and verification.

Space was released inside the WSL filesystem without shutting down WSL or compacting the VHD. Host disk free space may not increase immediately. The final server run requires a separate batch. The local 4 GiB limit applies only to current development. Do not change computational versions, commit or push during training.


## 2026-11-05 Independent review of the N-A/N-B comparison design (modified by Codex, AI)

This review only evaluates and documents the design. It leaves the active N-B run, configuration, splits, training computations and earlier conclusions intact. Evidence includes completed N-A reports/report.json, NS_P5A_REPORT, both batches’ plan/spec and init.py/adapter.py. Selection used no interim N-B scores.

Assessment. The S0o original-input baseline, S1o simple learnable token baseline, S2 strong CODE-only baseline and S4 complete design each serve a distinct purpose. S3 separates conditional CTX and STATIC increments. S4g examines fusion. S4-noG tests the need for message passing. S4m diagnoses names locally within CTX. The main issues concern the roles and interpretation of comparisons more than the number of configurations. Crossing all variants with all graphs and tasks increases costs and need not be repeated mechanically. Retain every frozen fold and task in this batch.

Verified limitations. S2 has modality_dropout=0 and S3/S4 have 0.1. Thus S3−S2 changes both inputs and modality regularization and cannot isolate a causal effect of CTX. HGT and classifier initializations are shared, but seeds for new adapters include spec.digest. Common adapters need not match bitwise across configurations, warranting caution with small single-seed differences. S4-noG retains DFG-derived CTX/STATIC and removes only message passing. S4m masks only CTX and retains original CODE names, so it cannot establish name independence of the complete model. S4−S3 measures only the increment from adding STATIC with CTX already present. It tests neither STATIC alone nor its full interaction with CTX. There is no current need to add every combination automatically.

For N-A on G3R, differences in mean best BF1 for S4−S2 were −0.6371 percentage points for reentrancy contracts, −0.7333 for access control contracts, −0.0544 for reentrancy nodes and −0.0520 for access control nodes. These single-seed descriptions cannot establish that STATIC or CTX is harmful in itself. Reporting only S4 gains over S0o would overlook the strong S2 baseline. The primary endpoint S4−S0o had Holm p=0.07421875 and did not reach adjusted significance.

Complete the current 120 jobs and close further expansion. Focus on whether S2→S3→S4 and S4g yield consistent, interpretable benefits. Continue separating supplementary original-label metrics from L-audit, best from last and the two source strata. For server planning, distinguish primary results, component ablations and supplementary diagnostics first. Only if semantic attribution is required, request harmonization of the relevant regularization and shared adapter initializations, then seal a separate plan. Do not silently modify the current batch. Final selection must use inner_val. Iterative changes informed by the same outer results preclude claims of independent confirmation. Prioritize replication of a few key methods and more discriminating evaluation. New seeds, data or design changes require separate authorization.


## 2026-11-05 NS-P6 N-B completion report (modified by Codex, AI)

All 120/120 formal N-B results passed verification. Including 240 N-A references gives 360 results. New read-only best diagnostics totaled 90, including 30 S4g gating analyses. Additional training in this reporting stage totaled 0. All 3837 regression tests passed. The 354 frozen 8H sources remained unchanged. See scripts/node_sem/NS_P6_REPORT.md and batch_NB_v1/reports/ for detailed results, commands and limitations.

S3 gains over S2 were very small. S4 declined relative to S3 at best in all four tasks. Gating improvements were inconsistent. On reentrancy nodes, S4 improved by 1.5981 pp over the zero-layer version, with gains in all 10 folds. S4m showed small node-level gains and contract-level declines, which cannot establish superiority of full anonymization. Report best/last and the non-SolidiFI subset separately without reselection by outer scores. Retain the qualifications about dropout and adapter seed confounding. Further expansion is paused.

The sole formal failure involved GPU memory sampling on access control node S4m fold8. Separate authorization allowed one successful rerun from the same initialization. The original attempt and 115 preceding successes remain intact. Currently 480 formal N-A best/last checkpoints are missing for reasons yet to be determined. Receipts and non-weight artifact SHA checks passed. Metrics were recomputed from sealed predictions. N-A reloadability cannot currently be claimed. The earlier record of removing 12 CPU test weights cannot explain this absence. Verification passed for 240 formal N-B checkpoints.

The original plan, inputs and training computations remain intact. New analyses are sealed separately. The planned final server experiment retains a separate batch with sufficient GPU memory and no pooling with local results. This stage starts neither NS-P7 nor new training. There is no automatic push.

Supplement. Mean CODE gates for S4g ranged from 0.357 to 0.495, showing no general collapse to CODE-only. First-layer attention proportions for multiple neighbors were summarized consistently. The N-A portion uses historical summaries in read-only mode. Rechecking 360 training logs confirmed that best strictly minimized inner_val loss and checkpoint selection did not use outer F1. See item 12 in the completion section of NS_P6_REPORT for detailed tables.


## 2026-11-05 NS-P6c correction to weight provenance (modified by Codex, AI)

According to the user-provided explanation in PROMPTS.md r20 §5.9c, the user personally deleted the 480 formal N-A best.pt/last.pt files to save space. The earlier entry stating that the cause was unknown retains the facts available at that time. This entry documents the subsequently confirmed explanation without rewriting earlier text. The exact deletion time was not supplied and is left unspecified. N-A receipts, predictions and metrics retain SHA bindings. Weight deletion leaves the reported values unchanged. Attention diagnostics were completed and sealed before deletion. N-A models cannot currently be reloaded and require retraining in the server batch. batch_NB_v1/historical_weight_availability.json remains intact. The new explanation resides in artifacts/ns_p6c/na_checkpoint_note.json.

### Subsequent weight retention and Git archiving rules

Retain N-B best weights at least until NS-P6c diagnostics are complete. The user will decide on deletion afterward. No deletion this round. Before deletion, generate and verify a per-file path, size and SHA256 index. After deletion, append the actual scope and reload limitations. All 120 successful N-B best files are indexed. Files from previous failed attempts remain preserved and are excluded from the count of new formal models.

Future Git archives include only code, plans/seals, receipts, reports and SHA indices. Keep large reconstructable JSON files such as per-row carrier manifests and million-row indices local, recording SHA digests and generation commands in Git. Do not upload weights, NPZ files or pretrained models. Do not rewrite existing Git history or automatically remove previous artifacts. At inspection, shared .git occupied 809,223,604 bytes (approximately 771.74 MiB). This excludes other runtime artifacts in this working tree.

The user plans formal final experiments on a server with sufficient GPU memory. The local RTX3050 4 GiB limit applies only to current local development and pilot experiments. Verify the server separately and seal an independent batch. Do not combine local and server results or selectively report the better scores.


## 2026-11-08 NS-P6c complete (modified by Codex, AI)

The gating mechanism is active. Products of gate weights and projection norms were verified for each model. Joint removal of CTX and STATIC changed 476 outer predictions across four tasks, including 9 positive non-SolidiFI nodes. Decisions about using these inputs should consider task-specific intervention sensitivity in addition to gate weights. The figures below describe the linear predictability of STATIC from CODE/CTX and additional signals outside SolidiFI. They provide conditional descriptive evidence without establishing semantic causality. Counts of STATIC bits with mean fold AUC ≥0.95 relative to estimable bits were as follows. Reentrancy contracts had code 92/118, ctx 107/118. Access control contracts had code 84/119, ctx 99/119. Reentrancy nodes had code 89/115, ctx 103/115. Access control nodes had code 75/111, ctx 87/111. Outside SolidiFI, mean BF1 differences for CODE+STATIC relative to CODE were 2.1818 pp for reentrancy nodes (10/10 estimable folds) and -0.3968 pp for access control nodes (9/10 estimable folds). A small number of estimable folds cannot establish stable gains.

The 30 S4g best checkpoints completed 120 read-only forward passes. Full predictions were reproduced and SHA/state/binding and parameter consistency before and after execution were verified. Unavailable S4 weights were skipped as approved. Redundancy probes for four tasks and non-SolidiFI signal probes for both node tasks finished. Empty and single-class folds were explicitly marked without changing splits. Regression tests recorded 3853 passes with 42 existing warnings. The 354 frozen 8H sources were unchanged. See scripts/node_sem/NS_P6C_REPORT.md and artifacts/ns_p6c/ for new code, commands, fold-level results and limitations. Evidence records the three user-confirmed clarifications and the reason for deletion of N-A weights.

Additional HGT training totaled 0. NS-P7 did not start. No weights were deleted. The SHA index covers 120 successful N-B best checkpoints. The user plans a separate server batch with sufficient GPU memory. The local 4 GiB limit applies to development only. Results remain separate.


Report assembly revision (2026-11-08, Codex). The first reporting entry point raised a duplicate keyword error because metrics and prediction change statistics both included sample count n. The failure preceded summary output and did not affect evaluation or probes. The original entry point, plan/seal and finalization_binding remain intact. The v2 entry point checks equality of n before combining fields. New regression tests cover inconsistent sample sizes and unexpected field overlaps. Only report generation was repeated. No model or probe was rerun. See reporting_revision.json for the revision binding.


CPU scheduling revision. The user approved preserving the original attempt, reusing completed access control node fold0 and running the remaining 29 folds in parallel. The original plan/seal and p6c_core.logistic_probe remain unchanged. The feature cache matched bitwise, and tests confirmed item-by-item agreement between the scheduler entry point and original function. The earlier 4 serial CPU processes were terminated with explicit authorization. Results exclude incomplete intermediate computations. The table counts only completed C candidate fits included in the final report. See cpu_parallel_revision/ for the revision, original processes, file SHA digests and logs. This work involved neither repetition under a new seed nor resumed HGT training.


## 2026-11-08 NS-P6c2 complete (modified by Codex, AI)

Among applicable nodes, the counts of STATIC bits with CODE mean fold AUC ≥0.95 relative to estimable bits were 66/136 for access control contracts (48.53%, 136 eligible bits), 67/134 for access control nodes (50.00%, 137 eligible bits), 81/142 for reentrancy contracts (57.04%, 142 eligible bits) and 85/136 for reentrancy nodes (62.50%, 137 eligible bits). The three weakest semantic parent groups per task were ranked by the median of the mean fold AUCs of their bits. Reentrancy contracts had H=0.8214, D=0.8641, M=0.9001. Access control contracts had H=0.7761, I=0.8771, D=0.8787. Reentrancy nodes had H=0.8613, D=0.9023, I=0.9106. Access control nodes had H=0.8331, C=0.8678, D=0.8921. Low values cannot establish absence of this information in CODE. Nonestimable groups cannot be classified as unpredictable. Restricting the analysis to non-SolidiFI statement and condition nodes yielded the following contrasts. For reentrancy nodes, static minus code gave BF1 2.1429 pp and AUC 0.0681 (10/10 folds). For reentrancy nodes, code_static minus code gave BF1 4.1429 pp and AUC 0.0442 (10/10 folds). For access control nodes, static minus code gave BF1 -1.8519 pp and AUC 0.0485 (9/10 folds). For access control nodes, code_static minus code gave BF1 -1.0582 pp and AUC 0.0650 (9/10 folds). This small-sample, fixed-seed descriptive diagnostic cannot establish HGT gains or definitive causal effects.

Using schema.applicable corrected the node-type confounding of the earlier all-row probe. The CTX measure is now termed facts encoding fidelity. CPU diagnostics completed across 30 folds without loading or training HGT. Earlier graphs, features and NS-P6c results remain unchanged. All 3973 tests passed. See scripts/node_sem/NS_P6C2_REPORT.md and artifacts/ns_p6c2. Final experiments will use a separate server batch with sufficient GPU memory. Local GPU memory limits affect development only. NS-P7 remains deferred.


## 2026-11-08 NS-P7 pilot on 50 functions complete, acceptance threshold missed (modified by Codex, AI)

LLM prompt-layer a_k numbering was implemented over original-name sources. Graphs, CODE/CTX/STATIC, HGT, labels and splits remained unchanged. From 254 source SHA identities, 7,670 distinct functions yielded 4,485 distinct prompts. The fixed sample of 50 functions (26 outside SolidiFI, including 10 functions containing positives) ran locally on Qwen2.5-Coder-3B-Instruct Q4_K_M in approximately 242.35 seconds. JSON generation succeeded in 50/50 cases with 0 retries and 0 OOM events. Median faithfulness was 0.6667. The proportion ≥0.5 was 80/123=65.04%. Precision was 75% for external_call and 72.34% for state_update. The prespecified gate was missed. Full generation and subsequent teacher/student work stopped.

The user approved minimal backend installation, the role denominator and conservative handling of unknowns. Additions were confined to the nodesem backend and batch-specific CUDA libraries. Existing packages and mando remained unchanged. The original access_check diagnostic incorrectly used guards describing protected scope. The 0% result cannot be interpreted as recognition accuracy. See NS_P7_REPORT.md and the independent review record for the correction status. Final regressions recorded 3993 passes and 42 existing warnings. 8H and 354 frozen source files matched. See scripts/node_sem/NS_P7_REPORT.md and artifacts/llm_v1 for details. Final experiments still require a separate server batch with sufficient GPU memory. Local memory limits affect development only. NS-P8 did not start.


## 2026-11-08 NS-P7b second pilot on 50 functions (modified by Codex, AI)

The pilot missed the previously sealed threshold. Responses from the original 50 functions served only for post hoc diagnostics, preserving the first failure. The new seed=2 sample shared no source-function SHA identities with the first. Model, backend and inference settings were retained. Revised metrics address subscript reads, the external Boolean primary metric and self_condition. describe_v2 adds root variable conventions and contract headers. judge_v2 was registered only. See scripts/node_sem/NS_P7B_REPORT.md.

Final tests recorded 4033 passes. The earlier 256 artifacts and 354 frozen source files passed verification. No full generation, teacher encoding or training occurred. Final experiments still require a separate server batch with sufficient GPU memory. The local 4 GiB limit applies only to development.


## 2026-11-08 NS-P7c full run in progress (modified by Codex, AI)

Under PROMPTS r26 and the user's instruction to “continue the current training for now,” the existing NS-P7c batch is proceeding with the current grouped inner/outer splits, L-audit and original names as primary inputs. The GPU is performing describe_v2 inference with the frozen 3B LLM. No HGT or LLM parameter training is involved. Both pilot failures remain on record. The user elected to proceed with full execution after being informed.

Independent background generation runs under PID 718695. Follow-up controller PID 719581 waits for successful generation before serial postprocessing, BGE teacher vector encoding, CPU ridge and logistic regression diagnostics and reporting. Failure stops execution without automatic retry or entry into NS-P8a. Full results remain pending. No diagnostic scores are reported prematurely.

Regressions recorded 1190 NodeSem, 2653 DFG v2 and 223 earlier DDG/graph_utils passes, totaling 4066. Read-only 8H loading and verification of 354 frozen source files passed. The user approved the ridge alpha grid and integration of per-task teacher.npz/manifest files with an overall index. Final experiments will run as a separate server batch with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns current development only.


## 2026-11-08 NS-P7c complete (modified by Codex, AI)

Ridge regression cosine similarity versus the same-type mean was 0.8790 / 0.8181 for access_control_contract, 0.8772 / 0.8298 for access_control_node, 0.8784 / 0.8162 for reentrancy_contract and 0.8854 / 0.8254 for reentrancy_node. For access_control_node, STATIC+TEACHER−STATIC yielded BF1 1.4815 pp and AUC 0.0730. For reentrancy_node, STATIC+TEACHER−STATIC yielded BF1 2.7143 pp and AUC -0.0196.

Both pilot failures remain on record. Following the user's r26 decision, this stage completed full 3B describe_v2 generation, teacher vectors excluding role and the required CPU diagnostics. Neither HGT nor a student was trained. No judge ran and NS-P8a did not start. See scripts/node_sem/NS_P7C_REPORT.md. The user confirmed the ridge regression grid and per-task teacher artifact layout. Final experiments will use a separate server batch with sufficient GPU memory. The local 4 GiB limit applies to development only.


## 2026-11-08 NS-P8a N-C1 preparation and sealing complete (modified by Codex, AI)

Preparation covered 30 S6/G3R jobs (10 reentrancy node, 10 access control node, 5 access control contract and 5 reentrancy contract). The original-name S4 carrier gained a 384-dimensional TEACHER vector and a presence indicator, expanding from 760 to 1145 dimensions. All 30 N-A S4 step-zero initializations existed and passed SHA and digest checks. All shared parameters were copied and verified bitwise. Checks passed for 4 carrier groups, the fast path and freshly constructed structures. For the 60 deleted historical best/last checkpoints, only sealed predictions and receipts provide metric references. Reloadability cannot be claimed.

The user approved independent N-C1 integration reusing the frozen training core. Continuation conditions remain unchanged. Failure to meet them indicates only a preregistered resource stop, without establishing that a student could never perform better. All 4115 tests passed. 8H and 354 frozen sources remain unchanged. Formal training stands at 0/30 with authorization.template=false pending separate training authorization under PROMPTS §5.11. NS-P8b does not start automatically. See scripts/node_sem/NS_P8A_REPORT.md and NS_P8A_README.md for design details, decisions, limitations and commands.

The 30 historical S4 fits totaled approximately 1.60 hours. S6 remains unmeasured. Historical minimum free memory for reentrancy contracts was 44 MiB. Any OOM will halt execution under the original rules without computational adjustments. Final experiments will use a separate server batch with sufficient GPU memory. The local 4 GiB limitation applies only to current development. Results remain separate across devices. No automatic push occurs.


## 2026-11-08 NS-P8a N-C1 authorized and launched in the background (modified by Codex, AI)

The user explicitly stated, “I authorize training. Running it in the background is fine.” The new execution_decisions, execution_revision and authorization bind the original 30-job plan/seal. The original authorization.template=false remains unchanged. Background controller PID 725002 runs serially in a separate WSL session with redirected logs and a single GPU lock. It has reached reentrancy node G3R/S6 fold0. This entry records launch status and establishes neither completion of the 30 jobs nor a performance conclusion.

Before launch, checks confirmed AC power, disabled sleep and hibernation, and approximately 3391 MiB free GPU memory. Windows power settings were unchanged. Training retains the frozen configuration and step-zero initialization. Errors such as OOM stop execution and preserve the attempt without automatic retry or NS-P8b launch. See scripts/node_sem/artifacts/batch_NC1_v1/controller_status.json for progress and runs/ for per-job logs and receipts. Formal server experiments still require a separate batch with adequate GPU memory. The local limit leaves this stage's computations unchanged.


## 2026-11-09 NS-P8a N-C1 complete (modified by Codex, AI)

All 30/30 S6 formal fits and receipts passed verification, with 0 failures and 0 retries. The 30 S4 references were read-only. All 60 S6 best/last checkpoints are intact. Total wall time was about 1 hour 46 minutes. Mean best BF1 differences across folds for S6−S4 were −0.0490 pp for reentrancy nodes (primary comparison p=0.9592), +0.1617 pp for access control nodes, −0.0638 pp for access control contracts and +0.6437 pp for reentrancy contracts.

A +0.6629 pp increase in pooled BF1 for non-SolidiFI reentrancy triggered the preregistered continuation condition. TP rose from 25 to 26 and FP from 7 to 8, while FN fell from 7 to 6. Total errors were unchanged. No stable gain can be claimed, and last declined by 2.4420 pp on this subset. Non-SolidiFI access control node BF1 rose from 12.50% to 34.48%, with TP 2→5 and FP 10→4, but 15/20 positives were still missed. All 32/20 positive examples were aligned individually by source SHA and node identity. The student stage did not start.

A read-only reporting entry point and 24 regression tests were added. The full suite recorded 4139 passes. All 375 runtime sources, earlier graphs, inputs and plans remain unchanged. UTF-8 checks of records continue. See scripts/node_sem/NS_P8A_REPORT.md and batch_NC1_v1/reports/ for full figures and limitations. Final experiments require a separate server batch with sufficient GPU memory and no pooling with local results. The original preparation report was archived intact. This stage used a local commit without automatically pushing or starting NS-P8b.


## 2026-11-09 NS-P8b N-C2 student and plan preparation complete (modified by Codex, AI)

All 30/30 CPU student distillations, all-node exports and diagnostics are complete. Per-fold carriers, step-zero initializations and plan/seal are frozen for 30 S5 and 30 conditional S8 jobs. Formal HGT fits total 0. The authorization template is false pending separate batch training authorization under PROMPTS §5.11b. The original-name view, S4/G3R and frozen labels, splits and configurations remain intact.

Mean outer student–teacher cosine similarities were 0.895862 for reentrancy nodes, 0.890985 for access control nodes, 0.890789 for access control contracts and 0.888804 for reentrancy contracts. Each was slightly higher than the original ridge regression value. These figures assess vector fit and cannot establish vulnerability detection gains. Student vectors exist for every node, whereas teacher vectors exist only where descriptions are valid. Subsequent S5/S6 differences therefore include a coverage change.

The user approved a 3-file, two-fold leakage prevention test, shared initial values and random starting states for S5/S8, and reuse of frozen S4 carriers and untrained structures after full verification. All 4196 regressions passed. The 354 frozen 8H and 375 original N-C1 source files remained unchanged. Failures totaled 0 and retries 0. Run all S8 jobs only if the equally weighted fold mean of S5−S4 at best for reentrancy nodes is >0. Otherwise skip all. See scripts/node_sem/NS_P8B_REPORT.md, NS_P8B_README.md and batch_NC2_v1.

Final experiments will use a separate server batch with sufficient GPU memory. The local RTX 3050 4 GiB limit concerns development only. This stage initiates neither the next phase nor an automatic push.


## 2026-11-09 NS-P8b N-C2 authorized and launched in the background (modified by Codex, AI)

The user explicitly replied, “I authorize execution.” New execution_decisions, execution_revision and authorization records bind the original plan/seal. The previous preparation authorization template remains false. Standalone WSL background controller PID 743872 starts with reentrancy node G3R/S5 fold0. This entry documents launch. Completion of the 30 jobs remains pending.

Run the 30 S5 jobs. After all pass verification, execute all 30 S8 jobs only if the equally weighted mean fold difference S5−S4 in reentrancy node best outer BF1 is strictly greater than 0. Otherwise skip all. Retain the original-name view, frozen initialization, graphs, splits and training configuration. Run serially on one GPU. Stop on error, preserve the state and do not retry automatically. See scripts/node_sem/artifacts/batch_NC2_v1/controller_status.json for status.

Before launch, checks confirmed AC power, disabled sleep and hibernation timeouts and 3514 MiB of free GPU memory. Windows settings were unchanged and no other programs were closed. Final experiments still require a separate server batch with sufficient GPU memory. The local 4 GiB limit applies to development only. Keep results separate across devices.


## 2026-11-09 NS-P8b N-C2 full training and aggregation complete (modified by Codex, AI)

All 60/60 formal fits passed verification (30 each for S5/S8), with 0 failures, 0 retries and approximately 3 hours 35 minutes of background wall time. The original-name G3R/L-audit comparison used 30 S4 and 30 S6 results as read-only references. Mean fold differences in best BF1 for S5−S4 were +0.008145 pp for reentrancy nodes, +0.177842 pp for access control nodes, −0.948617 pp for access control contracts and −0.045977 pp for reentrancy contracts. The primary comparison yielded Holm p=0.645603. The value for S5−S8 was 0.273677. There is no evidence of consistent improvement on the primary task.

At best on non-SolidiFI nodes, reentrancy TP remained at 25 while FP rose from 7 to 9, reducing BF1. Access control TP remained at 2/20 and FP fell from 10 to 0. The main benefit was fewer false positives, with 18/20 positives still missed. S5 did not retain the teacher's recall gain. Best and last differed in direction for some comparisons. See NS_P8B_REPORT.md and batch_NC2_v1/reports/ for complete tables, per-node changes and resources. The original preparation report was archived byte for byte.

Added read-only nc2_reporting.py and 21 reporting tests. All 4217 tests passed. Frozen 8H/N-C1/N-C2 source files and earlier plans remain intact. The 60 deleted historical S4 weights cannot be considered reloadable. Final experiments require a separate server batch with sufficient GPU memory. The local 4 GiB limit concerns development only. This stage stops without automatically starting another phase or pushing.


## 2026-11-09 NS-P9 local read-only NodeSem summary complete (modified by Codex, AI)

The summary covers 450 existing formal fits and 900 best/last fold records. The 660 repeated historical references matched source aggregates bitwise. No new training, formal inference, LLM execution or feature generation occurred. As approved by the user, S3m is marked as unrun and S4-noG retains its actual identity as G0 with zero HGT layers. See scripts/node_sem/NODESEM_REPORT.md for the report and scripts/node_sem/artifacts/summary_NS_v1/ for machine-readable tables and SHA digests.

All six configurations missed 6 positive HCG nodes for reentrancy and 15 for access control. Relative to S4, S5 removed 10 non-SolidiFI access control false positives while still missing 18/20 positives. Checks of all 21 cases covered source ASTs, STATIC/facts, label provenance, G3R message paths and training support by fold. Missing edges cannot explain every case. Some lack modifier or call effects, whereas others already include sensitive operations and state information. The preliminary classification establishes no causal conclusion and leaves labels intact.

For the original primary endpoint, S2 versus S0o had Holm p=0.03906, S4 versus S0o had p=0.07422 and S5 versus S4 had p=0.64560. Stable student gains remain unproven. The original family is retained without new tests. S0o/S2/S4/S5/S6 are candidates only for the next baseline, subject to user choice. Batch deliverables include records for three regression suites, frozen 8H/354 computation source files and UTF-8 checks.

Final experiments will run in a separate server batch with sufficient GPU memory. The current 4 GiB limit applies only to the local machine. N-A weights have been deleted, so only sealed predictions are referenced. This stage stops after a local commit without automatic push, training or relation extension.

Supplementary verification entry (Codex). Final regressions recorded 1353+2653+223=4229 passes, including 12 new NS-P9 tests. Independent summary_verify.py rechecked 899 sources (1,982,269,021 bytes), original node identities and folds, probabilities, earlier document prefixes and 354 frozen computation source files. The new verification entry point loaded no formal model. Forward passes in synthetic regressions do not count as additional formal experiments.


## 2026-11-10 EdgeSem EP0 preliminary assessment completed (edited by Codex)

Completed the assessment of inputs, semantic coverage for four tasks and CPU integration under scripts/edge_sem/PROMPTS.md r3. The user authorized fast-forward synchronization of edge-sem to ce8fa93a. EP0 added only assessment scripts/reports and records. No formal training, GPU execution, optimizer step or F4 graph generation occurred. DFG, NodeSem, author code and earlier artifacts were preserved.

For reentrancy/access control nodes, merge→typed relation counts were 212→220 and 225→234, adding 32832/36936 parameters per layer. Projectable next_line back edges totaled 26/29. Both fell below the threshold of 50, so cf_back remained disabled. L1 lacks a strong/weak field, keeping bit 15 at 0. Projected forward edges were MOD_APPLY 178/195 and CALL_SITE 180/186. Currently mappable GUARDS totaled 6305/3787. All 616/715 modifier guards were unmappable because the frozen _anchor points to modifier_invocation rather than the guard in the modifier body.

A reproduced the state and forward pass bitwise under exact reconstruction. B passed the typed forward, backward, and gradient checks, but the earlier deep checkpoint verification rejects typed topology. C used random within-file edges only to estimate CPU requirements. Peak RSS of approximately 2878.14 MiB represents neither GPU memory nor an upper bound for the complete G4R. Mappings matched for 384/384 temporary anonymized source copies. The primary view policy was unchanged.

The RECON.md/recon.json reports list six interface and provenance discrepancies. Subsequent work requires confirmation of modifier provenance, independent binding adaptation, and attribute provenance rules. Stop at EP0 without automatically entering EP1. This round did not approve D1 (anonymized primary view), D2 (all 50 epochs), or D3 (freezing all seven classes). See artifacts/ep0_v1/verification.json for tests and hashes. Commit locally without an automatic push.

The final experiments will use a separate batch on a server with sufficient GPU memory. The current RTX3050 with 4GiB constrains local development only. No server deployment or acceptance checks occurred this round. Keep scores from the two environments separate.


## 2026-11-10 EdgeSem EP0b complete, CALL_SITE threshold unmet (AI editor: Codex)

Under PROMPTS r4, work covered inner modifier provenance, call coverage, and attribute counts. The record sequences and unresolved/audit outputs of guard_source.py and frozen _modifiers matched exactly across 12285 function instances in four tasks. All 616/715 modifier guards in the two node tasks mapped exactly. Projected forward GUARDS totals are 6921/4502 (counts only).

Coverage for internal_call was 178/464 and 197/591. Excluding 76/76 cases without expressions yielded 45.88%/38.25%, below the preregistered 80%. Stop at EP0b without automatically implementing subsequent call edges or training. Review scope exclusions, AST forms, and HCG correspondences. Diagnostic classification corrected the localization of calls in negated and compound contexts. The initial outputs, source code, and individual changes were preserved. EP0 candidates and thresholds remained unchanged.

Type resolution under r4 succeeded in 89.57%–99.03% of cases. Unconfirmed cases remained unknown. The actual shape_safe difference set was empty, and negative tests passed. A total of 34+1353+2653=4040 tests passed. Frozen code, inputs, and EP0 artifacts were preserved. See RECON.md §9, ep0b_v1/summary.json, and verification.json.

The final experiments will use a separate batch on a server with sufficient GPU memory. The local RTX3050 with 4GiB constrains development only. No server deployment or training occurred this round. Commit locally without an automatic push.


## 2026-11-10 EdgeSem EP0c complete, unknown proportion threshold unmet (AI editor: Codex)

Under PROMPTS r5, completed call_resolve.py (frozen bindings, library functions, and arity-based disambiguation of overloaded bare identifiers) and a read-only reference-set audit for both node tasks. Separate artifacts reside in scripts/edge_sem/artifacts/ep0c_v1. See RECON.md §10 for the full methodology. No F4, attribute vectors, or training results were generated.

For reentrancy/access control, the reference sets contained 221/229 internal_confirmed cases, with r5 projection coverage of 219/221=99.10% and 227/229=99.13%. However, unknown proportions of 54/221=24.43% and 53/229=23.14% exceeded 20%, blocking admission to EP1. Approximately 99% measures only projection coverage within the resolved set and does not measure semantic recall. Major gaps involve compound callees, overloads of equal arity, and super. Neither the resolver scope nor the thresholds were changed unilaterally.

Statement-level candidates totaled 322/321, increases of 142/135 over EP0 (libraries 139/132 + overloads 3/3). Candidates were counted without writing edges. Each task had 2 bound calls lacking exact projection in emit statements. The coarse r5 counts of 208/329 were not fully reproduced. The strict reference counts were 181/301. The original per-edge list for the coarse classification was unavailable. The report preserves previous and current categories and identities for all 1055 edges without inventing corresponding differences.

A total of 59+1353+2653=4065 CPU regression tests passed. Previous DFG, NodeSem, and original authors’ code and historical inputs/artifacts were preserved. The development AST interface failure log and initial source were retained. Formal verification used no automatic retries. See §101 of the training change document and verification.json for detailed choices, limitations, and commands. Commit locally without an automatic push.

The final experiments will use a separate batch on a server with sufficient GPU memory. The RTX3050 with 4GiB is a local constraint only. No server deployment occurred this round. D1/D2/D3 and further extensions to resolution still require review.


## 2026-11-10 EdgeSem EP0d complete, call coverage thresholds met (AI editor: Codex)

Under PROMPTS r6, completed suffix binding for compound callees and added restricted address_builtin receiver adaptation with user approval. Frozen NodeSem, DFG, and original authors’ code remained unchanged. EP0c artifacts were retained. New evidence is in scripts/edge_sem/artifacts/ep0d_v1, with the report in RECON.md §11.

For reentrancy/access control, 38/39 previously undetermined HCG call edges received exact targets. The confirmed reference sets contained 259/268 cases. Projection coverage was 257/259=99.23% and 266/268=99.25%, with undetermined ratios of 16/259=6.18% and 14/268=5.22%. Both original 80%/20% thresholds were met. There were 360/354 candidates, 38/33 more than in EP0c. All earlier candidates and successful bindings were retained. The 99% figure measures projection coverage within the confirmed sets, without establishing semantic recall or detection F1.

All 6707 ordinary callee bindings matched the frozen resolver exactly. The full CPU regression suites yielded 75+1353+2653=4081 passes. Records preserve the initial receiver test failure and approved fix. See §102 of the training change document for detailed choices. No speculative edges were added for remaining equal-arity overloads, super, the few uncertain receivers, or emit projection gaps.

This round involved no graph construction, attribute vector generation, or formal training. Stop after the local commit without automatically starting EP1 or pushing. The final experiments will use a separate batch on a server with sufficient GPU memory. The local RTX3050 with 4GiB constrains current development only.


## 2026-11-10 EdgeSem EP0e implementation and audit complete, library recall threshold unmet (AI editor: Codex)

Following the latest edge-sem revision r7 (starting at `6e95c9d7`), implemented restricted receiver typing, using-for resolution, and call_option and ABI classification. The user approved only a correction to the source comparison for `using L for *`. Constraints including the first parameter type remained unchanged, as did frozen NodeSem/DFG. Both authorization and exceptions were recorded.

Both node tasks achieved **312/347=89.9135%** binding, below the preregistered 90% threshold. Each had 0 bindings outside the candidate set and 188 additional statement-level CALL_SITE candidates. Previously resolved targets remained unchanged. Both EP0d coverage thresholds continued to pass. Stop at EP0e without automatically proceeding to EP1. Do not describe this round as passing the stage admission criterion.

The three CPU regression suites yielded **4,121 passed** in total. See `scripts/edge_sem/RECON.md` §12 for detailed results and reasons for the remaining 35 cases and `scripts/edge_sem/artifacts/ep0e_v1/` for evidence. There was no training, production graph construction, or attribute vector generation. Historical artifacts, inputs, and the contents of four existing documents remained unchanged. Commit locally under the shared procedure without pushing this round.

The final experiments will use a server with sufficient GPU memory. The current RTX3050 with 4GiB constrains local development only. Artifacts remain in WSL without storing additional large files on drive C.


## 2026-11-10 EdgeSem EP1 structural integration and equivalence gate complete (AI editor: Codex)

Under PROMPTS r8, starting at a71b2bc1, implemented registration of 8 profiles, explicit typed REV_ relations, semantic parameter copying, and independent deep model validation. With augmentation disabled for reentrancy nodes in fold0/9, canonical keys, endpoints, all parameters, and eval forward passes reproduced the original G3R bitwise. G3R-T on both tasks yielded finite CPU forward and backward passes. No training or GPU use occurred, and optimizer step=0.

Reentrancy had 220 typed relations and 5,176,676 parameters. Access control had 234 and 5,291,588. The three regression suites yielded 149+1353+2653=4155 passes. See scripts/edge_sem/EP1_REPORT.md, artifacts/ep1_v1, and the complete list of low-support relations in PROGRESS. The initial failure log for the new registry’s omission of if_true/if_false was retained. The fix added only control aliases.

Previous DFG, NodeSem, and original authors’ code, inputs, and historical artifacts remained unchanged. Updates to the three documents were append-only. The 8H N-anon-s view served only as a historical fixture for this equivalence check and does not determine the subsequent primary view. The field dfg_profile=G3R records anchor provenance, while edge_profile records actual structure. The typed path does not bypass frozen checkpoint checks. Formal binding is deferred to EP7.

The historical EP0e library recall of 312/347 still falls short of the threshold. Revision r8 permits an independent EP1. This round neither implemented nor approved the EP2 resolution adjustment. Attribute and placebo models are registered only. The current entry point rejects their construction, and cf_back remains disabled. Commit locally under the procedure and stop at EP1 without automatic pushing or training.

The final experiments will run on a server with sufficient GPU memory. The RTX3050 with 4GiB constrains current local development only. No server deployment is planned this round. Keep artifacts in WSL without writing additional large caches to drive C.


## 2026-11-10 EdgeSem EP2 complete: Modifier application and call-site edges (AI editor: Codex)

Under PROMPTS r9, completed the call resolution correction and MOD_APPLY/CALL_SITE construction. See scripts/edge_sem/EP2_REPORT.md for the report and artifacts/ep2_v1 for separate evidence. The 71 reentrancy file instances yielded 178+570=748 forward edges. The 57 access control file instances yielded 195+564=759. Original nodes, edges, attributes, F3 files, and all frozen code and historical artifacts were preserved.

Bindings within the frozen using candidate sets increased from 312/347 to 334/347 (96.2536%) for each task, with 0 bindings outside the sets. Earlier successful bindings remained unchanged at 558/558 and 552/552. Both EP0d thresholds still passed. Revision r9 predicted 18 direct fixes. Existing recursive type inference naturally recovered another 4 chained calls. The user approved retaining the observed 22 additions and 13 residual cases. The historical EP0e threshold remains recorded as failed. The new figure is descriptive and post hoc only.

The user separately approved allowing the frozen Projector to read only AST structural identities from label. Edge construction uses neither vulnerability labels nor predictions. The add_edges function returns an independent deep copy. JSONL preserves exact anchors, kind, and evidence of repeated calls. Audit records retain the 2 bound calls without graph nodes and 9 failed modifier bindings per task, among other issues. No speculative edges were added. The three development test failure states and corrections were preserved. See §105 of the training change document.

For both tasks, G4R with an empty E1 was bitwise equivalent to G3R-T. After adding edges, canonical counts reached 232/246 and parameter counts 5,275,172/5,390,084. Checks passed for shared parameters and semantic seeds for new relations. CPU forward and backward passes were finite, and optimizer step=0. The three regression suites yielded 177+1353+2653=4183 passes. The 8H features served only as historical equivalence fixtures and did not establish anonymization as the primary view anew.

No training or GPU execution occurred in this round. Detection improvements remain unevaluated. GUARDS, edge attributes, and subsequent model and training integration are deferred to their respective Prompts. Stop at EP2. Commit locally without an automatic push. The final experiments will use a separate batch on a server with sufficient GPU memory. The current RTX3050 with 4GiB constrains local development only. Artifacts remain in WSL without additional large files on drive C.


## 2026-11-10 EdgeSem EP3 complete: GUARDS integration (AI editor: Codex)

Completed GUARDS construction under PROMPTS r10. The 71 reentrancy file instances yielded 6921 GUARDS edges, and the 57 access control file instances yielded 4502. The 6956/4537 records reproduced EP0/RECON file by file. Exact mapping reached 100% for both nonmodifier and modifier cases, without self-loops or missing mappings. The EP2 MOD_APPLY/CALL_SITE rows were unchanged. Complete E1 totals were 7669/5261 forward edges.

All 31 edges with multiple evidence records per task were internal_check. The evidence field retained 35 duplicate records. None of the 12 unknown targets was filtered out, and 2 still retained confirmed edges. All 9 unresolved modifier applications were confirmed as base constructor calls. Only their descriptions were supplemented. Across all F3 nodes, mean GUARDS in-degree was 0.566228/0.570451, with median 0 and maximum 13. Both maxima occurred in invest in buggy_24.sol for the respective tasks. The report lists them separately because their source SHA digests differ.

The user approved explicit EP2 archive verification (call_77a0cd9dcd464ce3b3ab20d7ad8bb54f). Earlier receipts and pre-change source snapshots were checked, leaving the original manifest/seal unchanged. Default production loading still strictly checks the current source SHA. The constructor description query error in the first small test was corrected, and the failure state was retained. The frozen resolver and edge selection rules were unchanged.

G4R had 274/292 canonical relations and 5,619,908/5,767,652 parameters across the two tasks. All checks passed for empty-E1 bitwise equivalence, shared parameters, semantic seeds for new relations, and finite forward and backward passes. Full CPU regression yielded 4204 passes, with optimizer step=0 and no GPU use. Earlier graphs, labels, features, DFG/NodeSem/original authors’ code, and historical artifacts were preserved.

See scripts/edge_sem/EP3_REPORT.md, artifacts/ep3_v1, and §106 of the training change document. GUARDS remains bounded lexical evidence and establishes neither access control nor detection benefits. Edge attributes and the EdgeAware layer are deferred. Stop at EP3. Commit locally without an automatic push. The final experiments will use a separate batch on a server with sufficient GPU memory. The current RTX3050 with 4GiB constrains local development only. Artifacts remain in WSL.


## 2026-11-10 EdgeSem EP4 complete: General F4 and 74-dimensional attributes (AI editor: Codex)

EP4 was completed in accordance with PROMPTS.md r11, covering generic F4 construction, 74-dimensional edge attributes, endpoint tests for both tasks and a common set of core bits. Attributes were computed from original-name source code, frozen facts and sealed L1–L3 evidence. At model integration, reverse edges will receive copies of the corresponding forward vectors. No training or GPU use occurred, so no conclusions can be drawn about detection performance or GPU memory consumption. Previous graphs, labels, folds, features, initial values, checkpoints and plans remain unchanged.

| Task | Attribute rows | All-zero rows | All-zero proportion | Diagnostic rows |
|---|---|---|---|---|
| access_control_node | 21830 | 2728 | 12.497% | 9530 |
| reentrancy_node | 31372 | 2786 | 8.881% | 14562 |

There are 46 core dimensions and 26 context dimensions, with shared unknown bits permitted. F4 for both node tasks was byte-identical to EP3. Both contract tasks underwent construction smoke tests only. The two attribute failures were preserved. After user approval, work was completed in a third directory. See scripts/edge_sem/EP4_REPORT.md and §107 of the training change document for all adjustments, statistics, and commands.

Frozen code and historical artifacts, the 8H load, and DFG references passed verification. Three CPU regression suites and document checks were completed. Neither EP5 nor EP6 was executed. D1–D3 still await confirmation before training. The final experiments will use a separate batch on a server with sufficient GPU memory. The RTX3050 with 4GiB is a current local constraint only. Artifacts remain in WSL. Commit locally without an automatic push.


## 2026-11-11 EdgeSem EP5 completed — invariance, reachability and placebos (modified by Codex)

EP5 was completed without training or GPU use. Counts for bit 20 changed from 311 to 61 for reentrancy and from 322 to 68 for access control. The edge_keys and all other 73 columns remained strictly unchanged. The core expanded from 46 to 50 dimensions with the addition of the all-zero candidates 6/14/33/38. The 26 context dimensions remained unchanged. EP6–EP9 will read ep5_v1/attributes.

All 128 instances passed, including 54 actual renamings and 74 fallbacks to the original text. Fallbacks provide no evidence of nontrivial invariance. The user approved adaptations for state initializer callables and anchoring end_if with a unique neg_next/AST match. Frozen modules remained unchanged. The 49 loop-header context exceptions were retained. Statistics generation resumed in a new directory after a correction to use both digests from the historical store. All failure records, snapshots and approvals were preserved.

Among 21 cases, reentrancy node 8498 in modifier_reentrancy.sol and node 12 in reentrancy_bonus.sol each gained 2 evidence nodes within two hops. The other 19 cases were unchanged, and none of the 15 access control cases showed an increase. These path diagnostics provide no proof of improved detection. The two placebos preserve per-node canonical degrees and within-relation attribute multisets, respectively. All unchanged groups and vectors were disclosed.

The three CPU regression suites recorded 4274 passes. See EP5_REPORT.md, §108 of the training change log and ep5_v1/verification.json. Final experiments will run in a separate batch on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to the current local machine. Artifacts remain in WSL. Work stopped at EP5 with a local commit and no automatic push.


### EP5 final acceptance correction and approval to resume (2026-11-11, Codex)

The automated approval service timed out twice while the report was being written. Short WSL commands approved through the normal process and operations to write, read back and delete temporary files succeeded. Writing resumed successfully in smaller segments. Approval, sandbox and proxy settings remained unchanged. There is no evidence identifying the server-side root cause or establishing that the approval service itself was repaired.

The first final acceptance check stopped because the row order used for the per-file numerical digests differed. The original gate used file-subgraph traversal order, whereas the verifier incorrectly used the order obtained by filtering the full graph. Read-only checks found order differences in 80/128 files. Once the original generation order was restored, all 128/128 sealed digests matched, with edge identities and vectors unchanged. The 3 new targeted regression tests passed, covering order differences, altered or missing vectors, and empty files. The record of 4274 passes across the original three regression suites was retained.

The user approved retention of the first acceptance receipt, the previous verifier and the diagnostics, and continuation of final acceptance and the local commit under the verify_attempt2 receipt. See ep5_v1/verification_resume1.json for approval and execution/verify_attempt2.json and verification.json for the final results. No attributes were recomputed, the anonymization gate was not rerun, and no training took place. EP5_REPORT.md and the initial summary retain their original bytes. This addendum documents the subsequent acceptance correction.


## EP6 complete — prerequisite corrections for r14 and edge-aware HGT (2026-11-11)

Verification covered f4_v2 for all four tasks, new attributes for both node tasks and invariance under renaming. G4R-A / G4R-Api / G4R-AC / G3R-TA were integrated. Under user approval call_1c4fc0064fb94266be56b656e6399928, the frozen sink was invoked using the sealed symbols to complete the parameter entries, with strict comparisons against existing records. The original graphs, previous artifacts and frozen implementation were preserved. See scripts/edge_sem/EP6_REPORT.md.

The F4 edge sets remained unchanged for all four tasks. Binding succeeded for 1 fallback modifier in the access control contract task, but the frozen projection returned not_in_graph, so no edge was added. Attribute completion covered 1,727 reentrancy edges and 2,941 access control edges. Only the designated columns changed from 0→1. All other bits were identical. Checks passed for 54 files with actual renaming. The 74 fallback cases served only as original-text controls. The core/context widths remain 50/26 bits.

On the actual reentrancy fold 0 CPU run, the implementation added 92,784 parameters. The maximum difference at zero initialization was 0. The forward pass took 1.43 seconds and the backward pass 2.28 seconds. Shared parameters were bitwise identical, optimizer_steps=0, and no GPU was used. The final 4,300 tests passed (EdgeSem 294, NodeSem 1353, DFG 2653). The archive SHA failure was preserved, and targeted checks followed the correction to read-only snapshot verification. No formal training took place, and no conclusion was drawn about detection gains.

The final experiments will run on a server with sufficient GPU memory. Current constraints apply only to the local machine. EP7 requires a separate plan and authorization. This stage uses a local commit without automatic push.


## 2026-11-11 — EdgeSem EP7 implementation and sealing before training

G4R-P, the P2 executor and CPU acceptance checks before training are complete. See scripts/edge_sem/EP7_REPORT.md for the report and scripts/edge_sem/EP7_README.md for commands. GPU execution has yet to begin, with probes at 0/8, the norm pilot at 0/1 and formal G3R fits at 0/20. D1–D3 and authorization for this training stage await confirmation. Commit registration.json first. The plan retains execution_authorized=false. Following approval, create separate decisions and execution authorization records, leaving the previous seal unchanged.

The user approved two integration adjustments in call_fa9553b4bee0410b8b1dfa2fcc7c490b. Because the frozen trainer provides no interface for replacing verification, EdgeSem may use a minimally adapted copy recording the source SHA, changing only verification and audit imports. The norm pilot has a separate train_only mode that prohibits validation/test scoring and best checkpoint selection. The ASTs of the formal _fit/fit functions match the originals. Across three CPU epochs on a small graph, parameters, losses, predictions, Adam state and OneCycle state were bitwise identical. Frozen source code, graphs, labels, folds and historical artifacts remained unchanged.

All 4318 tests in three regression suites passed (EdgeSem 312, NodeSem 1353, DFG 2653). For both tasks, G4R-P preserves per-node degrees by canonical relation and has initializations bitwise identical to G4R. Edge changes totaled 5834/7669 and 3487/5261. The 26 zero-step initializations were sealed and reloaded, occupying approximately 524.6 MiB. Local weights are excluded from ordinary Git uploads. Verification covered 750 frozen source files and 1134 historical artifacts. The 8H entry point still passed, and historical document prefixes remained unchanged.

The new G3R anchor initialization differs from the paired 8H initialization, as intended in the original design. Future comparisons with 8H are descriptive only. The entire difference cannot be attributed to the removal of early stopping in P2. The only effective configuration change in P2 is patience 7→51. Training runs for all 50 epochs, and best is selected by strictly minimizing inner_val loss. D1 proposes N-anon-s as the primary view and does not carry forward authorization for NodeSem's original-name primary view. D2 covers P2 and the new G3R baseline. D3 specifies freezing after EP9 for reuse across seven categories.

The final experiments will run on a server with sufficient GPU memory. Current constraints arise solely from the local RTX3050 with 4 GiB. If authorized, run 8 single-epoch GPU memory probes, 1 training-only norm pilot of 50 epochs and 20 formal G3R fits in sequence. Stop on resource, numerical or input errors without automatic retries or automatic progression to EP8/9. Only a local commit is planned. No push instruction was received.


## 2026-11-11 — EP7 switches to the original-name primary view and receives authorization for sequential training

In call_f3878be032dc4782ae2d23b4a5711b9b, the user selected “Adjust the primary view first, then seal the execution plan” and authorized 8 GPU probes → 1 norm pilot of 50 epochs → 20 formal G3R fits. In line with the earlier explicit requirement for an original-name primary view, D1 was changed to original S0. The D2 proposal for P2 and the D3 freezing rule for EP9 were retained. The anonymized interface remains available, but this stage excludes execution of the anonymized plan. See ep7_original_v1/user_decision.json for the original response and interpretation.

A new directory, scripts/edge_sem/artifacts/ep7_original_v1, was created. The ep7_v1 directory and prior registration, plan, seal and initializations remain unchanged. Original-name features were retrieved from the sealed 8H source_preparation index using the frozen assemble routine. The two tasks contain 12036/7710 rows, respectively, of which 11224/7436 have vectors that differ from the anonymized view. Graphs, nodes, labels, splits, edge attributes, configurations and seeds remained unchanged. All 26 original-name preparation checks established bitwise identity between the newly constructed parameters and the previous zero-step initializations. The 26 prior initializations were reused directly without creating additional weight files.

The previous 4318 regression test results were retained. All 26 targeted tests passed in this stage. After sealing, actual CPU assembly and binding succeeded for G3R and G4R-A. Read-only checks passed for the 3 previous anonymized plans. All 299 prior EP7 files, 750 frozen source files and 1134 earlier artifacts remained unchanged. The new runtime contains 382 entries (28 EdgeSem + 354 frozen). After committing the new P2 registration, write separate decisions and execution authorization records before starting execution. The existing authorization for sequential training in this stage remains sufficient.

See scripts/edge_sem/EP7_ORIGINAL_REPORT.md. Comparisons with 8H involve simultaneous differences in view, initialization and stopping rules, limiting interpretation to description without single-factor attribution. The final experiments will run on a server with sufficient GPU memory. Current constraints apply only to the local machine. No automatic authorization was granted for EP8/9 or a GitHub push.


## EP7 execution with the original-name primary view complete (2026-11-11)

All 8/8 GPU memory probes, 1/1 G4R-A norm pilot of 50 epochs and 20/20 formal G3R fits passed acceptance. Each formal fit ran for 50 epochs, totaling 1000 epochs with no training failures or retries. Original-name S0 served as the primary view, with the anonymized interface held in reserve. The ten-fold mean BF1 ± sample SD for best was 99.729±0.206% for reentrancy and 99.203±1.080% for access control. The corresponding last values were 99.788±0.171% and 99.568±0.269%. The primary results continue to use best.

The report is in scripts/edge_sem/EP7_ORIGINAL_REPORT.md. Per-fold and OOF results are in scripts/edge_sem/artifacts/ep7_original_v1/results/. Resource, independent recomputation and integrity receipts are in completion_attempt2/ for the same batch. These results establish the new G3R baseline required for subsequent edge augmentation. Classification gains from edge augmentation remain unproven. Differences from 8H reflect simultaneous changes in original-name versus anonymized inputs, initialization and stopping rules and are descriptive only. The final experiments will run on a server with sufficient GPU memory. Local constraints apply only to local trials. Neither EP8 nor EP9 was started, and no push to GitHub occurred.


## 2026-11-11 — EP8 original-name primary batch and anonymized sensitivity batch: Registration and resumption of preparation

Continue EP8 under the user’s updated PROMPTS r16. Original names constitute the sole primary endpoint: 2 node tasks × 3 profiles (G3R-T, G4R, G4R-P) × 10 folds, yielding 60 new runs. Reuse 20 original-name G3R runs from EP7. The descriptive N-anon-s sensitivity batch comprises 2 × 4 profiles × 10 folds, yielding 80 new runs outside the Holm family. Execute the primary batch first, then the sensitivity batch, with separate plans, seals, and authorizations. Do not automatically proceed to EP9. The exact choice “Original + anonymized check” and its source are recorded in ep8_v1/decisions.json. The new registration is in protocol_p2/registration.json. Historical EP7 files remain unchanged.

The user approved two integration changes. Under call_068df1e5a5b44c43930a9e7fb1018a34, explicitly distinguish the E-A primary and sensitivity batches while retaining the previous EP7 verification branch. Under call_545e729cd68640a39272d166dc807d0e, install sealed anonymized tokens into an untrained original-name model only during CPU preparation. First compare against full assembly for each task/profile, checking parameters, features, edge tensors, graph fingerprints, bindings, and support bitwise. Formal training retains independent processes, the original full assembly, and the frozen numerical path.

The 20 EP7 original-name baselines have passed acceptance. All three CPU regression suites passed with 340 EdgeSem, 1353 NodeSem, and 2653 DFG tests. All 37 optimized targeted tests passed. The initial preparation directory retains 16 complete job records, including 6 completed dual-view pairs. With user approval, the original CPU preparation was stopped and resumed in preparation_attempt2, preserving all earlier artifacts. The first real assembly consistency check for reentrancy G3R-T passed. Remaining proofs and preparation for 140 jobs are in progress. No formal EP8 fit results are available yet.

Resumption command: python -B -m scripts.edge_sem.recon.ep8_run prepare --root scripts/edge_sem/artifacts/ep8_v1 --preparation-name preparation_attempt2. This command is already running in a separate background process. Do not launch it twice. Check preparation_attempt2_process.json and the log of the same name. After completion, write preparation_index.json pointing to the new accepted index, then seal the two batch plans. On any failure, preserve the state and stop without automatic retries.

The final experiments will use a server with sufficient GPU memory. The current memory constraint arises solely from the local RTX3050 with 4GiB. This batch covers only two pilot node tasks, without automatic expansion to contract tasks, other classes, seeds, or models. No push to GitHub has occurred yet.


EP8 recovery addendum. The same recon entry point now provides a background finish-preparation step that waits for the approved CPU preparation to finish. Sealing and creation of a separate execution authorization under this round’s instruction to “implement EP8 and resume the interrupted task” require all six sets of bitwise equivalence proofs, 80 unique sets of step-zero initial values, three regression suites, 39 final targeted checks, and frozen-file verification to pass. The registration commit precedes authorization. This step directly invokes the existing seal/authorize/run operations and executor, introducing no separate training path. Negative tests for failure and duplicate launches passed. GPU fitting cannot begin until all initial values and preparation records are complete. This entry documents the order of execution only. Results are still pending.


## EP8 GitHub synchronization snapshot (2026-11-12 06:01 UTC)

All 140 initializations and CPU checks completed. Fast and full assembly matched bitwise across 6 actual task/profile combinations. Separate sealed plans cover 60 original-name primary runs and 80 anonymized sensitivity runs. The primary batch is running in the background. This snapshot contains 11 completed formal fits and 0 anonymized fits. These counts apply only at the snapshot time. EP8 remains incomplete and the final report has yet to be generated.

The snapshot covers committed EP8 implementation files, tests and documentation, the preparation index, initialization identity digests, separate plans and seals, execution authorizations and complete text receipts, predictions, metrics and resource records for the 11 fits. Each receipt/seal, task assignment and SHA digest of every recorded artifact, including local-only weights, was checked. No retraining or runtime changes occurred. Incomplete attempts, active logs and locks are excluded. The pt weights and initialization tensors remain local. See scripts/edge_sem/artifacts/ep8_v1/github_sync_20261112T060127Z.json.

The background process still follows the specified order, verifying the 60 original-name runs before starting the 80 anonymized runs. Failures halt execution without automatic retries. Final experiments will use a server with sufficient GPU memory. Current limitations are local. The model, training settings and batch identity remain unchanged.


## EP8 E-A completion checks (2026-11-13 UTC)

Training and aggregation completed for 60/60 original-name primary runs and 80/80 N-anon-s sensitivity runs. Read-only reuse of 20 original-name G3R results from EP7 brings the total to 160 formal results. Both complete records, pipeline_complete and followup_complete report passed=true. Background processes have exited. The final report was generated on 2026-11-12 at 20:27 UTC. This section supersedes earlier in-progress status while retaining the historical record.

The results use node-level L-audit, 10 folds, seed 1 and all 50 P2 epochs, with best as the primary endpoint and last as secondary. The experiment covers neither contract-level detection nor reproduction under the exact published protocol. Original-name G4R−G3R-T differences in best BF1 were +0.0188 pp for reentrancy and +0.3986 pp for access control. Anonymized differences were +0.3083 pp and +0.1328 pp, respectively. Both mean reentrancy H1 contrasts were positive. The original-name raw H1 p-value was 0.1996767915 and the anonymized descriptive p-value was 0.16015625. Neither supports a significance claim for H1. Holm adjustment awaits H2 from EP9 and excludes anonymized results. Access control did not retain all advantages at last. For anonymized non-SolidiFI reentrancy, G4R pooled best BF1 was 63.1579, below G3R at 72.7273 and G4R-P at 75.0000. High aggregate scores do not resolve difficult cases or establish generalization.

Deliverables include scripts/edge_sem/EP8_REPORT.md and the sealed summary in ep8_v1/results/, with JSON/CSV tables of fold results, means, paired contrasts, zero-difference folds, error changes, pooled confusion matrices, SolidiFI strata and Wilson intervals for precision and recall, lexical rules and two nonlearned edge rules, individual non-SolidiFI nodes, persistent cases and resource usage. The new final review record preserves the completion chain and report SHA. Checks covered 160 receipts and seals, summary tables and the SHA digests of analysis and scoring source files. The CPU check ep8_run frozen succeeded. Frozen source files, historical artifacts, earlier _code_refs and document prefixes remain intact. Records of 340 EdgeSem, 1353 NodeSem and 2653 DFG regression tests and 39 final targeted tests are retained. Closeout added only documentation and verification records without changing training code or repeating fits.

All historical attempts and approved adjustments are preserved. Work stops at EP8 without automatically starting EP9. The selection of views for EP9 awaits user confirmation. The final seven-class experiments will use a separate batch on a server with sufficient GPU memory. The current resource constraints apply only to the local machine. The weights remain local. The completion report and closing records have been committed locally, with no new push to GitHub yet.


## EP8 final synchronization and correction of r17 records (2026-11-13 UTC)

The remote PROMPTS r17 review update has been merged. As required, github_sync_20261112T060127Z.correction.json was added after individually verifying and correcting the profile identities in the 11 early synchronization index entries. The original profile field held the base DFG profile job.profile, whereas the actual EdgeSem profile is job.edge_profile. The original snapshot remains byte-for-byte unchanged. The formal receipts and analysis had used the correct edge_profile from the outset, so training and results are unaffected. The final synchronization manifest explicitly records both edge_profile and base_profile throughout.

This synchronization adds the complete textual results of the 129 previously unsynchronized runs, completing coverage of all 60 original-name and 80 anonymized training runs. SHA verification passed for 2800 text artifacts bound to receipts. The final manifest at ep8_v1/github_sync_final_20261113T010949Z.json includes the remaining predictions, best/last metrics, audits, history, resource records, and the correction above. Weights, step-zero tensors, locks, and empty process logs remain local. No training was launched, and the existing plans and seals are unchanged. Only records were updated, so the training regression tests were not repeated.


## EP9 launch of the E-B original-name primary batch and anonymized sensitivity batch

Work began on 2026-11-13 UTC under the user’s instruction to “complete EP9” and PROMPTS r18. The initial HEAD was 65034b16f6c2013d56b9431ba74bb21dfc0817b2. Fast-forward synchronization confirmed that edge-sem was up to date. The user’s registered choice was “Original + anonymized (Recommended)”. The original-name view provides the sole primary endpoint. The anonymized view serves as a preregistered descriptive sensitivity analysis. Across the two node-level tasks and G4R-A/G4R-Api/G3R-TA, each view requires 60 new fits. Existing G3R/G3R-T/G4R results are reused under their respective original plans, with no supplementary training.

The new analysis_eb.py and recon/ep9_run.py reuse helper functions from analysis_ea/ep8_run without changing those files. Extensions to the existing execution/feature_views/protocol_p2/runtime modules cover only E-B identity, the 60+60 matrix, and source-code sealing. The ASTs of the numerical training functions match the originals. H2 uses the larger p-value from two comparisons of best BF1 for original-name reentrancy nodes. Together with H1 sealed in EP8, it forms a two-hypothesis Holm family. The unadjusted H1 result of p=0.19967679150643913 is already nonsignificant and will remain unchanged. The descriptive mechanism analysis reads the best weights for each fit and summarizes biases on incoming edges of outer_test target nodes by relation family, head, and label. It makes no significance claims based on an assumption of independent nodes.

At the time of this entry, 120 previous baseline results had passed read-only acceptance checks. For reentrancy fold0, the initial logits for A/G4R and TA/G3R-T were bitwise identical in both views, with a maximum difference of 0. The first 59 targeted tests passed. The remaining CPU preparation and full EdgeSem/NodeSem/DFG regression suites are running. Formal fitting has yet to start. EP9 has not been declared complete, and no final frozen schema has been created. Each failure triggers a stop while preserving the state at failure, with no automatic retries or reductions in configuration.

All three records are append-only. Fingerprints of the earlier code, artifacts, and document prefixes are stored in scripts/edge_sem/artifacts/ep9_v1/before.json. Writing files in chunks or via base64-encoded standard input resolved the Windows command-length limit without changing the experiment. The original source code of the running preparation functions was saved before completion of the CLI. Acceptance checks compare the ASTs along the preparation call path. New weights and checkpoints remain local and outside Git.

Run python -B -m scripts.edge_sem.recon.ep9_run register / prepare / tests, followed by accept → seal → local registration commit → authorize → run. A separate record of the user’s authorization binds the instruction to “complete EP9” to the 120 jobs in this round and their serial execution order. Earlier authorizations do not apply to this batch. The final seven-class experiments will use a separate batch on a server with sufficient GPU memory. The current GPU memory constraint is local to this machine. This round will not automatically proceed to the server stage.


## EP9 addendum on approved lossless compression for delivery (2026-11-12)

The user explicitly selected “Approve compressed delivery while preserving all content (recommended)” (call_f85c9465a8e84af5809fb817c3ae9a67). Binding edge attributes increases each job’s JSON file to approximately 4–7MB, and aggregate plans and preparation indices can reach hundreds of MB. The change applies only to Git delivery. JSON files of at least 1MiB are compressed deterministically with gzip (level 6, mtime=0, no embedded filename). For each file, verification after decompression checks the original SHA256 and byte count. The compressed file’s SHA, original path, and restoration command are recorded. Local originals, plans and seals, initial values, and training computations remain unchanged.

The restoration command is python -B -m scripts.edge_sem.recon.ep9_run restore-delivery --manifest <github_delivery/manifest_*.json>. It restores only missing JSON files. Identical existing files undergo verification only. The command refuses to overwrite files with differing content and rejects out-of-bounds paths and symbolic links. Delivery excludes weights, NPZ, and NPY files. Because the repository ignores extensions including JSON, git add -f applies only to the listed delivery paths. Files are never forcibly added across the entire repository. Live monitoring logs remain local. Individual job records, regression logs, and audit records continue to follow the original retention rules.

To incorporate this approved change, only the old scheduler process, which was still waiting for CPU preparation, was terminated. Its process records and source code were retained. Initial-value preparation continued uninterrupted, and no formal fit was executed or repeated. See ep9_v1/delivery_revision1/ for the new scheduler and its provenance. It continues to await full CPU acceptance before committing the registration and proceeding in the authorized order.

Before the delivery revision, the full CPU regression suites recorded 368 EdgeSem, 1353 NodeSem, and 2653 DFG passes, totaling 4374. After the revision, 36 targeted tests of EP9 initial values, statistics, and delivery passed. The three full regression suites for the revised version are running separately in cpu_tests_delivery1/ to preserve the first-round records. AST comparisons confirmed that the preparation functions and the initialization and baseline verification algorithms they invoke remain unchanged. Verification of all frozen source files continues to use their original SHA digests.

This entry documents integration in progress. It does not establish completion of the 120 formal training runs. The final seven-class experiments will use a separate batch on a server with sufficient GPU memory. The current GPU memory constraint applies only to the local machine. This round will neither launch server experiments automatically nor push to GitHub.


## Diagnosis and correction of the EP9 delivery interruption (2026-11-13)

CPU preparation is complete for 120 jobs. All 8 checks of actual fold0 step-zero logits and 6 cross-view comparisons of full and fast assembly passed bitwise verification. For the current runtime version, 381 EdgeSem, 1353 NodeSem, and 2653 DFG regression tests passed, totaling 4387. Both plans and their seals have been generated, each covering 60 jobs.

Before training, git diff --cached --check in the new delivery entry point blocked the local registration commit because 10 archived text files had trailing blank lines. These comprised 9 sealed source snapshots and 1 implementation draft from this round. The delivery check had incorrectly treated archives requiring verbatim preservation as newly written source code. This was a delivery configuration error. At that point, no registration commit had been made, no execution authorization had been generated, and no formal fit had started (0/120). This event conveys no training result.

The sole correction added artifacts/ep9_v1/.gitattributes for this batch, setting whitespace=-blank-at-eof for the 10 explicitly listed files. All 9 sealed snapshots matched the referenced SHA digests, original source files, and staged content exactly. The implementation draft also matched a complete section of the current implementation. Every archived byte remains unchanged. All other files remain subject to the full Git whitespace checks. In an independent temporary repository, 3 checks passed. Trailing blank lines in ordinary source files and trailing spaces on archive lines were still rejected, while the specifically listed archives could be committed with trailing blank lines. The current staged content has passed verification.

The model, trainer, runtime version, initial values, plans and seals, and numerical rules remain unchanged. The earlier full regression results still apply to the current runtime version. Initial values were not regenerated, and training was not repeated. The original failure receipt and logs remain in delivery_revision1. See delivery_revision2 for evidence of the correction and checks of readiness to resume. Under PROMPTS.md §4.1, “stop on failure, preserve the state at failure, and do not retry automatically,” formal training remains halted at the time of this entry, pending user confirmation to resume from the existing plans. The arrangement to use a server with sufficient GPU memory for the final experiments remains in place. There is no automatic transition to the server stage or push to GitHub.


## Explicit authorization to resume EP9 (2026-11-13)

In call_fe100bc6a54f421ca3bcc890d744e8b9, the user explicitly selected “Preserve the existing state and resume the original plan (recommended).” The prior delivery failure, plans, initial states, and all existing CPU acceptance records were preserved. See ep9_v1/delivery_revision2/resume1/authorization.json for the resumption record. The registration and corrections were committed locally as 0aa2327564a444ebd7c185642a175315b68b1145.

The original authorize entry point in recon/ep9_run.py generated separate execution authorizations for the original-name and anonymized batches of 60 jobs each, binding this confirmation to the original registration commit. A separate background run process was then launched (see pipeline_process.json in the same directory). Once all 60 original-name runs pass acceptance, the 60 anonymized runs will proceed, followed by paired statistical analysis, mechanism descriptions, reporting, and version freezing. This entry records the resumption of scheduling only. Training remains incomplete. The runtime revision SHA remains a90a8ea587964eff8a6682217cfc31d638405693692059491449107e3d84ef19. Initial state preparation was not repeated, and model/training parameters were unchanged. Any new failure still halts execution without automatic retry.

Commands executed
python -B -m scripts.edge_sem.recon.ep9_run authorize --commit 0aa2327564a444ebd7c185642a175315b68b1145 --request scripts/edge_sem/artifacts/ep9_v1/delivery_revision2/resume1/authorization.json
python -B -m scripts.edge_sem.recon.ep9_run run

The pre-execution GPU check identified an RTX3050 Laptop with 4096 MiB total and 3480 MiB free. The formal worker still performs its own resource sampling and eligibility checks. The final experiments across seven categories will use a separate batch on a server with sufficient GPU memory. The current limitation is local, and the server phase will not start automatically.



## EP9 — GPU memory sampling failure correction and resumption registration (2026-11-13)

The user explicitly requested, “Is the current training part of EP9? If it is not, stop. If it is, fix the failure and complete EP9.” Verification confirmed that the current experiment was EP9 / E-B, with 60 original-name runs followed by 60 anonymized runs. The correction and resumption proceeded under this authorization without switching experiments. Before resumption, 4 formal success receipts existed. The 5th job, original-name reentrancy_node / fold1 / G4R-Api, completed 14 epochs before stopping at the GPU memory monitoring check preceding the next epoch.

The only established cause was that the monitor failed to obtain a valid reading at that point. The preceding 170 successful samples had a minimum of 185 MiB and a final value of 191 MiB. The previous sampler stored underlying errors only in process memory. The failure file omitted that list, so a timeout cannot be confirmed. There is also no evidence of OOM. Slower queries support the hypothesis of a possible timeout, but the root cause remains unconfirmed.

The correction was confined to EdgeSem execution.py, runtime.py, and recon/ep9_run.py. Frozen DFG / NodeSem / original author code remained unchanged. Only TimeoutExpired / CalledProcessError from nvidia-smi queries permit up to 3 attempts, retaining the original 5-second query timeout with intervals of 0.5/1 second. Error types, original exceptions, stderr, and recovery events are written to disk immediately. Format or GPU identity errors and log write errors are never retried. Persistent query failures halt execution. Logs are sealed only after the monitoring thread exits to prevent background writes to sealed files. Training errors, OOM, nonfinite values, and input errors still halt execution without automatically rerunning the fit.

Previous plans/seals, initial states, and failure artifacts remain unchanged. Separate recovery records are in scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1. An explicit runtime revision binds both original plans, permits changes only to the 3 source files listed above, and binds the three regression suites and previous success receipts. The 4 successful results are reused after verification. Only the failed 5th job receives a new attempt_002, rerunning 50 epochs from the same sealed step-zero initial state without resuming from an intermediate best.pt. The remaining jobs retain their original order. All 60 original-name runs must pass before the 60 anonymized runs start, followed by analysis, two reports, and version freezing. This round provided no authorization to start other phases automatically or push to GitHub.

The 80 targeted CPU tests passed. The three full regression suites and recovery sealing are still in progress. See recovery_sampling_v1/cpu_tests, runtime_revision.json, and the pipeline records for the final status. This section makes no claim that all 120 training runs are complete. The final experiments across seven categories will still use a separate batch on a server with sufficient GPU memory. Current GPU memory constraints are local.


## EP9 — Monitoring correction accepted and original batch resumed (2026-11-13)

The full regression run in recovery_sampling_v1 was preserved as a failure record. There were 409 passes and a single failure. An earlier EP8 test required even the monitoring wrapper to remain entirely unchanged. The test scope was updated to accommodate the monitoring correction authorized in this round, while retaining strict comparisons of the training block, model construction, and all prior result checks. The 31 relevant targeted checks then passed. Automatic approval initially misclassified the second CPU acceptance directory as requiring separate authorization. Approval was granted after the user’s exact instructions for this round and read-only evidence were supplied. The approval process was not bypassed.

The final recovery used recovery_sampling_v2. Full CPU regression results were {"scripts/edge_sem/tests": 411, "scripts/node_sem/tests": 1353, "scripts/DFG/dfg_v2/tests": 2653}. The receipts, weights, predictions, and metrics from 4 successful fits were rechecked and reused. Verification passed for frozen source files, prior artifacts, and document prefixes. A separate runtime_revision.json / seal binds the new monitoring implementation to the original 120 jobs. Only the failed 5th job was registered for attempt_002, rerunning from the same step-zero initial state. After the local commit, execution proceeds in the order of 60 original-name runs → 60 anonymized runs. Successful jobs are not rerun. The model, initial states, graphs, labels, folds, and P2 training rules remain unchanged. This is a resumption record. See ep9_v1/pipeline_complete.json, EP9_REPORT.md, and EDGESEM_REPORT.md for evidence of full completion.

The command executed was python -B -m scripts.edge_sem.recon.ep9_run tests --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2. Both seal-recovery and run used the same --recovery argument. Final experiments will still use a separate batch on a server with sufficient GPU memory. This round covers only local EP9.


After EP9 recovery sealing, local delivery checks stopped because of pre-existing trailing blank lines in 3 frozen source copies and pre-existing trailing spaces in the first failed pytest log. GPU execution had not yet restarted. SHA checks confirmed that the archives were identical to the originals. The corresponding whitespace exceptions were registered in ep9_v1/.gitattributes only for these 4 exact archive paths, preserving all original bytes and failure records. Acceptance of the runtime source, plan/seal, step-zero initial states, 4417 regression tests, and 4 successful results remained unchanged. The same approved recovery_sampling_v2 continued without adding training jobs.


Background EP9 recovery has entered training (local correction commit 9ccdc5f2). recovery_sampling_v2/training_process.json records the current supervisor process. The earlier followup_failure.json records only a resolved historical error in Git archive whitespace checks. Original-name reentrancy_node/fold1/G4R-Api attempt_002 has completed at least 1 epoch. An observed nvidia-smi query raised TimeoutExpired after 5 seconds. The 2nd query succeeded, matching a new live reading, and training continued. See live_recovery_check.json for evidence. The specific underlying cause of the prior failure remains indeterminable from historical records. This timeout does not establish it retrospectively. Formal results still stand at 4/120, with the remainder running in the background in the original order. EP9 remains incomplete.


The EP9 monitoring correction has passed end-to-end verification on an actual job. Original-name reentrancy node fold1/G4R-Api attempt_002 completed all 50 epochs and passed full receipt acceptance. Reloaded best/last outputs were bitwise identical on both inner_val/outer_test. This fit recorded 1 query timeout followed by successful recovery, with no terminal sampling errors. The controller automatically launched the 6th run, reentrancy_node/fold1/G3R-TA. Formal completion now stands at 5/120. EP9 continues in the background. See recovery_sampling_v2/recovered_fit_acceptance.json for evidence. This interim recovery acceptance does not establish completion of the full EP9 batch.


## 2026-11-14 EP9 GPU memory sampling and loading efficiency recovery (v3)
The user authorized the following work. “Fix the problem and optimize training time as well. Prevent further interruptions during training.” Of the formal results, 39/120 were complete. The 40th job, access_control_node/fold_3/G4R-A, stopped after 6 epochs because nvidia-smi timed out on 3 consecutive queries of 5 seconds each. The last valid reading showed 694 MiB free, with no recorded OOM. The failure and previous receipts were preserved in full.
The new execution revision uses 10-second background queries. TimeoutExpired/CalledProcessError are recorded only as explicit monitoring gaps. Intra-epoch checks neither invoke nor await external queries. Contextual readings are never presented as new observations during training. Monitoring results disclose gaps, coverage counts, and the sampling interval. Device identity errors, record write failures, input errors, nonfinite values, and actual CUDA errors still raise errors. The matrix of 60 original-name → 60 anonymized runs totaling 120 jobs, the original initial states, and the P2 training core remain unchanged.
Within each plan load, shared files undergo SHA verification on first use, followed by inode/size/mtime/ctime checks on reuse and at the end. The frozen historical loader is verified at both ends. Checkpoint deserialization still includes immediate SHA verification. Both actual batches of 60 jobs passed the original and new checks. Loading times changed from 24.53→6.62 seconds for original names and 13.88→3.12 seconds for anonymized names. These are sequential measurements of loading alone, with no claim of proportional acceleration for a complete fit.
The 121 newly executed targeted tests passed, including 3 epochs of CPU numerical equivalence testing. The previous passing records for 1353 NodeSem and 2653 DFG tests were reused after confirming that frozen source files were unchanged. Those suites were explicitly not rerun. Production changes were limited to execution.py, runtime.py, and recon/ep9_run.py. The ASTs for construction, binding, and the complete guarded training block were identical, and the trainer SHA was unchanged.
Evidence for this round is in scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/. The 39 successful results continue to be reused. The failed job enters attempt_002 from its sealed initial state. The remaining 81 runs proceed serially in the background under the original plan. This record covers recovery preparation. Actual launch and completion status are established by the new training_process, pipeline_started/complete, and formal receipts.
The final experiments across seven categories will use a separate batch on a server with sufficient GPU memory. Current memory limitations arise solely from the local computer.

Additional recovery measurements. The first resumed job, access_control_node/fold_3/G4R-A, completed 50 epochs and passed best/last reload acceptance. The controller has launched the 41st job, G4R-Api. Formal results now stand at 40/120. The fit function took 236.39 seconds, compared with a mean of 436.34 seconds across three previous folds of the same task and profile, a decrease of 45.8%. The interval from launch to receipt writing was 295.59 seconds, compared with the previous mean of 524.44 seconds, a decrease of 43.6% (excluding subsequent controller acceptance and transition to the next job). Fold differences and the number of best selections may affect duration. These descriptive measurements were obtained without a controlled rerun of the same fold. The new job recorded 24 background queries, 0 monitoring gaps, and 0 terminal errors. See recovery_sampling_v3/live_recovery_acceptance.json for evidence. The remaining 80 jobs continue in the background. EP9 is still incomplete. Neither code commit b1d324fd nor recovery evidence commit b11e7b11 was pushed.


### EP9 — Recovery from a reboot interruption (2026-11-14)

The user explicitly requested, “Resume the training that was interrupted by the earlier reboot.” Recovery checks found sealed receipts for 60/60 jobs in the primary original-name batch and 17/60 in the anonymized sensitivity batch, totaling 77/120. None of the original background processes remained. Anonymized reentrancy_node/fold_5/G3R-TA attempt_001 began before the current WSL startup time. There was no history.jsonl, completion receipt, or Python exception file. The state was preserved in full. A separate attempt_001.interruption.json records the user-reported reboot, startup time, previous PID, and SHA values of all files present at interruption. The telemetry gap does not establish that the reboot caused the interruption.

The recovery directory is scripts/edge_sem/artifacts/ep9_v1/recovery_reboot_20261114T133748Z. Separate recovery authorization and retry approval were created to launch attempt_002 from the original sealed step-zero initial state. The 77 successful runs will not be retrained. Of the original 120 planned runs, 43 remain. Runtime code and configuration are unchanged, reusing the asynchronous GPU memory monitoring and optimized plan loading accepted in recovery_sampling_v3. The new directory’s runtime_revision.json is byte-identical to the v3 original. A separate seal was generated for the new path, and resume_authorization.json binds this resumption. The 39 historical acceptances in the previous revision reflect only the scope at that time. For the current 77 receipts, receipt seals/SHA values are checked first. The original controller.verify_one still verifies complete artifacts, metrics, and weights individually before reuse.

The original plan/seal, initial states, graphs, features, folds, 50 training epochs, and P2 best selection and scoring rules remain unchanged. No algorithms, executors, comparisons, or GPU parallelism were added. This explicitly authorized recovery from an external interruption does not enable automatic training retries. Final experiments across seven categories are still planned for a server with sufficient GPU memory. The local 4 GiB limit affects only the current pilot batch.


## EP9 — E-B completion and EdgeSem v1 freeze

Under PROMPTS r18, this round completed 60 original-name and 60 anonymized formal P2 fits. It reused 120 baseline results in read-only mode. The original-name evaluation is the sole primary endpoint. The anonymized evaluation serves only as a preregistered descriptive sensitivity analysis. H2 uses the larger of the two paired p-values and forms a two-hypothesis Holm family with the sealed H1. The raw p-value for H1 was approximately 0.1997 and remained nonsignificant.

Shared parameters were verified bitwise across all initial states. All A/Api initial states were identical, and u/U were zero. Checks passed for 8 actual fold0 step-zero outputs and 6 cross-view assemblies. Training computations remained unchanged. The additions were analysis_eb.py and recon/ep9_run.py, with E-B identity, matrix verification, and explicit monitoring recovery revisions added to existing entry points. For the three CPU regression suites and verification of all receipts, see ep9_v1/cpu_tests and cpu_tests_delivery1, cpu_acceptance.json, and results/summary.json.

The results report is scripts/edge_sem/EP9_REPORT.md, the consolidated report is scripts/edge_sem/EDGESEM_REPORT.md, and the frozen schema is scripts/edge_sem/artifacts/frozen_schema/schema.json. Mechanism descriptions use only best weights and aggregate incoming edges of outer_test targets without treating nodes/edges as independent experiments. The original graphs, labels, folds, prior artifacts, and frozen DFG/NodeSem retain their original SHA values.

Final experiments across seven categories will use a separate batch on a server with sufficient GPU memory. Current limitations are local, and the server phase will not start automatically. Under the approved delivery adjustment, JSON files of at least 1 MiB are delivered as deterministic gzip copies, with original files, SHA values, and recovery entry points fully preserved. Local training continues to read the original JSON. The plan/seal and computations remain unchanged. Long Windows commands now use base64 standard input for writes solely as a file transfer mechanism.

See ep9_v1/recovery_sampling_v2 for the sampling recovery revision. The original plan remained unchanged. The 4 completed results were reused, and the 5th run restarted from its sealed initial state. Failed queries retain the original exception. Up to 3 query attempts are permitted, with persistent failure halting execution. The three post-revision regression suites are in recovery_sampling_v2/cpu_tests. The actual recovery command was python -B -m scripts.edge_sem.recon.ep9_run run --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2. Separate records cover initial state preparation (prepare), registration (register), acceptance (accept), sealing (seal), and authorization (authorize).


## 2026-11-14: RTX 5080 branch integrating all methodological contributions (Codex)

The user requested a new branch containing all existing methodological contributions. Created rtx5080-rebuild in a separate working tree at /home/zhao/SmartContract/ge-sc-llm-rtx5080, based on edge-sem@88cc13a7. Merged the latest DFG v2 design, compile-repair@0e6830ed (CP2.2), and main history. The latest remote NodeSem commit and DDG v1.1 were already ancestors. See docs/rtx5080_branch_manifest.json for full source SHA digests, per-file object verification, and conflict resolution. The entry point is MIGRATION_5080.md.

The original branches were retained. The full text of both historical handovers from main is already included in this document. README retains the current integration entry point, and the original bytes of auto_version_solc.py are preserved. No algorithms or training computations changed. The compile_repair subtree matches its original branch. This round completed integration only. Acceptance of the 5080 environment and the source-to-training workflow remains outstanding. CP3 does not advance automatically. Prepare external foundation models separately at pinned versions and retrain project weights in new batches. Register the original-name primary view and anonymized comparison interface under a subsequent new plan. Use an independent batch for the final server experiments. Do not impose the original local GPU memory constraint as a fixed rule on the new machine.


## 2026-11-15: Upstream hcg graph construction package (Claude)

Added the root-level `hcg/` package (entry point `python -m hcg build`, documented in hcg/README.md) to build contract-level and line-level graphs, contract labels, and 512-dimensional tokenizer features from raw .sol files for all seven Dataset A classes. After alignment by contract name, the seven reconstructed classes matched the authors’ graphs in data/upstream_mando_llm exactly for every node, edge, and attribute. Contract labels also matched. Node labels follow the public annotation policy in Test_code/label_pipeline (2026-10-10). Both annotations_preprocessed and label_differences were reproduced item by item for all seven classes. The authors’ edge names were mapped by edge creation sites in CFG_solidity.py (table in hcg/cfg/author_schema.py, bound to that file’s SHA-256). No changes were made to process_graphs, DFG v2, NodeSem, EdgeSem, compile_repair, or sco_models.

Removed the graph construction scripts superseded by hcg and one-off diagnostic scripts under scripts/ (46 files in total), together with three experiment directories: access_control_test, author_label_audit_20261009, and reentrancy_ablation. The failure sets of all test suites matched item by item before and after deletion. Referenced files encode_tokenizer_features.py, line_mapping.py, labeling_v2, and verify_*_archive.py were retained. Integration of the new graphs with downstream modules and the remaining five classes was registered as the second stage and has yet to be performed.


## 2026-11-29 to 11-30: Faithful MANDO-HGT reproduction (mandohgt/, branch mandohgt) (Claude)

Purpose: Establish a baseline for the MANDO-HGT migration. Upstream `MANDO-Project/ge-sc-transformer` was pinned at f791a855. The code was placed unchanged in `mandohgt/upstream/` (git blob id verified for every file). No line of upstream code was modified. All changes are external to it. The entry point is `python -m mandohgt {fetch,build,verify,train,report,check-batching}`. See mandohgt/README.md for instructions.

- **Graphs.** Upstream did not release the graphs for the source-code track. They were rebuilt using the bundled Slither 0.8.0 generator. The `verify` command used the authors’ published node embedding matrices and inadvertently committed line-level denial-of-service graph as references. All 135 checks passed, and 423/423 and 846/846 contracts compiled.
- **Reproduction conditions (pitfall 1, compilers).** The authors’ compiler directory lacks 0.4.10, 0.4.11, 0.4.13, 0.4.16, 0.4.18, and 0.4.20. Installing any one causes failures for contracts that the authors successfully compiled. Version 0.4.10 also crashes the upstream CFG generator.
- **Pitfall 2, labels.** Upstream selects the last entry with a matching name without filtering by class. In practice, this affected only `0x627fa62c…`. The `--labels category` option filters by class and must be used consistently when comparing methods. The paper baseline `authors` remains the default.
- **Training protocol.** Following the paper, use 100 epochs at line level and Adam at 0.0005 with OneCycle to 0.01 at contract level. The effective OneCycle schedule is 0.0004 → 0.01 → 4e-8, including in the authors’ own trainer. Each configuration has a separate `runs/<id>/` directory. Resumption is rejected after graph content changes.
- **Pitfall 3, contract-level gradients.** Pooling in the upstream contract-level model breaks gradient flow, leaving only the final linear layer trainable. The corrected version is `--pooling differentiable`. The baseline decision specifies evaluation of new methods using the authors’ model (`authors`).
- **Environment.** By default, `mandohgt/env/setup.sh` clones `mando` to `mandohgt`, preserving the original environment.
- **Results.** Codex completed a faithful run with 5 repetitions on the 3050 (35 line-level runs in 48 minutes and 35 contract-level runs in 14 minutes).

For detailed records, see the 2026-11-29 section of docs/migration_5080.md. For training changes, see Sections 1–3 of docs/history/training_changes_2026-12-02.md.

The `mandohgt` branch was subsequently fast-forwarded to `dataset-b-compile` (ed124a65), incorporating Dataset B commits from another session. The fast-forward preserved history. The earlier commit 7ce8034c provides the branch state containing only Dataset A.


## 2026-12-02: Failure-aware semantic layer and paired training (semgraph/, branch semgraph) (Claude)

**Work completed.** Added a layer of semantic edges to the MANDO-HGT graphs reconstructed by mandohgt. Existing nodes, node types, labels, and upstream edges remain unchanged. Starting with V1, each file receives one unlabeled REVERT node. The layers in `semgraph/layers/` are listed below.

- ICFG：`call`、`ret`、`mod_enter`、`placeholder`、`mod_exit`。
- Classical CDG: `cdep`.
- Failure-aware CDG: `cdep_abort`, representing control dependencies that arise only when failure semantics are modeled.
- DFG：`ddep`、`param`、`retval`。
- Failure edges: `abort` (failure site → REVERT) and `catch`.

Failure sites are defined according to the Solidity specification: require/assert, revert, throw, external, transfer, create, checked_arith, div_mod, index, enum_conv, and callee.

Variants include V1 (ICFG), V2 (V1 + classical CDG + DFG), V3 (proposed method), V3noDFG, and P (placebo, randomly rewiring V3 failure edges within each file by source and target node type while matching V3 relation triples and edge counts). The entry point is `python -m semgraph {build,audit,check-batching,train,report,compare}`. See semgraph/README.md for the design, thresholds, and figures, and Sections 4–6 of docs/history/training_changes_2026-12-02.md for training changes.

**Revisions that evening (89d71bc4).** A dedicated probe contract exposed two defects during reexamination.

1. **The CDG omitted Ferrante’s ENTRY→END augmentation.** Statements always executed within a function had no dependence on the entry, breaking the interprocedural control dependence chain “call site → callee entry → callee statement” in the system dependence graph. The augmentation was added.
2. **Pitfall 4, Slither SSA does not version state variables across internal calls.** In `total = a; bump(3); t = total;`, `bump` overwrites `total`, yet the previous graph contained `total = a → t = total` and lacked edges into and out of `bump`.
   - State variables now undergo reaching definitions analysis on the assembled function units, with callee summaries computed to a fixed point over the call graph.
   - Internal calls, library calls, and `this.f()` share storage. Only writes to an entire value-type variable kill prior definitions. Writes to mappings, arrays, or structs do not. Writes on revert/throw paths do not propagate forward.
   - No edges model storage flows across transactions. This is the sole dependency excluded by the plan.

Dataset A was rebuilt after the revision, and all gates passed again.

**Verification (cloud CPU).**

- Matching: Across Dataset A’s 7 classes × 2 levels, statement matching reached 100%, with no files missing facts.
- Placebo: Relation triples for P matched V3 across all 14 sets.
- Batching equivalence: Full-graph and batched logits differed by ≤ 5e-7, and gradients differed by ≤ 2e-6 times the maximum gradient.
- End-to-end: V0 and V3 supported 50 epochs of contract-level training.
- All 38 unit tests passed. The fixture tests/semgraph/fixtures/probe_ip.sol covers virtual dispatch, super, libraries, external calls, base constructors, storage flow through calls, preservation of prior definitions on mapping writes, and entry dependence.

**Pitfall 6, Slither SSA and Python versions.** Slither 0.8.0 can be installed on Python 3.12 using `safe-pysha3`, but data dependencies differed for 5 of 60 contracts. The root cause is a defect in Slither itself. Traversal order in `is_used_later` depends on object addresses, causing inconsistent inclusion of φ at loop headers. Version 0.11.6 exhibits the same issue.

Since 2026-12-03, semgraph has used its own reaching definitions analysis for local data dependencies (fact format v4), eliminating the dependence on SSA. Results agree between 3.8 and 3.12. The upstream graph does not use SSA, so V0 is unaffected. Graph construction remains in a Python 3.7/3.8 environment because newer Slither releases change MANDO-HGT graphs, including node type names and implicit RETURN nodes (see the 2026-12-03 section of docs/migration_5080.md). The 5080 uses separate environments for graph construction and training.

**Pitfall 5, GPU memory and time.** The cost per HGT layer grows with “number of relation triples × number of nodes”. V3 has 302–384 relation types (104–126 in V0). The contract-level full-graph forward and backward passes for V3 require more than 8 GB on CPU, so use `--batch-files 16`, which reproduces the full-graph results exactly. All variants in a comparison must use identical `--split`, `--batch-files`, `--reflect`, and `--pooling`.

**Current status and next steps.**

1. The experiment has been streamlined to V0, V3, and P, with two paired tests: V3 versus P (primary) and V3 versus V0 (secondary).
2. See “Development runs on the RTX 3050 (Codex)” in semgraph/README.md for the 3050 development procedure (5 repetitions, approximately 8 hours). Assign background execution to Codex. The final 20 repetitions will take approximately 33 hours.
3. The 5080 requires a new DGL stack (CUDA 12.8 or later, PyTorch 2.7 or later, no official DGL build for the 50 series). Adopt it for the final runs and Dataset B only after reproducing the faithful Dataset A results and passing `check-batching`.

**Outstanding work.**

- The semgraph graphs for Dataset B have yet to be built.
- Whether to include storage dependencies across transactions remains undecided.
- As agreed, integrate A-HCG on top of this layer later.
- The repository remains public and should be made private after completion.


## 2026-12-03: Migration of MANDO-HGT / semgraph training to the 5080 (Claude)

**Work completed.** Training and graph construction on the 5080 use separate environments.

- **Graph construction environment.** The host Python 3.8 CPU environment runs Slither 0.8.0 and the upstream generator.
- **Training environment.** Use the existing image `mando-llm:5080` without rebuilding it.

Both environments share the working directory `data/mandohgt/`. Links in it now use relative paths (`graphs._relink`), so the host and container (checkout mounted at `/work/repo`) resolve them to the same directory. Additions include the following.

- `mandohgt/compat.py` supplies only missing interfaces, currently `read_gpickle` for networkx 3.
- `mandohgt/crosscheck.py` provides graph digests and model fingerprints.
- Software stack records and resumption safeguards in `run.json`.
- `semgraph crosscheck graphs|export|compare`；
- `semgraph compare --baseline-work`；
- Reference data in `semgraph/reference/`.

**Pitfall 7, zero gradients and absent gradients.** For node types that do not contribute to the loss, the new stack returns all-zero gradients and the old stack returns None. Set comparison would produce false alarms, so comparisons treat absent gradients as zero and apply numerical tolerances. The treatments are mathematically equivalent because training files are fixed and Adam will not update these parameters.

**Pitfall 8, ignored json and results.** The `.gitignore` file ignores `*.json` and `results/`. The exception `!semgraph/reference/*.json` was added for reference files. Continue using `git add -f` for 3050/5080 results and pushing them to `results/...` branches as usual.

**Verification (new cloud CPU stack: Python 3.12.3, PyTorch 2.2.1, DGL 2.1.0).**

- G2: 42/42 matched.
- G3: Across 4 cases, logits differences were ≤ 1.7e-6 and relative gradient differences were ≤ 1.3e-6.
- Batching equivalence passed.
- V3 training passed at both levels. Resumption after switching back to the old stack was rejected.
- Tests: 53/53 passed.

Repeated exports of the reference files were byte-identical.

**Next steps (Codex, 5080).** Follow Section 7 of docker/README.md.

1. Create a `semgraph` worktree.
2. Build graphs on the host and run G2.
3. Run G1, G3, and G4 inside the container.
4. Retrieve the 3050 results branch and run G5.
5. After passing, measure runtime and perform 20 final repetitions.

Verify the image’s DGL 2.5 / CUDA combination on the 5080 using G1 and G3–G5. Decide on Dataset B after the final Dataset A results become available.

**2026-12-03 addendum.**

- **Execution.** Codex is unavailable on the 5080. Use `docker/semgraph.sh` instead.
  - `accept`: G1–G4, including graph construction.
  - `g5`: Comparison with the 3050.
  - `final`: Runtime measurement followed by 20 formal repetitions.
  - `publish <name>`: Push the results branch.

  Each stage stops on error, writes logs, and supports resumption.
- **Pitfall 9, node numbering changes with each build.** Sort line-level logits in model fingerprints by node content. Otherwise, a rebuilt graph (required on the 5080) will cause a spurious G3 failure. The correction was verified by random renumbering.
- **Pitfall 10, `mandohgt build` is nonincremental.** Every invocation rebuilds all sets with identical content, taking approximately 25 minutes on 2 cloud cores.

**2026-12-03 review addendum.** All migration code has been reviewed. See Section 10 of training_changes_2026-12-02.md for issues and fixes. The two most important are below.
- **Pitfall 11, comparisons paired only repetitions available on both sides.** This could yield apparently complete conclusions from incomplete results. Such comparisons are now rejected by default.
- **Pitfall 12, code changes did not invalidate acceptance markers.** After pulling new code, subsequent stages could run on code that had not passed acceptance. Markers are now bound to the commit.

The final run on the 5080 uses a single batch (`--batch-files 0`).

**2026-12-03 external review addendum (Claude).** All three issues raised against 061f4e24 were reproduced and corrected. See Section 11 of training_changes_2026-12-02.md.
- **Pitfall 13, p ≥ 0.05 does not establish equality.** Failure to reject in a difference test establishes only that no difference was detected. With 1 pair, p is always 1, and noisier results are more likely to pass. G5 now uses an equivalence test. The researcher must specify the margin `G5_MARGIN` (`G5_MARGIN=<points> bash docker/semgraph.sh g5`), with no default. Pairing also checks repetition indices and split digests on both sides.
- **Pitfall 14, SlithIR `Length` also merely “names a location”.** The lvalues of `Index`, `Member`, `Length`, and `Balance` are reference variables and do not themselves constitute writes. Excluding only the first two makes `if (a.length != 0)` count as a partial write to `a`. This affected 210 files in Dataset A. All 28 V3 and P graphs were rebuilt with facts v5. The G2 references and G3 references for V3 were rewritten. Additionally, Slither derives `local_variables` from a set, so local variables are now numbered by source position.
- **Pitfall 15, run-level software stack records could be “inherited”.** When a copied legacy run lacked a stack record, the previous code recorded the current stack and skipped training based on the completed count. Each result now records its own stack. Results lacking records cannot resume and may be adopted with `--adopt-stack` only on the original machine in the original environment. Do not copy 3050 results into the 5080 working directory. G5 reads them using `--baseline-work`.
- **3050.** Existing V3 and P results are invalid. Rebuild the graphs using the new code and rerun these variants. V0 is unaffected. To resume earlier V0 runs on the 3050 using the new code, add `--adopt-stack`.

**2026-12-04 G5 acceptance and final repetition count (Claude).** See Section 12 of training_changes_2026-12-02.md.
- The 5080 underwent renewed acceptance at 3beaa0ed and passed G5 (margin ±1.0 buggy F1). The mean line-level difference was +0.03 (90% interval [−0.01, +0.07]), and the contract-level difference was −0.11 ([−0.38, +0.17]). Independent recomputation from the raw results confirmed these figures.
- Final runs now use 10 repetitions per class (`REPEATS`, default 10, which can be increased before resuming). With 6 repetitions, individual classes cannot attain significance after Holm adjustment, so this option was dropped.
- **Pitfall 16, stage markers and the driver script.** If a marker included `docker/semgraph.sh` itself, changing a parameter for a later stage would invalidate completed accept and g5 checks, requiring hours of reruns. Markers now cover only graph construction and training code.
- Next, run `bash docker/semgraph.sh final` on the 5080, then `bash docker/semgraph.sh publish final` after completion.

**2026-12-04 Task-level parallel training (Claude).** See Section 13 of training_changes_2026-12-02.md.
- `semgraph train --workers N` (`mandohgt/schedule.py`): N processes share one GPU. Each repetition is written separately on completion, with results sorted by repetition index. After interruption, only missing repetitions are run. Results match sequential training (identical values on cloud CPU, including resumption after interruption).
- The `final` stage defaults to 4 processes (`WORKERS`) and first requires G6 (`check-parallel`, agreement between parallel and sequential execution on the 5080).
- **Pitfall 17, background processes and signals.** Processes launched with `&` in a noninteractive shell ignore SIGINT. Python exits directly on SIGTERM by default, leaving orphaned pool workers that continue training and writing results, conflicting with resumed runs. The scheduler now handles SIGTERM, workers set `PR_SET_PDEATHSIG`, and a training lock protects the working directory.
- **Pitfall 18, GPU memory with multiple processes.** GPU memory limit per process = 80% / N. Determine whether each graph fits in a single batch using one process’s share, and reassess whenever the worker count changes.
- On the 5080, use the sequence `git pull` → `accept` (approximately 14 minutes) → `g5` (results already available, approximately 1 minute) → `final`.

**2026-12-05 Final result verification and supplementary experiments (Claude).** See Section 14 of training_changes_2026-12-02.md.
- The final results (10 repetitions per class) were verified. At line level, V3 exceeded P by 0.85 (all 7 classes significant after Holm adjustment) and V0 by 5.80. At contract level, V3 and P matched exactly in all 70 pairs.
- Reason for the contract-level tie: The published classifier trains only the last layer, leaving HGT random. Rewiring failure edges changes the contract’s mean embedding by only 2e-4. This is consistent with the plan, which specifies that contract-level evaluation measures only untrained HGT. However, this comparison cannot demonstrate the contribution of the new graph. Low contract-level access control performance was already present in the faithful reproduction (74.46) and reached 89.41 with trainable pooling.
- The supplementary experiment `supplement` (6 repetitions per class) covers line-level V2 (the planned core test of V3 versus V2) and contract-level V0, V3, and P with trainable pooling.
- **Pitfall 19, isolated node types.** REVERT nodes in V1 and V2 had no edges, and upstream HGT raised `KeyError: 't'` for node types receiving no messages. Only variants with failure edges now add REVERT nodes.
- **Pitfall 20, coupling of process count and batch size.** The process count determines whether each graph fits in one batch. Changing that count triggers a new batch size selection. A different batch size changes the run identifier, excluding previously trained results. By default, `WORKERS` now retains the process count selected for final.
- On the 5080: `git pull` → `accept` → `G5_MARGIN=1.0 bash docker/semgraph.sh g5` → `final` (repeat only G6 and reporting) → `supplement` → `publish supplement`.

**2026-12-05 Scheduling contract-level trainable pooling (Claude).** See Section 15 of training_changes_2026-12-02.md.
- Full contract graphs exceed GPU memory with 3 processes because upstream HGT computes K, V, and Q for every node of each applicable type for each relation type and retains them for backpropagation. V3 has 354–384 relation types. The forward pass for the largest set uses approximately 3.9 GiB. Do not raise the fraction to 90% because doing so is unsafe and likely insufficient.
- The `supplement contract` stage first benchmarks candidate configurations (defaults of “2 processes with full graphs” and “3 processes with batches of 16 files”). It concurrently trains as many copies of the largest set as there are processes and records GPU memory, runtime, and runs per hour. Select the fastest configuration that fits. Name records by level, pooling, set, process count, batch settings, GPU memory fraction, and code version. Reuse only exact matches. The repetition count is `CONTRACT_REPEATS` (default 6).
- **Pitfall 21, GPU memory requirements scale with relation type count rather than edge count.** V3 has approximately 3 times as many edges as V0, but memory growth is driven by the number of relation types (384 versus 126) and the size of each node type.
- On the 5080: `git pull` → `nohup bash docker/semgraph.sh supplement contract >/dev/null 2>&1 &` (line-level V2 is complete, and `supplement line` can regenerate the report) → `publish supplement`. There is no need to rerun accept, g5, or final.


## B2R line experiment on the 5080

Author: Codex. The experiment branch `train/b2r-line-kfold5-seeds2` starts at the published B2R time-audit commit `e2dc5d54`. It adds ordinary, file-level five-fold evaluation of V0, V3 and P. Two training seeds reuse the same folds for all seven categories. The experiment covers 210 line-level fits at 50 epochs each. The release's grouped-split evidence is retained. See the [prior signed B2R handover](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/7a5adf405645ae399040869fc45519ef16510234/docs/history/training_changes_2026-12-08.md). The new launcher uses its own work directory, checks the seven actual graph sets, supports fold-level resumption, and publishes on a separate results branch. The arithmetic graph requires this local check because the parent verification job was cancelled. The RTX 5080 measurements will be available after the operator runs the launcher. [Training configuration, fold counts and 5080 commands](training_changes_b2r_line_kfold5.md)

### Strict B2R line preflight

Updated by Codex on 2026-12-08. In the first B2R access-control build the compiler count reached 149/149 while Slither skipped function bodies. The training branch now builds CFG, CG and semantic facts from a single strict parse. The independent audit freezes projected source lines for 1,661 distinct eligible inputs across seven tasks. The graph builder rejects a changed projection or incomplete parse before a GPU job can start. The 5080 acceptance stage exercises all 21 graphs and five folds for two epochs each and binds the resulting 105 checks to the runtime configuration. Formal training uses the established 210-fit protocol. Use the same `accept`, `final` and `publish` stages as the original handoff. [Investigation, evidence and 5080 commands](training_changes_b2r_line_kfold5.md)

### B2R line GPU settings and representative capacity check

Updated by Codex on 2026-12-09. The B2R launcher now uses Claude's Dataset A `WORKERS` and `BATCH` controls. After `accept` has verified all seven categories, choose `WORKERS=1 BATCH=0 bash docker/semgraph-b2r-line.sh final` for a whole fold on one worker, or `WORKERS=2 BATCH=16 bash docker/semgraph-b2r-line.sh final` for two jobs with up to 16 files per batch each. You can also pass the pair to `accept` and start a bare `final` later. The default worker count is the saved choice, or four on a fresh checkout.

The 105 GPU preflight fits described in the 2026-12-08 entry have been replaced by one two-epoch fit per candidate on the largest V3 line graph, arithmetic fold 0. An automatic batch choice can fall back from a whole fold to 16 files on a memory allocation failure. An explicit batch setting is tested exactly as supplied. Each option uses the same 21 verified graphs, five frozen file folds and two seeds for the 210 formal results. After an older process exits, switch revisions in the same B2R worktree to reuse its verified graph builds. [Current commands and verification](training_changes_b2r_line_kfold5.md)

### One training seed for the B2R five-fold line experiment

Updated by Codex on 2026-12-09. Run `REPEATS=1 WORKERS=2 BATCH=16 bash docker/semgraph-b2r-line.sh final` for seed 1 across all seven categories, three graph variants and five file folds (105 formal fits). The launcher records the requested count so restarts, reports and publication use the same seeds. Seed-1 fits at the same configuration retain their existing run IDs. The single-seed summary reports the five-fold mean and leaves the cross-seed standard deviation blank. Set `REPEATS=2` on a later `final` to complete both seeds. [Training and publication commands](training_changes_b2r_line_kfold5.md)

## 2026-12-10 — B2R contract-level RTX 5080 launcher (modified by Codex)

The independent `train/b2r-contract-kfold5` branch runs V0 and V3 with differentiable pooling, seed 1 and five paired file folds across seven categories (70 fits). Contract classification uses all 3,818 category/file rows on the published B2R global origin map. Acceptance measures two concurrent 16-file workers against a single worker at 16 and 32 files on the same two heavy V3 folds. The fastest passing pair is saved for formal training. Explicit settings also support one worker and a full-fold batch. Verified results are published from a separate worktree. The [contract training notes](training_changes_b2r_contract_kfold5.md) give the commands, model parameters, selection policy, restart behavior and result layout.

## 2026-12-12 — B2R contract training on AutoDL RTX 4090

Modified by Codex. The branch `train/b2r-contract-4090` starts at `c855b5f0efbfb5e88a8861b3f8f5f6cebe2ed92d` from `train/b2r-contract-kfold5`. It runs the existing 70-fit protocol in separate CPU and GPU environments. CPU-only PyG extensions require CUDA to be hidden during graph construction. The training process retains access to the RTX 4090.

Use [the AutoDL training notes](training_changes_b2r_contract_4090.md) to switch the initial single-branch clone, verify the runtime, run acceptance and resume training. The launcher writes to `runs/b2r-contract-4090`. Only the explicit publication step creates a `results/b2r-contract-4090-*` branch after validating all folds. The CPU checks and local Git tests do not establish completion on the rented GPU.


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
- `compile_repair/tests/test_environment.py`
- `compile_repair/tests/test_pipeline.py`
- `docs/history/github_archive_prompt8a_2026-10-27.md`
- `docs/history/github_archive_prompt8b_2026-10-28.md`
- `docs/history/github_archive_prompt8d_2026-10-29.md`
- `docs/history/github_archive_prompt8e_2026-10-29.md`
- `docs/history/github_archive_prompt8f_2026-10-29.md`
- `docs/history/github_archive_prompt8g_2026-10-30.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.


## 2026-12-13 | English methods and research records

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`288ab422f129`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/288ab422f129e3be2f0e97643e0bb0895ddb28a7). No model was trained during this revision.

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
- `docs/history/training_changes_2026-12-02.md`
- `docs/migration_5080.md`


## 2026-12-13 | English research histories and specifications

Modified by Codex. This revision translates the following files or shared sections, preserving the sequence of proposals, corrections, acceptance checks and reported results. The histories describe the original experiments. Earlier hashes and byte offsets refer to the source versions. The pip metadata examples use fullwidth Latin letters to retain two-cell display widths where applicable. Translated audit commands and local paths describe past runs and require the corresponding source environment for exact replay. No training was rerun for this documentation update.

- `compile_repair/PROMPTS.md`
- `compile_repair/artifacts/cp0_1_env_v1/pip_install_report.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution_isolated.json`
- `compile_repair/artifacts/cp0_1_env_v2/final_audit_command.txt`
- `compile_repair/docs/CHANGE_LOG.md`
- `docs/history/handover.md` (shared sections only)
- `docs/history/training_changes_2026-10-07.md` (shared sections only)


## English translation | 2026-12-13

Translated by Codex. The historical decisions, measurements and permissions above apply to their original experiments. No new experiment was performed. See [the previous revision](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/25c791486107b9d7879bb47af4ea277cdbc2e7de/docs/history/handover.md) for the source text.
