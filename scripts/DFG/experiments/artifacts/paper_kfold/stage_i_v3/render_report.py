"""Render accepted Stage I results and append existing project records."""
from pathlib import Path
import csv, json, hashlib

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[4]
parts = json.loads((BASE / "report_sections.json").read_text())
verification = json.loads((BASE / "replay_verification.json").read_text())
stats = list(csv.DictReader((BASE / "intervention_statistics.csv").open()))
pooled = list(csv.DictReader((BASE / "intervention_pooled.csv").open()))
lookup = {(x["task_id"],x["variant"],x["checkpoint"],x["condition"]): x for x in stats}
pool = {(x["task_id"],x["variant"],x["checkpoint"],x["condition"]): x for x in pooled}
tasks = [
 ("reentrancy_author_contract","Reentrancy / contract"),
 ("access_control_author_contract","Access control / contract"),
 ("reentrancy_author_node","Reentrancy / node"),
 ("access_control_author_node","Access control / node")]
def table(ck):
 out=["| Task | Variant | N BF1 | Masked BF1 | Equally weighted ΔBF1/ΔMF1 (pp) | Class flips | Errors corrected / introduced | Changed probabilities |",
      "|---|---|---:|---:|---:|---:|---:|---:|"]
 for task,name in tasks:
  for variant in ("E3a","E3b"):
   n=lookup[(task,variant,ck,"N")];z=lookup[(task,variant,ck,"Z_ALL")];p=pool[(task,variant,ck,"Z_ALL")]
   out.append("| %s | %s | %.4f | %.4f | %+.6f / %+.6f | %s | %s / %s | %s |" %
      (name,variant,float(n["buggy_f1_mean"]),float(z["buggy_f1_mean"]),
       float(z["delta_buggy_f1_pp_mean"]),float(z["delta_macro_f1_pp_mean"]),
       p["prediction_flips"],p["corrected"],p["introduced"],p["probability_changed_count"]))
 return "\n".join(out)+"\n"

resources = ("\nThe 60 inference and verification records totaled %.3f seconds (approximately %.2f minutes). Peak allocated memory was %.3f MiB and peak reserved memory was %.1f MiB. The lowest sampled free memory across the device was %d MiB, with 0 sampling errors. Timings include loading, hashing, repeated forward passes and norm synchronization. They do not measure training time. The sampled minimum cannot establish the absolute minimum of continuous monitoring.\n" %
 (verification["replay_wall_seconds_sum"],verification["replay_wall_seconds_sum"]/60,
  verification["peak_allocated_mib"],verification["peak_reserved_mib"],verification["minimum_sampled_whole_card_free_mib"]))
resources += "\nAfter completion, read-only archive checks passed for H1 (52 new + 8 reused = 60) and H2 (26 new + 4 reused = 30). Digests of the current plan, source, inputs and static evidence and all 60 replay receipts passed verification. See protected_after.json for the final document prefix and user-change protection inventory.\n"

report = parts["intro"]+"\n"+table("best")+parts["between"]+"\n"+table("last")+parts["afterlast"]+resources+parts["end"]
path=BASE/"STAGE_I_RESULT_REPORT.md"
assert not path.exists()
path.write_text(report,encoding="utf-8")

detail = """
**23.5 Completed diagnostics across all folds and independent recomputation**

The completed evaluation covered 60 models, 120 best/last checkpoints and 720 condition scores with 0 training steps. All normal probabilities matched the historical values bit for bit (maximum error 0). Checks passed for native wrapping and restoration, weights and parameter objects, and original graphs, labels, features and schemas. New inference wrote to neither existing graphs nor checkpoints. The message audit comprised 41,660 canonical relation–layer observations, including 1,020 state messages. All state messages were nonzero under normal conditions and correctly zeroed under Z_ALL. The cross-relation mean denominator was preserved. See stage_i_v3/STAGE_I_RESULT_REPORT.md for the complete summary.

The table reports fixed-weight Z_ALL−N diagnostics at best checkpoints. Negative values indicate that masking harmed the current model. These scores do not represent new training results.
""" + "\n" + table("best") + """
**23.6 Evidence on mechanisms and limits of further conclusions**

Neither contract task nor the access control node task had class changes under any condition at either best or last checkpoints. For the reentrancy E3b best checkpoint, masking all state messages introduced only 1 false negative (buggy_42.sol/node12245), although 1331 node probabilities changed. This node was a false negative for both E2 and E3a best checkpoints. E3b correctly classified it at approximately 0.512159, while Z_C turned it into a false negative at approximately 0.490741. It had genuine new context and training support. A constructor node in buggy_32 also became incorrect when STATE_DEF_USE was masked, but E2 already classified it correctly. This shows only that the trained model relied on the message to maintain a correct prediction. Two end_if nodes in buggy_24 became false negatives at the last checkpoint only when both order relations were masked jointly. Individual masking left their classes unchanged. Intervention effects are nonadditive. See case_review.md for full identities, paths and probabilities.

For reentrancy E3b at the last checkpoint, Z_ALL corrected 2 errors and introduced 2. BF1 differences were +0.060467 percentage points with equal fold weights and −0.000666 percentage points with pooling. Both summaries were retained. Last checkpoints do not replace best checkpoints. All fixed-weight node changes lay within their corresponding two-layer regions of potential influence. Classes remained unchanged under every intervention in the four difficult files. Inheritance and modifiers indicate only the first cause triggering fallback in source analysis. They provide neither guaranteed recovery counts nor error attribution by node.

The available data support neither the claim that messages were never integrated nor that state dependencies have no value. More specific limitations are the concentration of state DU in constructors and limited overlap of coverage with errors. First examine inheritance, binding, original HCG anchors and modifier context in the difficult functions, then decide on a restricted extension. This phase added no modifier code, relations or training. Guard-to-operation dependence is a separate control dependence problem and cannot be counted as STATE_DEF_USE.

**23.7 Postprocessing, tests, resources and protection**

New artifact-level additions comprise aggregate_stage_i.py (scoring role adaptation with diff and source SHA), analyze_messages.py, join_prediction_context.py and their respective tests, plus verify_delivery.py, render_report.py, report_sections.json, case_review.md, the report and resource and protection inventories. The sealed aggregate.py was unchanged. The original role-check error from the default run summarize command and its logs are retained. The README specifies the separate postprocessing commands. Postprocessing leaves metric formulas, sample identities, inputs and predictions unchanged.

The 126 integration and related regression tests plus 36 postprocessing tests yielded 162 passes with 0 failures or skips. Both commands produced 4 existing DGL distutils warnings each. All 60 replays completed without failures or OOM. No training or training retries occurred. Historical v1/v2 preflight records were retained. This phase omitted a complete rerun of historical DDG semantics tests, external solc compilation, formal training and expansion to seven categories.
""" + resources + """
The training_changes and HANDOVER documents in both working trees received append-only updates. The user's original auto_version_solc.py changes retained SHA `bf3365c32f65f4c51932478eb54687a53c6aaad932f8f56a4d58687aaa493f31`. Earlier H1/H2/G plans, source computations and artifacts were preserved. No Git writes occurred. See stage_i_v3/delivery_manifest.json for the final delivery index. Implementation, review and analysis by Codex.
"""

handover = """
### 2026-10-19 Stage I steps 1 and 2 complete | State-message diagnostics (Codex)

- The inventory of capabilities, version identifiers and entry constraints is complete, as are read-only diagnostics of 60 E3a/E3b models, 120 best/last checkpoints and 720 conditions. New training runs totaled 0. The implementation is in scripts/DFG/experiments/stage_i_diagnostics in the development tree. The primary report is artifacts/paper_kfold/stage_i_v3/STAGE_I_RESULT_REPORT.md.
- Normal outputs reproduced all historical probabilities. Graphs, labels, features, parameters, schemas and aggregation denominators were preserved. All 1,020 state canonical relation–layer messages were nonzero under normal conditions, confirming that they entered HGT.
- Masking all state messages at E3b best checkpoints yielded 0 class changes for both contract tasks and the access control node task. In the reentrancy node task, 1331 probabilities changed, with only 1 new false negative and an equally weighted BF1 difference of −0.011342 percentage points. This intervention involved no ablation by retraining.
- The node tasks had only 3/4 state DU edges, all in constructors. In reentrancy, 96.13% of E2 errors lay outside the potential influence of the new relations. In access control, all E2 errors lay outside it. Difficult files still showed no class changes after intervention. The evidence supports limited overlap between coverage and the main errors. It cannot establish either that all DDGs are ineffective or that generalization has been demonstrated.
- The file case_review.md documents constructor compensation, joint order effects and a positive direct-target example in buggy_42. Single-relation and joint masking effects are nonadditive. Last checkpoints remain separate without changing the best-checkpoint criterion.
- All 162 tests passed. Input and restoration checks for 120 checkpoints and archive checks for 60 H1 and 30 H2 results passed. The old summarize scoring-role error is preserved. Use the standalone postprocessing script in the README. Earlier seals and data are unchanged.
- Limited modifier support remains unimplemented. The initial draft omitted expansion, and later integration analysis proposed adaptation and fallback. Function-level fallback remains in effect. One candidate subset requires unique binding, explicit arguments and a single placeholder with unambiguous execution order. Names such as onlyOwner cannot establish behavior, and this subset would not model control dependence by itself.
- See training_changes Section 23, STAGE_I_RESULT_REPORT.md and protected_after.json for changes, resources and limitations. The user's auto_version_solc.py changes in the original working tree were preserved. Modifications and analysis by Codex. Work stopped at completion without new training or relation extensions.
"""
protection=json.loads((BASE/"documentation_protection_before.json").read_text())
for raw,item in protection.items():
 data=Path(raw).read_bytes()
 sample=data[:item["bytes"]] if item["rule"]=="append_only" else data
 assert hashlib.sha256(sample).hexdigest()==item["sha256"],raw
for root in (Path("/home/zhao/SmartContract/ge-sc-llm"),Path("/home/zhao/SmartContract/ge-sc-llm-ddg-v11")):
 for relative,addition,marker in (
  ("docs/training_changes_2026-10-07.md",detail,"**23.5 Completed diagnostics across all folds and independent recomputation**"),
  ("HANDOVER.md",handover,"### 2026-10-19 Stage I steps 1 and 2 complete")):
  p=root/relative
  assert marker not in p.read_text(encoding="utf-8"),str(p)
  with p.open("a",encoding="utf-8") as f:f.write("\n"+addition)
print(str(path))
print("4 existing documentation files appended; original byte prefixes preserved")
