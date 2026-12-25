# Securify 1.0 reproduction handoff

**2026-12-25 · Additional candidate · Contract detection and localization**

[Installation](../../envs/tool-securify/README.md) · [Usage and rule mapping](README.md)
· [Source identity](UPSTREAM.md) · [Historical replay](mando2022/README.md)

## Current status

The independent build, native adapter, three formal comparisons and the
128-entry reconstruction are implemented. The local checks below cover setup,
input identity, compiler compatibility on a minimal probe, synthetic end-to-end
scoring and historical replay. Full fresh measurements on A, B and B2R remain
open. The [registry](../../registry.csv) keeps Securify in the candidate group.
The RHDA comparison roster and common scoring formulas are unchanged.

## Live scoring on 2026-12-25

Use the [shared scoring policy](../../evaluation/README.md#primary-scores-and-coverage)
for `strict`, `mando`, `mando_typed` and its paired `untyped_control`.
Look for `failure_policy=empty_prediction_v1` in each JSON report. A timeout,
`compile_error`, `no_runtime`, missing report or invalid output produces a
negative file and no predicted locations. A validated report with no retained
violations counts as a success. Strict and typed AR, DoS and TM stay unsupported.
The [128-entry reconstruction](mando2022/README.md) retains its original
48 returned analyses, eight null entries, 72 missing entries and frozen masks.

Strict localization counts each missed annotation once. For MANDO localization
the runner requests CFG coordinates even after a failed analysis. Each missed
positive node contributes one FN. A CFG-only failure leaves the contract
decision intact. When coordinates are unavailable or there are zero nodes,
use one miss per distinct annotated line and infer no clean nodes. Disclose
the per-cell `unit`, `fallback_files` and `fallback_fn` for both typed arms.

The [offline checks](../../evaluation/README.md#verify-the-scoring-policy)
covered failed observations and CFG recovery. Two passes over A with
synthetic results produced identical task scores with cache reuse in all
three modes. The 128-entry replay output was byte-identical to the output
before this scoring change.

## Reproduce the checks

Start with the [new-machine procedure](../../envs/tool-securify/README.md#install-and-prepare-a).
Run the following from the checkout root after preparing A. The test suite
uses synthetic, constant-return Solidity fixtures with artificial labels.
Its printed F1 values have no benchmark meaning.

```bash
export MANDOHGT_WORK="$PWD/baselines/.work/securify-a/tools"
py=baselines/.venv-securify/bin/python
"$py" -B -m baselines.traditional.securify.verify
SECURIFY_NATIVE_TEST=1 "$py" -B -m unittest -v \
    baselines.tests.test_securify \
    baselines.tests.test_securify_replay \
    baselines.tests.test_securify_native
bash baselines/traditional/securify/run.sh replay
bash baselines/traditional/securify/run.sh replay --verify
```

The last command needs the public GitHub inputs. For local originals use
`replay --mirror DIRECTORY` with the [documented layout](mando2022/README.md#verify-the-archived-inputs).
In a development checkout containing all four adapters, also run
`python3 -B -m baselines check` and
`python3 -B -m unittest baselines.tests.test_catalog baselines.tests.test_portability`.

### Validation record

The focused suite passed all 24 tests with `SECURIFY_NATIVE_TEST=1`.
The broader `baselines/tests` discovery found 106 tests. Of these, 101
passed and five optional tests for the other tools were skipped because
their native environments or complete source mirrors were absent.

- On Debian x86-64 with OpenJDK 21, GCC 14 and Python 3.12, an isolated A
  directory containing only the adapter, its profile and shared dependencies
  bootstrapped uv, installed the scoring host, built the native analyzer and
  completed all three plans. The three other baseline directories were absent.
  The strict-only profile also prepared A with no Slither package installed.
  Two separate builds on this host produced identical JAR hashes after
  normalizing generated diagnostic paths. WSL2 and JRE 17 were not tested directly.
- The A check verified 846 source copies and the registered split digest
  `ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2`.
  Its untyped plan resolves to 743 distinct source/solc pairs, compared with
  530 for either type-matched plan. The established split reports seven
  content groups spanning folds. This adapter preserves those assignments.
- The union of the A, B and B2R manifests selected 57 solc releases.
  A constant-return contract passed native preflight on all 57, including
  the 20 selected for A. This check does not cover every opcode, source map
  or compiler feature in a full corpus. B and B2R population checks used
  their registered metadata. Complete B and B2R source preparations remain open.
- On solc 0.4.25 and 0.5.11 the upstream `-fs` and `-co` entry points gave
  byte-identical JSON for a synthetic interface and two concrete contracts.
  The native tests exercised both tasks in all modes with two workers,
  five folds, reuse of observations, the CFG worker and the paired control.
- The original report and graph rebuild matched the stored masks for all
  128 entries. The [replay table](mando2022/README.md#read-the-results)
  documents 48 returned analyses, eight null and 72 missing entries.
  Rounded Buggy-F1 agrees in seven categories. Rounded Macro-F1 agrees in
  five. The remaining differences are recorded and tested.

### Expected plans

Numbers count eligible file/category pairs, with contract detection first
and localization second. These are planned populations before analysis.

| Dataset | `strict` | `mando` | `mando_typed` | solc releases for `mando` |
| --- | ---: | ---: | ---: | ---: |
| A | 534 / 267 | 846 / 423 | 534 / 267 | 20 |
| B | 978 / 490 | 1,760 / 881 | 978 / 490 | 53 |
| B2R | 1,342 / 660 | 3,818 / 1,891 | 1,342 / 660 | 56 |

## Implementation notes

1. [run.sh](run.sh) handles archived replay directly. Formal actions use the
   [shared launcher](../shared/launch.sh) with Securify's own Python environment,
   work tree, runtime, log and locks. [A.paths](A.paths) selects a minimal A
   checkout. The B and B2R paths come from the shared launcher.
2. [runner.py](runner.py) verifies the selected source copies before grouping
   by SHA-256 and compiler. For A it follows the shared pragma resolver. For
   B and B2R it uses the registered compiler per source. There is no pragma
   rewrite or retry with a newer solc. Compiler hashes are checked before use.
3. [tool.py](tool.py) runs the equivalent of the upstream
   [CompilationHelpers](upstream/src/main/java/ch/securify/CompilationHelpers.java)
   command. It passes only the resulting `contracts` object to `-q --json -co`
   in a private temporary directory beside `sample.sol`. This lets the wrapper
   compare all nonempty runtime names against the returned report keys.
   A source with only empty runtime bytecode is a `no_runtime` failure.
4. Compilation and Securify share a 300-second default deadline. A timed-out JVM
   process group is terminated. Native stderr, a wrong version, invalid JSON,
   missing contracts or incomplete rule output are failures even on exit zero.
   A retained violation with an unmapped `-1` position fails the observation.
   A consistent mapping error confined to non-violations or ignored rules
   cannot create an alert. Original input bytes stay unchanged.
5. [projection.py](projection.py) filters ten native patterns against the
   [pinned mapping](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L56-L66).
   The four mapped types are AC, FR, RE and UL. AR, DoS and TM have no
   enabled type-specific mapping. The untyped projection uses all retained
   alerts for each subset. Its extension to file classification is a benchmark
   convention. Historical reports may contain `TODTransfer`, which is disabled
   in the selected Java revision.
6. [Shared scoring](../shared/scoring.py) uses the existing `file_kfold5`
   assignments. Strict comparisons use physical lines. MANDO localization
   projects reference lines and predicted lines separately onto CFG node
   spans. Only coordinates come from the shared Slither parser. It supplies
   no detections. The type-matched comparison includes an untyped control.
   Primary metrics use equal fold weights. Pooled MANDO metrics are secondary.

## Operational checks for a full measurement

Use `DATASET=A bash baselines/traditional/securify/run.sh run` after preflight.
Change the dataset and repeat `prepare` and `plan` before measuring B or B2R.
For a single task, the following CLI keeps the same A compiler and result paths.

```bash
export MANDOHGT_WORK="$PWD/baselines/.work/securify-a/tools"
baselines/.venv-securify/bin/python -B -m baselines.traditional.securify \
    --dataset A --mode mando_typed --task line --protocol file_kfold5 \
    --workers 1 --timeout 300 --work "$PWD/baselines/.work/securify-a/results"
```

Record the Git revision, log, task JSON and its `settings` block. With the
direct CLI, keep the result directory exclusive to one job. Success caches
are keyed by input content, compiler identity, timeout and runtime or CFG
settings. The runner validates cached data and retries failures. A different
split can reuse predictions without sharing labels. The release check reads
the local build receipt each time.

Publish `metrics` over the full eligible population with `coverage`
(`analyzed` divided by `files`), `failures` and `failed_inputs`. The status
`incomplete` flags reduced coverage. The run writes numeric primary scores
and finishes normally. Setup and integrity errors still stop execution.
`success_counts` and `success_only` describe completed observations. A fold
without a success makes the five-fold diagnostic null. MANDO modes also
provide `pooled_metrics` and `pooled_success_only`, the latter when at least
one observation succeeded. Keep live scores separate from the archive.
