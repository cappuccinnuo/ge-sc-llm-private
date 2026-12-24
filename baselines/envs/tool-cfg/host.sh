# Source from a setup script after changing to the repository root.
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV

ensure_uv() {
    local bootstrap="baselines/.venv-$1-bootstrap"
    if ! command -v uv >/dev/null; then
        if [[ ! -x "$bootstrap/bin/uv" ]]; then
            python3 -m venv "$bootstrap"
            "$bootstrap/bin/python" -m pip install uv==0.14.0
        fi
        export PATH="$PWD/$bootstrap/bin:$PATH"
    fi
    uv --version
}

install_host() {
    local name=$1 cfg=$2 profile=baselines/envs/tool-cfg
    local venv="baselines/.venv-$name"
    local requirements="$profile/requirements.txt"
    if [[ ! -x "$venv/bin/python" ]]; then
        uv venv --python "${PYTHON:-3.12}" "$venv"
    fi
    "$venv/bin/python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' ||
        { echo "Expected Python 3.12 in $venv" >&2; return 1; }
    if ((cfg)); then
        "$venv/bin/python" -B -c 'from baselines.traditional.shared.cfg_release import verify_snapshot; verify_snapshot()'
    else
        requirements="baselines/envs/tool-$name/requirements.txt"
    fi
    uv pip install --python "$venv/bin/python" -r "$requirements" -c "$profile/host-constraints.lock"
    uv pip check --python "$venv/bin/python"
    if ((cfg)); then
        "$venv/bin/python" -B -m baselines.traditional.shared.cfg_release
    fi
}
