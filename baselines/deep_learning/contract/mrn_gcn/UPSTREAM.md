# MRN-GCN reproduction record

Haiyang Liu, Yuqi Fan, Lin Feng and Zhenchun Wei, [Vulnerable smart contract function locating based on Multi-Relational Nested Graph Convolutional Network](https://doi.org/10.1016/j.jss.2023.111775), *Journal of Systems and Software* 204 (2023), 111775.
The published article has 14 pages. Sections 4 and 5, Figures 7–13 and Tables 1–3 are the references for this implementation. The [preprint](https://arxiv.org/pdf/2306.04479) uses different pagination.

The authors link to [coder644/MRN-GCN](https://github.com/coder644/MRN-GCN/tree/bd58475575858d8e238ac8c3ed3e1db5b5f7b256).
[upstream.sha256](upstream.sha256) records the 16 files checked at that commit.
Training uses an independent PyTorch implementation. A reference checkout is optional.
To check an existing reference tree from the repository root, set `AUTHOR_TREE` to its absolute path.

```bash
pins="$PWD/baselines/deep_learning/contract/mrn_gcn/upstream.sha256"
(
  cd "$AUTHOR_TREE" &&
  test "$(git rev-parse HEAD)" = bd58475575858d8e238ac8c3ed3e1db5b5f7b256 &&
  sha256sum --check --strict "$pins"
)
```

## What the benchmark measures

The article locates vulnerable **functions** in three SmartBugs collections (AR, RE, TM). Its reported mean uses 30 runs and an 80/10/10 train/validation/test split. The released [dataset loader](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/DGLData/NestDataset.py#L63-L126) instead slices ordered file rows into two parts at the specified ratio, 0.8 in the three entry points. The corresponding function rows are contiguous.

Our comparison is **MRN-GCN (Adapted)**. All seven categories use independent binary fits on the registered A and B2R contract files. Each model receives the labels of four training folds. The fifth fold supplies the file decisions for the shared scorer. We train a fresh model five times per dataset/category and use training seed 1. The public assignment uses split seed 42. No native function-level performance claim follows from these runs.

For each file the classifier produces two logits per function. Subtract the clean logit from the vulnerable logit, take the maximum over all functions in all definitions, and use the two file logits `[0, max_margin]`. This yields the maximum of the individual positive probabilities. It implements the rule that one positive function makes the file positive. Only a file-level cross-entropy term is optimized. A positive file does not imply positive labels for all its functions. Max pooling sends each file's supervision through its highest-scoring function and can favor files with many functions. No annotated line positions are used.

## Hyperparameters

Table 3 on page 9 of the journal version takes precedence. The three released entry points differ from one another. The values below come from executed statements in the scripts and the corresponding `nestEGCNs` classes.

| Setting | Table 3 and this run | [AR script](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/train/ari/train_nest_gcn.py) | [RE script](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/train/reen/train_nest_gcn.py) | [TM script](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/train/time/train_nest_gcn.py) |
| --- | ---: | ---: | ---: | ---: |
| Epochs | 100 | 100 | 100 | 500 |
| Training batch size | 32 | 32 | 32 | 32 |
| Learning rate | 0.002 | 0.0002 | 0.005 | 0.0001 |
| Optimizer | SGD | SGD | SGD | SGD |
| Momentum | 0.0005 | 0.0005 | 0.0005 | 0.0005 |
| Loss | Cross entropy | Cross entropy | Cross entropy | Cross entropy |
| Edge convolution layers | 16 | 8 | 16 | 16 |
| Dropout | 0.2 | 0.2 | 0.2 | 0.2 |
| Self-attention heads | 4 | 4 | 4 | 4 |

We keep the last, possibly short, batch. A single seeded permutation of training files ordered by source hash fixes batch membership across epochs. No early stopping, resampling, class weights, threshold selection or held-out validation are used. The published 30 repetitions are replaced by the required shared five folds.

## Graph construction

* The article uses python-solidity-parser. The authors' [preparation script](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/DGLData/data_prepare/process_nest.py#L736-L812) expects external function AST folders, labels and call matrices. The registered corpora provide Solidity source. [graphs.py](graphs.py) uses a SHA-verified solc release per file and requests the compact AST of the single pinned source unit. This preserves the B2R compiled projection and allows explicit declaration references.
* [structure.py](structure.py) follows the five edge families in Table 1. There is one directed MRFG per implemented callable. Statement order, types, operands, flow from assignments and references, and value-bearing calls get distinct relations. As in the paper, a fallback relation points back to the entry. Positional encodings apply only to sequential edges. Identifiers and literal values are normalized, including names that might expose synthetic injections. Structural source artifacts can remain.
* We include modifiers, free functions, constructors, receive and fallback bodies. A file consisting only of declarations uses the signatures. Direct invocations and modifier references resolve to declarations within the file. The outer graph uses caller-to-callee edges and one self-loop per function. Inner self-loops preserve local features and keep one-parent nodes from having a single trivial choice of neighbor. Dynamic targets, unresolved external calls, implicit dispatch and legacy text-only assembly are not expanded. Modern Yul syntax is processed structurally.
* The [alternate preparation script](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/DGLData/data_prepare/process_nest_copy.py#L774-L865) skips files without a positive function and replicates positive functions before loading. These operations require function labels and can change the observed graph. Both are excluded here. That script alone cannot establish how every published result was generated.

## Network reconstruction

The release [pins DGL 0.8.2 and PyTorch 1.11](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/requirements.txt). The [RE model](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/train/reen/model/nestEGCN.py#L151-L279) constructs an ordinary Python list of EGAT modules, calls a constructor incompatible with the [stock DGL 0.8.2 signature](https://github.com/dmlc/dgl/blob/0.8.2/python/dgl/nn/pytorch/conv/egatconv.py#L65-L71), feeds the attention module a singleton sequence, and executes one outer GAT layer. Modules held only in that list are absent from `model.parameters()`. The public code leaves some choices underdetermined.

[model.py](model.py) implements the following interpretation of the paper. These choices matter when comparing this adapter with other implementations.

1. Eq. 1 adds sine/cosine position features to trainable sequential relation embeddings. Training-only vocabularies reserve ID 0 for unseen tokens. The RE release supplies the hidden width 64 and SortPooling K of 16.
2. Eqs. 2–4 use registered layers, sparse directed messages, a shared 64-to-8 projection and eight edge channels. A learned scalar LeakyReLU score of concatenated endpoints updates the previous log coefficients. Normalize per destination and channel for numerical stability, concatenate the eight 8-wide outputs, then apply ReLU. The paper leaves the channel count and exact normalization open. This implementation uses eight-dimensional relation priors in place of the release's 64-wide edge embedding.
3. Eq. 5 attends over the 16 layer outputs of each node independently with four heads. Full attention and a feed-forward projection produce 64 features. SortPooling sorts feature channels per node, keeps the 16 highest-ranked nodes of each function and pads short graphs with zeros.
4. Eq. 6 uses two incoming-neighbor mean graph convolutions including self-loops. The classifier has two hidden layers of width 64 with dropout, followed by two logits. The two-class softmax equals a sigmoid of the logit difference. The benchmark then applies the file readout above.

## Evaluation hygiene

The original [RE testing loop](https://github.com/coder644/MRN-GCN/blob/bd58475575858d8e238ac8c3ed3e1db5b5f7b256/train/reen/train_nest_gcn.py#L103-L157) computes test loss under `torch.no_grad()`. There is no test optimizer step in any of the three inspected entry points. The loops run during training without switching the module to evaluation mode, which can leave dropout active. This implementation calls `eval()` and inference mode after the fixed final epoch. The training worker never receives the test targets. See [validation](VALIDATION.md) for the label-flip test and limits of the public file split.
