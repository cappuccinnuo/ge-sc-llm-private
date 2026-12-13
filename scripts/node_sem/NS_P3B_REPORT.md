# NS-P3b — CTX and STATIC implementation and acceptance

Implemented and documented by Codex on 2026-11-02. Inputs were node-sem@e77d42d3, PROMPTS r12 and shared §§5.1 and 5.5b. The initial git pull failed because WSL DNS could not resolve github.com. Local r12 was used without any claim of remote synchronization.

## Completed work

CURRENT→accepted_attempt4/original provided facts v1.1 and original-name text_v1, totaling 52,418 rows. One original-name and one locally masked CTX version yielded 104,836 vectors of dimension 256. Four STATIC sets have 243 dimensions each. Provisional S3=CODE256+CTX256+2 presence bits=514 and S4=256+256+243+3=758. Work covered carrier assembly only, with no NS-P4 configuration registration or training.

## Files and logic

- ctx_alignment.py joins exact AST identities via the frozen ProjectionView/Projector and supplies FUNC signatures, declaration roles and identifier spans. The temporary sidecar preserves facts, DFG and graph data and avoids nearest-line heuristics. Identifiers wrapped at the same span in compatible ASTs are processed once.
- ctx_fields.py fixes field order and applicability, handles UNKNOWN per field and selects up to 2 entries each for FROM/TO by relative distance. The original view preserves spelling. The masked view assigns STATE/PARAM/LOCAL/FUNC/TYPE/IDENT placeholders by first occurrence within each node and declaration role, retaining built-ins, keywords and literals.
- static_profile.py and behavior_schema.json define declarative column ranges, applicability, one-hot/multi-hot coding, unknown bits and encode/explain round trips. K/L/M inventories derive from facts_schema independently of variable spelling, file identity, pragma version or labels.
- p3_prepare.py first verifies CURRENT, seal, validation, dependency closure and source/text/graph identities. It then creates field and STATIC outputs and manifests exclusively. STATIC uses binary float32 values with present true throughout.
- offline/encode_ctx.py and ctx_budget.py provide a separate CTX entry point, reusing the frozen loading configuration, pooling, locking, deduplication and repeated encoding routines in the original encode.py. Length limits apply in stages, with evidence recorded for each row.
- p3_acceptance.py independently recomputes STATIC, scans all masked text lexically, checks encoding and carrier identities, performs 32 assemblies and verifies previous CODE and the 8H runtime closure.
- tests/test_ctx_static.py, test_p3_acceptance.py and offline/test_ctx_budget.py cover semantics, unknowns, re-extraction after renaming in 52 Oracle cases, perturbations, length budgets, name leakage and rejection of seal tampering.

The schema determines the actual STATIC width of 243 dimensions without forcing it to match the approximate figure of 200. A/A1/A2/A3/A4=9/1/8/10/5, B/C/D/D1/D2/D3=14/5/8/12/6/20, E/E1/F/G/H/I/J=11/5/7/12/6/12/16, K/L/M/N=21/12/8/35. The increase comes from explicit inapplicability, accepted unknown enumerations and per-field unknown bits. Standard one-hot coding sets exactly 1 bit, including for inapplicability. For applicable but unknown fields, all value bits are 0 and N is set under the explicit rule in §5.5b, preserving other known fields.

## Approved adjustments

1. The user approved a separate encode_ctx.py to preserve the original encode.py. The previous M1 manifest binds its SHA, so adding --ctx directly would invalidate acceptance of earlier artifacts.
2. The user approved read-only AST metadata because sealed facts/text lack FUNC signatures and complete STMT/FROM identifier positions. The original Projector provides exact alignment with declaration roles and explicit IDENT fallback. Names are never extracted from symbol identity strings. The original facts remain unchanged.
3. The user approved level 8 length control after the original seven stages because long FROM/TO fields can leave more than 256 tokens even with an empty STMT. Field contents are shortened in fixed priority order while all tags are retained. Counts are reported separately. This avoids relying on tokenizer tail truncation that would remove DEF/USE.
4. The original encoding and regression processes or sessions disappeared without evidence of failure or completion. The cause remains unknown. The user approved preserving the evidence, verifying and reusing the first successful result, completing only the remaining 7 items in the new resume_attempt2 and finishing the interrupted regression suite. Parameters remained unchanged and there were no unbounded automatic retries.

## Encoding and observed statistics

CodeT5p110m revision d9f3a534af4252f04b10cd9f78e05037542d10f6, asset SHA 2e4c548e3ebeb2f8a1c05cbe0197f8381c9f3249682e14dccb827c1827f55140, model_default pooling, in-model normalization, frozen fp16 CUDA inference, float32 output, batch size 32 and max_length 256. Assets, pooling and precision matched the original CODE, which retained its 128-token limit. There were no new downloads, upgrades or environment changes.

| Task | names | Rows | Distinct texts | Deduplication rate | Total seconds | Final truncation level 0/1/2/3/4/5/6/7/8 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| access_control_contract | original | 13693 | 6267 | 54.23% | 195.082 | 13463/68/3/47/49/8/51/4/0 |
| access_control_contract | masked | 13693 | 4876 | 64.39% | 151.631 | 13490/76/0/56/36/5/25/4/1 |
| access_control_node | original | 7892 | 3199 | 59.47% | 98.433 | 7718/52/3/34/37/6/38/4/0 |
| access_control_node | masked | 7892 | 2601 | 67.04% | 86.388 | 7733/57/0/39/33/3/22/4/1 |
| reentrancy_contract | original | 18610 | 7129 | 61.69% | 188.556 | 18340/89/3/56/51/8/56/7/0 |
| reentrancy_contract | masked | 18610 | 5380 | 71.09% | 156.525 | 18361/92/0/67/43/7/33/6/1 |
| reentrancy_node | original | 12223 | 3536 | 71.07% | 104.831 | 11985/75/3/50/42/8/53/7/0 |
| reentrancy_node | masked | 12223 | 2805 | 77.05% | 89.663 | 12007/78/0/55/38/5/33/6/1 |

All 8 sets matched bitwise over two passes with maximum absolute difference 0 and 0 implicit tokenizer tail truncations. Level 8 occurred once (1 instance) in each of the four masked tasks, always for the task-specific buggy_35 instance. Length decreased from 418 to 261 after seven levels, then to 256 at level 8. Only TO content was shortened in the final step, retaining all tags. Original-name occurrences totaled 0. Cross-task repetition does not constitute 4 independent source events. See fallback_examples and encoded_text.
Successful encoding took 1071.108 seconds in total. Peak allocated memory per process reached 677.321 MiB. Timing includes loading, length control, two inference passes, output and verification. The peak does not measure device-wide usage or training requirements. Duration of the earlier incomplete attempt is unknown and excluded from the successful total. See artifacts/ns_p3/stats.json for fractions of 1 values per STATIC column, nonempty/unknown rates per CTX field, truncation and deduplication without grouping by label.

## Tests and integrity

Final results were 727 passes/4 warnings for NodeSem, 2653 passes/9 warnings for DFG v2, 223 passes/29 warnings for original DDG+graph_utils and 6 offline passes. Totals were 3609 passes, 0 failures or skips and 42 pre-existing DGL distutils / NetworkX gpickle deprecation warnings.

After bijective renaming and fact re-extraction for 52 Oracle cases, STATIC matched bitwise and masked CTX matched character for character. A separate reverse-lexicographic renaming example also matched. Perturbing labels, vulnerability metadata and DOT prefixes left new features unchanged. Corrupt exact AST anchors were rejected. Lexical scans of 52,418 masked rows found no remaining user identifiers. String and numeric literals were correctly distinguished from identifiers, and valid schema enumerations were preserved.

All 8 CTX, 4 STATIC and 4 previous original-name CODE carrier sets passed acceptance, matching row identities and order, source and code SHA values, vectors and implementation/asset SHA values. All 32 assemblies across 4 tasks × 2 CTX variants × 2 graphs × S3/S4 passed. Original graph nodes, edges and attributes remained unchanged. Tokens were written only to deep copies. The 8H load and runtime_resume_v2 checks matched, with 22,813 frozen historical files byte-identical. The graph integrity path still checks fingerprints containing labels. Labels enter neither features nor statistics.

Development fixes were recorded for double replacement of same-span Yul wrappers and child identifiers, an invalid role fixture in a truncation test and missing valid one/many/zero/param_local/scalar enumerations in the scan vocabulary. Independent review found that the named CTX seal was incorrectly read as a generic manifest.seal. A related tampering test then misused a create-only write, causing 1 failure and 726 passes. Changing only the temporary fixture to allow deliberate overwriting yielded 727 passes with the rejection assertion unchanged. Earlier failures, probes and interrupted logs remain available. No tests were removed or key assertions relaxed.

## Limitations and stopping point

- The primary view remains original. The existing anonymous configuration, text/CODE/carrier interfaces and historical files remain available for future comparisons. This round neither read anonymized artifacts nor generated anonymized facts. Masking serves only as a local CTX control and differs from the 8G/8H whole-file anonymized view. The full path from anonymized facts to CTX remains unconnected. Future comparisons require a separate explicit binding.
- The approved single-level checked_call arithmetic summary remained unencoded because the tables in §4.5/4.6 omitted it. Within tasks, counts of supported rows with result_condition_check=true were 214/103 for AC contracts/nodes and 271/105 for reentrancy contracts/nodes. Thus some extracted semantics remain outside the feature set. No ad hoc dimension increase invalidated this batch. See unconsumed_facts.json for evidence.
- Constraints on AST, declaration, alias and call analysis remain. Unknown does not imply false. No new Solidity compilation checks were performed. Locally masked CTX cannot remove shortcuts from original-name CODE or strings. Future comparisons require a matched original-name S0. Previous anonymized 8H scores cannot serve as a paired baseline.
- Truncated text provides encoding features. It may lack complete syntax and is never passed back to the semantic analyzer. This round included no formal or smoke-test HGT training, new F1 scores, NS-P4 fusion or subsequent batches.
- The user plans to use a server with sufficient GPU memory for final experiments. The current RTX3050 4 GiB limit applies only to local development. No server was deployed or tested this round. Artifacts reside in the WSL working tree, without extra copies of models or training logs on drive C.

## Commands and archiving

In mando, the environment used PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64 and CUDA_VISIBLE_DEVICES='' for tests/acceptance. The following commands were executed.

    python -B -m scripts.node_sem.p3_prepare --task <task_id> --ctx-out <new_CTX_dir> --static-out <new_STATIC_dir>
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B scripts/node_sem/offline/encode_ctx.py --fields <ctx_fields_or_ctx_fields_masked.jsonl> --out <new_output_dir>
    python -B -m scripts.node_sem.p3_acceptance --encoding-index scripts/node_sem/artifacts/ns_p3/resume_attempt2/encoding_index.json --out <new_acceptance_dir>
    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B -m unittest discover -s scripts/node_sem/offline -p test_ctx_budget.py

Production entry points reject overwriting existing directories. See preparation_runs.json for actual paths for the four tasks, encoding_runs.json for the first successful command and resume_attempt2/runs.json for the remaining 7 items. Tests and acceptance checks have separate run records of commands and results. GPU encoding in nodesem ran serially using the original nonblocking .training.lock, with no concurrent training.

CURRENT.json links validation/seal, stats and the explicit encoding index (1 reused + 7 new results). Previous attempts remain intact. Source code, field text, manifests, statistics and receipts are committed under existing practice. NPZ files, model weights and the HF cache remain local. Three historical records receive append-only updates with checks of the original prefix SHA values. The doc_check utility enforces UTF-8/CJK. Under the shared context, work stops after the local NS-P3b commit without an automatic push.
