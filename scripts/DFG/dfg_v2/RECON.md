# DFG v2 Prompt 0. Initial review and baseline verification

**Conclusion. Prompt 0 data passed verification after the user approved reuse of the existing `SupportedSourceView`.** Under the original `SourceView`, the state declaration anchor rate for contract-level access control was 804/922 (87.20%). Work paused because this fell below the 90% threshold. The user explicitly replied, “I agree to reuse the existing SupportedSourceView (recommended).” Under the approved approach, the rate was 872/922 (94.58%). Both measurements and the original failure evidence are retained. No state nodes were added and no compiler versions were inferred by guesswork.

Working tree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, branch `dfg-v2`, audit base commit `29a9b4efdedb2f897dc78c6b332a526ab9994fee`. This branch already existed at the outset. A GitHub DNS resolution failure prevented `git fetch origin dfg-v2` from confirming the latest remote state. Local HEAD matched the cached origin/dfg-v2 and included the documented ddg-v1.1-correctness baseline. Nothing was pushed.

The evidence directory **B** is `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/recon`. See `recon.json` alongside the code for a machine-readable summary and `B/graphs/<task>.json` for per-file audits. R denotes reentrancy and AC denotes access control.

## 1. Input graphs, source code and schema

The entry point is `integration/rebuild.py::DEFAULT_MANIFEST`. The referenced manifest and every input SHA digest were verified. **Inputs for this batch combine author-released graph structures and node labels with locally frozen tokenizer features.** Node-level tasks use the subset of HCGs (CFG+CG) for vulnerable files. These differ from the separate CFG-only graphs released by the authors.

| Task | Files | Nodes | Edges | Node types | Edge types | Original canonical types |
| --- | --- | --- | --- | --- | --- | --- |
| reentrancy_author_contract | 142 | 18312 | 19267 | 16 | 8 | 89 |
| access_control_author_contract | 114 | 13432 | 15538 | 16 | 8 | 86 |
| reentrancy_author_node | 71 | 12036 | 11710 | 16 | 8 | 77 |
| access_control_author_node | 57 | 7710 | 8840 | 16 | 8 | 81 |

Contract-level counts of files, nodes and edges agree with Table 1 of the paper as recorded in `audit_author_graphs.py::PAPER`. R=142/18312/19267 and AC=114/13432/15538. Node-level tasks use the corresponding subsets of 71 and 57 vulnerable files. These subset counts cannot be compared directly with the full corpora in Table 1 and do not establish complete reproduction of the label semantics in the paper.

All four tasks have complete source code. The mapping from each source_file to a unique path and the source SHA digests were verified. All node IDs are integers. The original node attribute keys are `code`, `label`, `method`, `node_info_vulnerabilities`, `node_source_code_lines`, `node_type`, `source_file`, `token`, `type_label`. Original canonical counts refer to (source type, edge type, target type) triples in NetworkX before reflection, distinct from the model schema after reflection.

### reentrancy_author_contract

- Graph: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/E0/contract.gpickle`
- SHA256: `7b99f680024296f557ce9d0a16ab027f7174c26c1c9d7c621390b72b1ec92452`
- Source manifest: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build/reentrancy_author_contract/sources.json`

Node type counts: `{"contract_declaration": 412, "new_variable": 3472, "function_definition": 3651, "expression_statement": 6501, "constructor_definition": 165, "modifier_definition": 165, "return": 1245, "library_declaration": 86, "if": 1232, "end_if": 1197, "interface_declaration": 45, "struct_declaration": 70, "for": 28, "end_loop": 35, "while": 7, "continue_statement": 1}`.

Edge type counts: `{"next_line": 10161, "recursive_method_call": 3981, "internal_call": 973, "first_next_line": 157, "pos_next": 578, "neg_next": 1260, "end_if": 568, "external_call": 1589}`.

Complete edge counts for each canonical type are in `recon.json → graphs.tasks[].canonical_counts`.

### access_control_author_contract

- Graph: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/E0/contract.gpickle`
- SHA256: `d66b920801c02dc53832337de719135f8c10d158b24ba403d788c1646b8f034f`
- Source manifest: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build/access_control_author_contract/sources.json`

Node type counts: `{"library_declaration": 76, "function_definition": 3398, "if": 365, "end_if": 325, "return": 1151, "new_variable": 1462, "expression_statement": 5813, "contract_declaration": 358, "constructor_definition": 167, "modifier_definition": 158, "interface_declaration": 40, "struct_declaration": 42, "for": 29, "end_loop": 38, "while": 9, "continue_statement": 1}`.

Edge type counts: `{"next_line": 8107, "recursive_method_call": 3723, "pos_next": 389, "neg_next": 396, "end_if": 399, "first_next_line": 156, "internal_call": 1036, "external_call": 1332}`.

Complete edge counts for each canonical type are in `recon.json → graphs.tasks[].canonical_counts`.

### reentrancy_author_node

- Graph: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/E0/node.gpickle`
- SHA256: `91c3bd89af18af073162648b95747319b644dd2555cfcff394d251f626bbf77c`
- Source manifest: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build/reentrancy_author_node/sources.json`

Node type counts: `{"contract_declaration": 165, "new_variable": 2631, "function_definition": 2124, "expression_statement": 4312, "library_declaration": 29, "if": 1055, "end_if": 1025, "return": 433, "constructor_definition": 67, "modifier_definition": 56, "interface_declaration": 20, "struct_declaration": 50, "for": 27, "end_loop": 34, "while": 7, "continue_statement": 1}`.

Edge type counts: `{"next_line": 6355, "recursive_method_call": 2247, "internal_call": 464, "pos_next": 408, "neg_next": 1083, "end_if": 379, "first_next_line": 67, "external_call": 707}`.

Complete edge counts for each canonical type are in `recon.json → graphs.tasks[].canonical_counts`.

### access_control_author_node

- Graph: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/E0/node.gpickle`
- SHA256: `c3bdfa00bd112581fd4900ac59ab192ad32a9a26df94dc87209e1ba900208488`
- Source manifest: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build/access_control_author_node/sources.json`

Node type counts: `{"library_declaration": 28, "function_definition": 2048, "if": 209, "end_if": 180, "return": 433, "new_variable": 702, "expression_statement": 3731, "contract_declaration": 129, "constructor_definition": 73, "modifier_definition": 61, "interface_declaration": 20, "struct_declaration": 25, "for": 26, "end_loop": 35, "while": 9, "continue_statement": 1}`.

Edge type counts: `{"next_line": 4614, "recursive_method_call": 2182, "pos_next": 232, "neg_next": 239, "end_if": 221, "first_next_line": 73, "internal_call": 591, "external_call": 688}`.

Complete edge counts for each canonical type are in `recon.json → graphs.tasks[].canonical_counts`.

## 2. State declaration anchors and source version policy

| Task | Total declarations | Original SourceView | Approved SupportedSourceView | Verified files | ordinary_nodes_checked |
| --- | --- | --- | --- | --- | --- |
| reentrancy_author_contract | 2369 | 2236 (94.39%) | 2360 (99.62%) | 140/142 | 16992 |
| access_control_author_contract | 922 | 804 (87.20%) | 872 (94.58%) | 108/114 | 12476 |
| reentrancy_author_node | 1788 | 1682 (94.07%) | 1788 (100.00%) | 71/71 | 10977 |
| access_control_author_node | 403 | 376 (93.30%) | 403 (100.00%) | 57/57 | 7495 |

The anchor chain is byte identity in the original source AST → view.mapping → compat_ids → Projector.by_ast. Every verified declaration maps to a `new_variable` node. Unverified items remain in the denominator. None of the four tasks had parsing failures. No verified file contained a state declaration confirmed to lack a corresponding node. In the contract tasks, the remaining R=9 and AC=50 declarations had unresolved versions or views. This does not establish missing declaration nodes in the original graphs.

Reasons and counts for both the original and approved views are in `recon.json`. File-level fallbacks for the approved view follow.

| Task | File | Reason | Declarations | Example original line |
| --- | --- | --- | --- | --- |
| reentrancy_author_contract | 0x488690160a80702e6b8e47c7d62ec2779eb5f240.sol | F: no version evidence for lexical scope | 2 | 2 |
| reentrancy_author_contract | 0xa9f5ccdd11178ac90746ad76153bb9d0915edd9f.sol | F: interval crosses lexical scope boundary | 7 | 22 |
| access_control_author_contract | 0x0a43edfe106d295e7c1e591a4b04b5598af9474c.sol | F: no version evidence for lexical scope | 6 | 120 |
| access_control_author_contract | 0x0c7b8eedd028f3730e7b0f3dc032e916302f09b4.sol | F: no version evidence for lexical scope | 6 | 7 |
| access_control_author_contract | 0x0da2c2f5bb8cef300e894f47532af79811f0e18a.sol | F: interval crosses lexical scope boundary | 7 | 22 |
| access_control_author_contract | 0x0e24191da2f58dcf792d0bf5e2b14e2b6a205e36.sol | F: no version evidence for lexical scope | 7 | 102 |
| access_control_author_contract | 0x0f1ed66c251bcb52ecf7e67ac64bb72482048adb.sol | F: no version evidence for lexical scope | 8 | 28 |
| access_control_author_contract | 0x1b5d56bfe749e492ae226cf9aa23c1426f828b7b.sol | F: no version evidence for lexical scope | 16 | 6 |

The full declarations, byte ranges and original line numbers are in `recon.json → unverified_anchor_examples` and the per-file JSON files. Recovery for multiple pragmas reuses Stage K version intervals and existing metadata bound to source SHA digests. A pragma range does not identify an exact solc version. Unconfirmed cases retain the fallback. Approval covers only the subsequent v2 view policy. The previous scalar control still uses the original, unmodified pipeline.

## 3. Statement node coverage and legacy ASTs

Under the approved view, each cell lists **exact match / no separate exact node / unconfirmed view**. Classification comes directly from the AST of the current grammar. Modifier and constructor rows are contextual subsets of the preceding statements and must not be double-counted.

| AST/context | R contract | AC contract | R node | AC node |
| --- | --- | --- | --- | --- |
| constructor_definition:emit_statement | 0/32/1 | 0/36/1 | 0/13/0 | 0/13/0 |
| constructor_definition:expression_statement | 351/2/6 | 407/2/7 | 178/2/0 | 182/2/0 |
| constructor_definition:for_statement | 2/0/0 | 2/0/0 | 2/0/0 | 2/0/0 |
| constructor_definition:if_statement | 5/0/0 | 5/0/0 | 5/0/0 | 5/0/0 |
| constructor_definition:revert_statement | 0/1/0 | 0/1/0 | 0/1/0 | 0/1/0 |
| constructor_definition:variable_declaration_statement | 1/2/0 | 5/2/0 | 1/2/0 | 1/2/0 |
| do_while_statement | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 |
| emit_statement | 0/602/6 | 0/579/12 | 0/244/0 | 0/230/0 |
| expression_statement | 6414/30/37 | 5566/31/197 | 4269/29/0 | 3687/28/0 |
| for_statement | 28/0/0 | 29/0/0 | 27/0/0 | 26/0/0 |
| for_update | 26/2/0 | 29/0/0 | 25/2/0 | 26/0/0 |
| if_statement | 1232/0/0 | 313/0/52 | 1055/0/0 | 209/0/0 |
| modifier_definition:expression_statement | 335/0/2 | 300/0/20 | 116/0/0 | 124/0/0 |
| modifier_definition:if_statement | 3/0/0 | 4/0/8 | 1/0/0 | 4/0/0 |
| modifier_definition:revert_statement | 0/1/0 | 0/0/0 | 0/0/0 | 0/0/0 |
| modifier_definition:variable_declaration_statement | 6/0/0 | 4/0/0 | 3/0/0 | 3/0/0 |
| return_statement | 1235/0/10 | 1058/0/93 | 433/0/0 | 433/0/0 |
| revert_statement | 0/694/0 | 0/24/0 | 0/683/0 | 0/14/0 |
| throw_statement | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 |
| variable_declaration_statement | 1099/26/4 | 519/27/21 | 843/25/0 | 299/24/0 |
| while_statement | 7/0/0 | 9/0/0 | 7/0/0 | 9/0/0 |

Neither `emit_statement` nor `revert_statement` has a separate HCG anchor in the verified files. The AST type inventory contained no `do_while_statement` or `throw_statement` instances. The source text could still contain other syntactic representations. Constructor context counts only `constructor_definition` in the grammar. Legacy functions named after their contracts were not automatically classified as constructors. The separate for-update entry records whether the update AST itself has a distinct exact node. No mapping was inferred from the nearest line. A missing standalone statement node does not imply that all subordinate facts are unmappable. Future counts should measure exact projection per fact.

Legacy example verified by parsing only, without Solidity compilation.

```text
variable_declaration_statement: var acc = Acc[msg.sender];
  [no field] variable_declaration
    type: type_name -> primitive_type -> var
    name: identifier acc
  [no field] =
  value: array_access
    base: identifier Acc
    index: member_expression
      object: identifier msg
      property: identifier sender
```

The full AST, including punctuation, child nodes and fields, is in `B/graphs/legacy_var_ast.json`.

## 4. Tokenizer feature verification

tokenizer: `Salesforce/codet5p-770m`, revision `3f7cc6e80aee6612f41253b5ee28f09f86faa35f`, loaded from the offline cache with `RobertaTokenizerFast`. The input is verbatim node `code` text, preserving DOT quotation marks and escapes without further normalization. After encoding with `add_special_tokens=True`, the existing `encode_ids` retains the first 512 IDs, pads on the right with ID 0 and converts to `float32[512]`. pad/bos/eos/unk=0/1/2/3. No encoder weights were loaded.

| Task | Sampled nodes | Exact elementwise matches | Truncated samples |
| --- | --- | --- | --- |
| reentrancy_author_contract | 200 | 200 | 3 |
| access_control_author_contract | 200 | 200 | 2 |
| reentrancy_author_node | 200 | 200 | 1 |
| access_control_author_node | 200 | 200 | 2 |

Independent samples of 200 nodes per task with seed=0 yielded 800/800 exact matches. Feature shapes and dtypes were also enumerated across the full graphs. This does not establish re-encoding of every vector in the full graphs. The samples and vectors were sealed in `B/token/`. The original fused author graphs contained no tokens. These fixed features were added locally and should not be described as semantic vectors released by the authors. One warning for an 839-token sequence occurred before manual truncation. The final 512 dimensions matched. Setting tokenizer truncation=True cannot be assumed to yield the same EOS behavior for long sequences.

## 5. Training protocol and frozen splits

This section records existing numerical settings. No training was performed. Historical paper_kfold results remain cross-validation scores rather than independent test results. The v2 documentation proposes nested validation. Frozen outer and inner lists already exist, so no new splits are required.

| Task | Adam initial LR | OneCycle max LR | div_factor | weight_decay | Folds | fold0 train/inner val/outer test |
| --- | --- | --- | --- | --- | --- | --- |
| reentrancy_author_contract | 0.0005 | 0.01 | 20 | 5e-06 | 5 | 90/23/29 |
| access_control_author_contract | 0.0005 | 0.01 | 20 | 5e-06 | 5 | 72/19/23 |
| reentrancy_author_node | 0.0002 | 0.005 | 25 | 0.0 | 10 | 50/13/8 |
| access_control_author_node | 0.0002 | 0.005 | 25 | 0.0 | 10 | 40/11/6 |

Shared settings use the Adam defaults betas=(0.9,0.999), eps=1e-8 and amsgrad=False. The cosine OneCycle scheduler uses 50 steps, final_div_factor=1, cycle_momentum=True, base/max momentum=0.85/0.95, beta1=0.95 after scheduler creation and phase end steps 14/49. Each epoch consists of one optimizer step with full training supervision, one scheduler step and an evaluation forward pass for validation. The maximum is 50 epochs, with patience=7 and delta=0.001. The best checkpoint strictly minimizes validation loss. Saving it does not require a reduction of at least 0.001. Delta affects the stopping counter. Best and last checkpoints remain separate. Cross-entropy loss uses no class weights. HGT hidden=128, layers=2, heads=8, dropout=0.2.

JSON split keys are `train_files/val_files` for paper folds and `inner_train_files/inner_val_files/outer_test_files` for retained nested folds. Original nested files exist for all four tasks. In-memory reconstruction with the existing make_fold_document matched 4/4 frozen files without rewriting them. graph_labels.json lists contract_name/targets records. Node supervision labels are stored as node attributes in frozen graphs.

- `reentrancy_author_contract`:
  - paper: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/paper_kfold/20261012_v1/reentrancy_author/splits/contract_folds.json`
  - nested: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/splits/contract_folds.json`
  - Contract labels: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/graph_labels.json`

- `access_control_author_contract`:
  - paper: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/paper_kfold/20261012_v1/access_control_author/splits/contract_folds.json`
  - nested: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/splits/contract_folds.json`
  - Contract labels: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/graph_labels.json`

- `reentrancy_author_node`:
  - paper: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/paper_kfold/20261012_v1/reentrancy_author/splits/node_folds.json`
  - nested: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/splits/node_folds.json`
  - Contract labels: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/graph_labels.json`

- `access_control_author_node`:
  - paper: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/paper_kfold/20261012_v1/access_control_author/splits/node_folds.json`
  - nested: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/splits/node_folds.json`
  - Contract labels: `/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/graph_labels.json`

Seeds are split=1, inner=seed×1009+fold+1, constructor=10000+fold (add 1000 for contract tasks), pair=constructor+77 and fit=constructor+1000000. See `B/protocol/protocol_resources.json` for all paths, SHA digests, per-fold list sizes and actual configurations. Configurations in 90 historical fit records matched the task manifests.

## 6. Coverage baseline for the unmodified original scalar layer

The actual call to `integration.pipeline.build_graph(profile="scalar")` wrote results only to a new directory. The original scalar control retained its original view. Total functions count FUNCTION_TYPES with bodies in the original AST. Functions subject to file-level fallback remain in the denominator to prevent bias toward successfully analyzed files.

| Task | Total functions | Eligible for legacy file analysis | Supported functions | Supported/total | Excluded by file criteria | Added DATA_DEF_USE edges |
| --- | --- | --- | --- | --- | --- | --- |
| reentrancy_author_contract | 3404 | 3166 | 2035 | 59.78% | 238 | 3561 |
| access_control_author_contract | 3148 | 2745 | 2128 | 67.60% | 403 | 4032 |
| reentrancy_author_node | 2045 | 1917 | 1210 | 59.17% | 128 | 1894 |
| access_control_author_node | 1958 | 1832 | 1550 | 79.16% | 126 | 2836 |

### reentrancy_author_contract top 10 fallbacks

| Function fallback reason (verbatim) | Count |
| --- | --- |
| Modifier execution is outside phase-one scope | 441 |
| inheritance_binding_not_supported | 374 |
| Unsupported non-scalar or inferred type: string | 103 |
| Unsupported non-scalar or inferred type: bytes | 49 |
| builtin_not_guaranteed_over_pragma_interval | 49 |
| Unsupported non-scalar or inferred type: Role | 26 |
| Unsupported non-scalar or inferred type: var | 15 |
| Unsupported non-scalar or inferred type: address[] | 11 |
| Unsupported non-scalar or inferred type: ERC20Basic | 5 |
| Unsupported non-scalar or inferred type: ERC20 | 5 |

File-level fallbacks: `{"Multiple Solidity pragmas require version intersection verification": 4, "Missing supported pragma; supply recorded scope mode": 1, "Pragma crosses scope-semantics boundary": 1}`.

### access_control_author_contract top 10 fallbacks

| Function fallback reason (verbatim) | Count |
| --- | --- |
| Modifier execution is outside phase-one scope | 370 |
| Unsupported non-scalar or inferred type: string | 88 |
| Unsupported non-scalar or inferred type: bytes | 49 |
| inheritance_binding_not_supported | 23 |
| Unsupported non-scalar or inferred type: Role | 16 |
| Unsupported non-scalar or inferred type: address[] | 11 |
| Unsupported non-scalar or inferred type: ERC20Basic | 7 |
| Unsupported non-scalar or inferred type: ERC20Interface | 5 |
| Unsupported non-scalar or inferred type: ERC20 | 5 |
| Nested delete expression | 4 |

File-level fallbacks: `{"Multiple Solidity pragmas require version intersection verification": 6, "Missing supported pragma; supply recorded scope mode": 5, "Pragma crosses scope-semantics boundary": 1}`.

### reentrancy_author_node top 10 fallbacks

| Function fallback reason (verbatim) | Count |
| --- | --- |
| inheritance_binding_not_supported | 363 |
| Modifier execution is outside phase-one scope | 127 |
| Unsupported non-scalar or inferred type: string | 68 |
| builtin_not_guaranteed_over_pragma_interval | 49 |
| Unsupported non-scalar or inferred type: bytes | 40 |
| Unsupported non-scalar or inferred type: var | 14 |
| Unsupported non-scalar or inferred type: address[] | 9 |
| Unsupported non-scalar or inferred type: Token | 4 |
| Unsupported non-scalar or inferred type: Proposal | 4 |
| Nested delete expression | 3 |

File-level fallbacks: `{"Multiple Solidity pragmas require version intersection verification": 2}`.

### access_control_author_node top 10 fallbacks

| Function fallback reason (verbatim) | Count |
| --- | --- |
| Modifier execution is outside phase-one scope | 145 |
| Unsupported non-scalar or inferred type: string | 44 |
| Unsupported non-scalar or inferred type: bytes | 39 |
| Unsupported non-scalar or inferred type: address[] | 11 |
| inheritance_binding_not_supported | 10 |
| Unsupported non-scalar or inferred type: Token | 4 |
| Unsupported non-scalar or inferred type: Proposal | 4 |
| Nested delete expression | 3 |
| Unsupported non-scalar or inferred type: Role | 3 |
| Unsupported non-scalar or inferred type: var | 3 |

File-level fallbacks: `{"Multiple Solidity pragmas require version intersection verification": 2}`.

The `audit.json` in each new bundle verifies invariants for original nodes, attributes and base edges. Graph, input and audit SHA digests appear in `B/scalar/<task>/manifest.json`, and the new `hcg.gpickle` is written separately. All four graphs retain every original node and edge. Function support guarantees neither a projectable node for every fact nor predictive quality.

## 7. Historical runtime and GPU memory

Counts cover 60 actual fits in overall_cv_v1 and 30 new fits in guard_extension_v1. Referenced historical results are counted only once.

| Batch/variant | Task | Fits | Median time (s) | Peak allocated (MiB) | Peak reserved (MiB) | Minimum device-wide free memory (MiB) |
| --- | --- | --- | --- | --- | --- | --- |
| overall_cv_v1/HCG | access_control_author_contract | 5 | 128.83 | 1545.84 | 1658.00 | 316 |
| overall_cv_v1/HCG_DDG | access_control_author_contract | 5 | 140.51 | 2020.64 | 2116.00 | 19 |
| overall_cv_v1/HCG | access_control_author_node | 10 | 105.76 | 920.45 | 1004.00 | 1135 |
| overall_cv_v1/HCG_DDG | access_control_author_node | 10 | 98.10 | 1162.33 | 1262.00 | 886 |
| overall_cv_v1/HCG | reentrancy_author_contract | 5 | 184.68 | 2103.30 | 2270.00 | 40 |
| overall_cv_v1/HCG_DDG | reentrancy_author_contract | 5 | 204.89 | 2709.92 | 2878.00 | 40 |
| overall_cv_v1/HCG | reentrancy_author_node | 10 | 186.22 | 1351.31 | 1458.00 | 572 |
| overall_cv_v1/HCG_DDG | reentrancy_author_node | 10 | 189.72 | 1761.38 | 1906.00 | 119 |
| guard_extension_v1/HCG_DDG_GUARD | access_control_author_contract | 5 | 133.74 | 2159.13 | 2252.00 | 31 |
| guard_extension_v1/HCG_DDG_GUARD | access_control_author_node | 10 | 117.42 | 1250.32 | 1364.00 | 550 |
| guard_extension_v1/HCG_DDG_GUARD | reentrancy_author_contract | 5 | 179.75 | 2894.40 | 3068.00 | 29 |
| guard_extension_v1/HCG_DDG_GUARD | reentrancy_author_node | 10 | 209.44 | 1883.61 | 2048.00 | 63 |

The 30 new guard fits took 82.66 minutes in total, averaging 165.32 seconds. The 60 overall fits took 157.77 minutes. These historical measurements reflect differences in early stopping and device state across folds. They do not guarantee v2/G3 memory requirements. The prior estimate of about 7 hours for 150 fits is provisional and should be revised using Prompt 7 measurements. See `B/protocol/fit_records.json` and `resource_summary.csv`.

## Future extensions to the other five categories (paths only)

- `arithmetic`:
  - author_hcg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/graph_detection/arithmetic_tree_sitter_cfg_cg_compressed_graphs.gpickle`
  - author_cfg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/node_detection/arithmetic_tree_sitter_cfg_compressed_graphs.gpickle`
  - sources: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/experiments/ge-sc-data/source_code/arithmetic/source_files`

- `denial_of_service`:
  - author_hcg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/graph_detection/denial_of_service_tree_sitter_cfg_cg_compressed_graphs.gpickle`
  - author_cfg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/node_detection/denial_of_service_tree_sitter_cfg_compressed_graphs.gpickle`
  - sources: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/experiments/ge-sc-data/source_code/denial_of_service/source_files`

- `front_running`:
  - author_hcg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/graph_detection/front_running_tree_sitter_cfg_cg_compressed_graphs.gpickle`
  - author_cfg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/node_detection/front_running_tree_sitter_cfg_compressed_graphs.gpickle`
  - sources: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/experiments/ge-sc-data/source_code/front_running/source_files`

- `time_manipulation`:
  - author_hcg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/graph_detection/time_manipulation_tree_sitter_cfg_cg_compressed_graphs.gpickle`
  - author_cfg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/node_detection/time_manipulation_tree_sitter_cfg_compressed_graphs.gpickle`
  - sources: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/experiments/ge-sc-data/source_code/time_manipulation/source_files`

- `unchecked_low_level_calls`:
  - author_hcg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/graph_detection/unchecked_low_level_calls_tree_sitter_cfg_cg_compressed_graphs.gpickle`
  - author_cfg: `/home/zhao/SmartContract/ge-sc-llm/data/upstream_mando_llm/node_detection/unchecked_low_level_calls_tree_sitter_cfg_compressed_graphs.gpickle`
  - sources: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/experiments/ge-sc-data/source_code/unchecked_low_level_calls/source_files`

Only path existence was confirmed. Graphs in the other five categories were neither loaded nor verified or analyzed.

## Acceptance, scope and recommendations awaiting user confirmation

1. Anchor rates under the approved approach were ≥90% for all four tasks. All 800/800 token samples matched, all four original scalar tasks completed and input SHA digests were unchanged.
2. The regression command was `python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py`. **223 passed, 0 failed, 29 warnings, 4.03s**. Warnings concerned existing DGL distutils and NetworkX gpickle deprecations.
3. No analysis algorithm was introduced, so this phase added no DFG semantic unit tests. Audit scripts ran with the existing Python 3.7 environment and rejected overwriting existing output directories. Compilation checks, training and v2 model construction remained outside this phase and were not performed.
4. All 11063 protected tracked files retained their SHA digests. PROMPTS.md was unchanged and all 15 existing untracked paths were preserved. New code and documentation reside only under dfg_v2. Prompt 0 also explicitly required the new artifact directory B. Consequently, git status still lists those prior untracked paths and the artifact directory. They must not be removed merely to show only new v2 files.
5. This iteration prioritized the Prompt 0 requirement to leave all existing files unchanged. No entries were appended to the earlier HANDOVER/training_changes files. The new PROGRESS.md records the work, including this explicit departure from the shared requirement to append an entry after each iteration.

**The following recommendations have not been implemented and require user confirmation before the corresponding phases.**

- Selecting G* by outer-test F1 across four tasks, as documented, would involve the outer test in model selection. Use inner validation instead or report all profiles as fixed comparisons with G* rankings treated as exploratory only. A G* score selected on the outer test cannot be described as an independent test uninvolved in selection.
- P7 cannot directly reuse the protocol binding in paper_checkpoint because it hard-codes paper_kfold/CV validation. A separate v2 adapter should bind the checkpoint to the protocol, scoring roles, auxiliary nodes and schema, while preserving numerical training rules and the original saving routine. Assertions about nonzero gradients for relations without training support should also account for the amount of training support.

The only approved design adjustment was SupportedSourceView. This iteration stops here. Prompt 1 is next.

## Reproduction commands (use a fresh output directory each time)

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.dfg_v2.recon_graphs --output /tmp/dfg-v2-p0-new/graphs
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python -B -m scripts.DFG.dfg_v2.recon_tokens --output /tmp/dfg-v2-p0-new/token --sample-size 200 --seed 0
python -B -m scripts.DFG.dfg_v2.recon_protocol --output /tmp/dfg-v2-p0-new/protocol
python -B -m scripts.DFG.dfg_v2.recon_scalar --output /tmp/dfg-v2-p0-new/scalar
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```
