# CP1 development, testing and frozen-file evidence (modified by Codex)

Work began on 2026-11-14 at d5e84d39 under PROMPTS r2.6 §4.3. See `../../CP1_REPORT.md` and Section 15 of `../../docs/CHANGE_LOG.md` for a full account.

This directory contains `baseline.json`, `implementation_audit.json`, `offline_replay_*.json.gz`, `settings_acceptance.json`, `pytest_*.json`, losslessly compressed logs, process receipts from formal measurements, `cwd_command_inspection.json` and the precommit frozen_audit/doc_check/staging/file_inventory/seal records. The baseline records the prior identities of source files, the environment and global solc. The implementation_audit and case seals identify the new implementation.

`run_checks.py` records complete commands, environment, elapsed times and log hashes. The production and mando modes run the module tests in their respective environments, and dfg runs the frozen DFG suite. The sample and historical modes invoke the two formal measurement scripts in this directory. The `audit_frozen.py` script performs a read-only review of existing files and code references. All outputs use exclusive creation. Failures are never retried automatically. Do not rerun or overwrite an existing batch in this directory.

Production had 546 tests passed / 6 skipped, mando 116 passed / 436 skipped and DFG 2653 passed / 9 warnings. Each offline archive contained 846 records. Ascending and descending selections both matched CP0, and the archive contents were identical across environments. Automatic retries with settings passed 6/6 cases. During archiving, pytest current symlink aliases were identified and excluded. The original results were read without rerunning or changing criteria.

Raw `.log` files and `tmp_pytest_*` remain local. Compressed logs, receipts and required acceptance archives were committed. Reading the gzip files reproduces the original output losslessly and allows verification of log_sha256. The `file_inventory.json` file lists every proposed file for the commit. The three top-level seal hashes are in `seal_hashes.json`. To prevent self-reference, the directory seal excludes itself, the hash index, the commit inventory and the local temporary tree.

The WSL startup interruption during handover documentation and recovery verification are recorded separately in `documentation_interruption.json`. After confirming unchanged SHA digests for four files, the updates were written in batches without duplicate appends or experiment reruns.
