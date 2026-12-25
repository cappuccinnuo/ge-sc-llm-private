# Traditional detection

[Start with one tool on a clean computer](shared/README.md). The four native adapters
have separate environments, upstream verification, decisions, caches and reports.
Only the data API, verified compiler acquisition, [parser source](../envs/tool-cfg/README.md),
node coordinates and evaluation conventions are shared.

| Method | RHDA comparison | First check |
| --- | --- | --- |
| [Slither](slither/README.md) | Contract, Table 3 | [Run both tasks](slither/README.md) in strict or MANDO mode |
| [SmartCheck](smartcheck/README.md) | Contract, Table 3 | [Build and check](../envs/tool-smartcheck/README.md) or [replay Table IV](smartcheck/REPLAY.md) |
| [Mythril](mythril/README.md) | Additional candidate, both tasks | [Verify the two environments](../envs/tool-mythril/README.md) and check native coverage |
| [Securify 1.0](securify/README.md) | Additional candidate, both tasks | [Prepare the runtime](../envs/tool-securify/README.md) or [replay MANDO Table IV](securify/mando2022/README.md) |
| [Oyente](oyente/README.md) | Additional candidate, archived results for both tasks | [Install independently](../envs/tool-oyente/README.md) or [replay Table IV](oyente/mando2022/README.md) |

The [registry](../registry.csv) records the scope of the main comparison.
A tool can also enter a separate localization comparison once the mapping,
source coordinates and coverage have been verified for that dataset and category.
Keep the RHDA membership unchanged when adding supplementary tables.

## Published comparisons

| Study | Where the conventional tools appear |
| --- | --- |
| [RHDA](https://doi.org/10.1016/j.engappai.2026.116074), Tables 3, 5 and 8 | Table 3 reports Slither and SmartCheck at contract level. Table 5 compares learning methods. Table 8 describes the tools' localization capability. |
| [SmartScope](https://doi.org/10.1016/j.eswa.2025.129857), Table 6 | Contract decisions for reentrancy, timestamp dependence and infinite loops. Unsupported cells are marked with a dash. |
| [MANDO-HGT](https://hoanghnguyen.com/assets/pdf/nguyen2023msr.pdf), Section V-C and Table III | Six traditional tools including Slither and SmartCheck in the line-level comparison. |
| [MANDO-LLM](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf), Sections 5.1 and 5.3, Tables 5 and 6 | Traditional tools on buggy contracts from A and B in the line-level tables. The learned localization head classifies graph nodes. |
| [Salzano et al.](https://doi.org/10.1007/s10664-026-10867-7), Section 5.2.4 | Map reports to categories and check location against the reference when the tool supplies one. |
| [SmarTrim](https://ku-formal.github.io/assets/pdf/fse26-smartrim.pdf), Table 1 | Slither 0.11.3 has separate function and line results where supported. For reentrancy the table gives function counts and marks the line cells N/A. |

## MANDO comparison

[Slither](slither/README.md#choose-a-protocol), [SmartCheck](smartcheck/README.md#choose-a-comparison),
[Mythril](mythril/README.md) and [Securify](securify/README.md) each share one tool-specific
alert set in MANDO mode across seven category subsets. All four score CFG nodes for localization and files
for detection. Label both outputs as category-agnostic. The paired typed mode
requires a matching category and reports a shared control on the same files. The strict
policy below continues to apply to the original contract and source-line tables.

Securify maps violations to access control, front running, reentrancy and
unchecked low-level calls in `strict` and `mando_typed`. The other three categories
remain unsupported in those modes. The separate [MANDO 2022 replay](securify/mando2022/README.md)
scores 128 historical file/category entries using archived Securify results.
Keep those scores separate from fresh runs on A, B and B2R. For example, A
has 423 eligible localization entries across all seven categories.

## Live reporting policy

Use [the shared scoring policy](../evaluation/README.md#primary-scores-and-coverage)
for all three modes and both tasks. Include timeouts, compilation failures
and missing results as empty predictions in `metrics`. Report `success_only`
and `coverage` beside the primary score. Check the cell's `unit` and
`fallback_files` when graph extraction fails.

For a fixed version and configuration, retain a raw outcome once per distinct
input with identical bytes, compiler, dependencies and options. Join outcomes
to the [shared test folds](../common/README.md). Do not fit or tune on test folds.

- **Contract comparison** uses all eligible positive and negative files.
  Strict and typed modes require a retained finding mapped to the target
  category. Standalone `mando` and the paired unrestricted control accept
  any retained finding. Record exclusions and failures separately.
- **Supplementary localization** uses eligible positive files, including
  misses. Strict mode compares distinct source lines against the original
  annotations. The two MANDO modes compare masks of overlapping nodes
  and preserve repeated spans. Report the cell's unit with its score.
- **Reporting** keeps graph-node metrics distinct from source-line metrics.
  Show per-category precision, recall, positive-class F1 and coverage. Compare
  averages over the same supported categories, folds and files. Publish the
  [failure policy](../evaluation/README.md) alongside the results.
