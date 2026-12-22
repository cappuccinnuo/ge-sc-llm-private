# Slither reproduction handoff

**Implementation verified, corpus runs pending.** Both modes support A, B and B2R.
The adapter and local source are ready for benchmark runs. Full-corpus scores and
failure rates are still unmeasured. The [registry](../../registry.csv) records the
RHDA Table 3 comparison slot. Slither's line evaluation is an additional experiment.

## Work recorded

| Revision | What changed |
| --- | --- |
| [e576848](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/e576848c48d1853bcf5f46e8d103cc2c01f41057) | Adapted Slither 0.11.3 using a PyPI installation. Added the shared source views, five-fold protocols, binary evaluator, cache, tests and category mapping. |
| [7fdb973](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/7fdb9733092bc0aa34cf67298928da89e2592691) | Imported the original package and build files under [upstream](upstream/) from the pinned release. All 540 Git blob IDs match. |
| Local source integration | Replaced the PyPI requirement with an editable installation of the vendored checkout. Added source and import checks before preparation, recorded source identities in reports and included them in cache keys. Added the setup script and handoff tests. |
| [7bca654](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/7bca654df6d946a773e73a1f03f4a796e18b782c) | Added the independent DSAA 2022 historical Table IV replay. |
| 2026-12-22 | Added `--mode mando` for the seven benchmark subsets and both tasks, with distinct caches and reports. Kept the original strict mode as the default. |

The [source inventory](UPSTREAM.md) pins `crytic/slither` tag `0.11.3` at
`f571b6b666d22045ae27dd1fc99024e3f951f1ee`. Preserve the [AGPL-3.0 license](upstream/LICENSE)
and keep upstream files unchanged. Slither 0.11.3 was selected for this comparison.
The precise analyzer versions and mappings used in RHDA and MANDO-LLM remain unconfirmed.

## Local adaptations

| File | Responsibility |
| --- | --- |
| [verify.py](verify.py) | Compare all source files with the inventory. Check where the isolated Python interpreter resolves Slither. A different checkout or ordinary wheel with the same version fails the check. |
| [tool.py](tool.py) | Pin the analyzer and compiler frontend, reuse the compiler store, run upstream Slither in an isolated process, and distinguish timeouts, compilation failures, tool errors and invalid output. |
| [projection.py](projection.py) | Map 13 official checks to AC, DoS, RE, TM and UL. Leave AR and FR unsupported. Keep distinct original statement lines and exclude dependency lines and imported code. |
| [mando_worker.py](mando_worker.py) | Use the pinned 16-check allowlist and extract the first report elements and CFG node ranges in one isolated Slither invocation. |
| [mando.py](mando.py) | Validate locations, pool retained findings and project category labels and alert lines independently onto the same ordered nodes. |
| [scoring.py](../../evaluation/scoring.py) | Optionally accept explicit binary masks, count TN and report pooled and fold-mean positive and macro scores. |
| [runner.py](runner.py) | Verify all selected sources, reuse successful decisions across equivalent units and folds, and pass predictions to the common evaluator. |
| [__main__.py](__main__.py) | Expose mode, dataset, task, split, work directory, source mirror, preparation and timeout options. |

No upstream detector logic was changed. The [category mapping](README.md#predeclared-category-mapping)
and evidence policy are local evaluation decisions. In strict mode, a coarse AC report can
make a file positive without identifying a line. Strict localization never expands
function spans. Both modes use eligible positives for localization. The file task
includes negatives.
Check [coverage and failure handling](../../evaluation/README.md) before comparing F1.

## Reproduce and verify

Use the repository root in Linux or WSL2 with Python 3.12. One clone contains
the adapter and the full Slither package. Keep the legacy graph environment separate.

```bash
bash baselines/envs/tool-slither/setup.sh
source baselines/.venv-slither/bin/activate
python -m baselines.traditional.slither.verify
SLITHER_SMOKE=1 python -m unittest discover -s baselines/tests -v
for dataset in A B B2R; do
    python -m baselines.traditional.slither --mode mando --dataset "$dataset" --plan
done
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
- All 540 files matched the pinned blob IDs. The Git tree for `upstream/slither/`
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
The historical Curated inputs, graph builder version and missing-report convention
do not carry over. The 0.11.3 node population may differ from a legacy graph.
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
  Inspect `files_without_positive_nodes` and `positives_without_lines`. Zero
  eligible nodes suppress localization scores for that cell. Analyzer failures
  remain uncached and never count as clean outcomes.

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
  lines intersected imported-line masks. Full benchmark execution is pending.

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

## Next verification

1. Prepare each dataset and confirm the local source hashes and chosen compiler versions.
2. Run both modes and tasks. Audit per-category failure counts, coverage and positive files with
   no usable line locations. Keep unsupported strict cells as N/A.
3. Record the tested commit, split digests, environment, durations and aggregate report
   locations here before changing the reproduction status. Do not commit local caches.
