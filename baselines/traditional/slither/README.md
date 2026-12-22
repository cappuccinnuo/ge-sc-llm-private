# Slither 0.11.3 on A, B and B2R

This adapter runs the [checked-in Slither package](upstream/slither/) from
[the official release](https://github.com/crytic/slither/tree/f571b6b666d22045ae27dd1fc99024e3f951f1ee).
See the [handoff](HANDOFF.md) for the reproduction history and the
[source inventory](UPSTREAM.md) for verification. The adapter uses the shared file folds and scores
the same fixed decisions at two granularities. The [registry](../../registry.csv)
retains RHDA Table 3 membership. Source-line results are a supplementary comparison.
The version and mapping below are choices for this experiment. They do not
establish the settings used in RHDA or MANDO-LLM.

For the separate DSAA 2022 comparison, see the [MANDO Table IV replay](mando2022/README.md).
It uses historical SmartBugs reports and graph nodes. It does not change this adapter.

## Run from the repository root

Run [setup](../../envs/tool-slither/README.md) once per checkout, including when
migrating from a wheel installation. Activate the environment in each new shell.

```bash
bash baselines/envs/tool-slither/setup.sh
source baselines/.venv-slither/bin/activate
python -m baselines check --dataset all
python -m baselines.traditional.slither --dataset A --plan
python -m baselines.traditional.slither --dataset A --fetch
python -m baselines.traditional.slither --dataset B --fetch
python -m baselines.traditional.slither --dataset B2R --fetch
```

- Default `--task both` scores contract and line. Select `--task contract` or
  `--task line` to report one. Both reuse the same category decisions on the
  entire supported contract population, without training or threshold fitting.
- `--plan` checks only metadata and split digests. `--prepare-only --fetch`
  verifies sources, compiler hashes and the tool environment without analysis.
  Drop `--fetch` for offline use after preparation. See [source views](../../datasets/README.md)
  for the default inputs and optional local mirrors.
- `--protocol file_kfold5` is the original random assignment, seed 42.
  [Other protocols](../../common/README.md) are separate experiments.
  Changing folds reuses successful decisions and recomputes both task scores.
- `--work` defaults to `baselines/.work/slither`. The aggregate report is
  `<work>/<dataset>/<protocol>/<split digest prefix>/<task>.json`. A repeat
  updates that report. Use another work directory to retain independent runs.

## Predeclared category mapping

The official [detectors](https://github.com/crytic/slither/tree/0.11.3/slither/detectors)
supply the checks. [projection.py](projection.py) defines the experiment's
mapping. A supported category includes only the listed patterns.

| Category | Selected checks |
| --- | --- |
| Access control | `tx-origin`, `arbitrary-send-eth`, `controlled-delegatecall`, `controlled-array-length`, `suicidal`, `unprotected-upgrade` |
| Arithmetic | N/A. No general overflow and underflow check selected. |
| Denial of service | `calls-loop`, `return-bomb` |
| Front running | N/A. No general transaction-ordering check selected. |
| Reentrancy | `reentrancy-eth`, `reentrancy-no-eth` |
| Time manipulation | `timestamp` |
| Unchecked low-level calls | `unchecked-lowlevel`, `unchecked-send` |

The five supported categories cover the following file/category pairs before
tool failures. A file may occur in more than one category.

| Dataset | Contract | Line-eligible positives |
| --- | ---: | ---: |
| A | 638 | 319 |
| B | 1,191 | 593 |
| B2R | 2,112 | 1,041 |

## Projection and scoring

1. Use [MANDO-HGT compiler pins](../../../mandohgt/config.py). A follows
   `hcg.compiled.check.compiler_for` with the authors' compiler set and 0.4.25 fallback.
   B and B2R use each overlay's pinned release. Verify all selected copies before
   deduplicating by source digest, compiler and imported-line mask.
2. Run the 13 checks in an isolated temporary directory. Parse
   [JSON](https://github.com/crytic/slither/wiki/JSON-output) on successful completion.
   The file decision is positive when any matching target evidence remains in any
   definition. Ignore dependency locations and code inserted on flattened import lines.
3. Use distinct one-based lines of target statement nodes. For reentrancy use only
   tagged external calls, calls sending ether and variable writes. Ignore repeated
   context. `suicidal` and `unprotected-upgrade` provide coarse evidence. They can
   make a file positive but contribute no lines. A missed annotated line remains
   a false negative. Keep all line-eligible files, including those with no reports.
4. Apply the [shared scorer](../../evaluation/README.md) on held-out folds. A
   category with tool failures has coverage and diagnostics only. Unsupported
   categories remain N/A at both levels. Compare only matching evaluation units
   and supported category subsets.

## Recovery and provenance

The timeout is 120 seconds per unit by default. Change it with `--timeout`.
Successful normalized category decisions are cached locally by source, compiler,
import mask, projection policy, environment and flags. Temporary raw output is
discarded. No reference labels or fold IDs enter the cache key. Failures remain
uncached. Rerun the same command after a timeout or interruption. An incomplete
run writes its report and exits nonzero. Full input verification is still required
on replay. Do not commit local caches or source copies.

The automated native smoke test checks successful positive and negative cases
and replay under another fold assignment. Dataset plans and unit tests do not
establish full-corpus detector coverage or reproduce a published score.
