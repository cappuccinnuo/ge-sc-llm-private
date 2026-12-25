# SmartCheck reproduction handoff

**Status as of 2026-12-25** · In progress · [Registry](../../registry.csv) ·
[Setup](../../envs/tool-smartcheck/README.md) · [Run guide](README.md) ·
[Historical replay](REPLAY.md)

The benchmark adapter, isolated build script, offline checks and MANDO 2022
reconstruction are implemented. The Java build and the synthetic native test passed. Full A, B and B2R measurements remain pending. The registry keeps the RHDA
Table 3 contract comparison. The two localization protocols are supplementary.

See [failure handling](#5-failure-handling-and-recovery) for the 2026-12-25
scoring update. It applies to both tasks in all three live modes and the
paired control. The 128-entry archive and its offline scorer remain fixed.

## Independent reproduction on 2026-12-24

Start from the [fresh-machine instructions](../../envs/tool-smartcheck/README.md).
The [launcher](run.sh) is tracked on `baselines`. It accepts `prepare`, `plan`,
`run` and a single-mode selection after `plan` or `run`. Use one checkout per
tool. Set `DATASET` once per shell to A, B or B2R. A is the default. A new
machine needs no previous tool directory, exported detector results, generated
graphs or model weights. A source checkout requires read access to this repository.

```bash
cd "$HOME/smartcheck-a"
export DATASET=A
bash baselines/traditional/smartcheck/run.sh prepare &&
bash baselines/traditional/smartcheck/run.sh plan &&
bash baselines/traditional/smartcheck/run.sh run
```

The A selection is [A.paths](A.paths). An existing checkout retains prior
user selections. A new one includes only this private adapter, its environment
and the shared inputs and utilities. See the [common guide](../shared/README.md)
for B, B2R, exact placement of caches and failure recovery. Keep the same
`DATASET` for a resumed run. The shell entry point stores A logs and results in
`baselines/.work/smartcheck-a/`. The Python CLI retains its earlier defaults.

### Private Java runtime and optional geometry

Preparation builds the unmodified [v2.0 source](upstream/) in a temporary
directory. This migration used Amazon Corretto 8u514, Maven 3.9.9 and the
pinned Python 3.12 host. Both the complete and standalone builds passed the
warning, empty result and malformed syntax probes. The native two-source
test exercised both tasks in all three modes. A separate standalone run with
no Slither Python package, parser source or Mythril installation produced strict
file and line decisions and file-only decisions in both MANDO modes.

A fresh full launcher installs the [parser profile](../../envs/tool-cfg/README.md)
inside `.venv-smartcheck`. The JVM alone supplies the alert records. The Java
link and JAR live in `baselines/.work/smartcheck/runtime/`. Rebuilding can
change the JAR digest, invalidating old Java observations. Use `run` without
rebuilding to resume an unchanged setup. Reports remain separated by mode
and split. Strict covers five categories, MANDO covers seven subsets and
typed covers six. A missing FR mapping remains unsupported in typed mode.

The separate [historical replay](REPLAY.md) starts with
[neutral node counts and gold masks](../shared/mando2022.json). It no longer
opens any Slither prediction file. The regression retained the TM Macro-F1
rounding discrepancy of 64.3 versus 64.2 in the paper.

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
| GitHub checkout at [613123d](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/613123dde0dd816f030b990f7dfb5a3f73bff521) | A fresh partial clone with a verified compiler cache passed A preparation and all three plans. The Java build verified the 46-file snapshot and 70 patterns. Native smoke checks and all three historical replay tests passed. Neither the Slither nor the Mythril adapter or environment was present. |
| Selected population | The seven-subset preflight prepared 743, 1,115 and 2,545 units using 20, 53 and 56 compiler versions for A, B and B2R respectively. Strict and typed coverage can be smaller. |
| Compiler recovery | A separate empty store fetched all 57 distinct releases in one Git pack. SHA-256 checks passed. The repeat fetched zero objects. |
| Original versus current | Native synthetic fixtures for all three tools and all 27 dataset, tool and mode plans gave identical serialized task records and paired controls. The comparison excluded timing, absolute paths and environment identities. |
| Dataset A report replay | Injected synthetic observations exercised the launcher, both tasks, all three modes, the real split and cache reuse. The second pass required no fresh observations. |
| Full checkout | 79 tests passed with the three native checks and the Mythril grid check enabled. [Portability tests](../../tests/test_portability.py) freeze plan digests, import boundaries, neutral historical labels and snapshot integrity. |

These are installation, fixture and scoring checks. A full native measurement
on the current three corpora remains separate. Preserve the revision, versions,
coverage, failed inputs and individual reports before comparing scores.
Windows and a physical WSL2 machine were outside the Linux test environment.

## 1. Starting point and source choice

The implementation started from [baselines at c08bf43](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/c08bf43a76f0456d4eba593682a25a555a764c9a).
SmartCheck had a reserved environment and two placeholder documents. The project
already had a common dataset and scoring API, a Slither adapter and a historical
MANDO reconstruction. The current adapter uses the shared input and scoring
API, node coordinates and neutral historical labels. It runs without either
of the other two private adapters.

| Item | Pinned input or decision |
| --- | --- |
| Analyzer | [smartdec/smartcheck v2.0](https://github.com/smartdec/smartcheck/tree/4e2070ab2320ed4c45ff4a04b136f995be7f75ef) |
| License | [GPL text](upstream/LICENSE) and GPLV3+ declaration in the [POM](upstream/pom.xml) |
| Source scope | Entire `src/main` tree, POM, license and upstream README. See [all 46 Git blob IDs](UPSTREAM.md). |
| Solidity rules | [XML](upstream/src/main/resources/solidity-rules.xml), SHA-256 `f45f0da9cdc1b270a462ec1a76a7efeaec761f71ee166da81df34d5538d7f6a9` |
| Historical mapping | [SmartBugs CSV](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L97-L133), blob `a54d13b23e494e2f474552849740921928d3b543` |
| Evaluation | [Shared binary scorer](../../evaluation/scoring.py), [file assignments](../../common/inputs.py), [Shared MANDO overlap](../shared/coordinates.py) |

The [original paper](https://orbilu.uni.lu/bitstream/10993/35862/1/smartcheck-paper.pdf)
describes pattern matching over an XML representation of Solidity. The selected
release supplies an inspectable grammar, native rule IDs, start lines, columns
and per-rule totals. Its CLI format matches the archived SmartBugs output.
This provides a reproducible version choice. Exact version parity with every
published baseline remains unestablished.

The upstream default branch at [7b02010](https://github.com/smartdec/smartcheck/tree/7b02010c4b4de20297c6daff5490dd374a796d55)
has different output and parser behavior. Do not silently substitute that code
or an unversioned npm installation. The [maintainer warning](https://github.com/smartdec/smartcheck#smartcheck)
dates deprecation to 2020 and identifies Solidity 0.6.0 onward as a compatibility
risk. The [Java discussion](https://github.com/smartdec/smartcheck/issues/40)
also explains the legacy runtime requirement.

## 2. Changes made in this branch

| File | Responsibility |
| --- | --- |
| [setup.sh](../../envs/tool-smartcheck/setup.sh) | Select a JDK 8, create the dedicated Python environment, assemble the original release on a temporary copy, run probes and install locally. |
| [verify.py](verify.py) | Verify imported files, read active XML patterns, check the JAR's rules and required classes, record the actual JAR digest. |
| [tool.py](tool.py) | Isolate one source as `sample.sol`, invoke Java, check status and parse the original CLI records. |
| [projection.py](projection.py) | Define three fixed selections and remove imported lines before scoring. |
| [cfg_worker.py](../shared/cfg_worker.py) and [cfg.py](../shared/cfg.py) | Obtain node coordinates from the pinned parser in this checkout without registering or running a Slither detector. |
| [runner.py](runner.py) | Verify source copies, group observations, reuse successful results, score held-out folds and save reports atomically. |
| [__main__.py](__main__.py) | Expose the same dataset, task and split options as the other adapters. |
| [mando2022.py](mando2022.py) and [mando2022.json](mando2022.json) | Recompute the historical table and optionally verify the masks from original logs, reports and graphs. |
| [Adapter tests](../../tests/test_smartcheck.py) and [archive tests](../../tests/test_smartcheck_history.py) | Exercise release, parser, projections, retry, paired scoring and archive invariants. |

The Java, grammar and XML files are
unmodified upstream bytes. The source distribution excludes the upstream
test suite, unused examples and descriptions. Maven skips style, duplication
and test checks during packaging. The original POM selects ANTLR 4.7,
Saxon-HE 9.5.1-8 and Lombok 1.16.16. The JAR name uses `2.0` from the POM.
No compiled JAR, JDK, local dataset copies or generated experiment reports
are distributed with the adapter.

## 3. Protocol and interpretation

**Population.** Use the existing random five-fold file assignment, seed 42.
A static analyzer has no training pass. Each distinct source is analyzed
independently of fold, label and target category. All eligible positive and
negative files enter the file comparison. Localization uses only the
line-eligible positive files. A source containing multiple Solidity definitions
still contributes one file decision per category. The common scorer expects
complete predictions for all supported file/category pairs, including when
only line results are requested.

**Observations.** The release XML declares 40 IDs, of which 39 have a total of
70 active patterns. The release prints a filename and an embedded rule URI.
The URI is directly adjacent to the first rule or ends the output on a clean
input. Each finding must have a known rule, pattern, matching severity,
one-based line within the file and nonnegative column. The summary counts
must agree with the detailed records. The original [SmartBugs reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L205-L209)
takes one start line per SmartCheck finding. Repeated hits on the same line
count once. An edited import line is excluded before either file or line
pooling. The source text and report content are discarded after parsing.

**Category choice.** See [the complete mapping](README.md#rule-selection).
Strict mode selects six checks over five subsets. It targets a narrow AR
overflow case, leaves RE and FR unsupported and excludes the broader historical
proxies. The two MANDO modes use the same 16-check allowlist. Twelve checks
map to six subsets and four belong to `Other`. The historical CSV ignores
the ERC-20 approval warning. The [upstream clarification](https://github.com/smartdec/smartcheck/issues/46)
describes the limitations of treating a low-level call as evidence of RE.
Only the historical type-matched configuration uses that mapping for RE.
The untyped mode applies each retained alert to every participating subset.
It can therefore produce a score in all seven columns.

**Paired comparison.** Filter individual findings by rule before unioning
their lines. For `mando_typed`, generate a second unrestricted prediction
from the same observations for every supported pair. Both arms share
compilation, node order, test files and failure handling. FR remains
unsupported in both arms of that report. Use the standalone `mando` run for
the seven-subset unrestricted table. A change from strict to typed also changes
the localization unit and selection, so it cannot isolate type matching.

**Units.** Strict mode compares start lines with the original annotation set
inside each file. Missing annotated lines are false negatives. MANDO localization
uses [the shared node enumeration](../shared/coordinates.py), including
function and modifier nodes. A node is positive in each mask independently
when its span intersects a reference line or a retained alert line respectively.
Identical spans preserve node multiplicity. Empty spans intersect neither mask.
A broad function node can match different lines. Check the per-cell `unit`
when labeling tables. It identifies any fallback from the requested
`evaluation_units`.

**Aggregation.** Inside each fold compute positive F1 from TP, FP and FN.
The headline value is the arithmetic mean of the five fold values. MANDO
modes count TN and also compute clean F1 and two-class Macro-F1. A separate
pooled score combines counts first. All JSON metrics are fractions.
Compare like units, coverage, categories, splits and estimators.

## 4. Dataset and compatibility audit

All 42 frozen category/task split documents passed their checks. The
[run guide](README.md#expected-filecategory-counts-before-failures) lists counts
for each mode. The following inventory uses the seven-subset population.

| Dataset | Split digest prefix | Origins | Distinct source hashes | Contract pairs | Line pairs | Pairs at solc 0.6+ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | `ca1a38d47efc1451` | 750 | 743 | 846 | 423 | 0 under the A compiler selector |
| B | `5c971e447e7dcfdb` | 1,133 | 1,115 | 1,760 | 881 | 718 |
| B2R | `a0bd2d31e90d9bcf` | 2,563 | 2,545 | 3,818 | 1,891 | 739 |

- A passed source hashing for all 846 paths. The selector uses
  [the MANDO-HGT compiler rule](../../../hcg/compiled/check.py) with fallback
  0.4.25. Its selected version can differ from the pragma. Java uses the
  Solidity grammar directly.
- B excludes 134 pairs before adapter execution. B2R retains 18 positives
  for the contract task only. The compiled overlays supply their compiler
  pins. Both datasets reference 504 common patched files. B2R also uses
  189 additional patched files. The other B2R paths resolve at the pinned
  upstream revisions for SolidiFI (295), ge-sc (273), DASP-DAppSCAN (61)
  and LLMAV (1,241). The inventory check verified path presence and compiler
  metadata. Full B and B2R source hashing still requires preparation.
- The 0.6+ counts are compatibility warnings. No examples were removed on
  the basis of version. Report actual analysis outcomes by version using
  `analysis_by_compiler`. It counts file/category pairs. Top-level
  `raw_rule_counts` counts unfiltered hits once per distinct Java input.
- The frozen random assignment places 7, 15 and 14 identical-content groups
  in multiple folds for A, B and B2R respectively. The default remains
  unchanged. The optional grouped protocol removed such overlap in the
  metadata checks. Treat it as a separate experiment.

## 5. Failure handling and recovery

| Status | Meaning and response |
| --- | --- |
| `unsupported` | No selected rule for this subset. Keep N/A. |
| `parse_error` | ANTLR reported an error. Discard any partial output even on exit 0. Inspect language compatibility. |
| `tool_error` | Unexpected stderr or nonzero Java exit. Check the runtime, options and memory. |
| `invalid_output` | Header, fields, coordinates, rule inventory or summary mismatch. Check the exact release. |
| `timeout` | Java exceeded the limit. Retry with a justified timeout. |
| `cfg_error`, `cfg_timeout`, `invalid_cfg` | Node extraction failed. Resolve the compiler or worker issue. The file decision remains available. |
| `no_units` | No nodes survived for an eligible file. The scorer marks that localization cell incomplete. |

For `failure_policy=empty_prediction_v1`, read `metrics` on all eligible
pairs. A Java timeout, parse error, missing report or malformed output
means a negative file and no predicted locations. A validated report with
no retained alerts has the same prediction and counts as a success. Keep
`coverage` (`analyzed` divided by `files`), `failures` and `failed_inputs`
with the results. `incomplete` indicates reduced coverage. The command
writes numeric primary scores and finishes normally. A missing dependency,
wrong source hash or corrupt cache still stops the run.

Strict localization counts each distinct missed annotation. For MANDO
localization, CFG extraction proceeds even if Java failed. Each positive
node then contributes one FN. A CFG-only failure leaves the file decision
intact. Without a usable graph, count one miss per distinct annotated line
and no inferred TN. Report `fallback_files` and `fallback_fn` on both arms
when comparing `mando_typed` with `untyped_control`.

The [shared policy](../../evaluation/README.md#primary-scores-and-coverage)
keeps the successful subset in `success_counts` and `success_only`. The
five-fold success mean needs a success in every fold. MANDO also reports
`pooled_metrics` for all inputs and `pooled_success_only` when any succeeded.

The Java cache key includes source SHA-256, JAR digest, Java version, JVM flags,
rule digest, release commit and parser code digest. Its values contain raw
validated rule IDs, patterns, severities, lines and columns. The CFG cache
also binds the selected compiler binary, imported-line mask, Python package
versions, worker and projection code. Both caches use payload checksums.
Only successful extractions are cached. The optional workers run independent
units in temporary directories. Rerunning another mode or split reuses
compatible observations and recomputes all decisions.

Each report path includes mode, dataset, protocol, global split prefix and
task. Repeating the same command updates that report. Use a separate
`--work` directory to retain distinct environments or timing runs. Preserve
the Git commit, setup output and JSON together for publication.

## 6. Verification log and remaining work

On 2026-12-25 the [offline checks](../../evaluation/README.md#verify-the-scoring-policy)
covered parse failures with valid node coordinates, CFG-only failures
and retries. Two passes over A with synthetic reports produced identical
task scores across all modes. The 128-entry replay output was byte-identical
to the output before the scoring update.

Run from the repository root. These checks completed in the implementation
workspace with scikit-learn 1.8.0.

```bash
bash -n baselines/envs/tool-smartcheck/setup.sh
python3 -m baselines.traditional.smartcheck.verify
python3 -m baselines check --dataset all
python3 -m baselines.datasets.verify_a
python3 -m unittest discover -s baselines/tests -v
python3 -m baselines.traditional.smartcheck.mando2022
```

The full baseline suite ran 58 tests, with 55 passing and three opt-in native
tests skipped. The SmartCheck subset had 15 passes and one native skip.
Nine CLI plans covered every dataset/mode combination. Additional metadata
checks validated stratified and grouped assignments. Synthetic tests cover
parallel execution, duplicated sources, independent import masks, projection,
typed controls, invalid outputs, clean outputs, cache corruption, recovery
after failures and independence of file scores from CFG failures.

The [historical reconstruction](REPLAY.md) also passed a local
`--mirror` rebuild against 145 pinned Git blobs. All 690 findings in 69 logs
agreed with their archived JSON records. Of 128 historical file/category
entries, 56 matched reports. The reconstruction keeps empty predictions
for the 72 absent archival entries. All seven displayed Buggy-F1 values
and six Macro-F1 values match Table IV. TM rounds to 64.3% versus 64.2%
in the paper. Preserve that difference. No scores from this reconstruction
belong in the current A, B or B2R tables.

The initial Java 21-only environment failed the JDK 8 prerequisite check.
The migration run above supplied JDK 8 and Maven 3 and verified the assembled
JAR. Remaining work concerns empirical corpus coverage and performance.

1. On the target Linux or WSL2 host, complete [installation](../../envs/tool-smartcheck/README.md).
   Record the JDK, Maven version and assembled JAR digest. Run the opt-in
   native smoke test before using MANDO localization.
2. Prepare A, then B and B2R with the pinned upstream sources. Verify
   all selected hashes and compiler binaries. Use the [run commands](README.md)
   for both tasks in each mode.
3. Audit coverage by version, category and task. Retain incomplete cells
   and their failure breakdown. Record the tested revision, settings and
   output locations here before advancing the registry status.
