# Securify 1.0 source provenance

The benchmark name `Securify 1.0` denotes the original Java/Soufflé analyzer.
This checkout pins the [eth-sri/securify commit of 23 January 2020](https://github.com/eth-sri/securify/tree/51ba1240e60332b4a1e6ad02090da6fe57676354)
at `51ba1240e60332b4a1e6ad02090da6fe57676354`. The revision is the identifier
for new runs. We make no claim that a tag named `1.0` exists or that the
2019 SmartBugs image used this commit. The upstream repository is deprecated.

## Included bytes

[UPSTREAM.tsv](UPSTREAM.tsv) contains a Git blob ID and relative path per
file, separated by a tab. The 168 files under [upstream/](upstream/) include
the following trees and seven original top-level files.

| Component | Upstream identity |
| --- | --- |
| `src/main` | `fa8b6582ddcf0a3ba16f5a7afff70eb74e07d0a0` |
| `smt_files` | `08192245ec9ba6c72014239765c3ceea3ec3566b` |
| Legal and project context | [LICENSE](upstream/LICENSE), [AUTHORS](upstream/AUTHORS), [README](upstream/README.md) |
| Original build references | [Dockerfile](upstream/Dockerfile), [build.gradle](upstream/build.gradle), [settings.gradle](upstream/settings.gradle), [build_souffle.sh](upstream/build_souffle.sh) |

The original [Apache 2.0 license](upstream/LICENSE) and source notices are
retained. The benchmark adapter lives outside `upstream/`. Tests, Solidity
examples, images, Gradle wrappers and optional Truffle utilities are outside
the selected snapshot. All Java analysis code and both Datalog programs are
unchanged. Run the following command from a prepared checkout to check file
membership and bytes against the pinned manifest.

```bash
python3 -B -m baselines.traditional.securify.verify
```

To compare with a separate upstream checkout, set `SRC` to its root. This
check reads the original commit objects even if the working tree has changed.

```bash
rev=51ba1240e60332b4a1e6ad02090da6fe57676354
git -C "$SRC" ls-tree -r "$rev" \
    AUTHORS LICENSE README.md Dockerfile build.gradle settings.gradle \
    build_souffle.sh src/main smt_files |
    awk '{print $3 "\t" $4}' |
    diff -u baselines/traditional/securify/UPSTREAM.tsv -
```

## Build differences

The original Dockerfile used Ubuntu 18.10, JDK 8, Gradle and Soufflé 1.5.1.
The [local builder](../../envs/tool-securify/build.py) uses OpenJDK 17 or 21
with Eclipse ECJ 3.38.0 targeting Java 8. It bundles the runtime classes of
JCommander 1.48, Guava 27.0.1-jre, failureaccess 1.0.1, Gson 2.8.0 and
Commons CSV 1.4. ECJ is used only at build time.

The two `.dl` files are translated by the same Soufflé 1.5.1 release specified
in the upstream Dockerfile. Its legacy loader dependencies and mcpp run from
a private extraction directory. The generated C++ uses the host `g++`,
C++11, OpenMP, provenance support and `-O2`. It uses plain file I/O and omits
the optional database, compressed stream and terminal backends. Diagnostic
paths are normalized to keep random build paths out of the executables. Both
native programs are stored at the root of the JAR, as expected by
[AbstractDataflow](upstream/src/main/java/ch/securify/analysis/AbstractDataflow.java).

[artifacts.lock](../../envs/tool-securify/artifacts.lock) pins every downloaded
build input by URL and SHA-256. The JAR manifest records the source commit.
The adjacent local receipt detects changes to the JAR, lock or build recipe.
Rebuilds across operating systems or toolchains can have different digests.
The process does not reproduce the bytes of an unknown historical container.
