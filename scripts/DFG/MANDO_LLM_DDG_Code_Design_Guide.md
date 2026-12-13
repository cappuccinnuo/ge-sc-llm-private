# MANDO-LLM with a DDG. Implementation design guide

> **Objective.** Extend the original MANDO-LLM pipeline, `Tree-sitter → AST → CFG/CG → HCG → Meta Relations + Node Features → HGT → Two-Phase Detector`, with a statement-level data dependence graph (DDG) that makes definition–use relations explicit. Preserve the node vocabulary, LLM tokenizer features, HGT backbone and two-stage detection pipeline wherever possible.
>
> This document guides implementation. Proposed additions belong to this project. The reference implementation of the published MANDO-LLM method serves as the baseline.

---

## 0. Recommended design

We propose the following architecture for Phase I.

```text
Solidity Source
      │
      ▼
  Tree-sitter
      │
      ▼
     AST
   ┌──┴───────────────┐
   │                  │
   ▼                  ▼
  CFG                 CG
   │                  │
   └───────┬──────────┘
           │
           ▼
      Original HCG
           │
           ├──────────────► Node Features Extractor
           │                 (retain the tokenizer pipeline)
           │
           ▼
     DDG Extractor   ← new
   ├─ Scope/Symbol Resolution
   ├─ DEF/USE Extraction
   └─ Reaching Definitions
           │
           ▼
     def_use edges
           │
           ▼
       HCG+ / eHCG
   (HCG + DDG edges)
           │
           ├──────────────► Meta Relations Extractor
           │                 (derive new meta-relations containing def_use)
           │
           ▼
      MANDO-LLM HGT
        (unchanged architecture)
           │
           ▼
  Two-Phase Vulnerability Detector
   ├─ Contract-level
   └─ Line-level
```

The initial design follows eight principles.

1. **Retain the existing nodes without adding variable nodes.**
2. **Preserve the original tokenizer-based node features.**
3. **Keep the core HGT computations unchanged.**
4. **Limit graph changes to the addition of data-dependence edges.**
5. **Resolve scope and compute reaching definitions. Matching names alone cannot establish a dependency.**
6. **Use the execution direction of CFG edges in data-flow analysis. Exclude reverse HGT message edges from reaching-definitions analysis.**
7. **Establish intraprocedural dependencies first. Extend the analysis to interprocedural state dependencies incrementally.**
8. **Omit dependencies that cannot be resolved reliably to limit spurious edges.**

We denote the augmented graph by

\[
G^{+}=(V,\ E_{HCG}\cup E_{DDG},\ \tau,\ \phi^{+})
\]

The components have the following meanings.

- \(V\) retains the original MANDO-LLM nodes.
- \(E_{HCG}\) contains the edges of the combined CFG and CG.
- \(E_{DDG}\) comprises the new data-dependence edges.
- \(\tau(v)\) denotes the node type.
- \(\phi(e)\) denotes the edge type.

---

# 1. Rationale for a statement-level DDG over a separate variable-level DFG

## 1.1 Original graph representation in MANDO-LLM

Two graph structures supply most of the structural information.

```text
CFG   Control flow within functions
CG    Calls between functions
```

Their union forms the heterogeneous contract graph (HCG).

Nodes retain their correspondence to source statements and lines, enabling line-level vulnerability localization by node classification.

---

## 1.2 Additional information required

The original CFG and CG answer two questions.

```text
Which statement might execute next?
Which functions call one another?
```

They leave the following questions implicit.

```text
Which statement defined the value used by the current statement?
Where does a value originate and where can it propagate?
```

We therefore add the following relation.

```text
Definition  ──def_use──>  Use
```

Consider the following example.

```solidity
uint amount = balances[msg.sender];      // S1: DEF amount
(bool ok,) = msg.sender.call{
    value: amount
}("");                                   // S2: USE amount, DEF ok
require(ok);                              // S3: USE ok
```

The new edges are

```text
S1 ──def_use(amount)──> S2
S2 ──def_use(ok)──────> S3
```

---

## 1.3 Reasons for retaining the original nodes in the first version

A variable-level DFG would introduce the following structure.

```text
Statement → Variable → Statement
```

It would also entail

- new node types,
- new node initialization procedures,
- mappings from new nodes to source lines,
- an expanded HGT relation schema,
- alignment of vulnerability labels with the new nodes, and
- a larger graph with potentially many variable nodes.

The primary research question in Phase I is

> **Does the explicit representation of data dependencies improve MANDO-LLM performance?**

We therefore adopt the following design in the first version.

```text
Statement ──def_use──> Statement
```

The node set remains fixed. Only edges are added.

---

# 2. Integration with MANDO-LLM

## 2.1 Original pipeline

```text
Source
  ↓
Tree-sitter
  ↓
AST
 ├─→ CFG ─→ HCFG
 └─→ CG  ─→ HCG
          ↓
  Heterogeneous Graph Fusion
          ↓
         HCG
      ┌────┴─────┐
      ↓          ↓
Meta Relations  Node Features
      └────┬─────┘
           ↓
          HGT
           ↓
Two-Phase Detector
```

---

## 2.2 Revised pipeline

We recommend the following design.

```text
Source
  ↓
Tree-sitter
  ↓
AST
 ├─→ CFG
 ├─→ CG
 └─→ Symbol / Expression Information
          ↓
     Original HCG
          │
          ├──────────────────────────┐
          │                          │
          ▼                          ▼
     DDG Extractor              Node Features
          │                      Extractor
          ▼                          │
     def_use edges                   │
          │                          │
          ▼                          │
      Enhanced HCG (HCG+)            │
          │                          │
          ▼                          │
 Meta Relations Extractor            │
          │                          │
          └─────────────┬────────────┘
                        ▼
                       HGT
                        ↓
               Two-Phase Detector
```

### Critical integration point

```text
HCG Generator
     ↓
[New DDG Extractor]
     ↓
Meta Relations Extractor
```

The order of operations is essential.

> **Insert DDG edges before extracting meta-relations.**

Adding dependencies after meta-relation extraction would leave them outside the set of relations available to the HGT.

---

# 3. Module organization

The proposed extension comprises the following modules.

```text
ddg/
├── symbol_table.py
├── access_extractor.py
├── reaching_definitions.py
├── ddg_builder.py
├── storage_location.py          # Optional in Phase II
├── function_summary.py          # Future extension
├── models.py
└── tests/
```

These modules may reside in the existing graph generator if a separate directory is undesirable. Keep their responsibilities logically distinct.

---

## 3.1 `symbol_table.py`

Responsibilities

- Construct Solidity scopes.
- Identify variable declarations.
- Distinguish the following categories.
  - local variable
  - function parameter
  - return parameter
  - state variable
- Assign a stable `symbol_id` to each declaration.
- Resolve variable references to declarations.

Suggested representation of `symbol_id`

```text
<contract>::<function>::<scope>::<decl_source_span>
```

Consider the following example.

```text
Wallet::withdraw::scope_3::120-131
Wallet::<state>::balances::20-44
```

Avoid the following representation.

```text
symbol_id = variable_name
```

Consider the declarations below.

```solidity
function f(uint amount) { ... }
function g(uint amount) { ... }
```

The two occurrences of `amount` refer to distinct variables.

---

## 3.2 `access_extractor.py`

Responsibilities

Extract the following sets for each statement node in the graph.

```text
DEF(node)
USE(node)
```

Suggested data structure

```python
@dataclass
class VariableAccess:
    symbol_id: str
    name: str
    access_kind: str      # "DEF" / "USE" / "READWRITE"
    variable_kind: str    # local / parameter / return / state
    source_span: tuple
    expression_kind: str
    storage_path: str | None
```

Store the following information on each node.

```python
node.defs: list[VariableAccess]
node.uses: list[VariableAccess]
```

---

## 3.3 `reaching_definitions.py`

Responsibilities

For each function CFG, determine

```text
which DEF sites may reach each USE site.
```

Inputs

```text
Function CFG
+
DEF and USE sets for each node
```

Output

```text
ReachingDefinitionResult
```

We recommend the following design.

```python
reaching_in[node_id][symbol_id]  -> set[definition_id]
reaching_out[node_id][symbol_id] -> set[definition_id]
```

---

## 3.4 `ddg_builder.py`

Responsibilities

Use reaching definitions to construct the following edges.

```text
DEF statement ──def_use──> USE statement
```

Optionally add the following reverse edges.

```text
USE statement ──reverse_def_use──> DEF statement
```

Reverse edges support bidirectional GNN message passing only.

```text
reverse_def_use ≠ program data flow
```

---

# 4. Proposed graph data structures

## 4.1 Node

Retain the MANDO-LLM node identities. The DDG requires no dedicated nodes.

The following analysis fields are optional.

```python
@dataclass
class ProgramNode:
    node_id: str
    node_type: str
    code: str

    start_line: int
    end_line: int

    start_byte: int
    end_byte: int

    contract_name: str | None
    function_name: str | None

    defs: list
    uses: list
```

Implementation note

```text
Use defs and uses only for graph construction and debugging.
```

In the first version, keep these fields separate from the 512-dimensional node features.

This design allows the following comparison

```text
Baseline vs +DDG
```

to isolate the effect of graph structure.

---

## 4.2 Edge

Use a consistent representation.

```python
@dataclass
class ProgramEdge:
    src: str
    dst: str
    edge_type: str

    # Additional attributes for debugging and interpretation
    symbol_id: str | None = None
    variable_kind: str | None = None
    confidence: str | None = None
```

Edge types in the first version

```text
Original MANDO-LLM edge types
+
def_use
```

Optional relation

```text
reverse_def_use
```

---

## 4.3 Variable names as edge types

Incorrect representation

```text
def_use_amount
def_use_balance
def_use_owner
```

Correct representation

```text
edge_type = def_use
edge.symbol_id = ...
```

Encoding each variable name as a distinct edge type would cause the number of meta-relations to grow with the vocabulary of names.

---

# 5. Rules for identifying definitions and uses

The first version should cover the following core Solidity expressions.

---

## 5.1 Simple assignment

```solidity
x = y;
```

```text
DEF = {x}
USE = {y}
```

---

## 5.2 Binary expression

```solidity
x = y + z;
```

```text
DEF = {x}
USE = {y, z}
```

---

## 5.3 Compound assignment

```solidity
x += y;
```

Required sets

```text
DEF = {x}
USE = {x, y}
```

The following interpretation is incomplete

```text
DEF = {x}
USE = {y}
```

because a compound assignment reads the previous value of `x`.

---

## 5.4 Increment and decrement

```solidity
x++;
--x;
```

```text
DEF = {x}
USE = {x}
```

---

## 5.5 Conditional expressions

```solidity
if (balance > amount)
```

```text
USE = {balance, amount}
DEF = {}
```

---

## 5.6 require / assert

```solidity
require(owner == msg.sender);
```

```text
USE = {owner, msg.sender}
```

The following values

```text
msg.sender
block.timestamp
msg.value
tx.origin
```

should be treated as built-in or source symbols, distinct from ordinary local variables.

One possible set of fixed symbols is

```text
BUILTIN::msg.sender
BUILTIN::msg.value
BUILTIN::block.timestamp
BUILTIN::tx.origin
```

---

## 5.7 Function parameters

```solidity
function withdraw(uint amount) public {
```

Model function entry as follows.

```text
DEF amount
```

Two implementation options are available.

### Option A. Parameter nodes as definition sites

Reuse existing parameter nodes when available.

### Option B. Entry definitions on FUNCTION_DEFINITION

If the graph lacks separate parameter nodes, use the function-entry node as the origin of parameter definitions.

Prefer existing nodes in the first version.

---

## 5.8 Return values

```solidity
uint x = foo();
```

At the caller

```text
DEF = {x}
```

Precise propagation of the return value from inside `foo()` requires

```text
Interprocedural Data Flow
```

This extension can be deferred beyond the first version.

---

# 6. Modeling reads and writes of state variables

State access is one of the most important and error-prone aspects of a Solidity DDG.

---

## 6.1 Simple state variables

```solidity
uint public total;

function f() {
    uint x = total;
}
```

For `total`, the relevant events are

```text
USE state::total
```

---

## 6.2 Writes to state variables

```solidity
total = x;
```

```text
DEF state::total
USE x
```

---

## 6.3 Mapping

```solidity
balances[msg.sender] = amount;
```

The following representation loses information.

```text
DEF balances
USE amount
```

Suggested internal representation

```text
storage_path =
    balances[index=msg.sender]
```

The statement has the following effects.

```text
DEF balances[msg.sender]
USE msg.sender
USE amount
```

Implementation note

```text
Computing the storage location requires a read of msg.sender.
```

The following write

```text
balances[msg.sender] = amount
```

does not ordinarily read the previous value of `balances[msg.sender]`.

---

## 6.4 Compound updates to mappings

```solidity
balances[msg.sender] -= amount;
```

The required events are

```text
USE balances[msg.sender]
USE msg.sender
USE amount

DEF balances[msg.sender]
```

---

## 6.5 Matching state locations in the first version

Use a graded classification.

### EXACT

```text
balances[msg.sender]
↔
balances[msg.sender]
```

These accesses can be treated as referring to the same location.

### POSSIBLE_ALIAS

```text
balances[user]
↔
balances[msg.sender]
```

If the analysis cannot establish `user == msg.sender`, apply the following constraint.

```text
Do not classify the two locations as an exact match.
```

The initial implementation may

```text
omit the exact def_use edge
```

or retain the following annotation

```text
may_alias
```

for a subsequent extension.

### UNKNOWN

For complex storage pointers, assembly, `delegatecall` and similar cases, use the following status.

```text
Mark the access as unknown.
```

Phase I must not impose an exact dependency on an unresolved access.

---

# 7. Reaching Definitions

## 7.1 Why matching variable names is insufficient

Consider the following example.

```solidity
uint x = a;      // S1
x = b;           // S2
uint y = x;      // S3
```

Incorrect representation

```text
S1 → S3
S2 → S3
```

Under normal sequential execution

```text
the definition at S2 kills the definition at S1.
```

The resulting dependency is

```text
S2 ──def_use──> S3
```

---

## 7.2 Transfer equations

For CFG node \(n\), the equations are

\[
IN[n] = \bigcup_{p\in Pred(n)} OUT[p]
\]

\[
OUT[n] = GEN[n] \cup (IN[n] - KILL[n])
\]

The two local sets are

```text
GEN[n]  = definitions generated at this node
KILL[n] = earlier definitions superseded by this node
```

---

## 7.3 Definition ID

We recommend the following design.

```python
Definition(
    def_id=f"{node_id}:{symbol_id}",
    node_id=node_id,
    symbol_id=symbol_id
)
```

---

## 7.4 Worklist algorithm

Pseudocode

```python
def reaching_definitions(cfg, defs_by_node):
    IN = {n: set() for n in cfg.nodes}
    OUT = {n: set() for n in cfg.nodes}

    worklist = list(cfg.nodes)

    while worklist:
        n = worklist.pop()

        new_in = union(OUT[p] for p in cfg.predecessors(n))

        killed_symbols = {
            d.symbol_id
            for d in defs_by_node[n]
        }

        survived = {
            d for d in new_in
            if d.symbol_id not in killed_symbols
        }

        gen = set(defs_by_node[n])

        new_out = survived | gen

        if new_in != IN[n] or new_out != OUT[n]:
            IN[n] = new_in
            OUT[n] = new_out

            for succ in cfg.successors(n):
                worklist.append(succ)

    return IN, OUT
```

---

## 7.5 Branches

```solidity
if (c) {
    x = a;  // S1
} else {
    x = b;  // S2
}

use(x);     // S3
```

Correct representation

```text
S1 ──def_use──> S3
S2 ──def_use──> S3
```

Both definitions may reach the use.

---

## 7.6 Loops

Compute a fixed point.

```solidity
while (...) {
    x = x + 1;
}
```

A single traversal of the CFG is insufficient.

---

# 8. Constructing DDG edges

For each use at node `u`, apply the following procedure.

```python
for use in uses[u]:
    candidates = reaching_in[u]

    matching_defs = [
        d for d in candidates
        if same_symbol(d.symbol_id, use.symbol_id)
    ]

    for d in matching_defs:
        add_edge(
            src=d.node_id,
            dst=u,
            edge_type="def_use",
            symbol_id=use.symbol_id
        )
```

---

## 8.1 Only the forward relation is recommended initially

```text
def_use
```

---

## 8.2 Optional relation for the second ablation

```text
reverse_def_use
```

The resulting directions are

```text
DEF ──def_use─────────> USE
USE ──reverse_def_use─> DEF
```

Interpretation

> `reverse_def_use` carries HGT messages. It does not describe the direction of value flow in the program.

---

# 9. Integration with meta-relations

Original MANDO-LLM schema

```text
meta-relation =
<source node type, edge type, target node type>
```

The DDG automatically introduces combinations such as

```text
<NEW_VARIABLE, def_use, EXPRESSION>
<EXPRESSION,   def_use, IF>
<EXPRESSION,   def_use, EXPRESSION>
<RETURN,       def_use, EXPRESSION>
```

The actual combinations depend on the node types in the implementation.

There is no need to enumerate the new meta-relations manually.

Suggested procedure

```python
for edge in graph.edges:
    relation = (
        node_type[edge.src],
        edge.edge_type,
        node_type[edge.dst]
    )

    meta_relation_set.add(relation)
```

---

# 10. Interface with the node feature extractor

In Phase I, apply the following constraint.

```text
Leave the extractor unchanged.
```

Retain the following components.

```text
Node source snippet
      ↓
LLM tokenizer
      ↓
512-d node feature
```

Rationale

If Phase I simultaneously changes

```text
+ DDG
+ Code Encoder
+ Static Attributes
```

an observed improvement cannot distinguish

```text
the effect of the DDG
from that of the new node semantics.
```

The controlled comparison is therefore

```text
Experiment 1 = only change graph edges.
```

---

# 11. Integration with the HGT

The HGT continues to receive the following inputs.

```text
Node Features
+
Node Types
+
Meta Relations
```

The only change concerns the following input.

```text
Meta Relations
```

Its vocabulary now includes combinations involving

```text
def_use
```

Each such combination is a canonical relation triple.

---

## 11.1 Components held fixed in the first version

```text
Heterogeneous Mutual Attention
Heterogeneous Message Passing
Target-Specific Heterogeneous Message Aggregation
```

---

## 11.2 Changes in HGT parameters

New relations may increase the number of

```text
relation-specific parameters
```

associated with the model.

Report the following quantities in each experiment.

```text
#nodes
#edges
#edge types
#meta relations
#model parameters
training time
GPU memory
```

These measurements help assess whether increased parameter count could explain an apparent performance gain.

---

# 12. Two-Phase Detector

Phase I preserves both detection stages.

```text
Phase 1:
Graph / contract classification

Phase 2:
Node / line classification
```

Required invariant

```text
Adding DDG edges preserves node_id and the source-line mapping.
```

Rebuilding the graph must preserve the following correspondence.

```text
label ↔ node
```

Check this alignment explicitly.

---

# 13. Scope of Phase I

## Required support

```text
✓ local variable
✓ function parameter
✓ simple assignment
✓ compound assignment
✓ ++ / --
✓ condition expression
✓ require/assert use
✓ builtin values
✓ branch reaching definitions
✓ loop fixpoint
✓ simple state variable read/write
✓ common mapping access
```

---

## Extensions that may be deferred to Phase II

```text
△ internal-call argument → parameter
△ return value → caller
△ cross-function state dependency
△ function summary
△ struct field-sensitive storage
△ array index-sensitive location
```

---

## Capabilities outside the proposed Phase I claims

```text
✗ full cross-contract dataflow
✗ delegatecall precise storage semantics
✗ arbitrary inline assembly
✗ precise dynamic dispatch
✗ transaction-order dataflow
✗ callback / reentrancy exploitability
```

These capabilities belong to later extensions.

---

# 14. Future support for internal calls

Consider the following example.

```solidity
function f(uint a) {
    uint x = g(a);
}

function g(uint p) returns (uint) {
    return p + 1;
}
```

A later version could establish the following flow.

```text
caller a
   ↓
callee parameter p
   ↓
return expression
   ↓
caller x
```

Avoid indiscriminate all-to-all connections between

```text
all variables in f
```

and

```text
all variables in g
```

Use the call semantics to determine the correspondence.

---

## 14.1 Function Summary

We recommend the following design.

```python
FunctionSummary(
    parameter_to_return,
    parameter_to_state_write,
    state_read_to_return,
    state_reads,
    state_writes
)
```

Consider the following example.

```text
g:
parameter p → return
```

Instantiate the summary at each concrete call site.

---

# 15. Interprocedural state dependencies and their interpretation

Consider the following example.

```solidity
function deposit(uint x) {
    balance = x;
}

function withdraw() {
    send(balance);
}
```

At the level of the contract, there is a potential relationship

```text
deposit.state_write(balance)
        ↓
withdraw.state_read(balance)
```

The two accesses often occur in

```text
different transactions.
```

This relationship falls outside ordinary intraprocedural reaching-definitions analysis.

Use the following relation name

```text
state_dependency
```

and keep it separate from

```text
def_use
```

Preserve the distinction between the relation types.

```text
def_use            # Intraprocedural definition–use relation established by analysis
state_dependency   # Potential state dependency across functions
```

This distinction is critical to subsequent research.

---

# 16. Logging and interpretability

Suggested per-file output for each `.sol` file

```json
{
  "contract": "Wallet",
  "function": "withdraw",
  "nodes": 35,
  "cfg_edges": 39,
  "call_edges": 4,
  "ddg_edges": 12,
  "unresolved_symbols": 2,
  "unknown_storage_accesses": 1
}
```

Example debug output

```text
[DDG]
S12 --amount--> S18
S18 --success--> S19
```

Suggested diagnostic options

```text
--dump-ddg
--dump-def-use
--dump-symbol-table
```

These options facilitate manual verification.

---

# 17. DDG correctness tests

Verify the graph construction procedure before training.

---

## Test 1. Simple definition and use

```solidity
function f(uint a) public {
    uint x = a;
    uint y = x;
}
```

Expected result

```text
param(a) → x=a
x=a      → y=x
```

---

## Test 2. Overwritten definition

```solidity
function f(uint a, uint b) public {
    uint x = a;
    x = b;
    uint y = x;
}
```

Expected result

```text
x=b → y=x
```

Exclude the following edge.

```text
x=a → y=x
```

---

## Test 3. Branch join

```solidity
if (flag) {
    x = a;
} else {
    x = b;
}

use(x);
```

Both edges are expected.

```text
x=a → use(x)
x=b → use(x)
```

---

## Test 4. Compound assignment

```solidity
x += amount;
```

Expected result

```text
USE x
USE amount
DEF x
```

---

## Test 5. mapping read

```solidity
uint x = balances[msg.sender];
```

Expected result

```text
USE balances[msg.sender]
USE msg.sender
DEF x
```

---

## Test 6. mapping write

```solidity
balances[msg.sender] = amount;
```

Expected result

```text
USE msg.sender
USE amount
DEF balances[msg.sender]
```

---

## Test 7. mapping compound update

```solidity
balances[msg.sender] -= amount;
```

Expected result

```text
USE balances[msg.sender]
USE msg.sender
USE amount
DEF balances[msg.sender]
```

---

## Test 8. Shadowing

```solidity
uint x;

function f() {
    uint x;
}
```

The two declarations of `x` must have distinct values of

```text
symbol_id
```

Verify this distinction during symbol resolution.

---

# 18. Potential relevance to seven vulnerability categories

The current tasks cover seven categories.

```text
Access Control
Arithmetic
Denial of Service
Front Running
Reentrancy
Time Manipulation
Unchecked Low-Level Calls
```

The DDG describes general program dependencies without encoding vulnerability-specific rules.

---

## 18.1 Access Control

The following relationships may be informative.

```text
msg.sender
    ↓
authorization condition
    ↓
sensitive state operation
```

Limitation

```text
A DDG alone cannot establish the correctness of an authorization check.
```

---

## 18.2 Arithmetic

The following relationships may be informative.

```text
input
 ↓
arithmetic expression
 ↓
state update
```

Limitation

```text
A DDG does not establish whether overflow, precision loss or type-range violations occur.
```

---

## 18.3 Denial of Service

The following relationships may be informative.

```text
external-call result
 ↓
condition/revert
```

Another relevant source of information is

```text
loop bound source
```

Limitation

```text
Gas consumption and resource usage require additional representations.
```

---

## 18.4 Front Running

The following relationships may be informative.

```text
user input / state
 ↓
price/output
```

However, the following property

```text
transaction ordering
```

lies beyond the full expressive scope of an ordinary intraprocedural DDG.

---

## 18.5 Reentrancy

The following relationships may be informative.

```text
state read → transfer amount
external-call result → require
```

Propagation of critical state values may also be relevant.

The following properties

```text
callback reachability
state write ordering
reentrancy guard
exploitability
```

cannot be established from the DDG alone.

---

## 18.6 Time Manipulation

The DDG is particularly useful for examining the following flow.

```text
block.timestamp
      ↓
condition / arithmetic
      ↓
sensitive operation
```

---

## 18.7 Unchecked Low-Level Calls

The following sequence can be represented.

```text
call()
 ↓
success
 ↓
require / if
```

Limitation

```text
Use of a return value
≠
Correct validation of that return value
```

The model remains responsible for classification.

---

# 19. Experimental design

Use controlled experiments.

---

## E0. Original MANDO-LLM

```text
CFG + CG
```

---

## E1. + DDG

```text
CFG + CG + def_use
```

E1 is the primary experimental condition.

---

## E2. + Bidirectional DDG

```text
CFG + CG
+ def_use
+ reverse_def_use
```

This ablation evaluates the contribution of reverse message passing.

---

## E3. + Interprocedural Summary

Proposed extension

```text
CFG + CG + DDG
+ internal-call summary
```

---

## Negative Control

Add the following control edges.

```text
A comparable number of random edges without semantic information
```

Test the following hypothesis.

> An increase in graph density and shorter message-passing distances alone cannot explain the observed gain.

The random-edge control should meet three requirements.

```text
Fix the random seed.
Match the order of magnitude of the added edge count.
Match the node degree distribution as closely as possible.
```

---

# 20. Experimental controls

Hold the following variables fixed when comparing E0 and E1.

```text
same dataset split
same random seed set
same tokenizer
same 512-d feature
same hidden dimension
same HGT layers
same attention heads
same optimizer
same learning rate policy
same batch construction
same early stopping
```

Avoid concurrent changes to the following components.

```text
tokenizer
encoder
pooling
HGT depth
graph readout
```

---

# 21. Evaluation metrics

Model performance

```text
Contract-level:
- Buggy-F1
- Macro-F1
- Precision
- Recall

Line-level:
- Buggy-F1
- Macro-F1
- Precision
- Recall
```

DDG construction quality

```text
- DDG edge precision (manual review of a sample)
- unresolved symbol ratio
- unknown storage ratio
- graph construction success rate
- graph generation time
- edges/contract
- relation count
- peak memory
```

Training cost

```text
- parameters
- training time / epoch
- GPU memory
```

---

# 22. Implementation phases

## Phase A. Understand the original graph structure

Establish the following details.

```text
[ ] Node data structure
[ ] Rules for generating node_id
[ ] CFG edge types
[ ] CG edge types
[ ] HCG fusion procedure
[ ] Point at which meta-relations are extracted
[ ] Alignment of node features with node_id
[ ] Mapping from line labels to nodes
```

Scope restriction for this phase

```text
Defer DDG implementation.
```

---

## Phase B. Symbol + DEF/USE

Implement the following components.

```text
[ ] symbol table
[ ] scope resolution
[ ] local variable
[ ] parameter
[ ] state variable
[ ] builtin source
[ ] DEF extraction
[ ] USE extraction
```

All unit tests must pass.

---

## Phase C. Reaching Definitions

Implement the following components.

```text
[ ] GEN
[ ] KILL
[ ] IN
[ ] OUT
[ ] branch merge
[ ] loop fixpoint
```

---

## Phase D. DDG Builder

Implement the following components.

```text
[ ] def_use edge
[ ] edge deduplication
[ ] graph statistics
[ ] dump/debug interface
```

---

## Phase E. HCG+ integration

Verify the following conditions.

```text
[ ] The node count remains essentially unchanged from baseline.
[ ] Source mappings remain unchanged.
[ ] The DDG adds edges only.
[ ] The meta-relation vocabulary expands automatically.
[ ] The HGT trains successfully.
```

---

## Phase F. E0 vs E1

Start with the following comparison only.

```text
Baseline
vs
Baseline + DDG
```

If gains are inconsistent

```text
examine the quality of the DDG first.
```

Adding more complex modules immediately could obscure the cause.

---

# 23. Proposed interfaces

## 23.1 DDG Builder

```python
class DDGBuilder:

    def __init__(self, ast, cfg, graph_nodes):
        self.ast = ast
        self.cfg = cfg
        self.graph_nodes = graph_nodes

    def build_symbol_table(self):
        ...

    def extract_accesses(self):
        ...

    def compute_reaching_definitions(self):
        ...

    def build_edges(self):
        ...

    def build(self):
        self.build_symbol_table()
        self.extract_accesses()
        self.compute_reaching_definitions()
        return self.build_edges()
```

---

## 23.2 Graph generator interface

Original interface

```python
hcg = build_hcg(source)
```

Proposed replacement

```python
hcg = build_hcg(source)

if config.use_ddg:
    ddg_edges = DDGBuilder(
        ast=ast,
        cfg=cfg,
        graph_nodes=hcg.nodes
    ).build()

    hcg.add_edges(ddg_edges)
```

Then perform the following steps.

```python
meta_relations = extract_meta_relations(hcg)
node_features = extract_node_features(hcg)
```

Required order

```text
DDG
must be constructed before the
Meta Relations Extractor
runs.
```

---

# 24. Configuration

We recommend the following design.

```yaml
graph:
  use_cfg: true
  use_cg: true
  use_ddg: true

ddg:
  add_reverse_edge: false
  support_state_variables: true
  support_mapping: true
  enable_internal_call_summary: false

debug:
  dump_symbol_table: false
  dump_def_use: false
  dump_ddg: false
```

The configuration supports the following ablations.

```bash
--use-ddg
--no-use-ddg
--ddg-reverse
```

---

# 25. Caching

Decouple DDG construction from training.

Suggested cache contents

```text
graphs/
  contract_x/
    nodes.json
    cfg_edges.json
    cg_edges.json
    ddg_edges.json
    meta_relations.json
```

Alternatively, use the existing graph serialization format.

Avoid repeating the following operations in every epoch.

```text
AST → DDG
```

---

# 26. Version compatibility

This design continues to use

```text
Tree-sitter
```

One objective is to preserve the following property wherever possible.

```text
compiler-independent
```

An important distinction applies.

> Tree-sitter supplies a syntax tree. This project adds static analyses for symbol binding, scope resolution, definitions and uses, and reaching definitions.

The implementation must distinguish

```text
Tree-sitter parse
```

from

```text
complete semantic analysis
```

---

# 27. Error handling and conservative analysis

When static analysis is inconclusive, apply the following principle.

```text
prefer UNKNOWN
over incorrect edge
```

We recommend the following design.

```python
enum AnalysisStatus:
    EXACT
    MAY_ALIAS
    UNKNOWN
```

Policy for the initial version

```text
EXACT      → add a def_use edge
MAY_ALIAS  → record the observation but exclude it from the exact DDG
UNKNOWN    → record the observation and omit the edge
```

A later ablation may evaluate

```text
EXACT only
vs
EXACT + MAY_ALIAS
```

---

# 28. Key safeguards against incorrect edges

## Rule 1

Avoid the following inference.

```text
Matching variable names → add an edge
```

Require both conditions.

```text
Same declaration or symbol
+
reaching definition
```

---

## Rule 2

Avoid the following inference.

```text
Reads and writes refer to the same state variable
=
def_use
```

Verify the following condition.

```text
The definition actually reaches the use.
```

---

## Rule 3

Exclude the following edge type

```text
CFG reverse edge
```

from reaching-definitions analysis.

Restrict the analysis to

```text
CFG edges in the direction of execution.
```

---

## Rule 4

Do not interpret

```text
reverse_def_use
```

as actual data flow.

Its sole function is to provide a

```text
GNN reverse message edge.
```

---

## Rule 5

Avoid combining all of the following changes in the first version.

```text
+DDG
+Encoder
+Security Features
+New HGT
```

First evaluate the following change in isolation.

```text
+DDG alone.
```

---

# 29. Interfaces for future extensions

If Phase I demonstrates a benefit, the following extensions merit investigation.

## 29.1 Dependency-Aware Node Semantics

Extend the representation from

```text
Encoding the node snippet alone
```

to

```text
node
+
DDG predecessor context
+
DDG successor context
```

For example

```text
Backward Data Slice
→ Code Encoder
→ contextual node embedding
```

---

## 29.2 Function Summary

Support the following interprocedural relations.

```text
parameter → return
parameter → state write
state read → return
```

---

## 29.3 Dependency Path Modeling

Extend the analysis beyond direct edges such as

```text
A → B → C
```

by applying the following procedure to selected dependence paths.

```text
path encoding
```

Implementation note

```text
Avoid adding the entire transitive closure.
```

---

## 29.4 Vulnerability-Aware Relation Selection

A subsequent study could investigate

```text
which DDG, CFG and CG meta-relations
contribute most to each vulnerability category.
```

Phase I should avoid handcrafting seven separate sets of vulnerability rules.

---

# 30. Recommended scope of the first version

Limit the initial version to the following components.

```text
Graph:
CFG + CG + intra-procedural DDG

Nodes:
Retain the original MANDO-LLM nodes.

New Edge:
def_use

Optional Ablation:
reverse_def_use

Analysis:
Tree-sitter AST
+ scope resolution
+ DEF/USE
+ reaching definitions

Node Feature:
Retain the original 512-dimensional tokenizer features.

GNN:
Retain the original HGT.

Detection:
Retain contract-level and line-level detection.
```

In compact form,

\[
\boxed{
MANDO\text{-}LLM
+
Statement\text{-}Aligned\ Data\ Dependency
}
\]

---

# 31. Minimum viable implementation (MVP)

For an initial end-to-end implementation, follow these steps.

### Step 1

Limit support to

```text
local variables
parameters
simple assignment
compound assignment
if / require expressions
```

### Step 2

Construct the following relation.

```text
intra-function def_use
```

### Step 3

Integrate it into the HCG.

### Step 4

Verify the following conditions.

```text
meta relation extractor
```

The system must recognize the following relation.

```text
(source_type, def_use, target_type)
```

### Step 5

Run the following comparison.

```text
Baseline vs +DDG
```

### Step 6

Introduce the following extensions only after confirming an improvement.

```text
state variables
mapping
internal-call summary
```

This sequence minimizes implementation risk.

---

# 32. Implementation checklist

## Graph construction

```text
[ ] The original CFG can be generated.
[ ] The original CG can be generated.
[ ] The original HCG can be generated.
[ ] The mapping between node_id and source code is stable.
```

## DDG

```text
[ ] symbol table
[ ] scope
[ ] DEF/USE
[ ] reaching definitions
[ ] branch
[ ] loop
[ ] shadowing
[ ] state read/write
[ ] mapping
[ ] def_use
```

## Integration

```text
[ ] Extract meta-relations after adding the DDG to the HCG.
[ ] Preserve tokenizer features.
[ ] Preserve HGT input dimensions.
[ ] Preserve node labels.
[ ] Preserve contract labels.
```

## Experiments

```text
[ ] E0 baseline
[ ] E1 +DDG
[ ] E2 +reverse DDG
[ ] negative control
[ ] Fix the data splits.
[ ] Fix the tokenizer.
[ ] Fix HGT hyperparameters.
```

## Quality

```text
[ ] Inspect the DDG manually.
[ ] unresolved ratio
[ ] unknown storage ratio
[ ] graph-size increase
[ ] training cost
[ ] Report results by vulnerability category.
```

---

# 33. Implementation principle

> **First establish the DDG as a reliable, interpretable relation within the original MANDO-LLM heterogeneous graph. Its contribution should be measurable in isolation through ablation. The existing HGT can then learn jointly from CFG, CG and DDG relations without a separate DDG model.**

