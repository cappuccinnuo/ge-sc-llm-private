# NS-P0. Read-only investigation and verification of integration points

Date: 2026-11-01. Implementation and review by Codex. Input branch node-sem at HEAD 489cebe29181bddbd9fa6170fc4498f082fc9ac7.

The review covered PROMPTS Sections 1–4, the shared context in 5.1 and NS-P0. The initial fast-forward pull returned Already up to date. PROMPTS SHA: 7c8464b102df5b55b26992d070ba51b5c1ff171c3418003483893b43ea96be04

**NS-P0 is complete. The A/B/C interfaces were verified. NodeSem features, the adapter, the runner and formal training remain unimplemented.** Additions comprise 5 read-only inspection scripts, RECON.md/recon.json and append-only updates to three records. The existing DFG/HGT/tokenizer, graphs, labels, features, initial values, folds and plan/seal were preserved.

## 1. Inputs and 60 historical results

See recon/inputs.py and recon.json → sections.inputs. SHA checks passed for 2137 distinct files. The 60 G0/G3R receipts covered exactly 30 folds × 2 profiles. Artifacts, prepared initializations, configurations and bindings matched.

- plan: /home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/plan.json
- plan SHA: cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c
- seal SHA: bd43c31ed0bec7a013524d088220378ca23bbf202e72917a18a8bcbdfbfa79fb

|Task|Files|Groups|Folds|Success receipts|
|---|---:|---:|---:|---:|
|Reentrancy, contract level|142|124|5|10|
|Reentrancy, node level|71|57|10|20|
|Access control, contract level|114|107|5|10|
|Access control, node level|57|52|10|20|

Row identities, finite float32 values and per-row vector SHA digests were verified for the 8G original/anonymous feature NPZ files. The anonymous references matched 8H. The bijection from original spellings to vN passed checks for 256 source identities. For full attempt/receipt/initial paths, SHA and state_sha256, see sections.inputs.receipts. Section 9 lists configurations and input references for all four tasks.

The initial file SHA, static ZIP headers for untrained_initial/optimizer_steps=0, task/fold/seed/profile/fit_seed and state_sha256 across prepared, initialization_ref and binding were consistent. **The initial tensor digest was not independently recomputed.** Automated review rejected torch.load because an untrusted pickle could execute code. Subsequent checks used only file SHA and non-executing header inspection with zipfile/pickletools. The rejection was honored. These checks establish reference consistency for previously accepted results. They do not establish that 60 models were reloaded here.

## 2. CPU carrier integration

See recon/carrier_probe.py and sections.carrier. Checks covered a small fixture and the real G3R node-level reentrancy graph, with 12,036 original nodes + 187 environment nodes and 23,703 stored edges. Assembly first used the 8H anonymous 512-dimensional representation. Only a deep copy received fixed random float32[600] vectors.

|Probe|Outcome|
|---|---|
|A 512→600|inside_token construction and registration succeeded. The original graph was unchanged.|
|B Replacement of 17 Linear(600,128) modules|Runtime registration, build_binding and validate_binding passed. A modified temporary manifest was rejected.|
|C G0 layers=0|Node and contract forward and backward passes, finite gradients and gradient_audit passed. The independent zero-layer formula agreed bitwise.|

- 512 dimensions. Construction took 8.462 s with 5,111,012 parameters.

- 600 dimensions. Construction took 9.494 s with 5,302,500 parameters.

The parameter increase was 191,488=17×88×128. Each duration is a single CPU observation and cannot serve as a stable performance benchmark. A/B did not run a real 600-dimensional HGT forward pass. C used a small fixture. Parameter values and the original graph fingerprint remained unchanged. There were 0 optimizer updates, 0 fits and no GPU use. Temporary JSON/NPZ files in WSL /tmp were automatically removed. They demonstrate only the SHA and registration interfaces, without validating a formal NodeSem plan or a checkpoint reload. A standard Linear layer does not implement the complete NodeSemAdapter.

Key source evidence by line follows. The JSON contains full references.

- scripts/DFG/dfg_v2/model.py, SHA 3f77f5ae056059a1a7f4414bb137b0d300adf51bdd70d1f57a91f296fddf0644
  - L74: def _features(model):
  - L82: def _construct(model, task, graph_or_path, profile, device, node_feature,
  - L130: model.in_size = list(features.values())[0].shape[-1]
  - L132: if features[typ].ndim != 2 or features[typ].shape[1] != model.in_size:
  - L141: model.adapt_ws = nn.ModuleList([nn.Linear(model.in_size, hidden_size) for _ in model.ntypes_dict])
  - L173: def validate_registration(model, expected_schema=None, deep=True):
  - L203: if actual.requires_grad or actual.dtype != features[typ].dtype or not torch.equal(actual.cpu(), features[typ].cpu()):

- sco_models/model_hgt.py, SHA 4e6ff0710b345ffddb555810fadb74225dcf396f90b3cdf928f4f0afc3a12947
  - L166: h[ntype] = F.gelu(self.adapt_ws[n_id](G.nodes[ntype].data['inp']))
  - L393: h[ntype] = F.gelu(self.adapt_ws[n_id](symmetrical_global_graph.nodes[ntype].data['inp']))
  - L420: def forward(self):
  - L425: h[ntype] = F.gelu(self.adapt_ws[n_id](self.symmetrical_global_graph.nodes[ntype].data['inp']))
  - L590: def forward(self, batched_g_name, save_featrues=None):
  - L595: h[ntype] = F.gelu(self.adapt_ws[n_id](self.symmetrical_global_graph.nodes[ntype].data['inp']))
  - L620: h[ntype] = F.gelu(self.adapt_ws[n_id](self.symmetrical_global_graph.nodes[ntype].data['inp']))

model.py:74–79 reads tokens, line 130 sets in_size from actual width, line 141 constructs adapt_ws and line 203 compares the registered inp with graph features. The authors’ node and contract forward methods use adapt_ws at lines 425/595. With 0 layers, the adapter, pooling and classification head remain. Configuration fallback must distinguish None from 0. Avoid layers or default.

## 3. Text, ASTs and functions

See recon/text_ast.py. sections.text_ast.tasks stores counts by type, up to 10 samples per type, source SHA digests, code quotations and comparisons of entire subtrees.

|Task|Anonymous code/original nodes|Standard Projector|Functions including bodyless declarations|With bodies|Distinct after lexical normalization|Comments|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy, contract level|18312/18312|17080|4035|3569|1273|4299|
|Reentrancy, node level|12036/12036|10977|2283|2101|604|2249|
|Access control, contract level|13432/13432|13069|3761|3306|1138|2848|
|Access control, node level|7710/7710|7495|2206|2019|593|1210|

All anonymized node code SHA digests matched frozen features. Extraction succeeded for the required conditions, loop headers, signatures and contract headers. The while counts were below 10, with 7 in each reentrancy task and 9 in each access control task. No samples were fabricated. end_if/end_loop use synthetic_owner identities. Synthetic else-if follows return_if_root and emits an END sentinel without guessing from the nearest line. Full AST text coverage does not imply that all DDG facts are projectable.

Whitespace replaced AST comment spans while preserving byte offsets, newlines and token boundaries. All four tasks had 0 ERROR/MISSING nodes before and after replacement. Executable tokens and comment-like sequences in strings remained intact. This was a parsing check without additional Solidity compilation.

|Task|Median lines per function|P95|Maximum|
|---|---:|---:|---:|
|Reentrancy, contract level|5.0|13.0|99|
|Reentrancy, node level|6.0|13.0|99|
|Access control, contract level|4.0|12.0|99|
|Access control, node level|4.0|11.75|99|

Functions include modifiers, constructors, fallbacks and bodyless declarations. Counts with bodies are reported separately. Lexical grouping excludes state declaration context and does not define the final equivalence classes for the LLM cache.

## 4. DFG edges, spellings and environment nodes

See sections.inputs.edges for node_type direction distributions by relation, attribute key counts and 5 examples, and env_source counts and attributes for every file.

|Task|DATA_DEF_USE|READS_STATE|WRITES_STATE|ENV_FLOW|env_source|
|---|---:|---:|---:|---:|---:|
|Reentrancy, contract level|5710|4314|3108|3857|298|
|Reentrancy, node level|3469|3070|2254|3200|187|
|Access control, contract level|5773|2208|1609|2536|261|
|Access control, node level|3923|1091|767|1948|182|

DATA_DEF_USE runs from definition to use, WRITES_STATE from statement to original declaration, READS_STATE from declaration to reading statement and ENV_FLOW from environment node to use. F3 stores forward facts. The existing G3R runtime generates explicit reverse relations, so a second reflection must be avoided.

No DATA_DEF_USE edge carries a variable spelling directly. ddg_fact_indices references the sealed F3 audit.layers.L1.evidence, whose symbol includes the original name. L2 state_vars also use original names. ENV_FLOW spellings retain environment expressions. result.mapping from prepare_spelling.load_result(row) supplies the within-file bijection from original names to vN. Future M2 work must specify sidecar dependencies and anonymization explicitly. DEF/USE names cannot be assumed to reside on edges. Graph store/seal and audit references passed verification.

## 5. CFG and modifiers

See recon/cfg.py and sections.cfg. The denominators here exclude modifier definitions and therefore differ from Section 3. These checks cover only CFG construction and mapping. They measure neither RD convergence nor comprehensive Solidity support.

|Task|Functions with bodies|Legacy support|Legacy→v2 support|Projectable entry|All events projectable|
|---|---:|---:|---:|---:|---:|
|Reentrancy, contract level|3404|2035|3135|3081|1947|
|Reentrancy, node level|2045|1210|1964|1928|1067|
|Access control, contract level|3148|2128|2797|2760|2315|
|Access control, node level|1958|1550|1859|1835|1657|

Missing projections arose mainly because the original HCG lacked emit/revert/fallback nodes. Retain intermediate semantic blocks and count missing projections. Preserve control semantics even where projection fails.

|Task|Modifier definitions|Invocation ASTs|Successful bindings|Inherited subset|Failures|Prefix execution supported/functions with invocations|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy, contract level|165|609|549|266|60|285/537|
|Reentrancy, node level|56|193|178|88|15|107/171|
|Access control, contract level|158|613|528|283|85|261/549|
|Access control, node level|61|218|195|86|23|111/197|

Successful binding does not establish support for executing complex modifiers. Invocation ASTs may contain base constructor syntax, so a failure alone does not imply a missing authorization check. The HCG CFG contains next_line/first_next_line/pos_next/neg_next/end_if. Edges with endpoints assigned precisely to different functions numbered 88/1/147/67, respectively, across tasks. Unresolved endpoints are recorded separately. The recommended main approach uses the existing semantic CFG and exact projection. The HCG provides a fallback topology subject to verification.

A condition may dominate a statement after a join without that statement requiring a true condition. Current successor sets omit branch polarity and require/assert have no explicit exceptional exits. NS-P3 must specify guard semantics and preserve unknown status where evidence is absent. This stage introduced no dominator algorithm or CFG change.

## 6. Historical resources

The resources.csv SHA was checked against 8H reports/receipt.json. The 170 distinct task/fold/seed/profile combinations matched the original plan exactly. See sections.inputs.resources for complete per-fit records.

|Task|Profile|Runs|Mean fit time (s)|Peak allocated MiB|Peak reserved MiB|Minimum free MiB|
|---|---|---:|---:|---:|---:|---:|
|Access control, contract level|G0|5|64.86|920.52|994.00|943.00|
|Access control, contract level|G1R|5|73.90|1255.67|1428.00|557.00|
|Access control, contract level|G2R|5|77.83|1353.42|1538.00|447.00|
|Access control, contract level|G3|5|73.29|1171.28|1328.00|657.00|
|Access control, contract level|G3R|5|81.59|1402.50|1594.00|377.00|
|Access control, node level|G0|10|89.42|583.47|678.00|1354.00|
|Access control, node level|G0P|10|105.70|841.61|912.00|1069.00|
|Access control, node level|G1R|10|103.62|766.74|898.00|1083.00|
|Access control, node level|G2R|10|108.44|820.24|960.00|1029.00|
|Access control, node level|G3|10|110.00|712.71|824.00|1165.00|
|Access control, node level|G3R|10|106.67|851.25|946.00|1043.00|
|Reentrancy, contract level|G0|5|84.47|1230.84|1410.00|400.00|
|Reentrancy, contract level|G1R|5|100.51|1670.70|1838.00|71.00|
|Reentrancy, contract level|G2R|5|92.80|1829.50|2028.00|58.00|
|Reentrancy, contract level|G3|5|91.59|1575.06|1804.00|93.00|
|Reentrancy, contract level|G3R|5|101.95|1895.21|2094.00|44.00|
|Reentrancy, node level|G0|10|100.82|808.57|936.00|999.00|
|Reentrancy, node level|G0P|10|118.51|1246.44|1408.00|473.00|
|Reentrancy, node level|G1R|10|118.87|1106.44|1310.00|537.00|
|Reentrancy, node level|G2R|10|120.22|1223.06|1370.00|517.00|
|Reentrancy, node level|G3|10|114.97|1040.68|1244.00|570.00|
|Reentrancy, node level|G3R|10|114.32|1259.13|1444.00|339.00|

|Batch|New fits|Historical training computation reference (hours)|
|---|---:|---:|
|N-A|180|4.814|
|N-B|90|2.473|
|N-C|120|3.475|
|N-D|60|1.738|

These figures cannot guarantee the total NodeSem runtime. They exclude CPU construction and verification, encoders, LLMs, teachers, distillation, new adapters and changes in early stopping. The N-B zero-layer estimate uses historical two-layer G0 times as a placeholder pending NS-P4 measurement. The user plans to run final experiments on a server with sufficient GPU memory. The RTX 3050 4 GiB limit applies only to local development. No new GPU measurements or training occurred here.

## 7. Approved procedure and points requiring clarification

The approved NS-P0 procedure used probe assertions and two existing regression suites, deferring the dedicated tests directory to NS-P1. Previously approved cache/resume revisions invalidate literal equality with the original plan.runtime. Current sources match runtime_resume_v2 exactly, and read-only execution.load passed. No new exemption was added and the original seal was preserved.

The following recommendations require consultation with the user before implementation. The design, PROMPTS and frozen algorithms remain unchanged.
1. Projector reads structural labels to obtain AST anchors, conflicting with a future prohibition on all labels. Clarify that such access is restricted to identity alignment and test invariance to target label perturbations.
2. M2 needs the sealed L1 sidecar for variable names followed by 8G anonymization. Exclude paths and absolute coordinates in symbol from features.
3. NS-P3 should distinguish paths confirmed to pass a guard from ordinary conditional dominance. Missing evidence remains unknown.

These clarifications concern future implementation. A/B/C proceeded without obstruction. Work stopped at NS-P0 without automatically starting NS-P1.

## 8. Actual commands, tests and limitations

From the repository root in the mando environment, run the following.

```bash
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
python -B -m scripts.node_sem.recon.run
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

The scripts write JSON to stdout and progress to stderr. This run wrote a new recon.json after calling run() and incorporated independent regression and document checks. Preserve the accepted files on subsequent runs. The investigation took 169.64 s in total.

DFG v2 recorded 2653 passes, 0 failures/skips, 9 warnings and 171.91 s. The original regression suite recorded 223 passes, 0 failures/skips, 29 warnings and 4.16 s. This gives 2876 distinct tests. All 5 scripts passed Python 3.7 syntax checks and all inspection assertions passed. Warnings concerned existing DGL/distutils and NetworkX gpickle deprecations. No dependencies were upgraded. Training on synthetic fixtures in existing regression tests does not count as a new real-data fit.

No complete NodeSemAdapter, features, offline model, LLM or formal plan was implemented. There was no real training, download, installation or push. Three documents received additions only. Existing DFG files were unchanged. The local commit used the NS-P0 prefix.

## 9. Complete input references and actual configurations

The following entries preserve the original 8H values, including distinct contract and node learning rates. The JSON also lists 60 initial/receipt records. All identities come from the manifest, independent of filename conventions.

### Reentrancy, contract level / reentrancy_contract

```json
{
  "graphs": {
    "G0": {
      "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/E0/contract.gpickle",
      "sha256": "7b99f680024296f557ce9d0a16ab027f7174c26c1c9d7c621390b72b1ec92452",
      "fingerprint": "6082c6b11a3d1b615856e51022b371e34864ed089f8665047568f48fbb33f149",
      "computation_fingerprint": "d21b57f60156bc2833f2fe5390ebb50ce901fa9338cda49ee4d69f2d513622ab",
      "nodes": 18312,
      "edges": 19267
    },
    "G3R": {
      "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/reentrancy_contract/F3/hcg.gpickle",
      "sha256": "eee05276a1e0ac16e54b166d0db7c2e6c8a112f3f32976fc80d85d19126970df",
      "fingerprint": "6632882d5e2d8521b2835183ba148708915139f472e6efbf56996bc49e4ba673",
      "computation_fingerprint": "0ba65d9ba9911c6b66c9a1ca4670ed39ac6275a4a966576bbd7ea612db5e8f33",
      "nodes": 18610,
      "edges": 36256
    }
  },
  "label_view": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/label_views.json",
    "sha256": "c57bc81d501b62f8492c18f17d73352f48ad4b6d042fcf303135ce2cd214f1ef"
  },
  "labels": {
    "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/graph_labels.json",
    "sha256": "2f294a72c70680695f1bb5a5aab2a81e581795e0859a5dbf705acb36c2d650b9"
  },
  "folds": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/folds/reentrancy_contract.json",
    "sha256": "a99558ec5a16aff1fce35c4988f2559b154c5f15446e532c74c85f7e78811f2f"
  },
  "features": {
    "original": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_contract/original_manifest.json",
        "sha256": "23350f93bb06780f285b19501621e4e5343a09c7181b535767669d78eba89357"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_contract/original.npz",
        "sha256": "45a137ac4b772e12157b45e58afb4b2e4987da9f53f2cdb1b6c7562a241158cc"
      },
      "view": "original",
      "rows": 18312,
      "feature_shape": [
        18312,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31888.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 18312,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    },
    "anonymous": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_contract/anonymous_manifest.json",
        "sha256": "30bca5710e03777bfa383137fd066af002669757388f2f1071e7cebd90259372"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_contract/anonymous.npz",
        "sha256": "2b2992a2034eaa93c538de64103431c719c6ab84539f88f96d31a258925296cb"
      },
      "view": "anonymous",
      "rows": 18312,
      "feature_shape": [
        18312,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31899.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 18312,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    }
  },
  "config": {
    "seed": 1,
    "schedule_epochs": 50,
    "hidden_size": 128,
    "layers": 2,
    "heads": 8,
    "use_norm": true,
    "dropout": 0.2,
    "feature": "inside_token",
    "optimizer": "Adam",
    "initial_lr": 0.0005,
    "max_lr": 0.01,
    "div_factor": 20,
    "final_div_factor": 1,
    "cycle_momentum": true,
    "weight_decay": 5e-06,
    "loss": "unweighted_cross_entropy",
    "patience": 7,
    "delta": 0.001,
    "selection": "strict minimum inner validation loss; post-update eval forward",
    "primary_checkpoint": "best",
    "secondary_checkpoint": "last",
    "batch": "inner_train node mask or file batch; one optimizer step per epoch",
    "schema_policy": "registered_schema_allow_train_unseen",
    "partition_policy": "group_disjoint_nested_file_supervision",
    "device": "cuda:0",
    "threads": 2,
    "metric_unit": "source file",
    "protocol": "dfg-v2-grouped-nested",
    "protocol_version": "dfg-v2-grouped-nested-v1",
    "forward_scope": "full_fixed_task_graph",
    "score_role": "outer_test",
    "mode": "full",
    "maximum_training_epochs": 50,
    "environment": {
      "python": "3.7.12 | packaged by conda-forge | (default, Oct 26 2021, 06:08:21) \n[GCC 9.4.0]",
      "torch": "1.8.1+cu111",
      "dgl": "0.6.1",
      "sklearn": "1.0.2",
      "numpy": "1.21.6",
      "networkx": "2.6.3"
    },
    "layer_impl": "shared_projection",
    "selection_role": "inner_val"
  }
}
```

### Reentrancy, node level / reentrancy_node

```json
{
  "graphs": {
    "G0": {
      "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/E0/node.gpickle",
      "sha256": "91c3bd89af18af073162648b95747319b644dd2555cfcff394d251f626bbf77c",
      "fingerprint": "8aea5247b68c818ccc16a288b8c4085eccd88e1490c464b02801967a94f721a9",
      "computation_fingerprint": "dfedd0b2a300fe60b15b37932e2951b836ae892d7af02590a57bca7511d7fca3",
      "nodes": 12036,
      "edges": 11710
    },
    "G3R": {
      "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/reentrancy_node/F3/hcg.gpickle",
      "sha256": "ead61ea0bb5db8fb68675fd7d91bc91d6d6fc63c60c5fd330b9730751369ff53",
      "fingerprint": "9d738e25771643f82535933b1d1f99c4e3cf465b691765852f39f08872de7fff",
      "computation_fingerprint": "8aa7f2f6d71125195da68ddb680a116105389c1ace6c69d0140d4a977abe9e1e",
      "nodes": 12223,
      "edges": 23703
    }
  },
  "label_view": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/label_views.json",
    "sha256": "c57bc81d501b62f8492c18f17d73352f48ad4b6d042fcf303135ce2cd214f1ef"
  },
  "labels": {
    "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/reentrancy_author/prepared/graph_labels.json",
    "sha256": "2f294a72c70680695f1bb5a5aab2a81e581795e0859a5dbf705acb36c2d650b9"
  },
  "folds": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/folds/reentrancy_node.json",
    "sha256": "5fb23ab29bed78993422283aca3c081e9cddf3faee8c3e8005d530cf84ba88ff"
  },
  "features": {
    "original": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_node/original_manifest.json",
        "sha256": "0fb63e589115916cbed5c573b97b4b649a05fb168c0eb19b30cd6c590d3c1db8"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_node/original.npz",
        "sha256": "96b79f29d08e35011151aa7db79419ace9b93fbc1b125f7c602ca127e453cd45"
      },
      "view": "original",
      "rows": 12036,
      "feature_shape": [
        12036,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31888.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 12036,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    },
    "anonymous": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_node/anonymous_manifest.json",
        "sha256": "d94044c90d8aa86f7a79dbab062470120fc19faf63d471cb57984430cf2d46a1"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/reentrancy_node/anonymous.npz",
        "sha256": "a86daf420e979388cf56fbd277961c33508ba0c089d71a636011562018e478eb"
      },
      "view": "anonymous",
      "rows": 12036,
      "feature_shape": [
        12036,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31899.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 12036,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    }
  },
  "config": {
    "seed": 1,
    "schedule_epochs": 50,
    "hidden_size": 128,
    "layers": 2,
    "heads": 8,
    "use_norm": true,
    "dropout": 0.2,
    "feature": "inside_token",
    "optimizer": "Adam",
    "initial_lr": 0.0002,
    "max_lr": 0.005,
    "div_factor": 25,
    "final_div_factor": 1,
    "cycle_momentum": true,
    "weight_decay": 0.0,
    "loss": "unweighted_cross_entropy",
    "patience": 7,
    "delta": 0.001,
    "selection": "strict minimum inner validation loss; post-update eval forward",
    "primary_checkpoint": "best",
    "secondary_checkpoint": "last",
    "batch": "inner_train node mask or file batch; one optimizer step per epoch",
    "schema_policy": "registered_schema_allow_train_unseen",
    "partition_policy": "group_disjoint_nested_file_supervision",
    "device": "cuda:0",
    "threads": 2,
    "metric_unit": "HCG node",
    "protocol": "dfg-v2-grouped-nested",
    "protocol_version": "dfg-v2-grouped-nested-v1",
    "forward_scope": "full_fixed_task_graph",
    "score_role": "outer_test",
    "mode": "full",
    "maximum_training_epochs": 50,
    "environment": {
      "python": "3.7.12 | packaged by conda-forge | (default, Oct 26 2021, 06:08:21) \n[GCC 9.4.0]",
      "torch": "1.8.1+cu111",
      "dgl": "0.6.1",
      "sklearn": "1.0.2",
      "numpy": "1.21.6",
      "networkx": "2.6.3"
    },
    "layer_impl": "shared_projection",
    "selection_role": "inner_val"
  }
}
```

### Access control, contract level / access_control_contract

```json
{
  "graphs": {
    "G0": {
      "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/E0/contract.gpickle",
      "sha256": "d66b920801c02dc53832337de719135f8c10d158b24ba403d788c1646b8f034f",
      "fingerprint": "98b022bd884c282d2fae1b072a42b1f4a4a9a5f345ae6e6c3a1856627b138e55",
      "computation_fingerprint": "63c5dc4b32386283c8d22af80a7f685096b0200cadfb64be17986b810524c61a",
      "nodes": 13432,
      "edges": 15538
    },
    "G3R": {
      "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/access_control_contract/F3/hcg.gpickle",
      "sha256": "9c0140328b8a12a0822405bb9c04108dac2596f9baa6e99764ace8b5479b9df3",
      "fingerprint": "93b265e38d36413f9637aa1e77afc511a6a82432377003ce4c5c48d787ac3539",
      "computation_fingerprint": "1da207d5c9f28876202a9b6243998c9c9ac84b14c34647d45d1fda6fc7ab3a01",
      "nodes": 13693,
      "edges": 27664
    }
  },
  "label_view": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/label_views.json",
    "sha256": "c57bc81d501b62f8492c18f17d73352f48ad4b6d042fcf303135ce2cd214f1ef"
  },
  "labels": {
    "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/graph_labels.json",
    "sha256": "6002778325eca7b981f3a1f996a31c34ccfa1d83b5166d3c28ee37c974384649"
  },
  "folds": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/folds/access_control_contract.json",
    "sha256": "fa5fe375b74b9bdd373c23b240e290a89be0168f1c5839117848293e304c0710"
  },
  "features": {
    "original": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_contract/original_manifest.json",
        "sha256": "e77efd1fff200054642aa52a3fa0d26499a1f4f7ebf3d15ae018c815c5a58edd"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_contract/original.npz",
        "sha256": "872ab0f016590cb7c9f7281ec1ccc1650f45b543cd971a6251427b454239acf6"
      },
      "view": "original",
      "rows": 13432,
      "feature_shape": [
        13432,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31973.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 13432,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    },
    "anonymous": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_contract/anonymous_manifest.json",
        "sha256": "5c7d5e3a46b4f8a4aa5eb49083c0881c67537decdcb79e711a05a9bee48d0320"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_contract/anonymous.npz",
        "sha256": "f196081282f4ce54b77e23bac8f73fb71f8a3a9adf3ac89f98bd44f2cf0aac8e"
      },
      "view": "anonymous",
      "rows": 13432,
      "feature_shape": [
        13432,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31922.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 13432,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    }
  },
  "config": {
    "seed": 1,
    "schedule_epochs": 50,
    "hidden_size": 128,
    "layers": 2,
    "heads": 8,
    "use_norm": true,
    "dropout": 0.2,
    "feature": "inside_token",
    "optimizer": "Adam",
    "initial_lr": 0.0005,
    "max_lr": 0.01,
    "div_factor": 20,
    "final_div_factor": 1,
    "cycle_momentum": true,
    "weight_decay": 5e-06,
    "loss": "unweighted_cross_entropy",
    "patience": 7,
    "delta": 0.001,
    "selection": "strict minimum inner validation loss; post-update eval forward",
    "primary_checkpoint": "best",
    "secondary_checkpoint": "last",
    "batch": "inner_train node mask or file batch; one optimizer step per epoch",
    "schema_policy": "registered_schema_allow_train_unseen",
    "partition_policy": "group_disjoint_nested_file_supervision",
    "device": "cuda:0",
    "threads": 2,
    "metric_unit": "source file",
    "protocol": "dfg-v2-grouped-nested",
    "protocol_version": "dfg-v2-grouped-nested-v1",
    "forward_scope": "full_fixed_task_graph",
    "score_role": "outer_test",
    "mode": "full",
    "maximum_training_epochs": 50,
    "environment": {
      "python": "3.7.12 | packaged by conda-forge | (default, Oct 26 2021, 06:08:21) \n[GCC 9.4.0]",
      "torch": "1.8.1+cu111",
      "dgl": "0.6.1",
      "sklearn": "1.0.2",
      "numpy": "1.21.6",
      "networkx": "2.6.3"
    },
    "layer_impl": "shared_projection",
    "selection_role": "inner_val"
  }
}
```

### Access control, node level / access_control_node

```json
{
  "graphs": {
    "G0": {
      "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/E0/node.gpickle",
      "sha256": "c3bdfa00bd112581fd4900ac59ab192ad32a9a26df94dc87209e1ba900208488",
      "fingerprint": "f36690386429bd953135c06cc91d2ed3f59010a6d044935e20f063914bc2971f",
      "computation_fingerprint": "30d299e9492d5b50d1ea7b2136658d700d23b1ed487e293c502a17936eb402a1",
      "nodes": 7710,
      "edges": 8840
    },
    "G3R": {
      "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/access_control_node/F3/hcg.gpickle",
      "sha256": "ed86b79ab971fdad32fabe249ddb0902591d07ba217b90c9ae3082b7f430028c",
      "fingerprint": "4e45cef75550d9f449d10d7f411eb9c0395db53139c7bb4cebddebed54f6b8eb",
      "computation_fingerprint": "43136752ce1374ef4a5feda74fffcc8ef46f1567c4ebf4308dbb09a03bb4a6aa",
      "nodes": 7892,
      "edges": 16569
    }
  },
  "label_view": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/label_views.json",
    "sha256": "c57bc81d501b62f8492c18f17d73352f48ad4b6d042fcf303135ce2cd214f1ef"
  },
  "labels": {
    "path": "/home/zhao/SmartContract/ge-sc-llm/scripts/DFG/experiments/artifacts/20261012_v1/access_control_author/prepared/graph_labels.json",
    "sha256": "6002778325eca7b981f3a1f996a31c34ccfa1d83b5166d3c28ee37c974384649"
  },
  "folds": {
    "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/folds/access_control_node.json",
    "sha256": "614497ddee0192d0319b29ab2810de4b48a4b0bc9c92a40a21a33dae98668a82"
  },
  "features": {
    "original": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_node/original_manifest.json",
        "sha256": "7c08c8ad4d437140ba377ec0e588dc56aa210b6708edf07341274dab71ccce02"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_node/original.npz",
        "sha256": "f9aa1bac2fb99d3dc9fd8a99b774053e40e22735e3d8161faa29fd6ee4d7feac"
      },
      "view": "original",
      "rows": 7710,
      "feature_shape": [
        7710,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31888.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 7710,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    },
    "anonymous": {
      "manifest": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_node/anonymous_manifest.json",
        "sha256": "a3b0fd9a0b605c74461a6d0761b457ac291da7591a315914a4f55ba2fae92f3f"
      },
      "npz": {
        "path": "/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/features/access_control_node/anonymous.npz",
        "sha256": "cb3f430a0ed2ea3be353655603b0f55bd80e9eb9014e23a13b953cc524b9f8f7"
      },
      "view": "anonymous",
      "rows": 7710,
      "feature_shape": [
        7710,
        512
      ],
      "dtype": "float32",
      "array_min": 0.0,
      "array_max": 31899.0,
      "all_values_nonnegative_integers": true,
      "unique_original_node_ids": 7710,
      "all_row_vector_sha_verified": true,
      "auxiliary_features_unchanged": true
    }
  },
  "config": {
    "seed": 1,
    "schedule_epochs": 50,
    "hidden_size": 128,
    "layers": 2,
    "heads": 8,
    "use_norm": true,
    "dropout": 0.2,
    "feature": "inside_token",
    "optimizer": "Adam",
    "initial_lr": 0.0002,
    "max_lr": 0.005,
    "div_factor": 25,
    "final_div_factor": 1,
    "cycle_momentum": true,
    "weight_decay": 0.0,
    "loss": "unweighted_cross_entropy",
    "patience": 7,
    "delta": 0.001,
    "selection": "strict minimum inner validation loss; post-update eval forward",
    "primary_checkpoint": "best",
    "secondary_checkpoint": "last",
    "batch": "inner_train node mask or file batch; one optimizer step per epoch",
    "schema_policy": "registered_schema_allow_train_unseen",
    "partition_policy": "group_disjoint_nested_file_supervision",
    "device": "cuda:0",
    "threads": 2,
    "metric_unit": "HCG node",
    "protocol": "dfg-v2-grouped-nested",
    "protocol_version": "dfg-v2-grouped-nested-v1",
    "forward_scope": "full_fixed_task_graph",
    "score_role": "outer_test",
    "mode": "full",
    "maximum_training_epochs": 50,
    "environment": {
      "python": "3.7.12 | packaged by conda-forge | (default, Oct 26 2021, 06:08:21) \n[GCC 9.4.0]",
      "torch": "1.8.1+cu111",
      "dgl": "0.6.1",
      "sklearn": "1.0.2",
      "numpy": "1.21.6",
      "networkx": "2.6.3"
    },
    "layer_impl": "shared_projection",
    "selection_role": "inner_val"
  }
}
```
