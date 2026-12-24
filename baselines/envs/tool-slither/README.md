# Slither 0.11.3 environment

For a clean computer, follow [the independent Git instructions](../../traditional/slither/FRESH_CPU.md).
The following lower-level commands assume a complete existing checkout.

Use Linux x86-64 or WSL2, Git and Python 3.12 with venv support. Run from the
repository root. The setup script creates or updates `baselines/.venv-slither`.
It checks dependencies, source integrity, the isolated import and the version.

```bash
bash baselines/envs/tool-slither/setup.sh
source baselines/.venv-slither/bin/activate
python -m baselines.traditional.slither.verify
```

The [requirements](requirements.txt) install [the checked-in source](../tool-cfg/upstream/)
in editable mode. No second Git clone is needed. Rerun setup after moving the
checkout or upgrading from the original wheel installation. Keep the package
files unchanged. Python dependencies and build tools may require network access
at first setup. To select a specific Python 3.12 executable for a new environment,
set `PYTHON` when running the script.

For a separately managed environment, activate it and run these commands
from the repository root instead.

```bash
python -m pip install -r baselines/envs/tool-slither/requirements.txt
python -m pip check
python -m baselines.traditional.slither.verify
```

The CPU benchmark uses explicit paths to native solc binaries under
`$MANDOHGT_WORK/solc` (default `data/mandohgt/solc`). It never changes the
global solc selection. Keep this environment separate from legacy MANDO-HGT
graph preparation. See [the handoff](../../traditional/slither/HANDOFF.md)
for native tests and [the run guide](../../traditional/slither/README.md)
for input preparation and report locations.
