# Mythril 0.24.8 reproduction handoff

**2026-12-25 · Implemented and tested on CPU · Corpus measurements pending**

[Run guide](README.md) · [Environment](../../envs/tool-mythril/README.md) ·
[Release audit](UPSTREAM.md) · [Shared inputs](../../common/README.md) ·
[Scorer](../../evaluation/README.md)

The implementation starts from [baselines at c63373d](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/c63373dac520332d7c4096ea54011c88c463a65e).
At that revision the method directory and CPU profile were placeholders.
The [registry](../../registry.csv) now assigns Mythril both tasks as an
additional candidate. The 12 RHDA comparison methods and their paper-specific
task counts remain unchanged. The Git launcher keeps the original data, labels, compiler versions,
and split definitions. See [live scoring](#live-scoring-on-2026-12-25) for
the current failure policy. Shared CFG and evaluation code now
lives under `baselines/traditional/shared/`. Compatibility entry points for the former SmartCheck wrappers live only in its own directory.

## Independent reproduction on 2026-12-24

Start from the [fresh-machine instructions](../../envs/tool-mythril/README.md).
The [launcher](run.sh) is tracked on `baselines`. It accepts `prepare`, `plan`,
`run` and a single-mode selection after `plan` or `run`. Use one checkout per
tool. Set `DATASET` once per shell to A, B or B2R. A is the default. A new
machine needs no previous tool directory, exported detector results, generated
graphs or model weights. A source checkout requires read access to this repository.

```bash
cd "$HOME/mythril-a"
export DATASET=A
bash baselines/traditional/mythril/run.sh prepare &&
bash baselines/traditional/mythril/run.sh plan &&
bash baselines/traditional/mythril/run.sh run
```

The A selection is [A.paths](A.paths). An existing checkout retains prior
user selections. A new one includes only this private adapter, its environment
and the shared inputs and utilities. See the [common guide](../shared/README.md)
for B, B2R, exact placement of caches and failure recovery. Keep the same
`DATASET` for a resumed run. The shell entry point stores A logs and results in
`baselines/.work/mythril-a/`. The Python CLI retains its earlier defaults.

### Release, isolation and upgrades

The earlier deployment retrieved the 0.24.8 PyPI archive by SHA-256.
This revision carries the [official runtime package](upstream/mythril/),
[MIT license](upstream/LICENSE), README, manifest and build files from tag
`v0.24.8` at `9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa`. The package subtree
`e4e06546b6d7ff0040c8e5c2990603838b09b571` includes the original signature
database and the Git-only configuration file. [Snapshot verification](snapshot.py)
checks [172 entries](UPSTREAM.tsv) before the build. The disposable copy keeps
build metadata outside the vendored sources. The installed package has the
same 166 shipped files and digest as the reference. Preserve the 17-module
registry, CPU limits, offline option and compiler gates.

The Python 3.10 native worker produces the SWCs. The isolated 3.12 host
installs [the shared parser](../../envs/tool-cfg/README.md) and scoring packages.
The node worker records only coordinates. It never reads a Slither or SmartCheck
report. The batch setup adds the 0.4.25 and 0.8.9 probe compilers if absent.
`MYTHRIL_REUSE_NATIVE=0` forces a checkout-local installation on a computer
with an earlier standalone environment. A verified external native interpreter
is read-only. Set `MYTHRIL_NATIVE_PYTHON` consistently if using a custom path.

For an existing tracking checkout at 50914dc, wait for active work to exit,
run `git pull --ff-only origin baselines` and repeat `prepare`. The launcher
retains the earlier A results directory. Compatible native observations can
be reused. The new coordinate code has a different digest, so geometry can
be recomputed. A joint run writes three JSON reports and a 42-row CSV.
Strict and typed have mappings for all seven subsets. An integer-module
abstention or time limit can still prevent a numerical score.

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
| GitHub checkout at [613123d](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/613123dde0dd816f030b990f7dfb5a3f73bff521) | A fresh partial clone with a verified compiler cache passed A preparation and all three plans. The local build verified 172 files, 17 modules and both compiler probes. All four sparse tests passed. A second checkout upgraded from `50914dc` with `git pull --ff-only`, passed preparation and planning, then repeated planning with only the new A selection. |
| Selected population | The seven-subset preflight prepared 743, 1,115 and 2,545 units using 20, 53 and 56 compiler versions for A, B and B2R respectively. Strict and typed coverage can be smaller. |
| Compiler recovery | A separate empty store fetched all 57 distinct releases in one Git pack. SHA-256 checks passed. The repeat fetched zero objects. |
| Original versus current | Native synthetic fixtures for all three tools and all 27 dataset, tool and mode plans gave identical serialized task records and paired controls. The comparison excluded timing, absolute paths and environment identities. |
| Dataset A report replay | Injected synthetic observations exercised the launcher, both tasks, all three modes, the real split and cache reuse. The second pass required no fresh observations. |
| Full checkout | 79 tests passed with the three native checks and the Mythril grid check enabled. [Portability tests](../../tests/test_portability.py) freeze plan digests, import boundaries, neutral historical labels and snapshot integrity. |

These are installation, fixture and scoring checks. A full native measurement
on the current three corpora remains separate. Preserve the revision, versions,
coverage, failed inputs and individual reports before comparing scores.
Windows and a physical WSL2 machine were outside the Linux test environment.

## What is verified

| Check | Observed outcome |
| --- | --- |
| Release provenance | Exact 0.24.8 PyPI source digest and all 166 shipped package files matched the tagged source. See [UPSTREAM.md](UPSTREAM.md). |
| Isolated installation | Linux x86-64, uv 0.13.15, native Python 3.10.22, host Python 3.12.16. Both dependency checks passed. The registry contained 17 modules. |
| Native synthetic positive | The 0.4.25 file produced two deployable definitions and SWC-116 at the expected fifth line. The line overlapped the CFG population. |
| Native synthetic negative | The 0.8.9 file produced one definition, no finding and the integer module disabled. Both probes completed with CFG extraction. |
| Native retry and scoring | Two synthetic observations, two CFG results, then two cache hits of each kind. Replay succeeded with both execution functions blocked. |
| Corpus preflight | Every registered source copy passed SHA-256 verification. All 57 distinct compiler builds across the three corpora compiled and loaded a fixed, benign sample. |
| Dataset scoring | All 126 dataset, mode, task and category combinations matched the frozen populations. Nine JSON reports were exercised with synthetic observations on the actual file inventories. |
| Clean Dataset A setup | In a fresh Linux home, uv 0.14.0 bootstrapped the isolated environments and a single Git pack supplied all 21 compiler objects. The A preflight verified 743 units and 20 A compilers. The additional compiler is used only by a synthetic probe. |
| Existing CPU setup | With a prior 0.24.8 Python environment and cached compilers, all 21 compiler checks passed locally. Both native examples and the A preflight passed. |
| Regression suite | The original run passed 73 of 74 checks and skipped the SmartCheck Java test. The migration run above included the native Java test. |

No full-corpus Mythril scores, wall times or empirical timeout rates are
claimed here. The preflight compiles synthetic inputs. The scoring tests use
synthetic decisions to check joins and denominators. Only the native probes
exercise symbolic execution.

## Mapping decisions

We checked the actual emitted IDs against three sources before selecting rules.

1. The [upstream module registry](UPSTREAM.md#what-the-modules-actually-report)
   establishes which SWCs this version can emit. An entry in a title table
   alone is insufficient. The two SWC-107 modules produce different warnings.
   The predictable-variable module uses one title for two distinct SWCs.
2. The category-level `swc` arrays in [B](../../../hcg/datasets/dataset_b.json)
   and [B2R](../../../hcg/datasets/dataset_b2r.json) agree for all seven categories.
   The strict mapping is the intersection of those declared category sets
   with the native IDs. A uses the same fixed translation to preserve the
   comparison. The adapter never selects IDs from an individual file's labels.
3. The [historical SmartBugs mapping, rows 26–40](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L26-L40)
   is title-based. The [version-specific SmartBugs profile](https://github.com/smartbugs/smartbugs/blob/27d5de6aea4c2be7489d279b368f74111edf8c91/tools/mythril-0.24.8/findings.yaml)
   supplies a second interpretation. Our MANDO comparison follows the local
   shared-alert and paired-control protocols, with the extensions below.

| Category | Dataset SWCs | Strict | MANDO typed |
| --- | --- | --- | --- |
| AC | 105, 106, 112, 115, 117, 118, 121, 122, 124 | 105, 106, 112, 115, 124 | 105, 106, 112, 115 |
| AR | 101 | 101 | 101 |
| DoS | 113, 128, 132, 134 | 113, 132 | 113 |
| FR | 114 | 114 | 114 |
| RE | 107 | 107 | 107 |
| TM | 116 | 116 | 116 |
| UL | 104 | 104 | 104 |

- The historical table ignores multiple calls. The current profile associates
  113 with denial of service. We retain 113 in both MANDO modes to represent
  that subtype. It is a warning about a failure dependency. Gas-limit DoS
  coverage cannot be inferred from it.
- The historical table groups predictable variables under Other. For the
  two versions of this warning, we separate 116 (TM) from 120 (Other).
  SWC-110 also remains Other. These two Other IDs participate only in the
  unrestricted alert pool. The shared pool has 12 IDs in total.
- The dataset includes 124 under AC and 132 under DoS. The historical
  Mythril table has no matching entries for those warnings. We include them
  only in strict. The dataset's AC identifiers 117, 118, 121 and 122 and DoS
  identifiers 128 and 134 have no registered detector in this release.
  SWC-123 and 127 are outside both policies.
- We retain both SWC-107 titles under RE. The current SmartBugs profile
  assigns one title to DASP-5, while the historical table places external
  calls and post-call state changes together under RE. The B taxonomy and
  Mythril SWC IDs support the latter convention. An isolated warning cannot
  establish exploitability.
- SWC-114 concerns transaction order dependence in a call value. FR is
  broader than this pattern. No other alert is substituted for 114 in a
  category-matched comparison. Low-severity warnings remain eligible.

These decisions were made from release and dataset taxonomies before measuring
performance. A change to the mapping is a new comparison. Preserve the earlier
policy and report identity. Never adjust a mapping against held-out F1.

## Portable Dataset A checkout

Follow the [fresh-machine guide](../../envs/tool-mythril/README.md) on each
machine. The Git branch carries the setup, sparse path list, launcher,
environment pins and tests. A previously downloaded WSL script or a second
baseline checkout is unnecessary. The launcher uses the same public source
view, category folds and scorer as the general CLI. Its work directory is
`baselines/.work/mythril-a/`. The direct CLI uses a different default work
directory.

The [shared traditional helpers](../shared/scoring.py) group verified inputs
and score the selected tasks. Both SmartCheck and Mythril use those functions
and the same CFG worker. The A checkout needs no SmartCheck files. Only
Mythril supplies the findings in the Mythril reports.

The [A-only regression](../../tests/test_mythril_a.py) exercises cache selection,
rejects incorrect compiler bytes and checks all 42 cells using synthetic
observations on the frozen A data. It tests incomplete output, retries and
the paired control. Run it from the prepared sparse checkout.

```bash
baselines/.venv-mythril/bin/python -B -m unittest -v baselines.tests.test_mythril_a
```

## Implementation map

| File | Responsibility |
| --- | --- |
| [A launcher](run.sh) and [sparse paths](A.paths) | Prepare a narrow Git checkout, verify the A view and run all three modes together. |
| [A compiler setup](compilers_a.py) | Reuse local compiler bytes or request the missing pinned objects in one Git pack. |
| [Environment setup](../../envs/tool-mythril/setup.sh) and [native pins](../../envs/tool-mythril/requirements.txt) | Isolate the native worker from the scoring interpreter. Verify upstream identity and the release's behavior. |
| [CLI](__main__.py) | Reuse split arguments, choose task and protocol, support one mode or one coordinated pass. |
| [Runner](runner.py) | Join verified inputs, group identical analysis units, cache completed outputs, project and score, and write all requested reports with coverage. |
| [Worker](worker.py) | Enforce frozen input membership, import the unmodified release offline, bind the compiler, monitor completion and return compact observations. |
| [Tool adapter](tool.py) | Enforce process limits and validate native version, module inventory, result shape and probe outcomes. |
| [Projection](projection.py) | Define the three policies, validate IDs and coordinates, retain file evidence without fabricating lines. |
| [Verifier](verify.py) | Run the two native probes and validate detector-free CFG extraction. |
| [Native and policy tests](../../tests/test_mythril.py) | Check the taxonomy, input restrictions, alert projection, timeout signals, retries and paired controls. |
| [Population tests](../../tests/test_mythril_scoring.py) | Check frozen splits, duplicate spans, missing evidence, task isolation and complete report writes. |

### Input handling

The CLI obtains a [Benchmark](../../common/inputs.py) from the shared options
and verifies the split documents. The default is one shuffled five-fold
assignment over unique origins, seed 42. No training or threshold selection
occurs. Cross-fold identical-content groups in the frozen plans are 7 for A,
15 for B and 14 for B2R. The default preserves these assignments.

The [source view](../../common/sources.py) and the existing
[preparation helper](../shared/scoring.py) verify every category copy
before grouping. The A compiler comes from the same pragma and fallback
logic used by Slither. B and B2R use the compiled overlay's version. The
worker checks the source hash and version against an index of registered pairs.
Only the sorted index and the anonymous file enter that process. It receives
no categories, labels, fold assignments or original filenames. The only
additional inputs accepted by the probe path are its fixed synthetic examples.

| Corpus | Origins | Contract pairs | Line pairs | Excluded upstream | Source/compiler units | solc versions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 750 | 846 | 423 | 0 | 743 | 20 |
| B | 1,133 | 1,760 | 881 | 134 | 1,115 | 53 |
| B2R | 2,563 | 3,818 | 1,891 | 0 | 2,545 | 56 |

Upstream exclusions are separate from runtime failures. B2R requires both
compiled overlay directories. Shared inputs and compiler identities can
overlap across corpora. The three unit counts must not be interpreted as
the number of globally unique executions.

### Release behavior and local integration

The [package audit](UPSTREAM.md) identifies the exact source distribution.
The environment builds the checked-in snapshot and checks an installed
digest over sorted relative paths and file SHA-256 values. The original
signature database is included. All upstream bytes are unchanged.

- **Offline startup.** During installation testing, the compiler release
  endpoint returned HTTP 503 during import. The worker supplies an empty
  list for that one lookup while importing Mythril. It then sets the
  disassembler's version and verified binary explicitly. It uses the real
  local signature database in a temporary directory, no query-signature
  option, no RPC endpoint and the native offline option.
- **Compiler selection.** With a relative allowed directory, solc
  0.4.12 through 0.4.17 rejected the synthetic source. A single absolute
  temporary directory fixed all six. The per-version preparation probe
  verifies nonempty deployed code and mappings, plus the expected integer
  gate. It does not infer compatibility for every file in that version.
- **Scope.** Use every definition with deployed bytecode in the file.
  Instantiate a fresh native process per source/compiler unit. This isolates
  process-wide detector settings, including integer module state. No deployed
  definitions gives `no_contract`. A partial failure invalidates the native
  observation for the whole file.
- **Budget.** Use the release parser defaults, including breadth-first
  search, two transactions, maximum depth 128, loop bound 3, call depth 3,
  creation timeout 30 seconds, internal execution timeout 3,600 seconds
  and solver budget 25,000 ms. The host applies a 300-second wall limit per
  file by default. Startup and compilation consume part of that limit.
  The worker runs inside its own process group. A hard timeout terminates
  that group. The host defaults to one concurrent worker.
- **Completion.** Read native report objects before CLI serialization.
  Require a finish event for every definition and an empty exception list.
  Treat reported creation and execution timeouts, failed creation, solver
  uncertainty and unimplemented instructions as coverage failures. The
  release may prune individual paths without a log message. A completed
  result means that these checks passed within the configured bounds.
  It cannot certify exhaustive execution or security.

### Location and scoring contract

A native issue contributes its SWC and verified starting line in the primary
file. Locations belonging to a different file, including generated Yul, are
excluded. A primary-file finding without a usable location can still make a
file positive. Its line mask is empty. A program counter, compressed map
fragment or transaction trace never supplies a line. The adapter removes
import-edit lines from the compiled overlays and deduplicates after category
selection. An out-of-range line or unexpected ID invalidates the observation.

For `strict`, a file gets one binary decision per category. Localization uses
sets of one-based original source lines. In the two MANDO modes,
[detector-free CFG extraction](../shared/cfg.py) obtains the same
[node population](../shared/coordinates.py) used by the other
traditional adapters. The [overlap function](../shared/coordinates.py) handles
duplicate spans, unlocated nodes and extra function nodes. It projects truth
and predictions separately. A zero-node file produces `no_units`.
CFG-only failures leave all file decisions and strict line results intact,
including when all modes run together.

### Live scoring on 2026-12-25

The [shared scorer](../../evaluation/README.md#primary-scores-and-coverage)
uses `failure_policy=empty_prediction_v1` for `strict`, `mando`, `mando_typed`
and the paired `untyped_control`. A timeout, compilation failure, `no_contract`,
incomplete analysis or missing result gives a negative file decision and
an empty localization. Successful zero-alert analyses count toward coverage.
A missing prediction key becomes `missing_result`. Unexpected keys fail validation.

For eligible positive files, strict scoring counts distinct missed annotations.
The CFG worker can still supply nodes when Mythril fails. Each overlapping
positive node is a miss. Without a usable graph, the scorer counts one miss
per distinct annotated line, infers no clean nodes and records `fallback_files`
and `fallback_fn`. Label those cells using their `unit`. Both typed arms use
the same population. Comparing strict and MANDO line F1 mixes unit and rule changes.

Read `metrics` as the mean of five fold scores across the full population.
Keep `coverage` (`analyzed` divided by `files`), `failures` and `success_counts`.
`success_only` retains the original mean when every fold has a success.
MANDO reports add two-class Macro-F1, `pooled_metrics` and, if any file
succeeded, `pooled_success_only`. In the summary CSV, `precision`, `recall`,
`f1` and `paired_untyped_f1` use the primary policy. The `success_only_`
columns hold the diagnostic precision, recall and F1. A blank diagnostic
means its five-fold mean is unavailable.

The [offline checks](../../evaluation/README.md#verify-the-scoring-policy)
covered independent detector and CFG failures and the integer gate. Two
passes with synthetic observations on A reproduced the task scores with
cache reuse. All 42 CSV rows per pass agreed with the associated JSON
for primary F1, success-only F1, unit and coverage.

### Arithmetic coverage

For the pinned compilers, a 0.8.x file without the literal substring
`unchecked` disables the native integer module, even though the loader
registers it. The upstream check also sees comments. The preparation audit
forecasts this condition using only source bytes and version. Scoring uses
the actual per-process flag. No forced enabling, compiler downgrades or
substitute rules are applied.

| Dataset | AR contract pairs | Expected disabled | AR line pairs | Expected disabled |
| --- | ---: | ---: | ---: | ---: |
| A | 120 | 0 | 60 | 0 |
| B | 337 | 17 | 170 | 8 |
| B2R | 1,464 | 17 | 730 | 8 |

A disabled module produces `integer_disabled` for strict AR, typed AR and
the paired unrestricted control. Keep the affected pairs in primary scoring
with empty predictions. Exclude them from `success_only`. Standalone `mando`
uses the unrestricted pool whenever the native file completed. Its AR
coverage can therefore be higher even with the same eligible denominator.

## Recovery, audit and remaining measurements

The direct CLI default work root is `baselines/.work/mythril`. Native cache keys
include source SHA-256, compiler version and SHA-256, runtime metadata,
adapter and worker digests, and the wall limit. CFG keys additionally depend
on the import-line tuple and node extraction environment. Only completed
observations are stored. Cache reads check the key, checksum and structure.
A corrupt cache stops the run. Use a fresh `--work` directory to preserve
the original artifacts for inspection.

The local cache holds only the SWC and optional line per issue, definition
count, integer state and count of excluded locations. It omits transaction
sequences, source content and traces. CFG coordinates live separately.
A report path includes the mode, corpus, protocol, split digest, a settings
digest and task. Repeating an identical configuration replaces its report.
Use a separate work root for independent timing measurements.

- `observation_failures` describes shared native or CFG failures. The
  task and category rows are authoritative for metric eligibility.
  `integer_disabled_pairs` lists mode-specific abstentions. Read
  `files_without_positive_nodes` alongside CFG scores where present.
- `incomplete` signals reduced coverage. The command writes every requested
  report with numeric primary scores and finishes normally. A rerun reuses
  successes and retries failures. Repetition
  cannot resolve a deliberate native gate. A new time budget gives a distinct
  cache key. Preserve the original run for comparison.
- Before publishing measurements, record the Git SHA, host, budget and
  installed package inventory, then retain all reports with their split
  identities. Review completion rates by compiler and category. A slower
  budget or changed mapping must be reported as a separate experiment.

### Repeat the validation

For the full multi-dataset suite, use a complete checkout and the [general setup](../../envs/tool-mythril/README.md#other-registered-datasets).
Use a complete checkout and the same source and compiler stores. The grid test reads all source
copies and injects synthetic alerts and spans. It writes only temporary
reports. The opt-in native test uses the two fixed probes.

```bash
p=baselines/.venv-mythril/bin/python
"$p" -m baselines check --dataset all
"$p" -m baselines.traditional.mythril.verify
MYTHRIL_SMOKE=1 MYTHRIL_GRID=1 SLITHER_SMOKE=1 \
    "$p" -B -m unittest discover -s baselines/tests -v
```

For measurements use the [run guide](README.md#run-from-the-repository-root).
The CPU profile has been tested on Linux x86-64. WSL2 and a full native
corpus pass remain unverified.
