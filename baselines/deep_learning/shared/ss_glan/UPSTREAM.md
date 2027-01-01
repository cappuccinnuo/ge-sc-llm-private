# SS-GLAN source and parameter audit

Huang et al., *Line-Level Smart Contract Vulnerability Detection via Semantic-Syntactic
Feature Extraction and Global-Local Attention Network*, IEEE Transactions on Network
and Service Management, vol. 23 (2026). [DOI 10.1109/TNSM.2026.3714059](https://doi.org/10.1109/TNSM.2026.3714059).
See the model section, experimental implementation, and Appendix Table VI.
The paper links to [GLT2020/SS-GLAN at b4377612e6240e309e627329c2b3cbd53c8d0551](https://github.com/GLT2020/SS-GLAN/tree/b4377612e6240e309e627329c2b3cbd53c8d0551).

## Provenance

[upstream](upstream/) contains all 18 project Python and JavaScript source files,
the README, both conda exports and both npm manifests. Twenty-one files match the
Git blobs. The two npm JSON files are the materialized LFS payloads. Their
SHA-256 values and lengths were checked against the original pointers.
[upstream.sha256](upstream.sha256) covers all 23 files. The release tree has no
top-level license file. Original attribution and file contents are preserved.

The inventory excludes editor settings, bytecode, installed dependencies,
third-party packages, original dataset copies, derived features, PCA objects
and historical predictions. The upstream `cc.en.300.bin` Git blob
`bb8a5da927e4ad9a566385dd0b364076d72d9e23` is 52,659,200 bytes.
The binary header and input matrix alone require more than 4.8 GB.
See the [FastText table](#fasttext-table) for the verified replacement.

## Author settings and execution choices

| Element | Checked evidence | Adapter |
| --- | --- | --- |
| Models | [main.py](upstream/main.py), [line](upstream/model/GraphLSTM.py), [contract](upstream/model/GraphLSTMContract.py) | Independent `gat_lstm` and `gat_lstm_contract` fits using `graph_vectortype` and PCA |
| CodeBERT | Paper and [line encoder](upstream/preprocess/LineVectorPreprocess.py) | Frozen `microsoft/codebert-base`, last hidden layer, arithmetic mean including CLS and EOS, 768 features |
| Syntax | [LineTypePreprocess.mjs](upstream/preprocess/LineTypePreprocess.mjs) and [SplitDataset.py](upstream/SplitDataset.py) | Mean of FastText 300-vectors for all covering AST nodes with multiplicity. The paper describes a sum. The executable loader divides by the number of occurrences. |
| PCA | The main results fit PCA on the full dataset (Appendix, "Orig."). The released PCA files were fitted on the rows of all vulnerable and clean contracts of a category. Table VI also reports training-only fitting. | `--pca full` (default) fits 768 to 300 once per category on all its contracts, held-out files included, for both tasks. `--pca train` fits on each training partition. Both count repeated rows and use float64 covariance eigendecomposition. Concatenate semantic and syntactic features as float32. |
| Graph inputs | [SplitDataset.py](upstream/SplitDataset.py), `Split_dataset_graphvectortype_pca` | Mean over each node's retained line vectors, one added self-loop per node, parallel edges retained |
| Hidden width | [parser1.py](upstream/parser1.py) defaults to 640. [print.py](upstream/print.py) and [all 14 result names](https://github.com/GLT2020/SS-GLAN/tree/b4377612e6240e309e627329c2b3cbd53c8d0551/print_result) use 600. The paper specifies the concatenated input width. | Default hidden width 600, optional `--model-dim 640`. Input width always 600. |
| GAT and LSTM | Both released class definitions | Three GAT layers, two heads each, flatten twice then head mean, node mean per file. Six unidirectional LSTM layers with 0.1 dropout. |
| Fusion | `CrossAttentionLayer` | Two heads. LSTM queries attend to one pooled graph key/value per example, with residual dropout 0.1 and LayerNorm. The declared GAT ReLU and dropout are unused in the released forward path. |
| Classifier | `CustomGraphLSTM.forward` in each file | Two logits for each retained row, or one pair after global average pooling. The contract head includes padded positions. |
| Training | Implementation section, both models and [main.py](upstream/main.py) | Adam, learning rate 1e-5, 100 epochs, batch 4, plain shuffle in training. Use the final epoch. Focal loss uses the same scalar 0.6 for both classes and gamma 2, ignores −1 labels and averages the rest. |
| Native predictions | `GraphLSTMModel.test` | Two-class argmax, ties to class 0. Exclude padding. Compute positive precision, recall and F1 from counts across the held-out files, plus accuracy. |

The paper samples 70/30 train/test splits. The release splits positive and
negative contracts separately and reads a pre-fitted category PCA. This comparison
uses the project's fixed outer folds and training seed 1. Like the release, the
default PCA sees unlabelled held-out rows. Use `--pca train` to exclude them.
In Table VI that lowers the average F1 by 0.35 points for lines and 1.42 for
contracts. Localization uses the eligible positive-file population directly.
Contract predictions do not gate the localization task. Saved fold means
measure the common benchmark, so they answer a different question from the
published random-split averages.

## Runtime adaptations

- The reference environment imports the original CFG, CG and merge functions.
  It supplies a verified Slither object and intercepts the intermediate pickle
  write. A single explicit node order defines feature rows and edge endpoints.
  Directed edge order is canonicalized before aggregation.
- The compact solc AST supplies syntax kinds directly. Node ranges use UTF-8 byte
  offsets and verified source IDs. Cleaning occurs with a line map, so parsing
  the compiled benchmark input preserves compiler decisions and source identity.
  See [validation](VALIDATION.md) for measured differences from author type lists.
- [learning.py](learning.py) loads the original classes and learning rate from
  their Python syntax trees, bypassing module-level CLI parsing and the hard-coded
  GPU index. The local PyTorch implementation of the three DGL operations used by
  the model avoids binary coupling to GraphBolt. The optional DGL parity test
  checks the same weights, logits and gradients at both widths.
- [semantic.py](semantic.py) pins the [CodeBERT revision](https://huggingface.co/microsoft/codebert-base/tree/3b0952feddeffad0063f274080e3c23d75e7eb39)
  and six asset hashes. The authors specify a local CodeBERT directory without a
  revision. Each line is encoded independently in evaluation mode. A row longer
  than 510 body tokens is split into consecutive windows of up to 510. Each window
  receives CLS/EOS. Sum their hidden states and divide by the total non-padding
  token count across windows. This extension retains one output for the original
  row and records `long_rows` for every file.

## FastText table

[types.tsv](types.tsv) contains 56 case-sensitive English FastText word vectors
for Solidity AST kinds. It is an extract of the
[English crawl model from Meta/Facebook](https://huggingface.co/facebook/fasttext-en-vectors/tree/a80392390daaee1a91000da45c376d512e1dc555),
distributed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
The extracted table is shared under that same license. It contains the resulting
word/subword means, converted to nine significant decimal digits for float32
round-tripping. Cite [Grave et al., 2018](https://aclanthology.org/L18-1550/).
The table is independent of source text, test labels and folds. Unknown kinds
raise an error. The [checksum inventory](assets.sha256) covers the table
separately from the release.

Optional regeneration uses a machine with enough RAM for the full FastText model.
Run from the root with Python 3.12, NumPy 1.26.4 and fasttext 0.9.3. The exporter
verifies the full 7,237,176,312-byte model's SHA-256 before loading it.

```bash
python -m baselines.deep_learning.shared.ss_glan.export_types /path/to/model.bin /tmp/ss-types.tsv
cmp /tmp/ss-types.tsv baselines/deep_learning/shared/ss_glan/types.tsv
```
