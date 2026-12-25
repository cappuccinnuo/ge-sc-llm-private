#!/usr/bin/env bash
# The historical replay and registered A folds are standard-library only.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
envdir=baselines/.venv-oyente
host=${OYENTE_PYTHON:-$envdir/bin/python}
if [[ -z ${OYENTE_PYTHON:-} && ! -x $host ]]; then
    python3 -m venv --without-pip "$envdir"
fi
"$host" -B -c 'import sys; sys.version_info >= (3, 10) or sys.exit("Use Python 3.10 or later.")'
if [[ ${DATASET:-A} != A ]]; then
    if [[ -z ${OYENTE_PYTHON:-} ]]; then
        "$host" -m ensurepip
        "$host" -m pip install --disable-pip-version-check -r baselines/envs/tool-oyente/requirements.txt
    fi
    "$host" -B -c 'import sklearn; print("scikit-learn", sklearn.__version__)'
fi
"$host" -B -c 'import sys; print("OYENTE_ENV_OK", sys.executable, sys.version.split()[0])'
