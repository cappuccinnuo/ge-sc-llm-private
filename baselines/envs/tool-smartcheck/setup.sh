#!/usr/bin/env bash
# Build in a disposable directory. Keep upstream/ and other Python environments intact.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
case "${1:-}" in
    "") cfg=1 ;;
    --standalone) cfg=0 ;;
    *) echo "Usage: bash baselines/envs/tool-smartcheck/setup.sh [--standalone]" >&2; exit 2 ;;
esac
if [[ -n "${SMARTCHECK_JAVA_HOME:-}" ]]; then
    export JAVA_HOME="$SMARTCHECK_JAVA_HOME"
elif [[ -x /usr/lib/jvm/java-8-openjdk-amd64/bin/javac ]]; then
    export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
elif [[ -z "${JAVA_HOME:-}" ]] && command -v javac >/dev/null; then
    export JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")"
fi
if [[ -z "${JAVA_HOME:-}" || ! -x "$JAVA_HOME/bin/javac" ]] ||
        ! "$JAVA_HOME/bin/javac" -version 2>&1 | grep -q '^javac 1\.8\.'; then
    echo "Select a JDK 8 installation with SMARTCHECK_JAVA_HOME. See envs/tool-smartcheck." >&2
    exit 1
fi
JAVA_HOME="$(cd "$JAVA_HOME" && pwd -P)"
export JAVA_HOME
export PATH="$JAVA_HOME/bin:$PATH"
command -v mvn >/dev/null || { echo "Install Maven 3.x first." >&2; exit 1; }
mvn -version

venv=baselines/.venv-smartcheck
if [[ ! -x "$venv/bin/python" ]]; then
    "${PYTHON:-python3.12}" -m venv "$venv"
fi
python="$venv/bin/python"
"$python" -B -m baselines.traditional.smartcheck.verify
if ((cfg)); then
    "$python" -m pip install -r baselines/envs/tool-slither/requirements.txt
    "$python" -B -m baselines.traditional.slither.verify
else
    "$python" -m pip install -r baselines/envs/tool-smartcheck/requirements.txt
fi
"$python" -m pip check

runtime="$PWD/baselines/.work/smartcheck/runtime"
mkdir -p "$runtime"
build="$(mktemp -d "$runtime/build.XXXXXXXX")"
trap 'rm -rf -- "$build"' EXIT
cp -R baselines/traditional/smartcheck/upstream/{src,pom.xml} "$build/"
(
    cd "$build"
    mvn -B -Dcheckstyle.skip=true -Dpmd.skip=true -Dcpd.skip=true -Dmaven.test.skip=true clean package
)
jar=smartcheck-2.0-jar-with-dependencies.jar
"$python" -B -m baselines.traditional.smartcheck.tool "$JAVA_HOME/bin/java" "$build/target/$jar"
mv "$build/target/$jar" "$runtime/$jar"
ln -sfnT "$(readlink -f "$JAVA_HOME/bin/java")" "$runtime/java"
echo "SMARTCHECK_READY $runtime/$jar"
