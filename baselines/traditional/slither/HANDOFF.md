# Slither reproduction handoff

**Measurement status on 2026-12-24.** Three modes support A, B and B2R. The existing
[A run](#dataset-a-run-and-diagnostics) in `mando` has four failed file/category
pairs. The paired `mando_typed` comparison has passed synthetic and metadata
checks. Corpus scores for that mode are pending. The [registry](../../registry.csv)
records the RHDA Table 3 comparison slot. Slither localization is supplementary.

| Mode | Checks | Contract decision | Localization | Scope |
| --- | ---: | --- | --- | --- |
| `strict` | 13 | Match the local strict rule table | Distinct statement lines | Five categories |
| `mando` | 16 | Any retained check | Any retained range overlapping a CFG node | Seven subsets |
| `mando_typed` | Same 16 | Match the target category | Only matching ranges on the same CFG nodes | Five categories and a paired unrestricted control |

## Live scoring update on 2026-12-25

Check for `failure_policy=empty_prediction_v1` in each new report. In `strict`,
`mando` and `mando_typed`, use `metrics` across all eligible files for the
primary comparison. A timeout, compilation error, tool error or missing or
invalid result yields a negative contract decision and no predicted locations.
A completed analysis with zero retained findings also predicts nothing and
counts as a success. Report `analyzed`, `files` and `coverage` beside each score.
The [shared policy](../../evaluation/README.md#primary-scores-and-coverage)
defines `success_counts`, `success_only` and the pooled MANDO diagnostics.

Strict localization charges one miss per distinct annotated line. When a
MANDO worker fails, the runner requests coordinates separately for localization
using the same per-call timeout. This can add one CFG pass per failed unit.
Both typed arms share those coordinates. Count all positive nodes as misses,
including duplicate spans. If no graph is available, count one miss per
distinct annotated line, infer no clean nodes and disclose `fallback_files`
and `fallback_fn`. AR and FR stay unsupported in strict and typed reports.

The [128-entry replay](mando2022/README.md) still uses its frozen masks and
pooled counts. Use the policy above for current measurements. The earlier
observations below document the revisions that produced them.

The [offline checks](../../evaluation/README.md#verify-the-scoring-policy)
covered duplicate positive nodes on a failed file and both paired arms.
On A, two passes with synthetic detector outputs gave identical task scores
after cache reuse. The archival replay output matched its earlier bytes.

## Independent reproduction on 2026-12-24

Start from the [fresh-machine instructions](../../envs/tool-slither/README.md).
The [launcher](run.sh) is tracked on `baselines`. It accepts `prepare`, `plan`,
`run` and a single-mode selection after `plan` or `run`. Use one checkout per
tool. Set `DATASET` once per shell to A, B or B2R. A is the default. A new
machine needs no previous tool directory, exported detector results, generated
graphs or model weights. A source checkout requires read access to this repository.

```bash
cd "$HOME/slither-a"
export DATASET=A
bash baselines/traditional/slither/run.sh prepare &&
bash baselines/traditional/slither/run.sh plan &&
bash baselines/traditional/slither/run.sh run
```

The A selection is [A.paths](A.paths). An existing checkout retains prior
user selections. A new one includes only this private adapter, its environment
and the shared inputs and utilities. See the [common guide](../shared/README.md)
for B, B2R, exact placement of caches and failure recovery. Keep the same
`DATASET` for a resumed run. The shell entry point stores A logs and results in
`baselines/.work/slither-a/`. The Python CLI retains its earlier defaults.

### Release layout and compatibility

The [540-file official release](../../envs/tool-cfg/UPSTREAM.md) moved from
`traditional/slither/upstream` to [the shared source directory](../../envs/tool-cfg/upstream/).
The Git tree ID remained `a16757d751324941316d673ba6322f11ce0c0ef8`.
Slither checks the isolated import, the version and all file identities in
its own `.venv-slither`. The new setup requires no Java or Mythril installation.
Only this adapter invokes the Slither detector APIs. The [shared code](../shared/coordinates.py)
owns node enumeration, span validation and mask construction. The strict
projection continues to use its 13 checks. MANDO retains 16 checks, the first
element policy and the original typed mapping. AR and FR remain unsupported
in strict and typed. The seven untyped columns retain their original meaning.

The launcher runs the modes serially, preserving separate caches for strict,
MANDO and typed. A changed node implementation invalidates the corresponding
node cache. Check all three `both.json` files even if a previous mode failed.
The historical `~/slither_update.sh` and old detached revision helpers describe
earlier installations. For the current tracking branch use the
[fresh CPU guide](FRESH_CPU.md) and the tracked `run.sh`. Keep old runs separate.

### Verification of the migration

The reference was [50914dc](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/50914dcba5cffe6fd7f8f8f38ba6266da19153e4).
That migration preserved the input API, splits, evaluator and category
selections. The default remains one shuffled five-fold assignment by file,
seed 42. The headline is the equal-weight fold mean. MANDO reports also keep
pooled counts. The typed comparison still includes the untyped decision on
the paired population. Unsupported and incomplete cells retain their status.

| Linux x86-64 check | Result |
| --- | --- |
| Dedicated sparse checkout | Preparation and all three plans passed for A, B and B2R with the other two adapters absent. B2R was prepared before B. The checks used the registered B and B2R source caches. |
| GitHub checkout at [613123d](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/613123dde0dd816f030b990f7dfb5a3f73bff521) | A fresh partial clone with a verified compiler cache passed A preparation and all three plans. The installation verified the 540-file source and reported 0.11.3. All three historical replay tests passed. Neither the Mythril nor the SmartCheck adapter or environment was present. |
| Selected population | The seven-subset preflight prepared 743, 1,115 and 2,545 units using 20, 53 and 56 compiler versions for A, B and B2R respectively. Strict and typed coverage can be smaller. |
| Compiler recovery | A separate empty store fetched all 57 distinct releases in one Git pack. SHA-256 checks passed. The repeat fetched zero objects. |
| Original versus current | Native synthetic fixtures for all three tools and all 27 dataset, tool and mode plans gave identical serialized task records and paired controls. The comparison excluded timing, absolute paths and environment identities. |
| Dataset A report replay | Injected synthetic observations exercised the launcher, both tasks, all three modes, the real split and cache reuse. The second pass required no fresh observations. |
| Full checkout | 79 tests passed with the three native checks and the Mythril grid check enabled. [Portability tests](../../tests/test_portability.py) freeze plan digests, import boundaries, neutral historical labels and snapshot integrity. |

These are installation, fixture and scoring checks. A full native measurement
on the current three corpora remains separate. Preserve the revision, versions,
coverage, failed inputs and individual reports before comparing scores.
Windows and a physical WSL2 machine were outside the Linux test environment.

## Work recorded

| Revision | What changed |
| --- | --- |
| [e576848](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/e576848c48d1853bcf5f46e8d103cc2c01f41057) | Adapted Slither 0.11.3 using a PyPI installation. Added the shared source views, five-fold protocols, binary evaluator, cache, tests and category mapping. |
| [7fdb973](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/7fdb9733092bc0aa34cf67298928da89e2592691) | Imported the original package and build files under [upstream](../../envs/tool-cfg/upstream/) from the pinned release. All 540 Git blob IDs match. |
| [40b8ffb](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/40b8ffb675e45e39f94084db62951ebd35428402) | Replaced the PyPI requirement with an editable installation of the vendored checkout. Added source and import checks before preparation, recorded source identities in reports and included them in cache keys. Added the setup script and handoff tests. |
| [7bca654](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/7bca654df6d946a773e73a1f03f4a796e18b782c) | Added the independent DSAA 2022 historical Table IV replay. |
| [9c700a1](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/9c700a110f6f18c30aad8483a7e9d8156a8265b2) | Added `--mode mando` for the seven benchmark subsets and both tasks, with distinct caches and reports. Kept the original strict mode as the default. |
| [282401f](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/282401f49c37d75837f9ea85afbbb77f55cfad05) | Restored the original A bytes under `baselines/datasets/A`, preserved the split digest and migrated the sparse CPU checkout. |
| [3bd77cf](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/3bd77cff9d26678c08ff5802e85c983d7bd6a7c5) | Added `mando_typed`, its independent cache, paired scores, regression tests and a scoped CPU launcher upgrade. |

The [source inventory](UPSTREAM.md) pins `crytic/slither` tag `0.11.3` at
`f571b6b666d22045ae27dd1fc99024e3f951f1ee`. Preserve the [AGPL-3.0 license](../../envs/tool-cfg/upstream/LICENSE)
and keep upstream files unchanged. Slither 0.11.3 was selected for this comparison.
The precise analyzer versions and mappings used in RHDA and MANDO-LLM remain unconfirmed.

## Local adaptations

| File | Responsibility |
| --- | --- |
| [verify.py](verify.py) | Compare all source files with the inventory. Check where the isolated Python interpreter resolves Slither. A different checkout or ordinary wheel with the same version fails the check. |
| [tool.py](tool.py) | Pin the analyzer and compiler frontend, reuse the compiler store, run upstream Slither in an isolated process, and distinguish timeouts, compilation failures, tool errors and invalid output. |
| [projection.py](projection.py) | Map 13 official checks to AC, DoS, RE, TM and UL. Leave AR and FR unsupported. Keep distinct original statement lines and exclude dependency lines and imported code. |
| [mando_worker.py](mando_worker.py) | Use the pinned 16-check allowlist and extract the first report elements and CFG node ranges in one isolated Slither invocation. |
| [mando.py](mando.py) | Validate locations, preserve the check and range per finding, filter for the target where requested, and project reference and prediction masks independently onto ordered nodes. |
| [scoring.py](../../evaluation/scoring.py) | Optionally accept explicit binary masks, count TN and report pooled and fold-mean positive and macro scores. |
| [runner.py](runner.py) | Verify all selected sources, reuse successful decisions across equivalent units and folds, and pass predictions to the common evaluator. |
| [__main__.py](__main__.py) | Expose mode, dataset, task, split, work directory, source mirror, preparation and timeout options. |
| [upgrade_typed.sh](upgrade_typed.sh) | Upgrade the detached CPU checkout from 282401f. Back up and repin only the known WSL launcher. Keep existing sources, tools, sparse paths and results. |

No upstream detector logic was changed. The [category mapping](README.md#predeclared-category-mapping)
and evidence policy are local evaluation decisions. In strict mode, a coarse AC report can
make a file positive without identifying a line. Strict localization never expands
function spans. All modes use eligible positives for localization. The file task
includes negatives.
Check [coverage and failure handling](../../evaluation/README.md) before comparing F1.

## Reproduce and verify

For a new machine, [the sparse instructions](FRESH_CPU.md) select only the
requested data. B2R preparation requires both `hcg/datasets/dataset_b_compiled/`
and `hcg/datasets/dataset_b2r_compiled/`. The B2R manifest refers to 504
distinct files in the first directory and 189 in the second. A plan checks
the split without opening these files. See the [older launcher workaround](README.md#b2r-on-the-older-sparse-wsl-checkout)
when switching directly from A to B2R.

The lower-level commands below assume a full checkout with the compiler and input stores selected for the Python CLI.
Use the repository root in Linux or WSL2 with Python 3.12. One clone contains
the adapter and the full Slither package. Keep the legacy graph environment separate.

```bash
bash baselines/envs/tool-slither/setup.sh
source baselines/.venv-slither/bin/activate
python -m baselines.traditional.slither.verify
SLITHER_SMOKE=1 python -m unittest discover -s baselines/tests -v
for dataset in A B B2R; do
    python -m baselines.traditional.slither --mode mando --dataset "$dataset" --plan
    python -m baselines.traditional.slither --mode mando_typed --dataset "$dataset" --plan
done
python -m baselines.traditional.slither --mode mando_typed --dataset A --task both --fetch
python -m baselines.traditional.slither --mode mando --dataset B2R --task both --fetch
python -m baselines.traditional.slither --mode strict --dataset B2R --task both --fetch
```

The native smoke test uses two synthetic source variants across five folds.
It checks a positive case, a clean case, both evaluation levels and replay under
a different assignment. The test may fetch pinned solc 0.4.25. The [run guide](README.md)
describes the real corpus commands and [source inputs](../../datasets/README.md).
The default random split remains `file_kfold5` with seed 42.

The report under `baselines/.work/slither/` includes the Slither commit and package tree
in `settings.environment`. Results from the previous wheel-based setup use a different
cache identity. Use a separate `--work` directory to preserve a previous report.

## Verification record

On 2026-12-20, the Linux x86-64 check used Python 3.12.16, Slither 0.11.3,
crytic-compile 0.3.11, scikit-learn 1.8.0 and solc 0.4.25 for the synthetic fixtures.

- A clean setup and an upgrade from the 0.11.3 wheel both resolved the package
  inside this checkout. The old wheel alone failed the import check as intended.
- All 540 files matched the pinned blob IDs. The Git tree for `tool-cfg/upstream/slither/`
  matched the official package, including executable bits.
- All 28 baseline tests passed with the native smoke test enabled. The second
  assignment reused both cached outcomes.
- The default plans for A, B and B2R matched the previous plans byte for byte.
  These checks establish metadata and fixture behavior only.

## MANDO 2022 historical comparison

Added a separate [Table IV replay](mando2022/README.md) with pinned public inputs,
file-local node masks, an offline scorer and an independent archive verifier. The
reconstruction matches 14 displayed values. The FR positive F1 falls from 25.806%
to zero when matching by category. Keep this diagnostic separate from the live 0.11.3
adapter, its failure handling, caches, file folds and original-line comparison.
No Slither rule was added or relabelled.

## MANDO mode on Slither 0.11.3

The [run guide](README.md#mando-evaluation-on-slither-0113) describes the
projection, supported populations and report fields. This is a port of the
reconstructed historical evaluation to the current binary and registered splits.
The live run uses the selected dataset and records failures separately from
successful empty reports. The 0.11.3 node population may differ from a legacy graph.
Compare methods on matched nodes and masks before attributing an F1 difference
to the detector.

- Retain the non-ignored SmartBugs IDs, including `Other`, and translate
  `arbitrary-send` to `arbitrary-send-eth`. Keep the entire first element range.
  The scope is identical in all seven subsets. AR and FR get no custom rules.
- For the MANDO line task, the unit is a CFG node. Preserve repeated spans and
  function nodes. A single overlapping line suffices for each mask. A positive
  node may match a finding from a different category.
- The **contract task is a local extension** of the shared alert decision.
  It predicts positive for a file with any eligible finding. Neither metric
  establishes that the analyzer identified the target vulnerability type.
- Keep reports under `baselines/.work/slither/mando/` separate from strict
  reports under `baselines/.work/slither/<dataset>/`. Use `pooled_metrics` for
  the historical counting convention and `metrics` for the common five-fold mean.
  Inspect `files_without_positive_nodes` and `positives_without_lines`. Check
  the per-cell `unit` for `cfg_node_with_line_fallback` when a reference graph
  is missing or empty. Analyzer failures remain uncached.

### 2026-12-22 verification

The Python 3.12.16 environment passed dependency and source checks. All 38
tests passed with native smoke tests enabled, including the new
[projection and scoring tests](../../tests/test_slither_mando.py) and
[synthetic integration test](../../tests/test_slither_mando_native.py).

- Both modes ran on synthetic inputs with solc 0.4.25. The MANDO fixture
  exercised seven categories, two tasks and five folds for each dataset interface.
  Two unique compilations were reused across category copies and changed folds.
  Moving the AR label to a different function left the shared file prediction
  unchanged and removed the AR node hits.
- Feeding archived masks into the new counter reproduced the reference TP, FP,
  FN and TN for every category and all 14 archived F1 values. This is a scoring
  regression test. The live worker did not generate those archived observations.
- The default strict plans matched their pre-change output byte for byte.
  Random, stratified and content-grouped metadata checks passed for all three
  datasets. MANDO plans contained 846/423, 1,760/881 and 3,818/1,891 contract
  and localization pairs for A, B and B2R respectively. No eligible reference
  lines intersected imported-line masks. The later A run is recorded below.

### 2026-12-22 shared Dataset A repair

The legacy experiment tree at `9c700a1` contains 22 translated source paths
whose bytes differ from the reference, including `access_control/buggy_3.sol`.
The [shared snapshot](../../datasets/README.md) reuses the seven original Git
trees from `6381161` and the 21 verified metadata blobs from `9c700a1`.
The provider preserves the original metadata IDs in the split digest.
Slither, its detector settings, labels, evaluation and upstream files are unchanged.

- Verified all 846 source paths against their individual SHA-256 values.
  The 750 origins and 423 localization pairs retain the global assignment
  `ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2`.
  Substituting the translated example reproduced the original error. Removing
  the file also stopped verification.
- A local partial-clone fixture with a substitute parent ID passed the
  [CPU upgrade](pull_cpu.sh), repeat execution, local mirror backup, eight
  launcher checks and plans for both modes without the legacy A paths.
  All 20 Slither and replay tests passed with the B and B2R metadata present.
  The two cross-dataset plan checks require those optional inputs.
  These checks produced no full-corpus scores.

## Dataset A run and diagnostics

The following observations come from the reported WSL run and its read-only
cache audit. The original workstation cache stays local. The three sources of
information play different roles.

1. [The provider](../../common/datasets.py) reads the MANDO-LLM contract targets
   from `graph_labels.json`. It takes lines of the current category from
   `annotations_original.json` and verifies the original coordinates against
   the manifest. No labels or category IDs go to the worker.
2. A contains 128 Curated and 295 SolidiFI positive file/category pairs.
   The counts in AC, AR, DoS, FR, RE, TM, UL order are 17/15/6/4/31/5/50
   and 40/45/40/40/40/45/45 respectively. The file task adds 423 negatives.
   There are 127 distinct Curated filenames across the seven subsets. Counts
   in the reports refer to pairs, even when byte-identical inputs compile once.
3. The separate [2022 reconstruction](mando2022/README.md) matched 56 archived
   reports to 128 Curated entries and assumed empty predictions for the other
   72. Together with whole-percent Buggy-F1 and one-decimal Macro-F1 rounding,
   this reproduced all 14 printed values. The authors' exact scorer, number
   of independent tool runs and averaging procedure remain unconfirmed.
   The live scorer records its own failure reasons and coverage.

### WSL evidence at 282401f

This table predates the live scoring update. N/A in the RE and UL rows
records the old reporting policy. Preserve this report and rerun with
compatible caches for the new scores. Aggregate coverage alone cannot
reconstruct the missed node counts.

On 2026-12-22, `bash ~/slither_update.sh A mando` used Slither 0.11.3 on
the registered five folds. The log suffix was `A-mando-20261222-073348-19092.log`.
The run attempted 743 distinct units with zero cache hits. The report was
`~/slither-cpu-40b8ffb/results/mando/A/file_kfold5/ca1a38d47efc1451/both.json`.
The reported file coverage was 842/846 for contracts and 419/423 for
localization. These are file/category counts. Reaching 743/743 attempts
does not imply complete scoring.

| Category | Contract coverage | Contract Buggy-F1 | Line coverage | Node Buggy-F1 |
| --- | ---: | ---: | ---: | ---: |
| AC | 114/114 | 0.7617 | 57/57 | 0.9483 |
| AR | 120/120 | 0.7028 | 60/60 | 0.3330 |
| DoS | 92/92 | 0.8256 | 46/46 | 0.6635 |
| FR | 88/88 | 0.8376 | 44/44 | 0.0136 |
| RE | 139/142 | N/A | 68/71 | N/A |
| TM | 100/100 | 0.8343 | 50/50 | 0.9498 |
| UL | 189/190 | N/A | 94/95 | N/A |

Scores above are equal-weight fold means. The RE and UL cells remain
incomplete on both tasks. The four `tool_error` entries were in fold index 2,
all Curated positives. The affected basenames were `reentrancy_bonus.sol`,
`reentrancy_cross_function.sol`, `reentrancy_insecure.sol` and
`0x89c1b3807d4c67df034fffb62f3509561218d30b.sol` (UL).
The failure category alone does not identify the underlying cause.

### Curated diagnostic and cache audit

The separate local `slither_contract_128.py` audit reproduced every saved
contract count and fold before selecting the Curated filenames from the
[archive manifest](mando2022/manifest.json). Among 124 successful positives,
93 triggered a retained finding (75.00% recall on successes). A diagnostic
1:1 control selected equally many negatives per category and original fold
as the **eligible** Curated positives. It ranked negatives by ascending
SHA-256 of the UTF-8 string `curated128-v1/42/{category}/{fold}/{filename}`,
breaking ties by filename, before inspecting predictions. The successful
252/256 pairs gave TP/FP/FN/TN = 93/42/31/86, pooled Buggy-F1 71.81% and
binary Macro-F1 71.01%. These are success-only diagnostics for this particular
control. They do not replace the registered report or establish a published
contract-level Slither result.

Subtracting the Curated counts from the unique integer counts compatible with
the reported full-A pooled scores and class sizes implied that all 295
SolidiFI positives raised a retained alert. This is an inference about
unrestricted file alerts. It gives no evidence that every injected type or
location matched. Check typed scores separately.

The first external versions of `slither_contract_128.py` and
`slither_line_audit.py` looked up a raw settings object instead of its digest.
This could cause a mismatch at the first category even with a correct cache.
The corrected lookup mirrors [runner.py](runner.py).

```python
settings_hash = digest(report["settings"])
key = digest([settings_hash, source_sha256, version, solc_sha256, imports])
```

Use the original report's compiler and settings, the A import mask `[]`,
and the matching mode directory. Check the cache key, prediction checksum
and fold counts before regrouping. The two external scripts read the original
`mando` cache only. They are optional local diagnostics, outside the benchmark.

## Typed MANDO comparison

The aim is to measure the effect of one change, requiring the check to match
the target category. Use the two arms inside a single `mando_typed` report.
Both use the 16 original checks and the same first reported element, import
mask, CFG and function nodes, labels, folds, successes and failures.

- [The mapping](README.md#paired-category-comparison) uses the pinned
  SmartBugs CSV at `f7b1728df62740f7e043f8f86645ad3a60465793`, Git blob
  `a54d13b23e494e2f474552849740921928d3b543`. AC, DoS, RE, TM and UL have
  4, 1, 3, 1 and 2 check IDs respectively. Five `Other` checks remain available
  to the control only. AR and FR have no mapped check. Plans use null,
  reports use `unsupported`, and neither arm falls back to unrestricted
  scoring for those categories.
- Preserve `reentrancy-benign` and the historical UL mapping
  (`low-level-calls` and `unused-return`). The 13 strict rules share just
  eight IDs with the 16 MANDO checks. Switching to strict also changes the
  evidence and localization unit, so it cannot isolate category matching.
- The [Durieux/SmartBugs scorer](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L97-L111)
  checks both category and annotated source line. Here a matching finding can
  flag the contract without an exact location. For localization, a reference
  and a prediction can overlap different lines of the same function node.
  This is a local controlled comparison using the historical map.
- The worker compiles each distinct input once. The new checksummed
  `by_check` record stores a shared ordered list of node spans and a list
  of (check, lines) observations per finding. Apply category matching
  **before** taking the union. This allows one source to be scored for
  multiple categories without another compilation. The older `shared` cache
  stores separate check IDs and a union of lines. It cannot recover their
  association. A first typed run needs a fresh pass. No previous cache is
  deleted or converted.
- The typed projection ID is `mando-typed-first-element-cfg-v1`.
  Settings include the mapping, unmapped checks, mapping blob, worker digest
  and environment. Reuse a success across equivalent inputs or changed folds.
  A failed analysis is uncached and affects both arms identically.

### Reading a typed run

For A, expect 638 contract and 319 localization pairs before failures.
For B and B2R, expect 1,191/593 and 2,112/1,041. The full inventory banner
still covers seven subsets. The WSL report for A is
`~/slither-cpu-40b8ffb/results/mando_typed/A/file_kfold5/ca1a38d47efc1451/both.json`.

1. Check `mode=mando_typed`, `category_matching=true`, `line=cfg_node` and the
   split digest. Compare `tasks` with `untyped_control.tasks` over the same
   five subsets. The unrestricted control uses exactly this run's observations.
2. `F1` and `control-F1` are equally weighted means of five positive-class
   F1 scores. `delta-pp` is 100 times their difference, typed minus control.
   Within each fold, `macro_f1` averages the buggy and clean F1 values.
   For pooled F1 compare `pooled_metrics` on both sides. Do not substitute a
   seven-category average or mix the 128-entry control with the registered A run.
3. Inspect `files`, `analyzed`, `failures`, `units` and the five folds.
   `incomplete` flags partial coverage. Primary scores remain numeric and
   the command finishes normally. `success_only` is null if a fold has no
   successes. `pooled_success_only` needs at least one success overall.
   A rerun retries failures. Invalid inputs and corrupt caches still stop the run.

### Operations and verification

The repaired A checkout needs no environment rebuild. The CPU helper verifies
the detached parent, lock, clean worktree, environment and dataset tree IDs
before switching. It preserves the previous launcher in a backup directory and
leaves custom launchers unchanged. Reuse `MANDOHGT_WORK=~/slither-cpu-40b8ffb/tools`
for the local compiler store. An earlier reset while obtaining solc 0.4.19
occurred before scoring. The local recovery helper staged pinned binaries in
`$MANDOHGT_WORK/solc`. Retain executable permissions and SHA-256 verification.
Use `--prepare-only --fetch` to check inputs before an online run or omit
`--fetch` to require an offline cache.

On 2026-12-23 all 28 tests in the five modules below passed with Python 3.12.16,
the 540 verified upstream files, crytic-compile 0.3.11 and solc 0.4.25.
Run this selection from a checkout with the shared metadata for A, B and B2R.
The sparse WSL launcher runs ten checks that need no B or B2R metadata.

```bash
SLITHER_SMOKE=1 python -B -m unittest -v \
    baselines.tests.test_mando2022_replay baselines.tests.test_scoring \
    baselines.tests.test_slither baselines.tests.test_slither_mando \
    baselines.tests.test_slither_mando_native
```

The synthetic native test compared typed and unrestricted predictions across
all three dataset interfaces, including cache reuse on changed assignments.
The tests cover mixed-category findings on one source, import-only findings,
duplicate node spans, unsupported categories, retries and cache corruption.
The original strict and MANDO plans matched the parent on A, B and B2R.
An additional check compared 500 generated worker outputs with the parent
projector. All shared results and all 2,500 category-filtered projections agreed.
An isolated sparse checkout with substitute commit IDs exercised launcher
backup, repeat upgrades, rejection of tracked changes and all three A plans.
These checks supply no new corpus scores.

### New computer guide verification

The earlier CPU guide targeted the executable revision `3bd77cf`.
A local Git fixture used the verified adapter and manifests with a substitute
commit ID. A fresh Python 3.12.16 environment passed the 540-file check and
ten tests with a cached native solc 0.4.25. The documented launcher passed all
nine dataset and mode plans. Git's sparse selection was checked against the
repository paths, including both B2R source directories when starting without B.
This covers the Linux setup and selection logic. Windows installation, private
GitHub sign-in, the optional Python download and full corpus runs were outside
that test.

## Next verification

Run the paired evaluation on the selected corpus. Record revision, environment,
split, coverage, elapsed time and both arms before drawing conclusions.
Keep unsupported categories visible. Preserve incomplete reports for diagnosis
and keep local caches and raw contract copies out of Git.
