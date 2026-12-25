# Oyente evaluation handoff

**2026-12-25** · Additional candidate · Archived observations and offline scoring

[Setup](../../envs/tool-oyente/README.md) · [Commands and schema](README.md)
· [A scores](SCORES.md) · [Historical reconstruction](mando2022/README.md)

## Scope and interpretation

The implementation starts from [baselines at c69b5d4](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/c69b5d4f4c0885c9b5a5a554062bf1d6b90df627).
The [registry](../../registry.csv) keeps all 12 RHDA comparisons intact.
Oyente is an additional candidate for contract and localization evaluation.
This delivery includes the scoring environment, saved observations, reference
coordinates, independent checks and reports. Native Oyente execution and
fresh A, B and B2R measurements remain outside the supplied evidence.
Never report the absence of an archive match as an observed timeout.

There are two independent denominators.

| Study | Inputs | Ground truth | Estimator |
| --- | --- | --- | --- |
| MANDO Table IV | 128 Curated file/category entries, 127 filenames, 8,054 nodes | Frozen graph labels | Pooled node counts within each category |
| Registered A | 846 contract and 423 localization pairs before mode selection | Current A contract and original-line annotations | Equal mean of five file folds, seed 42, with separate pooled diagnostics |

The [historical replay](mando2022/replay.py) matches all seven displayed
Buggy-F1 percentages and six of seven Macro-F1 percentages. Arithmetic yields
82.745761% and displays as 82.7%. The paper displays 82.8%. Preserve the
difference. Of 128 entries, 72 lack a matched report, one failed compilation
and 55 have a nonempty analysis list. One of the 55 has a timer exception
in a destructor despite four completion markers. The paper reconstruction
keeps its returned locations. The sensitivity comparison excludes it and
uses 54 successes. A timer warning alone cannot prove the run timed out.

## Data provenance

- [SmartBugs results](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793/results/oyente)
  supply reports and logs. [observations.json](observations.json) holds
  compact status, message and line records, Git blob identities, input
  hashes, repository revisions and the fold number of each sorted A origin.
  The historical source-to-report association is inferred from the archived
  name and corpus. Those result files do not attest source hashes themselves.
- [Curated](https://github.com/smartbugs/smartbugs-curated/tree/230e649123477eff332742a59a1c7cc6dc286cab/dataset)
  supplies the source identity check for A. Of the 56 matched names, three
  differ in bytes and get `source_mismatch`. Another has a compiler error
  and one carries the timer warning. This leaves 51 accepted positives.
- [Wild](https://github.com/smartbugs/smartbugs-wild/tree/91ec17573d3e0f42cc7d4a6d2883b941901c26e5)
  supplies 327 distinct negative names for 423 pairs. One source is identical
  byte for byte. For 326, restoring CRLF from the registered LF copy reproduces
  the original Git blob. This preserves line numbers. Of 327 distinct reports,
  90 have valid completed analyses, 231 show compilation errors and six
  contain placeholders after Python errors. At the pair level the counts
  are 115, 300 and eight. This gives **166/846** usable file observations
  and **51/423** usable node observations in standalone untyped mode.
- The [SolidiFI audit](SOLIDIFI.md) found zero exact input matches for
  250 archived analyzed files with 613 report fragments. Exclude these
  fragments. Keep all 295 A SolidiFI pairs as missing observations.
- [MANDO graphs](https://github.com/MANDO-Project/ge-sc/tree/388df2634a8d8a274ed0112da4bc84a368428e56/experiments/ge-sc-data/source_code)
  supply 120,597 ordered spans for the 423 positive A pairs. Each original
  source under its category's `buggy_curated` folder matched the registered
  A source blob. [spans.json.gz](spans.json.gz) stores start and end lines,
  including repeated spans and virtual trailing lines. Use the checked
  [primitive graph reader](../shared/mando2022.py) to verify the coordinates.
  No deserialization of archived classes is needed.
- Reprojecting A labels onto these spans changes 12 node labels in two
  files relative to the old graph labels. RE gains six and loses five. UL
  gains one. The current projection has 65,169 positive nodes. Both files
  have missing results. The 128-entry replay retains the original labels.
  The shared native adapters may use a newer graph population.

## Mapping and scoring

The [historical mapping](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L50-L55)
assigns six messages to five categories. The
[archived reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L176-L181)
uses each located error's message and original line. The
[later classification](https://github.com/smartbugs/smartbugs/blob/27d5de6aea4c2be7489d279b368f74111edf8c91/tools/oyente/findings.yaml)
also associates the transaction-ordering flag with SWC-114. This addition
is limited to strict file decisions. The original schema supplies no TOD line.

| Category | Evidence | Scope |
| --- | --- | --- |
| AC | Parity multisig bug 2 | Historical subtype only |
| AR | Integer overflow and underflow | Two checks |
| DoS | Callstack depth | Specific subtype |
| FR | Transaction-ordering flag | Strict contract only |
| RE | Re-entrancy | Located warning |
| TM | Timestamp dependency | Located warning |
| UL | No mapped check | Unrestricted subset only |

[projection.py](projection.py) filters before pooling. The unrestricted
mode accepts any of the six historical messages. Typed mode also computes
an unrestricted control on its five supported subsets. Both arms use the
same folds, status and coordinates. The [runner](runner.py) passes all
decisions to the [shared scorer](../shared/scoring.py). The registered
comparisons use `empty_prediction_v1`. Failures predict a negative file
and an empty localization. They reduce coverage and are omitted from the
successful subset. A successful report with no retained warnings remains
in both denominators. A fold with zero successes makes the success-only
five-fold mean unavailable. Report pooled scores under their own heading.
Keep the [A breakdown](SCORES.md) with any discussion of these figures.

## Verification and maintenance

Run the [fresh checkout sequence](../../envs/tool-oyente/README.md#dedicated-checkout).
The standard-library A path checks 846 local source hashes and validates
all 14 split digests through the shared Benchmark. With the optional
scikit-learn profile, the tests independently regenerate the assignment.
The B and B2R tests use synthetic saved observations on the frozen manifests.
The registered comparisons require a dataset-specific observation file for
B and B2R. No published A results are silently carried across.

The historical verifier checks 69 reports, 69 logs, seven graph objects
and one mapping CSV. The A verifier checks the full graph population, the
53 source-compatible Curated reports and, with `--wild`, 327 additional
reports and logs. The local mirror contains `ge-sc/` and `smartbugs-results/`
at the pinned revisions shown above. Run from the repository root.

```bash
python3 -B -S -m baselines.traditional.oyente.mando2022 --mirror "$MIRROR"
python3 -B -S -m baselines.traditional.oyente.verify --mirror "$MIRROR" --wild
python3 -B -m unittest baselines.tests.test_oyente baselines.tests.test_oyente_replay -v
```

The reference check found matching shared and typed masks for every one
of the 51 accepted A positives. An independent count check agreed across
225 folds including the paired control. Recheck the join and status reasons
before changing the observation index. Keep separate reports for different
evidence revisions and preserve the historical comparison. Never reuse a
report solely because a SolidiFI filename or injection CSV matches.
