# Slither reproduction handoff

**In progress** · Contract detection and supplementary line localization on A, B and B2R.
The adapter and local source are ready for benchmark runs. Full-corpus scores and
failure rates are still unmeasured. The [registry](../../registry.csv) records the
RHDA Table 3 comparison slot. Slither's line evaluation is an additional experiment.

## Work recorded

| Revision | What changed |
| --- | --- |
| [e576848](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/e576848c48d1853bcf5f46e8d103cc2c01f41057) | Adapted Slither 0.11.3 using a PyPI installation. Added the shared source views, five-fold protocols, binary evaluator, cache, tests and category mapping. |
| [7fdb973](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/7fdb9733092bc0aa34cf67298928da89e2592691) | Imported the original package and build files under [upstream](upstream/) from the pinned release. All 540 Git blob IDs match. |
| Local source integration | Replaced the PyPI requirement with an editable installation of the vendored checkout. Added source and import checks before preparation, recorded source identities in reports and included them in cache keys. Added the setup script and handoff tests. |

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
| [runner.py](runner.py) | Verify all selected sources, reuse successful decisions across equivalent units and folds, and pass predictions to the common evaluator. |
| [__main__.py](__main__.py) | Expose dataset, task, split, work directory, source mirror, preparation and timeout options. |

No upstream detector logic was changed. The [category mapping](README.md#predeclared-category-mapping)
and evidence policy are local evaluation decisions. Coarse AC reports can make a file
positive without identifying any line. Never expand function spans. Localization uses
eligible positive files and their original lines. The file task includes negatives.
Check [coverage and failure handling](../../evaluation/README.md) before comparing F1.

## Reproduce and verify

Use the repository root in Linux or WSL2 with Python 3.12. One clone contains
the adapter and the full Slither package. Keep the legacy graph environment separate.

```bash
bash baselines/envs/tool-slither/setup.sh
source baselines/.venv-slither/bin/activate
python -m baselines.traditional.slither.verify
SLITHER_SMOKE=1 python -m unittest discover -s baselines/tests -v
python -m baselines.traditional.slither --dataset A --plan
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

## Next verification

1. Prepare each dataset and confirm the local source hashes and chosen compiler versions.
2. Run both tasks. Audit per-category failure counts, coverage and positive files with
   no usable line locations. Retain unsupported cells as N/A.
3. Record the tested commit, split digests, environment, durations and aggregate report
   locations here before changing the reproduction status. Do not commit local caches.
