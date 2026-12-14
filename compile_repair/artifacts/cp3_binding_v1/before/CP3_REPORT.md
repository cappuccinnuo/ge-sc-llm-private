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
