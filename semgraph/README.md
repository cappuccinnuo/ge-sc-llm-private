# semgraph — failure-aware semantic layer on MANDO-HGT's graph

`semgraph` adds program-dependence edges to the heterogeneous graph that `mandohgt`
rebuilds with MANDO-HGT's own generator. The nodes, node types, labels and upstream
edges stay exactly as built. The new edges are computed under Solidity's failure
semantics: `require`, `assert`, `revert`, `throw`, failing external calls, checked
arithmetic, division, indexing and the rest abort the transaction. Every variant trains
with upstream's unchanged HGT models through `mandohgt`. All variants of an experiment
use the same recorded splits, so their results can be compared pairwise.

This is layer 1 of the A-HCG plan: the A-HCG components are to be integrated on top
of it later.

## Running it

In the `mando` conda env (or the `mandohgt` clone of it), after `python -m mandohgt
fetch` and `python -m mandohgt build --labels category`:

```bash
python -m semgraph build --labels category        # facts + 5 variants x 7 categories x 2 levels
python -m semgraph audit --labels category        # gates: >= 99% matched, placebo triples
python -m semgraph check-batching --labels category --variants V0 V3 --batch-files 16
python -m semgraph train --labels category --variants V3 P V0 --repeat 5 --batch-files 16
python -m semgraph compare --labels category --batch-files 16 --baseline P  --variants V3   # primary
python -m semgraph compare --labels category --batch-files 16 --baseline V0 --variants V3   # secondary
python -m semgraph report --labels category --batch-files 16 --variants V0 V3 P
```

Options shared by `train`, `report`, `compare` and `check-batching`:

* `--split fixed` (default) or `grouped`: the recorded split protocol (see "Splits"). `grouped` is for Dataset B.
* `--batch-files N`: train and score in batches of N whole files. This gives the same result as one batch (see "File batching") and uses less memory.
* `--reflect upstream|directional`: how reverse edges are added (see "Edge direction").
* `--pooling authors|differentiable`: contract level only, as in `mandohgt`.
* `--readout all|aligned`: contract level only; `aligned` averages only V0's nodes, leaving the auxiliary nodes (REVERT, EXC_EXIT, STATE_VAR) out of the readout. With upstream's `authors` pooling the HGT layers do not train at contract level, so graph variants are compared with `differentiable` pooling.
* `--levels`, `--categories`, `--dataset`, `--epochs`, `--seed` and `--device` work as in `mandohgt`.

Every option combination is its own run directory (`<work>/runs/<id>/`), so runs with different settings are never mixed. V0 is mandohgt's graph on the same split. `--repeat 5` is the development setting; final runs use 20.

**B2R experiments** (`b2r_experiments.json`, since 2026-12-15). The B2R drivers (`b2r_line`, `b2r_contract`, `b2r_build`) and launchers (`docker/semgraph-b2r-line.sh`, `docker/semgraph-b2r-contract.sh`) train one named experiment, chosen with `SEMGRAPH_EXPERIMENT` (default `legacy`): its variants, seeds, capacity-probe variant, reflection, contract readout and folders. `legacy` is the published protocol, unchanged (V0/V3/P at line level, V0/V3 at contract level, upstream reflection). `stage1` is the comparison of `docs/semgraph_stage1_completion_plan.md`: V0, V2s, V3s, Ps, directional reflection, three seeds at line level, contract readout over V0's nodes, in its own folders (a results folder records its experiment and refuses another). Both launchers take `--4090` for the AutoDL runtime (chosen automatically on `train/b2r-contract-4090`).

## What is built

**Facts** (`extract/facts.py`). Slither 0.8.0 is run once per source file, with the compiler upstream's generator would pick. For each function and modifier it records:

* the statements and their CFG successors;
* resolved calls;
* failure points;
* catch clauses;
* the plain reads and writes of local and state variables (data dependence does not use Slither's SSA, see below).

Facts are cached per (file content, compiler) under `<work>/semgraph/facts/`.

**Matching** (`extract/matching.py`). Upstream writes each function's statements in ascending Slither node id. It adds one FUNCTION_NAME node per function, whose position in the list depends on a string hash. Statements are therefore matched to graph nodes per (file, contract, function), in order, with an exact check of node type, source lines and expression. Nothing is matched by similarity.

**Failure points** (`facts.FAILURE_KINDS`, from the Solidity specification):

* `require`/`assert`;
* `revert` and `throw` (unconditional);
* `external`: high-level calls to another contract (or `this.f()`) outside `try`. Library calls are not external calls: Slither's `LibraryCall` is a subclass of `HighLevelCall`, but an internal library function is compiled into the caller and a public one runs on the caller's storage, so a library call fails only if its body can (`callee`). Before facts v6 every library call was marked `external`;
* `transfer`;
* `create`;
* `checked_arith`: `+ - * **` in checked code, Solidity ≥ 0.8;
* `div_mod`: division or modulo by anything but a nonzero constant;
* `index`: array or bytes indexing;
* `enum_conv`;
* `callee`: a call to an internal or library function that can fail.

`callee` is computed as a fixpoint. Modifier invocations are not counted as `callee`; the modifier's own failure points are part of the stitched unit. Low-level `call` and `send` return a status instead of reverting, so they are not failure points; the audit counts them as `swallowed_calls`.

**Edges** (`layers/`):

| type | layer | from → to |
|---|---|---|
| `call` | ICFG | calling statement → callee entry (internal, library, high-level calls with a body) |
| `ret` | ICFG | callee normal exits → statements after the call |
| `mod_enter` | ICFG | modifier invocation → modifier entry |
| `placeholder` | ICFG | modifier `_` → what runs there (next modifier or the body) |
| `mod_exit` | ICFG | exits of what ran at `_` → statements after `_` |
| `cdep` | CDG | classic control dependence (post-dominance, one EXIT; Ferrante et al. 1987), including entry → every statement that runs whenever the function runs |
| `cdep_abort` | failure | control dependences that exist only when failure is modelled |
| `ddep` | DFG | definition → use within a function (reaching definitions over local and state variables, see below) |
| `param` | DFG | argument definition (or the call itself) → callee's uses of the parameter; caller's state-variable definition → callee's reads of the value it was entered with |
| `retval` | DFG | callee return statements, and definitions of named return variables that reach a normal exit → the caller's statement using the result (or the readers of the variable it is assigned to); callee's state-variable writes left at its exits → caller's later reads |
| `abort` | failure | failure point → the file's REVERT node |
| `catch` | failure | try statement → its catch clauses (not the success clause) |

How the control dependences are computed:

* The unit is a function with its modifiers stitched in, plus every modifier on its own. Calls are not inlined; a call to a callee that can fail is itself a failure point.
* The failure-aware CDG adds a branch to REVERT at every failure point. Unconditional failure points (`revert`, `throw`) lose their normal successors. EXIT and REVERT both lead to END, and post-dominance is computed from END. This is the exception-aware construction of Sinha & Harrold (TSE 2000) applied to Solidity's failure model.
* `cdep` together with `cdep_abort` is the failure-aware CDG; `cdep` alone is the classic CDG.
* The entry branches to END (Ferrante et al.'s augmentation), so statements that always run depend on their entry. Together with the `call` edge to that entry, this is the interprocedural control dependence of a system dependence graph (Horwitz, Reps & Binkley 1990).

How local variables flow (`dependence.local_flow`):

* Data dependence does not use Slither's SSA. Its Phi placement is order-dependent: `is_used_later` (slithir/utils/ssa.py, the same in 0.8.0 and 0.11.6) explores the CFG from a Python set and stops at the first statement that touches the variable. So a Phi at a loop header is dropped whenever an element write inside the loop happens to be visited before a later read. Which one comes first depends on object addresses, so it changes between Python versions and builds. Example: `Post._combineMultiHash` (arithmetic/buggy_43.sol) keeps the Phi for `out` on Python 3.8 and loses it on 3.12.
* Instead, reaching definitions are computed over each function's CFG from the plain reads and writes Slither reports per statement.
* A whole write (`x = …`, a declaration, which also covers `uint x;` taking the default) kills earlier definitions. An element or member write (`a[i] = …`, `s.f = …`, `a.length = n` before Solidity 0.6, `a.push(x)`) adds a definition, also counts as a read, and kills nothing.
* Reading `a.length`, `a[i]`, `s.f` or `a.balance` writes nothing: SlithIR's `Length`, `Index`, `Member` and `Balance` only name a location (a reference variable), and only a later assignment into that reference is a write. Slither's own `state_variables_written` skips the same four operations. Facts v4 skipped only `Index` and `Member`, so a condition such as `if (multihash.length != 0)` counted as a partial write of `multihash`: it became a definition for later reads and the `param` source of later calls.
* The locals are numbered in source order (Slither returns them as a set), so the facts cache is the same on every extraction.
* Nothing flows past `revert`/`throw`.
* Arguments: the definitions of an argument variable that reach the call → the callee's reads of that parameter's entry value. An argument that is any other expression comes from the call statement itself.
* Results: return statements, and named return variables' definitions that reach a normal exit, → the call statement (or the readers of the variable the result is assigned to).
* On 60 Dataset A contracts across all 7 categories, the edges are identical on Python 3.8 and 3.12 and across hash seeds. The SSA-based build had 35,371 edges on that sample and this one has 36,614.

How state variables flow (`dependence.storage_edges`):

* Slither's SSA does not version state variables across internal calls. Its def-use would link a write before `f()` to a read after it even when `f` overwrites the value, and it misses the flow into and out of `f`. State variables are therefore left out of the SSA def-use.
* Instead, reaching definitions are computed over each function's stitched unit. A definition is a statement's write, the writes a callee leaves at its exits, or the value the unit was entered with. This is the system-dependence-graph treatment of globals as extra parameters.
* Only a value-type variable that is written whole kills earlier definitions: written by the statement itself, or by a callee on every path. Writes into mappings, arrays and structs never kill.
* Internal, library and `this.f()` calls share the caller's storage. Other external calls run on another contract's storage, so they carry no storage flow.
* Writes on a path that ends in `revert`/`throw` are rolled back and reach nothing.
* Callee summaries (what a callee reads on entry, what it leaves at its exits, what it always overwrites) are a fixpoint over the call graph, recursion included.
* Flow between transactions is not linked: a write in one public function reaching a read in another only through persistent storage is a different relation from a dependence within one execution. It is the one dependence kind the plan leaves out.

Example (`tests/semgraph/fixtures/probe_ip.sol`): in `deposit`, `total = a; bump(3); uint t = total;`. This gives `total = a` → `bump`'s `total = total + a` (`param`) and `bump`'s write → `t = total` (`retval`). There is no `total = a` → `t = total`, because `bump` always overwrites `total`.

Known limits:
* External calls whose target has no body in the file (interfaces, addresses, low-level calls) get no `call`/`ret` edges. A call to an interface function is still linked at function level (`external_call`, see the corrections).
* Writes through storage pointers passed to library functions (`self.x = …`) are not tracked; Slither does not report them as state-variable writes.
* Base constructors called implicitly (no arguments, no call in the source) have no call site to link.

**Corrections to upstream's graph** (`layers/corrections.py`, since 2026-12-15). Every variant keeps upstream's nodes and labels but corrects three defects of its edges and node types. V0 stays upstream's graph, as the baseline. Each defect was confirmed by building upstream's graphs with its own generators (Slither 0.8.0) for 111 Dataset A sources sampled from all seven categories (106 built):

| defect in upstream's graph | why | sample | correction |
|---|---|---|---|
| modifier bypass | Slither puts the modifier invocation in the function's CFG with the body as its successor; upstream keeps that `next` edge, so the body follows the guard's invocation directly | 814 of 814 modifier invocations | the `next` edge is removed wherever the modifier's body is stitched in (`mod_enter` → modifier → `_` → `placeholder` → body → `mod_exit`), exactly as the dependence layers already did |
| call graph at declaration level | upstream's call graph keeps one node per declared function (deduplicated by canonical name) and names a call's target after the caller's declaring contract; the CFG holds a copy of every function per contract, inherited ones included | 61 self-loops (`super.f()` → itself), 844 resolved calls with no call-graph edge (inherited copies), 876 colliding function labels, 2,951 of 6,744 function nodes never reached by the merge (left as FUNCTION_NAME) | upstream's call edges are replaced by edges between function copies from the same resolution as the statement-level `call` edges (Slither's: overrides, `super`, inherited copies) |
| library calls as external calls | Slither's `LibraryCall` is a `HighLevelCall`, and upstream types every library call `external_call` | 484 of 651 `external_call` edges go to library functions (36 more library calls are `internal_call`) | rebuilt edges are typed by the call's kind: `internal_call` (functions, modifiers), `library_call`, `external_call` (other contracts, `this.f()`, interfaces) |

Every function node gets the type upstream's merge gives the ones it reaches (`CONTRACT_FUNCTION`, `FALLBACK_FUNCTION` for fallback functions). After the corrections, on the same sample: no bypass edge is left, no call into a library is typed or marked external, and every statement-level `call` or `mod_enter` edge has its function-level edge between the same two function copies (3,055 of 3,055). The manifest and the audit of every variant record the counts (`corrections`). The variant V0c holds the corrections alone, so V0 → V0c measures them and V0c → V2 the dependence layer.

**Variants** (`layers/variants.py`). Every variant keeps upstream's nodes and labels and applies the corrections above. The variants with failure edges (V3, V3noDFG, P) add one unlabelled REVERT node per file, the target of `abort`. V1 and V2 have none (since 2026-12-05): their REVERT nodes had no edges, and upstream's HGT layer fails on a node type that receives no messages (`KeyError: 't'`), so V1 and V2 could not train. REVERT nodes are never scored and an unconnected node changes no other node's embedding, so all variants score the same nodes. REVERT and the auxiliary node types of later variants (`EXC_EXIT`, `STATE_VAR`; `mandohgt.config.AUXILIARY_NODE_TYPES`) are never scored, matched or targets. The B2R line driver's check that every variant scores V0's targets compares node id, file, source lines, labels and a type class in which upstream's three function node types count as one (`b2r_line.target_type`), because the corrections retype function nodes; any other change of type is a different target.

| variant | adds | role |
|---|---|---|
| V0 | nothing (mandohgt's graph, uncorrected) | baseline |
| V0c | the corrections only | effect of the corrections |
| V1 | ICFG | interprocedural control flow |
| V2 | V1 + `cdep` + DFG | standard dependence layer |
| V3 | V2 + `abort`, `catch`, `cdep_abort` | the method |
| V3noDFG | V3 − DFG | ablation |
| P | V2 + V3's failure edges rewired at random within each file, keeping each edge's source and target node types | placebo: same relation triples and edge counts as V3, no failure semantics |

V3 against P separates "failure semantics help" from "more relation types help". Upstream HGT averages over relation types (`cross_reducer='mean'`), so adding relations alone changes every node's aggregation. P has exactly V3's relation triples, and the audit checks this.

**Exception rule set v2** (`layers/exceptions.py`, since 2026-12-15; stage 1 of `docs/semgraph_stage1_completion_plan.md`). The analysis behind the stage-1 variants (V2s, V3s, Ps), which stage 3 assembles into graphs. The legacy variants above keep `icfg` and the failure layer of `dependence`; facts format v7 only adds fields they never read, and the legacy fields are identical to v6 on all fixtures and on the 106-file Dataset A sample.

* **Executable normal flow.** No normal successor after an unconditional failure (`revert`, `throw`, assembly `revert` / `invalid` at a block's top level), after a call to an internal, library or `this.f()` callee that never returns normally, or after a modifier invocation whose modifier never reaches `_`. A halting statement (Yul `return` / `stop`, `selfdestruct`) ends the whole call successfully and does not return to an internal caller. A try statement continues into its success clause when the callee may return and into its catch clauses when it may fail (both for external callees, which are never trusted, and for `new`); Slither's direct edge from a try statement to the statement after it is not executable.
* **Summaries** per function and modifier copy, as the least fixed point over the call graph: may return normally (through its modifiers), may fail outward, may halt, reaches `_`, completes (modifiers). An endless recursion neither returns nor fails.
* **Exceptional exits.** One exit per copy that may fail outward. `abort`: a reachable failure point → its own exit; `raise`: the exit of a callee or modifier that may fail → the calling statement or invocation (a try statement included, which then routes to its catch clauses through `catch`). A modifier's failure reaches the function through the invocation (failure kind `modifier`), without adding a guard to the stitched CDG. Low-level calls and `send` stay status results.
* **ICFG over executable flow.** `ret` leaves the callee's final normal exits, after the code that follows `_` in its modifiers, and reaches the executable continuation (a try statement's success clause only). A terminal `revert` is no longer a normal exit (20 such statements in the Dataset A sample were normal exits for the legacy ICFG).
* **Control dependence.** C is the classic CDG; A the failure-aware CDG over the executable stitched units. `cdep` = C ∩ A and `cdep_abort` = A ∖ C, so the two together are exactly A; C ∖ A (8,312 of 18,194 classic dependences in the sample) is not exported. `blocked_edges` lists Slither's CFG edges that are not executable (61 in the sample).
* **New failure facts** (`fail_extra`): `abi.decode`, Yul `invalid()`, text assembly with `revert` / `invalid` (top level: unconditional; inside if, switch, for or a function, or with old-style jumps: conditional). Yul `revert` is already a `revert` failure point, because Slither converts Yul blocks into statements.
* **Approximations:** calls within one statement are taken as a set; a modifier that returns before `_` is not a normal return of the function; failure while decoding a try call's return data is not modelled; an endless recursion's running out of gas is not modelled.

**Storage layer v2** (`layers/storage.py`, since 2026-12-15; stage 2 of the plan). What one transaction leaves for a later one; storage flow within a transaction stays as in `dependence`. Facts format v8 adds the storage declarations of every concrete contract (`state_variables`: contract, canonical name, lines, type class, constant, immutable, initialized; Slither 0.8.0 does not know `immutable`, so it is read from the declaration's text).

* **Locations.** One per contract copy and storage variable: a function copy of contract C reads and writes C's own slots, so a base contract's and a derived contract's copies of an inherited function use different locations. Constants and immutables are not slots. A `STATE_VAR` node exists only for a location with an edge.
* **Entries** are `public`, `external`, `fallback` and `receive` functions with a body. **Deployment** (constructors, including each contract's inherited constructor copies, and Slither's initializer functions) seeds values; its reads are not linked.
* **Reaching definitions** of each copy's slots over its executable stitched unit (rule set v2), with callee summaries for internal, library and `this.f()` calls, to a fixed point over the call graph. Value-type writes replace; element, member, push and storage-pointer writes add a definition (whole-variable locations).
* **Rollback.** A definition survives only when it reaches a final normal exit or a halt; definitions on paths that end in failure are rolled back, and a try statement's catch clauses start from the state before the call.
* `swrite`: statement → location, for a definition that may survive an entry or the deployment (in callees too). `sread`: location → statement, for a read of the value from before the transaction (earlier transaction, deployment or default) in an entry or its callees.
* A path through a location says that one statement **may** depend on another through storage; it does not establish equal mapping keys, transaction order or a re-entry path. Not tracked: writes through a library's storage parameters, other contracts' storage, the order of calls within one statement.
* On the 106-file Dataset A sample: 2,143 slots, 2,106 with an edge, 3,391 `swrite` and 4,578 `sread` edges, at most 56 edges at one location; converged in at most 4 rounds.

**Stage-1 variants** (`layers/variants.py`, `build.file_edges_v2`, since 2026-12-15; stage 3 of the plan). Built from rule set v2 and the storage layer; the legacy variants are built exactly as before (all 42 legacy graphs of the 106-file Dataset A sample, and the `probe_calls` digests frozen in `test_variants_v2.py`, are identical to `d3cb9003`).

| variant | edges added to upstream's corrected graph | auxiliary nodes |
|---|---|---|
| V2s | executable CFG (upstream's non-executable CFG edges removed) + ICFG + classic CDG (`cdep`) + DFG + `swrite`, `sread` | STATE_VAR |
| V3s | V2s with the failure-aware CDG (`cdep` = classic ∩ aware, `cdep_abort` = aware only) + `abort`, `raise`, `catch` | STATE_VAR, EXC_EXIT |
| Ps | V3s with `cdep_abort`, `abort`, `raise`, `catch` rewired inside their functions | same nodes as V3s |

* A variant holds only the auxiliary nodes incident to its own edges; none is isolated. Every variant scores V0's targets (the B2R line check passes for all seven sample categories).
* **Placebo Ps** (`placebo_v2`): each edge keeps one end (an `abort` edge its exit, the others their source) and its other end is drawn from the statements of the same node type in the same function or modifier copy, never the original end. Relation triples, edge counts, vertices and anchor degrees equal V3s's. A degree-preserving permutation across the file was tried first and rejected: it connected failure points to other functions' exits and raised 3-hop reach from 8.5% (V3s) to 18.6% of a file, a difference in locality rather than semantics. The local placebo reaches 9.2%. The legacy placebo P has the same problem against V3 (35.0% against 22.9%).
* **Structure audit** (`python -m semgraph audit-structure`, version `structure-audit-v1`): per set and variant, size and growth over V0, auxiliary nodes, isolated auxiliary nodes, STATE_VAR degree, edges, relation triples, node types without incoming messages after reflection, and reach (share of the file's nodes, auxiliary nodes included, within 1–3 hops of up to 20 seeded statement nodes per file, edges reflected). The reference for the sample is `reference/structure-A-sample.json`, with the sample's files and hashes.
* `audit` checks that each placebo has its reference variant's relation triples (P against V3, Ps against V3s, `PLACEBO_REFERENCE`) and that rule set v2 converged in every file.

Median reach over the seven sample sets (node level):

| variant | 1 hop | 2 hops | 3 hops |
|---|---|---|---|
| V0 | 0.7% | 1.2% | 1.8% |
| V2s | 1.3% | 3.9% | 8.6% |
| V3s | 1.2% | 3.9% | 8.5% |
| Ps | 1.2% | 4.3% | 9.2% |
| V3 (legacy, file-wide REVERT) | 1.5% | 5.4% | 22.9% |
| P (legacy) | 1.8% | 8.6% | 35.0% |

## Gates (Dataset A, category labels; cloud, 2026-12-02)

* **Matching: 100% in every set.** All 7 categories × 2 levels; 0 files without facts. For example, reentrancy line level matched 15,523/15,523 statements and contract level 26,084/26,084. The gate is ≥ 99%.
* **Placebo.** P has V3's relation triples in all 14 sets, for example 206 at reentrancy line level and 223 at contract level.
* **File batching equals the whole graph** (dropout off; reentrancy, batches of 8–16 files). The tolerance is 1e-4.

  | case | logits, max abs diff | gradients, max diff / largest gradient |
  |---|---|---|
  | V0, line level | ≤ 5e-7 | ≤ 7e-7 |
  | V0, contract level, both poolings | 3e-8 | ≤ 2e-6 |
  | V3 and P, line level (both reflections for V3) | ≤ 5e-7 | ≤ 1e-6 |
  | V3 and P, contract level, differentiable pooling, both reflections | ≤ 6e-8 | ≤ 4e-7 |

  The V3 and P contract-level checks ran on 50 of the 142 files (148 relation triples). The whole-graph reference pass, which is what batching avoids, needs more than this machine's 8 GB. The V3 rows were re-run after the 2026-12-02 evening rebuild.
* **Unit tests:** `tests/semgraph` (layers, matching, placebo, statistics).

Audit summary (`<work>/semgraph/A/category/audit/*.json`):

| set | files | failure points | statements whose controllers change | labelled statements whose controllers change |
|---|---|---|---|---|
| access_control, line | 57 | 4,191 | 3,331 / 7,101 | 1,166 / 5,927 |
| arithmetic, line | 60 | 3,350 | 4,489 / 9,896 | 2,018 / 9,672 |
| denial_of_service, line | 46 | 2,492 | 2,954 / 8,018 | 861 / 7,339 |
| front_running, line | 44 | 7,073 | 6,479 / 13,840 | 4,383 / 16,170 |
| reentrancy, line | 71 | 4,443 | 6,330 / 12,617 | 4,017 / 11,239 |
| time_manipulation, line | 50 | 3,172 | 3,871 / 10,683 | 1,535 / 9,406 |
| unchecked_low_level_calls, line | 95 | 4,749 | 3,919 / 9,767 | 56 / 5,415 |

"Statements with controllers" now counts entry dependences, so the totals are larger than in the first build; the statements whose controllers change are the same.

Failure points over all 14 sets, by kind:

| kind | count |
|---|---|
| require | 33,709 |
| callee | 18,166 |
| external | 12,638 |
| transfer | 12,406 |
| revert | 2,716 |
| index | 2,468 |
| div_mod | 1,935 |
| throw | 306 |
| create | 29 |
| enum_conv | 6 |
| checked_arith | 0 |

Dataset A has no Solidity ≥ 0.8 contracts, so `checked_arith` never occurs. Overflow semantics can only matter on Dataset B. Unchecked low-level calls barely change, as expected, because `call` and `send` do not revert.

## File batching

Files share no edges. Upstream HGT normalises per node (`edge_softmax(norm_by='dst')`, per-node LayerNorm), and `dgl.node_subgraph` keeps every relation type. The model run on the subgraph of some files therefore gives exactly those nodes' outputs of the whole-graph forward.

`mandohgt/batching.py`:

* Each batch's loss is its share of the epoch loss: the sum over its training nodes or contracts, divided by their total.
* Gradients accumulate over the batches.
* Adam and the one-cycle scheduler step once per epoch, as upstream's whole-graph step does.

Peak memory follows the batch size, not the dataset. `check-batching` is the gate and must pass on any new stack, including the 5080 port.

The memory cost of an HGT layer grows with (relation triples × nodes), because each triple projects all source nodes of its type. Measured on CPU in the first build (before entry and storage edges added relation types; see the 3050 table for current per-epoch costs), reentrancy, batches of 16 files, two repeats of two epochs at each level:

| variant | peak RSS | time per line-level epoch | time per contract-level epoch |
|---|---|---|---|
| V0 | 1.2 GB | 3.5 s | 8 s |
| V3 | 2.6 GB | 12 s | 22 s |

## Splits

`mandohgt/splits.py` draws splits once per (dataset, protocol, level, category, repeat) and stores them in `<work>/splits/`, seeded from those keys. Every result records the split's digest, and `compare` refuses to pair results whose digests differ.

* `fixed` follows upstream's rules: 70/30 per stratum at line level (Dataset A: SmartBugs-curated vs SolidiFI files), 70/30 at contract level.
* `grouped` (Dataset B) keeps files of the same DAppSCAN project, and files with identical text, on one side of the split. Projects share 65–74% of their nodes (imported code), so the `fixed` protocol would leak shared code into the test set.

## Statistics

`semgraph compare` (`analysis.py`) compares two variants per category on the same splits:

* the mean difference in buggy-class F1, with wins and losses;
* a two-sided Wilcoxon signed-rank test, Holm-corrected across the categories of a level;
* a pooled sign-flip permutation test over all category × repeat pairs;
* a Wilcoxon test over the seven per-category means.

With 5 repeats the smallest two-sided Wilcoxon p is 0.0625, so development runs show direction only. The final runs use 10 repeats (smallest p 0.002, 0.014 after Holm over 7 categories; 6 repeats could never reach significance in one category), and can be extended to 20 without losing the first 10. A "5 of 7 categories improved" count alone has a one-sided sign-test p of 0.23.

## Edge direction

Upstream's `reflect_graph` stores each edge's reverse under the same edge type. When the source and target node types are equal, both directions fall into one relation and the direction is lost. Most dependence edges join statement nodes of the same type, for example EXPRESSION → EXPRESSION.

`--reflect directional` stores reverses as `rev_<type>` instead. It applies to every variant alike, including V0, so it is a separate experimental factor. The default stays upstream's.

## Development runs on the RTX 3050 (Codex)

Everything above was verified in the cloud. On the 3050, only build the graphs and train. Do not re-run the gates other than `audit`, which only reads the local build. Use the `mandohgt` clone of the `mando` env.

Only three variants run: **V0** (original graph), **V3** (the method) and **P** (V3's relation types and edge counts, failure edges rewired at random). There are two tests:

* **V3 vs P** (primary): do the failure semantics help, beyond the added structure?
* **V3 vs V0** (secondary): does the layer improve on the original graph?

V1, V2 and V3noDFG stay buildable but are not run. Every variant must use the same `--split`, `--batch-files`, `--reflect` and `--pooling`, or `compare` cannot pair them.

```bash
git fetch origin && git checkout semgraph && git pull
conda activate mandohgt
python -m mandohgt build --labels category          # rebuilds Dataset A (same content each time)
python -m semgraph build --labels category          # about 10 min on 2 cores in the cloud
python -m semgraph audit --labels category          # must print "all audit gates passed"
python -m semgraph train --labels category --variants V3 P V0 --repeat 5 --batch-files 16 --device cuda:0
python -m semgraph report  --labels category --batch-files 16 --variants V0 V3 P --json semgraph_report.json
python -m semgraph compare --labels category --batch-files 16 --baseline P  --variants V3 --json compare_P.json
python -m semgraph compare --labels category --batch-files 16 --baseline V0 --variants V3 --json compare_V0.json
```

V3 runs first, so an out-of-memory error shows up before any other run is spent.

Push the results as earlier results were pushed: a branch `results/semgraph-dev-3050-<date>` holding `semgraph_report.json`, both `compare_*.json` files and `semgraph_train.log`. Add these at their work-folder paths (`git add -f`, since `data/` and `*.json` are ignored):
* `data/mandohgt/runs/*-fixed-*/run.json`;
* every `test_report.json` under those run directories;
* `data/mandohgt/splits/A/`.

The 5080's acceptance check G5 reads them from there (`docker/README.md`, section 7).

**Expected time on the 3050** (5 repeats, 7 categories, both levels; 20 repeats take 4×). Measured here: one epoch on this CPU per variant and category, batches of 16 files. Converted with the 3050's own faithful V0 runs (82 s per line-level run, 24 s per contract-level run):

| variant | relation types | line level, per run | contract level, per run |
|---|---|---|---|
| V0 | 104–126 | ~1.4 min | ~0.4 min |
| V3 | 302–384 | ~4.6 min | ~1.4 min |
| P | same as V3 | ~4.6 min | ~1.4 min |
| **5 repeats × 7 categories** | | **~6.2 h** | **~1.9 h** |

That is about 8 hours for the development runs and about 33 hours for the final 20 repeats. The conversion assumes the 3050 is as much faster than this CPU on V3 as it was on V0. The per-epoch times were measured on the 2026-12-02 graphs (328–400 relation types for V3); the current graphs have slightly fewer, so the table is an upper bound on that count. With about 3× V0's relation types, more GPU kernels per layer could still make V3 up to about 1.5× slower than shown. The first V3 runs print their training time; compare them with this table.

## Moving to another software stack (RTX 5080)

The 5080 trains in NVIDIA's DGL image (Python 3.12, PyTorch 2.x, DGL 2.x, networkx 3); the graphs are still built with Slither 0.8.0 on Python 3.8. Steps and gates: `docker/README.md`, section 7. The pieces:

* `mandohgt/compat.py` fills in what upstream's training code needs from newer libraries, only where missing (networkx 3 removed `read_gpickle`). Upstream code is unchanged.
* Every result records its software stack (Python, PyTorch, DGL, device, CUDA, TF32 state, compat patches). Continuing a category's repeats under another stack is refused, and so are earlier results that record no stack (trained before results recorded one, or copied from another machine): `train --adopt-stack` records the current stack for them, only on the machine and environment that trained them, and marks them `stack_adopted`. `compare` lists each side's stacks.
* `python -m semgraph crosscheck graphs` (G2) compares every trained graph (V0, V3, P; 7 categories × 2 levels) with `semgraph/reference/graphs-A-category.json`. Each file is hashed again and must match its own manifest.
* `python -m semgraph crosscheck export` (faithful stack) / `compare` (new stack) (G3). Four cases (V0 and V3, line level and contract level with differentiable pooling, reentrancy) are set to parameters drawn from generators seeded by parameter name, so no weights are stored. The check compares the logits of every scored node or contract and three fingerprints of every gradient (`semgraph/reference/fingerprint-*.json.gz`, 150 KB). A parameter without a gradient counts as a zero gradient: newer PyTorch/DGL return exact zeros where older ones return none (a node type without training nodes), and Adam leaves such a parameter unchanged either way.
* `semgraph compare --baseline-work` reads the baseline from another work folder, such as the 3050's results branch (G5). `semgraph equivalence` decides G5: equal within a margin (two one-sided tests; `docker/README.md`, section 7), not "no difference found".
* Node logits are stored in the order of the nodes' content, not their numbers, because upstream's generators number nodes differently on every build. The first version kept node order, and a rebuilt graph (as on the 5080) failed G3 at line level even though the content was identical. A graph renumbered at random now gives the same fingerprint (V0: 6e-7, V3: 1.2e-6).
* `semgraph compare --repeats N` pairs repeats 0..N-1 only, for variants trained with different repeat counts (V2 with 6 against V3 with 10): same splits and seeds, repeat by repeat.
* `semgraph compare` refuses incomplete comparisons: every category must have the same number of repeats on both sides. Pairing only what both sides happen to have would let an interrupted run, or an incomplete copy of the 3050's results, pass. `--allow-partial` is for looking at runs in progress. Result r of each side must be repeat r, with a recorded split digest equal to the other side's.
* `semgraph train --workers N` (`mandohgt/schedule.py`) trains paired runs on N processes sharing the GPU: every missing (run, category, repeat) is a task, each finished repeat is recorded under a file lock and kept in repeat order, and an interrupted run resumes with the repeats still missing. Results equal sequential training's because a repeat depends only on its configuration, graph, split and repeat number. `semgraph check-parallel` (G6) checks this on the machine.
* `docker/semgraph.sh accept|g5|final|publish` runs the 5080 stages from the host. In the cloud it ran end to end with a stand-in for the image (new stack on CPU; G1 needs the GPU and was skipped).

Checked in the cloud on 2026-12-03, Python 3.12.3 / PyTorch 2.2.1 / DGL 2.1.0 / networkx 3.7, CPU. This is the newest DGL with a Linux Python 3.12 wheel on PyPI, and the stack CI uses:

| Check | Result |
|---|---|
| G2 | 42/42 graphs equal the reference |
| G3, V0 line level | logits max difference 1.4e-6; gradients max relative difference 2.5e-7 |
| G3, V0 contract level | 5e-7; 1.2e-6 |
| G3, V3 line level | 1.7e-6; 8.4e-7 (facts v5 graphs) |
| G3, V3 contract level | 4e-7; 2.6e-7 (facts v5 graphs) |
| Batching check | line level V0 6e-7 / 7e-7, V3 (facts v5) 6.6e-7 / 1.5e-6; contract level V0 3e-8 / 1.5e-6 |
| Training | V3, both levels, 2 epochs |
| Stack guard | continuing that run on the old stack is refused; a copied run whose results record no stack is refused |
| Parallel training (2026-12-04) | V0 line level and V3 contract level, reentrancy, 3 epochs, 4 repeats on 2-3 workers: identical to sequential training; stopped by SIGTERM and resumed: identical; scheduler killed: its workers end and record nothing |
| Tests | 67 of 67 on the new stack |

The image's DGL 2.5 / CUDA build is checked on the 5080 itself (G1, G3-G5).

## Layout

```
semgraph/
  __main__.py        CLI: build, audit, check-batching, train, report, compare
  build.py           facts collection, per-variant graphs, manifests, audit records
  analysis.py        paired comparison statistics
  extract/facts.py   Slither facts (the only module that imports Slither)
  extract/matching.py  statement -> graph node matching
  layers/icfg.py     interprocedural control flow
  layers/dependence.py  failure points, classic and failure-aware CDG, DFG, failure edges
  layers/corrections.py  corrections to upstream's graph (modifier bypass, call graph, function node types)
  layers/exceptions.py   exception rule set v2: executable flow, failure summaries, exits, abort/raise/catch, CDG split
  layers/storage.py      storage layer v2: locations, entries, rollback-aware swrite / sread
  layers/variants.py variant definitions (legacy and stage-1), placebos, writing edges and auxiliary nodes
mandohgt/splits.py   recorded splits (shared with mandohgt runs)
mandohgt/batching.py file-batched exact training, directional reflection, equivalence check
tests/semgraph/      unit tests (fixtures: probe08 / probe04 / probe_ip / probe_calls / probe_exc / probe_exc04 / probe_store with their facts;
                     probe_calls also with upstream's own graph)
```

Work area (`$MANDOHGT_WORK`):

* `semgraph/facts/`: the facts cache;
* `semgraph/<dataset>/<labels>/<variant>/experiments/ge-sc-data/...`: upstream's layout, one graph per set, plus `manifest.json` and `graph_labels.json`;
* `semgraph/<dataset>/<labels>/audit/`;
* `splits/`;
* `runs/`.

## Change log

* 2026-12-15 (stage 4 of the plan): B2R experiments (`b2r_experiments.json`, `SEMGRAPH_EXPERIMENT`, legacy unchanged, `stage1` new); contract readout `--readout aligned`; the line launcher runs on the AutoDL 4090 too (`--4090`); publication labels results by runtime and experiment. Tests: `test_b2r_experiments.py`, new launcher tests.
* 2026-12-15 (stage 3 of the plan): stage-1 variants V2s, V3s, Ps assembled from rule set v2 (`build.file_edges_v2`, `variants.VARIANTS_V2`), with EXC_EXIT and STATE_VAR nodes and upstream's non-executable CFG edges removed (`corrections.remove_cfg_edges`); local placebo `placebo_v2`; `audit-structure` command and `reference/structure-A-sample.json`; `audit` uses explicit placebo references and gates rule set v2 convergence. `build` still makes the legacy variants by default; the new ones are chosen with `--variants V2s V3s Ps`. Legacy graphs unchanged. Tests: `test_variants_v2.py`.
* 2026-12-15 (stage 2 of the plan): storage layer v2 (`layers/storage.py`) and facts format v8 (`state_variables`; `entry_kind` `initializer` for Slither's initializer functions; additive, legacy fields unchanged). Not yet used by any variant; stage 3 assembles it. Tests: `test_storage.py` with `probe_store.sol` (0.8.4).
* 2026-12-15 (stage 1 of the plan): exception rule set v2 (`layers/exceptions.py`) and facts format v7 (`entry_kind`, `fail_extra`, `asm`, `halts`, `try_ok`; additive, legacy fields unchanged). Not yet used by any variant; stage 3 assembles it into V2s, V3s and Ps. `dependence._control_dependences` takes the statements that end in failure (default: none, the legacy behaviour). Tests: `test_exceptions.py` with `probe_exc.sol` (0.8.4) and `probe_exc04.sol` (0.4.24).
* 2026-12-15 (stage 0 of `docs/semgraph_stage1_completion_plan.md`): the B2R line driver's target identity treats the function node types as one class, so the corrected V3 and P pass its V0 check again (the corrections had made it fail); one set of auxiliary node types (`REVERT`, `EXC_EXIT`, `STATE_VAR`) replaces the literal `"REVERT"` in scoring, batching and matching. Graphs are unchanged. Test: `test_corrected_variants_keep_v0s_scored_targets`.
* 2026-12-15: three defects of upstream's graph corrected in every variant (V0 unchanged); see "Corrections to upstream's graph" and `docs/history/training_changes_2026-12-15_graph_corrections.md`.
  * Modifier bypass: upstream's `next` edge from a modifier invocation to the body is removed where the modifier is stitched in.
  * Inherited calls: upstream's declaration-level call graph is replaced by one built from Slither's resolution per contract copy, so the function level agrees with the statement-level `call` edges; function nodes get one consistent type.
  * Library calls: no longer failure points of kind `external` (facts), and typed `library_call` in the call graph.
  * Facts format `semgraph-facts-v6`: library calls are not `external`; high-level calls to functions without a body are kept in `calls` (the call graph uses them; the ICFG and data flow skip them). New variant V0c. Every V1–V3, V3noDFG and P graph changes; the G2 graph reference and the V3 G3 fingerprints must be re-exported on the faithful stack before Dataset A `accept` is re-run. Tests: `tests/semgraph/test_corrections.py`, with `probe_calls.sol` and the graph upstream's generators build for it.

* 2026-12-03 (later): three issues from an external review of 061f4e24, all reproduced and fixed.
  * DFG: reading `a.length` was recorded as a partial write of `a` (see "How local variables flow"). In Dataset A, 491 statements in 210 of the 1,269 files, in all 7 categories; 881 of 48,011 `ddep` edges were spurious and 117 `param` edges had the condition as their source. No correct edge was missing (a partial write kills nothing). Facts format `semgraph-facts-v5`; every V3 and P graph changed (V0 does not use these layers), G2 and the V3 G3 references were rewritten; regression tests in `tests/semgraph/test_layers.py` (probe04.sol, contract `L`).
  * G5 passed on one pair per level with mismatched repeat ids and no split digests (p = 1 by construction); it now uses `semgraph equivalence` with a required margin.
  * Results copied from the 3050 into a 5080 work folder were attributed to the 5080's stack without training. Stacks are now recorded per result.

* 2026-12-03: local data dependence no longer uses Slither's SSA.
  * Def-use now links each write directly to its readers, instead of routing through SSA merge nodes (`END_IF`, `IF_LOOP`, `BEGIN_LOOP`). Reentrancy line level: `ddep` 2,743 → 3,279, `param` 2,098 → 2,355, `retval` 596 → 737; relation triples 221 → 206.
  * Reaching definitions over plain reads and writes; named returns flow back to callers.
  * Removes an order-dependent loss of loop-header Phis in Slither (0.8.0 and 0.11.6), which made the graphs depend on the Python version.
  * Facts format `semgraph-facts-v4`. Dataset A rebuilt; gates re-run.
* 2026-12-02 (evening, 89d71bc4): complete interprocedural dependence.
  * Entry control dependences (Ferrante's augmentation), linking callers to callee statements through `call`.
  * State variables flow through internal, library and `this.f()` calls (reaching definitions with callee summaries). This replaces Slither's SSA def-use for state variables, which linked a write to a read across a call that overwrites it.
  * Facts format `semgraph-facts-v3` (`sreads`, `swrites`, `self` calls). Dataset A rebuilt and audited; gates re-run.
  * Development runs reduced to V0, V3 and P, with two paired tests.
* 2026-12-02: first version.
  * Layers, variants and placebo.
  * Recorded splits (fixed, grouped).
  * Exact file-batched training.
  * Directional reflection.
  * Paired statistics.
  * Dataset A built and audited.
  * Gates passed in the cloud.
  * Facts format `semgraph-facts-v2` (PhiCallback values alias their pre-call operand).
