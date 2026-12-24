# SmartCheck CPU setup

Use Ubuntu 24.04 x86-64 or Ubuntu under WSL2. Run as a normal Linux user.
The same checkout supplies SmartCheck and the Slither code for optional CFG
coordinates. No Docker, GPU, model weights, global npm package or separate
SmartCheck clone is needed.

## 1. Get a checkout

Install the base tools, JDK 8 and Maven 3 on Ubuntu with Universe enabled.
A recent JRE alone cannot build this release. Select another JDK 8 by setting
`SMARTCHECK_JAVA_HOME` to its absolute installation directory. Authenticate
Git for the private repository in WSL before cloning.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates build-essential util-linux python3 python3-venv openjdk-8-jdk-headless maven
```

```bash
(
    set -euo pipefail
    cd "$HOME"
    git clone -c http.version=HTTP/1.1 -c core.autocrlf=false \
        --branch baselines --single-branch --no-tags --depth 1 \
        --filter=blob:none --no-checkout \
        https://github.com/cappuccinnuo/ge-sc-llm-private.git smartcheck-a
    cd smartcheck-a
    git sparse-checkout set --no-cone '/baselines/traditional/smartcheck/' '/baselines/traditional/shared/'
    git checkout baselines
    bash baselines/traditional/smartcheck/run.sh prepare
    bash baselines/traditional/smartcheck/run.sh plan
)
```

After successful preparation, run both tasks and all three modes.

```bash
cd "$HOME/smartcheck-a" && bash baselines/traditional/smartcheck/run.sh run
```

Expect `SMARTCHECK_SMOKE_OK`, `SMARTCHECK_READY` and `SMARTCHECK_A_READY`.
The [portable guide](../../traditional/shared/README.md) covers B and B2R,
a new checkout and later updates. Repeat `run` to resume. Preserve an existing
JAR and its cache by avoiding unnecessary rebuilds. Maven may change the
archive digest when rebuilding the same source.

## 2. Build and check

The Git launcher calls this setup automatically. Use the commands below
for a full checkout or for a deliberate environment rebuild at its root.
The JDK selection order is `SMARTCHECK_JAVA_HOME`, Ubuntu's JDK 8 path,
`JAVA_HOME` and then the JDK on PATH. By default uv selects Python 3.12.
The [shared parser profile](../tool-cfg/README.md) is installed into
`.venv-smartcheck`. There is no dependency on a separate Slither checkout.

```bash
bash baselines/envs/tool-smartcheck/setup.sh
source baselines/.venv-smartcheck/bin/activate
python -m baselines.traditional.smartcheck.mando2022
```

For strict mode and contract-only tasks, `bash baselines/envs/tool-smartcheck/setup.sh --standalone`
omits the parser installation. Use the direct CLI for this workflow.
The full launcher prepares both localization modes and installs the parser.
Standalone setup still uses the common Python setup and constraints.

The first build requires access to Python packages and Maven Central. Setup
checks the source inventory, builds a temporary copy of the original POM and
`src/main` and verifies the assembled JAR. It skips upstream style, duplication
and test plugins. The imported tree contains production code only. Maven
generates both ANTLR parsers. The assembly includes Saxon for XPath and
uses JAXB from Java 8. The release POM names the assembly
`smartcheck-2.0-jar-with-dependencies.jar`.

Expect `UPSTREAM_OK files=46`, `SMARTCHECK_SMOKE_OK` and `SMARTCHECK_READY`.
The Java probes check a pragma warning, a valid input with zero findings and
a malformed input that must be rejected. Installation replaces the local JAR
and Java link only after all three pass. The runner uses that local Java link
by default. Override it with `SMARTCHECK_JAVA` or `--java`. Use `--jar`
only for a trusted assembly from this exact snapshot.

## 3. Verify the optional CFG path and prepare inputs

The following test commands assume a full checkout. The native test uses two synthetic inputs, all three modes and one pinned
solc release. It can fetch solc 0.4.25. Skip it for a standalone installation.
The ordinary offline test suite skips this test by default.

```bash
SMARTCHECK_SMOKE=1 python -m unittest -v baselines.tests.test_smartcheck.RunnerTests.test_native
python -m baselines.traditional.smartcheck --dataset A --mode mando --plan
python -m baselines.traditional.smartcheck --dataset A --mode mando --prepare-only --fetch
```

For standalone setup, use `--mode strict` or `--task contract` in the two
benchmark commands. See [the run guide](../../traditional/smartcheck/README.md)
for all three datasets and report interpretation. The [handoff](../../traditional/smartcheck/HANDOFF.md)
lists which checks have been executed.

## Troubleshooting

- **Java version or JAXB error.** Run `"$SMARTCHECK_JAVA_HOME/bin/javac" -version`
  if using a custom JDK. Check the Java version printed by Maven. The upstream
  [compatibility note](https://github.com/smartdec/smartcheck#using-source-code-of-smartcheck)
  warns about Java versions. Passing the probes is required even with Java 8.
- **Build failure.** Check access to Maven Central, Python packages and the
  JDK's certificate store. Maven 3 and a complete JDK are required. Keep
  generated files outside `upstream/`. Do not patch the grammar or rules to
  make the build pass.
- **Probe fails with tool_error.** Inspect `JAVA_TOOL_OPTIONS` and
  `_JAVA_OPTIONS` for startup output. The adapter treats unexpected stderr
  as a failure. To see the original diagnostics on a harmless fixture, run
  the following block with the same Java 8 selected for the build.

```bash
(
    set -eu
    temp="$(mktemp -d)"
    trap 'rm -rf -- "$temp"' EXIT
    printf '%s\n' 'pragma solidity ^0.4.21;' > "$temp/sample.sol"
    baselines/.work/smartcheck/runtime/java -jar \
        baselines/.work/smartcheck/runtime/smartcheck-2.0-jar-with-dependencies.jar \
        -p "$temp/sample.sol"
)
```

This diagnostic requires a successfully installed assembly. A failed initial
build leaves no installed JAR. Capture the setup output before retrying.

- **Missing B or B2R files.** Set `MANDO_DATA_DIR` to a new directory for
  the pinned source repositories if a different checkout already occupies
  the default location. Set `MANDOHGT_WORK` to reuse a compatible compiler
  store. Keep these variables the same during preparation and execution.
  The [shared source policy](../../datasets/README.md) also supports a
  complete local mirror. The adapter rejects modified bytes.
