# NS-P7c. Full-scale descriptions from the current 3B model, teacher vectors without role fields and required diagnostics

access_control_contract ridge regression cosine 0.8790 / same-type mean 0.8181 / access_control_node ridge regression cosine 0.8772 / same-type mean 0.8298 / reentrancy_contract ridge regression cosine 0.8784 / same-type mean 0.8162 / reentrancy_node ridge regression cosine 0.8854 / same-type mean 0.8254. access_control_node STATIC+TEACHER−STATIC: BF1 1.4815pp, AUC 0.0730 / reentrancy_node STATIC+TEACHER−STATIC: BF1 2.7143pp, AUC -0.0196. Both 50-function pilots failed their acceptance checks. The user made an informed decision to proceed with the full run under PROMPTS r26. The earlier conclusions stand.

## 1. Scope and changes

Starting from node-sem commit 05bff064d991ed2c8a8f4f30f1b8006f26a08d34, the latest shared context and NS-P7c were reviewed. The run used the original describe_v2, Qwen2.5-Coder-3B-Instruct Q4_K_M and sealed parameters. There was no model substitution, new weight download, judge execution, HGT training or student training. CPU ridge and logistic regression fits served only as diagnostics.
Additions include llm_full and offline/llm_full scheduling, llm_teacher postprocessing, teacher_vectors, offline/teacher_encode, teacher_diagnostics, p7c_diagnostics, p7c_report and the required tests. Previous templates, LLM pilots, DFG, HGT, graphs, labels, features and splits remain unchanged.

## 2. Full generation and teacher coverage

Each of the 4,485 unique prompts has a receipt. Units with neither a function body nor statement targets were skipped. Units with a body but no targets still received a function intent. Reentrancy nodes took priority. Earlier responses using the same template were reused read-only by SHA digest. The background process ran independently of the conversation and network, with a heartbeat every 15 seconds. The overall parse failure rate used completed inference units as the denominator, excluding skipped items. A rate exceeding 5% stopped execution. Other execution or input integrity errors also stopped execution without automatic retries.
Final unit statuses: {"ok": 4197, "parse_failed": 4, "skipped_no_body": 284}. Generation took 7.45 hours of wall-clock time.
The teacher encodes only summary and function_intent, without appending the role field. This policy is specific to the current 3B model. Nodes with unknown static references but valid descriptions are retained as unverified. Descriptions scoring below 0.5 on verified faithfulness or appearing on the blacklist remain missing. The unverified label does not certify correctness. Read/write set checks cannot fully verify free-form summaries and function intents.

|Task|All rows|Teacher present|Present under previous rule|Unverified statements|Score ≥0.5 among verifiable statements|
|---|---:|---:|---:|---:|---:|
|access_control_contract|13693|10232|8927|1454|91.0299%|
|access_control_node|7892|6140|5660|588|92.9195%|
|reentrancy_contract|18610|12397|11404|1134|90.1062%|
|reentrancy_node|12223|7918|7533|493|90.9839%|

See finalization/quality.json for SolidiFI and non-SolidiFI breakdowns of parsing, blacklist matches, faithfulness, unverified status and role precision/recall. Continuation did not depend on role quality. Removing the role field cannot ensure that natural-language summaries exclude the same erroneous judgments.

## 3. Encoding and feature representation

The preregistered BAAI/bge-small-en-v1.5 (revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) was loaded locally and frozen. Two encoding passes produced bitwise identical normalized 384-dimensional vectors. Each task preserves identity and ordering across the entire F3 population. Missing entries receive a zero vector and presence bit 0. G0/G3R share this modality. TEACHER was already allowed by FeatureSpec. The 384+1 layout was verified without adding a training configuration.

## 4. Two diagnostics and limits of interpretation

All 30 folds are reported by task. Ridge regression uses only nodes with TEACHER, CTX and STATIC present. Standardization and fitting use only inner_train. Mean inner_val cosine similarity selects alpha from {0.01,0.1,1,10}. Only scoring uses outer_test. The same-type mean uses only inner_train. Node types unseen during training are listed separately as non-estimable, and ridge results are also reported for nodes estimable by both approaches.
The non-SolidiFI signal analysis uses only the original set of statement and condition nodes. Both feature contrasts use identical samples. A zero vector and presence bit represent a missing teacher vector, retaining challenging nodes. C={0.01,0.1,1,10}, seed 1 and the logistic regression algorithm follow NS-P6c2. The inner_val split determines C and the threshold. Empty and single-class splits remain non-estimable under the original rules. Contract-level tasks lack the corresponding node-label endpoint, so they address only reconstructability.
|Task|Ridge cosine|Same-type mean cosine|Ridge cosine on jointly estimable nodes|Nodes of unseen types|
|---|---:|---:|---:|---:|
|access_control_contract|0.8790|0.8181|0.8790|1|
|access_control_node|0.8772|0.8298|0.8773|4|
|reentrancy_contract|0.8784|0.8162|0.8784|1|
|reentrancy_node|0.8854|0.8254|0.8855|1|

|Task|STATIC BF1|STATIC+TEACHER BF1|Difference (pp)|STATIC AUC|STATIC+TEACHER AUC|Estimable BF1/AUC folds|
|---|---:|---:|---:|---:|---:|---:|
|access_control_node|5.5556|7.0370|1.4815|0.5718|0.6448|9/8|
|reentrancy_node|88.2381|90.9524|2.7143|0.9943|0.9747|10/10|

The reported means weight estimable folds equally. See finalization/results.json and folds.csv for all folds, missing values and paired differences. These descriptive CPU diagnostics use frozen splits and do not establish HGT gains or generalization to a new independent dataset. High cosine similarity indicates high linear predictability but cannot rule out improved downstream optimization with a student model. A high mean baseline also suggests an effect of shared directions in the embeddings.

## 5. Implementation decisions, failures and limitations

The user approved two implementation clarifications. (1) Since NS-P6c2 had no ridge regression grid, alpha candidates and leakage prevention rules were fixed in advance. (2) The feature container requires a unique task_id per manifest. Each task therefore stores teacher/<task>/teacher.npz with a shared index and no changes to the container.
Before sealing, the first preparation attempt failed because constructor/modifier fragments could not be parsed outside a contract. The file llm_v3_setup_attempt1/failure.json is retained. No model had been loaded or responses generated. A syntactic wrapper was added only for function body detection, leaving the actual prompt bytes unchanged. All 1,064 affected function instances parsed inside the wrapper, allowing preparation to finish.
The known limitation of describe_v2 rule 8 for this.f() remains, as do the limited representation of unknown values by the Boolean external field and the constraints of single-role and root-variable abstractions. The template remained unchanged as explicitly requested. Function intents and summaries may still be wrong. Removing role does not resolve all semantic errors.
The final experiments will run in a separate batch on a server with sufficient GPU memory. The local RTX 3050 with 4 GiB constrains only current development. This round does not automatically switch to a larger model or advance to NS-P8a.

## 6. Tests and commands used

Tests: 4066 passed. Log summaries by suite: ["1190 passed, 4 warnings in 22.57s", "2653 passed, 9 warnings in 172.59s (0:02:52)", "223 passed, 29 warnings in 3.71s"].
SHA-verified historical experiment records: 504. Read-only 8H loading and frozen source verification passed. See frozen_audit.json. Model and backend verification continues to use the original asset seal.

~~~bash
python -B -m scripts.node_sem.llm_full prepare
python -B -m scripts.node_sem.llm_full seal
python -s -B scripts/node_sem/offline/llm_full.py --out scripts/node_sem/artifacts/llm_v3
python -B -m scripts.node_sem.llm_teacher --out scripts/node_sem/artifacts/llm_v3
python -s -B scripts/node_sem/offline/teacher_encode.py --out scripts/node_sem/artifacts/llm_v3
python -B -m scripts.node_sem.p7c_diagnostics prepare
python -B -m scripts.node_sem.p7c_diagnostics run
~~~

See launch.json and subsequent execution records for the actual interpreter, environment, PID and commands. Existing directories cannot be overwritten, so these commands cannot be repeated in place. Git archives only code, plans, reports, compact statistics and SHA indices. Weights, complete responses and vectors remain in WSL.
