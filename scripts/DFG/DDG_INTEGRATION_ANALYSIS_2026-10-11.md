# DDG integration analysis

- Analysis date 2026-10-11.
- Analysis and report by Codex.
- **Status. The integration design has been analyzed. Implementation awaits user confirmation. This report describes proposed functionality.**
- Scope. The review covered the attachment, two design documents, the current implementation, historical experimental records and external primary sources. Only this report and the review manifest were added. The existing algorithm, training code, labels, graphs and weights were unchanged.
- Working directory `/home/zhao/SmartContract/ge-sc-llm`.
- Directory convention. Use the existing `scripts/DFG/` directory without creating a separate `DFG/` at the repository root.
- Baseline. The current working tree already contains local changes to graph construction, classifiers and other components. Implement incremental changes on top of this tree. Do not overwrite or revert prior work by starting from a clean upstream checkout.
- The [review manifest](audit/review_manifest_2026-10-11.json) records Git HEAD and the SHA256 digests of key files at the time of review.

## 1. Conclusions and correspondence with the user's requirements

The design is technically feasible. Its aim is to augment the existing HCG with direct, intraprocedural, statement-level definition–use relationships. It requires neither a separate variable graph nor a second GNN. The tokenizer, HGT and labeling scheme remain in place.

~~~text
Baseline input G0 = (V, Ebase, X, Y)
Augmented input G1 = (V, Ebase ∪ Edata, X, Y)
~~~

Preserve the identity, order, node types, file assignments, source positions, features and labels of V exactly. Preserve the edge types, endpoints and parallel edge multiplicities of Ebase. The only algorithmic change is the addition of Edata. Additional canonical relations require additional HGT relation parameters, so the total model parameter count can change.

The recommended integration consists of five steps.

1. Implement independent source analysis, a semantic CFG, reaching definitions, node projection and edge insertion under `scripts/DFG/`.
2. Augment existing frozen graphs while retaining all nodes, features and labels. Write new graphs to the DFG artifact directory without overwriting the originals.
3. **Only one function in the original project is expected to require modification, `reflect_graph` in `sco_models/graph_utils.py`.** Exempt the two reserved DDG relations from reflection under their own names. Preserve the current behavior of each existing relation.
4. In Phase I, integrate contract classification, node classification and checkpoint re-evaluation on fixed graphs. End-to-end cascaded prediction on arbitrary new contracts has additional interface constraints and remains outside this claim of support.
5. Verify dependency correctness, node projection and direction after loading before training. A change in F1 in either direction cannot establish correctness.

This analysis draws on the [original design guide](MANDO_LLM_DDG_Code_Design_Guide.md), the [Phase I proposal](MANDO_LLM_Phase_I_Statement_Level_Data_Dependencies.md) and the accompanying specification. Section 20 of that specification requires confirmation before implementation. All modules, interfaces and tests described here are therefore proposals.

## 2. Actual call chain in the current project (A)

### 2.1 Files named CFG may contain more than control flow

The current tree-sitter pipeline adds control-flow edges and some call-related connections within `CFGGraph_solidity`. Line 476 scans functions and lines 501–503 add dummy and call edges. This differs from the predecessor's separate generation of the CG followed by fusion with the CFG. The name of the `cfg` directory alone cannot establish the absence of call relationships.

The paper describes AST → CFG/CG → fused graph at the methodological level. The actual entry points and edge attributes determine how the current code implements this pipeline. See [MANDO-LLM §5.1](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf) for the paper's graph construction procedure.

| Stage | Current location | Behavior relevant to the DDG |
|---|---|---|
| Batch source entry point | [gen_reentrancy_cfg.py](../gen_reentrancy_cfg.py), `main`, line 69 onward | Iterates over `.sol` files, calls `generate_cfg_from_file` and writes a DOT/gpickle graph for each file |
| File and string entry points | [generator.py](../../process_graphs/tree_sitter_codeviews/generator.py), `generate_cfg_from_source` / `generate_cfg_from_file`, lines 41 and 50 | Uses the existing CFG driver to construct the graph and adds fields including `source_file`, `code` and `edge_type` |
| Preprocessing | [parser_driver.py](../../process_graphs/tree_sitter_codeviews/tree_parser/parser_driver.py), line 25, and [preprocessor.py](../../process_graphs/tree_sitter_codeviews/utils/preprocessor.py) | Removing blank lines and comments changes character, byte and line coordinates. Existing node locations initially refer to the preprocessed text |
| Syntax tree and AST IDs | [custom_parser.py](../../process_graphs/tree_sitter_codeviews/tree_parser/custom_parser.py), lines 97–114 | tree-sitter parses UTF-8. Enumeration of named nodes begins at 5. Index keys consist of `start_point`, `end_point` and AST type |
| Solidity node content | [solidity_nodes.py](../../process_graphs/tree_sitter_codeviews/utils/solidity_nodes.py) | Generates distinct types for declarations, functions, statements and other constructs. The `code` of a function node may include its entire body |
| Control-flow and call-related edges | [CFG_solidity.py](../../process_graphs/tree_sitter_codeviews/codeviews/CFG/CFG_solidity.py) | One builder handles intraprocedural branches and loops along with `add_dummy_edges` and `add_function_call_edges`. Some links near function entries express membership without representing actual calls |
| NetworkX graph | [CFG.py](../../process_graphs/tree_sitter_codeviews/codeviews/CFG/CFG.py) and the generator | The intermediate `MultiDiGraph` allows different relations between the same endpoints and parallel edges |
| Normalization of node and edge fields | [generator.py](../../process_graphs/tree_sitter_codeviews/generator.py), `_annotate_cfg_graph`, line 17 | Nodes use `node_type`, `source_file`, `code` and `node_source_code_lines`. Every final edge requires `edge_type` |
| Labeling and aggregation across files | [build_labeled_graph.py](../build_labeled_graph.py), `main`, line 168 onward | Reads each graph, maps labels according to the chosen policy and renumbers nodes during disjoint union. DDG insertion should occur elsewhere |
| Subsequent label versions | [labeling_v2/build.py](../labeling_v2/build.py), lines 72–106, and [label_pipeline/build_dataset.py](../../Test_code/label_pipeline/build_dataset.py), lines 140–212 | Both relabel existing graphs. The latter explicitly records `graph_was_regenerated=False` and writes `line_node_ids.json` separately. The former uses `original_node_id`. Integration must distinguish these formats |
| Token features | [encode_tokenizer_features.py](../encode_tokenizer_features.py), lines 98–135 | Reads node `code` and writes a token array back to the same `node_id`. The common current setting uses a sequence of 512 CodeT5p-770m token IDs |
| Line-level input | [make_linelevel_graphs.sh](../make_linelevel_graphs.sh) → [filter_buggy_contracts.py](../filter_buggy_contracts.py) | Extracts the subgraph for vulnerable files. Its sample set differs from that of the contract-level graph. Freeze identity and order separately for each |

The aggregate training graph usually consists of disjoint graphs from multiple source files. A single `source_file` may also declare multiple Solidity contracts. Record file-level samples separately from contract declarations in the language.

The predecessor's Slither implementation resides in `control_flow_graph_generator.py`, `call_graph_generator.py` and `combination_call_graph_and_control_flow_graph_helper.py` in the sibling `ge-sc-transformer` project. The current `slither_reader.py` in `ge-sc-llm` does not constitute that full pipeline. Phase I retains the current graph builder.

### 2.2 At least three levels of identifiers

1. The per-file AST ID comes from traversing the preprocessed syntax tree. Reproduction requires identical source, preprocessing and grammar versions.
2. NetworkX IDs in the aggregate graph may be renumbered when files are combined and can differ from AST IDs.
3. Training uses global integer IDs and type-local IDs. `load_hetero_nx_graph` renumbers nodes again and `add_hetero_ids` assigns IDs within each node type.

The accompanying mapping table must record the following correspondences explicitly.

~~~text
file identity + raw source digest
  ↔ original source byte span / syntax role
  ↔ preprocessed AST anchor
  ↔ frozen NetworkX node ID + iteration position
  ↔ model global ID + type-local ID
~~~

Nodes numbered 31 in different files or graph versions cannot be assumed to represent the same entity. Node IDs cannot be interpreted as source line numbers.

### 2.3 From graph to model

| Stage | Current location | Integration requirement |
|---|---|---|
| Loading and renumbering | [graph_utils.py](../../sco_models/graph_utils.py), `read_gpickle` / `load_hetero_nx_graph`, lines 335 and 342 | Retain the original node iteration order. Avoid arbitrary relabeling in the augmentation tool |
| Type-local IDs | Same file, `add_hetero_ids`, line 13 | Feature indexing, label indexing and scattering outputs back to their original positions depend on this mapping |
| Meta-relation construction | Same file, `generate_hetero_graph_data`, line 361 | Classify every edge by `(src.node_type, edge_type, dst.node_type)` |
| Reverse edge insertion | Same file, `reflect_graph`, line 426 | Currently inserts reverse edges with identical relation names for every relation. The DDG requires an exception |
| Node model | [model_hgt.py](../../sco_models/model_hgt.py), `HGTVulNodeClassifier`, line 217 onward | Reflection at line 238, DGL graph construction at 241, relation dictionary construction at 258 and `inside_token` input at 320 |
| Contract model | Same file, `HGTVulGraphClassifier`, line 435 onward | Reflection at line 459, DGL graph construction at 462, relation dictionary construction at 484 and `inside_token` input at 533 |
| Relation parameters | Same file, `HGTLayer`, lines 45–70 | Allocation depends on the number of canonical triples. Counting distinct `edge_type` strings alone is insufficient |
| Node output order | Same file, `forward`, line 420 | Scatter outputs into global node order using `node_ids_dict` |
| Contract output | Same file, `forward`, line 590 | Pool nodes grouped by `source_file` and classify |
| Node supervision | [graph_utils.py](../../sco_models/graph_utils.py), `get_node_label`, line 174 | Reads `node_info_vulnerabilities`. Preserve the existing distinction between `None` and other values. Never interchange `None` and an empty list |
| Contract supervision | [dataloader.py](../../sco_models/dataloader.py), line 36 onward | Uses `contract_name` / `targets` from a separate JSON file. DDG augmentation leaves this file unchanged |

The `inside_token` branch reads the dimension from the last axis of the input tensor. The remaining `embedding_dim=512` setting alone does not establish that the code enforces a dimension of 512. The DDG preflight audit should explicitly require `token.shape=(512,)` for the current experiments and verify that content and dtype are unchanged. Do not rerun the tokenizer during DDG augmentation.

### 2.4 Serialization and trust boundaries

The original batch entry point uses `nx.write_gpickle`. The training loader still includes a conventional pickle path. For DFG artifacts, reuse the restricted `read_graph` and protocol 4 `write_graph` from [safe_graph.py](../labeling_v2/safe_graph.py).

- Audit input graph types, fields and features.
- Preserve `MultiDiGraph` in output. Conversion to `DiGraph` could overwrite relations sharing the same endpoints.
- The `xb` mode in `write_graph` prevents overwriting existing files by default.
- Limit new graph metadata to basic dictionaries, lists, strings and numbers.
- Serialize custom Definition/Use and AST objects to separate JSON/JSONL tables outside the graph pickle.
- Safe loading is an existing capability. The DDG work does not justify a broad rewrite of the original loader.

## 3. Key risks verified during this review (D)

### 3.1 The existing DFG does not fully implement the target algorithm

[DFG_solidity.py](../../process_graphs/tree_sitter_codeviews/codeviews/DFG/DFG_solidity.py) still calls `DFG_java`, uses Java declaration node names and maintains state by variable text. It traverses some loops exactly twice. [DFG.py](../../process_graphs/tree_sitter_codeviews/codeviews/DFG/DFG.py) also contains projection logic that selects `nodes[0]` by the first line.

The historical implementation is a useful reference. Renaming its relations alone would provide no guarantee of Solidity scoping, correct handling of overwritten definitions or fixed-point convergence. The proposal introduces a separate module and retains the existing implementation unchanged.

### 3.2 In-memory verification of the limitations of the training HCG as a semantic CFG for reaching definitions

The review ran the existing `generate_cfg_from_source` on the following small example without writing graphs or training a model.

~~~solidity
pragma solidity ^0.4.25;
contract C {
    function f(uint x, bool flag) public returns (uint) {
        if (flag) {
            return x;
        }
        x = 2;
        return x;
    }
}
~~~

The current output contains the following path.

~~~text
return x;  --next-->  end_if  --next-->  x = 2;
~~~

The relevant node IDs are 32 → 64 → 34. The path incorrectly connects a branch that has already returned to a subsequent statement. Some declaration membership links are also named `recursive_method_call`, so they cannot automatically be treated as CFG edges for function calls.

**Build a tested intraprocedural semantic event CFG inside the DFG module, using the original AST and existing node identities. Avoid computing reaching definitions (RD) directly on the fused and reflected aggregate training graph.** Leave existing HCG edge defects unchanged in the DDG comparison to isolate the contribution of the added dependencies. The internal analysis may use auxiliary nodes and exits, while the final model graph retains its original node set.

### 3.3 Direction must be verified after DGL loading

Adding only `DATA_DEF_USE` to the gpickle would cause the existing `reflect_graph` to insert reverse edges with the same name. E1 would become bidirectional in practice. Adding `REV_DATA_DEF_USE` alone would leave the problem unresolved because each relation would be reflected independently.

Acceptance testing must inspect canonical relations and edge tensors as supplied to the model. Checking only the NetworkX graph before serialization is insufficient.

### 3.4 Preprocessing changes source coordinates

Removing comments and blank lines changes line numbers and UTF-8 byte offsets. The `node_source_code_lines` associated with labels may also contain full ranges, endpoints or locally narrowed positions. This field alone cannot establish semantic node identity.

Two separate views are recommended.

- Use the original source to establish pragmas, declaration bindings, read and write events and actual byte intervals.
- Reproduce the preprocessed AST with the baseline generator and grammar in the compatibility view. Use it to recover correspondence with AST anchors, types and text in the existing graph.

A verifiable token or interval mapping must connect the views. Lines 94–138 of [coordinates.py](../../Test_code/label_pipeline/coordinates.py) supply only preprocessed text and line provenance. A complete mapping of UTF-8 bytes must also handle Unicode, multiline comments, comment-like text in strings and CRLF. Multiple statements may share one line. Reject matches based solely on line numbers or proximity. If preprocessing changes executable tokens, parsing produces ERROR/MISSING nodes or matching is ambiguous, retain the original graph and report the failure without guessing.

### 3.5 Solidity version semantics matter for the current source corpus

Local scoping in ordinary Solidity 0.4 differs from that in 0.5 and later versions. The `experimental v0.5.0` pragma can also change semantics in 0.4. Version information affects compilation, the symbol table and the location of default definitions.

It would be incorrect to assume that every local variable receives its default definition at its declaration and every brace-delimited block introduces a separate scope. Section 5 specifies the required adjustments.

### 3.6 Evidence for projection onto the authors' graphs is limited to two categories

This read-only review checked identity alignment between the authors' fused graphs and the local narrow graphs.

- For reentrancy, 18,312 nodes aligned by file, node type, normalized text and AST anchor.
- For access control, 13,432 nodes aligned under the same rule.
- The alignment checks also compared edge endpoints and multiplicities while ignoring types. They do not establish that original edge types match.
- An additional parse of `buggy_18.sol` found that AST IDs, text and endpoints for 383 ordinary reentrancy AST nodes and 273 ordinary access-control nodes matched the authors' graphs.
- The same file also contained 41 and 11 synthetic nodes, respectively. These nodes need not have ordinary AST anchors. Do not copy all DEF/USE events of the enclosing statement to them.

Alignment followed the explicit identity rules in [label_rules.align_graphs](../labeling_v2/label_rules.py), lines 68–95. For example, the statement `c = a + b;` in the reentrancy file `buggy_18.sol` has AST anchor 31, ID 2646 in the authors' graph and ID 8227 in the local narrow graph. It spans preprocessed bytes `[117,127)` and occurs on original source line 24. The authors' node `code` has outer DOT quotation marks and its line field is `[[4,4]]`. The local `code` lacks the outer quotes and its line field is `[4]`. A separate projection table may normalize these values for comparison. The original node attributes must remain intact.

The evidence supports a design that adds edges while retaining the authors' original labels. Files in all seven categories have yet to be reparsed in full. Unique projection of every node cannot be guaranteed.

The `code` of function and contract container nodes contains their entire bodies. Recursively scanning it would wrongly attribute all enclosed reads and writes to the container. Function entries should receive only the corresponding entry definitions. Condition nodes should receive only events from their conditional expressions. Synthetic nodes such as `end_if` and `end_loop` generally have no semantic variable accesses.

### 3.7 Environment prerequisites have been established

The current `mando` environment uses Python 3.7.12. Two parser libraries already exist.

- `process_graphs/tree_sitter_codeviews/build/my-languages.so` is a Mach-O binary and cannot be loaded as Linux ELF.
- `build/linux-x86_64/my-languages.so` is an existing Linux ELF library suitable for the in-memory checks.

The future entry point should check and set `TREE_SITTER_LIB_DIR` to the existing Linux library directory and record library and grammar digests. Leave the repository library intact by default. The module must support Python 3.7. Newer syntax used in the guide, such as `str | None` or `list[str]`, requires adaptation.

## 4. Complete data flow (C)

~~~mermaid
flowchart TD
    A[Frozen source and existing HCG] --> B[Verify source version and digest]
    B --> C[Original AST and scopes]
    B --> P[Map preprocessed AST to original nodes]
    C --> D[Definition and use events]
    D --> E[Intraprocedural semantic event CFG]
    E --> F[Reaching definitions at the fixed point]
    F --> G[Direct def-use facts]
    G --> H[Project uniquely onto original HCG nodes]
    P --> H
    H --> I[Merge facts with identical relations and endpoints]
    I --> J[Add only DATA_DEF_USE]
    J --> K[Optional explicit REV_DATA_DEF_USE]
    K --> L[Augmented MultiDiGraph and audit tables]
    L --> M[Original meta-relation extraction]
    M --> N[Reflect base edges and preserve DDG direction]
    N --> O[Original HGT and classifiers]
~~~

Retain labels, tokens and base edges directly from the frozen graph. Exclude them from DEF/USE analysis and edge generation. Extract meta-relations after inserting edges. Distinguish the internal analysis CFG, the model's HCG and reverse message-passing edges in the HGT.

For Phase I, offline augmentation of existing tokenized graphs avoids repeating labeling and encoding. When deriving line-level inputs from an augmented contract-level graph, preserve the existing line-level file list and order. For historical line-level graphs with independent numbering, transfer DDG edges using an explicit node mapping. Rerunning a filtering script that renumbers nodes without checking the mapping is unsafe. Retain files with zero positive nodes if their independent contract labels indicate a vulnerability. The presence of positive nodes must never be used to redefine the file sample set.

## 5. Semantic scope and necessary adjustments for Phase I

### 5.1 Supported constructs

| Construct | First-version requirement |
|---|---|
| Scalar locals, parameters and named return variables | Resolve by declaration identity. Keep distinct declarations separate even if their names coincide |
| Simple assignments and pure binary expressions | Read the prior definitions on the RHS before generating the new definition on the LHS |
| Compound assignments and standalone `++`/`--` | Read the previous value before creating a new definition |
| `if/else` joins | Take the union over possible predecessors. Retain prior definitions when only some paths overwrite them |
| `while`, `for` and `do-while` loops | Model initialization, condition, update and the distinction between zero and at least one iteration explicitly. Process the worklist to a fixed point |
| `break` and `continue` | Connect `break` to the loop exit and `continue` to the update or condition as appropriate for `for` and `while` |
| `require`, `assert` and `return` | Extract reads from conditions and returned values. Distinguish normal continuation from exceptional termination or return |
| Tuples | Initially support side-effect-free assignments and declarations of value types. Preserve positional correspondence and omitted elements |
| Short-circuit and ternary expressions | Analyze pure reads. For expressions with writes, model internal branches or explicitly fall back. Sequential expansion would wrongly assume that every operand executes |
| State, mappings, arrays and references | Record unknown accesses. Do not apply local scalar KILL semantics to them or claim full alias analysis |
| Assembly, unknown control structures, version ambiguity and complex side effects | Fall back to the original graph for the affected function without emitting unverified partial dependencies |
| Binding or control-flow effects of modifiers and inheritance | Handle explicitly. Use fallback in the first version if reliable resolution is unavailable |

For `a = stateValue`, the origin of the state value may remain unresolved, yet the definite assignment to `a` creates a new definition and kills its old one. The edge from the origin of `stateValue` may be omitted. Ignoring the overwrite of `a` would incorrectly connect subsequent uses to the previous definition.

For function calls, analyze only known argument reads at the call site and local writes after normal return. A function name alone cannot establish interprocedural dependencies. Environment values such as `msg.sender` and state reads such as `owner` may be recorded as external or unsupported accesses. Do not fabricate intraprocedural definitions for them.

### 5.2 Version-sensitive scoping and default initialization

| Version mode | Treatment |
|---|---|
| Ordinary Solidity <0.5 | Local declarations have function scope. Prescan declarations and establish default definitions at function entry. Explicit initialization still occurs when the declaration statement executes |
| Solidity >=0.5 | A declaration is visible from its declaration onward to the end of the enclosing block. A declaration in a `for` initializer is in scope throughout the loop |
| 0.4 with `experimental v0.5.0` | Detect the pragma and apply the corresponding scoping mode |
| Missing pragma or a range spanning different version semantics | Prefer the frozen version manifest or explicit configuration. If unresolved, report `version_semantics_ambiguous` and fall back |

Parameters are defined at function entry. Named return variables receive default values there. An explicit `return;` reads the named return values. The internal CFG can model an implicit return at function end. If the original graph has no corresponding exit node, mark the event `unprojectable`. Avoid adding a model node or forcing the exit to map to the entry merely to draw an edge.

These adjustments follow Solidity's official [0.4.26 scoping documentation](https://docs.soliditylang.org/en/v0.4.26/control-structures.html#scoping-and-declarations) and [0.5.17 control structure documentation](https://docs.soliditylang.org/en/v0.5.17/control-structures.html). They prevent incorrect dependencies in older contracts in this dataset.

### 5.3 Internal representation and fixed point

The proposed records can be represented in Python 3.7.

- `SourceIdentity` contains the relative path, source SHA256, version mode and grammar version.
- `Symbol` contains declaration identity, scope, type or kind and the original byte interval.
- `Definition` contains a preallocated `def_id`, `symbol_id`, `event_id`, definition kind and optional `hcg_node_id`.
- `Use` contains `use_id`, `symbol_id`, `event_id` and the read position.
- `AnalysisBlock` records event order and semantic predecessors and successors. It excludes reverse model edges.
- `DependencyFact` contains `def_id`, `use_id`, `symbol_id`, projection status and the two node IDs in the frozen graph.

At a minimum, `symbol_id` incorporates file identity, contract and function declaration identities, scope and declaration span. Overloaded functions require a declaration span or full signature to distinguish them by identity.

~~~text
IN[b]  = union(OUT[p] for p in semantic_predecessors[b])
OUT[b] = GEN[b] union (IN[b] - KILL[b])
~~~

Assign each static write in the internal events a fixed `def_id` before analysis. Reuse that ID across loop iterations. Propagate only from function entry to reachable blocks to prevent GEN sets of unreachable blocks from contaminating results. Process events within each block in order. Each use consults the definitions available at that instant. Iterate until the state is stable. If a resource limit is exceeded, report the condition and fall back. Unconverged results must never count as successful analysis.

This procedure identifies direct dependencies that may reach a use along the CFG. It establishes neither path feasibility nor vulnerability exploitability. The first version computes neither transitive closure nor taint closure and keeps control dependencies separate from data dependencies.

Solidity does not guarantee left-to-right evaluation of all subexpressions. For interacting side effects such as `f(x++, x)`, the order of AST children cannot justify a unique execution order. See [Solidity expression evaluation order](https://docs.soliditylang.org/en/v0.5.17/control-structures.html#order-of-evaluation-of-expressions).

## 6. Node projection, edge insertion and audit rules

1. Verify the original source digest for every analysis. Basenames alone are insufficient. Use stable source identities for identically named files in different paths.
2. Resolve semantics from the original source and then reproduce the compatibility AST anchor. Prefer explicit AST identity. Otherwise, jointly verify function, syntactic role, exact interval and normalized text.
3. Assign ordinary statements only to their most specific execution nodes. Handle function containers, `if` conditions and loop updates separately.
4. Generate a model edge only for a fact with two uniquely matched endpoints in the same file and function.
5. Deduplicate by `(src, DATA_DEF_USE, dst)`. Retain distinct symbol facts in a separate table.
6. Leave existing CFG and CG edges with the same endpoints intact, including parallel edges and self-loops.
7. In the first version, omit projected DDG self-loops. Retain and count facts within a single statement separately.
8. For E2, the builder explicitly creates `(dst, REV_DATA_DEF_USE, src)`. This edge must never feed back into the analysis CFG.
9. Preserve `source_file`, `node_type`, `code`, `token`, `node_info_vulnerabilities`, every source position field and the iteration order exactly.
10. Modifying or deleting vulnerability labels while retaining the same source should yield an identical DDG. Use this as a test for label leakage.
11. By default, reject repeated augmentation of graphs already containing a DDG. Only an explicit rebuild mode may remove edges from the earlier module and recompute them using provenance digests.
12. Bind the sidecar and augmented graph to the input graph digest, source digest, module version and configuration. Filenames alone do not identify artifacts reliably.

At a minimum, report original node and edge counts, counts by original `edge_type`, added DDG edges, canonical relations, total functions, supported functions, functions requiring fallback, definitions, uses, the proportion of resolved uses, projection success rate, function and file coverage, unresolved symbols, unknown storage accesses, internal self-loop facts, duplicate facts and elapsed time.

Several existing edge types conflate membership and call semantics. Classify ambiguous base edges as `ambiguous/other`. Do not assign them arbitrarily to exact CFG or CG counts or use 0 to denote an indeterminate count. Report both numerator and denominator for DDG coverage.

## 7. Proposed files and minimal changes to existing files (B)

The following layout is a recommendation. Empty placeholders need not be created in advance. Adjacent small modules may be combined if their responsibilities remain clear.

~~~text
scripts/DFG/
  MANDO_LLM_DDG_Code_Design_Guide.md                     # Retain this guide
  MANDO_LLM_Phase_I_Statement_Level_Data_Dependencies.md  # Retain this proposal
  DDG_INTEGRATION_ANALYSIS_2026-10-11.md                  # This report
  audit/review_manifest_2026-10-11.json                   # Manifest for the read-only review
  __init__.py                                            # Planned
  models.py                                              # Identities, events, facts and diagnostics
  frontend.py                                            # Parser, versions, dual views and stable coordinates
  symbol_table.py                                        # Declaration binding and scopes
  access_extractor.py                                    # Read and definition events
  semantic_cfg.py                                        # Intraprocedural execution paths
  reaching_definitions.py                                # Fixed-point solver
  projection.py                                          # Map facts to frozen HCG nodes
  ddg_builder.py                                         # Edge insertion, deduplication and optional reverse edges
  graph_audit.py                                         # Check invariants, mode and schema
  cli.py                                                 # Offline augmentation and debugging exports
  run_experiment.py                                      # Explicit configuration, preflight checks and trainer reuse
  tests/
    fixtures/                                            # Small, manually interpretable Solidity examples
    test_symbols_and_versions.py
    test_def_use.py
    test_semantic_cfg.py
    test_reaching_definitions.py
    test_projection_and_invariants.py
    test_model_integration.py
  artifacts/<run_id>/                                    # New graphs, side tables, configuration and statistics
  training_runs/<run_id>/                                # Subsequent logs, weights and scores
  IMPLEMENTATION_NOTES.md                                # Create during implementation to record actual changes
~~~

### 7.1 Recommended change to a single existing function

**Modify `reflect_graph` in `sco_models/graph_utils.py`.**

Preserve the input direction whenever the `edge_type` in a canonical relation exactly matches `DATA_DEF_USE` or `REV_DATA_DEF_USE`. Apply the original logic to all other relations.

~~~text
Reserved relation → retain input direction
Other relation    → preserve the existing reflect_graph behavior for each relation
~~~

An optional `directed_relations` parameter is possible, but existing callers supply no such argument. Its default must therefore include the agreed reserved relations, or it must explicitly receive them from a common configuration. Adding a parameter without ensuring that callers use the intended values is insufficient.

The DFG builder decides whether to generate REV. `reflect_graph` must not generate it on the builder's behalf. The existing calls during node and contract model construction and in `extend_forward` can remain unchanged. During implementation, mark the change with a dated Codex comment and document the original code fragment in comments. Avoid changes to the training algorithm.

The current model does not automatically read the graph metadata of the augmented graph. Setting `ddg_mode=forward` alone cannot enforce directionality. The DFG preflight entry point must verify the active integration version and the edges actually loaded.

### 7.2 Files and functionality that require no changes

- Retain `CFG_solidity.py`, `solidity_nodes.py` and `generator.py`. In Phase I, separate analysis and projection tables allow edge insertion without redesigning the base graph.
- Keep `DFG_solidity.py` and `DFG.py`. The new module does not rely on the correctness of their approximations.
- Preserve `HGTLayer`, HGT, classification heads and pooling.
- Preserve the original tokenizer encoder, model name and input length of 512.
- Preserve the label builder, CSV files, `vulnerabilities.json` and contract JSON files.
- Leave early stopping, learning rate, best/last checkpoint saving and the gradient fix unchanged in this iteration.
- Retain existing training graphs, the authors' graphs, weights and training logs without overwriting them.
- Leave `HANDOVER.md`, the two original design documents and the existing training change log unchanged during this review. Store the new DFG analysis and subsequent implementation record in this directory.

### 7.3 Alternative with no changes to existing files and its limitations

A dedicated DFG runner could replace the `reflect_graph` reference already imported by `model_hgt` within the process before invoking the original trainer. Running an older script or a standalone evaluation script directly would bypass this adjustment and silently change edge directions.

Reserve this alternative for cases that explicitly prohibit changes to existing files. A precise conditional branch in one central function makes consistent training, loading and re-evaluation easier to maintain over time.

## 8. Scope of training, weights and inference

### 8.1 Inherit the current training configuration explicitly

The current `scripts/train_contractlevel.sh` and `train_linelevel.sh` scripts explicitly specify 50 epochs, `patience=7` and `seed=1`, using 5 and 10 folds, respectively. The CLI itself has a different default epoch setting. Both scripts also contain default paths for reentrancy.

The new runner should explicitly record the task, vulnerability category, input graph, source manifest, contract label JSON, token mode, fold manifest, epochs, patience, delta, learning-rate schedule, best/last selection policy and output paths. Reuse the existing training logic without hard-coding the reentrancy directory. Place all new outputs under DFG and maintain real-time stdout and log reporting.

### 8.2 A common seed alone does not ensure identical initialization of shared parameters

Additional canonical relations change the number of parameter tensors and the consumption of random numbers. Align shared relation parameters in E0/E1/E2 by semantic triple. Copy the same initial values for other shared parameters and verify their hashes. Initialize new relations independently.

The [existing initialization alignment for fixed-fold experiments](../reentrancy_ablation/run_experiment.py) provides a reference. Avoid hard dependencies on its `A_author` path or historical training configuration. Record relation counts, parameter counts and initial digests of shared parameters.

Align initial values **when constructing each fold's model**. Both `node_classifier.py` at line 256 and `graph_classifier.py` at line 191 recreate models for each fold. Initialization only once before invoking the original `main()` is ineffective. The DFG runner must copy parameters using an adapter for model construction or an independent per-fold controller. Ensure that checkpoint re-evaluation never overwrites loaded weights through reinitialization.

### 8.3 Bind each checkpoint to its schema

The current `state_dict` does not contain the complete node and relation dictionaries. When relation counts match but relation order or semantics change, weights may load successfully and still be applied incorrectly.

Store the following metadata separately with the DFG artifacts.

- `ntypes_dict` and the ordered canonical `etypes_dict`.
- Digests of the original and augmented graphs, tokens, labels and folds.
- Versions of the DDG algorithm and reverse-edge handling.
- The E0/E1/E2 mode, semantic scope and tokenizer configuration.
- The training configuration corresponding to the checkpoint.

A checkpoint for the original graph cannot be treated directly as an augmented model. Aligning initializations in a controlled experiment differs from transferring previously trained weights to the new graph.

### 8.4 Cascaded inference on arbitrary new contracts remains outside Phase I

For new graph features, the current `HGTVulNodeClassifier.extend_forward` primarily implements the `nodetype` branch and rejects unseen node types or canonical relations. A complete `inside_token` interface for arbitrary new graphs cannot be assumed available.

The proposed acceptance scope covers training and checkpoint re-evaluation on fixed augmented graphs. A subsequent source-level cascade would require consistent tokenization, base graph node rules, schemas and policies for unknown relations. Specify that scope separately. Adding untrained relation parameters at test time is unacceptable.

Using the complete graph to determine the relation schema before fixed-graph K-fold evaluation is part of the existing protocol and must be documented explicitly. It does not establish inductive performance on unseen projects. A stricter training-only schema should be evaluated separately under consistent protocols across variants. Changing the protocol for E1 alone would invalidate the comparison.

## 9. Verification plan and acceptance criteria

### 9.1 Algorithm tests with expected relations specified manually in advance

Include the cases requested in the attachment for simple assignment, overwrites, branches, loops, compound assignment, increments and decrements, parameters, returns, shadowing, scope, edge deduplication, concurrent relations, isolation of reverse edges and fallback for unsupported syntax.

The following additional cases address practical requirements.

| Example | Key behavior to verify |
|---|---|
| `x=1; x=2; use(x);` | Kill the first definition. Only the second reaches the use |
| Only the true branch of an `if` overwrites a variable | Both previous and new definitions can reach the join |
| Both branches overwrite the variable | No definition from before the `if` remains after the join |
| Assignment following a branch that returns | The returning branch has no path to subsequent statements |
| Loop CFG requiring multiple propagation rounds | Iterate to actual convergence without a fixed limit of two passes |
| `continue` in a `for` loop | Visit the update expression before returning to the condition |
| `do-while` | Distinguish mandatory first execution from the zero-iteration path of `while` |
| Variables with the same name in two functions or overloads | Never cross declaration or file boundaries |
| Use before declaration in 0.4 | Bind to the default definition at function entry. Do not connect to a future initializer |
| `experimental v0.5.0` in 0.4 | Recognize the different scoping mode |
| `(x,y)=(y,x)` | Use both prior definitions on the RHS without sequentially modifying the operands |
| `return;` with named return variables | Read the corresponding latest definitions |
| `f(x++,x)` | Avoid an unjustified assumption of left-to-right evaluation |
| Unicode, CRLF and comment-like text in strings | Preserve accurate byte coordinates and projection |
| Multiple statements on one line | Avoid picking the first match by line number |
| Deleted or shuffled labels | DDG facts and edges remain unchanged |
| CFG and DDG edges with the same endpoints and facts for multiple variables | Preserve the CFG edge, emit one DDG model edge and retain traceability for all facts |
| Unsupported function | Preserve all original nodes, edges, labels and the sample set |

### 9.2 Acceptance criteria for graph construction and model integration

- Require passing unit tests before dataset augmentation and training.
- After applying the new utilities and integration hook to E0, verify that nodes, edge multisets, type dictionaries, features and labels match the original entry point. Evaluation logits must also match under identical initial weights.
- Once loaded in DGL, E1 must contain only definition-to-use `DATA_DEF_USE` edges for the DDG. In E2 the opposite direction belongs to the separate `REV_DATA_DEF_USE` relation.
- Add no interfile or interprocedural dependencies. Preserve the separation of previously isolated training and validation files.
- For each of the node and contract models, verify forward propagation, backpropagation of the loss, relation parameter gradients and results after saving and reloading.
- Verify that training completes for files without DDG edges, isolated nodes and functions with only unknown storage accesses.
- Begin with a few real contracts, proceed to reentrancy and access control and then extend to the other categories. Keep vulnerability-specific exceptions out of the analyzer.
- Inspect a sample of projected edges manually and report analysis coverage. Compare against Slither only on samples compilable in the common evaluation subset. Keep compilation failures in the main experiment and disclose them.

### 9.3 Training ablations and scoring

For E0/E1/E2, use the same frozen base graph and labeling scheme, file list, fold manifest, tokens and training settings. Prespecify the current `best` epoch-selection rule for the primary result. Report `last` separately without switching to the higher score.

The authors' graph labels and local labels can support two distinct controlled comparisons. Do not infer gains by combining scores from different label sets. Initially retain the original node-level Buggy-F1 and Macro-F1 conventions. If metrics deduplicated by physical source line are added later, name and report them separately. Substituting them for the original metrics would prevent direct comparison with the paper's tables.

Also report the following.

- Results disaggregated by SolidiFI and real-world vulnerability sources.
- Paired changes by fold, stability over multiple random seeds and TP/FP/FN counts.
- DDG coverage, manual checks of edge accuracy, time overhead and parameter overhead.
- A random-edge control matched as closely as possible to the DDG relation configuration, edge counts and endpoint types.
- For generalization tests, a separate protocol that isolates clone and template families of complete contracts. A local snippet split alone cannot establish the absence of overlapping templates.

An overall score of 99 cannot establish label correctness. Avoid changing labels retrospectively to create room for improvement. Incomplete reconstruction of the current labels still permits a relative comparison using fixed author labels, but such a comparison cannot establish the semantic correctness of those labels.

Dataset B may support broader evaluation later. Its alignment and readiness for training remain unverified. This review found mappings and curated labels in the authors' [DASP-DAppSCAN-datasets](https://github.com/MANDO-Project/DASP-DAppSCAN-datasets). The complete mixed-source manifest, graphs and alignment with Table 2 require a separate audit outside this DDG implementation.

## 10. External methods and code references

| Primary source | Applicable insight | Limits on interpretation |
|---|---|---|
| [MANDO-LLM paper](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf) and [HGT implementation](https://github.com/MANDO-Project/ge-sc-llm/blob/TOSEM-release/sco_models/model_hgt.py) | Preserve the CFG/CG, meta-relations, original features and both classification tasks | The paper neither implements this DDG nor establishes that additional edges will increase F1 |
| [Conclusions of the original MANDO paper](https://hoanghnguyen.com/assets/pdf/nguyen2022dsaa.pdf) | The authors identify data dependencies as semantic information that could be added in future work | This motivates the research direction without establishing sufficient novelty for this proposal |
| [GraphCodeBERT paper](https://arxiv.org/abs/2009.08366) | Data flow can supply structural information for code representation. Evaluation covers the paper's own tasks | The results do not transfer directly to Solidity vulnerability localization |
| [GraphCodeBERT DFG.py](https://github.com/microsoft/CodeBERT/blob/master/GraphCodeBERT/codesearch/parser/DFG.py) | Token and source position alignment and structure extraction | State indexed by name, two-pass handling of some loops and variable-occurrence nodes differ from the proposed statement-level fixed-point RD |
| [SlithIR documentation](https://github.com/crytic/slither/wiki/SlithIR) | Distinguish operation reads, lvalues, temporaries and reference variables. Cross-check small compilable examples | Slither is neither a default dependency nor an absolute ground truth or performance ceiling for this task |
| [Slither data_dependency.py](https://github.com/crytic/slither/blob/master/slither/analyses/data_dependency/data_dependency.py) | Check the actual semantics and transitive closure of the variable dependency API | Transitive dependencies cannot simply be relabeled as direct statement-level `DATA_DEF_USE` |
| [Solidity 0.4.26](https://docs.soliditylang.org/en/v0.4.26/control-structures.html) and [0.5.17](https://docs.soliditylang.org/en/v0.5.17/control-structures.html) | Version-sensitive scoping, defaults, tuples, termination and evaluation order | Successful tree-sitter parsing alone does not establish version semantics |

An intraprocedural DDG of local variables alone cannot model the full reentrancy mechanism. Storage, interprocedural state, callbacks and authorization-related control dependencies remain limited. Phase I asks whether the additional verified direct dependencies are useful. Improvements across all seven categories cannot be assumed in advance.

## 11. Adjustments to the two original design documents

This report records the following adjustments without editing the originals.

1. Unify the Phase I scope around intraprocedural scalars, parameters and named return variables, as specified in the attachment and shorter document. This resolves the longer document's conflicting descriptions of state and mapping support as mandatory in Phase I and deferred to later work.
2. Strengthen approximate equality of node counts to exact preservation of node identities, order, attributes, features and labels.
3. Implement node-level GEN/USE pseudocode as ordered events to distinguish reads of old values from writes of new values in the same statement.
4. Incorporate Solidity version semantics to correct the assumption that all default definitions occur at declaration.
5. Replace the general instruction to use the original CFG with an independently verified semantic CFG. The existing return-path issue has been reproduced.
6. Specify the reflection hook, canonical schema and checkpoint compatibility checks needed for HGT adaptation after edge insertion.
7. Complete node mapping tables for the authors' and local graphs. Resolve projection without regenerating vulnerability labels.
8. Distinguish support for fixed-graph training from support for cascaded prediction on arbitrary source code.
9. Reject unknown relations at inference by default and provide diagnostics. Any future policy for ignoring relations should document the reduced functionality separately. Avoid introducing random parameters at inference.
10. Target the actual Python 3.7 environment and existing Linux parser library to avoid version incompatibilities in the design examples.
11. The file linked at the end of the shorter document as the “Phase I DFG Integration Code Design Specification” was absent at the time of review. The detailed reference is `MANDO_LLM_DDG_Code_Design_Guide.md` in the same directory.

## 12. Implementation sequence and scope of this review

After confirmation of the report, the recommended sequence is as follows.

1. Conduct a preflight audit. Freeze inputs, sources, versions, features, labels and fold manifests. Verify the grammar and Python environment.
2. Test the symbol table, event CFG, RD and manually specified dependencies on small hand-crafted examples.
3. Sample individual files from the authors' and local graphs. Verify projected edges and all invariants before training.
4. Augment reentrancy and access-control graphs in batches for E0/E1/E2. Report coverage, export side tables and retain all input samples.
5. Integrate the minimal reflection change in one existing function. Verify direction, meta-relations, gradients and checkpoint schemas for both models.
6. Conduct short training and re-evaluation runs. Verify that inputs reach the models correctly before running the full fixed-fold ablation.
7. Report results candidly, including any absence of gains or reasons for failure, before deciding whether to extend support to storage, mappings, interprocedural analysis or new datasets.

**This review implemented none of the proposed modules, generated no augmented graphs, trained no models and left the original workflow unchanged.** The deliverable is an integration analysis informed by the actual code, following the analysis and confirmation sequence required in Section 20 of the attachment.

## 13. Verification record for this review

- The review covered the complete attachment, both DFG design documents, current entry points for graph construction, labeling, loading, features and HGT, and external references.
- The environment used Python 3.7.12. The default library was Mach-O. The existing Linux ELF library successfully ran the original generator.
- An in-memory check reproduced the path connecting a `return` inside an `if` branch to a subsequent statement. The check wrote no graph files.
- Alignment checks compared node identities between the authors' and local narrow graphs for two categories. Reparsing `buggy_18` provided a spot check of ordinary AST anchors.
- Unit tests of the new DDG algorithm, training, source projection for every node in all seven categories and a corpus-wide Slither comparison remain future implementation and acceptance work.
- The review manifest records 62 relevant existing code and documentation files. Digests were compared again after writing. All new files for this review were under `scripts/DFG/`.
