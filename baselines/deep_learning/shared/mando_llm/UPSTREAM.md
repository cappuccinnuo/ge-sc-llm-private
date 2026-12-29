# MANDO-LLM source and parameter audit

## Evidence and provenance

The adapter implements the tokenizer-based variant of
[MANDO-LLM, TOSEM, Sections 4.4–4.5 and 5.3–5.4](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf).
The public reference is
[MANDO-Project/ge-sc-llm, TOSEM-release, 6c8d241](https://github.com/MANDO-Project/ge-sc-llm/tree/6c8d241b1829bbc4b55315568a6d71f70de2b7ab).
The [local source archive](upstream/) preserves the release's 53 Python
files and `requirements.txt`. All 54 Git blob IDs were checked against
the pinned revision, including the files listed below. Figures, datasets,
outputs and the prebuilt macOS library are outside this source archive.

| Public source | Git blob ID | Evidence |
| --- | --- | --- |
| [graph_classifier.py](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/graph_classifier.py) | `3bfefbe7f735cfaea642d611a5ee834fa4ca63df` | File batches, Adam overrides, unstepped scheduler and stopping |
| [node_classifier.py](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/node_classifier.py) | `ff609d1bdb5b03eac44a656802dd2ce1246fb375` | Whole-graph masks, OneCycle updates and validation timing |
| [sco_models/model_hgt.py](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/sco_models/model_hgt.py) | `8601f365539b5698e236f1dc7af86d3b06fcee33` | HGT architecture, features, mean pooling and detached file embeddings |
| [sco_models/classifier_cli.py](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/sco_models/classifier_cli.py) | `1cac69ac8cd99604738993c6bb38cf5bb908cf72` | Runtime defaults including epoch budget and graph batch size |
| [sco_models/tools.py](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/sco_models/tools.py) | `5c6384b61b204e2e93608729ea9e9f268c5b41a3` | Patience, delta and saving at the stopping epoch |

### Runtime provenance

The benchmark uses the working implementation from
[baselines at cd90ec0](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/cd90ec02626783dc7480e8e185a7d87ec81b03d1).
The runtime and the unmodified archive have separate roles. The archived
entry points retain their original imports, defaults and fold selection.
Use [run.sh](run.sh) to apply the shared splits and scoring rules.

| Component in this directory | Origin and changes |
| --- | --- |
| [runtime/mando/models](runtime/mando/models/) | The HGT model, graph utilities, opcodes, early stopping and metrics from the working implementation, with the same file bytes. |
| [runtime/mando/graphs](runtime/mando/graphs/) | Parser and CFG dependencies from the same revision, including the pinned Solidity grammar source, header and license. The existing CFG creation-site table requires this parser version. |
| [runtime/hcg](runtime/hcg/) | Local graph conversion, tokenizer loading and labeling helpers. Imports and paths are package-relative. The row mapping module retains the preprocessing and projection functions used by the adapter. Shared data loading stays in the common benchmark. |
| [env/stage2_dgl.py](env/stage2_dgl.py) | The same verified DGL installation and probe helper, copied from the previous checkout. |

[upstream.sha256](upstream.sha256) pins both the release archive and the
executable runtime. Paths are relative to this method directory. Run
`bash run.sh verify` here to check the files without a Python environment.
When updating, verify source identities against the intended revision,
review the effective diff and refresh the affected pins. A parser change
also requires checking the edge table against the new creation sites.
[graphs.py](graphs.py) also hashes the Python parser tree, grammar, relevant
library versions and feature revision when generating a cache key.

## What both profiles train

- Build the original control-flow and call graph using
  [runtime.hcg.cfg.builder](runtime/hcg/cfg/builder.py).
  [author_schema.py](runtime/hcg/cfg/author_schema.py) restores the edge
  names used by the authors' released graphs from creation sites in the
  pinned Solidity parser. The public parser emits a generic `next` for
  several of these relations. An unknown site stops processing.
- Use `inside_token` explicitly. The generic public CLI also exposes other
  feature types and defaults to node type. The selected MANDO-LLM variant
  uses [Salesforce/codet5p-770m](https://huggingface.co/Salesforce/codet5p-770m/tree/3f7cc6e80aee6612f41253b5ee28f09f86faa35f)
  **token IDs**. Encode quoted, escaped node code with special tokens, keep
  the first 512 IDs, right-pad with the tokenizer pad ID and store float32.
  Input features stay fixed. The adapter never runs a transformer encoder.
  No teacher, SemGraph corrections, extra DFG, N1, N2 or N3 features enter.
- Use the packaged [HGTVulGraphClassifier and HGTVulNodeClassifier](runtime/mando/models/model_hgt.py).
  They build a reflected typed DGL graph, use type-specific projections,
  two HGT layers of width 128 with eight heads, layer normalization and
  dropout 0.2. The graph head mean-pools per file. The node head uses each
  native node. Both have two logits, cross-entropy and Adam. The decision
  is `P(buggy) > 0.5`. A tie is clean.
- The file optimizer uses batches of up to 256 files and weight decay
  `5e-6`. The node optimizer takes one masked full-graph step per epoch
  with zero weight decay. The generic node batch-size option is unused by
  this path. Trainer and model code take precedence over unused CLI values.

## Effective settings

The paper specifies the feature width, hidden size, layers, heads, loss,
learning-rate ranges, early-stopping parameters and decision rule.
It does not specify every implementation detail. The default uses the
project's earlier reproduction choices for the remaining settings,
including the 50-epoch cap. The public code uses a different cap and file
optimizer behavior. Preserve these distinctions in experimental reports.

| Setting | `paper` file | `paper` node | `release` file | `release` node |
| --- | --- | --- | --- | --- |
| Epoch cap | 50 | 50 | 100 | 100 |
| Adam constructor LR | 0.0005 | 0.0002 | 0.00005 | 0.0002 |
| Applied schedule for a full run | 0.0005 → 0.01 → 0.0005 | 0.0002 → 0.005 → 0.0002 | constant 0.0004 | 0.0002 → 0.005 → 0.00000002 |
| OneCycle max LR | 0.01 | 0.005 | 0.01 | 0.005 |
| Initial / final division factors | 20 / 1 | 25 / 1 | 25 / 10000 | 25 / 10000 |
| Scheduler step | each update | each update | initialization only | each update |
| Patience / delta | 7 / 0.001 | 7 / 0.001 | 10 / 0.005 | 7 / 0.001 |
| Default gradients | HGT and head | HGT and head | file head only | HGT and head |
| Inner validation | post-update, eval | post-update, eval | post-update, eval | pre-update logits with training dropout |
| Weights evaluated | minimum inner CE | minimum inner CE | stop or cap | stop or cap |

The table shows defaults. The independent `--contract-gradient` switch
overrides only the file gradient row. A `paper` run with `detached`
keeps every paper optimizer and model selection setting. A `release`
run with `connected` keeps every release optimizer and model selection
setting. Early stopping can truncate the schedule.
The smoke budget of one epoch changes OneCycle initialization. Fold JSON
records the actual first LR, first Adam beta1 and per-update LR history.

### What the release shows about the gradient

The paper never says that the encoder is frozen. Section 4.4 describes
training by back-propagation and Section 5.6 interprets contract-level
attention. The released code detaches the pooled embedding, so only the 258
classifier parameters of the file model receive gradients. In all 14
contract-level checkpoints in the authors' public asset folder, every graph
weight still lies inside its initialization range. All 14 line-level
checkpoints are trained. Those files do not include the tokenizer variants
behind the paper's main tables, so this does not prove how those numbers were
produced. Report `connected` and `detached` side by side.

### Why the file settings differ

1. The public graph trainer initializes Adam with `0.00005`, then builds
   `OneCycleLR(max_lr=0.01, total_steps=epochs)`. The constructor sets the
   initial rate to `0.01 / 25` and beta1 to `0.95` for the standard budget.
   The call to `scheduler.step()` is commented out. The release profile
   reproduces this effective rate throughout training.
2. The public model converts each mean embedding to a Python list and
   creates a new tensor from the lists. That stops gradients before the
   file classifier. A source comparison found that the existing local
   model replaces this conversion with `torch.stack`. In `detached` mode
   the adapter freezes the encoder and input projections. The input token
   IDs are already fixed, so no gradient flows through the pooled tensor.
   Dropout stays active during training and the classifier remains trainable.
   The CPU regression test executes the archived class with trainable
   parameters and checks the logits and weights after each Adam update.
3. The public node trainer reuses the training forward pass for its
   validation mask. Its validation logits predate the optimizer step.
   Release scoring uses the final updated weights with dropout disabled.
   The paper profile evaluates validation loss again after the update
   with dropout disabled and restores its absolute minimum. This is the
   local reproduction policy for model selection.

## Explicit protocol changes

### Source rows and native supervision

The public [graph generator](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/process_graphs/tree_sitter_codeviews/generator.py#L33)
records the rows covered by a node. The trainer's
[label reader](https://github.com/MANDO-Project/ge-sc-llm/blob/6c8d241b1829bbc4b55315568a6d71f70de2b7ab/sco_models/graph_utils.py#L174)
reads previously stored vulnerability records. Neither step establishes
how the authors assigned training labels to multiline spans.

For A and B2R this benchmark applies the same reconstructed endpoint
convention to the shared annotations. [The worked example](HANDOFF.md#endpoint-example)
shows the rules for ordinary and synthetic nodes. Extending the A
convention to B2R is a project decision. The MANDO-HGT reference labels
continue to use their complete source row sets. This distinction applies
to both training profiles.

### Contract and line graphs in the release

The [release CLI](upstream/sco_models/classifier_cli.py) pairs Tree-sitter
contract checkpoints with CFG+CG graphs. For localization it pairs files
named `*_tree_sitter_cfg_cg_hgt.pth` with `*_tree_sitter_cfg_compressed_graphs.gpickle`.
All seven public Tree-sitter node checkpoints load strictly against the
corresponding CFGs. None loads against the Tree-sitter CFG+CGs restricted to
the same 423 file-category pairs. The seven older node checkpoints match
their own CFG+CG graphs. These [released checkpoints](https://drive.google.com/drive/folders/1EJAwvVFlpuCYjT5Iosqr8R5eVzmhlSNk)
use one-hot node types. Their shapes cannot establish the exact graphs used
for the paper's 512-dimensional token experiments.

The benchmark builds a Tree-sitter CFG+CG for both tasks. The Dataset A
comparison matched node types, source rows and typed connections against
the authors' contract graphs on 846 file-category pairs. Localization uses
the corresponding 423 positive pairs. The released contract graph builder
does not reproduce the separate localization CFGs. Excluding end markers,
the patch author's comparison found 66,942 of 69,111 released CFG nodes in
the rebuilt graphs. Many unmatched nodes represent expressions such as
modifier uses in function headers.

This choice lets A and B2R use the same builder. Both training profiles
use the five shared outer folds and CodeT5+ token IDs. The paper describes
ten folds for localization and compares three tokenizers. Here `hcg_node`
always refers to the graph built by the benchmark. The separate V0 graph
only supplies the common evaluation nodes.

### Folds and model selection

The original training entry points create their own folds and use held-out
loss to control stopping. The benchmark instead calls the shared
[Benchmark](../../../common/inputs.py) once and uses its test files only for
final scoring. The inner validation partition comes from outer training.
The adaptation also uses the project's eligible file lists, source
coordinates, failure accounting, five-fold reporting and optional V0
projection. All profiles use training seed 1.

Report results as **MANDO-LLM, paper settings** or **MANDO-LLM, release
settings**, followed by contract gradient, dataset, protocol and scoring unit. Neither label
implies a bitwise replay of the authors' training runs or their published
test sets. Keep results from different profiles in separate tables.
