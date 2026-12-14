# NS-P2 implementation report (corrected in NS-P2b)

Implemented by Codex in commit f049d18e for NS-P2. This report was reconstructed in NS-P2b from source code and sealed evidence. Literal question marks had replaced the original Chinese text, making verbatim restoration impossible. Original bytes, file locations and starting and ending byte offsets are preserved in artifacts/ns_p2b/corrupted_docs/.

Additions include text_view.py, p2_acceptance.py, offline/asset_registry.py, offline/encode.py, offline/assets.json and its seal, the dependency lock and README, configs/S2.json, test_text_view.py, test_p2_acceptance.py and offline_checks.py. Changes covered carrier._aligned and the associated configuration tests. Model weights and NPZ files remain local and outside Git.

Text extraction uses compatible AST identities from frozen ProjectionView/Projector/node_code_view. The slices cover conditions for if/while, headers for for loops, signatures for functions/constructors/modifiers, headers for contracts/libraries/interfaces and full corresponding fragments for statements and structs. End nodes use placeholders and env_source uses environment keys. Whitespace is normalized. Corrupted anchors trigger rejection without guessing line numbers. Both original and anonymized views use the same slicing policy. Reversing renaming recovers identical original text.

carrier._aligned allows F0 and F3 to share a manifest covering the full F3 set. F0 omits only identity-verified auxiliary rows and preserves the exact original graph order otherwise. TOKEN_IDS/S0/S1 remain unchanged. CODE manifests include dtype/shape, row_key, file, source/code/vector SHA digests, presence, F0/F3 graph fingerprints and producer and asset references. Artifact or source digest mismatches trigger rejection. S2 registers only CODE/256/concat. Actual concat training is deferred to NS-P4.

Offline encoding uses frozen CodeT5 in eval/inference_mode, GPU fp16, float32 output, max_length=128 and batch_size=32. The model itself emits normalized 256-dimensional vectors. Distinct inputs are identified by model digest, length, pooling and text, then sorted by length for batching. GPU access uses the existing .training.lock to prevent overlap with training. DFG/HGT/tokenizer, graphs, labels, folds and training computations remain unchanged.

## Environment, authorization and model

The user explicitly authorized Codex to create a separate nodesem environment and install dependencies, superseding the template’s requirement for user-managed setup. Model downloads were also authorized. Actual versions were Python 3.10.21, torch 2.6.0+cu118, CUDA runtime 11.8, transformers 4.46.3 and sentence-transformers 3.3.1. The local official snapshot was checked against individual file SHA digests. Installation and download records reside in artifacts/ns_p2/environment/. Large files reside in WSL on drive E. The mando environment remained unchanged.

During initial installation, pip detected the Python 3.10 user site and removed filelock 3.32.6, tqdm 4.70.1 and typing_extensions 4.16.0. Verified wheels restored all three original versions. Subsequent operations consistently used python -s/PYTHONNOUSERSITE=1. Activation of nodesem disables the user site, and the encoder refuses to run with it enabled. This side effect precludes claiming that the user environment was untouched. See installation_scope.json and restore_user_site2.log. When WSL networking was unstable, downloads used the existing Windows proxy. Truncation or incorrect digests precluded acceptance.

Cleanup removed only 8 duplicate installation or temporary files created during this work, totaling 161907029 bytes. The number of model or feature files removed was 0. No other user materials were deleted.

| model | revision |
| --- | --- |
| BAAI/bge-small-en-v1.5 | 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a |
| Salesforce/codet5p-110m-embedding | d9f3a534af4252f04b10cd9f78e05037542d10f6 |
| microsoft/unixcoder-base | 5604afdc964f6c53782a6813140ade5216b99006 |

Loading used local_files_only=True, with SHA verification also covering custom CodeT5 code files and weights loaded via weights_only=True. Only CodeT5 completed full encoding. UniXcoder masked mean pooling has unit tests but no full comparison. BGE is deferred to the teacher stage.

## Text artifacts and slicing

| task | F0 | env | F3 | header | full | signature | condition | placeholder | fallback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | 12036 | 187 | 12223 | 214 | 7614 | 2247 | 1089 | 1059 | 0 |
| access_control_node | 7710 | 182 | 7892 | 177 | 5074 | 2182 | 244 | 215 | 0 |
| reentrancy_contract | 18312 | 298 | 18610 | 543 | 11587 | 3981 | 1267 | 1232 | 0 |
| access_control_contract | 13432 | 261 | 13693 | 474 | 8730 | 3723 | 403 | 363 | 0 |

In the table, full includes environment nodes. Each view has 52418 rows, totaling 104836 across both views. F0/F3 agreed on the 9 required original attributes and all original node attributes, preserving every original base edge. The 4 tasks × 2 views × 3 producer perturbations yielded 24 checks. Prohibited attributes and DOT prefixes did not affect output, while corrupted anchors were rejected. All 8 groups had 0 extraction fallbacks. Filenames and line numbers serve only as alignment metadata and are excluded from feature text.

## Encoding results for eight groups

| task | view | rows | unique | dedup % | truncated | seconds | peak MiB | bitwise | max error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | original | 12223 | 2846 | 76.716 | 4 | 23.938 | 419.496 | True | 0.0 |
| reentrancy_node | anonymous | 12223 | 7223 | 40.906 | 3 | 28.778 | 392.980 | True | 0.0 |
| access_control_node | original | 7892 | 2567 | 67.473 | 4 | 16.761 | 380.050 | True | 0.0 |
| access_control_node | anonymous | 7892 | 5115 | 35.188 | 3 | 23.355 | 408.177 | True | 0.0 |
| reentrancy_contract | original | 18610 | 5636 | 69.715 | 4 | 28.952 | 418.792 | True | 0.0 |
| reentrancy_contract | anonymous | 18610 | 12014 | 35.443 | 3 | 40.036 | 372.825 | True | 0.0 |
| access_control_contract | original | 13693 | 4762 | 65.223 | 4 | 23.729 | 404.237 | True | 0.0 |
| access_control_contract | anonymous | 13693 | 9484 | 30.738 | 3 | 33.388 | 367.049 | True | 0.0 |

All 8 groups underwent two independent complete encodings with repeat_bitwise=true and maximum error 0. No optimizer update occurred. Rows exceeding max_length numbered 4/4/4/4 by task for the original-name view and 3/3/3/3 for the anonymized view. Truncation is a documented input limitation. Total wall time of 218.936 seconds covers the encoding workflow beyond kernel execution. PyTorch peak allocated memory of 367.049–419.496 MiB applies to offline encoding alone and cannot represent HGT memory requirements.

## Historical tests and assembly acceptance

| suite | passed | failed | skipped | warnings | seconds |
| --- | --- | --- | --- | --- | --- |
| node_sem | 216 | 0 | 0 | 4 | 6.610 |
| dfg_v2 | 2653 | 0 | 0 | 9 | 167.190 |
| legacy | 223 | 0 | 0 | 29 | 3.580 |
| offline | 18 | 0 | 0 | 0 | 1.900 |

Original NS-P2 carrier checks passed for 8 modality loads and 16 F0/F3 selection alignments. The 8H execution.load and _code_refs checks agreed with the approved runtime_resume_v2. The original commands, timings, warnings and log references in artifacts/ns_p2/validation.json are historical. New tests and read-only verification appear separately in the NS-P2B report. Existing JSON remains unchanged.

## Scope, reproduction and future work

No HGT training occurred and no F1 or performance gain can be inferred. M2, concat, LLM and distillation remain unimplemented. Code node text derives from the existing AST and 8G file-level spelling bijection. This establishes neither Solidity semantic binding or compilation validity nor invariance to cross-file numbering.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB constraint applies only to local development. No server has been deployed or tested. See offline/README.md for reproduction commands. Existing inputs are read-only. New runs require fresh directories, and changes to a producer require feature regeneration. Do not modify an existing manifest to bypass verification.

See NS_P2B_REPORT.md for NS-P2b document encoding safeguards, numbering effects and residual-word diagnostics. Historical training configurations and all existing features remain unchanged.
