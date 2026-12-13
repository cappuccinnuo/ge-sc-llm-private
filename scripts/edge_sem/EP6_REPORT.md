# EP6 — Acceptance of edge-aware HGT and prerequisite r14 corrections

Based on bd81a2bdd7c2f6385261341d336cb100c562038c, completed under PROMPTS.md r14. This round verified construction and forward/backward passes on the CPU only, with optimizer_steps=0. It involved no formal training, GPU checks or new scoring.

## Authorization and historical scope

The user approved call_1c4fc0064fb94266be56b656e6399928 to supply missing dfg.to records at parameter entries using frozen sem.sink(target AST, exact sealed symbol). Existing records must agree. See artifacts/ep6_v1/decisions.json. The original graph, frozen NodeSem/DFG/original authors’ models and historical artifacts remain intact.
New edges are stored in artifacts/f4_v2 and attributes in artifacts/ep6_v1/attributes. The v1 manifest designation identifies the storage format. Paths, source SHA and input references distinguish batches. The production loader still requires the current source SHA. Historical EP2 regression uses an explicit archive path to read the exact original source snapshot. The historical seal remains unchanged.

## F4 reconstruction and attribute differences

|Task|Old E1 rows|New E1 rows|Additional fallback MOD_APPLY|
|---|---:|---:|---:|
|access_control_contract|9871|9871|0|
|access_control_node|5261|5261|0|
|reentrancy_contract|12036|12036|0|
|reentrancy_node|7669|7669|0|

The template predicted 1 additional fallback MOD_APPLY for access control contracts. The observed count was 0. In 0x0d689d1d3ef39e379329d9fc88eabceccc1215a0.sol (source SHA ac6e70721c9d4ff51c6c6653195b62892672321253cf38883bd5d4d771bb82de), the fallback anchor 3383–3446 and invocation 3409–3418 bound uniquely to target modifier 2048–2112. The frozen projection returned not_in_graph. Under §0.1, this case was skipped without relaxing the projection. The other three tasks had no fallback modifier candidates. The old and new edge file SHA digests matched exactly for each of the four tasks. See documentation_revision1/fallback_projection.json.

Node-task edge_keys are identical. Only bits 22–29/37–40 on DATA_DEF_USE edges previously marked no_exact_dfg_to_for_this_edge changed from 0→1. All remaining columns match bit for bit.

|Bit|Meaning|Reentrancy, old→new (added at parameter entries)|Access control, old→new (added at parameter entries)|
|---:|---|---:|---:|
|22|use_context_condition|514→1161 (628)|149→1677 (1508)|
|23|use_context_call|390→793 (403)|172→1209 (1037)|
|24|use_context_arithmetic|32→124 (92)|14→104 (90)|
|25|use_context_state_write_value|52→597 (543)|55→301 (244)|
|26|use_context_return|103→145 (42)|96→138 (42)|
|27|arith_op_additive|31→76 (45)|12→55 (43)|
|28|arith_op_multiplicative|1→48 (47)|1→48 (47)|
|29|arith_op_exponent|0→0 (0)|1→1 (0)|
|37|call_low_level|5→181 (176)|1→2 (1)|
|38|call_delegatecall|0→0 (0)|0→1 (1)|
|39|call_sends_value|190→387 (197)|12→534 (522)|
|40|call_return_checked|44→239 (195)|19→33 (14)|

access_control_node — 2941 edges changed across 3571 bits. Existing sink sets matched on all 756 edges compared. For 496 DATA_DEF_USE edges, bits 22–26 still lack mappings. The frozen classifications and unknown rules remain in force.

reentrancy_node — 1727 edges changed across 2389 bits. Existing sink sets matched on all 1480 edges compared. For 651 DATA_DEF_USE edges, bits 22–26 still lack mappings. The frozen classifications and unknown rules remain in force.

Endpoint tests were rerun. As in EP5, core_indices contains 50 bits and context_indices 26. Their union contains 73 unique bits (bit 15 disabled). See attributes/selection.json for full endpoint statistics.

For bit 61, the bound pragma/metadata cannot distinguish <0.8 from ≥0.8 in 8 files per task. Each task has the same pragma distribution (>=0.5.9 in 1 file, >=0.5.1 in 2, >=0.5.11 in 5). Current source metadata specifies no exact analysis version. Matching the sealed 6c report by task, file and source SHA identified historical pragma_derived compiler selections for all 16 file instances. Compiler selections for historical verification cannot establish analysis or deployment versions, so no such values were added to the attributes. See compiler_history.json.

## Name invariance and coverage

All 128 files passed, including 54 genuine renamings and 74 original-text fallback controls. The anonymized side computed sinks using translated sealed symbols. The original graph and evidence remain intact.

|Task|Files actually renamed|Edges in renamed files / all edges|Library CALL_SITE coverage|
|---|---:|---:|---:|
|access_control_node|24 / 57|3158 / 21830 (14.47%)|3 / 350|
|reentrancy_node|30 / 71|5171 / 31372 (16.48%)|3 / 364|

coverage.json lists all relations, observed CALL_SITE kinds, GUARDS kinds and fallback reasons. GUARDS counts may overlap across kinds. Fallbacks supply no evidence of actual renaming. Coverage of the entire corpus remains unverified. New synthetic library-call cases cover library names, methods, struct types, receivers, overloads, same-name members and varying name lengths. Comparisons use AST traversal identity. Synthetic tests cannot replace real coverage.

## E3 implementation and CPU acceptance

- hgt_edge.py verifies two frozen source SHA digests on import. The parent constructor runs before initialization of u and the five U families to zero.
- Each model uses one EdgeAttrEncoder with uint8→float, Linear(number of selected bits,32)→GELU→Linear(32,16)→dropout(0.1). Each canonical relation is encoded once per forward pass. All HGT layers reuse psi.
- The only additions are a relation attention bias before softmax and a message increment shared within each relation family. Shared projections, mean aggregation, residuals, HGT dropout and LayerNorm retain parent-layer behavior. With psi=None the implementation calls the parent layer directly.
- G4R-A, G4R-Api, G4R-AC and G3R-TA are integrated. Api calls placebo.py with the constructor seed to permute full attribute rows. AC merges and deduplicates indices. Other structural profiles retain their existing paths.
- Original graph multiedge keys align exactly with actual EIDs. REV_ copies the forward uint8[74] vector. Registration verifies the manifest, indices, per-edge NPZ data, layer types and permutation provenance. No facts are recomputed and no parameters are created at scoring time.
- A fresh EP1 structural assembly first copies shared parameters. A dedicated subclass takes over the private model state without monkeypatching frozen modules. The new layers again copy shared parameters strictly. The encoder uses default initialization with an isolated constructor-seed RNG.

Actual reentrancy_node fold0 used hidden128, heads8, layers2 and 512-dimensional inside_token. Structural acceptance used the frozen original F3 on the CPU. The cuda:0 field in the receipt config comes from historical training metadata and does not identify the execution device. EP7 still requires separate binding of training feature views, supervision and the P2 protocol.

|Measurement|Result|
|---|---:|
|G4R parameters|5619908|
|G4R-A parameters|5712692|
|Additional parameters|92784|
|Construction time (s)|33.756|
|CPU forward time (s)|1.434|
|CPU backward time (s)|2.281|
|Maximum absolute difference at zero initialization|0.0|
|Encoder calls / canonical relations|274 / 274|

Forward and backward passes produced finite values. Shared parameters matched bit for bit. The original graph fingerprint was unchanged and CUDA remained uninitialized. Peak process RSS of 3386.4 MiB is the historical maximum for the full test process and cannot be interpreted as exclusive model memory or GPU memory. Small-graph tests verified bitwise agreement with psi=None in eval/train modes under fixed RNG states. With zero u/U, eval error was ≤1e-6. Nonzero u/U changed outputs and allowed gradients to reach u/U and the encoder. The initial encoder gradient of 0 for all-zero u/U follows from the chain rule and does not indicate a disconnected graph. Model-level equivalence was checked in eval mode. With added dropout, equivalence over arbitrary stochastic training trajectories remains unverified.

## Regression and execution records

In total, 4,300 distinct tests passed (EdgeSem 294, NodeSem 1,353 and DFG v2 2,653). The first full EdgeSem run passed 288 tests. The updated test source SHA caused rejection of 4 historical EP2 archive cases. Failure logs were retained. After extending explicit archive verification, only those 4 cases and 2 new rejection cases were checked, with all 6 passing. Other successful checks and the actual CPU receipt were reused without rebuilding attributes.
Development fixes addressed helper import scope, a missing synthetic fallback graph node and qualification of library parameter types. Combined collection of the two frozen regression suites encountered conflicting test_model.py names before execution. After preserving the logs, the suites were run separately as documented. See development_notes.json for a summary and execution/<step>/started.json and result.json for actual commands, exit codes and log SHA digests.

## Conclusions and stopping point

EP6 prerequisite corrections and CPU integration of the edge-aware layer are complete. No E3 training scores, detection gains or GPU resource conclusions are available. Do not start EP7, new seeds or the remaining vulnerability categories.
The final experiment will run on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only to local development. The server still requires resource and numerical acceptance checks on the target device.
Evidence is available in artifacts/ep6_v1/documentation_revision1/summary.json, documentation_revision1/verification.json, real_cpu.json, attribute_delta.json, anonymous_gate/coverage.json.
