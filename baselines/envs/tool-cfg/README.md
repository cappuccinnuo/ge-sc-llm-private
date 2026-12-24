# Pinned CFG parser and Python host

The [540-file release](UPSTREAM.md) holds the original Slither 0.11.3 package
and build files. Its Git tree is `a16757d751324941316d673ba6322f11ce0c0ef8`.
The source moved intact from the former Slither adapter directory. Slither
uses its detector API. SmartCheck, Mythril and Securify use its parser
exclusively in the [coordinate worker](../../traditional/shared/cfg_worker.py).
The parser enumerates nodes. It never consumes a prior analysis or runs a
detector. The native Mythril worker has a separate Python 3.10 environment.

Each tool setup sources [host.sh](host.sh) and installs [requirements.txt](requirements.txt)
with [host-constraints.lock](host-constraints.lock) into its own Python 3.12
environment. A checkout-local bootstrap installs uv when needed. Set `PYTHON`
to a Python 3.12 path to select a host interpreter explicitly. The default
uses uv's Python selection. No global environment is changed.
[Verification](../../traditional/shared/cfg_release.py) checks the inventory
before building and the isolated import path after installation.

Use a [tool launcher](../../traditional/shared/README.md) to install the profile.
For a future Slither release, preserve this parser pin for existing comparisons.
Introduce a separate source profile for a detector-only upgrade. To intentionally
change the evaluation population, version the geometry and rerun the parity
tests before comparing scores. Preserve the [license](upstream/LICENSE).
