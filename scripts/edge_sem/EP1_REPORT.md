# EP1. Relation registration, typed reverse edges and model equivalence checks

Modified by Codex on 2026-11-10 under edge-sem PROMPTS r8 §4.1 and §4.3. Starting revision a71b2bc16f1edd7c8f298209c8a2a9b0b862eab3. Fast-forward-only synchronization confirmed that the branch was up to date with the remote. Original PROMPTS SHA256 ece6f1798c549d9275a95a812b0627af43d7677008c6328ecfae554ffc5ddc2f.

EP1 passed the CPU structural checks. With EdgeSem disabled, G3R canonical relations, endpoints, all parameters and evaluation outputs matched the frozen implementation bit for bit on folds 0 and 9 of the reentrancy node task. G3R-T completed CPU forward and backward passes on both reentrancy and access control node tasks. Canonical relation counts matched EP0 exactly. This stage involved no training or GPU runs and reports no detection results.

## Implementation

- `__init__.py` registers 8 profiles, the base, DFG and additional relation families, and REV_. The recursive_method_call relation belongs to structure. MOD_APPLY belongs to call and represents modifier application without implying an authorization guard. In EP0, all counts of projectable back edges were below 50. Every profile therefore sets cf_back=false.
- materialize.py calls the original reflect_graph for ordinary edges in merge mode. In typed mode, ordinary edges retain distinct forward keys and explicit REV_ keys for the two directions. Frozen G3R materialize still handles DFG relations. Existing directions, endpoint ordering and parallel edges are preserved. Conflicting new relation keys and REV_ inputs raise errors.
- rel_meta retains base/reverse/family and adds anchor_key to record parameter provenance as required by the specification. The parameter_key_map function returns only keys with a G3R source. In merge mode, reverse=false means only that the key is not explicitly prefixed REV_. The relation may still contain reverse edges.
- init.py copies shared parameters individually. Typed relations are copied according to the G3R canonical keys carrying the original edges. Only E1 relations and their REV_ counterparts may have rows without a source. The first 16 hexadecimal digits of the SHA256 digest of the canonical key serialized as compact ASCII JSON seed a local CPU Generator. The att/msg tensors use the Xavier range based on the anchor model's relation count, with pri=1. The global RNG is unaffected. The file header records the reference source and SHA.
- model.py assembles an untrained anchor model using the G3R/shared_projection/mean constructor with the designated seed for each fold. It then creates a deep copy, reconstructs the DGL schema, relation IDs, layers and metapaths, and copies input features from the anchor. It retains the original forward pass, pooling and HGT layers. New E1 edges must come from a future builder. This stage did not implement the builder.
- edge_profile describes the actual topology. The field dfg_profile=G3R records only anchor provenance. G3R validation delegates to the frozen implementation. For typed profiles, detailed local checks cover node identity, labels/masks, features, schema, endpoints, caches and parameter mappings. The implementation does not alter dfg_profile to bypass frozen checkpoint validation. Separate checkpoint integration is deferred to EP7.
- Attribute and placebo profiles are registered only. The current model entry point explicitly rejects attempts to construct them, preventing ordinary structural models from being misrepresented as these profiles. EdgeAwareHGTLayer implementation is deferred to EP6.

## CPU acceptance checks on real data

| Task/profile | fold | Canonical relations | Parameters | Construction time (s) | Result |
|---|---:|---:|---:|---:|---|
| reentrancy_node/G3R | 0 | 212 | 5,111,012 | 20.860 | Bitwise equivalence |
| reentrancy_node/G3R | 9 | 212 | 5,111,012 | 20.976 | Bitwise equivalence |
| reentrancy_node/G3R-T | 0 | 220 | 5,176,676 | 20.178 | Finite forward and backward values |
| access_control_node/G3R-T | 0 | 234 | 5,291,588 | 8.446 | Finite forward and backward values |

Construction time includes anchor model assembly, deep copying, relation reconstruction and full validation at this entry point. A single CPU measurement provides neither training time nor a performance benchmark. The typed backward check used mean(logits²) solely to verify differentiability and finite values, with optimizer step=0. Assembly retained the frozen label integrity checks. Labels played no role in the backward objective.

The complete parameter digest for fold 0 also matched the EP0 cpu_A record. Both typed tasks copied every relation row according to the mapping (220/234 rows per layer). Original F3 graph fingerprints and file SHA digests were unchanged. The additional relation rows and the denominator used in mean aggregation change the typed model's computation. Interpretation must rely on subsequent controlled comparisons. This stage provides no basis for claiming improved performance.

Acceptance inputs reused the historical 8H N-anon-s features bound in EP0 solely for reproducible equivalence checks. This stage did not reconsider the primary experimental view. CPU acceptance does not authorize a return to an anonymized primary experiment. Each probe receipt binds the graph, feature manifest and actual historical configuration separately. The value cuda:0 in config.device comes from the historical configuration. The actual execution record shows an empty CUDA_VISIBLE_DEVICES and cuda_initialized=false.

The two tasks had 94 and 114 canonical relations with fewer than 20 edges, respectively. Complete lists appear in the corresponding section of PROGRESS.md and in sparse_relations in the probe JSON files. No parameter sharing for sparse relations, relation removal or support-based reinitialization was applied.

## Tests and development record

EdgeSem passed 149 checks, NodeSem 1353 and DFG v2 2653, giving 4155 in total. EdgeSem added 34 checks covering materialization order, reversal, conflicts, parameter copying, independent RNG use, equivalence on two real folds, typed forward and backward passes on both tasks, and rejection of changes to IDs, endpoints, features, masks, provenance mappings and layer types.

Initial targeted tests revealed that the new registry omitted if_true/if_false from the existing synthetic CFG. The run recorded 19 passed, 2 failed, 9 errors and 4 deselected. The original source and logs remain in development/ and execution/unit_tests.*. Only control aliases were added to the EdgeSem registry. Frozen code and real graphs were unchanged. After correction, 30 passed and 4 were deselected. All three regression suites then ran as described above. Failure records were preserved and no formal experiment was retried. The substantive r8 design was retained. No alternative EP2 resolution procedure was implemented unilaterally.

## Archiving and reproduction

The separate directory [artifacts/ep1_v1](artifacts/ep1_v1/) contains machine-readable results in summary.json, the starting state in before.json, code and implementation decisions bound in audit_plan.json, four real CPU receipts in probes/, and commands, exit codes, elapsed times and log SHA digests in execution/. No new weights, production graphs or feature files were saved.

The verification entry point ep1_verify.py checks 750 frozen source files, 354 _code_refs entries, 43 other EdgeSem source files, 287 prior artifacts, 697 input references, the 8H load, source graph fingerprints and the bytes of three documents before appending. See verification.json for the final results. The historical EP0e gate remains failed.

Commands used in mando with CUDA_VISIBLE_DEVICES empty, PYTHONDONTWRITEBYTECODE=1, OMP and MKL each set to 2 and the original TREE_SITTER_LIB_DIR

    python -B -m scripts.edge_sem.recon.ep1_common
    python -B -m scripts.edge_sem.recon.ep1_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep1_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep1_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep1_run --name collect_report -- -m scripts.edge_sem.recon.ep1_report
    python -B -m scripts.edge_sem.recon.ep1_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:290093 docs/training_changes_2026-10-07.md:1068848 scripts/edge_sem/PROGRESS.md:11776 scripts/edge_sem/EP1_REPORT.md
    python -B -m scripts.edge_sem.recon.ep1_run --name verify -- -m scripts.edge_sem.recon.ep1_verify

The first formal EdgeSem acceptance run also set EDGESEM_EP1_RECEIPTS to the absolute probes path for the separate batch above. Successful tests alone created receipts in exclusive mode. Routine reruns leave this variable unset to protect the evidence. No successful suite was rerun automatically.

## Stopping point and remaining scope

Library recall in EP0e remains 312/347=89.9135%, below the historical 90% threshold. Revision r8 explicitly permits independent progress on EP1 because it does not depend on call resolution. This stage neither approved acceptance of the coverage limitation nor implemented new resolution of library overloads or outer call_option expressions. EP2 has yet to start.

New semantic edges, edge attributes, the EdgeAware layer, checkpoint and training scheduling, and effectiveness evaluation remain assigned to their respective subsequent prompts. The final experiments will use a server with sufficient GPU memory. The current RTX3050 4 GiB limits local development only. This CPU-only stage cannot estimate final GPU memory requirements. Artifacts remain in WSL without separate large files on drive C.

The local EP1 commit followed the shared workflow. There was no automatic push to GitHub.
