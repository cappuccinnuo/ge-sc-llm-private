# F4 interface preparation and compatibility

This stage left the original HGT, tokenizer, trainer and formal plan unchanged.
The new adapter resides in state/stage_f/model_adapter.py.

The four augmentation relations DATA_DEF_USE / STATE_DEF_USE / STATE_ACCESS_ORDER /
EXTERNAL_CALL_BEFORE_STATE_WRITE retain forward direction. The original CFG/CG follow the existing reflect_graph rules.
DGL edge counts were checked for every canonical relation in 8 real candidate graphs. No additional reverse edges were generated for the augmentation relations.

The module state/stage_f/initialization.py retains the numerical algorithm of the original semantic paired initializer.
Only the set of allowed augmentation schemas was expanded, permitting E2 to include existing DATA_DEF_USE relations.
A separate version, state-forward-semantic-paired-v1, distinguishes this initializer from the frozen experiment version.
Shared node-type and canonical parameters are aligned by semantic identity. New relations are initialized independently.
Tests confirm tensor-by-tensor agreement with the previous initialization algorithm for the original E0/E1 data relation cases.
No trained E0/E1 weights were used to initialize the new candidates.

The CPU synthetic check in compatibility.py reuses the original HGTLayer.
Its 8-dimensional fixture leaves the real tokenizer at 512 dimensions without reducing it to 8.
No optimizer was used. Checks involved a forward pass, one backward pass, saving the untrained initialization state and reloading to verify outputs.
All three new relations had nonzero relation_msg gradients. Input binding detected misalignment of graphs, features, labels and schemas.
F4_initial_synthetic.pt explicitly records kind=untrained_synthetic_initial and contains no best/last checkpoint or experimental weights.

## Minimum migration steps for the formal entry point (deferred)

1. Create a preparation entry point and protocol version for E2/E3. Bind this batch's graph manifest, algorithm and initialization versions, original frozen file folds and feature/label SHA digests.
2. Select the forward adapter in the separate model assembly procedure. Prevent the old loader from reflecting STATE_DEF_USE.
3. Audit support in training instances separately from schema registration across the full graph. Retain relations without training support and avoid creating random parameters at scoring time.
4. Initialize each pair independently from scratch and verify equality of shared parameters. Exclude previously trained checkpoints from initialization.
5. Retain the paper_kfold cross-validation protocol and best-checkpoint rule based on minimum validation loss. Preserve the original sealed batch.
6. First measure GPU memory during actual forward and backward passes on the full graph without optimization. Only then seek confirmation for a limited fold check. Plan the complete K-fold experiment separately.

An RTX3050 4GB snapshot showed 2913 MiB available. Peak usage for the full paired E2/E3 models was not measured, so memory sufficiency remains unknown.
Only synthetic CPU graphs were tested at this stage. This does not establish readiness for full training.
