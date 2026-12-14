# EP8 E-A batch

Original names define the sole primary view. N-anon-s is a preregistered descriptive sensitivity analysis outside the Holm family.

- The original-name batch adds 60 fits and reuses 20 G3R results from EP7.
- The anonymized batch adds 80 fits and may start only after acceptance of the primary batch.
- Both node-level tasks use 10 folds, seed 1 and all 50 P2 epochs. The best checkpoint minimizes inner_val loss. The last checkpoint is secondary.
- Initialization may run in the background on CPU. Formal GPU fits run serially in separate processes under the existing GPU lock.
- The final experiments will use a server with sufficient GPU memory. Current limits apply only to the local machine.

## Status and evidence

decisions.json and protocol_p2/registration.json document choices, separate registration and sealing.
before.json records source files before modification, earlier artifacts and the prefixes of three documents.
baseline_verification/ contains read-only checks of 20 historical G3R runs.
cpu_tests_v1/ contains three complete CPU regression suites. See postfix_tests/ and preparation_revision_v2/targeted_tests.json for subsequent targeted checks.
preparation/ preserves the initial CPU preparation, deliberately stopped for an approved efficiency improvement.
preparation_revision_v2/ contains the original approval and source files before and after revision. Work resumed in preparation_attempt2/.
preparation_index.json is created only after all preparation checks pass. It points to the successful index. Its absence indicates incomplete preparation.
primary/ and sensitivity/ contain separately sealed plans and subsequent execution authorizations. Keep their results separate.
results/ and EP8_REPORT.md are generated only after verifying all 140 new fits and 20 historical results.

## Commands

Run all commands from the repository root in the mando environment with PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and the existing TREE_SITTER_LIB_DIR.

Preparation has already started. Do not repeat this command.

    CUDA_VISIBLE_DEVICES='' python -B -m scripts.edge_sem.recon.ep8_run prepare --root scripts/edge_sem/artifacts/ep8_v1 --preparation-name preparation_attempt2

Seal after preparation completes.

    CUDA_VISIBLE_DEVICES='' python -B -m scripts.edge_sem.recon.ep8_run seal --root scripts/edge_sem/artifacts/ep8_v1

The registration must already be committed. Proceed after CPU verification passes and this batch has an authorization record.

    CUDA_VISIBLE_DEVICES='' python -B -m scripts.edge_sem.recon.ep8_run authorize --root scripts/edge_sem/artifacts/ep8_v1 --registration-commit COMMIT --request-file APPROVAL_JSON
    python -B -m scripts.edge_sem.recon.ep8_run run --root scripts/edge_sem/artifacts/ep8_v1

Read-only verification after completion

    CUDA_VISIBLE_DEVICES='' python -B -m scripts.edge_sem.recon.ep8_run verify --root scripts/edge_sem/artifacts/ep8_v1
    CUDA_VISIBLE_DEVICES='' python -B -m scripts.edge_sem.recon.ep8_run frozen --root scripts/edge_sem/artifacts/ep8_v1

run aggregates automatically. Use analyze for separate aggregation only when the results directory does not exist. Never overwrite existing results. On failure, stop and preserve the current state without automatic retries, configuration reductions or automatic progression to EP9.

Weights remain local and are excluded from ordinary Git text artifacts. The manifest records their SHA digests and identities. No training results are available at this point. CPU preparation alone does not establish completion of formal training.

Start the background continuation once after committing registration and binding the current EP8 request.

    python -B -m scripts.edge_sem.recon.ep8_run finish-preparation --root scripts/edge_sem/artifacts/ep8_v1 --registration-commit COMMIT --request-file APPROVAL_JSON

This entry point waits for preparation to exit, verifies it, seals the plan, records authorization and invokes the original run procedure. Consult followup_started/failure/complete records for status. Do not launch it again.


## EP8 GitHub synchronization snapshot (2026-11-12 06:01 UTC)

All 140 initializations and CPU checks completed. Fast and full assembly matched bitwise across 6 actual task/profile combinations. Separate sealed plans cover 60 original-name primary runs and 80 anonymized sensitivity runs. The primary batch is running in the background. This snapshot contains 11 completed formal fits and 0 anonymized fits. These counts apply only at the snapshot time. EP8 remains incomplete and the final report has yet to be generated.

The snapshot covers committed EP8 implementation files, tests and documentation, the preparation index, initialization identity digests, separate plans and seals, execution authorizations and complete text receipts, predictions, metrics and resource records for the 11 fits. Each receipt/seal, task assignment and SHA digest of every recorded artifact, including local-only weights, was checked. No retraining or runtime changes occurred. Incomplete attempts, active logs and locks are excluded. The pt weights and initialization tensors remain local. See scripts/edge_sem/artifacts/ep8_v1/github_sync_20261112T060127Z.json.

The background process still follows the specified order, verifying the 60 original-name runs before starting the 80 anonymized runs. Failures halt execution without automatic retries. Final experiments will use a server with sufficient GPU memory. Current limitations are local. The model, training settings and batch identity remain unchanged.


## EP8 E-A completion checks (2026-11-13 UTC)

Training and aggregation completed for 60/60 original-name primary runs and 80/80 N-anon-s sensitivity runs. Read-only reuse of 20 original-name G3R results from EP7 brings the total to 160 formal results. Both complete records, pipeline_complete and followup_complete report passed=true. Background processes have exited. The final report was generated on 2026-11-12 at 20:27 UTC. This section supersedes earlier in-progress status while retaining the historical record.

The results use node-level L-audit, 10 folds, seed 1 and all 50 P2 epochs, with best as the primary endpoint and last as secondary. The experiment covers neither contract-level detection nor reproduction under the exact published protocol. Original-name G4R−G3R-T differences in best BF1 were +0.0188 pp for reentrancy and +0.3986 pp for access control. Anonymized differences were +0.3083 pp and +0.1328 pp, respectively. Both mean reentrancy H1 contrasts were positive. The original-name raw H1 p-value was 0.1996767915 and the anonymized descriptive p-value was 0.16015625. Neither supports a significance claim for H1. Holm adjustment awaits H2 from EP9 and excludes anonymized results. Access control did not retain all advantages at last. For anonymized non-SolidiFI reentrancy, G4R pooled best BF1 was 63.1579, below G3R at 72.7273 and G4R-P at 75.0000. High aggregate scores do not resolve difficult cases or establish generalization.

Deliverables include scripts/edge_sem/EP8_REPORT.md and the sealed summary in ep8_v1/results/, with JSON/CSV tables of fold results, means, paired contrasts, zero-difference folds, error changes, pooled confusion matrices, SolidiFI strata and Wilson intervals for precision and recall, lexical rules and two nonlearned edge rules, individual non-SolidiFI nodes, persistent cases and resource usage. The new final review record preserves the completion chain and report SHA. Checks covered 160 receipts and seals, summary tables and the SHA digests of analysis and scoring source files. The CPU check ep8_run frozen succeeded. Frozen source files, historical artifacts, earlier _code_refs and document prefixes remain intact. Records of 340 EdgeSem, 1353 NodeSem and 2653 DFG regression tests and 39 final targeted tests are retained. Closeout added only documentation and verification records without changing training code or repeating fits.

All historical attempts and approved adjustments are preserved. This stage stops at EP8. EP9 does not start automatically and its view selection awaits user confirmation. The final seven-category experiment will use a separate server batch with sufficient GPU memory. Current limits are local. Weights remain local. The completion report and closeout records were committed locally without a new GitHub push.
