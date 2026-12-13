# cr_pre_v1 | Evidence for design revision r1 (Claude, 2026-11-11)

The reproducible evidence in this directory predates revision r1 of `PROMPTS.md`. The directory was `scripts/compile_repair/` in r1 and moved to `compile_repair/` at the repository root in r2. These are research scripts. None of the implementation prompts import them.

## Environment

This environment differs from the user's `mando` environment. CP0 must recheck the findings there.

- The read-only corpus comprised copies of all 846 files in the seven categories under `experiments/ge-sc-data/source_code/<category>/source_files/*.sol`.
- The 34 `solc-static-linux` versions came from the `ethereum/solidity` GitHub releases, spanning 0.4.11–0.4.26 and 0.5.0–0.5.17. See `solc_github_static_SHA256SUMS` for SHA-256 digests. Static binaries for 0.4.10 and earlier were unavailable on the release pages (0.4.10 returned HTTP 404), precluding runs with 0.4.0–0.4.10. The user's 6c run used binaries from binaries.soliditylang.org installed via solc-select.
- The versions of slither-analyzer (0.8.0) and crytic-compile (0.2.4) matched the 6c record. Python was 3.8.20 here and 3.7.12 in the user's environment. An additional dependency, `setuptools<70`, supplied `pkg_resources`.
- `compile_repro.py` invoked `solc <file>` directly and classified outcomes by exit code. Only `slither_probe.py` and `cross_version.py` used Slither, which calls crytic-compile internally.

## Files

| Files | Contents |
|---|---|
| `corpus_stats.py` / `corpus_stats.json` | File counts in each category's `source_files`, `cleaned_buggy_curated` and related directories, pragma forms, minor release series of the first version, filename types, label-like comments and import counts |
| `compile_repro.py` / `compile_repro.json` | A compiles each file once under the `auto_version_solc.py` rule (first x.y.z in the pragma, or 0.4.25 if absent). If A does not succeed, B tries every available release in the intersection of the pragma constraints. |
| `slither_probe.py` / `slither_probe.json` | For each of the 39 files without a successful A result, run Slither once at each of the lowest and highest versions that compile under B. |
| `cross_version.py` / `cross_version.json` | Compare nodes across the two runs using key4 (contract, function `full_name`, node type, start offset), key5 (key4 plus SlithIR) and source length. |
| `probes/*.sol`, `probes/RESULTS.txt` | Three probes of solc behavior (0.4.25 and 0.5.11) |

## Findings from the JSON files and logs

1. None of the 846 files contained an `import`. First version numbers occurred only in the 0.4.x and 0.5.x series. There were 22 files without a pragma and 15 with two distinct pragmas.
2. Under A, 807 passed, 10 failed and 29 selected versions ≤ 0.4.10 that were unavailable here (0.4.0 × 21, 0.4.2 × 4, 0.4.9 × 2, 0.4.10 × 1, 0.4.6 × 1). Failures arose when the pragma lower bound predated the syntax in use (`view` or `pure` under `^0.4.11`, or a parse error at `(` under `^0.4.13`–`^0.4.20`), or when the rule selected the first of two pragmas. In 2 files, the selected version lay outside the intersection of their constraints.
3. Under B, 39/39 files compiled with a release satisfying all constraints and in the same minor series as the version selected by the rule. By exit code, 846/846 compiled with no source edits.
4. For reentrancy and access control together, 17 files lacked a successful A result (6 failures and 11 unavailable versions). The total matches the 17 in 6c (11 solc failures and 6 incomparable mappings). File-level correspondence remains unverified because the full 6c report was available only on the user's machine.
5. All 78 Slither 0.8.0 runs on the 39 files succeeded. Under solc 0.4.11, node fields `filename_absolute` and `filename_used` were None. They were populated from 0.4.12 onward. This pattern is consistent with the missing CFG filenames in the 6 incomparable 6c files (0.4.0, 0.4.2 and 0.4.9).
6. Across the two compiler versions per file, key4 matched for 39/39, key5 (including SlithIR) for 39/39 and source length for 36/39. Only length differed in the other 3 files.
7. The rule selected a version ≤ 0.4.11 that compiled successfully for 4 files. Slither silently loses filenames in these cases.
8. With the pragma line replaced by the same number of spaces, both 0.4.25 and 0.5.11 compiled the probe with warnings only. File size in bytes was unchanged. When a base class followed a derived class, both 0.4.25 and 0.5.11 reported “Definition of base has to precede definition of derived contract”. With the base class first, both 0.4.25 and 0.5.11 accepted an internal function declaration without a body. The original file declaring `^0.4.24` triggered a version error under 0.5.11 but compiled under 0.5.11 after the space substitution. This substitution can therefore bypass the author's declared range.

## Reproduction

```bash
python3 -I corpus_stats.py <repo>/experiments/ge-sc-data/source_code
python3 -I compile_repro.py <source_code_dir> <solc_dir> compile_repro.json
python -I slither_probe.py compile_repro.json <source_code_dir> <solc_dir> slither_probe.json      # Slither 0.8.0 environment
python -I cross_version.py slither_probe.json <source_code_dir> <solc_dir> cross_version.json
```

Use the filename pattern `solc-<version>` inside `<solc_dir>`.
