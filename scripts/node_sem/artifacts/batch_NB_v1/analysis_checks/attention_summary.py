from pathlib import Path
from collections import defaultdict
import json,csv,hashlib
ROOT=Path("/home/zhao/SmartContract/ge-sc-llm-ddg-v11")
R=ROOT/"scripts/node_sem/artifacts/batch_NB_v1"
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):return dict(path=str(Path(p).resolve()),sha256=sha(p))
def checked(r):
 assert sha(r["path"])==r["sha256"]
 return Path(r["path"])
out=R/"analysis_supplement";out.mkdir()
groups=defaultdict(lambda:dict(samples=0,saturated=0,models=0))
sources=[]
for parent in [R.parent/"batch_NA_v1/attention",R/"diagnostics"]:
 c=read(parent/"complete.json");assert c["passed"]
 sources.append(ref(parent/"complete.json"))
 for item in c["artifacts"]:
  x=read(checked(item));task,graph,name,fold=x["job_id"].split("__")
  if name not in ["S2","S3","S4","S4g","S4m"]:continue
  assert x["model_unchanged"] and x["optimizer_steps"]==0
  g=groups[(task,name)];g["models"]+=1
  for rel in x["relations"]:
   v=rel["multi_neighbor_max_weight_distribution"];n=v["samples"]
   if n:
    count=n*v["fraction_ge_099"];assert abs(count-round(count))<1e-6
    g["samples"]+=n;g["saturated"]+=int(round(count))
summary=[]
for (task,name),g in sorted(groups.items()):
 assert g["models"]==(10 if task.endswith("_node") else 5)
 summary.append(dict(task=task,name=name,**g,fraction=g["saturated"]/g["samples"] if g["samples"] else None))
(out/"attention_summary.json").write_text(json.dumps(dict(passed=True,sources=sources,summary=summary),indent=2)+"\n")
with (out/"attention_summary.csv").open("w") as f:
 w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
cn={"reentrancy_contract":"Reentrancy (contract)","access_control_contract":"Access control (contract)","reentrancy_node":"Reentrancy (node)","access_control_node":"Access control (node)"}
text="\n\n### 12. Gating and first-layer attention\n\nS4g did not consistently collapse to CODE alone. Across the four tasks, the mean CODE gate weight ranged from approximately 0.357 to 0.495. The proportion of observations with CODE weight ≥0.9 ranged from approximately 24.87% to 39.33%. CTX and STATIC retained appreciable weights. These weights did not yield consistent F1 gains and cannot by themselves demonstrate effectiveness.\n\nThe table covers first-layer targets with in-degree ≥2 within each canonical relation. It reports the proportion of model × relation × target × head observations with maximum attention weight ≥0.99. This excludes the single-neighbor case in which the weight must be 1. A target can occur repeatedly, so these observations are not independent samples.\n\n|Task|S2|S3|S4|S4g|S4m|\n|---|---:|---:|---:|---:|---:|\n"
for task in cn:
 vals=[next(x["fraction"] for x in summary if x["task"]==task and x["name"]==name) for name in ["S2","S3","S4","S4g","S4m"]]
 text+="|"+cn[task]+"|"+"|".join("{:.4%}".format(x) for x in vals)+"|\n"
text+="\nS2/S4 use sealed N-A attention summaries with individual SHA checks. Missing N-A weights were not reloaded. S3/S4g/S4m come from 90 reads in this round. See analysis_supplement/attention_summary.json and the CSV files. Attention saturation is neither a performance metric nor a causal measure and does not justify changing the current model.\n\nAn independent review of 360 history/best/last metadata records confirmed that every best epoch attained the strict minimum inner_val loss, losses were finite and each last epoch matched the final logged epoch. See selection_audit.json. This log review did not reload the 480 missing N-A models.\n"
paths=[ROOT/"scripts/node_sem/NS_P6_REPORT.md",ROOT/"docs/training_changes_2026-10-07.md"]
manifest=[]
for p in paths:
 old=p.read_bytes()
 with p.open("ab") as f:f.write(text.encode("utf8"))
 manifest.append(dict(path=str(p),before_bytes=len(old),before_sha256=hashlib.sha256(old).hexdigest(),after_sha256=sha(p)))
short="\nSupplement. Mean CODE gate weights of 0.357–0.495 show no general collapse of S4g to CODE alone. First-layer attention proportions for targets with multiple neighbors were summarized consistently, using historical summaries only for N-A. Review of 360 training logs reconfirmed that minimum inner_val loss determined the best checkpoint, with no selection by outer F1. See item 12 in the completion section of NS_P6_REPORT for the detailed table.\n"
for p in [ROOT/"HANDOVER.md",ROOT/"scripts/node_sem/PROGRESS.md"]:
 old=p.read_bytes()
 with p.open("ab") as f:f.write(short.encode("utf8"))
 manifest.append(dict(path=str(p),before_bytes=len(old),before_sha256=hashlib.sha256(old).hexdigest(),after_sha256=sha(p)))
(out/"documentation_append.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(text)
