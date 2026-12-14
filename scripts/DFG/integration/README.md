# Unified DDG implementation interface v1

Implemented and documented by Codex on 2026-10-21 in the development worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.

This interface combines the existing scalar, state, ordering and control analyses in a verifiable workflow. Starting from **the authors’ original HCG and its verified source code**, it preserves nodes, labels, tokens and CFG/CG edges, adding only projected relations. “Full” denotes integration of the currently supported subset. Comprehensive Solidity data flow analysis remains outside this scope. The interface introduces no variable nodes, interprocedural summaries or reverse DDG.

## Capability profiles

| profile | Output | Relations |
| --- | --- | --- |
| `baseline` | Exact copy of the original fixed HCG | No additional relations |
| `scalar` | Original HCG + scalar def–use links | `DATA_DEF_USE` |
| `full` | Previous output + state dependencies and ordering | Also `STATE_DEF_USE`, `STATE_ACCESS_ORDER`, `EXTERNAL_CALL_BEFORE_STATE_WRITE` |
| `full_guard` | Previous output + restricted control dependencies | Also `CONTROL_DEPENDENCE` |

These four implementation options require no additional training campaigns. The `full` and `full_guard` profiles map to the existing integrated DDG and GUARD capabilities, respectively, leaving the historical E0/E1/E2/E3 designations intact. Ordering relations encode access order and control dependencies express control constraints. Neither represents a def–use dependency.

```mermaid
flowchart TD
  S[Original source and SHA / version metadata] --> IR[Scoped declarations and independent semantic CFG]
  IR --> A[Scalar reaching definitions]
  IR --> B[Restricted state reaching definitions / access order / HAVOC]
  IR --> C[Restricted modifiers and control dependencies]
  H[Fixed author HCG / labels / tokens] --> P[Exact fact projection]
  A --> P
  B --> P
  C --> P
  P --> G[Original nodes and CFG/CG + five forward augmentation relations]
  G --> M[Unified direction adapter / input bindings]
  M --> T[Original HGT / contract mean or node classification]
```

The semantic CFG serves only as an intermediate analysis representation. The model retains the original CFG/CG. Unsupported functions remain in the sample, and the corresponding analyzer withholds partial uncertain facts for each such function. Unknown state origins retain UNKNOWN/HAVOC semantics. Variable names alone cannot establish interprocedural definitions. Projection requires original node identity and exact source correspondence, without nearest-line matching. Neither labels nor tokens determine new relations. Structural AST text locates nodes and carries no vulnerability labels.

## Implemented features and limits

- Scalar declarations and scopes, DEF/USE, forward CFG, KILL, union at branches and loop fixed points.
- Resolvable state and simple mapping locations within one contract, conservative alias handling, overwrite semantics and call HAVOC. Analysis remains intraprocedural.
- Existing recovery for restricted inheritance and a single analyzable modifier, state access order, external calls preceding writes and postdominator-based control dependence.
- Exact projection onto the original HCG, multiple relations at the same endpoints, forward integration of five relations and model input bindings.
- The new receiver check rejects nested calls or side effects in receiver expressions. Unknown semantics trigger function-level fallback. Ordinary receivers and supported pure address conversions retain the previous rules.
- A common `max_iterations` value, default 100000, applies to all three stages. Reports use None for disabled stages.

Full interprocedural or cross-transaction summaries, arbitrary storage aliases, unrestricted inheritance/modifier combinations, complete exception semantics and arbitrary Solidity expressions remain unsupported. Missing exact statement matches in the original graph are recorded as projection gaps without creating extra nodes. The analysis does not hard-code any of the seven vulnerability categories. Real-data acceptance covered only reentrancy and access control, leaving the other five unverified.

## Executable commands

Use the VS Code WSL terminal and the following development worktree, separate from the original editing tree.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
```

This batch generated four `full_guard` graphs at these paths.

```text
scripts/DFG/experiments/artifacts/integration_release_v1/rebuilt/
  reentrancy_author_contract/hcg.gpickle
  access_control_author_contract/hcg.gpickle
  reentrancy_author_node/hcg.gpickle
  access_control_author_node/hcg.gpickle
```

Each directory also contains `audit.json`, `inputs.json`, `manifest.json` and `comparison.json`. Use a fresh directory to reproduce the build independently. The tool refuses to overwrite existing directories.

```bash
CUDA_VISIBLE_DEVICES= python -u -B -m scripts.DFG.integration.rebuild \
  --output scripts/DFG/experiments/artifacts/integration_release_repeat_v1/rebuilt
```

The command retrieves the original HCG, exact source inventory and historical reference graph for each of the four tasks from the sealed guard build manifest. It reconstructs all stages without using predictions to select edges or running training. The default reference manifest remains `paper_kfold/guard_extension_v1/build/manifest.json`. Its adjacent seal is also checked.

For single-graph help run `python -B -m scripts.DFG.integration.cli --help`. Supply an original unaugmented HCG via `--graph` and a fresh directory via `--output`. Augmentation also requires `--source-manifest`. Options include `--profile baseline|scalar|full|full_guard` and `--max-iterations`. The source inventory uses exact `source_file` keys from the graph.

```json
{"sources": {"example.sol": {"path": "/absolute/source/example.sol", "sha256": "ACTUAL_FILE_SHA256", "metadata": null}}}
```

The manifest can reuse verified version metadata. A pragma range alone cannot establish an exact compiler version. Missing source files are listed in the report and retain their original HCG. An entry with an inconsistent SHA digest raises an error.

This single-graph example reads actual paths from the manifest, avoiding an undefined BASE variable.

```bash
CUDA_VISIBLE_DEVICES= python -B - <<'PY'
from scripts.DFG.integration.io import read_json, checked
from scripts.DFG.integration.rebuild import DEFAULT_MANIFEST
from scripts.DFG.integration.cli import main
checked(DEFAULT_MANIFEST, read_json(DEFAULT_MANIFEST.with_name('manifest.seal.json'))['sha256'])
ref = next(t for t in read_json(DEFAULT_MANIFEST)['tasks']
           if t['task_id'] == 'reentrancy_author_contract')
task = read_json(checked(ref['source_task_manifest'], ref['source_task_sha256']))
main(['--graph', str(checked(task['graphs']['HCG']['path'], task['graphs']['HCG']['sha256'])),
      '--source-manifest', str(checked(ref['source_metadata_manifest'], ref['source_metadata_sha256'])),
      '--profile', 'full',
      '--output', 'scripts/DFG/experiments/artifacts/integration_full_example_v1'])
PY
```

## Model integration

```python
from scripts.DFG.integration.model import make_model
model = make_model('node', graph_path, profile='full_guard', device='cpu')
# Use make_model('contract', ...) for contract-level prediction with the original mean readout.
```

The interface reuses the five-relation direction adapter and preserves the HGT core, 512-dimensional inside_token features and training protocol. The old `scripts.DFG.cli` remains the historical scalar entry point. The generic reflector cannot substitute for the five-relation adapter. Avoid passing new graphs directly to an unverified legacy loader because it may reflect added relations. This interface supplies graph construction and model assembly only. Historical formal training controllers remain bound to their own graphs and seals.

## Verification and archiving

The final joint regression suite passed 613 tests with 0 failures or skips and 31 existing DGL/Torch/NetworkX deprecation warnings. The full command appears in `../experiments/artifacts/integration_release_v1/regression_003.log`.

Use the following quick check for the added modules.

```bash
CUDA_VISIBLE_DEVICES= python -B -m pytest -q --import-mode=importlib -p no:cacheprovider \
  scripts/DFG/integration/tests scripts/DFG/experiments/integration_diagnostics/tests
```

Historical archive verification checks the inventory recorded in the original plan. New supplementary files do not trigger false reports of runtime changes, but modifications to recorded files still fail verification. The checker supports only overall_cv, guard_extension and readout_attention plans and provides no general means of bypassing seals.

```bash
CUDA_VISIBLE_DEVICES= python -B -m scripts.DFG.integration.archive \
  --batch scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1 \
  --output scripts/DFG/experiments/artifacts/overall_archive_repeat_v1.json
```

This batch verified 60 overall_cv results and their receipts plus 689 frozen file identities. Verification used checkpoint SHA digests without reloading every trained checkpoint.

Run the limited source oracle and aggregation diagnostics on the actual model as follows.

```bash
CUDA_VISIBLE_DEVICES= python -B -m scripts.DFG.integration.oracle select \
  --output scripts/DFG/experiments/artifacts/integration_oracle_repeat_v1
CUDA_VISIBLE_DEVICES= python -B -m scripts.DFG.integration.oracle validate \
  --selection scripts/DFG/experiments/artifacts/integration_oracle_repeat_v1/selection.json
CUDA_VISIBLE_DEVICES= python -u -B -m scripts.DFG.experiments.integration_diagnostics.message_probe \
  --output scripts/DFG/experiments/artifacts/integration_probe_repeat_v1
```

All 12 oracle functions met frozen expectations. Of these, 4 required relations, 4 required the absence of specified relations and 4 required fallback. Codex reviewed the source. No independent human sign-off or solc compilation was obtained. Parsing success alone cannot establish compilation success.

Aggregation diagnostics used the shared untrained initializations saved for the four tasks. No optimizer ran. The canonical mean denominator for existing messages can change with the number of new relations, even when a node receives no new incoming edge. These findings show that integration changes messages. They neither identify the sole cause of small gains after training nor yield new F1 scores.

## Conclusions for this release

The new graphs for all four tasks yield model inputs equivalent to the earlier graphs. In the two node tasks only `ddg_fact_indices` were renumbered. This leaves HGT inputs unaffected but changes full graph fingerprints. Existing checkpoint bindings must remain intact. Future runs using the new graphs require their own input manifests. Existing results retain their original runtime provenance.

The implementation now supports end-to-end graph construction, projection, fusion, HGT integration and verification. Earlier complete K-fold experiments showed no consistent gains. This revision added no fits and leaves that conclusion unchanged. Retain mean pooling and the frozen baseline. Future work should evaluate aggregation as a separate controlled candidate before introducing more relations without validation.

For details see [Implementation and acceptance](../experiments/artifacts/integration_release_v1/IMPLEMENTATION_REPORT.md).
