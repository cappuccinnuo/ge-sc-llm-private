# EP9 E-B execution record

Under PROMPTS r18, this batch included 60 original-name primary runs and 60 anonymized sensitivity runs. Read-only checks verified 120 G3R, G3R-T and G4R results from EP7/EP8 for reuse. Completion requires `pipeline_complete.json` and its corresponding seal. Missing completion records preclude a claim that training has finished.

The sequence comprises per-fold CPU initialization and checks on actual fold0 data, three CPU regression suites, acceptance, separate plan/seal creation, local registration commit, binding to user authorization, 60 original-name runs, acceptance, 60 anonymized runs, final acceptance, analysis, schema freezing and a local commit. Stop and preserve the current state on any failure.

- Prepare on CPU with `python -B -m scripts.edge_sem.recon.ep9_run prepare`
- Run CPU regression tests with `python -B -m scripts.edge_sem.recon.ep9_run tests`
- Complete an existing preparation with `python -B -m scripts.edge_sem.recon.ep9_run finish-preparation --request scripts/edge_sem/artifacts/ep9_v1/authorization.json`
- Execute the authorized plan with `python -B -m scripts.edge_sem.recon.ep9_run run`
- Check frozen historical boundaries in read-only mode with `python -B -m scripts.edge_sem.recon.ep9_run frozen`

Do not use these commands to restart active or failed batches. Monitor `preparation.log`, `regressions.log`, `pipeline.log` and per-job receipts in the two plan directories. Process records are `preparation_process.json`, `cpu_tests_process.json` and `pipeline_process.json`. Weights and checkpoints remain local. The commit script excludes them from Git and does not push remotely.

The original-name view is the sole primary endpoint. Descriptive anonymized results are excluded from the Holm family. The sealed raw p-value for H1 is read from EP8. H2 uses the maximum p-value from the two registered paired contrasts. The final Holm family consists of H1 and H2. This pilot covers only node-level reentrancy and access control. Final experiments for all seven categories will run separately on a server with sufficient GPU memory. This batch does not trigger them automatically.


## Lossless Git delivery

JSON files of at least 1 MiB are delivered as gzip copies under github_delivery/objects. Original JSON files remain local. The manifest includes original SHA digests, byte counts and restoration commands. Restoration refuses to overwrite differing content. Restore the originals before using a plan/seal that references them. Formal weights and NPZ files remain outside Git. See delivery_revision1/pipeline_process.json for the latest pending scheduling record and cpu_tests_delivery1 for regression results. The original process records and first regression results are retained.
