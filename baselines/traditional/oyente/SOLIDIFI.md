# SolidiFI archive identity check

The [published Oyente archive](https://github.com/DependableSystemsLab/SolidiFI-benchmark/tree/72ab2fc54b3f69f86692bbbd327b42659fb73612/results/Oyente/analyzed_buggy_contracts)
contains 613 JSON reports alongside 250 analyzed Solidity files. **Zero analyzed
source blobs matched the registered SolidiFI inputs.** The archive contributes
no observations to A, B or B2R. An absent match supplies no evidence about
the tool's execution status on a registered source.

The [inventory](solidifi.json) compares Git blob IDs across whole sets,
including potential matches under different filenames.

| Pinned input group | Source files | Exact matches to analyzed blobs |
| --- | ---: | ---: |
| [Canonical SolidiFI sources](https://github.com/DependableSystemsLab/SolidiFI-benchmark/tree/4b0573e1b3f7031396de6f48f7f3e7380222ad3a/buggy_contracts) | 350 | 0 |
| Registered A SolidiFI copies, a subset of the canonical blobs | 295 | 0 |
| Compiled B and B2R source overlays shared by both datasets | 55 | 0 |

The 295 other SolidiFI files in B and B2R each retain their upstream
SHA-256 in the composition and compiled manifests. The 55 overlays have
pragma edits. Both upstream revisions have identical canonical source
inventories. The analyzed files live in a separate directory. Even though
245 of the 250 paired injection CSVs match exactly, none of the associated
analyzed source blobs do. A shared filename or annotation log is insufficient
to transfer an old report.

## Independent offline check

Use a local SolidiFI-benchmark Git mirror containing both upstream revisions
and a project checkout containing the pinned baseline revision in
[solidifi.json](solidifi.json). From the project root run

```bash
python3 -B -m baselines.traditional.oyente.solidifi --mirror /path/to/SolidiFI-benchmark
```

The [validator](solidifi.py) reads Git tree metadata, checks the set
intersection and verifies the inventory digest. It needs neither a checked
out source tree in the mirror nor a detector. The expected message is
`SOLIDIFI_EXCLUSION_OK source_files=250 report_files=613 matches=0`.
This optional audit is independent of the 128-entry historical replay.
