# Paper and implementation evidence

Cui et al., [Smart contract vulnerability detection method based on multi-view fusion](https://doi.org/10.1016/j.asoc.2025.113557),
*Applied Soft Computing* 182 (2025), 113557. See sections 4.1–4.3,
equations (1)–(7), sections 5.1–5.3, Figure 4 and Table 2.

## Original source and benchmark code

The `upstream/` submodule pins [Xiguo-Gu/MV-SCVD](https://github.com/Xiguo-Gu/MV-SCVD/tree/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb)
at `2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb`. The parent repository stores
the Git reference and [SHA-256 manifest](upstream.sha256) for all 20 Python
files and the original `requirements.txt`. A plain clone or ZIP of the parent
does not include the contents of the submodule.

In a Git checkout, run `bash run.sh upstream` from this directory to
initialize the submodule from the authors' repository and verify the source.
It leaves existing checkouts in place. Run `bash run.sh verify-upstream`
to check the revision and file contents offline. If either check fails,
inspect local changes before updating the checkout. The manifest covers
source and dependencies only. It excludes data, generated graphs and figures.

The benchmark runs the independent implementation in this directory.
It never imports the submodule, loads the authors' generated graphs,
installs their requirements or uses their test data. The commands for
training, export and prediction replay work without the submodule.

## Reproduction decisions

| Point | Evidence | Implementation here |
| --- | --- | --- |
| Inputs | Paper section 5.1 describes seven tasks and the original corpus. The public training script also refers to experiment-specific files. | Only the project's frozen A and B2R manifests are valid. The ordering of the original exported features is unavailable. Historical fold membership and the numbers in Table 2 cannot be inferred from this adapter. |
| Graphs | Section 4.1 and the three graph generators | Retain three separate typed views. Parse each verified file once. Local function and node IDs avoid collisions across contracts. A fallback is recognized by the parser rather than a substring of a file name. |
| Model selection | Section 5.3 describes 128-dimensional metapath2vec inputs and 256-dimensional MODDA outputs. The checkout also has experimental alternatives, including an LSTM invocation in [graph_classification.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/graph_classification.py#L605-L650). | Use the metapath2vec branch and the heterogeneous graph classifier. See the initialization qualification below. |
| Paths and pooling | [model_hetero.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/model_hetero.py#L228-L265) and `get_length_2_metapath` in graph_utils.py | Follow the released path mean and sum of node-type means. This differs from taking a single mean over all nodes, as the paper's description of pooling could suggest. A singleton semantic softmax has weight one. |
| Gradient boundary | [model_hetero.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/model_hetero.py#L250-L265) converts pooled values to lists and creates a fresh tensor before the graph classifier. | Both modes compute the same values at identical weights. The detached arm drops the gradient at that boundary. The connected arm keeps graph autograd. |
| Graph optimization | [graph_classification.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/graph_classification.py#L81-L94) uses Adam, cross-entropy and OneCycleLR. The script's short default and section 5.3 differ. | Use the release's schedule for 50 connected epochs as in section 5.3. Stop after the first detached head update for the gradient audit. The downstream stages consume frozen features. |
| Fusion | Paper equations (5)–(7) include all three gated vectors. [TrainAttention.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/TrainAttention.py#L49-L74) computes a call gate but concatenates only the syntax and control-flow features. | Use three trainable gates, restore the call features and change the temporary classifier input from 512 to 768. |
| Test access | [TrainAttention.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/TrainAttention.py#L76-L108) includes optimizer steps on its test loader. [LogisticRegreesion.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/ClassifierFusion/LogisticRegreesion.py#L41-L54) scales the entire feature array before cross-validation. | Split before any fitting. For each outer fold, learn the graph parameters, attention, scaling and LR using that fold's retained training files. |
| Evaluation | Section 5.2 defines vulnerable-class precision, recall, F1 and accuracy. The public final LR routine requests `cv=10` with accuracy and macro P/R/F1, and prints NumPy means and standard deviations. The intermediate attention helper separately prints weighted scores. | Report both positive-class and two-class macro metrics under each protocol. The ten-fold rows use the final LR convention and population standard deviation. Preserve the shared five-fold split as the primary comparison. |

## What can be reproduced

The [upstream README](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/README.md#L47)
sets `--epochs 50 --repeat 20`. The [graph training loop](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/graph_classification.py#L605-L650)
draws a new 70/30 split on each repetition. The graph scripts reuse a
`last_hiddens.json` output path while [the attention script](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/TrainAttention.py#L204-L265)
expects `hiddens.json` and creates its own 80/20 split. Each of the two
datasets inside that script computes its own normalization statistics,
so held-out examples influence one another. The final LR then performs
another split for ten-fold scoring. The published scripts leave the
construction of the intermediate training population unresolved.

Here, one outer fold controls all three graph views, normalization and
both downstream fits. There is one initialization per arm and fold.
The graph schedule has 50 epochs and the gates train for 20 epochs.
There is no additional repetition factor of 20. The optional ten-fold
run follows the final LR scoring convention with the same isolation.
These choices implement a controlled comparison on this project's data.
They cannot establish which intermediate files were used for the paper.

Section 4.1 describes eight control-flow node types. The [released CFG
generator](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/process_graphs/control_flow_graph_generator.py#L242-L304)
keeps the Slither types and inserts a `FUNCTION_NAME` root. We follow
that generator. For calls, the [upstream node key](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/process_graphs/call_graph_generator.py#L46-L64)
uses the contract and function signature within each file. When a call to
a base implementation shares that key with an override, we prefer the
declaration's source offset for ordering and otherwise take the earliest
reference. This preserves the node key and makes numbering independent of
Slither's set iteration. Source offsets never enter the feature vectors.

## Initial features

The [released metapath2vec branch](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/model_hetero.py#L157-L171)
constructs one PyG MetaPath2Vec module per path and immediately reads
the embedding table for the start type. That branch contains no sampled
walk loss, skip-gram optimization or loading of fitted embeddings.
The paper does not provide a distinct training schedule for these embeddings.

This implementation matches the distribution of that **initial** readout.
For a start type with k paths, the average of k independent standard
normal vectors is drawn directly with coordinate standard deviation
`1 / sqrt(k)`. Inputs with no applicable path contribute zero.

[The upstream ID assignment](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/graph_utils.py#L10-L20)
numbers nodes consecutively within each type across the combined graph.
Nodes belonging to different files occupy different embedding rows, even
when two files have the same typed structure. The release uses one global
index per type. We reproduce independent draws with a local generator for
each file and view. Its seed comes from a digest of the view seed and the
file's stable benchmark ID. No targets, topology, or sample order enter
the seed. The ID is never a model input. Packing order and batch boundaries
do not affect the draws. Exact bitwise PyG replay is outside this design.

Earlier revisions keyed the generator by topology. That tied the initial
features of structural copies. Use fresh runs with `per_file_v2` to avoid
mixing them with the current results. No skip-gram training is performed.
Only the connected arm learns graph attention weights from the view loss.

## Source pins

The second column contains Git blob IDs at the inspected revision.

| File | Git blob |
| --- | --- |
| [README.md](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/README.md) | `40e392d41cce8b6c131385b0fe8c34b4b4b8249b` |
| [process_graphs/ast_graph_generator.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/process_graphs/ast_graph_generator.py) | `402d2b47dcfcaf4110b9e328d89d69cf70b4df00` |
| [process_graphs/control_flow_graph_generator.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/process_graphs/control_flow_graph_generator.py) | `020fb25b851cfcc5cdc82c6b1be8a34cd860075f` |
| [process_graphs/call_graph_generator.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/process_graphs/call_graph_generator.py) | `c8c4d8b189f245b8ff0552bdec3f73d79a5cbc2a` |
| [graph_utils.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/graph_utils.py) | `e10492fdfef1ced118f3c9decf819ab2f3d795e8` |
| [model_hetero.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/model_hetero.py) | `1b191cafb054df2c12a1be90f14a2e85bb21f815` |
| [graph_classification.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/graph_classification.py) | `c8b1593856be9f39fb5fd3d670daf1c8651bbf96` |
| [TrainAttention.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/TrainAttention.py) | `f7323bbf57f5ad459d9c7d831e8b0591ab5e509f` |
| [ClassifierFusion/LogisticRegreesion.py](https://github.com/Xiguo-Gu/MV-SCVD/blob/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb/ClassifierFusion/LogisticRegreesion.py) | `1f8775fdfe0fcfe1c8f95a33f984104493825d38` |
