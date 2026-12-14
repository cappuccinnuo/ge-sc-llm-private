# CP3 preflight checks and acquisition request (modified by Codex)

Date 2026-11-17 (America/New_York, EST). This work follows PROMPTS r2.13 §4.1 and §4.5. Initial HEAD was 0d39c3546dbb8d456ef7c2fd5534143dcef92c94. The command pull --ff-only returned Already up to date.

This batch records a checkpoint before acquiring materials for CP3. **CP3 implementation and acceptance remain incomplete.** The status is pending_user_authorization. The file authorization_request.json records a request and cannot serve as an approved authorization.json.

## Proposed acquisition scope pending approval

| Corpus | Pinned commit | Acquisition restricted to | Estimated uncompressed bytes |
|---|---|---|---:|
| DAppSCAN | 66a56619c44770e05c2db600fa6468115ff0dcd5 | DAppSCAN-source/contracts/ | 109,776,516 |
| SOChecker | 5e56d7542ac1f4d81004d05b9375c7042a506b0c | Four JSON files under evaluation/RQ1/ | 3,762,624 |
| Trace | 4260215b5330293db7739d9fadeecf014ef97816 | datasets/ | 122,296,616 |

The total is 235,835,756 bytes (approximately 224.91 MiB). These estimates derive from GitHub Git tree metadata for the pinned commits, as documented in remote_metadata.json. They exclude Git metadata, filesystem blocks and transfer overhead. Actual network traffic was not measured. All three corpora will be stored outside the repository at `/home/zhao/SmartContract/corpora/<name>@<full-commit>`. Acquisition will use the existing Git installation for partial retrieval restricted to the designated directories, or read individual files at the pinned commits. There will be no automatic fallback to downloading entire repositories and no retrieval of missing dependencies or submodules.

The four SOChecker files are gpt-3.5-turbo.json, gpt-4.json, ours+GPT.json and ours.json. Subsequent classification uses only the input field. The reference for verification is the 897 entries in ours.json recorded in cr_pre_v2. The other three files will be checked for agreement among their input sets. Report any discrepancies before proceeding and do not merge or deduplicate the files independently.

The root directory metadata for each of the three pinned commits lists no LICENSE. The cr_pre_v2 record also notes the absence of a repository LICENSE. Individual embedded source files may nevertheless carry separate licenses. The proposed scope, subject to user approval, is limited to local research and read-only classification by compilation. Original corpora will neither be committed nor redistributed.

| Official documentation tag | File paths |
|---|---|
| v0.4.12 | docs/using-the-compiler.rst；docs/layout-of-source-files.rst |
| v0.5.0 | docs/050-breaking-changes.rst |
| v0.6.0 | docs/060-breaking-changes.rst |
| v0.7.0 | docs/070-breaking-changes.rst |
| v0.7.6 | docs/using-the-compiler.rst |
| v0.8.0 | docs/080-breaking-changes.rst |
| v0.8.38 | docs/using-the-compiler.rst；docs/path-resolution.rst；docs/layout-of-source-files.rst |

The 10 documents total 188,817 bytes (approximately 184.39 KiB). They provide references for error types, four sets of breaking changes, imports/remapping, source layout and version boundaries. The file authorization_request.json records the full commit resolved from each tag, file blob SHA1, download URL and storage location outside the repository. File SHA256 digests will be computed after acquisition is approved. The previous ethereum/solidity API returned a migration notice. Verification confirmed that repository id=40892817 corresponds to argotorg/solidity, the same official repository. See remote_metadata.json.

The cost limit is USD 0. This request covers only acquisition of the listed materials. It grants no authorization to install or upgrade software, compilers or dependencies, or to make LLM calls. Upon approval, first record the user's exact words, date, scope and SHA256 of this request in authorization.json for a new execution batch. Then retrieve and verify each file. No such authorization has yet been created.

## Completed and outstanding work

The branch was synchronized, the updated design and handover/review evidence were read, and the repository and designated local locations were checked. Remote repository identity, tree and tag/ref metadata were examined to prepare a reviewable inventory. No external source code or official documentation content was read. The recursive tree for the entire DAppSCAN repository was truncated. The complete contracts subtree was queried instead, and final counts exclude the truncated result.

Metadata checks identified 608 project directories and 21,457 .sol files in DAppSCAN. Trace contained 5,000 on-chain entries, 83 repository-level projects with 3,092 .sol files and 15 CVEs. All matched the directory counts in cr_pre_v2. Source SHA256 digests, SOChecker input counts and distributions of imports and pragmas remain unverified. No taxonomy.json, classifier, project closure implementation or CP3 probe has been created. No corpus classification or repair has been performed.

## Evidence and reproduction

- authorization_request.json records the exact scope, sources, versions, sizes, paths, purposes and cost pending approval.
- remote_metadata.json and local_availability.json summarize remote metadata and local availability within the designated scope. The local check did not scan the entire disk.
- baseline.json and runtime.json identify the files tracked at the outset, 354 DFG references, 14 production files, 96 compiler files and two environments.
- run_checks.py and runner_provenance.json document the evidence collection driver copied from cp2_4_v1. Only the title and temporary directory prefix changed. The driver does not import review scripts.
- `pytest_*.json`, `pytest_*.log.gz`, `test_evidence_*.json.gz` and test_acceptance.json contain receipts from this batch's existing tests. They cannot substitute for acceptance checks of new CP3 functionality.
- verify_preflight.py, frozen_audit.json and `doc_check*` cover integrity checks and checks of five documents.
- evidence_seal.json and delivery_inventory.json provide the content seal and exact delivery inventory for the new batch.

From the repository root, use the appropriate existing environment and run `python -B -m pytest -q -ra -x -p no:cacheprovider` against compile_repair/tests or scripts/DFG/dfg_v2/tests. The `pytest_*.json` records contain the complete argv, separate /tmp basetemp, environment variables and exit codes. Review existing batches by reading receipts only. To rerun the evidence collection driver, use a new output batch and preserve this one.

## Basis for stopping

PROMPTS §4.5, Section 0, states in translation, “When documentation must be downloaded, list the version tags and paths in the authorization request and then stop.” Section 1 likewise requires listing the corpora, repositories, commits, estimated sizes and storage paths before stopping for user authorization. Work dependent on downloads is therefore paused pending authorization for this inventory. Earlier authorization for solc and environment setup has not been extended. The user has yet to specify a duration limit for the CP3 batch run. This request assumes no such limit. If needed, submit a separate execution request supported by a runtime estimate after verifying the materials and completing the required probes.
