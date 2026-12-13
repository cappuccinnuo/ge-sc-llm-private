"""Render final Markdown tables directly from the checked machine-readable results."""
from collections import Counter
import json
from pathlib import Path

from population import ART, OUT, load, sha256


def table(headers, rows):
    cells = [headers, ["---"]*len(headers)] + list(rows)
    return "\n".join("| " + " | ".join(map(str,row)) + " |" for row in cells)


def ratio(m):
    return str(m["numerator"])+"/"+str(m["denominator"])


def summary(m):
    return ", ".join(str(k)+" "+str(v) for k,v in sorted(m.items()) if v) or "0"


def main():
    policy = load(OUT/"policy.json")
    selected = policy["policy"]
    real = load(OUT/"external_summary.json")
    bench = load(OUT/"benchmark_summary.json")
    assert bench["policies"] == [selected] and bench["limit"] == policy["limit"]
    data = bench["scores"][selected]
    lines = ["### Version selection on the development set and per-unit combination limit", "",
             "The frozen rule is `"+selected+"`. Each unit permits at most "+str(policy["limit"])+" dependency version combinations to be compiled. "
             "The primary criterion compares the number of D3 successes under the three rules on the real-world development set. Secondary criteria on development samples with missing packages include compilation, the primary kept metric and library file bytes. "
             "K is the maximum number of combinations actually compiled across successful development units under the selected rule. It covers every position checked for these units.", ""]
    rows = []
    assembly = {key: [] for key in policy["comparison"]}
    development = OUT/"real_dev.jsonl"
    assert sha256(development) == policy["dev_measurement_sha256"]
    with development.open(encoding="utf8") as observations:
        for row in map(json.loads, observations):
            if row["compiled_combinations"] == 0 and row["step3_seconds"] > 0:
                assembly[row["rule"]].append(row["step3_seconds"])
    for p,d in policy["comparison"].items():
        b = d["package_dev"]
        h = policy["uncapped_measurements"][p]
        totals = sum(int(k)*v for k,v in h["histogram"].items())
        rows.append([p,str(d["real_d3"])+"/"+str(d["real_units"]),totals,b["compiled"],ratio(b["main"]["kept"]),
                     str(b["original_package_files"]["equal"])+"/"+str(b["original_package_files"]["total"])])
    lines += [table(["Rule","Real-world development D3","Total combinations compiled","Benchmark successes / 8","Primary kept","Identical library files"],rows),"",
              "See `real_dev.jsonl` and `policy.json` for the position of the first success, actual attempts, timing and distribution for each unit.", "",
              "The table covers development runs with a recorded duration for step 3 and 0 combinations compiled. Times include dependency filtering, assembly and receipt writing. K limits only actual compilations.","",
              table(["Rule","Runs","Total step 3 time (s)","Longest run (s)"],
                    [[p,len(times),round(sum(times),2),round(max(times,default=0),2)] for p,times in assembly.items()]),"",
              "### Benchmark on damaged inputs after freezing the rule", "",
              "The table pools numerators and denominators. Denominators for CFG edges and calls use the union of retained facts. See `benchmark_summary.json` and `benchmark.jsonl` for per-unit means, change levels and individual sample scores.", ""]
    rows, wrapped, names = [], [], []
    for split, groups in sorted(data.items()):
        for op, item in sorted(groups.items()):
            n=item["units"]
            exact_rate = f"{item['exact']}/{n} ({item['exact']/n:.1%})"
            names.append([split,op,summary(item["names"]),summary(item["change_levels"])])
            if op=="standard_json_input":
                wrapped.append([split,n,item["compiled"],item["recovered_nodes"],item["lost"],item["added"],exact_rate])
                continue
            a,b=item["main"],item["surviving"]
            rows.append([split,op,n,item["compiled"],ratio(a["kept"]),ratio(b["kept"]),
                         ratio(a["cfg_edges"]),ratio(b["cfg_edges"]),ratio(a["calls"]),ratio(b["calls"]),
                         item["removed_by_repair"],exact_rate])
    lines += [table(["Split","Operator","Unit","Compilation and D3","Primary kept","Surviving kept","Primary CFG","Surviving CFG","Primary calls","Surviving calls","Removed by repair","exact"],rows),"",
              "The following statistics cover standard JSON wrappers.","",
              table(["Split","Unit","Compilation and D3","Recovered nodes","lost","added","exact"],wrapped),"",
              table(["Split","Operator","Name status","Change level"],names),""]
    br=[]
    for split,group in sorted(data.items()):
        item=group["unresolved_package_import"]["original_package_files"]
        br.append([split,item["equal"],item["total"],round(item["ratio"],4)])
    controls = []
    for item in sorted(bench["negative_control_successes"], key=lambda x:(x["operator"], x["split"], x["unit_id"])):
        paths = [path for step in item["accepted"] if step["step"] == 4 for path in step.get("path_search", [])
                 if path.get("selected") and Path(path["selected"]).name.casefold() == Path(path["path"]).name.casefold()]
        controls.append([item["operator"], item["split"], item["unit_id"],
                         ", ".join(str(step["step"]) for step in item["accepted"]), len(paths)])
    control_list = (table(["Operator","Split","Unit","Accepted steps","Selected project paths with matching filenames"], controls) if controls
                    else "Across the three control operators, 0 samples succeeded because the project already contained a file with the same name.")
    lines += [table(["Missing-package split","Byte-identical files","Original library files","Ratio"],br),"",
              "Steps 2–4 use project files, offline releases and verifiable import paths. They usually leave failures caused by deleted sources, invalid I/O paths or modified pragmas unresolved. The three control operators yielded "+str(len(bench["negative_control_successes"]))+
              " successes. For the original modifications and evidence for each path, see `negative_control_successes` in `benchmark_summary.json`.","",control_list,
              "","### Real-world corpora and locked-version reference","",
              "Of the 9,138 units originally targeted by primary cause, "+str(real["d3"])+" passed production D3 and "+str(real["truncated"])+
              " reached the limit on combinations actually compiled. The following table groups them by the final accepted step and the lowest identity tier used in this run.",""]
    groups={}
    for r in real["groups"]:
        key=r["corpus"],r["step"],r["tier"]
        c=groups.setdefault(key,Counter())
        c["units"]+=r["units"]
        if r["d3"]: c["d3"]+=r["units"]
        if r["truncated"]: c["truncated"]+=r["units"]
    lines += [table(["Corpus","Final step","Identity","Unit","D3","Truncated"],
                    [list(k)+[v["units"],v["d3"],v["truncated"]] for k,v in sorted(groups.items())]),"",
              "All 73 T1 units came from the same test project. All three rules ran after masking versions and manifest ranges. The reference denominator includes unrepaired units.","",
              table(["Rule","Reference count","D3","Locked version matched","Versions match or closure files are byte-identical","Truncated"],[
                    [k,v["units"],v["d3"],v["versions"],v["version_or_bytes"],v["truncated"]]
                    for k,v in sorted(real["masked_t1_by_policy"].items())]),""]
    lines += ["The following table counts successful units by the steps actually accepted. A single repair may use several steps in sequence. Adding the rows would therefore overcount successes.","",
              table(["Corpus","Accepted step","Units ultimately passing D3"],[
                    [r["corpus"],r["step"],r["units"]] for r in real["successful_units_by_accepted_step"]]),""]
    old_table=load(ART/"cp4_1_v1/cp3_failure_summary.json")
    new_table=real["failure_table"]
    before, after = old_table["primary"], new_table["primary"]
    for t in (old_table, new_table):
        assert sum(t["primary"]["total"].values())+sum(t["non_solidity_by_corpus"].values())+sum(t["unmeasured_by_corpus"].values())==31307
    old_categories = {r["category"]:r["units"] for r in before["category_unit_counts"]}
    new_categories = {r["category"]:r["units"] for r in after["category_unit_counts"]}
    lines+=["Recounting the same 31,307 inputs under CP3.1 changed the measurable denominator from "+str(sum(before["total"].values()))+
            " to "+str(sum(after["total"].values()))+". Before repair, "+str(sum(before["remaining_failures"].values()))+" units failed. After repair the count was "+
            str(sum(after["remaining_failures"].values()))+". A unit may have multiple primary causes. Language exclusions and unmeasured units are recorded separately in `external_summary.json`.","",
            table(["Remaining primary cause","Before repair","After repair"],[[k,old_categories.get(k,0),new_categories.get(k,0)]
                for k in sorted(set(old_categories)|set(new_categories))]),""]
    with (OUT/"final_tables.md").open("x",encoding="utf8") as fp:
        fp.write("\n".join(lines))


if __name__=="__main__":
    main()
