# cp5_review_v1. Evidence from the CP5 checkpoint review (Claude, 2026-11-23)

The review covered `compile-repair@3c7ae7ee5`, Codex’s CP5 checkpoint. Its scope included `toolchain/project.py`, the new `rules/dependencies.py`, `pipeline.py`, `cli.py`, `evaluation/benchmark.py`, `evaluation/report.py`, `tests/test_cp5.py`, the artifacts in `cp5_v1/`, CP5_REPORT, four supporting records and CHANGE_LOG §55. This directory contains independent review evidence. It contains neither production code nor original text from external corpora.

## Status

CP5 remains incomplete. Codex explicitly identified the report as a checkpoint. Of 172 approved releases, 149 had been downloaded. The connection for the 23rd release closed before an HTTP status was received. The wrapper’s optimizer settings await a user decision. Full indexing, evaluation of version selection rules, scoring of 2,264 benchmark samples and the rerun of 9,138 external units have yet to take place.

## Files

| File | Contents |
|---|---|
| `combination_bound.json` | For each unit, the product of the release counts for packages that are both missing and listed for download. Computed from `cp5_v1/d23_download_request.json` and `measurement_units.jsonl.gz`, this gives the upper bound on combinations in Step 3 before lexical filtering. |

## Verified findings

1. Section 0. All 16,136 ground-truth graphs received both exact and identical status in self-comparisons (`self_summary.json`). The historical CP4.5 scoring recorded 0 rejected cases (`historical_status.json`). Both limitations carried over from CP4.5 were checked.
2. The counts reconcile as follows. The 8,469 units with missing packages comprise 73 in T1 + 0 in T2 + 8,396 with at least one T3. The five principal causes account for 9,308 occurrences. A unit may have multiple causes, yielding 9,138 distinct units. Another 6 appeared only among candidate causes, bringing the total to 9,144.
3. The user approved D22 and D23. Each download was checked against the npm SHA512 and local SHA256 digests. Original packages reside outside the repository. Execution stopped on failure, preserved the logs and left no partial files. This handling was appropriate.
4. Code review
   - Step 3. Transitive imports within a release must resolve inside that release and cannot escape its directory. Imported symbols must have declarations, and the intersection of pragma constraints must be nonempty. Releases are written to the reserved directory `.compile_repair/deps/<package>@<version>/` and integrated through remapping. If a previously resolved project import would resolve to different bytes, the change is rejected (`existing_import_would_change`). SHA digests of original files are checked before and after repair.
   - Step 4. Only the bytes of the import literal are replaced, after verifying the original bytes. A candidate must declare the required symbols and have compatible pragma constraints. Rewriting requires a unique best candidate.
   - The pipeline’s “closest” rule compares the minor-version distance between the compiler actually selected and the preferred compiler. The “latest” and “oldest” rules use version ordering. Comparative tests cover all three rules.
5. MANDO regression. All 843 successfully built graphs were byte-for-byte identical to v5. Steps 2–4 were triggered 0 times (`final_mando/summary.json`).
6. Tests. `tests/test_cp5.py` depends on the compiler directory and authorization file on the user’s machine. This known portability limitation prevented test collection in the review environment. The review therefore relies on Codex’s recorded results for 1,126 / 651 / 2,653 tests.

## Issues

1. **The benchmark lacks evaluable samples for Step 4.** The CP4 missing_relative_file operator deletes the imported file (`delete_file` in `benchmark.py`), while the io_error operator changes the import to `file:cp4_nonexistent_dependency.sol`. Step 4 searches the project for candidates by filename alone. Repairing either type of sample therefore requires another copy with the same name already present in the project. Both development probes, cp3_00318 and cp3_00138, ended with `unresolved_imports`, consistent with this limitation. The D6 plan specifies “deleting or moving a relative dependency,” but the move variant was never constructed. Among the 412 real-corpus units with missing relative files, the number with a same-name candidate in the project remains unmeasured.
2. **Step 3 has no upper limit on the number of candidates.** `dependency_choices` recursively combines all compatible releases of each package. Each combination requires compilation. The latest-version rule stops at the first success, but if other errors prevent the unit from compiling, every combination is tried. Based on the download manifest, 783 units have combination bounds of at least 100 and 184 have bounds of at least 1,000. The maximum is 13,824 (`combination_bound.json`). Lexical filtering will reduce the actual counts, but the magnitude of the reduction remains unmeasured. The full rerun of 9,138 units could therefore take an impractically long time.
3. **The evidence for selecting a version rule is insufficient.** The development split of the missing-package benchmark contains only 8 samples, too few to choose among three rules. In addition, at most 12 representative releases were downloaded per package. This sampling inherently limits the proportion of selected releases that can match the original package byte for byte. Interpret this proportion separately from the compilation success rate.
4. **The denominator for kept is 0 in standard JSON samples.** The wrapper operator treats the entire source file as the affected span, so the kept ratio is always 1. The exact criterion depends on both lost and added being 0. Report the number of recovered nodes, lost and added for this operator in place of the kept ratio.

## Assessment of Codex’s two requests

- **Optimizer settings.** I agree with Codex’s proposal to permit only validated `--optimize` and `--optimize-runs` options in `toolchain/solc.py::validate_settings`. The runs value must be an unsigned 32-bit integer in decimal notation. Record other fields without applying them. The graph derives from the AST and is unaffected by the optimizer. However, 104 wrappers use viaIR, which is more prone to Stack too deep compilation failures when the optimizer is disabled. The wrapper already contains the author’s deployment settings. Use only the settings supplied by the wrapper and do not introduce a general retry mechanism. User confirmation is required (D24).
- **Resuming downloads.** I agree. Download only the remaining 23 exact URLs in the D23 manifest. Open a fresh connection for each release, retain the original individual and cumulative limits and stop on any further failure. This remains within the scope of D23 authorization.

## Follow-up

For CP5.1 (PROMPTS §4.6h), complete indexing after confirmation of D24 and download resumption. Cap candidate compilations in Step 3 and measure the effect on the development split first. Select the version rule using both the development benchmark and real units in the development split. Add a move operator for missing relative files and measure the availability of same-name candidates in the real corpus. Then complete all evaluations in CP5 Section 6.
