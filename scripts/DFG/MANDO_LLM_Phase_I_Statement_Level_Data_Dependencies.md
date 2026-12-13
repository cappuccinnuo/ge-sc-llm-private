# MANDO-LLM, Phase I. Statement-level data dependencies and their implementation

18 September 2026. This document describes the first proposed extension to MANDO-LLM and accompanies the detailed code design guide. At the time of writing, the framework and design had been specified. The full detector had yet to be implemented or trained. The anticipated benefits are hypotheses that require empirical testing.

**Figure note.** In the original diagram of statement-level dependencies in MANDO-LLM, blue denotes existing modules and orange denotes additions or extensions. The original note refers to a PNG, an editable PowerPoint file, an SVG and a PDF. These assets do not accompany this document in this tree.

## 1. Scope of the proposed extension

We refer to the extension as *augmenting a contract graph with statement-level data dependencies through definition–use analysis*. The original heterogeneous contract graph (HCG) combines control-flow graphs (CFGs) and a call graph (CG). Adding edges from definitions of program values to their uses would allow the existing heterogeneous graph transformer (HGT) to exploit control flow, calls and data dependencies jointly.

Here, DFG denotes a representation of data flow. To align the analysis with the existing statement and program-element nodes, we project definition–use facts onto those nodes. The resulting data dependence graph (DDG) supplies the HGT with additional relation types over the same node set. The design requires no separate variable-graph encoder.

Let \(G_0=(V,E_{base})\) denote the original graph and \(E_{data}\) the set of data-dependence edges. The augmented graph is

\[
G_D=(V,E_{base}\cup E_{data}).
\]

The existing node feature extractor produces \(X\). The detector computes

\[
H=HGT(G_D,X).
\]

The existing contract-level detection and node- or line-level localization procedures then consume \(H\). Phase I retains the original tasks for all seven vulnerability categories.

## 2. Rationale

CFG edges encode possible transfers of control, and CG edges encode call relationships. With these edges alone, a model may require several rounds of message passing to associate a definition with a distant use. A direct dependence edge allows a use to receive information from the defining statement in a single aggregation step.

Examples include an arithmetic result used in a subsequent comparison, the status returned by a low-level call and inspected by a check, and a time value passed through a local variable to a return expression. These contexts are relevant to tasks beyond reentrancy detection.

This rationale motivates an experiment. Incorrect edges, incomplete coverage, limited observations for estimating relation-specific parameters and changes in aggregation induced by extra edges could offset any benefit. Evaluation therefore requires an original-graph baseline and ablations of edge direction.

## 3. Step 1. Reuse the parser and establish stable identities

Parse the same Solidity source into an abstract syntax tree (AST) and run the existing CFG, CG and HCG builders. For each original node, retain a stable identifier, node type, source file, function identity and byte interval in the source.

Construct a scope tree from the AST and resolve each variable identifier to its declaration. A variable's identity combines the source file, scope and declaration site. Variables named `a` in different functions, or in nested scopes that shadow one another, must remain distinct.

The default procedure uses syntactic parsing and lightweight data-flow analysis to preserve compilation-free inference. On compilable samples, compiler or Slither output can serve as an independent reference for validation.

The initial analysis primarily covers local variables of value type, value-type parameters and named return variables within a function. State variables, mappings, arrays and references to memory or storage require additional location and alias analysis. Record unsupported accesses. If the analysis cannot faithfully model a function's control constructs or local side effects, retain its original HCG.

## 4. Step 2. Decompose statements into read and write events

Extract each operation and the locations it reads and writes. Assign a fixed `def_id` to each static write and a `use_id` to each read before beginning fixed-point iteration.

| Statement | Events in semantic order |
|---|---|
| `uint a = x + y;` | Read `x` and `y`, then define `a`. |
| `a = 0;` | Define `a`, superseding its previous definition. |
| `a += b;` | Read the previous value of `a` and the value of `b`, then define `a`. |
| `return a;` | Read `a` and terminate normal control flow through the function body. |
| `a = f(b);` | Read `b` at the call site. Define `a` on normal return. Do not expand the body of `f`. |

For `uint a;`, generate the default initialization at the declaration site. Initialize named return variables at function entry. Prefer the existing function-entry or function-identifier node when mapping the entry definitions of formal parameters.

Follow the language semantics for tuple assignments, short-circuit evaluation and complex expressions with side effects. In `(a,b)=(x,y)`, evaluate the right-hand side before writing the left-hand side and preserve the component correspondence. A use of `x` does not by itself imply flow to both `a` and `b`. The parser must leave unspecified evaluation orders unspecified.

## 5. Step 3. Derive direct dependencies using reaching definitions

Use only the semantic intraprocedural CFG. Call edges and reverse edges introduced for message passing cannot represent execution flow in this analysis. At each analysis block \(b\), maintain the sets of definitions that may reach each variable at entry and exit.

\[
IN[b]=\bigcup_{p\in Pred(b)}OUT[p]
\]

\[
OUT[b]=GEN[b]\cup(IN[b]-KILL[b])
\]

An implementation can process events in block order. Reads leave the state unchanged. A write to a uniquely identified local scalar replaces the previous set of definitions for that variable with the new definition. At joins, take the union of the incoming states. Iterate over loops until the state stabilizes.

After convergence, revisit each read. If a definition of the corresponding variable reaches that read, emit the fact `def_id → use_id`. This is a *may-reach* relation over CFG paths. Several definitions may reach a use along alternative branches. The analysis does not assert that all of them reach the use in one concrete execution.

```solidity
uint a = input;   // S1
uint b = a + 1;   // S2
a = 0;           // S3
return a + b;    // S4
```

The direct dependencies are S1→S2 through `a`, S2→S4 through `b` and S3→S4 through `a`. S3 kills the definition of `a` at S1, so S1→S4 through `a` is absent. The indirect influence of S1 on S4 through `b` does not introduce a transitive-closure edge.

If only one arm of an `if` statement overwrites `a`, both the old and the new definition may reach a subsequent read. In a loop, an assignment later in the source may affect an earlier condition in the next iteration. A backward search by line number would miss such cases.

## 6. Step 4. Project fine-grained facts onto the original HCG

Map each definition and read to an existing graph node. Prefer the AST-to-HCG references retained by the front end. Otherwise, match the source file, function, exact source interval and syntactic role. Several statements can occupy one line, so proximity in line numbers is insufficient.

Retain the following metadata for each fact.

```text
Definition ID, use ID, declaration ID
Source node ID, target node ID
Source file, function identity, read and write ports
Analysis provenance, supported scope, mapping status
```

For model input, coalesce duplicate facts by `(source node, DATA_DEF_USE, target node)`. If two variables induce dependencies between the same nodes, the initial design keeps one model edge and retains both variable-specific facts in a side table. This prevents duplicate edges from altering the attention weights.

A CFG edge and a DDG edge with identical endpoints must coexist because their relation types differ. A NetworkX `MultiDiGraph` can represent this intermediate graph. Retain intrastatement dependencies in the side table. By default, the first version omits projected DDG self-loops and reports how many were filtered.

## 7. Step 5. Integrate the augmented graph with the existing HGT

Retain the original node features and label mapping. Add canonical relation triples such as the following to the meta-relation dictionary.

```text
(source node type, DATA_DEF_USE, target node type)
```

The HGT can then distinguish control-flow neighbors from data-dependence neighbors through relation-specific parameters and attention. This phase retains the existing message passing, heterogeneous attention and target-type aggregation. It introduces neither a path encoder nor an auxiliary training loss.

The [published HGT implementation](https://github.com/MANDO-Project/ge-sc-llm/blob/TOSEM-release/sco_models/model_hgt.py) uses a custom `HGTLayer` that indexes parameters by canonical relation triple. Integration requires changes to the actual graph loader and relation dictionary. Replacing a standard DGL `HGTConv` layer alone would not implement this design.

Direction is essential. In the [original graph utilities](https://github.com/MANDO-Project/ge-sc-llm/blob/TOSEM-release/sco_models/graph_utils.py), `reflect_graph` adds reverse connections under the original relation name. Apply this baseline operation to the base edges first. Then add forward DDG edges as `DATA_DEF_USE`. If reverse messaging is enabled, assign it the distinct relation name `REV_DATA_DEF_USE`.

Use a common, stable mapping for feature rows, type-local node identifiers and labels. Extend the relation parameter tables and retrain after adding edges. An earlier checkpoint has no learned parameters for the new relations. Under a prespecified policy, the first version may omit and count DDG triples unseen during training. Do not introduce randomly initialized relation parameters at test time.

## 8. Step 6. Preserve the detection pipeline and evaluate the contribution

Use the same version of the augmented graph for graph and node classification. Feed the outputs into the existing contract-level detection and fine-grained localization procedures. Hold the tasks, feature modes, data splits, training settings and classifier heads fixed to isolate the contribution of the graph extension.

Compare the original HCG, the HCG with forward DDG edges, and the HCG with forward edges and separately typed reverse DDG edges. Report category-specific performance for all seven categories, macro averages, localization quality, analysis coverage and computational overhead.

During development, test overwriting assignments, branch joins, loops, shadowed declarations, source alignment, coexistence of multiple relations and preservation of edge direction. Confirm that the dependencies reach both classifiers before full training. Retain the original graph for unsupported functions to avoid selection bias from excluding difficult cases.

## Suggested wording for the methods section

We propose to augment the heterogeneous contract graph of MANDO-LLM with statement-level data dependencies while retaining its node vocabulary. Source parsing resolves variable declarations and identifies read and write events. A fixed-point reaching-definitions analysis over each function's semantic CFG accounts for overwrites, branch joins and loop-carried propagation. We project the resulting definition–use facts onto the original program nodes and add a distinct directed relation to the existing control-flow and call graph. With the original node features and detection procedures held fixed, the HGT can propagate and aggregate information over the added relation, providing value-flow context for multicategory contract vulnerability detection and fine-grained localization.

See the [Phase I code design guide](MANDO_LLM_DDG_Code_Design_Guide.md) for data structures, algorithms, module boundaries, configuration and acceptance criteria.
