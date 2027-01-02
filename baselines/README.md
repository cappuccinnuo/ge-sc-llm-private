# SemGraph baseline comparisons

**One-tool CPU checkouts.** Follow the [portable Linux and WSL2 guide](traditional/shared/README.md)
to pull, install and run Slither, SmartCheck, Mythril or Securify independently.
All four launchers support A, B and B2R with both evaluation tasks.
The separate [Oyente offline setup](envs/tool-oyente/README.md) reproduces
[archived scores for A](traditional/oyente/SCORES.md) and [MANDO Table IV](traditional/oyente/mando2022/README.md).
It accepts existing observations for the registered A, B and B2R splits.
The [live scoring policy](evaluation/README.md#primary-scores-and-coverage)
uses empty predictions for failed observations. Every supported result
includes primary scores, success-only diagnostics and coverage.

This branch organizes the SemGraph comparison by **method family** and **evaluation task**.
Both families use the [shared input interface](common/README.md) for A, B and B2R.
[Slither 0.11.3](traditional/slither/README.md) supports contract detection and a
supplementary source-line evaluation in strict mode. Its optional MANDO mode
uses shared alerts for seven file subsets and graph-node localization.
[SmartCheck v2.0](traditional/smartcheck/README.md) provides strict, shared
and type-matched modes with a separate [historical replay](traditional/smartcheck/REPLAY.md).
[Mythril 0.24.8](traditional/mythril/README.md) adds both tasks for all seven categories
as a separate candidate. Its [CPU setup](envs/tool-mythril/README.md) isolates the
native release from the scoring and CFG environment. The [Dataset A Git launcher](traditional/mythril/README.md#dataset-a-from-git)
supports a narrow checkout and a combined three-mode run on Linux or WSL2.
[Securify 1.0](traditional/securify/README.md) has a [separate runtime](envs/tool-securify/README.md).
Use its three modes for new measurements. The [128-entry replay](traditional/securify/mando2022/README.md)
recomputes historical MANDO metrics from archived observations without running the detector.
See [Slither setup](envs/tool-slither/README.md), [SmartCheck setup](envs/tool-smartcheck/README.md),
[local source mirrors](datasets/README.md) and the [implementation plan](../docs/baselines_plan.md).

[MVD-HG](deep_learning/shared/mvd_hg/README.md) uses frozen A and B2R folds
for seven category-specific file classifiers and seven localization classifiers.
The [original MVD-HG files](deep_learning/shared/mvd_hg/UPSTREAM.md) ship
with the adapter and are verified locally during setup.
Its [handoff](deep_learning/shared/mvd_hg/HANDOFF.md) distinguishes source-row
prediction from MANDO-HGT reference-node evaluation.

[MANDO-LLM](deep_learning/shared/mando_llm/README.md) uses the same outer
folds and V0 reference nodes on A and B2R. It also reports native HCG node
scores and supports B with native localization. Its
[handoff](deep_learning/shared/mando_llm/HANDOFF.md) documents the paper
and public release settings, training-only validation and local checks.

[SS-GLAN](deep_learning/shared/ss_glan/README.md) uses the shared A and B2R folds
for both classifiers. The [handoff](deep_learning/shared/ss_glan/HANDOFF.md)
documents the verified row mapping, native cleaned-line metrics and V0 scoring.

[MRN-GCN](deep_learning/contract/mrn_gcn/README.md) uses one nested graph per file
for the seven A and B2R contract tasks. Its [standalone launcher](envs/mrn-gcn/README.md)
runs the 70 shared folds with adaptive parallel training.

[MV-SCVD](deep_learning/contract/mv_scvd/README.md) covers the seven contract
tasks on A and B2R with three graph views. Its [handoff](deep_learning/contract/mv_scvd/HANDOFF.md)
separates the frozen five-fold comparison from ten-fold macro scoring.

Each registered method has an English `HANDOFF.md` beside its README. Start
with the [Slither handoff](traditional/slither/HANDOFF.md) for the first working
adapter. Its original source and local changes are tracked separately.

## Find a method

| Method family | Contract detection | Line localization |
| --- | --- | --- |
| [Traditional analysis](traditional/README.md) | Slither, SmartCheck | No traditional rows in RHDA Table 5 |
| [Deep learning](deep_learning/README.md) | [SaferSC, ReGVD, EA-RGCN, MRN-GCN](deep_learning/contract/README.md) and [MANDO-HGT, MVD-HG](deep_learning/shared/README.md) | [GCN, GAT, GraphSAGE, GGNN](deep_learning/line/README.md) and [MANDO-HGT, MVD-HG](deep_learning/shared/README.md) |

The [registry](registry.csv) follows [RHDA](https://doi.org/10.1016/j.engappai.2026.116074),
section 4.2 and Tables 3 and 5. The tables have 8 and 6 comparator rows with 2 methods
in common, giving 12 distinct comparison methods. The paper's own model and eight additional
candidates have a separate scope. See the [task definitions](evaluation/README.md)
before interpreting a paper's use of the term "line-level".

## Reproduction handoffs

Each link opens the method's work log, including existing code, local changes
and the next checks. A planned entry describes outstanding work.

| Method family | Handoffs |
| --- | --- |
| Traditional analysis | [Slither](traditional/slither/HANDOFF.md), [SmartCheck](traditional/smartcheck/HANDOFF.md), [Mythril](traditional/mythril/HANDOFF.md), [Securify](traditional/securify/HANDOFF.md), [Oyente](traditional/oyente/HANDOFF.md) |
| Contract classification | [SaferSC](deep_learning/contract/safersc/HANDOFF.md), [ReGVD](deep_learning/contract/regvd/HANDOFF.md), [EA-RGCN](deep_learning/contract/ea_rgcn/HANDOFF.md), [MRN-GCN](deep_learning/contract/mrn_gcn/HANDOFF.md), [MV-SCVD](deep_learning/contract/mv_scvd/HANDOFF.md) |
| Line localization | [GCN](deep_learning/line/gcn/HANDOFF.md), [GAT](deep_learning/line/gat/HANDOFF.md), [GraphSAGE](deep_learning/line/graphsage/HANDOFF.md), [GGNN](deep_learning/line/ggnn/HANDOFF.md) |
| Both tasks | [MANDO-HGT](deep_learning/shared/mando_hgt/HANDOFF.md), [MVD-HG](deep_learning/shared/mvd_hg/HANDOFF.md), [MANDO](deep_learning/shared/mando/HANDOFF.md), [MANDO-LLM](deep_learning/shared/mando_llm/HANDOFF.md), [SS-GLAN](deep_learning/shared/ss_glan/HANDOFF.md), [GraphCodeBERT](deep_learning/shared/graphcodebert/HANDOFF.md), [RHDA](deep_learning/shared/rhda/HANDOFF.md) |

## Inspect the catalogue

Run these commands from the repository root with Python 3.8 or later.
Listing and the structural check use the standard library. Integration tests
run when scikit-learn is installed.

```bash
python3 -m baselines list --scope rhda --task contract
python3 -m baselines list --scope rhda --task line
python3 -m baselines list --family deep_learning --task contract
python3 -m baselines list --scope candidate
python3 -m baselines check
python3 -m unittest discover -s baselines/tests -v
```

Check one dataset or the full grid with scikit-learn. The same commands work
for both method families without source downloads, CUDA or installed detectors.

```bash
python3 -m baselines check --dataset all
python3 -m baselines check --dataset A
python3 -m baselines inputs --dataset A --category reentrancy --task contract --fold 0
python3 -m baselines inputs --dataset B2R --category reentrancy --task line --fold 0
```

The checks cover 14 category/task combinations per dataset. The original
`check --b2r` remains available. See [shared inputs](common/README.md) for the
Python interface and [traditional tools](traditional/README.md) for a survey
of contract and line comparisons in the literature.

## Register a method

1. Add one row to [registry.csv](registry.csv). Use `traditional` or `deep_learning`.
   The `contract` and `line` flags specify comparison slots. A `no` records an omitted slot,
   without making a claim about other capabilities of the tool.
2. Set `scope=rhda` only for the paper's comparator rows. Use `candidate` for additions.
   Keep the ID stable and give a dual-task model a single directory under `deep_learning/shared/`.
3. Add the method README with the upstream reference, scope and adaptation checks.
   Point to [environment profiles](envs/README.md) for preparation and execution as appropriate.
   A blank field leaves that stage unassigned. Profiles are provisional until tested.
4. Create an English `HANDOFF.md` in the method directory. Record completed work,
   the source revision and license when known, local adaptations, verification
   evidence and remaining work. Update it with each reproduction change.
5. Run the checks above. Update `planned` to `in_progress`, `blocked` or `verified`
   as evidence becomes available. Document task-specific coverage even for a verified method.

See [shared inputs](common/README.md) and [evaluation](evaluation/README.md) for the boundary
between methods and the benchmark.
