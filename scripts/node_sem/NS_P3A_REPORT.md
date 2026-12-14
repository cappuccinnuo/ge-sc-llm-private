# NS-P3a completion report on original-name statement facts and semantic acceptance

Modified by Codex on 2026-11-02, starting from node-sem@e62d56e536e0c2d07a43a050a0916aaa0198daa8 and PROMPTS.md r9. The introductory design and §5.1 were reviewed first. The required initial fast-forward synchronization found no remote updates. This stage implemented NS-P3a only, without proceeding to NS-P3b.

## 1. Experimental protocol and delivery location

The user explicitly required original names for subsequent experiments, superseding the earlier anonymized primary view provision. This stage generated only original. The extract routine explicitly rejects anonymous. Historical 8H supplied only fixed graphs, original source code and evidence references. No anonymized source was read, no anonymized vectors were reused and no historical scores were used to evaluate this work. Existing training entry points remain unchanged. Future formal plans must bind original-name features and a comparable original-name S0 baseline. Anonymized 8H scores cannot serve directly as a paired baseline. See EXPERIMENT_POLICY.md.

**Accepted version.** The four tasks reside in `original/<task>/` under `artifacts/facts_v1/accepted_attempt2/`. The root CURRENT.json points to this version. The previous root `original/` and initial smoke test are retained as superseded and should be excluded from NS-P3b inputs. No existing seal was overwritten.

## 2. New implementation

| File | Function |
| --- | --- |
| facts_schema.py | StatementFacts groups, enumerations, applicable nodes and strict validation. Explicit unknown support for amounts and mixed return-value handling |
| facts_ast.py | AST declaration binding, call categories/amounts/return values, arithmetic, environmental uses, array changes, function context and general syntax facts |
| facts_guards.py | Summaries for require/assert, branch polarity, early exits, modifiers, uniquely resolved internal checks and single-level arithmetic result checks |
| facts_cfg.py | Reuses the frozen semantic CFG, retaining event-free and unprojected blocks for reachability, dominance and ordering. Reconstructs symbol tables exactly |
| facts_io.py | Verifies sealed graphs, original source, L1/L2/L3 evidence and indexes. Rejects inconsistent inputs |
| facts.py | Exact projection, evidence integration, K/L/M summaries, statistics and independent fact sealing |
| facts_acceptance.py | Complete extraction for four tasks and fixed-source smoke tests across five categories. Categories enter sampling orchestration only and are excluded from feature rules |
| facts_verify.py | Row-level alignment with original-name text_v1, historical runtime version/input/SHA verification and runtime closure |
| behavior_coverage.md | General semantics of fact fields, associations with seven categories and limitations. Feature generation is independent of vulnerability category |

The additions include 7 groups of test files and 38 handwritten Solidity fixtures with manually specified expected JSON. Oracle checks use the actual parser. Graph integration tests separately check DFG, ordering and projection. No solc compilation checks were performed on source examples. Parsing success alone cannot establish compiler-verified language validity.

Original graph nodes, ordering, attributes, CFG/CG/DFG edges, labels, tokenizer, HGT and trainer remain unchanged. No CTX/STATIC vectors, model parameters or checkpoints were generated.

## 3. User-approved design details

1. **Polarity.** Record only equalities that necessarily hold on the branch. A negated conjunction does not establish equality for any individual term. Guard presence is distinguished from proof of an authorization equality.
2. **Single-level summaries.** Include arithmetic checks in uniquely bound internal or library functions in the same file. Verify whether the operation result enters the condition. Avoid relying on the name SafeMath, recursive expansion or guesses about overloads.
3. **Symbol interface.** Each sealed L1 symbol is a full identity string. Reconstruct the frozen SymbolTable/ExtendedSymbolTable from the original analysis_path, look up the full ID and emit name, kind and type category. IDs are never truncated and no DDG is recomputed or added.
4. **Unknown.** Record unknown with a reason when a call amount’s origin is indeterminate or multiple calls in the same statement have inconsistent return handling. Never select the first call arbitrarily.
5. **Shared inherited declarations.** Aggregate K authorization uses by verified full declaration identity within the same file. Functions, statements and contracts retain their respective scopes, excluding unrelated declarations also named owner. The user agreed to preserve initial artifacts and repeat acceptance in a new directory.

These decisions are also recorded in decisions.json. The user’s direct instruction to retain original names was documented separately. Anonymized consistency experiments were discontinued.

## 4. Issues corrected during review

- Confirmed same-file library invocations such as `using L for uint; x.add(y)` were previously counted as external calls. Checks now cover the library, receiver type, unique method and argument count.
- An unresolved modifier no longer establishes definite absence of protection.
- If the original graph omits the sole state write node, the analysis cannot claim full support with zero writes. A missing projection propagates unknown, including for writes to base declarations from derived functions.
- Unprojected `++`, `--`, `delete` and unknown write targets make related ordering facts unknown. Unprojected events are never mapped by guessing the nearest line.
- A constructible semantic CFG does not guarantee complete state write evidence. Unresolved storage aliases and missing write projections make ordering unknown. A name-read diagnostic for a confirmed require alone does not disable complete ordering.
- Statistics distinguish Boolean nonempty values, positive values excluding none/default/unknown and the number of applicable fields, avoiding false semantic matches from default strings.
- A separate runtime closure now verifies frozen code dependencies beyond direct producer references.

Row comparisons before and after revision showed differences only in authorization declarations, completeness statuses and unresolved reasons. In total, 1,183 rows changed, including 1 shared declaration authorization flag, 34 state declaration completeness statuses and 604 ordering statuses. Remaining differences involved diagnostic reasons. All actual dependencies, node identities, names, calls and environmental facts remained unchanged. See revision_comparison.json for the full row-level record. Acceptance required no label changes, sample removal or graph modifications.

## 5. Facts from four real tasks

| task | Files | Original nodes | env nodes | Fact rows | Exact L1 symbol lookups |
| --- | ---: | ---: | ---: | ---: | ---: |
| reentrancy_contract | 142 | 18,312 | 298 | 18,610 | 7,445 |
| reentrancy_node | 71 | 12,036 | 187 | 12,223 | 4,200 |
| access_control_contract | 114 | 13,432 | 261 | 13,693 | 7,868 |
| access_control_node | 57 | 7,710 | 182 | 7,892 | 5,168 |

The total was 52,418 rows and 24,681 full symbol identity lookups. File counts are task-specific and cannot be summed across tasks as independent sources. All row schemas, original-name text_v1 row identities, ordering, source SHA digests and original graph references passed verification. CPU extraction took 183.048 seconds of wall time with 0 GPU runs and 0 fits.

| task | DFG unknown / applicable rows | order unknown / applicable rows | state unknown / applicable rows | guard unknown / all rows |
| --- | ---: | ---: | ---: | ---: |
| reentrancy_contract | 1073/10067 | 941/10067 | 6627/10067 | 18/18610 |
| reentrancy_node | 439/6635 | 475/6635 | 4350/6635 | 12/12223 |
| access_control_contract | 1417/7858 | 1254/7858 | 5947/7858 | 59/13693 |
| access_control_node | 534/4664 | 548/4664 | 3774/4664 | 12/7892 |

The JSON denominator for guard includes all rows, unlike the preceding three groups, so the rates cannot be compared directly. The relatively high state unknown count reflects frozen L2 name-resolution and alias limitations and conservative function-wide propagation. These rows may still contain confirmed state facts. Unknown cannot imply safety, absence of reads or writes, or absence of protection. The current approach does not constitute complete Solidity data flow analysis.

See stats.json and each task’s audit.json for per-field matches and occupancy, rules 1–6, modifier successes/failures/inheritance, authorization variable distributions and unresolved reasons. Each access control task retains 334 uninvoked_call_value records as noninvocations, excluding them from actual external calls. No labels were read or modified on that basis.

## 6. Source smoke tests across five categories

Within each category, a fixed selection by filename order comprised 5 buggy_ sources and 5 other sources. Only original names were used, without graphs or labels.

| Category | Files | Function units | Fact rows |
| --- | ---: | ---: | ---: |
| arithmetic | 10 | 412 | 1475 |
| denial_of_service | 10 | 406 | 1568 |
| front_running | 10 | 506 | 2133 |
| time_manipulation | 10 | 401 | 1614 |
| unchecked_low_level_calls | 10 | 373 | 1226 |

Across 50 files, 2,098 function units and 8,016 rows, the test recorded 0 parse failures and 0 execution exceptions over 16.296 seconds of wall time. Without graphs, DFG, CFG ordering and evidence-dependent state facts explicitly remain unknown. The test verifies operation of the generic source interface alone. Full graph features and detection performance across these five categories remain unverified. See cross_category_smoke.json.

## 7. Tests, invariants and reproduction

Execution used mando with CUDA_VISIBLE_DEVICES empty, PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2 and the existing TREE_SITTER_LIB_DIR.

| Command suffix after python -B -m pytest -q -p no:cacheprovider | Passed | Warnings |
| --- | ---: | ---: |
| scripts/node_sem/tests | 496 | 4 |
| scripts/DFG/dfg_v2/tests | 2653 | 9 |
| scripts/DFG/tests tests/test_graph_utils.py | 223 | 29 |

The total was **3372 passed, 0 failed, 0 skipped** with 42 existing dependency deprecation warnings and no dependency upgrades. See accepted_attempt2/final_tests.json for final logs and complete commands. Coverage includes scope and shadowing, guard polarity, return values, uninvoked value, corrupted projections, tampered evidence, label attribute perturbations, completeness propagation and inheritance counterexamples. Label perturbation tests retain the approved separation between input fingerprint verification and fact invariance. The frozen Projector may read structural labels for identity alignment. Feature logic does not read label content.

Independent verification checked 23,168 tracked files in the initial snapshot. The 22,813 frozen files remained byte-identical. The 8H execution.load result matched the runtime_resume_v2 runtime version. The verifier neither deserializes graphs or checkpoints nor parses labels or scores. The producer uses only permitted graph projections and sealed semantic evidence. See runtime_closure.json, final_validation.json and verification.seal.json for complete references.

For reproduction, choose a task output directory that does not yet exist. Never overwrite accepted_attempt2.

```bash
python -B -m scripts.node_sem.facts_acceptance tasks --out scripts/node_sem/artifacts/facts_replay_NEW
python -B -m scripts.node_sem.facts_acceptance smoke --out scripts/node_sem/artifacts/facts_replay_NEW
python -B -m scripts.node_sem.facts_verify --out scripts/node_sem/artifacts/facts_replay_NEW
```

## 8. Remaining scope and stopping point

This stage completed generic fact extraction. Full NodeSem, comprehensive Solidity typing and binding, and evidence of detection gains remain outside scope. Modifier, inheritance, call and state alias facts are confirmed only within frozen support limits. Unproven states remain unknown. Source oracle cases lack compilation checks. No CTX/STATIC generation, vector encoding, model training, F1 comparison or progression to NS-P3b occurred.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. The server has yet to be deployed or tested. Artifacts remain in WSL, with no new large logs or model downloads on drive C. Work stopped after the local commit without an automatic push.
