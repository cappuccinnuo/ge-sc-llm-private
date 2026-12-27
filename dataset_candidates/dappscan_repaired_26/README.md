# 26 repaired DAppSCAN candidates from Dataset B

**Archive only.** These sources are outside the official B2R dataset. This directory has no registration, training split, graph cache or negative pool. Use [the English handoff](HANDOFF.md) for the toolchain, evidence and limitations.

Claude selected 26 annotated DAppSCAN files from the original 57 excluded files. This archive keeps those exact 26 repaired sources, including the one that later failed strict parsing. It excludes the two SmartBugs Wild sources and the later reconsideration of rejected files.

| Strict Slither 0.8.0 and V3s result | Files | File and category pairs |
|---|---:|---:|
| All labelled lines directly covered by statements | 11 | 11 |
| Contract coverage only | 14 | 15 |
| Strict parsing failed | 1 | 1 |
| Total | 26 | 27 |

`BankingNode.sol` has two categories. `ConsiderationPure.sol` failed strict parsing and remains here for traceability. The independent historical report review found clear category evidence for 10 of 27 pairs, conditional evidence for 9 and insufficient evidence for 8. Graph coverage alone cannot establish whether the annotation is correct.

## Where to start

- [English results by file and category](validation/summary.csv) links each decision to a source filename, SHA-256 and run key.
- [Repaired Solidity files](dataset_b_repaired/) and [repair manifest](dataset_b_repaired.json) preserve the submitted text, original labels, edit records and build settings.
- [Claude's original repair report](DATASET_B_REPAIR_AUDIT.md) covers all 57 historical decisions. Its graph claims predate the strict V3s checks. The handoff explains the differences.
- [Graph checks](validation/DAppSCAN_26_V3s_Check.csv), [complete V3s evidence](validation/DAppSCAN_26_V3s_Evidence.zip), [label evidence](validation/DAppSCAN_26_Label_Evidence.csv) and [label review](validation/DAppSCAN_26_Label_Review_CN.md) retain the prior results in their original language.

## Quick verification

From the repository root, run the following command with Python 3.8 or later.

```bash
python3 dataset_candidates/dappscan_repaired_26/verify.py
```

For a checkout containing the original B and B2R manifests, append `--check-parent`. Both modes are read-only. They verify the archive without installing compilers or running inference.
