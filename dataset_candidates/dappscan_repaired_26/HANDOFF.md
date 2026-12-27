# Engineering handoff for the repaired DAppSCAN archive

## Scope and provenance

The branch is `dataset-b-v2-time-dedup` in `cappuccinnuo/ge-sc-llm-private`. The archive lives at `dataset_candidates/dappscan_repaired_26/`, outside `hcg/datasets/`. The reference revision for the parent comparison is [e113ce1832c4](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/e113ce1832c4049dc1535166cb7da132117331c0). The official dataset, labels, splits, graph builders, scoring code and environments are unchanged.

The source was Claude's `dataset-b-repaired.patch`, identified by the mail patch header `e0658eb9711bc378c3a540e1249ddd5a794bf6a4`. That identifier belongs to the supplied patch. The import extracted selected files without applying the patch to the dataset branch.

| Item | SHA-256 |
|---|---|
| Supplied patch | `4053b8ee737c845b215045f1f083b276b065caa20ea2f41829626100dd723e2b` |
| Full source manifest before filtering | `848525e1e7a19de26b48533b9a08beb7065dd1207ede1911bcf724ff03723567` |
| Claude's original report | `14b092afdc42b84afdefa6a26eb2d06d5047d48adcda316a8f3d7a2a5db413ef` |
| Original V3s evidence ZIP | `54e750742a51684c49e3eb9de9cbe8483a836f895e7864c3721d7ea33a547d9a` |

[Claude's report](DATASET_B_REPAIR_AUDIT.md) is preserved byte for byte, including its historical paths and assessments. It covers 26 annotated files, two SmartBugs Wild files and 29 rejections. The [local manifest](dataset_b_repaired.json) keeps only the 26 DAppSCAN entries under `accepted`, unchanged from the patch. That field describes Claude's original selection. The original metadata and digests are retained for provenance. The two SmartBugs Wild sources, rejected files, full patch and original 57-file test are outside this import.

**Use the [independent summary](validation/summary.csv) for strict graph status.** The manifest's historical graph fields describe a different check. Keep the failed source in the archive and out of any graph-ready count.

## Retrieve and check the archive

The following example uses a new sparse checkout. An existing checkout can run the same verifier directly.

```bash
git clone --depth 1 --filter=blob:none --sparse --single-branch \\
  --branch dataset-b-v2-time-dedup \\
  https://github.com/cappuccinnuo/ge-sc-llm-private.git dappscan-26-review
cd dappscan-26-review
git sparse-checkout set dataset_candidates/dappscan_repaired_26
python3 dataset_candidates/dappscan_repaired_26/verify.py
```

For the optional comparison, obtain the three manifests in the same checkout. Non-cone mode below replaces the sparse selection in this **new** review checkout.

```bash
git sparse-checkout set --no-cone \\
  '/dataset_candidates/dappscan_repaired_26/' \\
  '/hcg/datasets/dataset_b_compiled.json' \\
  '/hcg/datasets/dataset_b2r.json' \\
  '/hcg/datasets/dataset_b2r_compiled.json'
python3 dataset_candidates/dappscan_repaired_26/verify.py --check-parent
```

Expected output with the parent comparison enabled

```text
Archive OK: 26 sources, 27 pairs, 216 archived runs (158 passed), 299 positive nodes
Strict coverage by pair: 11 full statement, 15 contract only, 1 expected failure
Dataset B origin hashes and labels match. No candidate origin in B2R.
```

[verify.py](verify.py) uses only the Python standard library. It checks [SHA256SUMS](SHA256SUMS), the source inventory, reversal of each recorded edit, run settings, label sets, statement coverage, independent feature checks and review totals. The extra mode matches each original source hash, category, line list and historical status against Dataset B. It checks exact origin paths against both B2R manifests. It does not test near-duplication, rerun Solidity or determine label truth. If those parent files change in a future revision, repeat the check against the archive commit before interpreting a mismatch.

## Read one record

1. Find the file and category in [summary.csv](validation/summary.csv). Join by source SHA-256 and category. Use the full `source_filename` under [dataset_b_repaired/](dataset_b_repaired/). A basename can occur in several audits. The archived `GenesisGroup.sol` has ID `ff4012a53d` and category AR.
2. Find the entry by its full origin key under `accepted`. `sha256` identifies the repaired bytes. `normalized_sha256` identifies the cleaned text recovered after reversing the recorded line edits. `labels` uses one-based source lines. The `sources` list records dependency provenance.
3. Use `run_key` in the [evidence ZIP](validation/DAppSCAN_26_V3s_Evidence.zip). For example, `00_0_4_1_1` identifies input 0, category 0, crytic-compile 0.2.4, optimization enabled and Python hash seed 1. `inputs.json` supplies the input order and tool hashes. `runs.json` contains the result. `positive_nodes.csv` provides the intersections with labelled lines. Node IDs are local to one run.
4. Read the label support grade separately. The [original label evidence](validation/DAppSCAN_26_Label_Evidence.csv) includes the SWC, source link, historical audit, report pages and review notes. The [review narrative](validation/DAppSCAN_26_Label_Review_CN.md) explains the judgments. The English summary provides a short note for every pair. Empty graph fields mean the run failed before producing a strict graph.

## Historical build conditions and results

The archived tests used Python 3.8.20, Slither 0.8.0, NetworkX 2.6.3 and the project parser `strict-compact-array-enum-v1`. They compared isolated crytic-compile 0.2.0 and 0.2.4 processes, two optimizer settings and `PYTHONHASHSEED` values 1 and 2. The 13 solc builds are pinned per input with hashes in `inputs.json` and `solc/solc.json`. The repository entry points do not automatically load the candidate manifest.

The graph implementation was checked against `stage2-n3-function`. Eighteen of 19 tracked source blobs matched. The remaining difference in `semgraph/stage2/extract.py` concerned reading migrated legacy indexes. The checks used freshly parsed records. Consult the two blob IDs per file in `inputs.json` when comparing future runs. The archive includes the run evidence. Recreating that software environment requires the original graph code and dependencies.

| crytic-compile | Optimizer off, files passed | Optimizer on, files passed |
|---|---:|---:|
| 0.2.0 | 13/26 | 15/26 |
| 0.2.4 | 22/26 | 25/26 |

The selected per-file settings give 13 successful files on 0.2.0 without optimization, two on 0.2.0 with optimization, nine on 0.2.4 without optimization and one on 0.2.4 with optimization. One further file on 0.2.4 without optimization fails strict parsing. The three files using `--optimize` are `IdleLiquidityModule.sol`, `StakingRewardsV3-1.sol` and `DeltaNeutralVault.sol`.

There are 27 file and category pairs because `BankingNode.sol` has FR and RE labels. Four configurations and two seeds give 216 trials. Of those, 158 passed, 44 failed on an incompatible option, 10 on stack depth and four on assembly parsing. Counts in the next table use the manifest settings and count each pair once.

| Category | Pairs | Full statement coverage | Contract coverage only | Strict failure |
|---|---:|---:|---:|---:|
| AC | 5 | 3 | 2 | 0 |
| AR | 4 | 3 | 1 | 0 |
| DoS | 6 | 2 | 3 | 1 |
| FR | 4 | 0 | 4 | 0 |
| RE | 5 | 0 | 5 | 0 |
| TM | 1 | 1 | 0 | 0 |
| UL | 2 | 2 | 0 | 0 |
| Total | 27 | 11 | 15 | 1 |

The 26 successful pairs represent 25 files. All 273 labelled line occurrences intersect a graph node. Of these, 190 intersect statements carrying an expression or intermediate representation. The 299 positive nodes can span more than one line. The 11 fully covered pairs each meet the direct statement rule. The remaining 15 successful pairs represent 14 files.

### Differences from the original report

- **ConsiderationPure.sol** compiled under 0.2.4 with both optimizer settings. Strict Slither parsing failed on an inline assembly reference in both cases. The default parser returned an incomplete result. The skip-assembly diagnostic also produced a different graph. Both diagnostics remain outside the success count.
- **Consideration.sol** produced 4,214 CFG nodes, 151 CG nodes, 4,373 V3s nodes and 14,408 V3s edges under the strict parser. Six of 12 labelled lines hit statements. Use these counts in place of the historical default-parser result.
- **Compiler comparisons** found equal final topology and aligned labels where both configurations succeeded. At fixed optimization, 13 files could be paired with optimization disabled and 15 with it enabled. At a fixed interface version, 13 files on 0.2.0 and 22 on 0.2.4 could be compared across optimizer settings. Separate option-removal and AST-only controls remain diagnostics. No equality claim extends to a failed build, bytecode equivalence or the semantics of a source rewrite.
- **Nondeterminism** affected upstream call graph details for `GenesisGroup.sol` and `xTRIBE.sol`. Final V3s structures and aligned scoring targets were stable. Two IR strings in `Consideration.sol` contained process-specific addresses. Address normalization applied only to the comparison copy.

## Annotation review and limits

The original category and line lists were retained. Six labelled lines have changes to error reporting in the compatibility patch. They are DeltaNeutralVault lines 150, 196 and 199, CToken line 375 and BankingNode lines 418 and 421. Do not reformat these sources or normalize their line endings. The archive preserves the original bytes, including absent final newlines.

| Independent support | All 27 pairs | Strict graph passed | Full statement coverage |
|---|---:|---:|---:|
| A, clear historical category evidence | 10 | 10 | 5 |
| B, conditional on scope, definition or version | 9 | 9 | 3 |
| C, insufficient evidence for the original label | 8 | 7 | 3 |

Three Timvi files share one audit finding. The five A-grade pairs with full statement coverage represent three distinct findings. Grade A alone does not certify a specific root-cause line. A B or C grade never creates a clean sample. These selected files cannot estimate the error rate of the full dataset.

The ZIP retains the original README and CSV tables, per-run records, parser and feature checks, controlled comparisons, repeat trials, difference reports and solc evidence. Existing results were archived and checked for consistency. No new graph generation, model training or scoring took place during import.

Any future inclusion needs an explicit dataset version, a label decision per pair and a separate check of matching negatives, deduplication and project-level split groups. The original report lists four candidates sharing projects with existing B2R files. Keep exact-path exclusion and project overlap distinct.
