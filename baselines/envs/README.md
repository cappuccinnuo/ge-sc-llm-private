# Environment profiles

| Profile | Intended use |
| --- | --- |
| [build-legacy](build-legacy/README.md) | Existing legacy graph preparation |
| [train](train/README.md) | Compatible trainable methods |
| [mvd-hg](mvd-hg/README.md) | MVD-HG training and independent V0 geometry |
| [mrn-gcn](mrn-gcn/README.md) | MRN-GCN nested graph preparation and contract classification |
| [mv-scvd](mv-scvd/README.md) | MV-SCVD graph preparation and three-view contract classification |
| [ss-glan](ss-glan/README.md) | SS-GLAN graph preparation, CodeBERT and the two classifiers |
| [tool-cfg](tool-cfg/README.md) | Checked-in parser and host constraints, installed separately per tool |
| [tool-slither](tool-slither/README.md) | Standalone Slither comparison |
| [tool-smartcheck](tool-smartcheck/README.md) | SmartCheck runtime |
| [tool-mythril](tool-mythril/README.md) | Mythril 0.24.8 native worker and separate scoring environment |
| [tool-securify](tool-securify/README.md) | Securify 1.0 runtime and isolated scoring environment |
| [llm](llm/README.md) | Reserved for future inference comparisons |

The Slither profile has a tested, isolated [installation](tool-slither/README.md).
The [SmartCheck setup](tool-smartcheck/README.md) builds the pinned Java
release in a separate directory. Check its native probes before using it.
The [Mythril setup](tool-mythril/README.md) checks the release, verifies Slither
for node coordinates and runs two fixed synthetic probes.
See the [Securify setup](tool-securify/README.md) for Java and native build
requirements. Its [historical replay](../traditional/securify/mando2022/README.md)
uses only the Python standard library.
Other profiles remain provisional.

## Deployment plan

- Use Micromamba to provide isolated Python interpreters and uv to install pinned
  dependencies with hashes. Track native tools and model revisions separately.
- Identify installations by profile and lock digest under `$BASELINES_HOME/envs/`.
  Invoke the selected executable by path. Exchange data across runtimes through
  versioned files. Keep package caches and environments outside Git.
- Start with the profiles required for the selected method. Split a shared
  profile when its dependencies conflict. Use the native path on AutoDL.
  A local Docker wrapper can use the same locks where Docker is available.
- Check the actual GPU, driver, framework and operator support on each machine.
  For training, exercise the required operators in both directions. Record the
  outcome on the RTX 5080, RTX 4090, A100, A800 or RTX PRO 6000 as available.
  Machine choice belongs to the run record. Keep the method ID independent of hardware.
