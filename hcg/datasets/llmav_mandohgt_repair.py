"""Conservative second-pass syntax repair of the actual first-pass failures.

Only documented legacy modifier punctuation and specifically observed named
initializer trailing commas, plus one misplaced inserted pragma, are attempted.
No new placeholder, payable, arithmetic, authorization, or storage behavior
is synthesized. Compilation success never establishes cross-version semantics.
"""
import argparse
import collections
import concurrent.futures
import csv
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import traceback

from hcg.compiled import check, solidity
from hcg.datasets import llmav_mandohgt_recheck as first
from hcg.sources import repos
from mandohgt import config

ROOT = first.ROOT
FIRST_SHA = "736da3c4cec52ad57e0c756abb8ca7d4ddd75021"
EXPECTED = {"R2": 15, "R6": 124, "R7": 13, "R8": 10}
TRAILING = {
    "llmav_zv_0x723dff0e27cc38b80556f5e05dfdbdcb721654d7.sol",
    "llmav_zv_0x93eeabbe86d19bda39ea2d1049baf2c0878ded23.sol",
    "llmav_zv_0xac504e2a9c870a48de521ed513b251b1f7116dd9.sol",
    "llmav_zv_0xba2f1399df21c75ce578630ff9ed9285b2146b8d.sol",
    "llmav_zv_0xbf280a05a1aa9360fee28b61ba0b01abbf16ba49.sol",
}
MISPLACED = "llmav_zv_0x1d77340d3819007bbfd7fdd37c22bd3b5c311350.sol"
CHANGELOG = "https://www.soliditylang.org/blog/2016/09/08/solidity-0.4.0-release-announcement/"


def matching_brace(mask, start):
    depth = 0
    for i in range(start, len(mask)):
        depth += int(mask[i] == "{") - int(mask[i] == "}")
        if depth == 0:
            return i
    return None


def patch_source(name, text, protected):
    """Return (overlay, exact line edits, reasons); never touch a labelled line.

    Comments and string contents are masked before finding punctuation.
    A modifier's existing '_' is not a variable or a newly inserted placeholder.
    Only a bare placeholder before '}' is considered, with statement context.
    """
    protected = set(protected)
    mask = solidity._masked(text)
    changes = []
    blocked = []
    for match in re.finditer(r"(?<![\w$])modifier\s+[A-Za-z_$][\w$]*", mask):
        start = mask.find("{", match.end())
        semi = mask.find(";", match.end())
        if start < 0 or (0 <= semi < start):
            continue
        end = matching_brace(mask, start)
        if end is None:
            continue
        for hit in re.finditer(r"(?<![\w$.])_(?![\w$])(?=\s*\})", mask[start+1:end+1]):
            pos = start + 1 + hit.start()
            prefix = mask[start:pos].rstrip()
            if not prefix or not (prefix[-1] in "{;} )".replace(" ", "") or re.search(r"\belse$", prefix)):
                continue
            line = text.count("\n", 0, pos) + 1
            if line in protected:
                blocked.append({"line": line, "rule": "legacy_modifier_semicolon", "reason": "labelled line"})
                continue
            changes.append((pos+1, pos+1, ";", "legacy_modifier_semicolon"))
    if name in TRAILING:
        # Restrict removal to a named initializer and a final named field.
        # Tuples, arrays, parameter lists and missing tuple members are untouched.
        for m in re.finditer(r"\(\s*\{", mask):
            start = m.end()-1
            end = matching_brace(mask, start)
            if end is None or not re.match(r"\s*\)", mask[end+1:]):
                continue
            tail = mask[start+1:end].rstrip()
            if not tail.endswith(","):
                continue
            pos = start + 1 + len(tail) - 1
            line_start = mask.rfind("\n", 0, pos)+1
            if not re.fullmatch(r"\s*[A-Za-z_$][\w$]*\s*:\s*[^,{}]+,\s*", mask[line_start:pos+1]):
                continue
            line = text.count("\n", 0, pos)+1
            if line in protected:
                blocked.append({"line": line, "rule": "named_initializer_trailing_comma", "reason": "labelled line"})
                continue
            changes.append((pos, pos+1, "", "named_initializer_trailing_comma"))
    if name == MISPLACED:
        lines = text.split("\n")
        if (len(lines) >= 24 and lines[0].startswith("contract RockPaperScissors ")
                and lines[23].strip() == "pragma solidity >=0.4.0 <0.9.0;"):
            if {1,24} & protected:
                blocked.append({"line": 24, "rule": "misplaced_pragma", "reason": "labelled line"})
            else:
                start = sum(len(s)+1 for s in lines[:23])
                changes.extend([(0,0,lines[23].strip()+" ","misplaced_pragma"),
                                (start,start+len(lines[23]),"","misplaced_pragma")])
    edited = text
    changes = sorted(set(changes), reverse=True)
    reasons = collections.defaultdict(set)
    for start, end, value, reason in changes:
        line = text.count("\n",0,start)+1
        reasons[line].add(reason)
        edited = edited[:start]+value+edited[end:]
    before, after = text.split("\n"), edited.split("\n")
    if len(before) != len(after):
        raise AssertionError("line count changed")
    edits = []
    for line, (a,b) in enumerate(zip(before,after),1):
        if a == b:
            continue
        if line in protected or line not in reasons:
            raise AssertionError("unexpected or labelled edit")
        edits.append(dict(line=line, kind="manual", before=a, after=b,
                          after_chars=len(b), reason="+".join(sorted(reasons[line]))))
    return edited, edits, blocked


def strip_swarm(code):
    """Remove only recognized Solidity 0.4 Swarm metadata trailers, not code."""
    # a1 65 'bzzr0' 58 20 <32 bytes> 00 29
    return re.sub(r"a165627a7a72305820[0-9a-fA-F]{64}0029$", "", code)


def compiled_outputs(text, name, compiler):
    with tempfile.TemporaryDirectory() as directory:
        src = Path(directory)/name
        src.write_text(text, encoding="utf8")
        proc = subprocess.run([str(compiler), "--combined-json", "abi,bin,bin-runtime", name],
                              cwd=directory,capture_output=True,text=True,timeout=120)
        if proc.returncode:
            return {"error":proc.stderr[-1500:]}
        obj = json.loads(proc.stdout)
        outputs = {}
        for k,v in obj.get("contracts",{}).items():
            abi=v.get("abi")
            if isinstance(abi,str):
                abi=json.loads(abi)
            outputs[k.split(":")[-1]]={"abi":abi,
                "creation":strip_swarm(v.get("bin","")),
                "runtime":strip_swarm(v.get("bin-runtime",""))}
        return {"contracts":outputs}


def equivalence_evidence(original, repaired, name, prior, selected, store):
    """Evidence only: bytecode equality excludes recognized Swarm metadata.

    The initial compiler might not compile the original (pre-0.4 sources).
    Even a positive same-version comparison is not proof for a different solc.
    """
    candidates=[a.get("compiler") for a in prior.get("attempts",[])
                if a.get("graph") and a.get("step")!="unfixed"]
    old=next((v for v in candidates if v in store),None)
    if not old:
        return {"status":"original_native_compiler_not_established"}
    try:
        a=compiled_outputs(original,name,store[old])
        # The original pragma is retained for the same-compiler punctuation test.
        syntax, _, _=patch_source(name,original,())
        b=compiled_outputs(syntax,name,store[old])
        c=compiled_outputs(repaired,name,store[selected])
        def eq(x,y):
            return bool(x.get("contracts")) and x.get("contracts")==y.get("contracts")
        return dict(original_compiler=old,repaired_compiler=selected,
                    same_compiler_outputs_equal=eq(a,b),
                    selected_compiler_outputs_equal=eq(a,c),
                    errors={k:x["error"] for k,x in (("original",a),("syntax",b),("selected",c)) if "error" in x},
                    status="comparison_only_not_semantic_proof")
    except Exception as e:
        return {"status":"comparison_unavailable","error":repr(e)}


def one(prior, entry, label_root, csv_rows, store, store_dir, out):
    name=prior["name"]
    result=dict(name=name, previous_rule=prior["previous_rule"], first_status=prior["technical_status"],
                original_sha256=prior["original_sha256"], labels=prior["labels"],
                other_labels=prior.get("other_labels",{}),kind=prior["kind"],
                technical_status="not_run",admission="not_decided")
    try:
        text=first.read_source(label_root,name,entry,csv_rows)
        labels=dict(entry["labels"], **entry.get("other_labels",{}))
        protected={n for ns in labels.values() for n in ns}
        overlay,edits,blocked=patch_source(name,text,protected)
        result["syntax_edits"]=edits
        result["blocked_edits"]=blocked
        if not edits:
            result["technical_status"]="no_safe_syntax_repair"
            result["reason"]="No permitted punctuation/pragma edit; first-pass failure retained."
        else:
            fixed,history=first.attempt(name,overlay,text,labels,store,Path(sys.executable),
                                        store_dir,edits,5)
            result["attempts"]=history
            if fixed is None:
                result["technical_status"]="failed_after_repair"
            else:
                repaired=fixed.pop("text")
                result.update(fixed)
                result["compiled_sha256"]=first.sha(repaired.encode("utf8"))
                result["technical_status"]="cfg_cg_pass"
                result["target_line_coverage"]={c:not fixed["missed"][c] for c in entry["labels"]}
                result["equivalence_evidence"]=equivalence_evidence(text,repaired,name,prior,fixed["compiler"],store)
                result["admission"]="historical_compiler_semantics_review_required"
                if prior["previous_rule"]=="R2":
                    result["admission"]="independent_semantic_review_required"
                if not all(result["target_line_coverage"].values()):
                    result["line_projection_review_required"]=True
                p=out/"overlays"/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(repaired,encoding="utf8")
    except Exception as e:
        result["technical_status"]="indeterminate"
        result["error"]=repr(e)
        result["traceback"]=traceback.format_exc()
    first.write_json(out/"contracts"/(name+".json"),result)
    print(name,result["previous_rule"],result["technical_status"],len(result.get("syntax_edits",[])),flush=True)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--label-root",type=Path,required=True)
    p.add_argument("--solc",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any((out/"contracts").glob("*.json")):
        raise RuntimeError("refuse stale outputs")
    previous=json.loads(a.prior.read_text(encoding="utf8"))
    manifest=ROOT/"hcg/datasets/llmav_vetting.json"
    provenance=previous["provenance"]
    if (not previous["complete"] or provenance["git_head"]!=FIRST_SHA
            or provenance["manifest_sha256"]!=first.sha(manifest.read_bytes())):
        raise ValueError("incorrect first-pass artifact")
    rows=json.loads(manifest.read_text(encoding="utf8"))["contracts"]
    selected=[e for e in previous["contracts"] if e["technical_status"]=="failed"]
    if (dict(collections.Counter(e["previous_rule"] for e in selected))!=EXPECTED
            or len({e["name"] for e in selected})!=sum(EXPECTED.values())):
        raise ValueError("incorrect failure cohort")
    if repos.verify(a.label_root,("LLMAV",))["LLMAV"]!=first.SOURCE:
        raise ValueError("incorrect source pin")
    with (a.label_root/"LLMAV/csvs/sample_of_interest.csv").open(newline="",encoding="utf8") as h:
        csv_rows=list(csv.DictReader(h))
    store={v:(a.solc/("solc-"+v)).resolve() for v in config.compilers("B")}
    for v,path in store.items():
        if first.sha(path.read_bytes())!=config.solc_build(v)[1]:
            raise ValueError("compiler hash mismatch "+v)
    versions={k:importlib.metadata.version(k) for k in ("slither-analyzer","crytic-compile","networkx")}
    if sys.version_info[:2]!=(3,8) or versions!={"slither-analyzer":"0.8.0","crytic-compile":"0.2.0","networkx":"2.5.1"}:
        raise RuntimeError("not faithful environment")
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        jobs=[pool.submit(one,e,rows[e["name"]],a.label_root,csv_rows,store,a.solc.resolve(),out) for e in selected]
        for job in concurrent.futures.as_completed(jobs):
            results.append(job.result())
    counts=collections.defaultdict(collections.Counter)
    for e in results:
        counts[e["previous_rule"]][e["technical_status"]]+=1
        if e["technical_status"]=="cfg_cg_pass":
            counts[e["previous_rule"]]["all_target_lines_covered"]+=int(all(e["target_line_coverage"].values()))
    combined={"first_pass_commit":FIRST_SHA,"prior_report_sha256":first.sha(a.prior.read_bytes()),
              "git_head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
              "versions":versions,"source":first.SOURCE,"changelog":CHANGELOG,"counts":dict(counts),
              "complete":len(results)==sum(EXPECTED.values()),
              "contracts":sorted(results,key=lambda e:e["name"])}
    first.write_json(out/"repair.json",combined)
    md=["# Conservative legacy syntax repair", "",
        "Only explicit punctuation/pragma corrections were attempted. Cross-version semantic equivalence is NOT asserted. No original annotation or source was changed.", "",
        "| Rule | First-pass failed | Repaired CFG/CG pass | Failed after repair | No safe repair | Indeterminate | All target lines covered |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for rule,n in EXPECTED.items():
        c=counts[rule]
        md.append("| %s | %d | %d | %d | %d | %d | %d |"%(rule,n,c["cfg_cg_pass"],c["failed_after_repair"],
                  c["no_safe_syntax_repair"],c["indeterminate"],c["all_target_lines_covered"]))
    md+=["","All newly built overlays require independent semantic review; R2 is not admitted by this test.",""]
    (out/"REPORT.md").write_text("\n".join(md),encoding="utf8")
    print((out/"REPORT.md").read_text(),flush=True)
    if not combined["complete"] or any(e["technical_status"]=="indeterminate" for e in results):
        raise RuntimeError("incomplete or indeterminate recheck")


if __name__=="__main__":
    main()
