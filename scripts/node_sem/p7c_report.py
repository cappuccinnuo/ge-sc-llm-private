"""NS-P7c final evidence/report, append-only documents, no inference or fitting."""
import csv
import datetime
import hashlib
import json
from pathlib import Path
import re
import statistics
from .llm_full import BASE,ROOT,checked,read,reference,write
from .doc_check import check


def mean(values):
    values=[x for x in values if x is not None]
    return statistics.mean(values) if values else None


def fmt(x,percent=False):
    if x is None:return "Not estimable"
    return ("%.4f"%(100*x if percent else x))


def collect(base):
    base=Path(base)
    plan=read(checked(read(base/"diagnostics/plan.seal.json")["plan"]))
    completed=read(base/"diagnostics/completed.json")
    expected=sum(len(item["folds"]) for item in plan["tasks"].values())
    if (completed.get("passed") is not True or completed.get("folds")!=expected
            or completed.get("plan")!=reference(base/"diagnostics/plan.json")):
        raise ValueError("Diagnostic controller incomplete")
    results={}
    for task,item in plan["tasks"].items():
        found=[]
        for fold in item["folds"]:
            d=base/"diagnostics/folds"/(task+"__"+str(fold))
            receipt=read(d/"receipt.json")
            if receipt["passed"] is not True:raise ValueError("Failed diagnostic receipt")
            r=read(checked(receipt["result"]))
            if r["task_id"]!=task or r["fold"]!=fold or r["plan"]!=reference(base/"diagnostics/plan.json"):
                raise ValueError("Mixed diagnostic identity")
            found.append(r)
        if len({r["fold"] for r in found})!=len(item["folds"]):raise ValueError("Duplicate folds")
        ridge=[r["ridge"] for r in found if r["ridge"]["status"]=="ok"]
        summary=dict(folds=len(found),ridge_estimable=len(ridge),
            ridge_mean_cosine=mean([r["outer_mean_cosine"] for r in ridge]),
            baseline_mean_cosine=mean([r["baseline_mean_cosine"] for r in ridge]),
            ridge_on_baseline_population=mean([r["ridge_on_baseline_population"] for r in ridge]),
            baseline_unseen_rows=sum(r["baseline_unseen_rows"] for r in ridge),
            signal={})
        if task.endswith("_node"):
            for source in ("static","static_teacher"):
                values=[s for r in found for s in r["signal"] if s["source"]==source]
                summary["signal"][source]=dict(
                    f1_estimable=sum("buggy_f1" in s for s in values),
                    auc_estimable=sum(s.get("auc") is not None for s in values),
                    buggy_f1_mean=mean([s.get("buggy_f1") for s in values]),
                    auc_mean=mean([s.get("auc") for s in values]),
                    statuses={status:sum(s["status"]==status for s in values) for status in sorted({s["status"] for s in values})})
            paired=[]
            for r in found:
                a,b=({s["source"]:s for s in r["signal"]}[name] for name in ("static","static_teacher"))
                paired.append(dict(fold=r["fold"],
                    buggy_f1_delta=b["buggy_f1"]-a["buggy_f1"] if "buggy_f1" in a and "buggy_f1" in b else None,
                    auc_delta=b["auc"]-a["auc"] if a.get("auc") is not None and b.get("auc") is not None else None))
            summary["paired_signal"]=paired
            summary["paired_f1_delta"]=mean([p["buggy_f1_delta"] for p in paired])
            summary["paired_auc_delta"]=mean([p["auc_delta"] for p in paired])
        results[task]=dict(summary=summary,folds=found)
    return results


def finalize(base=BASE):
    base=Path(base);out=base/"finalization";out.mkdir(exist_ok=False)
    start=read(base/"start.json")
    for r in read(base/"old_artifacts.json"):checked(r)
    for r in read(base/"plan.json")["implementation"].values():checked(r)
    results=collect(base)
    tests=[]
    for name in ("nodesem","dfg_v2","legacy"):
        p=base/"regressions"/("nodesem_final.log" if name=="nodesem" else name+".log")
        lines=p.read_text().strip().splitlines();last=lines[-1]
        match=re.search(r"(\d+) passed",last)
        if not match or "failed" in last or "error" in last.lower():
            raise ValueError("Regression incomplete: "+name)
        tests.append(dict(suite=name,passed=int(match.group(1)),summary=last,log=reference(p)))
    frozen=read(base/"frozen_audit.json")
    if not frozen["passed"]:raise ValueError("Frozen audit failed")
    done=read(checked(read(base/"run1/completed.seal.json")["completed"]))
    posts=read(checked(read(base/"post/index.seal.json")["index"]))
    teacher=read(checked(read(base/"teacher/index.seal.json")["index"]))
    if set(teacher["tasks"])!=set(results) or set(posts["tasks"])!=set(results):raise ValueError("Missing task")
    summaries={t:v["summary"] for t,v in results.items()}
    write(out/"results.json",dict(tasks=results,tests=tests,prior_pilots_passed=False,
        full_generation_authorized_by_user=True,HGT_training=0,student_training=0,
        diagnostic_regression_fits=True,teacher=reference(base/"teacher/index.json")))
    fold_fields=["task","fold","ridge_cosine","baseline_cosine","ridge_paired_cosine","baseline_unseen_rows",
                 "static_auc","static_teacher_auc","static_bf1","static_teacher_bf1"]
    with (out/"folds.csv").open("x",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fold_fields,lineterminator="\n");writer.writeheader()
        for task,data in results.items():
            for r in data["folds"]:
                ridge=r["ridge"];signals={s["source"]:s for s in r["signal"]}
                writer.writerow(dict(task=task,fold=r["fold"],ridge_cosine=ridge.get("outer_mean_cosine"),
                    baseline_cosine=ridge.get("baseline_mean_cosine"),ridge_paired_cosine=ridge.get("ridge_on_baseline_population"),
                    baseline_unseen_rows=ridge.get("baseline_unseen_rows"),
                    **{name+"_"+metric:signals.get(name,{}).get(key)
                       for name in ("static","static_teacher") for metric,key in (("auc","auc"),("bf1","buggy_f1"))}))
    diagnostics=" / ".join(t+" ridge regression cosine "+fmt(s["ridge_mean_cosine"])+" / same-type mean "+fmt(s["baseline_mean_cosine"])
                           for t,s in summaries.items())
    signal=" / ".join(t+" STATIC+TEACHER−STATIC: BF1 "+fmt(s["paired_f1_delta"],True)+"pp, AUC "+fmt(s["paired_auc_delta"])
                    for t,s in summaries.items() if s["signal"])
    body=["# NS-P7c. Full-scale descriptions from the current 3B model, teacher vectors without role fields and required diagnostics","",
        diagnostics+". "+signal+". Both 50-function pilots failed their acceptance checks. The user made an informed decision to proceed with the full run under PROMPTS r26. The earlier conclusions stand.",
        "","## 1. Scope and changes","",
        "Starting from node-sem commit "+start["HEAD"]+", the latest shared context and NS-P7c were reviewed. The run used the original describe_v2, Qwen2.5-Coder-3B-Instruct Q4_K_M and sealed parameters. There was no model substitution, new weight download, judge execution, HGT training or student training. CPU ridge and logistic regression fits served only as diagnostics.",
        "Additions include llm_full and offline/llm_full scheduling, llm_teacher postprocessing, teacher_vectors, offline/teacher_encode, teacher_diagnostics, p7c_diagnostics, p7c_report and the required tests. Previous templates, LLM pilots, DFG, HGT, graphs, labels, features and splits remain unchanged.",
        "","## 2. Full generation and teacher coverage","",
        "Each of the 4,485 unique prompts has a receipt. Units with neither a function body nor statement targets were skipped. Units with a body but no targets still received a function intent. Reentrancy nodes took priority. Earlier responses using the same template were reused read-only by SHA digest. The background process ran independently of the conversation and network, with a heartbeat every 15 seconds. The overall parse failure rate used completed inference units as the denominator, excluding skipped items. A rate exceeding 5% stopped execution. Other execution or input integrity errors also stopped execution without automatic retries.",
        "Final unit statuses: "+json.dumps(posts["generated_statuses"],ensure_ascii=False)+". Generation took %.2f hours of wall-clock time."%(done["elapsed_seconds"]/3600),
        "The teacher encodes only summary and function_intent, without appending the role field. This policy is specific to the current 3B model. Nodes with unknown static references but valid descriptions are retained as unverified. Descriptions scoring below 0.5 on verified faithfulness or appearing on the blacklist remain missing. The unverified label does not certify correctness. Read/write set checks cannot fully verify free-form summaries and function intents.",
        "",
        "|Task|All rows|Teacher present|Present under previous rule|Unverified statements|Score ≥0.5 among verifiable statements|",
        "|---|---:|---:|---:|---:|---:|"]
    quality=[]
    for task,ref in posts["tasks"].items():
        meta=read(checked(ref));q=meta["quality"]
        body.append("|%s|%d|%d|%d|%d|%s%%|"%(task,q["rows"],q["present"],q["old_present"],q["unverified_statements"],fmt(q["verifiable_ge_half_fraction"],True)))
        quality.append(dict(task=task,quality=q,cohorts=meta["cohorts"]))
    write(out/"quality.json",quality)
    body+=["","See finalization/quality.json for SolidiFI and non-SolidiFI breakdowns of parsing, blacklist matches, faithfulness, unverified status and role precision/recall. Continuation did not depend on role quality. Removing the role field cannot ensure that natural-language summaries exclude the same erroneous judgments.",
        "","## 3. Encoding and feature representation","",
        "The preregistered BAAI/bge-small-en-v1.5 (revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) was loaded locally and frozen. Two encoding passes produced bitwise identical normalized 384-dimensional vectors. Each task preserves identity and ordering across the entire F3 population. Missing entries receive a zero vector and presence bit 0. G0/G3R share this modality. TEACHER was already allowed by FeatureSpec. The 384+1 layout was verified without adding a training configuration.",
        "","## 4. Two diagnostics and limits of interpretation","",
        "All 30 folds are reported by task. Ridge regression uses only nodes with TEACHER, CTX and STATIC present. Standardization and fitting use only inner_train. Mean inner_val cosine similarity selects alpha from {0.01,0.1,1,10}. Only scoring uses outer_test. The same-type mean uses only inner_train. Node types unseen during training are listed separately as non-estimable, and ridge results are also reported for nodes estimable by both approaches.",
        "The non-SolidiFI signal analysis uses only the original set of statement and condition nodes. Both feature contrasts use identical samples. A zero vector and presence bit represent a missing teacher vector, retaining challenging nodes. C={0.01,0.1,1,10}, seed 1 and the logistic regression algorithm follow NS-P6c2. The inner_val split determines C and the threshold. Empty and single-class splits remain non-estimable under the original rules. Contract-level tasks lack the corresponding node-label endpoint, so they address only reconstructability.",
        "|Task|Ridge cosine|Same-type mean cosine|Ridge cosine on jointly estimable nodes|Nodes of unseen types|",
        "|---|---:|---:|---:|---:|"]
    for t,s in summaries.items():
        body.append("|%s|%s|%s|%s|%d|"%(t,fmt(s["ridge_mean_cosine"]),fmt(s["baseline_mean_cosine"]),fmt(s["ridge_on_baseline_population"]),s["baseline_unseen_rows"]))
    body+=["","|Task|STATIC BF1|STATIC+TEACHER BF1|Difference (pp)|STATIC AUC|STATIC+TEACHER AUC|Estimable BF1/AUC folds|",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for t,s in summaries.items():
        if not s["signal"]:continue
        a,b=(s["signal"][k] for k in ("static","static_teacher"))
        body.append("|%s|%s|%s|%s|%s|%s|%d/%d|"%(t,fmt(a["buggy_f1_mean"],True),fmt(b["buggy_f1_mean"],True),fmt(s["paired_f1_delta"],True),fmt(a["auc_mean"]),fmt(b["auc_mean"]),b["f1_estimable"],b["auc_estimable"]))
    body+=["","The reported means weight estimable folds equally. See finalization/results.json and folds.csv for all folds, missing values and paired differences. These descriptive CPU diagnostics use frozen splits and do not establish HGT gains or generalization to a new independent dataset. High cosine similarity indicates high linear predictability but cannot rule out improved downstream optimization with a student model. A high mean baseline also suggests an effect of shared directions in the embeddings.",
        "","## 5. Implementation decisions, failures and limitations","",
        "The user approved two implementation clarifications. (1) Since NS-P6c2 had no ridge regression grid, alpha candidates and leakage prevention rules were fixed in advance. (2) The feature container requires a unique task_id per manifest. Each task therefore stores teacher/<task>/teacher.npz with a shared index and no changes to the container.",
        "Before sealing, the first preparation attempt failed because constructor/modifier fragments could not be parsed outside a contract. The file llm_v3_setup_attempt1/failure.json is retained. No model had been loaded or responses generated. A syntactic wrapper was added only for function body detection, leaving the actual prompt bytes unchanged. All 1,064 affected function instances parsed inside the wrapper, allowing preparation to finish.",
        "The known limitation of describe_v2 rule 8 for this.f() remains, as do the limited representation of unknown values by the Boolean external field and the constraints of single-role and root-variable abstractions. The template remained unchanged as explicitly requested. Function intents and summaries may still be wrong. Removing role does not resolve all semantic errors.",
        "The final experiments will run in a separate batch on a server with sufficient GPU memory. The local RTX 3050 with 4 GiB constrains only current development. This round does not automatically switch to a larger model or advance to NS-P8a.",
        "","## 6. Tests and commands used","",
        "Tests: "+str(sum(t["passed"] for t in tests))+" passed. Log summaries by suite: "+json.dumps([t["summary"] for t in tests],ensure_ascii=False)+". ",
        "SHA-verified historical experiment records: "+str(len(read(base/"old_artifacts.json")))+". Read-only 8H loading and frozen source verification passed. See frozen_audit.json. Model and backend verification continues to use the original asset seal.",
        "",
        "~~~bash",
        "python -B -m scripts.node_sem.llm_full prepare",
        "python -B -m scripts.node_sem.llm_full seal",
        "python -s -B scripts/node_sem/offline/llm_full.py --out scripts/node_sem/artifacts/llm_v3",
        "python -B -m scripts.node_sem.llm_teacher --out scripts/node_sem/artifacts/llm_v3",
        "python -s -B scripts/node_sem/offline/teacher_encode.py --out scripts/node_sem/artifacts/llm_v3",
        "python -B -m scripts.node_sem.p7c_diagnostics prepare",
        "python -B -m scripts.node_sem.p7c_diagnostics run",
        "~~~",
        "",
        "See launch.json and subsequent execution records for the actual interpreter, environment, PID and commands. Existing directories cannot be overwritten, so these commands cannot be repeated in place. Git archives only code, plans, reports, compact statistics and SHA indices. Weights, complete responses and vectors remain in WSL.",""]
    text="\n".join(body)
    report=ROOT/"scripts/node_sem/NS_P7C_REPORT.md"
    with report.open("x",encoding="utf8") as f:f.write(text)
    with (base/"REPORT.md").open("x",encoding="utf8") as f:f.write(text)
    date=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    short="\n\n## "+date+" NS-P7c completed (modified by Codex)\n\n"+diagnostics+". "+signal+".\n\nBoth pilot failures stand. Under the user decision in r26, this round completed the full 3B describe_v2 run, teacher vectors without role fields and required CPU diagnostics. No HGT or student was trained and no judge was run. NS-P8a did not begin. See scripts/node_sem/NS_P7C_REPORT.md. The user confirmed the ridge grid and per-task layout of teacher artifacts. Final experiments will run separately on a server with sufficient GPU memory. The local 4 GiB limit applies only to development.\n"
    docchecks=[]
    for name,prior in start["documents"].items():
        p=ROOT/name;raw=p.read_bytes()
        if hashlib.sha256(raw[:prior["bytes"]]).hexdigest()!=prior["sha256"]:
            raise ValueError("Historical document prefix changed")
        offset=len(raw)
        with p.open("a",encoding="utf8") as stream:
            stream.write("\n\n## 92. "+date+" NS-P7c implementation and decision log (Codex)\n\n"+text if name.startswith("docs/") else short)
        docchecks.append(check(p,offset,expect_cjk=False))
    docchecks += [check(report,expect_cjk=False),check(base/"REPORT.md",expect_cjk=False)]
    write(out/"doc_check.json",docchecks)
    write(out/"complete.json",dict(passed=True,report=reference(report),results=reference(out/"results.json"),
        tests=sum(t["passed"] for t in tests),HGT_training=0,student_training=0,NS_P8a_started=False))
    print(json.dumps(summaries,indent=2))


if __name__=="__main__":finalize()
