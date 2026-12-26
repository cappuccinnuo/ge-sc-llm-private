# MVD-HG environment

Follow the [one-method checkout and launcher](../../deep_learning/shared/mvd_hg/README.md).
The launcher owns a Python 3.12 training environment and a separate Python
3.8 environment for the pinned V0 parser. It needs no DGL or global Slither
installation. The training dependency pins are in [requirements.txt](../../deep_learning/shared/mvd_hg/requirements.txt).
The [pinned sources](../../deep_learning/shared/mvd_hg/UPSTREAM.md) ship with
the benchmark. The setup command checks them locally. Python packages,
compilers and B2R inputs have separate installation and cache requirements.
See the [handoff](../../deep_learning/shared/mvd_hg/HANDOFF.md) for checks and limitations.
