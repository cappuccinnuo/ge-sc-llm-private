# Local source views

The adapter reads the [registered metadata](../common/datasets.py) for A, B and B2R.
There is no need to move or duplicate any data. A uses the checked-in
`experiments/ge-sc-data/source_code/<category>/source_files/` copies. B and B2R
use the same compiled views as [MANDO-HGT](../../mandohgt/README.md). Sources with
edits come from the versioned overlay. The remainder come from the pinned
repositories under `MANDO_DATA_DIR` (default `data/`), with CRLF normalized to LF.
The first `--fetch` may require a large Git download. Use a separate empty
`MANDO_DATA_DIR` if those checkout names are already used for other revisions.

## Optional mirrors

Place the exact benchmark files at `baselines/datasets/<dataset>/<category>/<name>`,
or supply the parent of the dataset directories with `--data-root`. Examples include
`A/reentrancy/<name>.sol` and `B2R/time_manipulation/<name>.sol`. Use the names
in `python -m baselines inputs`. B and B2R require the **compiled** copies,
including the approved edits. A expects each local source file byte for byte.
Source trees are ignored by Git.

A dataset directory selects that mirror for the entire dataset. Leave it absent
until populated. With an explicit root, missing files never fall back to other
trees. Every selected file must match the registered SHA-256. Changing membership,
labels or source revisions requires a reviewed [dataset provider](../common/README.md)
and new splits. The directory layout only changes where verified bytes are read.
