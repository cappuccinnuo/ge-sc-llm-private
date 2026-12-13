# CP0.1 B | Local production environment and validation (modified by Codex, 2026-11-13)

Work began at commit 897fbd03116040ddbc8d106db1b844624f512091 under PROMPTS r2.4 and explicit user authorization. B passed every original acceptance criterion. A was neither repeated nor revised retrospectively. The adjacent `cp0_1_compilers_v1` directory records the separate halt in C. See Section B of CP0_1_REPORT and Section 11 of CHANGE_LOG.

| Evidence | Contents |
|---|---|
| `authorization.json`, `environment_installation_request.json` | Explicit authorization for this phase and the request replacing 0.9.6. The original request is preserved. |
| `baseline.json`, `frozen_audit.json` | Initial identifiers, documentation offsets and audits of frozen files, previous artifacts, environment and existing compilers |
| `conda_*`, `pip_*`, `environment.json` | Exact packages, official sources, hashes, installation procedure and test logs. The complete version list is in `pip_freeze.txt`. |
| `isolation_adjustment.json` | The user site was disabled only in the new environment. The original resolution state was preserved. |
| `intervals_*`, `interval_equivalence.json` | All 846/846 frozen tree-sitter intervals were identical. |
| `production_comparison.json`, `production_invocations.jsonl` | 846 fixed-version direct solc and Slither runs, 843 D3 passes and 3 specified assertion failures |
| `production_node_facts_v2.jsonl.gz`, `structure_differences.json` | Complete nodes and key5 differences in 435 files. Types and counts matched expectations. |
| `ir_differences.json` | Ordered IR statistics and the first 20 examples. Differences were excluded from failure criteria. |
| `feature_probes_B.json` | SHA digests and lower bounds for the original 19 probes and complete results for 23 applicable combinations |
| `rewrite_manifest.json`, `rewrite/`, `rewrite_*.json` | Node differences before and after rewriting three working copies in two environments. No production rule was added. |
| `pytest_*.json/log`, `development_corrections.json` | B tests, initial regular-expression collection error and successful run after correction |
| `B_acceptance.json` | All prerequisites for C and the corresponding SHA digests, passed at 2026-11-13 07:55:58 EST |
| `*_command.txt` | Source of one-time commands for reviewing execution. These files do not introduce new module entry points. |
| `file_inventory.json`, `final_audit.json`, `doc_check_v*.jsonl`, `seal.json` | File inventory, final checks and sealing for this phase |

The new environment at `/home/zhao/miniconda3/envs/compile-repair-production` used Python 3.10.21, Slither 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4 and tree-sitter 0.20.4. All calls used explicit solc paths, the user site was disabled and network access used the proxy exclusively. Neither `solc-select install` nor `solc-select use` was invoked. The mando environment was retained with regression profile 0.8.0/0.2.4.

The command below is equivalent to the principal command for B. The output directory already exists, and files are written in exclusive mode. Revalidation requires separate approval, changing `out` in the command source to a new batch and verifying the inputs. Do not overwrite the existing batch. The B production tests preceded the compiler installations in C. They cannot establish that all new combinations passed after installation.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
env PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B - < compile_repair/artifacts/cp0_1_env_v1/production_batch_command.txt
~~~

The results establish only compilation, D3 status and archived differences at the specified versions. They do not establish the semantics of all graph edges or transient storage. No training, graph storage, LLM use or out-of-scope installation occurred. The cost was USD 0. The pytest temporary tree and runtime_downloads were excluded from the commit. The committed extracts and formal logs suffice to verify the reported figures.

**Final archival note.** The initial sealing snapshot remains in `seal.json`. After the final staging check was added, `seal_v2.json` became the authoritative file list and checksum record. Three whitespace warnings in the raw Slither stderr were retained without trimming. See `cp0_1_env_v1/final_staging_audit.json` for the scope of the checks and the original diagnostics. The complete list of committed files is in `file_inventory_v2.json`.
