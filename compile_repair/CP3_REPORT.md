# CP3 preliminary checks and request to acquire materials (incomplete)

2026-11-17 (EST), edited by Codex under PROMPTS r2.13 §4.1 and §4.5. Starting branch compile-repair, HEAD=0d39c3546dbb8d456ef7c2fd5534143dcef92c94. The command git pull --ff-only origin compile-repair returned Already up to date. Current status is pending_user_authorization. Work stopped at the materials acquisition authorization gate in §4.5, sections 0 and 1. This report establishes neither implementation nor acceptance of CP3.

## Implementation

This round covered only a check of material availability and a specific acquisition request. Production code and tests were unchanged. The new batch is artifacts/cp3_preflight_v1. Its principal files are authorization_request.json, remote_metadata.json, local_availability.json, baseline.json, runtime.json, development_issues.json, run_checks.py, runner_provenance.json, verify_preflight.py, README.md and the test and audit receipts. This file is the new report. The only existing documents edited were docs/CHANGE_LOG.md, docs/HANDOVER.md and PROGRESS.md. See delivery_inventory.json for all delivery paths and SHA256 digests.

Existing CP0–CP2.4 artifacts, CP2_REPORT, PROMPTS, DECISIONS, production files, test files, scripts, the original authors’ code, original corpora and root-level records are protected. We copied run_checks.py from cp2_4_v1/run_checks.py, changing only the batch heading and temporary directory prefix. See runner_provenance.json for the original file’s SHA256. No frozen production functions were copied or modified. The number of non-test production files remains 14, with the layered implementation unchanged.

We read the shared context first, followed by the latest plan, current handover, decisions, changes and CP2.4 review. The full text of the earlier r2.12, the complete diff against the current r2.13 and the entire current CP3 section together covered the updates. The target remains any contract encountered in future detection. Frequencies in MANDO or the external corpora were excluded from the criteria for admitting categories to the taxonomy.

## Empirical acceptance checks

| CP3 item | Expected outcome | Actual outcome this round | Status |
|---|---|---|---|
| §0 official sources | Read Error types, the four breaking-change documents and the import and layout documentation item by item | Unavailable at the agreed local locations. Listed 10 documents with pinned tags, commits and paths | Awaiting user authorization. Document bodies have yet to be downloaded |
| §0 taxonomy, classifier and per-category tests | Coverage in taxonomy.json, toolchain/solc.py and fixtures | Taxonomy creation, implementation and testing pending | Awaiting acceptance |
| §1 corpus acquisition | Three pinned commits, per-file SHA256 digests and verification of historical statistics | Precise acquisition request saved. Only metadata counts are available | Awaiting user authorization |
| §2 three-file, four-version prerequisite probe and compilation units | Consistent combined-json and production Slither arguments, with complete D3 checks | Probe pending. project.py has yet to be created | Awaiting acceptance |
| §3 statistics for failures, package imports and missing relative files | Run only steps 1 and 6, then aggregate by taxonomy | Pending | Awaiting acceptance |
| §4 prerequisites for duplicate definitions, licenses, pragmas and codegen | Empirical tests using installed compilers and manually constructed fixtures | Pending | Awaiting acceptance |
| §5 rule/agent decisions and CP4 operators | Based on documentation and mechanical verification | Preparation pending | Awaiting acceptance |

The request covers three corpora totaling 235,835,756 bytes (approximately 224.91 MiB) and 10 official documents totaling 188,817 bytes. These figures represent uncompressed blob sizes from remote Git trees. Actual network traffic has yet to be measured. Corpora will be stored outside the repository at /home/zhao/SmartContract/corpora/<name>@<full-commit>, and documents under the same root at solidity-docs@<pinned-tag>/docs. See authorization_request.json for complete sources, pinned commits, individual file paths and document blob SHA1 digests.

Metadata confirmed 608 project directories and 21,457 .sol files in the DAppSCAN contracts subtree. Trace contained 5,000 on-chain items, 83 repo-level projects with 3,092 .sol files and 15 CVEs. These structural counts agree with cr_pre_v2. SOChecker contains four JSON files under evaluation/RQ1. The historical counts of 897 input entries and 656 entries classified as Solidity await verification. Corpus contents remain unread. Per-file SHA256 digests, import statistics and pragma distributions remain unverified.

## Testing and development record

The shared context requires existing tests to run even at an interim stop. Each of the three test runs executed once with rc=0. There were no retries after failures. Evidence appears in test_acceptance.json, pytest_*.json and pytest_*.log.gz.

| Environment and target | Observed result | Driver timing |
|---|---|---:|
| production, compile_repair/tests | 622 passed, 6 skipped | 71.10 seconds |
| mando, compile_repair/tests | 181 passed, 447 skipped | 20.86 seconds |
| mando, scripts/DFG/dfg_v2/tests | 2653 passed, 9 existing warnings | 154.89 seconds |

The skips reflect existing environment constraints. In production, 6 checks require Python 3.7 or regression_6c. In mando, 446 checks require production and 1 requires standard-library metadata. The new CP3 functionality still requires separate acceptance testing. These tests triggered neither a full production replay nor a 6c replay.

See development_issues.json for issues and resolutions. After truncation of the directory response for the full DAppSCAN repository, we queried the pinned contracts subtree and confirmed its completeness. When the old official repository URL returned a relocation notice, we confirmed via repository id=40892817 that argotorg/solidity was the same repository. One excessively long debug output affected only the display. Subsequent checks used aggregate fields and the correct symbolic link mode test. The formal request used no truncated or incorrectly aggregated results. There were no code defect fixes or changes of approach.

## Archiving and reproduction

The only new batch is cp3_preflight_v1. Historical batches cannot be overwritten. baseline.json records the initial SHA256 digests of tracked files, 354 _code_refs, 14 production files, 96 local compiler files, metadata for both environments and the identity of the historical seal index. No new CP3 compilation probe ran in this round, so no version selection or D3 conclusion exists for a new CP3 probe.

runtime.json records direct verification of production with Python 3.10.21 / Slither 0.11.6 / crytic-compile 0.4.2 and mando with Python 3.7.12 / Slither 0.8.0 / crytic-compile 0.2.4. Both environments used the existing solc-select 1.0.4, tree-sitter 0.20.4, pytest 7.4.4 and pycryptodome 3.20.0. No installations or upgrades occurred.

The commands below show the structure of the executed commands. Complete reusable argv values, including each run’s distinct basetemp, appear in pytest_*.json.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
/home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests
/home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests
/home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider scripts/DFG/dfg_v2/tests
~~~

Reruns must use a new batch and a fresh basetemp under /tmp to preserve this round’s receipts. evidence_seal.json seals the new batch files. The seal’s own SHA256 is recorded in delivery_inventory.json. Document checks and the frozen-file audit will run before commit, with results added separately.

## Stopping point and scope of subsequent work

Work stopped at the explicit download authorization gate in PROMPTS §4.5, sections 0 and 1. No authorization.json currently exists. The value status=pending_user_authorization in authorization_request.json conveys no approval. Earlier authorization for solc and environment downloads did not extend to documentation or corpora. Settled and pending decisions in DECISIONS remain unchanged. This round leaves that file intact.

We request user approval for the 10 listed official documents and specified directories at the three pinned corpus commits, with a cost ceiling of USD 0. Corpus use is limited to local research and read-only compilation classification. Root directory metadata for the three repositories listed no LICENSE. Under the plan, the user must confirm the scope of use. After approval, first record the user’s exact words, date, scope and request SHA256. Then acquire the materials, verify each file, check historical content statistics and continue CP3 in the original sequence. Stop and report any identity or count discrepancy or need for additional materials.

No replacement plan has been proposed. The known issues involving || pragmas and the absence of an in-process Slither timeout remain within the scope of later statistics and recommendations. The user has set no time limit for batch execution. Where necessary, provide the basis for a runtime estimate first. Do not independently subsample or fabricate authorization. No installations, document body or corpus downloads, LLM API calls, HGT training, GPU lock operations, global solc switches or pushes occurred. CP3 remains incomplete and CP4 prerequisites remain unmet.


Preflight final review addendum (Codex). All five documents passed doc_check v1, and the frozen-file audit passed. All 28,750 protected tracked files and 25,828 previously sealed files were unchanged, as were 354 DFG references, 96 compiler files, metadata for both environments and 14 production files. The original prefixes of three historical documents were preserved. The post-addendum doc_check v2 receipt records the final document SHA256 digests. Local commit requires this check to pass. Only the preflight checkpoint passed. CP3 implementation and acceptance remain incomplete.


## CP3 continued, authorized acquisition, initial taxonomy and halt during structural verification (incomplete)

2026-11-17 (EST), edited by Codex. This section was appended after the preflight checkpoint, preserving the preceding historical record. Starting point compile-repair@88b499e714883066b3bc1379f42a5a89ce8ba1d6. This continues the same CP3 task after download permission was received. The preliminary pull was already complete. The user's original response, translated as “Approve all materials for local research use only (recommended)”, was recorded in artifacts/cp3_v1/authorization.json (SHA256 f42f045ba9c235674cc3fea3a4b42a7d28945daaf56b1b43ba9ae8aef869a87a) before acquisition began. Current status is stopped_on_structure_mismatch. This section does not establish completion of CP3.

### Implementation and scope

Added authorization, an acquisition driver, per-file hash inventories, a draft taxonomy, structural checks, a three-file prerequisite probe, a review request at the stopping point and verification receipts under artifacts/cp3_v1. Added tests/fixtures/cp3_project/Main.sol, sub/Base.sol and vendor/Numbers.sol. No project.py was created. The toolchain/solc.py file, pipeline and Slither remained unchanged, leaving 14 production files. DECISIONS records download authorization. HANDOVER updates §0–5 and appends the historical record. CHANGE_LOG §30 and PROGRESS document this round. See delivery_inventory.json for the complete file list and SHA256 digests.

All 10 official documents were verified against the commits resolved from pinned tags, paths, Git blob SHA1 digests and sizes, totaling 188,817 bytes. The three corpora comprised 29,611 files totaling 235,835,756 bytes. All passed per-file SHA256 and Git blob verification and were stored outside the repository. Byte counts measure source file sizes and exclude network transfer overhead. DAppSCAN comprised 21,495 files/109,776,516 bytes, SOChecker 4/3,762,624 and Trace 8,112/122,296,616. See authorization.json and acquisition/*/receipt.json for sources and full commit identifiers. No external source code was redistributed.

The taxonomy was established before corpus content statistics were computed. taxonomy_initial_receipt.json records the taxonomy.json SHA256 as 7096c70be45debbbd671919674ee2afd63dc59e3bf08c969ed977353299832bb. Its 29 categories cover the 13 documented diagnostic types and the initial PROMPTS set. It records 125 breaking-change entries (0.5:59, 0.6:23, 0.7:22, 0.8:21). Each entry includes source lines, type/template, cause, candidate repairs, D3/D7 checks and potential CP4 operators that could be constructed. The rules remain unimplemented. Templates awaiting empirical tests have empty verified_versions fields, and errorCode values are never invented.

### Initial taxonomy (based on documentation, with empirical testing by category still incomplete)

The table presents the category level of taxonomy.json. Documentation line references and mappings for all 125 version changes appear under breaking_changes and breaking_change_coverage in the same file. The official reference error_types denotes Error types in v0.7.6 using-the-compiler. The reference imports denotes v0.8.38 path-resolution, layout denotes v0.8.38 layout-of-source-files, old_imports denotes v0.4.12 layout-of-source-files, and cp3 denotes PROMPTS §4.5 and settled decisions. All candidates must pass D3 and satisfy the D7 original-byte prerequisite, per-file grading, error-line restrictions and node provenance labeling requirements. Successful compilation alone cannot establish semantic equivalence.

| Category | Type and message template | Cause | Candidate repair and grade | Source |
|---|---|---|---|---|
| unresolved_package_import | IOError, ParserError; Source <path> not found | Package is absent or no supplied mapping resolves its source-unit name. | deterministic: authorized offline package and version match; otherwise agent after dependency evidence; additive | error_types, cp3, imports, old_imports |
| missing_relative_file | IOError, ParserError; Source <path> not found | Relative import target is absent from the approved project. | deterministic only with an unambiguous identity-checked existing dependency; otherwise agent; additive | error_types, cp3, imports, old_imports |
| undeclared_identifier | DeclarationError; Undeclared identifier / Identifier not found | A referenced declaration or scope is missing. | deterministic declaration-only stub when its complete type is constrained; otherwise agent; additive | error_types, cp3 |
| missing_base_contract | DeclarationError; Identifier not found or not unique / Definition of base has to precede | A base declaration is absent, ambiguous, or ordered incorrectly. | deterministic proven declaration recovery; otherwise agent; additive | error_types, cp3 |
| duplicate_definition | DeclarationError; Identifier already declared / defined twice / same name and parameter types | Flattening or project assembly introduced competing declarations. | deterministic only for byte/token-identical declarations with preserved binding; otherwise agent; rewrite | error_types, cp3 |
| multiple_license_or_pragma | ParserError, SyntaxError; Multiple SPDX license identifiers / ABI coder has already been selected / experimental features | Repeated flattened directives may conflict; repeated Solidity constraints alone are not inherently invalid. | deterministic redundant identical directive removal only; conflicting licenses require human scope decision and conflicting versions require evidence; rewrite | error_types, cp3, layout |
| encoding | ParserError; Invalid character / Invalid escape / Invalid UTF-8 / unicode | Bytes or escapes are not legal at their lexical position; arbitrary comment bytes need not fail. | deterministic BOM or proven escape representation correction; otherwise agent; rewrite | error_types, cp3 |
| unbalanced_structure | ParserError; Expected token Semicolon got 'RBrace' / Expected ';' but got '}' / end of source | A required delimiter, statement terminator, or source tail is missing. | deterministic unique missing delimiter with no invented executable body; otherwise agent; additive | error_types, cp3 |
| parser_error_other | ParserError; Expected <token> but got <token> / Expected token | Grammar does not accept the token sequence. | deterministic documented local syntax migration where equivalent; otherwise agent; rewrite | error_types, cp3 |
| type_error_other | TypeError; not implicitly convertible / Invalid type / Wrong argument count / Member <name> not found | Declarations and expressions have incompatible types or arity. | deterministic mechanically equivalent type spelling or cast only; otherwise agent; rewrite | error_types, cp3 |
| codegen_only | CompilerError, UnimplementedFeatureError; Stack too deep / stack too deep / Unimplemented feature | Parsing/type checking succeeded but requested code generation cannot finish. | deterministic compiler settings only after matched solc and Slither D3 validation; otherwise tool limitation; none | error_types, cp3 |
| closure_version_conflict | SyntaxError; F: empty pragma interval | File constraints or their transitive intersection have no common compiler. | deterministic compatible original dependency retrieval only; otherwise agent with version evidence; additive | error_types, cp3, layout |
| slither_incomplete | ; solc rc0; Slither exception or D3(a/b) incomplete | Analysis cannot represent the compiler-accepted unit. | deterministic only for separately proven equivalent tuple-call case; otherwise tool limitation, no agent rewrite of legal source; rewrite_or_none | error_types, cp3 |
| other | ; unmatched compiler diagnostic | Observed diagnostic has no verified template yet. | unclassified: enumerate every normalized template, establish cause before routing; undetermined | error_types, cp3 |
| json_error | JSONError; Invalid JSON input / Unknown key / Invalid component | Malformed standard-JSON input; diagnostic probes only, not main compilation path. | deterministic repair of caller input, not Solidity source; none | error_types, cp3 |
| io_error | IOError; File not found / Permission denied / File outside of allowed directories | The compiler cannot read a requested source. | deterministic path/permission configuration within approved scope; no dependency download; none | error_types, cp3, imports, old_imports |
| docstring_error | DocstringParsingError; Documentation tag / Documented parameter / @return | NatSpec tags refer to absent or inconsistent declarations. | deterministic exact tag-name correction if binding is unique; otherwise agent; rewrite | error_types, cp3 |
| syntax_error | SyntaxError; outside of a for / not inside a loop / No visibility specified | Parsed construct violates a syntactic context restriction. | deterministic documented context correction only if behavior is preserved; otherwise agent; rewrite | error_types, cp3 |
| unimplemented_feature | UnimplementedFeatureError; Unimplemented feature / not yet supported / not implemented | Compiler feature is not implemented for this version or code-generation mode. | deterministic existing candidate/settings selection; otherwise tool limitation; none | error_types, cp3 |
| internal_compiler_error | InternalCompilerError; Internal compiler error / InternalCompilerError | Compiler implementation failed internally; source location may be absent. | tool limitation: retain compiler/version/diagnostic and try only existing permitted candidates; none | error_types, cp3 |
| compiler_exception | Exception; Exception / std::exception::what | Compiler exception with no stable more-specific diagnosis. | tool limitation; never infer a source repair from exception text alone; none | error_types, cp3 |
| fatal_error | FatalError; Fatal error / FatalError | Unhandled fatal compiler condition. | tool limitation; preserve crash evidence, no arbitrary source rewrite; none | error_types, cp3 |
| warning | Warning; Warning: <message> | Non-fatal diagnostic; not a failed compilation. | no repair required; none | error_types, cp3 |
| unsupported_disjunction | ; F: unsupported pragma expression; expression contains  /  /  | Frozen interval semantics do not represent a union. | later deterministic union of intervals with ordered attempts; CP3 classification only; none | error_types, cp3, layout |
| unsupported_expression | ; F: unsupported pragma expression | Malformed or unsupported version expression without a proven missing terminator. | agent when source malformed; tool limitation when legal expression unsupported; rewrite_or_none | error_types, cp3, layout |
| unterminated_pragma | ; F: unterminated pragma directive | A top-level Solidity pragma has no terminator before braces or EOF. | deterministic insertion only if unique; otherwise agent; additive | error_types, cp3, layout |
| pragma_missing_semicolon_candidate | ; F: unsupported pragma expression; expression includes directive keyword | The expression consumes a following import/pragma/contract/interface/library/abstract token. | deterministic unique semicolon insertion only after compiler validation; keep original expression evidence; additive | error_types, cp3, layout |
| slither_no_timeout | ; no completed API call | In-process Slither has no enforced timeout; absence of timeout records is not evidence of no hangs. | later subprocess isolation and explicit deadline; no implementation in CP3; none | error_types, cp3 |
| declaration_error | DeclarationError; Identifier <name> invalid or unavailable | A declaration violates a documented naming or binding rule. | deterministic declaration-only stub when its complete type is constrained; otherwise agent; additive | error_types, cp3 |

### Empirical acceptance checks and stopping point

| Item | Observation | Assessment |
|---|---|---|
| Official document identity and byte verification | 10/10 | Passed |
| Designated corpus file identity and byte verification | 29,611/29,611 | Passed |
| Three-file prerequisite across four versions | For 0.4.12, 0.4.24, 0.5.17 and 0.8.38, all checks passed for solc rc0, Slither construction, D3(a/b) and mapping coverage of all three files | 4/4, passed |
| Historical DAppSCAN structure | Exact item-level agreement for the summary, first version text series, top 25 imports and details of 608 projects | Passed |
| Historical Trace structure | On-chain 5,000, repo-level 83 projects/3,092 .sol files, CVEs 15 | Passed |
| Consistency of input entries across four SOChecker files | Three files contained 897 entries in identical order. The 846 entries in ours+GPT.json formed a strict subset, with 51 entries missing | Mismatch, execution stopped |
| Production implementation of classifier and project closure, corpus steps 1/6, category statistics and §4 prerequisite probes | Pending | Awaiting acceptance |

SOChecker contained no extra or duplicate input entries. Among 897 entries, the historical contract/function substring count was 656. Among 846 entries, it was 621. This check reproduced only the text-based criterion from cr_pre_v2. It introduced no new Solidity classification rule. The legacy whole-file parse was also excluded from CP3 version interval statistics. For the 51 discrepancies, only input SHA256 digests were retained. See structure_acceptance.json and structure_review_request.json.

The three-file probe used the fixture directory as cwd, Main.sol as the relative entry point, @vendor/=vendor/ as the remapping and --allow-paths . for the permitted path, retaining the existing combined-json output fields. CryticCompile received solc_working_dir, solc_remaps and solc_args together, with consistent arguments. Slither ran in production. The records include executable SHA256 digests, complete commands, rc, errors, elapsed time and cost. Source hashes remained unchanged, and the global compiler selection was preserved. The probe verifies only the prerequisite. General project closure implementation still requires acceptance testing.

### Issue resolution, candidate recommendations and remaining work

Draft coverage checks identified two omitted nested entries under fallback/receive in the 0.6 documentation. Adding them brought coverage to 125 entries. This occurred before corpus statistics were read and left the criteria unchanged. After attempting to read the nonexistent core/types.py, we located core/model.py in the actual directory structure. When sandbox restrictions blocked the default WSL invocation, we used the existing authorized WSL execution method without changing network settings. One lengthy statistics file was truncated on display. Formal verification compared JSON fields and saved the full results independently of the truncated display. See development_issues.json.

Important distinctions to retain: a Warning does not cause compilation failure. Some version changes affect only runtime semantics or output interfaces. The initial table retains and explicitly distinguishes these entries. Internal compiler errors do not necessarily indicate repairable source errors. Slither tool limitations are not referred directly to an agent for rewriting valid source code. All repair candidates still require subsequent probes and D3/D7 verification. Corpus frequencies do not determine coverage thresholds.

The approved request’s after_approval field explicitly requires preserving the current state and stopping on a content count mismatch. PROMPTS §4.5.1 requires reporting discrepancies. The recommendation is to continue with the originally specified 897 unique inputs in ours.json and register ours+GPT.json as an auxiliary subset of 846 entries for provenance checks only, without merging, deduplicating or supplementing the data. This change to the verification assumption still awaits approval. See structure_review_request.json for the exact scope. Download authorization remains valid and the materials need not be downloaded again.

The production classifier, project closure, snippet identification, corpus compilation and failure frequencies, differences between frozen parse and the new reader, the 0.6/0.7 format transition, old/new error template tests, tuple-call review, duplicate declarations/licenses/pragmas, AST-only/codegen and final CP4 operators all remain incomplete. Support for || unions and Slither timeouts remain documented gaps only. No new repair was added in this phase. There was no LLM use, software installation/upgrade, additional download, 6c replay, HGT training, GPU lock or push. Cost was USD 0.

### Tests, sealing and reproduction

At the stop checkpoint, module tests ran in both environments and DFG v2 ran under mando as required by the shared context. See pytest_*.json for actual commands, rc, durations and log hashes, and the final review addendum below for results. Each environment used python -B -m pytest -q -ra -x -p no:cacheprovider targeting compile_repair/tests or scripts/DFG/dfg_v2/tests with a separate basetemp under /tmp. All new documents and appended sections underwent doc_check. Protection checks covered previously tracked/sealed files, the production implementation, 354 code refs, 96 compiler files and environment metadata.

Evidence for this batch is append-only. Once sealed, evidence_seal.json and delivery_inventory.json must remain intact. Subsequent execution requires a new batch with read-only reuse of the initial table and acquired materials. The earlier CP3 prerequisite report reflects the status at that time. This section gives the latest status. Only a local commit follows mandatory documentation and checks. CP3 remains incomplete.


Final review addendum (2026-11-17, AI editor: Codex): production had 622 passes/6 skips (driver time 79.93 seconds), mando 181 passes/447 skips (20.26 seconds) and DFG v2 2653 passes/9 existing warnings (152.65 seconds). Each ran once with rc=0. See test_acceptance and pytest_*. Incorrect escaping of the numeric regular expression in the initial summary receipt affected only log parsing. Reading tokens from the existing final lines corrected the summary without repeating tests or changing acceptance criteria. See development_issues for details.

All six doc_check v1 checks passed. The frozen_audit check passed with 28,779 protected tracked files and 25,828 previously sealed files unchanged. The 354 code refs, 96 compiler files, 145/118 environment metadata files for production/mando and 14 production files were preserved. Reverification found no changes in 29,611 corpus files or 10 documents. Historical byte ranges in five existing documents remained intact. Following this addendum, doc_check v2 records final document SHA256 digests. A passing result permits a local commit restricted to the exact delivery_inventory. The structural verification discrepancy remains unresolved. CP3 remains incomplete and this item retains its nonpassing status.


Delivery addendum (2026-11-17, AI editor: Codex): after staging, git diff --cached --check flagged trailing spaces on hint lines in three raw Git init stderr logs and a trailing blank line in raw solc 0.8.38 stderr. The four logs and sealed cp3_v1 were left intact to preserve original evidence bytes. Excluding only those four precise log paths, all remaining files passed the same whitespace check. The exclusion covers no code, documentation or CP3 acceptance item. The SOChecker structural discrepancy remains unresolved and has not passed verification.

A separate artifacts/cp3_delivery_v1 directory preserves the original error output, four log SHA digests, check commands and document snapshots corresponding to the previous doc_check. The authoritative final documentation check and commit inventory are now doc_check_final_invocation.json and delivery_inventory.json in that delivery batch. The original cp3_v1/evidence_seal.json remains intact. Compilation and tests were not repeated. The production implementation, scope of authorization and pending recommendation remained unchanged. After the local checkpoint commit, confirmation of how to handle the 846/897 subset discrepancy remains pending.


Final delivery check addendum (AI editor: Codex): all seven doc_check_delivery_v1 checks passed. See cp3_delivery_v1/doc_check_final_invocation.json for the final document hashes verified again after this addendum. Four raw tool logs were preserved and exempted from whitespace checks by exact path. All remaining files passed. Compilation acceptance and the pending SOChecker decision were unchanged.

## CP3 continuation: diagnostic and project pipelines and a gap in same-name type binding (2026-11-17, AI editor: Codex)

### Task, authorization and current conclusion

This phase continued from compile-repair@dc6c5fb44041e1023daef1bfd7d9760f534c7f0a under PROMPTS r2.13 §4.1 and §4.5. The complete original text had been read earlier in this task. Previous CP3 prerequisite, acquisition and delivery batches were read-only. The user first authorized continued use of the 897 input entries from ours.json, then approved adding filename + key5 to project graph identities. The decisions are recorded in cp3_continue_v1/authorization.json and project_identity_authorization.json, respectively, each bound to the request SHA, exact wording, date and scope.

CP3 remains incomplete. Diagnostics, project closure, the unified pipeline, handwritten probes and a partial corpus run were completed. Additional call graph testing demonstrated that native Slither can bind identically named contract types incorrectly without detection by the current D3 checks. The full run was paused. A new acceptance condition awaits user approval. Slither was not modified, valid source was not rewritten and the failing test was not reclassified as passing.

### Implementation

Classification rules in toolchain/solc.py rely primarily on observed combined-json stderr and retain diagnostics without locations. They distinguish legacy and arrow-based location formats and generic Error from observable types. Type templates derive from documentation and matching auxiliary standard JSON probes. Generic Error messages were not assigned specific types by inference. Source bytes and error locations were used only for classification. Separate records cover ||, unparseable expressions, unterminated pragmas, empty intersections at file/closure level and missing semicolons that absorb subsequent directives. Neither pragma_interval nor any version selection rule changed.

toolchain/project.py resolves transitive imports read-only. It records distinct source unit names and physical files separately and explicitly records missing packages, relative files, external paths, symbolic links and unsupported escapes without adding dependencies. Each project reuses its file manifest and all copies preserve relative paths. solc and Slither share the entry point, cwd, remaps and --allow-paths . setting. D3 checks all files in the closure. The sealed prerequisite probe covering three files and four versions was reused read-only. New integration tests verify the implementation without regenerating earlier evidence.

The same repair_unit in pipeline.py handles files, snippets and projects using CP1’s candidate order, settings retries and pragma working-copy rules. Each file has independent provenance. In project graphs, relative filenames distinguish original key5 identities for nodes, edges and calls. Default single-file output remains unchanged. cli.py accepts project directories and explicit --remapping. survey.py identifies Solidity candidates from pragma, contract/interface/library or function fragments outside comments and strings. The counting unit in evaluation/report.py is the individual unit. Multiple diagnostics or versions never inflate unit counts within one category. Percentages across categories may sum to more than 100%.

The production implementation comprises 16 modules. Only project.py and evaluation/report.py from the directory table were added. Changes to existing implementations were limited to solc.py, slither.py, pipeline.py, cli.py and survey.py. New tests include test_diagnostics.py, test_project.py and test_cp3_report.py, with handwritten fixtures cp3_diagnostics, cp3_alias and cp3_alias_calls. Earlier tests changed only in their directory-input expectations, relocation module inventory and explicit list of five new negative pragma fixtures. No changes affected rules/environment.py, core, the original authors’ code or scripts.

### Corpus-independent probes and classification table

The initial table retains 29 categories and 125 breaking changes. The new taxonomy_verified.json adds 30 observed templates and exact sets of tested versions, retaining categories with zero observations. See diagnostic_invocations.jsonl, diagnostics/, codegen_invocations.jsonl and codegen/ for complete invocations and raw output. Each template is linked to standard JSON type/errorCode only when messages match. Internal errors from earlier standard JSON versions were excluded from CLI error-type attribution.

| Empirical check | Result | Evidence |
|---|---|---|
| stderr format | All 92 versions tested. Modern location formatting first appeared in 0.6.0 | diagnostic_probe_acceptance, taxonomy_verified |
| Missing semicolon wording | Expected token Semicolon in 0.4.12–0.4.23, Expected ';' from 0.4.24 onward | Same as above |
| Identical duplicate contract | Rejected in 92/92 | duplicate_contract row |
| Identical duplicate Solidity pragma | Accepted in 92/92 | duplicate_pragma row |
| Two identical SPDX MIT identifiers | Accepted in 0.4.12–0.8.7, rejected in 0.8.8–0.8.38 | duplicate_license row |
| Identical inherited event | Accepted in tested 0.4/0.5/0.6 releases and rejected in tested 0.7/0.8 releases. Exact boundaries across all patches remain unverified | duplicate_event row |
| tuple call | Original source failed solc 0.4.12. On 0.4.24/.26 it yielded solc rc0 and Slither AssertionError. An equivalent handwritten form passed D3 on all three versions | 6 tuple prerequisite groups |
| Stack too deep | On 0.8.38, via-ir + optimizer passed D3. Neither optimizer nor via-ir alone passed this fixture | codegen_probe_summary |
| AST-only | Tested legacy series still reported codegen errors when only AST was requested. On 0.8.38, AST generation succeeded but the current native construction invocation did not achieve Slither D3 | codegen_probe_summary |

The diagnostic matrix comprises 548 combined-json calls and 84 diagnostic-only standard JSON calls. The tuple probes added 6 solc and 5 Slither calls. The codegen probes added 12 compiler and 2 Slither calls. Types such as internal errors, Exception and Fatal that source mutations cannot reliably induce were covered by explicitly identified synthetic interface diagnostic tests. No actual compiler crash is claimed. Support for || and a timeout for Slither remain candidates for future work. Neither codegen settings nor tuple rewrites entered automatic repair.

### Complete inputs and partial execution

unit_inventory_summary.json verifies SHA digests for 29,611 acquired files. The original 31,307 units comprised DAppSCAN 21,457, Trace repo-level 3,092, on-chain 5,000, CVEs 15, SOChecker 897 and MANDO 846. DAppSCAN had 608 project roots and Trace had 83. The 682 DAppSCAN directories one level deeper fall outside the frozen definition of a project.

For SOChecker, 661 entries had lexical evidence of Solidity declarations and 236 lacking that evidence were listed separately. The full execution sequence therefore comprised 31,071 entries. The rule retains incomplete functions and declarations without requiring successful compilation for language identification. The function syntax shared with other languages may still be ambiguous. No merging, deduplication or supplementation with the auxiliary 846 input entries occurred.

The first segment completed 120 entries in 47.744 seconds and was sealed normally. Weighting the six corpora separately gave an estimated full duration of approximately 2.415 hours, without a guarantee or deadline. The user set no time limit, so processing continued through the full sequence without discretionary sampling. After 752 entries in the second segment, an independent test failure prompted a controlled SIGINT, with rc=-2 and elapsed time 304.657 seconds. SOChecker cp3_30208 left 9 recorded calls and cannot count as complete. The interrupted_segment_preservation.json record preserves hashes covering 200,545,035 bytes from the interrupted run. No normal pipeline completion seal was fabricated.

Provisional classification of the 872 completed entries yielded 599 successes under the existing D3 criteria and 273 remaining failures. Complete units accounted for 11900 solc calls and 599 Slither calls. Including the interrupted unit brought recorded solc calls to 11909. For 92 complete units, frozen parse failed while the new interval reader succeeded. See partial_failure_summary.json for category counts, proportions, corpus distributions, up to three SHA examples, 7 other templates, package names/import paths and relative path candidate counts of none=11, unique=5 and multiple=2. Imports are counted once per importer/location/path within a unit. Distinct units with overlapping closures remain separate.

These figures describe evidence available before suspension only. They establish neither final sample acceptance, an overall success rate nor verified call graph semantics. No hang was observed among the 599 completed Slither calls. The in-process implementation has no automatic deadline, so this does not resolve the missing timeout. External source files, working copies, graphs and raw batch stderr remain outside the repository under compile-repair-local/cp3_continue_v1. Git stores only identities, hashes and statistics.

### Approved change and new substantive issue

The original D4 produced an identical key5 for valid C.f() declarations in two files. The project_identity_probe.json record shows solc rc0 and passing D3(a/b), followed by graph_facts raising Duplicate graph key5. After the user approved relative filenames as the outer identity, nodes and CFGs for both declarations were retained without deduplication. This extension preserves the original single-file format.

A subsequent cross-file call test revealed a deeper issue. The independent native CryticCompile/Slither invocation in alias_call_probe.json confirmed that the solc AST links a to ContractDefinition id 37 in A.sol and b to id 48 in B.sol. Slither bound both types and both call targets to A.sol. The incorrect binding already existed in native objects. Serialization did not independently change the targets. The original D3(a/b) still returned true. Relevant source evidence in the installed Slither type_parsing.py shows selection of the first matching object by contract name. The request records the file SHA. The installation directory remained untouched.

See alias_binding_review_request.json for the pending proposal. Add a project-only acceptance check for agreement between AST and Slither bindings of direct contract-type declarations while retaining raw D3 measurements. If agreement fails or cannot be verified, reject the graph as usable output for that attempt and classify the issue as a tool limitation. Do not refer valid source to an agent for rewriting. This adds a criterion beyond existing D3 and exceeds the filename + key5 authorization. Approval was requested, and implementation remains pending. Preserve the original 1 failed result without marking it passed or skipped. Do not automatically retry the full run.

The documented D6 and CP4 candidates remain in taxonomy_verified. Cases with clear syntax/identity and mechanically verifiable boundaries are deterministic candidates. Others require agent review or reflect tool limitations. All constructible categories retain damage operators even at zero current frequency. Duplicate licenses, stubs for unknown types, insertion of parentheses and compiler crashes cannot be treated categorically as safe to rewrite. Final classification after resolution of the binding issue, full statistics and complete CP3 conclusions remain outstanding.

### Corrections, acceptance and delivery limits

Targeted tests first exposed a mistaken reference to the Missing base class as Absent in a test. The reference was corrected. An overly broad parser template matched type errors containing expected type. Matching was narrowed to line-initial Expected/Unexpected. UTF-8 import names are decoded explicitly and reasons retained for unsupported escapes. Two assumptions of 14 files in legacy relocation tests were updated to 16 files with comparison against the actual sealed manifest. Five explicit negative fixtures were added to the legacy CP2.4 equivalence test. All 846 MANDO entries and all readable fixtures still receive field-by-field comparison. All failure receipts were retained without overwriting or misreporting them as passes.

tests_targeted_v2 had 110 passes. Full production v4 had 714 passes/6 skips (69.246 seconds), mando v1 had 268 passes/452 skips (22.342 seconds) and frozen DFG v2 had 2653 passes/9 existing warnings (164.070 seconds). Subsequent supplementary project checks yielded 24 passes/1 failure. The failure concerns the unresolved type binding issue. Earlier full-suite success therefore does not establish acceptance under all current checks.

No downloads, installations, upgrades, LLM use, HGT execution, GPU locking or push occurred in this phase. Cost was USD 0. Module, handover, execution/training change and decision records were supplemented. Subsequent addenda and receipts record actual final doc_check and scope verification results. PROMPTS §4.1 requires stopping when an issue affects the design and committing only after all checks pass. The specific code, tests and evidence remain uncommitted because the commit conditions are unmet. CP3 remains incomplete.


Delivery check addendum (2026-11-17, AI editor: Codex): all six doc_check_v1 checks passed. The frozen_audit check found no changes in 28,908 protected tracked files, 25,828 earlier sealed files, 354 code refs, 96 compiler files, 145/118 production/mando environment metadata files, 29,611 corpus files or 10 documents. There were 16 production files. Historical document byte ranges were preserved. The tracked git diff --check passed. New code and documentation contained no whitespace issues. Only 322 individually listed raw tool outputs with fixed SHA digests retained their original whitespace. See whitespace_review. No code or acceptance item received an exemption. The final doc_check receipt after this addendum is doc_check_final_invocation.json. These records and scope checks do not establish that the new binding test passed. Results remain 24 passed/1 failed, with confirmation pending. This batch was neither committed nor pushed.


Measurement limits addendum (AI editor: Codex): three further interactive diagnostic checks and one initial project smoke check lacked complete per-call timings/output hashes. The exploratory_observations.json record explicitly marks missing fields as null and excludes these observations from the formal 548/84 diagnostic matrix and prerequisite acceptance counts. The development_issues.json record documents every substantive issue and how it was resolved or prompted a stop. The additional binding check still awaits confirmation and the failed test remains unchanged.


## CP3 binding check approval and progress on resuming the run (2026-11-17, AI editor Codex)

The user selected “Approve project graph binding checks (recommended),” resolving the outstanding question. The original pending record remains unchanged for historical reference. The authorization request SHA, pre-change code snapshot, and verification of the 762 members of the previous checkpoint are in cp3_binding_v1. Production changes are limited to direct contract type binding checks for projects and the associated pipeline/report support. D3 findings remain unchanged. graph_usable imposes an additional condition on graph output and success status. A mismatch between an AST reference ID and the native file/byte location, or an inability to verify the correspondence, is recorded as a tool limitation. Neither the Slither package nor valid source code was modified.

Under the approved acceptance criterion, the previously failing test now checks for rejection on precise grounds. D3(a/b) remains true, b is expected to resolve to B.sol but resolves natively to A.sol, and graph.json is not written. Across four versions, the valid project passed checks of seven typed variable declarations and calls in both files. Targeted tests had 32 passes, production had 723 passes/6 skips, mando had 271 passes/458 skips, and DFG had 2653 passes/9 pre-existing warnings. The receipt and binding_rejection_acceptance contain the supporting evidence.

After verification of 4,716 files from the two original segments, 529 single-file observations were reused. Retesting 343 projects in a new batch yielded 230 successes/113 unresolved cases, with the same statuses, versions, settings, and flags as before. Processing has resumed for the remaining 30,199 entries in the original full sequence. See progress_checkpoint_v1 for counts at this point in time (interim progress, not final statistics). The records of 9 compilations interrupted in the original run and the state at interruption have been preserved. The original segment is still recorded as incomplete. A commit will be made only after the full final statistics, D6/CP4 inventory, and all checks are complete. No commit or push was made in this round.

A review of the statistics showed that single-file CLI diagnostics for missing packages lack the package/path fields provided by project assembly. The final report uses saved location-specific diagnostics and source code to supplement the counts in a read-only pass, without changing the original classifications or rerunning compilation. Verification passed for 12 existing units (see import_statistics_validation). CHANGE_LOG §32, DECISIONS, and development_issues document the implementation, issue resolution, and approved deviations. Outstanding issues include || ranges and the lack of a Slither timeout. CP3 did not implement CP4–CP6 rules.

## Complete classification following approval of the CP3 binding check (AI editor Codex)

### Scope, approval, and methods

On 2026-11-17, the user selected “Approve project graph binding checks (recommended).” authorization.json links the approval to the original request SHA. The 762 members of the previous checkpoint and its seal were verified first. All new evidence was written to cp3_binding_v1. Earlier approvals covering source differences and filename+key5 remain in effect. The original D3(a/b), single-file, and 6c paths remain unchanged. For projects, graph_usable additionally requires successful verification of direct contract type bindings. The check uses AST reference IDs within the compilation unit and the files/offsets of native objects. It never infers the target from a matching name. If verification is impossible, the graph for that run is rejected. No installed packages, valid source files, or version policies were modified.

### Full results

The full inventory comprised 31,307 entries. The 236 SOChecker entries with no evidence of Solidity declarations were listed separately. Of the 31,071 entries in the fixed full sequence, 21150 succeeded and 9921 remained unresolved. The analysis reused 529 single-file observations, replaced the results for 343 previously processed projects with those from a new batch, and completed the remaining 30,199 entries in the resumed run. Each unit was counted once, without sampling.

| Corpus | Units | Successes | Remaining failures |
|---|---:|---:|---:|
| DAppSCAN | 21457 | 13566 | 7891 |
| MANDO | 846 | 843 | 3 |
| SOChecker | 661 | 96 | 565 |
| Trace_CVEs | 15 | 14 | 1 |
| Trace_on_chain | 5000 | 4565 | 435 |
| Trace_repo | 3092 | 2066 | 1026 |

The retained results correspond to 115771 solc invocations and 21298 Slither invocations. These counts exclude 9 compilations from the interrupted run and 335 compilations/230 Slither invocations from the superseded project results. The original records were retained. For 1012 units, the previous whole-file parse failed but the new pragma reader succeeded. There was 1 unsupported_disjunction case. Projects accounted for 15771 Slither invocations and 34973 direct contract type binding checks. Among invocations for which D3 was true, the binding check rejected 0 graphs.

The raw corpora, working copies, stderr, AST-related observations, and graphs are stored outside the repository. For each unit, result_provenance links the original/new result SHA to the batch seal. final_aggregate verifies each member before aggregation. Each unit comprises a .sol entry point and its dependency closure. Closures may overlap. Success indicates that all current acceptance criteria were met. It provides no guarantee of contract safety or proof of the correctness of all Slither semantics.

### Classification of remaining failures

The denominator comprises all units that still failed. A unit may belong to several categories, so the percentages may sum to more than 100%. failure_summary.category_unit_counts provides counts by corpus and up to three full SHA examples per category. Where fewer than three exist, only the available examples are listed. unit_examples also provides the unit_id, entry-point SHA, and result SHA for up to three complete units. Byte-identical entry points may belong to different project closures. Each result SHA identifies its own complete record. Categories with zero observations were retained, including compiler_exception, declaration_error, docstring_error, encoding, fatal_error, json_error, pragma_missing_semicolon_candidate, slither_no_timeout, unimplemented_feature, and warning.

| Category | Units | Share of remaining failures |
|---|---:|---:|
| closure_version_conflict | 4 | 0.040% |
| codegen_only | 43 | 0.433% |
| compiler_exception | 0 | 0.000% |
| declaration_error | 0 | 0.000% |
| docstring_error | 0 | 0.000% |
| duplicate_definition | 26 | 0.262% |
| encoding | 0 | 0.000% |
| fatal_error | 0 | 0.000% |
| internal_compiler_error | 5 | 0.050% |
| io_error | 28 | 0.282% |
| json_error | 0 | 0.000% |
| missing_base_contract | 13 | 0.131% |
| missing_relative_file | 428 | 4.314% |
| multiple_license_or_pragma | 8 | 0.081% |
| other | 210 | 2.117% |
| parser_error_other | 892 | 8.991% |
| pragma_missing_semicolon_candidate | 0 | 0.000% |
| slither_incomplete | 24 | 0.242% |
| slither_no_timeout | 0 | 0.000% |
| syntax_error | 17 | 0.171% |
| type_error_other | 25 | 0.252% |
| unbalanced_structure | 84 | 0.847% |
| undeclared_identifier | 156 | 1.572% |
| unimplemented_feature | 0 | 0.000% |
| unresolved_package_import | 8450 | 85.173% |
| unsupported_disjunction | 1 | 0.010% |
| unsupported_expression | 92 | 0.927% |
| unterminated_pragma | 1 | 0.010% |
| warning | 0 | 0.000% |


The final D6 inventory links the corpus-independent draft to the full frequency table and preserves the original draft and its SHA. Frequency determines only the order of implementation. The protection audit also checked the SHA of the identified Slither type parser source file and confirmed that the native installation remained unchanged.

failure_summary.other_templates and other_template_unit_counts list each template classified as other, along with unit counts and SHA examples. See unresolved_packages, unresolved_import_paths, and relative_basename_candidates for package names, paths, and relative file candidates. Package names and paths are counted by import site within each unit. For library index planning, distinct_source_import_statistics also reports counts by original source location across overlapping closures.

The original aggregator obtained its package/path fields from project assembly. Single-file CLI diagnostics lacked these fields. The final read-only analysis used the saved working source SHA and diagnostic byte offsets to supplement the counts. Verification passed for the 12 units observed at the time. The original classifications, results, and production implementation remain unchanged. Imports whose identities cannot be uniquely recovered are explicitly counted in missing_import_identity_records. No identities are inferred from basenames. Searches for relative file candidates are confined to the declared project. For single files, the directory search is not expanded.

### D6 and CP4 inventory

| Category | D6 routing | Change level | Repair method |
|---|---|---|---|
| unresolved_package_import | conditional_rule | additive | Restore missing package files whose version/identity can be established from the caller or an offline index. Do not search online to guess versions |
| missing_relative_file | conditional_rule | rewrite | Correct missing relative import paths using candidates within the project and declaration/version constraints. A unique basename provides only candidate evidence |
| undeclared_identifier | conditional_rule | additive_or_local_rewrite | Where usage uniquely constrains the signature, add declaration-only stubs for interfaces, events, structs, or contracts, or migrate legacy built-in names as explicitly documented |
| missing_base_contract | conditional_rule | additive | Restore a verifiable base class/declaration, or add a declaration-only base class stub if type constraints suffice |
| duplicate_definition | conditional_rule | rewrite | Remove byte-identical duplicate definitions rejected by the compiler |
| multiple_license_or_pragma | conditional_rule | rewrite | Handle only byte-identical duplicate licenses/directives rejected by the current version. Identical Solidity pragmas generally require no changes |
| encoding | conditional_rule | rewrite | Normalize byte encodings/escapes only when equivalence can be verified |
| unbalanced_structure | conditional_rule | additive | Add only uniquely determinable closing delimiters at the end. Never supply speculative execution logic |
| parser_error_other | conditional_rule | rewrite | Apply local, equivalent syntax/spelling migrations supported by documentation for each case. Refer other parsing errors to the agent |
| type_error_other | conditional_rule | rewrite | Use explicit type names/conversions only when type constraints yield a unique solution and equivalence is mechanically verifiable |
| codegen_only | conditional_rule | none | Candidate compilation settings must satisfy both solc and Slither. Implementation of via-ir+optimizer, supported by handwritten probes, is deferred |
| closure_version_conflict | conditional_rule | additive_or_import_rewrite | Restore a compatible original version when dependency identity is verifiable. Do not arbitrarily override pragmas across minor versions |
| slither_incomplete | conditional_rule | rewrite_or_none | Only 0.4.x tuple-call forms whose equivalence has been demonstrated individually by class qualify as CP6 rewrite candidates. Classify the remainder as tool limitations |
| other | diagnosis_required | undetermined | Examine each normalized template before determining its category and routing. Do not guess at repairs |
| json_error | caller_input_rule | none | Correct the caller’s serialization/configuration input. The current CLI path does not use standard JSON for primary compilation |
| io_error | conditional_rule | none_or_import_rewrite | Handle import/path configuration within the approved path scope. Route missing dependencies to the corresponding dependency category |
| docstring_error | conditional_rule | rewrite | Correct erroneous NatSpec parameters/tags when their bindings can be uniquely determined |
| syntax_error | conditional_rule | additive_or_rewrite | Add or correct modifiers when version-specific documentation establishes a unique interpretation (e.g., make legacy default visibility explicit). Do not arbitrarily alter control flow |
| unimplemented_feature | existing_environment_rule | none | Try only existing permitted compilers/settings. If no valid option exists, record a tool limitation |
| internal_compiler_error | tool_limitation | none | Preserve crash evidence and continue only with existing permitted candidates. Do not infer source repairs from a crash |
| compiler_exception | tool_limitation | none | Preserve the exception and continue with existing permitted candidates |
| fatal_error | tool_limitation | none | Preserve the fatal error and avoid arbitrary source rewrites |
| warning | no_repair | none | A warning alone neither constitutes a compilation failure nor triggers a repair |
| unsupported_disjunction | deferred_environment_rule | none | Defer evaluation of interval unions and deterministic ascending trials after merging. CP3 only counts occurrences |
| unsupported_expression | diagnosis_required | rewrite_or_none | Distinguish invalid pragmas from valid expressions unsupported by the module. Refer the former to the agent and record the latter as gaps in tool support |
| unterminated_pragma | conditional_rule | additive | Insert a pragma semicolon only when its position is uniquely determinable |
| pragma_missing_semicolon_candidate | conditional_rule | additive | Check expressions that consume the next directive and insert a semicolon at the uniquely identifiable boundary |
| slither_no_timeout | deferred_runtime_rule | none | Introduce subprocess isolation and explicit deadlines in a later phase. CP3 reports only exposure counts/observed hangs |
| declaration_error | conditional_rule | additive_or_rewrite | Handle declarations when names/scopes can be uniquely recovered. Otherwise, refer them to the agent for analysis instead of indiscriminately adding stubs |


The full mechanical checks, fallback routing, CP4 mutation operators, and reasons for the absence of source-level operators for each category are documented in d6_cp4_final. All 29 categories and 125 breaking-change records were retained. Source-level operators delete or modify content in base units that compile and satisfy D3. A mutation is included in a category only if it actually triggers the target diagnostic. No artificial source-level operators are introduced for warnings alone, runtime semantics, caller JSON, or tool crashes that cannot generally be induced by construction. Frequency determines implementation order only. Low- and zero-frequency rule candidates are retained.

Rule prerequisites include D3, D7 marking of original bytes/offsets/nodes, restriction of rewrites to lines containing errors, and the approved project binding criterion. Cases in which equivalence, signatures, or dependency identity cannot be determined uniquely are referred to the agent for analysis. Incorrect native Slither bindings in valid source code are classified as tool limitations. The agent will not be asked to “repair” valid code. Only verified 0.4.x tuple-call candidates are listed, with actual rewriting deferred to CP6. This round implements neither the CP4 benchmark nor other dependency, structural, or type repair rules.

### Known gaps and empirical checks of assumptions

The frequency of pragmas containing || is reported above. Union evaluation and trials in ascending version order remain unimplemented. Slither still runs in-process without an enforced timeout. Completion of all selected invocations does not rule out future hangs. See failure_summary for the longest completed Slither invocation. Subprocess isolation and explicit deadlines are recommended for future work. The original intervals relevant to the D19 lower bound (allowing 0.4.11 but excluding 0.4.12) are listed by unit in d19_intervals_allowing_0411_but_not_0412. The current lower bound of 0.4.12 remains unchanged.

The assumptions documented and sealed in the previous batch remain in effect. Across 92 versions, the diagnostic format changed at 0.6.0. The probe with identical duplicate SPDX entries was rejected starting with 0.8.8, whereas identical Solidity pragmas did not cause this failure. Probes of equivalent tuple-call forms passed. AST-only compilation did not enable native Slither to avoid the codegen failures tested. The via-ir+optimizer combination in 0.8.38 passed the handwritten probe. These earlier tests were not rerun, and their evidence remains unchanged.

### Testing, delivery, and limitations

Targeted tests had 32 passes, production had 723 passes/6 skips, mando had 271 passes/458 skips, and DFG had 2653 passes/9 pre-existing warnings. See the pytest_* receipts for commands, environments, exit codes, and elapsed times. Evidence of the precise grounds for alias rejection was extracted from existing test artifacts. The original D3(a/b) was true, b was expected to resolve to B.sol but resolved natively to A.sol, and no graph.json was produced. Checks on the valid project across four versions covered seven direct type declarations and A/B call sites.

Production still comprises 16 modules. Following this approval, changes were confined to slither.py, pipeline.py, evaluation/report.py, and project tests. Earlier CP3 changes are included in the same delivery. See the final inventory for the exact list. There were no installations, downloads, LLM calls, training runs, GPU locks, or global solc changes. The cost was USD 0. The final doc_check, protection audit, whitespace check, and local commit will be documented in a subsequent entry. No automatic push was performed.


The complete classification was documented at 2026-11-18T00:18:10-05:00 (America/New_York, EST, according to the system clock used by the script). The authorization date remains 2026-11-17.


Final review paused (2026-11-18, AI editor Codex). Statistics for all observations have been generated, but CP3 has yet to pass final acceptance. The paths of 11 DAppSCAN project entry points begin with a hyphen. project_command and slither_arguments passed these entry points verbatim, causing 315 solc invocations to reject the paths as options. The problem arose during argument construction. The source code was intact. The original 9,921 remaining failures include these 11 cases, so the current statistics describe only the observations before correction. See leading_dash_review_request.json for the detailed list, commands and SHAs, the proposal to restrict the ./ prefix to affected paths, and the request to retest 11 units in a new batch. The user has been consulted. No arguments have been modified and no reruns have taken place. The current batch, all previous artifacts, and their statistics remain intact. After correction, a separate batch should replace only these 11 observations. The current figures must not be reported as final accepted results.

All three final regression suites passed with caching disabled. They did not cover the newly identified issue with hyphen-prefixed entry points and therefore cannot justify acceptance of CP3. Automatic approval for reading the completion receipt initially timed out. The single read-only retry permitted by the tool succeeded. New WSL commands subsequently returned Wsl/Service/0x8007274c temporarily. Read-only UNC checks were used, and work resumed once a minimal connectivity probe succeeded. WSL was not restarted and network settings were unchanged. The initial diagnostic extraction overlooked the reason field. A subsequent scan covered only the resumed batch and identified 10 cases. Including the project retest batch confirmed a total of 11. These corrections affected only read-only extraction. Compilation was not retried.


### Final checks and matters awaiting confirmation


Batch closeout checks (modified by Codex, AI, at 2026-11-18T00:21:18-05:00, America/New_York/EST). Verification covered all 31,071 unit observations and both new run seals, including 2,385 files in the revalidation batch and 193,136 files in the continuation batch. Runtime implementation SHA digests matched the current 16 modules. All three final uncached regression suites passed. Production recorded 723 passes/6 skips (88.344 seconds), mando 271 passes/458 skips (21.392 seconds) and DFG 2653 passes/9 existing warnings (164.618 seconds). See pytest_*_final_v1.json. The 32 targeted passes were taken from existing receipts for this phase without rerunning the tests.

All 7 documents passed UTF-8/CJK checks under doc_check_v1. After this addendum, doc_check_v2.json will record verification of the final bytes. The frozen_audit passed. There were no changes to 28,908 protected tracked files, 25,828 previously sealed files, 753 protected members of the preceding checkpoint, 29,611 external corpus files or 10 reference documents. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and SHA digest of the native Slither type parser were preserved. All historical document prefixes were retained. These separately defined sets may overlap and must not be summed as independent file counts.

Across the complete corpus, 34,973 direct contract-type declarations were checked. The new binding checks rejected 0 invocations with D3=true. All 139 project invocations lacking binding certification involved unsuccessful Slither construction. They cannot be described as 139 incorrect bindings. A separate handwritten alias case demonstrated that a known incorrect binding causes graph rejection. The original D3 observations, source files and installed packages remain unchanged.

Final CP3 verification remains paused. The 11 entry paths beginning with a hyphen were misinterpreted as solc options across 315 calls. See leading_dash_review_request.json for the correction request. Approval remains pending, project.py is unchanged and revalidation has not occurred. Current statistics reflect complete observations before correction. CP3 remains incomplete. A local checkpoint was prepared under the PROMPTS requirements for recording an intermediate stop. The authoritative commit is the CP3 commit containing this entry. No push occurred. There were no installations, downloads, LLM calls, training, GPU locks or changes to global solc or network settings. All original data and new execution evidence were retained. Subsequent corrections require a new batch.


2026-11-18 closeout addendum (modified by Codex, AI). All seven documents passed doc_check_v2. The whitespace_review_v2 check passed, retaining only whitespace in raw tool outputs from 322 prior files bound to exact SHA digests. No new exemptions applied to code or document text. Verifier v1 misinterpreted exit code 1, the normal indication of differences from git diff --no-index, as a whitespace error despite empty diagnostics. The original v1 is preserved. Only the exit code interpretation changed in v2. All actual whitespace diagnostics and exceptions still cause rejection. No staging used v1. This adjustment changed no production code and required no test reruns or recompilation. The final bytes after this addendum are checked by doc_check_v3. CP3 still awaits authorization to correct the arguments for 11 entry paths.


## CP3 continuation — correction for entry paths beginning with a hyphen (2026-11-18, modified by Codex, AI)

### Scope, authorization and implementation

Work began at e3fb634f on compile-repair. The user’s response was “Approve the limited correction and revalidation of 11 units (recommended).” Authorization was first recorded in cp3_entry_v1/authorization.json. The original request and full observations remain sealed in cp3_binding_v1. Only toolchain/project.py gained shared entry argument normalization, prefixing relative entry paths beginning with - with ./ for both solc and Slither. A handwritten two-file fixture and four-version tests were added to check relative imports, direct contract types and the identity of the file used in each invocation. Ordinary paths, source bytes, version and settings policies, D3 and binding checks are unchanged.

### Initial verification and stopping point

run_entry_probes.py scheduled four new probes and four existing ordinary entry checks in the production environment using installed versions 0.4.12/0.4.24/0.5.17/0.8.38, with -x to stop on failure. The script failed to create the parent of a temporary directory, causing FileNotFoundError during setup of the first test. entry_probes.json records exit code 1 and 0 passes. Standard output records 1 setup error/27 deselected. Elapsed time was 4.196043 seconds, with 0 actual invocations of either solc or Slither. This run did not establish behavior across the four versions, so the entry correction remains unverified.

The revised script run_entry_probes_v2.py is ready. Its only changes create the parent directory and use fresh evidence and temporary paths. probe_setup_retry_request.json defines the scope of a single resumption. Under §4.1, the failure is preserved pending a response. No automatic retry or revalidation of the 11 units occurred. The earlier 31,071 observations and counts of 21,150/9,921 retain their pre-correction meaning. The previous 315 erroneous calls were not rewritten. The new summary, full regression suite and final verification remain pending. CP3 is incomplete.

### Records and delivery

CHANGE_LOG §33, HANDOVER Section 6, PROGRESS, DECISIONS and the new batch README document the changes, rationale and script correction. Production still comprises 16 modules. Cost was USD 0. No installation, download, LLM, HGT, GPU lock or global solc operation occurred. Under the intermediate stopping requirements, the local commit follows documentation and scope checks. Final receipts will be added separately without automatic push.


2026-11-18 verification addendum for the stopping checkpoint (modified by Codex, AI). All 11 files, comprising six documents and five original snapshots, passed doc_check_v1. The final bytes after this addendum are rechecked by doc_check_v2. The frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 841 protected members of the preceding checkpoint, 29,611 corpus files and 10 reference documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG code references and SHA digest of the native Slither parser were preserved. These sets may overlap and are counted separately. Python 3.7 syntax parsing and tracked diff --check passed, as recorded in static_review. These scope and static checks cannot replace pending runtime verification across four versions.

This phase remains paused pending confirmation to resume after the probe setup error. No further pytest, solc, Slither or corpus runs on the 11 units occurred. The local checkpoint will be committed under the intermediate stopping requirements. The CP3 commit containing this addendum and the external commit receipt identify the actual revision. No push occurred. The failed script and outputs are sealed. If the user subsequently authorizes resumption, copy the exact bytes of the prepared, SHA-pinned run_entry_probes_v2.py into a new evidence batch and execute it there. Keep the earlier batch read-only and preserve all prior files. The script writes new evidence relative to its own directory and uses a new v2 temporary directory. Tests, versions, conditions and the original approved scope of 11 units remain unchanged.


## CP3 authorized probe resumption and allowed-directory issue (2026-11-18, modified by Codex, AI)

### Authorization and execution scope

Starting revision compile-repair/8900abe8. The user’s response was “Allow the script correction and one resumption (recommended).” Authorization is stored in the new batch cp3_entry_resume_v1. The previous cp3_entry_v1 and all earlier batches remain read-only. The combined baseline of 879 members was verified first. This phase changed no production code, tests or fixtures. The original ./ entry correction remains in place.

During preparation, the pytest current symlink was found to cause duplicate counting by the original receipt glob. The original script bytes were preserved, with the alias skipped only in the execution copy. The eight tests, four versions, materialized source code and acceptance criteria remained unchanged. See pre_execution_review for exact SHA digests. This pre-execution evidence collection correction involved no extra experiment retry or removal of failure records.

### Probe results and read-only impact assessment

| Item | Observation | Evidence |
|---|---|---|
| Ordinary entry on 0.4.12/0.4.24/0.5.17/0.8.38 | 4 passed | entry_probes_v2.stdout |
| Hyphen-prefixed entry on 0.4.12 | solc rc1. The ./ target was recognized as a file, but the allowed-directory restriction rejected the sibling directory import. | compiled.json under probes_v2 |
| Remaining three versions with hyphen-prefixed entries | Not run after -x halted execution | Same pytest output |
| Summary | 4 passed/1 failed/27 deselected. Wrapper time 4.440440 seconds | entry_probes_v2.json |
| Corpus revalidation | 0 units | Only the probe script ran |

Test control flow involved 5 explicit compile_project calls and 4 run_slither calls. These counts do not cover every internal subprocess of the native libraries. The error message was Source "./lib/Dependency.sol" not found: File outside of allowed directories. Both the entry and dependency files existed and matched the fixture SHA digests. Both resolved within the same materialized project root. The failing fixture was preserved without alteration to evade verification.

A read-only scan of the original 31,071 results with SHA verification identified 92 units with the same directory rejection in 521 previous invocations, all on versions 0.4.12–0.4.17. Of these, 79 later succeeded with other candidates and 13 remained unrepaired. The 521 invocations yielded 1,473 relevant diagnostics. Every path existed inside its respective working root. There was no overlap with the 11 hyphen-prefixed entries, yielding a combined scope of 103 units. These counts reflect historical evidence only, with no new compilation or success rate. See allowed_paths_existing_evidence and allowed_paths_source_verification for complete evidence.

### Proposal and verification pending confirmation

The sole proposed change is for project.py to set --allow-paths in solc argv and Slither solc_args to the resolved absolute project root. Retain the original ./ entry prefix, physical directory scope, ascending candidate order, settings, source code, D3 and binding criteria. The patch proposed_project_allowed_paths.diff remains unapplied. Line 32 of the official 0.4.12 documentation obtained under prior download authorization gives an absolute allowed-directory path example. Both that document and the 0.8.38 path documentation matched the original manifest SHA digests. They support the proposal without establishing success on all four versions.

Retain the existing eight probes and add four-version checks for ordinary nested entries importing from sibling directories. Revalidate the 103 units in a new batch only after all 12 probes pass. Include the 79 prior successes because directory restrictions may have incorrectly skipped earlier candidates. Do not rerun the other observations. Record each replacement’s provenance in the new summary. Request SHA256 141e6bc425aee16c4c2198d2881f3d5b1187cff1667b00d74bf32fc72a08d43d. The original authorization covered only the entry prefix and 11 units. Confirm the parameter change and scope expansion first.

### Records, resources and stopping point

Work stopped under PROMPTS §4.5 Section 2 and §4.1 without continued compilation or unilateral parameter changes. CP3 remains incomplete. The full regression suite, corpus revalidation and final statistics were not run in this phase. Previous counts of 21,150/9,921 remain pre-correction observations. CHANGE_LOG §34, HANDOVER, DECISIONS and PROGRESS document all issues and responses. The local commit follows addition of verification receipts. No new installation, download, LLM, HGT, GPU lock or global solc operation occurred. Cost was USD 0. No push occurred.


2026-11-18 stopping checkpoint verification addendum (modified by Codex, AI). All 11 files comprising six documents and five document snapshots passed doc_check_v1. The final addendum bytes are checked separately by doc_check_v2. The frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 874 protected members of the preceding checkpoint, 29,611 corpus files and 10 reference documents were unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and native Slither parser SHA were preserved. These sets may overlap and cannot be summed to obtain a total file count. Production still comprises 16 modules. No production files, tests or fixtures changed in this phase.

Python 3.7 syntax checks and git apply --check on the unapplied patch passed. Static checks cannot replace execution across all four versions. The tracked diff whitespace check passed. The only retained whitespace consists of the single leading space on each of four blank source context lines in the proposed .diff patch, as required by unified diff format. The file SHA and exact line numbers are bound in whitespace_review. No whitespace exemptions cover production code, tests or document text. The patch remains unapplied.

The single authorized probe resumption has been used. The remaining three versions with hyphen-prefixed entries and all corpus runs remain unexecuted. Approval is pending for the parameter change and 103-unit scope in allowed_paths_review_request. Full regression, the new summary and final verification have not run. CP3 remains incomplete. A local evidence checkpoint is committed under the intermediate stopping requirements. The CP3 commit containing this entry and the external receipt identify the revision. No push occurred. Following approval, continue in a new batch without overwriting this or any earlier batch.


## CP3 final continuation — allowed-path correction and full classification results (2026-11-18, modified by Codex, AI)

### Task, approval and implementation

This phase continued the same PROMPTS r2.13 CP3 from compile-repair/967d0890. The user’s response was “Approve the parameter correction, probes and revalidation of 103 units (recommended).” The authorization binds request SHA256 141e6bc425aee16c4c2198d2881f3d5b1187cff1667b00d74bf32fc72a08d43d, the date, USD 0 and the exact list. The 912-member baseline was verified first. Artifacts from cp3_entry_resume_v1, cp3_entry_v1, cp3_binding_v1 and all earlier batches remain intact.

The only production change was in project.py, replacing the relative dot argument for --allow-paths in both solc argv and Slither solc_args with the resolved absolute project root. The physical allowed root stayed the same. The ./ prefix for hyphen-prefixed entries, other target strings, original source bytes, candidate order and settings policies, D3 and approved project binding criteria were preserved. Only four-version checks for ordinary nested entries were appended to test_project.py. The original eight tests and failing fixtures remained unchanged. Production still comprises 16 modules. No repair rules or missing dependencies were added and no installed packages were replaced.

All 12 probes passed across 0.4.12, 0.4.24, 0.5.17 and 0.8.38. The probes covered ordinary root entries, hyphen-prefixed nested entries and ordinary nested entries, checking compilation under identical arguments, D3, direct type binding and invoked file identity. During the initial 103-unit run, cp3_05901 succeeded but the script falsely flagged a tuple/list comparison and stopped. The old and new saved JSON plans and inputs matched field by field. The original stop receipt was retained. After recovering the classification for the completed result, execution continued only for the 102 unexecuted IDs. The manifest confirmed one execution per unit across all 103, with no experimental retries. The first unit’s exact end time was missing, so its classification elapsed_seconds is null with an explanation. The 0 in the first segment’s original summary counted classified entries. A separate correction records the actual 1 compilation/1 Slither invocation without overwriting the original.

The initial read-only aggregation incorrectly sought a normal seal for a historically interrupted segment. It subsequently verified the preregistered interrupted_segment_preservation manifest, whose own SHA matched the baseline. Normally completed segments still underwent seal checks, and all result and input SHA checks remained intact. Both aggregation receipts were preserved. The correction involved neither compilation nor relaxation of acceptance criteria. See CHANGE_LOG §35, driver_comparison_recovery and aggregate_inventory_correction for the complete resolution.

### Revalidation of 103 units and effective counting rules

The original 103 units had 79 successes/24 unrepaired. Revalidation yielded 89 successes/14 unrepaired, adding 10 successes. None of the previous 79 successes regressed. All moved from 0.4.18 to earlier allowed candidates, with 35 on 0.4.12, 2 on 0.4.13, 9 on 0.4.15 and 33 on 0.4.16. The 14 outstanding cases comprise 12 Slither construction limitations (the installed Slither lacks support for legacy AST import aliases), 1 type error and 1 undeclared identifier. This checkpoint does not rewrite source code or force versions outside the allowed ranges to address these issues.

New observations of 453 explicit compilations/265 Slither calls replaced earlier counts of 1032/187. The old data remain available. Another 335/230 previously superseded project calls and 9 interrupted compilations are listed separately to avoid double counting in effective results. Wrapper wall times were 18.600598 seconds for the first segment and 73.017230 seconds for the 102-unit continuation. Neither represents the missing exact elapsed time for the first unit. All 103 input closures and JSON plans matched exactly. Only the approved invocation path arguments changed.

Of 31,071 final effective units, 21,160 succeeded and 9,911 remained unresolved. A further 236 non-Solidity entries were listed separately. No sampling occurred. Only 103 records use these revalidation results. Provenance for the other 30,968 records matches the originals field by field. This report makes no claim that every original observation was rerun with the final implementation. Each result retains its actual execution batch, implementation and version provenance. See result_provenance and replacement_summary for the previous and replacement paths and SHA digests.

| Corpus | Effective units | Successful | Remaining failures |
|---|---:|---:|---:|
| DAppSCAN | 21457 | 13576 | 7881 |
| Trace_CVEs | 15 | 14 | 1 |
| Trace_on_chain | 5000 | 4565 | 435 |
| Trace_repo | 3092 | 2066 | 1026 |
| SOChecker | 661 | 96 | 565 |
| MANDO | 846 | 843 | 3 |


There were 115,192 valid compilations and 21,376 Slither invocations. The new pragma reader succeeded in 1012 cases where the previous whole-file parse had failed. There was 1 unsupported_disjunction case. Project-level Slither invocations totaled 15,849, with 34,980 direct contract-type declarations checked. All 207 instances lacking binding certification arose because Slither failed to construct the corresponding representation. These cannot be counted as 207 incorrect bindings. The number of cases with D3 true but rejected by the binding check remained 0. The handwritten alias rejection evidence continues to show that known incorrect bindings were rejected, although this limited check cannot establish all IR semantics. The longest completed Slither run took 68.116624 seconds. No timeout was enforced. Completion of all observed runs does not preclude future hangs.

### Complete classification and evidence for each category

The denominator for the following percentages is the 9,911 remaining failed units. Categories overlap, so summing their percentages cannot yield the overall failure rate. For each category, failure_summary.category_unit_counts.unit_examples in this batch provides up to 3 examples identified by input SHA, with corresponding result SHA digests and paths. Where fewer than 3 cases exist, the actual count is retained. No examples are fabricated for unobserved categories. The original taxonomy draws on 13 official error types, four generations of breaking changes and evidence on paths and project structure. Current frequencies do not determine the scope of coverage.

| Category | Units | Share of remaining failures | Distribution by corpus |
|---|---:|---:|---|
| closure_version_conflict | 4 | 0.0404% | DAppSCAN:3, SOChecker:1 |
| codegen_only | 43 | 0.4339% | DAppSCAN:27, Trace_on_chain:1, Trace_repo:15 |
| compiler_exception | 0 | 0.0000% | Not observed |
| declaration_error | 0 | 0.0000% | Not observed |
| docstring_error | 0 | 0.0000% | Not observed |
| duplicate_definition | 26 | 0.2623% | DAppSCAN:12, SOChecker:14 |
| encoding | 0 | 0.0000% | Not observed |
| fatal_error | 0 | 0.0000% | Not observed |
| internal_compiler_error | 5 | 0.0504% | DAppSCAN:5 |
| io_error | 28 | 0.2825% | DAppSCAN:25, Trace_repo:3 |
| json_error | 0 | 0.0000% | Not observed |
| missing_base_contract | 13 | 0.1312% | DAppSCAN:2, SOChecker:11 |
| missing_relative_file | 415 | 4.1873% | DAppSCAN:373, SOChecker:11, Trace_repo:31 |
| multiple_license_or_pragma | 8 | 0.0807% | DAppSCAN:8 |
| other | 199 | 2.0079% | DAppSCAN:15, SOChecker:180, Trace_CVEs:1, Trace_repo:3 |
| parser_error_other | 892 | 9.0001% | DAppSCAN:78, MANDO:3, SOChecker:379, Trace_on_chain:432 |
| pragma_missing_semicolon_candidate | 0 | 0.0000% | Not observed |
| slither_incomplete | 24 | 0.2422% | DAppSCAN:14, MANDO:3, Trace_repo:7 |
| slither_no_timeout | 0 | 0.0000% | Not observed |
| syntax_error | 17 | 0.1715% | DAppSCAN:5, SOChecker:12 |
| type_error_other | 25 | 0.2522% | DAppSCAN:9, SOChecker:14, Trace_CVEs:1, Trace_repo:1 |
| unbalanced_structure | 84 | 0.8475% | DAppSCAN:5, SOChecker:78, Trace_on_chain:1 |
| undeclared_identifier | 157 | 1.5841% | DAppSCAN:12, MANDO:3, SOChecker:142 |
| unimplemented_feature | 0 | 0.0000% | Not observed |
| unresolved_package_import | 8450 | 85.2588% | DAppSCAN:7450, SOChecker:20, Trace_repo:980 |
| unsupported_disjunction | 1 | 0.0101% | DAppSCAN:1 |
| unsupported_expression | 92 | 0.9283% | DAppSCAN:18, SOChecker:73, Trace_on_chain:1 |
| unterminated_pragma | 1 | 0.0101% | SOChecker:1 |
| warning | 0 | 0.0000% | Not observed |


The other_template_unit_counts field lists all 23 normalized templates for other, with example SHA digests. Package names and complete import paths are summarized in unresolved_packages/unresolved_import_paths. Counting each import location once per unit, the leading packages included @openzeppelin/contracts with 14906 occurrences, @0x/contracts-utils with 3092 and openzeppelin-solidity with 2972. For relative imports, 934 locations had no same-name candidate, 393 had a unique candidate and 230 had multiple candidates. These figures count import locations rather than failed units. A separate view counting each physical source location once across overlapping entry-point closures appears in distinct_source_import_statistics. The two measures are kept separate. Package and path identities for diagnostics located in individual files were recovered exclusively from saved, SHA-verified source code. No additional compilation took place, no previous results changed and 0 identities were missing.

### D6 routing, CP4 operators and remaining limitations

The final d6_cp4_final inventory retains all 29 categories, 125 breaking changes and 10 zero-frequency categories. Rule and agent routes, edit levels, automated D3/D7 verification and CP4 corruption operators follow the established inventory validated against official materials and handwritten prerequisite checks. Only frequencies and implementation priorities were updated. Candidates remain eligible even if absent from the corpus. The inventory specifies operators for all categories that can be constructed by deleting or modifying content in a compilable base satisfying D3. For warnings alone, runtime semantics, invocation inputs and tool crashes that cannot generally be induced, the inventory explains why a source operator cannot legitimately be specified. This inventory serves as input to CP4. The CP4 benchmark has yet to run.

The previous handwritten prerequisite evidence remains unchanged. Across 92 versions, the diagnostic format changed at 0.6.0. Duplicate contract definitions were rejected in 92/92 cases, whereas identical pragmas did not by themselves cause failure. Repeated SPDX identifiers were rejected starting with 0.8.8. Equivalent forms of 0.4.x tuple calls are listed only as CP6 candidates. AST-only output did not allow native Slither to bypass the observed codegen failure. The via-ir+optimizer combination in 0.8.38 passed the handwritten probe. These earlier checks were neither repeated nor overwritten.

Remaining substantive limitations include disjunctive pragmas, Slither subprocess timeouts and incomplete coverage of expressions, nested types and IR semantics by binding checks. The D19 lower bound remains 0.4.12. The 6 cases whose original ranges allow 0.4.11 but exclude 0.4.12 are listed separately without automatically extending support. The module continues to target arbitrary future contracts. The corpus serves only for evaluation. This checkpoint did not implement dependency recovery, structural completion, tuple rewriting or LLM agents.

### Tests, resources and delivery

| Verification | Result | Wrapper time (s) |
|---|---|---:|
| Path probes across four versions | 12 passed, 27 deselected | 5.097138 |
| Full CompileRepair suite in production | 731 passed, 6 skipped | 72.332530 |
| Full CompileRepair suite in mando | 271 passed, 466 skipped | 20.864750 |
| Full DFGv2 regression in mando | 2653 passed, 9 existing warnings | 156.669927 |
| Read-only final aggregation | rc0, no compiler invocations | 31.164432 |

All tests used -B -m pytest -q -p no:cacheprovider and a fresh basetemp. The receipts contain the full commands, environments and exit codes. Targeted probes additionally used -x. The runtime_acceptance check verified 103 distinct executions, no regressions among 79 earlier successes, unchanged candidates and inputs, and preserved provenance for 30,968 original records. CP3 experimental and regression acceptance checks passed. The final preservation audit, doc_check and commit identity will be recorded in a subsequent addendum. The completed experiments cannot substitute for the outstanding document checks.

Production changes in this stage were confined to project.py. The original Slither installation, global solc, DFG and previous artifacts remained unchanged. Cost was USD 0. No downloads, installations, LLM calls, HGT runs or GPU lock operations occurred. The original corpus remained read-only. The repository stores only paths, hashes and diagnostic evidence. Raw run materials reside outside the repository. After all delivery checks pass, commit locally without an automatic push, then hand off for independent review.

Final statistics SHA256 for this batch was afd39e142a5b7418e1cd52dacf53eb94df9f5f5fdf6867249cbdeda99e8e70ae. D6/CP4 inventory SHA256 was da3377a309b418eb7926617b5fec454b28ae2eefdbbf5e7b4ae5d0710dcbf220.


Final delivery verification addendum, 2026-11-18 (modified by Codex). The frozen_audit check passed. The 28,908 protected tracked files, 25,828 previously sealed files, 905 protected members of the previous checkpoint, 29,611 external corpus files and 10 official documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and native Slither parser SHA were preserved. These sets may overlap and should not be summed to obtain a total file count. All historical documents were retained. Production still comprises 16 modules. Python 3.7 syntax checks and whitespace checks on the tracked diff and new batch files passed without additional exemptions.

The doc_check_v1 check passed for six main documents and five snapshots of the original text, totaling 11 files. The doc_check_v2 check reexamines the final bytes after this addendum and the current status update. A passing receipt binding each document's SHA is a prerequisite for committing. The evidence_seal and delivery_inventory files seal the new evidence, and acceptance_status summarizes the final criteria. Full regression and preservation checks passed. Subsequent work was confined to delivery records, with no further experiments or production changes.

Local CP3 implementation and acceptance are complete. Independent review follows. Only a local commit on compile-repair was made. The authoritative commit ID is recorded in the CP3 commit containing this entry and the external delivery_commit_receipt. This stage did not push changes, implement CP4 or add repair rules. All parameter corrections and all 103 approved items were implemented. No additional execution requests await approval. The known tool and version limitations remain as documented in this report.


## CP3.1 primary causes, input wrapping, project graphs and pragma regression (2026-11-21, modified by Codex)

The baseline was `compile-repair@61c94e00`, and the task followed PROMPTS r2.14 §4.5b. Of 31,307 original units, 31,071 entered the formal statistics and 236 were non-Solidity inputs. CP3.1 verified the SHA digests of previous results and inputs, reproduced the complete previous table of categories appearing in any candidate, then replaced 510 entries in a new batch. The other 30,561 entries retained their original result provenance. Ultimately 21,223 units passed compilation and Slither verification, leaving 9,848 unrepaired. This represented 63 additional successes over CP3.

| Corpus | Valid units | Successful | Unrepaired |
|---|---:|---:|---:|
| DAppSCAN | 21457 | 13594 | 7863 |
| Trace_CVEs | 15 | 14 | 1 |
| Trace_on_chain | 5000 | 4565 | 435 |
| Trace_repo | 3092 | 2066 | 1026 |
| SOChecker | 661 | 141 | 520 |
| MANDO | 846 | 843 | 3 |

### Acceptance and observed results

1. Primary attribution prioritizes records from input formatting, version planning or project assembly. If a candidate compiles successfully, only its Slither-side cause is used. If no candidate compiles, the procedure intersects the category sets across versions and assigns `version_dependent` when the intersection is empty. Each of the three known MANDO failures has `slither_incomplete` as its sole primary cause. Synthetic record tests cover each rule. See `unit_attributions.jsonl.gz` for individual provenance.
2. Before planning, the formal entry point uses JSON parsing to recognize standard input, double-brace wrappers and top-level multisource mappings. It records source names, counts and settings keys. Individual checks of all 31,307 original inputs identified 410 matches in Trace on-chain and 0 in each of the other five groups. All 410 previously belonged to `parser_error_other` and now explicitly receive `standard_json_input`, with 0 tool invocations in the formal run. The prerequisite probe selected the known cp3_23864 case and two others ordered by input SHA, then unpacked them outside the repository. The first case's 20 source files built successfully under 0.8.24 and 0.8.38. The other two also built successfully under the selected 0.8.38. See `wrapper_premises.json` for D3, graph acceptance and parameters for all four invocations. CP5 is responsible for formal unpacking and settings mapping.
3. D21 counts names of contract, interface and library definitions in the AST alongside the original D3 and variable binding evidence. In alias_cast probes for three versions (0.8.0, 0.8.24, 0.8.38) and the original cp3_alias, D3 remained true with 0 variable checks. Graphs were rejected for `duplicate_contract_names`, and graph.json was never written to disk. The cp3_alias_calls case still detected incorrect native binding. Of 24,549 project units, 15,642 had previous definition counts specific to the unit. Each of the remaining 8,907 received one AST-only invocation. Combining these results with existing definition evidence for matching content SHA digests allowed assessment of 18,389 units. Duplicate names were confirmed in 12, with 0 prior successes. Complete definition sets remained unknown for 6,160 units, all previously unrepaired, including 6,039 with missing imports. All 12 rechecked units remained unrepaired. Production graphs use the AST of the actual compilation unit. Reuse of evidence across observations applies only to historical corpus statistics.
4. Among 7,544 combinations of 92 versions × 82 handwritten pragmas, 3,598 were accepted, 3,586 were rejected for version incompatibility and 360 were rejected because older parsers did not support the syntax. All interval membership checks agreed. For example, `0.x` yields a syntax error in 0.4.x, `0.*` parses throughout the supported range and `^0` is accepted from 0.5.14 onward. All 137,792 occurrences of previously evaluable expressions yielded equivalent results. Another 230 previously rejected occurrences were recorded. Coverage spanned the corpus, closures and 79 fixtures. Caching by source SHA yielded 350 distinct masked expressions. Across 846 MANDO inputs, all 1,692 ascending and descending plans matched field by field. Of 92 previous `unsupported_expression` units, 88 are now evaluable. Of these, 63 succeeded and 25 were classified by their actual failure causes. The remaining 4 are still unsupported.
5. The production regression ran in ascending order with the original v5 input sequence and CLI arguments. Status, causes, settings, flags, version selection and inputs were checked individually. All 846/846 matched. All 843/843 graph.json files matched v5 byte for byte. The remaining 3 were known Slither-side failures. The CLI returned 2, and the outer procedure verified the identities of the failed cases and the absence of their graphs. The final receipt is `mando_regression_final.json`.
6. The formal replacements comprised three disjoint groups of 410 wrappers, 88 pragmas and 12 compilation units with confirmed duplicate names. This batch ran 1,050 solc and 63 Slither invocations, recording old and new results individually. Both tables use the same denominator of 9,848 failures. Each category counts once per unit, and multiple categories may co-occur. The D6 and CP4 inventories retain 30 categories and 125 breaking changes and add an operator that wraps a compilable project. Primary-cause frequency determines implementation order only. The version-dependent bucket remains outside the taxonomy. Other implementation work is deferred to later checkpoints.

Examples below show the first 12 hexadecimal digits of each entry file's SHA256. The two tables in this batch's failure_summary.json provide complete SHA digests, unit IDs, corpora, result paths and result SHA digests. Unobserved categories display 0.

### Primary causes for D6 prioritization

| Category | Units | Share of unrepaired units | Units by corpus | SHA256 examples |
|---|---:|---:|---|---|
| unresolved_package_import | 8454 | 85.84% | DAppSCAN 7450, SOChecker 24, Trace_repo 980 | 0012f44e4922, 001ecd2ed100, 00339bccbd16 |
| missing_relative_file | 412 | 4.18% | DAppSCAN 373, SOChecker 8, Trace_repo 31 | 00bff7de84ca, 0188bbd59c0d, 02c34131516c |
| standard_json_input | 410 | 4.16% | Trace_on_chain 410 | 00eff580610f, 010cb6d5735a, 01b7db668edd |
| parser_error_other | 279 | 2.83% | DAppSCAN 77, SOChecker 180, Trace_on_chain 22 | 003d520e682b, 02a12acb7f10, 035289f6a276 |
| version_dependent | 221 | 2.24% | DAppSCAN 10, SOChecker 211 | 00230fa53244, 0113a63861cb, 014f555ccd83 |
| unbalanced_structure | 56 | 0.57% | DAppSCAN 5, SOChecker 50, Trace_on_chain 1 | 00c2c8bda1c5, 017067cfe41c, 159db6c0d65e |
| codegen_only | 39 | 0.40% | DAppSCAN 23, Trace_on_chain 1, Trace_repo 15 | 110e45856bfb, 372c3f6e62ea, 382f91cab895 |
| other | 36 | 0.37% | DAppSCAN 8, SOChecker 24, Trace_CVEs 1, Trace_repo 3 | 05ba0fca36de, 0f87aee0656f, 164445483e8d |
| io_error | 28 | 0.28% | DAppSCAN 25, Trace_repo 3 | 06cf16670f0c, 0d719113fbf9, 1224792e6eca |
| undeclared_identifier | 25 | 0.25% | DAppSCAN 11, SOChecker 14 | 11420a30cb75, 1a908011a327, 2d5c1b61eb79 |
| slither_incomplete | 24 | 0.24% | DAppSCAN 14, MANDO 3, Trace_repo 7 | 0e6268505838, 468e0bf260a5, 4da99768f17a |
| duplicate_definition | 19 | 0.19% | DAppSCAN 10, SOChecker 9 | 135024035e17, 27865fc413d2, 2c71085a2a86 |
| multiple_license_or_pragma | 8 | 0.08% | DAppSCAN 8 | 0a7d9b4158d7, 2a9a04776730, 33c4146f954a |
| type_error_other | 6 | 0.06% | DAppSCAN 3, SOChecker 1, Trace_CVEs 1, Trace_repo 1 | 05ba0fca36de, 14b294d583a0, 48e0a8577662 |
| closure_version_conflict | 4 | 0.04% | DAppSCAN 3, SOChecker 1 | 05ba0fca36de, 0bbda4db0ee8, 38049bf30972 |
| unsupported_expression | 4 | 0.04% | SOChecker 3, Trace_on_chain 1 | 1f1340dbb049, 3d171708f892, 54f0effbc30a |
| missing_base_contract | 2 | 0.02% | DAppSCAN 1, SOChecker 1 | 2f4d95b40a40, d9b8704c67e9 |
| unsupported_disjunction | 1 | 0.01% | DAppSCAN 1 | 4881d540505e |
| unterminated_pragma | 1 | 0.01% | SOChecker 1 | 9c106278ed59 |
| compiler_exception | 0 | 0.00% | — | — |
| declaration_error | 0 | 0.00% | — | — |
| docstring_error | 0 | 0.00% | — | — |
| encoding | 0 | 0.00% | — | — |
| fatal_error | 0 | 0.00% | — | — |
| internal_compiler_error | 0 | 0.00% | — | — |
| json_error | 0 | 0.00% | — | — |
| pragma_missing_semicolon_candidate | 0 | 0.00% | — | — |
| slither_no_timeout | 0 | 0.00% | — | — |
| syntax_error | 0 | 0.00% | — | — |
| unimplemented_feature | 0 | 0.00% | — | — |
| warning | 0 | 0.00% | — | — |

### Categories observed in any candidate, retaining diagnostics across versions

| Category | Units | Share of unrepaired units | Units by corpus | SHA256 examples |
|---|---:|---:|---|---|
| unresolved_package_import | 8457 | 85.88% | DAppSCAN 7450, SOChecker 27, Trace_repo 980 | 0012f44e4922, 001ecd2ed100, 00339bccbd16 |
| parser_error_other | 490 | 4.98% | DAppSCAN 78, MANDO 3, SOChecker 387, Trace_on_chain 22 | 00230fa53244, 003d520e682b, 0113a63861cb |
| missing_relative_file | 415 | 4.21% | DAppSCAN 373, SOChecker 11, Trace_repo 31 | 00bff7de84ca, 0188bbd59c0d, 02c34131516c |
| standard_json_input | 410 | 4.16% | Trace_on_chain 410 | 00eff580610f, 010cb6d5735a, 01b7db668edd |
| other | 202 | 2.05% | DAppSCAN 15, SOChecker 183, Trace_CVEs 1, Trace_repo 3 | 00230fa53244, 0113a63861cb, 014f555ccd83 |
| undeclared_identifier | 160 | 1.62% | DAppSCAN 12, MANDO 3, SOChecker 145 | 00230fa53244, 014f555ccd83, 043ec1439ed0 |
| unbalanced_structure | 86 | 0.87% | DAppSCAN 5, SOChecker 80, Trace_on_chain 1 | 00c2c8bda1c5, 017067cfe41c, 0ef30927f8fe |
| codegen_only | 43 | 0.44% | DAppSCAN 27, Trace_on_chain 1, Trace_repo 15 | 0b5e6c5833e4, 110e45856bfb, 2a535cea3921 |
| duplicate_definition | 29 | 0.29% | DAppSCAN 12, SOChecker 17 | 0add867157f3, 0e0f218e9558, 135024035e17 |
| io_error | 28 | 0.28% | DAppSCAN 25, Trace_repo 3 | 06cf16670f0c, 0d719113fbf9, 1224792e6eca |
| type_error_other | 25 | 0.25% | DAppSCAN 9, SOChecker 14, Trace_CVEs 1, Trace_repo 1 | 05ba0fca36de, 0e0f218e9558, 14b294d583a0 |
| slither_incomplete | 24 | 0.24% | DAppSCAN 14, MANDO 3, Trace_repo 7 | 0e6268505838, 468e0bf260a5, 4da99768f17a |
| syntax_error | 17 | 0.17% | DAppSCAN 5, SOChecker 12 | 097b49fae241, 0b5e6c5833e4, 11420a30cb75 |
| missing_base_contract | 13 | 0.13% | DAppSCAN 2, SOChecker 11 | 097b49fae241, 24db0472ca88, 2856c2597c28 |
| multiple_license_or_pragma | 8 | 0.08% | DAppSCAN 8 | 0a7d9b4158d7, 2a9a04776730, 33c4146f954a |
| internal_compiler_error | 5 | 0.05% | DAppSCAN 5 | 5b97cf0d388d, 7fe16b5211e2, 928f6a956657 |
| closure_version_conflict | 4 | 0.04% | DAppSCAN 3, SOChecker 1 | 05ba0fca36de, 0bbda4db0ee8, 38049bf30972 |
| unsupported_expression | 4 | 0.04% | SOChecker 3, Trace_on_chain 1 | 1f1340dbb049, 3d171708f892, 54f0effbc30a |
| unsupported_disjunction | 1 | 0.01% | DAppSCAN 1 | 4881d540505e |
| unterminated_pragma | 1 | 0.01% | SOChecker 1 | 9c106278ed59 |
| compiler_exception | 0 | 0.00% | — | — |
| declaration_error | 0 | 0.00% | — | — |
| docstring_error | 0 | 0.00% | — | — |
| encoding | 0 | 0.00% | — | — |
| fatal_error | 0 | 0.00% | — | — |
| json_error | 0 | 0.00% | — | — |
| pragma_missing_semicolon_candidate | 0 | 0.00% | — | — |
| slither_no_timeout | 0 | 0.00% | — | — |
| unimplemented_feature | 0 | 0.00% | — | — |
| warning | 0 | 0.00% | — | — |

### Version differences in version_dependent cases

There were 221 cases in total. The table below groups failed units by their complete sequence of candidate versions and shows the three most frequent combinations. The full list of the ten most frequent combinations and the unit counts for each version combination appear in failure_summary.json.

| Units | Versions and corresponding diagnostic categories |
|---:|---|
| 113 | 0.4.12 to 0.7.0 (parser_error_other), 0.7.1 to 0.8.38 (other, undeclared_identifier) |
| 23 | 0.4.12 to 0.7.0 (parser_error_other), 0.7.1 to 0.8.38 (other) |
| 14 | 0.4.12 to 0.7.3 (parser_error_other), 0.7.4 to 0.8.38 (unbalanced_structure) |

### Implementation, testing, and delivery

| Production file | Lines changed by function or at module scope (additions / deletions) |
|---|---|
| toolchain/project.py | module +3/−0, standard_json_input +23/−0, reject_constant +2/−0, source_map +4/−0 |
| toolchain/slither.py | contract_coverage +5/−9, _ast_contract_names +5/−0, module +2/−0, run_slither +15/−1 |
| rules/environment.py | _expression_interval +42/−17 |
| pipeline.py | module +1/−1, repair_unit +6/−0 |
| evaluation/report.py | classify_record +9/−2, module +4/−0, primary_causes +27/−0, aggregate_attributions +19/−0, table +5/−0 |

There were 16 production modules in total. The full test suite yielded 758 passes and 6 skips in production, 295 passes and 469 skips in mando, and 2,653 passes and 9 pre-existing warnings in DFG v2. Tests ran on the CPU using `python -B -m pytest -q -p no:cacheprovider`, with -x and a new basetemp also specified for this run. The first module test run revealed that a legacy assertion required rejection of `0.5`. The tests now assert both the legacy behavior and the new interval explicitly required by CP3.1. Results from both runs have been retained. See scope_audit.json for verification of the earlier artifacts, toolchain, and corpora.

The user approved D21 and separate reporting of syntax rejections and cases with insufficient AST information. Insufficient AST information permits only a lower bound on the total number of projects with name collisions. D21 also rejects some graphs for projects with name collisions even when the bindings are correct. The original failures, prerequisite probes, and both MANDO byte comparisons have been retained separately. The final receipts are authoritative for the production results. The cost was USD 0. No LLM was downloaded, installed, or invoked. See CHANGE_LOG §37 and the batch README for the handover record. The commit and subsequent independent review are documented separately.


## CP3.2 Production input language classification, wrapper boundaries, and version-specific blockers (2026-11-22, edited by Codex)

### Implementation and user decisions

After synchronizing r2.15 at `compile-repair@992bec09`, we first applied the original lexical rules to all 31,307 raw entry points in accordance with §4.1, §4.5c, and the CP3.1 independent review record. The original manifest contained 22,065 distinct content SHA hashes. We verified the SHA hash of each entry point once and retained duplicate content in the per-unit rows. The initial rules classified 103 previously valid inputs as non-Solidity, including 79 from DAppSCAN, 23 from Trace on-chain, and 1 from Trace repo. All 236 previous SOChecker exclusions matched field by field, and all 846 MANDO inputs showed positive evidence of Solidity.

The mandatory criterion initially failed. The rule recognized only 21,215/21,223 previously successful units. The 8 misclassified inputs comprised 3 empty files, 4 files containing only comments, and 1 file containing only a top-level struct definition. For all of these inputs, the earlier manifest recorded a solc exit code of 0 and true values for both D3(a)/(b). Individual checks confirmed that all graphs had zero nodes. The top-level struct example was `cp3_00741`, with SHA256 `ef32a6f4399e6cda3948f2584258b688cd4ec7b26f236937b2831ce966da16da`. The historical SOChecker exclusions also included a whitespace-only snippet. The original rule reported a lack of declaration evidence for three separate handwritten files containing `struct`, `enum`, and `error`, respectively. See the batch files `input_gate.json` and `decision_request.json` for the original decision on each input, earlier tool receipts, and language indicators.

We paused before modifying production code and consulted the user. On 2026-11-22, the user stated, “I approve the three-state classification and both the old and new counting conventions.” The authorization and request SHA are recorded in `authorization.json`. The new criterion requires the pipeline to admit all previously successful units. Only inputs clearly identified as another language are excluded. Inputs of undetermined language undergo normal version selection and compilation. For previously excluded inputs now admitted, this round records only their untested status.

- `solidity_snippet_evidence` moved unchanged to `toolchain/project.py`. The SHA256 of the function text is `569b75cc5964c7ad30eec2eb4ce75952c52ce153b603fff4e61c9265c4fbee94`. `evaluation/survey.py` imports it from its new location. The three states are `solidity`, `non_solidity`, and `unknown`. Positive evidence of a language other than Solidity includes an explicit declaration of another language in JSON, a Vyper version directive, or the joint occurrence of Vyper decorators, function declarations, and type declarations. Line markers used for identification must occur outside comments and strings. If syntactic evidence is insufficient, the state remains unknown.
- Wrapper detection takes precedence and shares the result of a single strict JSON parse. A UTF-8 BOM may precede an ordinary or double-brace wrapper. When the declared language is Solidity and `sources` is a mapping, entries lacking a string-valued `content` field still belong to the wrapper. Both `content_missing=true` and `missing_source_count` are recorded in full. Processing stops at metadata extraction. Unwrapping is deferred to CP5.
- `pipeline.repair_unit` records the language state and supporting evidence in `inputs[0].language_evidence` for the entry point. Excluded inputs are recorded with `stage=input_format` and `reason=non_solidity_input`, an empty plan, and empty tool logs. Inputs of undetermined language retain their provenance and enter the existing candidate loop.
- `evaluation/report.py` recognizes both input-stage causes and calculates both proportions using observed failures. For `version_dependent`, the only addition is the intersection of diagnostic categories across candidates that can parse the input. The D6 classification table adds an out-of-scope category with level `none`. The table contains 31 categories and retains the original 125 change entries.

### Acceptance checks on real inputs and comparison with the previous counting convention

| Check | Expected | Observed |
|---|---|---|
| Previously successful units | Admit all 21,223 after approval | 21,223/21,223, including 8 of undetermined language |
| MANDO | Positive evidence of Solidity for all 846 | 846/846, with individually inspectable classifications and no compilation reruns |
| Previous SOChecker exclusions | Retain all 236 under the previous convention | 236/236 matched the original rule evidence, all untested under the new convention |
| Vyper inputs identified in review | Exclude all 22 based on input format | 22/22, plus 1 input previously attributed primarily to unbalanced structure |
| Wrappers and boundary cases | Recognize both new boundary cases and maintain compatibility with all other examples | Of 12 handwritten review scenarios, 2 changed as required and 10 reproduced previous results. All original positive and negative module tests passed. The 20 sources and the settings keys matched in the real Trace example |
| All wrappers | Report individual additions and losses | All 410 previous cases detected, 0 added and 0 lost, all from Trace on-chain |
| Archiving and provenance | Replace existing results only where input classification changed | 23 new input-stage receipts and 31,048 existing results reused. Verified 31,071 previous manifest files totaling 642,763,760 bytes |
| Version attribution | Retain primary causes and report blockers separately for versions that can parse the input | Rechecked 221/221 version groupings and intersections against earlier tool diagnostics. Full classification invoked solc and Slither 0 times each |

Of all 31,307 inputs, 31,284 were admitted. Historical measurements were available for 31,048 inputs, of which 21,223 succeeded and 9,825 remained unrepaired. Another 23 were clearly non-Solidity, and 236 were untested. Under the original CP3.1 convention, 31,071 inputs were valid, 21,223 succeeded, 9,848 remained unrepaired, and 236 were excluded. Changes at this step reflect input classification. In the table below, “Undetermined” denotes a language state that can overlap with success, failure, or untested status.

| Corpus | Raw inputs | Solidity | Undetermined | Non-Solidity | Observed successes | Observed failures | Untested |
|---|---:|---:|---:|---:|---:|---:|---:|
| DAppSCAN | 21457 | 21378 | 79 | 0 | 13594 | 7863 | 0 |
| Trace_CVEs | 15 | 15 | 0 | 0 | 14 | 1 | 0 |
| Trace_on_chain | 5000 | 4977 | 0 | 23 | 4565 | 412 | 0 |
| Trace_repo | 3092 | 3091 | 1 | 0 | 2066 | 1026 | 0 |
| SOChecker | 897 | 661 | 236 | 0 | 141 | 520 | 236 |
| MANDO | 846 | 846 | 0 | 0 | 843 | 3 | 0 |
| Total | 31,307 | 30,968 | 316 | 23 | 21,223 | 9,825 | 236 |

The table draws on `language_acceptance.json`, `failure_summary.json`, and `unmeasured.jsonl.gz`. All MANDO classifications can be retrieved by filtering `language_classifications.jsonl.gz` for `corpus=MANDO`. All 23 newly excluded inputs came from Trace on-chain. The previous primary cause was `parser_error_other` for 22 and `unbalanced_structure` for 1. Of the 23, the JSON language field identified 5, Vyper version directives identified 17, and the combination of decorators, functions, and declarations identified 1.

| Example input | Evidence | Previous primary cause | Entry point SHA256 |
|---|---|---|---|
| cp3_21601 | JSON declares Vyper | parser_error_other | `c94ee551a48290014c08f90465ec6b21967a3125f7404b1941ec589e95e74e9a` |
| cp3_22065 | No version comment, Vyper functions and declarations present | parser_error_other | `f55b932251808bea019a254cec3d95e82d7a5e86a4283b645dfbc94b0a44e4af` |
| cp3_25855 | Vyper version directive on the first line | unbalanced_structure | `5d40986c3a1dd9125adfec96b4aec8a7336eb319d3c4cdde3e55bb1096c11461` |

### Primary causes, occurrences in any candidate, and D6

Each entry in the table below counts units. A unit may belong to multiple categories. The previous denominator was 9,848 and the new denominator is 9,825. The primary-cause breakdown includes `version_dependent` as an additional reporting category. The table of out-of-scope inputs accounts for the 23 cases of `non_solidity_input`. See `failure_summary.json` and `non_solidity.json` for category proportions, counts by corpus, and examples with paths to previous results.

| Category | Previous primary cause | New primary cause | Previous, any candidate | New, any candidate |
|---|---:|---:|---:|---:|
| `unresolved_package_import` | 8454 | 8454 | 8457 | 8457 |
| `missing_relative_file` | 412 | 412 | 415 | 415 |
| `standard_json_input` | 410 | 410 | 410 | 410 |
| `parser_error_other` | 279 | 257 | 490 | 468 |
| `version_dependent` | 221 | 221 | — | — |
| `unbalanced_structure` | 56 | 55 | 86 | 85 |
| `codegen_only` | 39 | 39 | 43 | 43 |
| `other` | 36 | 36 | 202 | 202 |
| `io_error` | 28 | 28 | 28 | 28 |
| `undeclared_identifier` | 25 | 25 | 160 | 160 |
| `slither_incomplete` | 24 | 24 | 24 | 24 |
| `duplicate_definition` | 19 | 19 | 29 | 29 |
| `multiple_license_or_pragma` | 8 | 8 | 8 | 8 |
| `type_error_other` | 6 | 6 | 25 | 25 |
| `closure_version_conflict` | 4 | 4 | 4 | 4 |
| `unsupported_expression` | 4 | 4 | 4 | 4 |
| `missing_base_contract` | 2 | 2 | 13 | 13 |
| `unsupported_disjunction` | 1 | 1 | 1 | 1 |
| `unterminated_pragma` | 1 | 1 | 1 | 1 |
| `syntax_error` | 0 | 0 | 17 | 17 |
| `internal_compiler_error` | 0 | 0 | 5 | 5 |
| `compiler_exception` | 0 | 0 | 0 | 0 |
| `declaration_error` | 0 | 0 | 0 | 0 |
| `docstring_error` | 0 | 0 | 0 | 0 |
| `encoding` | 0 | 0 | 0 | 0 |
| `fatal_error` | 0 | 0 | 0 | 0 |
| `json_error` | 0 | 0 | 0 | 0 |
| `non_solidity_input` | — | 0 | — | 0 |
| `pragma_missing_semicolon_candidate` | 0 | 0 | 0 | 0 |
| `slither_no_timeout` | 0 | 0 | 0 | 0 |
| `unimplemented_feature` | 0 | 0 | 0 | 0 |
| `warning` | 0 | 0 | 0 | 0 |

D6 reranks existing in-scope repair categories by primary cause. The leading categories are missing package dependencies with 8,454 cases (86.05%), missing relative files with 412, standard JSON wrappers with 410, and other parser errors with 257. See `d6_cp4_final.json` for the full ranking and zero-frequency categories. Frequencies guide implementation order. The scope of the tool takes future inputs into account.

### Blockers in versions that can parse the input

For each `version_dependent` unit, we excluded candidates with `parser_error_other` or `unbalanced_structure` and took the intersection of the diagnostic categories across the remaining versions. Of the 221 units, 211 came from SOChecker and 10 from DAppSCAN. At least one common blocker occurred in 183 units. Of the 38 recorded as `none`, 25 had no candidate capable of parsing the input and 13 had an empty intersection across candidates that could parse it. Counts in the following table may overlap. See `version_blockers.json` for full example SHA hashes and diagnostic provenance.

| Blocker | Units | Corpus | Example unit |
|---|---:|---|---|
| `other` | 157 | SOChecker 157 | cp3_29569 |
| `undeclared_identifier` | 124 | SOChecker 124 | cp3_29569 |
| `none` | 38 | DAppSCAN 10, SOChecker 28 | cp3_01003 |
| `missing_base_contract` | 9 | SOChecker 9 | cp3_29629 |
| `duplicate_definition` | 8 | SOChecker 8 | cp3_29642 |
| `type_error_other` | 8 | SOChecker 8 | cp3_29699 |
| `missing_relative_file` | 3 | SOChecker 3 | cp3_29720 |
| `unresolved_package_import` | 3 | SOChecker 3 | cp3_30144 |

The three most frequent complete version combinations all came from SOChecker. The explanations below use the first example in each group and its saved stderr output.

1. **113 units**, exemplified by `cp3_29569`. Versions 0.4.12–0.7.0 require an import or contract definition. Versions 0.7.1–0.8.38 can parse file-level functions and subsequently report a disallowed visibility specifier and an undeclared identifier. The common blockers are `other` and `undeclared_identifier`.
2. **23 units**, exemplified by `cp3_29609`. The change in parsing behavior likewise occurs at 0.7.1. For this example, newer versions report that file-level functions cannot specify visibility. The common blocker is `other`.
3. **14 units**, exemplified by `cp3_29879`. Versions 0.4.12–0.7.3 fall under other parser errors. In this example, the parser expected an opening brace when it encountered `view`. Versions 0.7.4–0.8.38 fall under unbalanced structure. In this example, the parser expected a semicolon when it encountered `=>`. Both groups encounter parsing blockers, leaving no candidates for the intersection and yielding `none`.

### Code size, verification, and next steps

| Production file | Lines changed by function (additions/deletions) |
|---|---|
| evaluation/report.py | `classify_record` +2/−1, `parseable_version_blockers` +9/−0, `module` +2/−0, `aggregate_attributions` +14/−0 |
| evaluation/survey.py | `module` +1/−1, `solidity_snippet_evidence` +0/−25 |
| pipeline.py | `module` +1/−1, `repair_unit` +6/−4 |
| toolchain/project.py | `standard_json_input` +3/−13, `solidity_snippet_evidence` +25/−0, `module` +22/−0, `_reject_json_constant` +2/−0, `_input_json` +9/−0, `reject_constant` +0/−2, `_source_wrapper` +13/−0, `source_map` +0/−4, `missing_count` +3/−0, `_vyper_basis` +14/−0, `input_format_evidence` +22/−0 |

We attributed lines to functions using the Python AST and line-level differences. Module counts include blank lines between functions. Of the 16 production files, 4 changed. We added the test file `tests/test_cp32.py`. The full module suites for both environments and the full DFG suite ran on the CPU. The production suite recorded 796 passes and 6 skips, mando recorded 333 passes and 469 skips, and DFG v2 recorded 2,653 passes and 9 warnings. All 354 DFG code references matched the frozen baseline. See the three `*_tests.json` files for this batch for commands and elapsed times. Tool invocations for corpus classification and test fixtures were counted separately.

The README for batch `artifacts/cp3_2_v1/` provides reproduction commands. Verification details appear in `verification.json`, `doc_check.json`, and `seal.json`. The raw corpora, earlier graphs, and historical artifacts remained read-only. Inputs in other languages may still be admitted if positive evidence is lacking, and compilation outcomes for the 236 untested inputs remain unknown. This step cost USD 0. CP3.2 has been committed locally and submitted for independent review. CP4 will begin after the review.
