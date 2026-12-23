# SmartCheck CPU setup

Use Ubuntu 24.04 x86-64 or Ubuntu under WSL2. Run as a normal Linux user.
The same checkout supplies SmartCheck and the Slither code for optional CFG
coordinates. No Docker, GPU, model weights, global npm package or separate
SmartCheck clone is needed.

## 1. Get a checkout

Install the [JDK 8](https://packages.ubuntu.com/noble/openjdk-8-jdk-headless)
and [Maven 3](https://packages.ubuntu.com/noble/maven) packages from Ubuntu
Universe. The setup script uses a JDK with `javac`. A machine with only a
recent JRE cannot build this release.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates python3.12 python3.12-venv openjdk-8-jdk-headless maven
```

For an existing full checkout already on the local `baselines` branch, run
`git pull --ff-only origin baselines` from its root and go to step 2. For a
detached or sparse Slither installation, keep that installation intact and
use a separate directory. The following checkout includes the benchmark
code, dataset A, the B and B2R overlays and the compiler metadata.

```bash
git clone --branch baselines --single-branch --depth 1 --filter=blob:none --sparse \
    https://github.com/cappuccinnuo/ge-sc-llm-private.git "$HOME/smartcheck-cpu"
cd "$HOME/smartcheck-cpu"
git sparse-checkout set baselines hcg mandohgt
git rev-parse HEAD
```

Use an account that can read the private repository. Keep the checkout in
the Linux filesystem. For later updates run `git pull --ff-only origin baselines`
from this checkout. Record the revision for the experiment.

## 2. Build and check

Run all subsequent commands from the repository root. Setup uses Python 3.12
by default. Set `PYTHON` to another Python 3.12 executable if necessary.
The JDK search checks `SMARTCHECK_JAVA_HOME`, the Ubuntu AMD64 JDK 8 path,
`JAVA_HOME` and then the JDK on PATH. Use an absolute installation path.
The script sets the Java environment only for its own process and children.

```bash
bash baselines/envs/tool-smartcheck/setup.sh
source baselines/.venv-smartcheck/bin/activate
python -m baselines check --dataset all
python -m baselines.datasets.verify_a
python -m unittest discover -s baselines/tests -p 'test_smartcheck*.py' -v
python -m baselines.traditional.smartcheck.mando2022
```

The default setup installs the [pinned Slither requirements](../tool-slither/requirements.txt)
inside `baselines/.venv-smartcheck`. It leaves `baselines/.venv-slither`
untouched. For strict mode and file-only runs in all modes, the lighter
alternative is `bash baselines/envs/tool-smartcheck/setup.sh --standalone`.
It installs only [scikit-learn](requirements.txt) and dependencies in Python.
Rerun the default setup to enable MANDO node localization.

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

The native test uses two synthetic inputs, all three modes and one pinned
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
