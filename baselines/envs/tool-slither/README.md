# Slither 0.11.3 environment

Use a dedicated Linux x86-64 environment (including WSL2), Git, and Python 3.12.
The pinned solc binaries run on CPU. Keep this environment separate from the
legacy MANDO-HGT graph generator. The adapter uses the current Python interpreter
and an explicit native compiler path for each unit. It never switches global solc.

From the repository root, run

```bash
python3.12 -m venv baselines/.venv-slither
source baselines/.venv-slither/bin/activate
python -m pip install -r baselines/envs/tool-slither/requirements.txt
python -m pip check
python -m unittest discover -s baselines/tests -v
SLITHER_SMOKE=1 python -m unittest baselines.tests.test_slither.RunnerTests.test_native_both_tasks_and_replay -v
```

The optional smoke test uses two small synthetic sources, five folds and cache replay.
It fetches a SHA-256-pinned solc 0.4.25 if missing. The [benchmark](../../traditional/slither/README.md)
selects only the required versions under `$MANDOHGT_WORK/solc` (default
`data/mandohgt/solc`). Official Solidity binaries and the solc-bin mirror are
checked against the repository pins before execution. If a local binary fails
verification, inspect it before moving it out of this directory and retrying.
The requirements pin the analyzer, compiler frontend and split library. Each
report captures all installed package versions, the Python version and compiler hashes.
