# labeling_v2. Standalone node labeling tool

Modified by **Codex** on 8 October 2026 (EDT). This directory contains the new implementation, validation results, graphs and rollback records. It requires no changes to the original graph construction or training code.

## Two labeling policies

| Policy | Source of annotated lines | Criterion for a positive node |
| --- | --- | --- |
| `author_compat` | Records embedded in the complete CFG+CG graph downloaded from the authors | Intersect the endpoints or single line stored for the corresponding reference node with the recovered vulnerability lines. Check each label against the original. |
| `source_range` | SmartBugs JSON and SolidiFI CSV | Retain only reentrancy records. Use the inclusive CSV interval `[loc, loc+length-1]` and intersect it with original source lines covered by the local narrow node. |

The `source_range` policy retains existing node spans in the narrow graph. It does not reduce every node to one line. An `end_if` node still maps only to its closing line. A CSV interval identifies an injected fragment. Its individual lines have not necessarily been manually verified as exploitable.

The purpose of `author_compat` is to match training labels. It preserves and reports anomalies in the manifest, including 41 out-of-bounds preprocessed lines in `buggy_18` and one positive belonging exclusively to `unchecked_low_level_calls`. These labels do not constitute corrected ground truth.

## Generated graphs

The input is the local `tokenizer_ids_narrow.gpickle`. Both outputs preserve its nodes, edges, original code, tokens and line attributes. They retain the seven local relation types. No edge types were repaired or replaced, and tokenization was not repeated.

| Policy | Full graph, nodes / edges | Line-level graph, nodes / edges | Positive nodes | Binary labels changed relative to the local narrow graph |
| --- | --- | --- | --- | --- |
| author_compat | 18312 / 19267 | 12036 / 11710 | 6570 | 410 |
| source_range | 18312 / 19267 | 12036 / 11710 | 6976 | 2 |

Each `artifacts/labels_v1/<policy>/` directory contains `contractlevel.gpickle`, `linelevel.gpickle`, `graph_labels.json`, `annotations.json`, `label_changes.json` and `manifest.json`. The combined summary is `artifacts/labels_v1/summary.json`.

A separate full graph records the updated label metadata. Contract-level supervision uses only the original `graph_labels.json`. Nodes, edges, tokens and contract labels remain identical, so **the effective contract-level training inputs are unchanged**. This revision alone does not require contract-level retraining. The line-level targets change, and comparison requires retraining.

Under `author_compat`, `node_info_vulnerabilities.lines` uses the authors’ preprocessed coordinates, whereas `node_source_code_lines_original` retains local narrow coordinates. Keep these coordinate systems separate when evaluating inferred line numbers. The tool provides a comparison of training labels with explicit coordinate conventions.

## Environment and execution

Use Ubuntu under WSL.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm
mkdir -p outputs
set -o pipefail
~~~

The graphs already exist. Begin with the author-compatible labels.

~~~bash
bash scripts/train_linelevel.sh \
  scripts/labeling_v2/artifacts/labels_v1/author_compat/linelevel.gpickle \
  inside_token labels_author_compat_v1 \
  --split_by contract --verbose_epochs \
  2>&1 | tee outputs/linelevel_labels_author_compat_v1.log
~~~

Next, run the source-range policy.

~~~bash
bash scripts/train_linelevel.sh \
  scripts/labeling_v2/artifacts/labels_v1/source_range/linelevel.gpickle \
  inside_token labels_source_range_v1 \
  --split_by contract --verbose_epochs \
  2>&1 | tee outputs/linelevel_labels_source_range_v1.log
~~~

Run the commands sequentially to avoid competing for GPU memory. Reusing a tag overwrites its training outputs. Neither tag existed when these instructions were recorded. The original random fold assignment remains in place, so a single difference in scores cannot be attributed solely to labeling. Inspect each fold’s `selection.json`.

The following optional check exercises the contract training interface on the new full graph. The labeling change alone is not expected to affect contract-level results.

~~~bash
bash scripts/train_contractlevel.sh \
  scripts/labeling_v2/artifacts/labels_v1/author_compat/contractlevel.gpickle \
  inside_token labels_author_compat_contract_v1 \
  --label scripts/labeling_v2/artifacts/labels_v1/author_compat/graph_labels.json \
  --verbose_epochs \
  2>&1 | tee outputs/contractlevel_labels_author_compat_contract_v1.log
~~~

Regeneration requires a new directory. Overwriting is disabled by default.

~~~bash
python -B scripts/labeling_v2/build.py --mode both \
  --output scripts/labeling_v2/artifacts/labels_v2
~~~

The `--mode` choices are `both`, `author_compat` and `source_range`. Use `--graph` for the full local graph with existing tokens, `--author-graph` for the complete reference graph and `--contract-labels` for existing contract labels. The `--source-dir`, `--smartbugs` and `--solidifi-dir` arguments support source and annotation verification. Keep all outputs within this directory. The default implementation targets this reentrancy corpus and does not generalize automatically to other categories.

## Validation and limitations

~~~bash
python -B -m unittest discover -s scripts/labeling_v2 -p test_labeling.py -v
~~~

Twelve checks passed. They cover ranges and endpoints, single-line formats, category filtering, source coordinates, pragma differences, rejection of duplicate nodes, changes in node order, inconsistent reference labels, invariance of non-label attributes, graph round trips and rejection of disallowed pickle types.

Construction also verified one-to-one mapping of all nodes, per-node replay of reference labels, graph serialization and reloading, consumption by the actual `get_node_label` function, the contract list, label order and input hashes. Node identity includes the source file, type, normalized code and an AST or join-node anchor. Matching names or counts alone cannot justify label transfer.

Four SmartBugs files differed only in pragma versions at the original locations. The verification records both digests and the changed lines. Such differences are permitted only outside annotated lines. Any other change to code or line numbers raises an error. All 40 SolidiFI files must match byte for byte. The annotator reuses `scripts/line_mapping.py` in read-only mode and records its digest in the manifest.

## Rollback

Resume training with `experiments/ge-sc-data/source_code/reentrancy/linelevel_narrow.gpickle`. The original graph is intact. Avoid reverting the whole repository. The `history/` directory holds pre-edit document snapshots and hashes of existing code. Section 11 of `../../docs/training_changes_2026-10-07.md` gives the full change record.
