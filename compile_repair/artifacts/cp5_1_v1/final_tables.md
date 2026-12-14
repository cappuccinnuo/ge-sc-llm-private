### Version selection on development data and the per-unit combination limit

The fixed policy is `oldest`. At most 21 combinations of dependency versions are compiled per unit. The primary criterion compares D3 successes under three policies on the real development set. Secondary comparisons use compilation, primary kept and library file bytes for development examples with missing packages. K is the maximum number of combinations actually compiled across successful development units under the chosen policy, covering every position they examined.

| Policy | Real development D3 | Total combinations compiled | Benchmark successes / 8 | Primary kept | Identical library files |
| --- | --- | --- | --- | --- | --- |
| closest | 1130/2316 | 1617 | 7 | 213/232 | 1/23 |
| latest | 1130/2316 | 1460 | 7 | 213/232 | 1/23 |
| oldest | 1131/2316 | 1323 | 7 | 213/232 | 2/23 |

See `real_dev.jsonl` and `policy.json` for the first successful position per unit, attempted combinations, elapsed times and distributions.

The table covers development runs with a recorded time for step 3 and 0 compiled combinations. Timing includes dependency filtering, assembly and receipt writing. K limits only actual compilations.

| Policy | Runs | Total seconds in step 3 | Longest run in seconds |
| --- | --- | --- | --- |
| closest | 1105 | 356.51 | 150.83 |
| latest | 1105 | 355.1 | 149.51 |
| oldest | 1105 | 360.78 | 153.93 |

### Damage benchmark after freezing the policy

The table uses aggregate numerators and denominators. The denominators for CFG edges and calls are unions of retained facts. See `benchmark_summary.json` and `benchmark.jsonl` for per-unit means, modification levels and individual scores.

| Split | Operator | Units | Compilation and D3 | Primary kept | Surviving kept | Primary CFG | Surviving CFG | Primary calls | Surviving calls | Repair deletions | exact |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev | closure_version_conflict | 78 | 0 | 0/23951 | 0/23951 | 0/19752 | 0/19752 | 0/10379 | 0/10379 | 0 | 0/78 (0.0%) |
| dev | io_error | 91 | 0 | 0/29392 | 0/29392 | 0/24166 | 0/24166 | 0/12911 | 0/12911 | 0 | 0/91 (0.0%) |
| dev | missing_relative_file | 90 | 0 | 0/19177 | 0/19177 | 0/15946 | 0/15946 | 0/8429 | 0/7754 | 0 | 0/90 (0.0%) |
| dev | missing_relative_file_moved | 94 | 40 | 12042/24476 | 12042/24476 | 9568/19856 | 9568/19856 | 5194/10676 | 5194/10676 | 0 | 0/94 (0.0%) |
| dev | unresolved_package_import | 8 | 7 | 213/232 | 213/232 | 161/174 | 161/174 | 123/137 | 84/92 | 0 | 0/8 (0.0%) |
| test | closure_version_conflict | 322 | 0 | 0/69743 | 0/69743 | 0/60339 | 0/60339 | 0/28567 | 0/28567 | 0 | 0/322 (0.0%) |
| test | io_error | 309 | 0 | 0/66886 | 0/66886 | 0/57532 | 0/57532 | 0/27298 | 0/27298 | 0 | 0/309 (0.0%) |
| test | missing_relative_file | 310 | 0 | 0/60885 | 0/60885 | 0/51255 | 0/51255 | 0/26503 | 0/25149 | 0 | 0/310 (0.0%) |
| test | missing_relative_file_moved | 306 | 149 | 24137/77682 | 24137/77682 | 20800/67253 | 20800/67253 | 9276/33347 | 9276/33347 | 0 | 1/306 (0.3%) |
| test | unresolved_package_import | 106 | 94 | 3929/5836 | 3929/5836 | 4451/4853 | 4451/4853 | 1832/3650 | 1394/3097 | 0 | 2/106 (1.9%) |

The following statistics cover standard JSON wrappers.

| Split | Units | Compilation and D3 | Recovered nodes | lost | added | exact |
| --- | --- | --- | --- | --- | --- | --- |
| dev | 189 | 189 | 18272 | 0 | 0 | 77/189 (40.7%) |
| test | 761 | 761 | 71202 | 0 | 0 | 323/761 (42.4%) |

| Split | Operator | Name status | Modification level |
| --- | --- | --- | --- |
| dev | closure_version_conflict | rejected 78 | none 78 |
| dev | io_error | rejected 91 | none 91 |
| dev | missing_relative_file | rejected 90 | none 90 |
| dev | missing_relative_file_moved | identical 27、rejected 54、verified 13 | none 48、rewrite 46 |
| dev | standard_json_input | identical 189 | none 189 |
| dev | unresolved_package_import | identical 2、rejected 1、verified 5 | additive 8 |
| test | closure_version_conflict | rejected 322 | none 322 |
| test | io_error | rejected 309 | none 309 |
| test | missing_relative_file | rejected 310 | none 310 |
| test | missing_relative_file_moved | identical 107、rejected 158、verified 41 | none 146、rewrite 160 |
| test | standard_json_input | identical 761 | none 761 |
| test | unresolved_package_import | identical 34、rejected 28、verified 44 | additive 95、none 11 |

| Missing-package split | Byte-identical files | Original library files | Proportion |
| --- | --- | --- | --- |
| dev | 2 | 23 | 0.087 |
| test | 66 | 398 | 0.1658 |

Steps 2–4 use project files, offline releases and verifiable import paths. Failures caused by source deletion, invalid I/O paths and pragma changes usually persist through these steps. The three control operators yielded 0 successful examples. See `negative_control_successes` in `benchmark_summary.json` for the original changes and evidence for each path.

Across the three control operators, 0 examples succeeded because the project already contained a file of the same name.

### Real corpora and locked-version reference

Of 9,138 targets identified by original primary cause, 5880 passed production D3 and 14 reached the limit on compiled combinations. The table groups results by the last accepted step and the lowest identity tier used in this run.

| Corpus | Last step | Identity | Units | D3 | Truncated |
| --- | --- | --- | --- | --- | --- |
| DAppSCAN | 1 | no_release | 2109 | 0 | 8 |
| DAppSCAN | 2 | T3 | 20 | 10 | 0 |
| DAppSCAN | 2 | no_release | 612 | 569 | 0 |
| DAppSCAN | 3 | T1 | 73 | 73 | 0 |
| DAppSCAN | 3 | T3 | 4791 | 4161 | 6 |
| DAppSCAN | 4 | T3 | 12 | 4 | 0 |
| DAppSCAN | 4 | no_release | 77 | 23 | 0 |
| SOChecker | 1 | no_release | 14 | 0 | 0 |
| SOChecker | 3 | T3 | 19 | 17 | 0 |
| Trace_on_chain | 1 | no_release | 40 | 0 | 0 |
| Trace_on_chain | 2 | no_release | 369 | 369 | 0 |
| Trace_on_chain | 4 | no_release | 1 | 1 | 0 |
| Trace_repo | 1 | no_release | 293 | 0 | 0 |
| Trace_repo | 2 | no_release | 7 | 5 | 0 |
| Trace_repo | 3 | T3 | 701 | 648 | 0 |

All 73 T1 units came from one test project. All three policies ran with versions and manifest ranges hidden. The reference denominator includes unrepaired units.

| Policy | Reference count | D3 | Same locked version | Same version or byte-identical closure files | Truncated |
| --- | --- | --- | --- | --- | --- |
| closest | 73 | 73 | 8 | 10 | 0 |
| latest | 73 | 73 | 8 | 10 | 0 |
| oldest | 73 | 73 | 70 | 73 | 0 |

The next table counts accepted steps among successful units. A repair may use several steps in sequence, so summing the rows would overcount successes.

| Corpus | Accepted step | Units ultimately passing D3 |
| --- | --- | --- |
| DAppSCAN | 2 | 652 |
| DAppSCAN | 3 | 4248 |
| DAppSCAN | 4 | 30 |
| SOChecker | 3 | 17 |
| Trace_on_chain | 2 | 369 |
| Trace_on_chain | 4 | 1 |
| Trace_repo | 2 | 7 |
| Trace_repo | 3 | 648 |

Recounting the same 31,307 inputs under CP3.1 left the measurable denominator unchanged at 31048 before and 31048 after repair. Failed units decreased from 9825 to 3945. A unit may have multiple primary causes. The file `external_summary.json` records language exclusions and unmeasured units separately.

| Remaining primary cause | Before repair | After repair |
| --- | --- | --- |
| abi_coder_required | 0 | 0 |
| closure_version_conflict | 4 | 4 |
| codegen_only | 39 | 62 |
| compiler_exception | 0 | 0 |
| declaration_error | 2 | 2 |
| docstring_error | 0 | 0 |
| duplicate_definition | 19 | 24 |
| encoding | 0 | 0 |
| fatal_error | 0 | 0 |
| file_level_member | 9 | 9 |
| internal_compiler_error | 0 | 0 |
| io_error | 28 | 28 |
| json_error | 0 | 0 |
| missing_base_contract | 2 | 2 |
| missing_relative_file | 412 | 357 |
| multiple_license_or_pragma | 8 | 8 |
| non_solidity_input | 0 | 0 |
| other | 0 | 1 |
| parser_error_other | 267 | 268 |
| pragma_missing_semicolon_candidate | 0 | 0 |
| slither_incomplete | 24 | 24 |
| slither_no_timeout | 0 | 0 |
| standard_json_input | 410 | 40 |
| syntax_error | 1 | 1 |
| type_error_other | 11 | 49 |
| unbalanced_structure | 64 | 64 |
| undeclared_identifier | 25 | 40 |
| unimplemented_feature | 0 | 0 |
| unresolved_package_import | 8454 | 2804 |
| unsupported_disjunction | 1 | 1 |
| unsupported_expression | 4 | 4 |
| unterminated_pragma | 1 | 1 |
| version_dependent | 219 | 219 |
| version_mismatch | 0 | 0 |
| warning | 0 | 0 |
