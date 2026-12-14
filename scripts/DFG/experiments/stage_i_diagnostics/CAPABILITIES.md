# DDG capability matrix and version history

Reviewed and compiled by Codex on 2026-10-19 in the `ge-sc-llm-ddg-v11` worktree. This document describes existing source code. It introduces no algorithm or experimental results.

## 1. Implemented capabilities

The original proposal adds direct definition–use edges over the same nodes as the original CFG+CG HCG, without building a separate variable graph or using labels to determine connectivity. Lines 11–27, 39–45 and 65–77 of the original specification establish this approach. State relations were added in stages. Coverage of Solidity data dependencies remains incomplete.

| Capability | Implementation | Limitations and outstanding work |
|---|---|---|
| Input identity and preservation of original nodes, labels, features and base edges | Bindings for graph fingerprints, provenance, initializations, checkpoints and receipts. Stage F materialization preserves E2 | This does not establish semantic ground truth for public labels or support direct comparisons across label versions |
| Declaration identity and scope | symbol_table and call_binding, with safeguards for historical scoping rules and binding of terminating built-ins | No complete Solidity type system. Uncertain bindings trigger function-level fallback |
| Scalar DEF/USE | Parameters, explicit scalar declarations and assignments, compound assignments, increments and decrements, pure reads and explicit returns | Exact tuple value correspondence and propagation of implicit return values remain incomplete. Limited support for side effects in complex expressions |
| Independent semantic CFG | Forward execution paths, branches, loops and termination. Used only as an intermediate analysis representation | Preserves the model CFG/CG. Reaching definitions exclude reflected model edges |
| Scalar reaching definitions | KILL, union across branches, loop fixed points and direct def–use links | No transitive closure or complete interprocedural taint propagation |
| State locations | Unambiguously bound state scalars and simple mappings in the same source, with restricted inheritance and version evidence | Incomplete analysis of storage slots, structs, arrays, complex references and aliases |
| State reaching definitions | EXACT/MAY/UNKNOWN, unknown entry state, strong and weak updates, call HAVOC | Only facts with definite locations meeting projection criteria are materialized. Unknown entry state is never assigned a fictitious interprocedural definition |
| STATE_DEF_USE | Intraprocedural reaching write → read with state-location evidence | No cross-transaction or interprocedural summaries. CFG reachability alone cannot prove path satisfiability by SMT |
| STATE_ACCESS_ORDER | Order of accesses to the same state location and associated witnesses | Expresses ordering alone, without implying a def–use link or vulnerability |
| EXTERNAL_CALL_BEFORE_STATE_WRITE | Supported external call → subsequent state write | Joint experiments cannot isolate the contributions of the two ordering relations. The fixed access control graph has no edges of this type |
| Projection onto the original HCG | AST and preprocessing identity checks, exact endpoints, merging identical relations at the same endpoints with a separate fact table | Missing nodes cannot be inferred from the nearest source line. Facts within one node do not create extra model self-loops |
| Model integration | Stage F retains the forward direction for four relations. e23_pilot uses the original HGT core and registers the canonical schema | Direct use of the legacy training entry point risks reflecting state edges. See ENTRY_POINTS.md |
| Experiments | Complete single-seed CV validation of E2/E3a/E3b on two vulnerability categories with 5 contract folds and 10 node folds | Neither independent generalization nor gains across all seven categories have been established. Scoring units are HCG nodes |
| Modifiers and control dependence | Modifier invocations currently trigger fallback. Separate control dependence analysis is absent | Future work requires prior verification of bindings, execution order and projection feasibility |
| Interprocedural summaries, reverse DDG and separate encoder | Candidates awaiting implementation | Outside the requirements for steps 1 and 2 of this stage |

Primary source evidence
- `scripts/DFG/symbol_table.py`, `access_extractor.py`, `semantic_cfg.py`, `reaching_definitions.py`, `projection.py`.
- `scripts/DFG/state/locations.py`, `access.py`, `reaching_definitions.py:8–21,43–71`.
- `scripts/DFG/state/stage_f/binding.py:7–48`, `analyzer.py:14–38,83–94`.
- `scripts/DFG/state/stage_f/projection.py:10–18,19–46,47–58`.
- `scripts/DFG/state/stage_f/model_adapter.py:4–21`, `experiments/e23_pilot/model.py:29–81`.

## 2. Historical changes in E numbering

| Document or experimental stage | E0 | E1 | E2 | E3 / E3a / E3b |
|---|---|---|---|---|
| Original high-level Code Design Guide, lines 1730–1767 | Original CFG+CG | Add DDG | Planned reverse DDG | E3 planned internal call summaries |
| Initial formal scalar experiment | Fixed original HCG | Initial scalar DATA_DEF_USE | No corresponding designation at this stage | Inapplicable |
| Completed Stage G/H experiments | E0/E1 retained for historical reference only | Historical reference only | Corrected scalar DATA_DEF_USE | E3a=E2+STATE_DEF_USE and E3b=E3a+both ordering relations |

Completion of Stage H E2/E3 **does not establish completion of the earlier reverse DDG and interprocedural summary proposals**. All four added relations are forward, excluding REV_DATA_DEF_USE. Historical E0/E1 used a different initialization procedure and can serve only as explicitly qualified historical references.

## 3. Conclusions supported by current results

See `../artifacts/paper_kfold/stage_h2_v1/E2_E3_COMPLETE_ABLATION_REPORT.md` for all 90 model results. Predicted contract classes were unchanged at the best checkpoint. Mean node gains were small and inconsistent between best and last. Coverage records show sparse node-level state def–use links concentrated in constructors. Sparsity alone provides no evidence that state dependencies lack value.

First audit whether existing relations capture actual behavior, project successfully and reach targets along the actual message directions. Then assess relation contributions through fixed-weight interventions. These interventions leave labels unchanged and exclude retraining, so they differ from full training ablations. The current scores alone do not justify adding reverse relations, modifying HGT or expanding to the other five categories.

## 4. Scope of this revision

This document, ENTRY_POINTS.md, modifier_scope.md and entry_validation.py provide supplementary documentation and validation. The original design, README, frozen training code, input graphs, labels, tokens, folds, plans and seals remain unchanged.
