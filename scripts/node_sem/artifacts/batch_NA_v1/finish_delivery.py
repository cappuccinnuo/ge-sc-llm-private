"""Post-completion documentation/archive only; never imports or runs training.
Waits for the sealed N-A controller to finish, verifies immutable evidence,
writes the requested report and append-only records, then commits an explicit
small-file allowlist locally. No push, retry, GPU operation or metric selection.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import traceback

ROOT = Path(__file__).resolve().parents[4]
BATCH = Path(__file__).resolve().parent
REPORT = ROOT / "scripts/node_sem/NS_P5A_REPORT.md"
DOCS = ("HANDOVER.md", "docs/training_changes_2026-10-07.md", "scripts/node_sem/PROGRESS.md")
MARKER = "NS-P5A_FINAL_DELIVERY_V1"

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    return h.hexdigest()

def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))

def check(r):
    p = Path(r["path"])
    if digest(p) != r["sha256"]:
        raise ValueError("SHA mismatch: " + str(p))
    return p

def write(path, value):
    with Path(path).open("x", encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, indent=2)
        f.write("\n")

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT)] + list(args), text=True).strip()

def need_complete():
    s = read(BATCH / "controller_status.json")
    if s["state"] != "complete" or s["completed"] != 240 or s.get("error"):
        raise ValueError("Full controller completion required before final delivery")
    return s

def render(result, evidence):
    primary = next(r for r in result["paired"] if r["task_id"] == "reentrancy_node"
        and r["graph"] == "G3R" and r["name"] == "S4" and r["baseline_name"] == "S0o"
        and r["checkpoint"] == "best")
    lines = ["# NS-P5A — Full N-A experimental report for the original-name view", "",
        "This preregistered pilot batch ran locally on an RTX3050 with TF32 enabled by default. All 240/240 formal training runs and 120/120 post-training attention diagnostics passed acceptance checks. As arranged by the user, a separate replication batch will run on a server with sufficient GPU memory for the final experiments. The local 4 GiB limit applies to current development only. We will report any discrepancies between the batches without pooling them or selecting the better result.", "",
        "Edited by Codex. Input code HEAD " + evidence["input_head"] + ".", "",
        "## Scope of completed work", "",
        "- Four tasks, 5 folds for contracts and 10 for nodes, {S0o,S1o,S2,S4} × {G0,G3R}, seed=1, for 240 separate formal fits. The two preliminary pilots count toward these 240 fits.",
        "- Original-name features, a fixed L-audit label view and grouped nested splits. The inner_val loss determined early stopping and selection of the best checkpoint at the strict minimum. Scoring on outer_test occurred only after training. Forward passes used the entire fixed graph, precluding any claim of independent external testing.",
        "- The original graphs, DFG/HGT/tokenizer, labels, folds, initialization and training configuration were retained. Formal runs allowed up to 50 epochs without the single-epoch acceptance override. Separate outputs preserve best and last results, fold means and pooled OOF estimates, and supplementary results using the original labels.",
        "- Anonymized 8H provided only the initial state at step zero and a historical reference. Anonymized scores were excluded from the paired original-name baseline. G0+S4 retains DFG-derived features and therefore cannot serve as a completely DFG-free control.", "",
        "## Main results", "",
        "| Task | Graph/configuration | Mean best-checkpoint Buggy-F1 across folds (%) | Sample SD |",
        "|---|---|---:|---:|"]
    for r in result["aggregates"]:
        if r["checkpoint"] == "best" and r["metric"] == "buggy_f1":
            lines.append("| {} | {} | {:.4f} | {:.4f} |".format(r["task_id"], r["profile"], r["mean"], r["sample_sd"]))
    lines += ["", "For the preregistered primary endpoint, reentrancy nodes on G3R, S4−S0o = **{:+.4f} percentage points** with a descriptive 95% bootstrap interval of [{:+.4f}, {:+.4f}]. Across 10 folds, improved/tied/declined = {}/{}/{}.".format(
        primary["difference_mean_pp"], *primary["bootstrap_ci95_pp"], primary["improved"], primary["tied"], primary["worsened"]),
        "The raw Wilcoxon p-value for this comparison was {:.6g}, with Holm-adjusted p = {:.6g} across the four preregistered comparisons. Training sets overlap across folds. A single seed cannot establish independent replication or a causal contribution from semantic features.".format(
            primary["p_raw"], result["holm"]["p_adjusted"]["S4-S0o"]), "",
        "S* = {}, fixed solely on inner_val, serves as a reference. S4 remains the preregistered configuration.".format(result["selection"]["selected"]), "",
        "## Acceptance checks and resource use", "",
        "- All 32/32 carriers and corresponding same-seed models matched bit for bit. Across 6/6 informal CPU acceptance fits (1/2/2 epochs on each of two paths), histories, parameters, Adam and scheduler states, and predictions matched.",
        "- Unit regression tests yielded 3759 passes, 0 failures, 0 skips and 42 pre-existing warnings. The total includes 37 targeted tests.",
        "- Each of the 240 formal receipts was checked against inputs, configuration, initialization, checkpoints and exported files. Device type and default TF32 settings matched. All 120 attention diagnostics on best checkpoints ran in eval mode without training or changes to weights.",
        "- Formal fits accumulated {:.2f} wall-clock hours. Peak PyTorch memory allocated was {:.1f} MiB and peak reserved memory was {:.1f} MiB. Minimum device-wide free memory across tasks was {:.1f} MiB. A total of {} fits were flagged memory_tight. Substage timings overlap and cannot be summed.".format(
            evidence["fit_wall_seconds"]/3600, evidence["max_allocated_mib"], evidence["max_reserved_mib"],
            evidence["min_free_mib"], evidence["memory_tight_fits"]),
        "- Records include {} formal failures and {} external interruptions. Failure evidence was preserved. Only confirmed external terminations qualified for an approved rerun, at most once.".format(
            evidence["failures"], evidence["external_interruptions"]), "",
        "## Decisions and limitations", "",
        "The user authorized two formal pilots for reentrancy nodes and contracts, followed by the remaining 39 primary-comparison fits. Only the new execution_revision records this order. The original plan/seal remains unchanged.",
        "S0o uses the original token. S1o, S2 and S4 are sealed feature configurations. The new carrier fast path removes only redundant checks. Formal training still calls the frozen trainer.fit. CPU equivalence checks confirmed that the computation was unchanged.",
        "Attention statistics are reported by relation and head, distinguishing the obligatory weight of 1 for a single neighbor from concentration among multiple neighbors. Gate distributions are inapplicable because N-A includes no gated configuration.",
        "Stratification by SolidiFI and non-SolidiFI is descriptive. L-audit has no established gold-standard status. Wilson intervals apply only to precision and recall. BF1 is reported as a point estimate. Original names may retain clues to injection markers, limiting interpretation of scores as a measure of vulnerability semantics alone.",
        "This round excluded N-B, multiple seeds, the main anonymized experiment, full seven-class coverage, server training and new graph or model extensions. No automatic push occurred.", "",
        "## Files and commands executed", "",
        "The main outputs are under scripts/node_sem/artifacts/batch_NA_v1/. Details appear in reports/REPORT.md, report.json, best_fold_means.csv, last_fold_means.csv, paired.csv, pooled_oof.csv, errors.csv, nonSolidifi_nodes.csv, resources.csv, prediction_changes.json and relation_support_gradients.json.",
        "The execution_revision.json and authorization.json files bind this round separately. The selection.json file was sealed before outer results were read. Integrity indices are complete.json and attention/complete.json. Large artifacts such as weights and NPZ files remain in WSL without additional copies on drive C.", "",
        "```bash", "conda activate mando", "cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11",
        "export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64",
        "export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2",
        "CUDA_VISIBLE_DEVICES='' python -m scripts.node_sem.p5a_acceptance carriers",
        "CUDA_VISIBLE_DEVICES='' python -m scripts.node_sem.p5a_acceptance cpu",
        "CUDA_VISIBLE_DEVICES='' python -m pytest -q -p no:cacheprovider scripts/node_sem/tests",
        "CUDA_VISIBLE_DEVICES='' python -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests",
        "CUDA_VISIBLE_DEVICES='' python -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py",
        "CUDA_VISIBLE_DEVICES='' python -m scripts.node_sem.batch_na_controller seal",
        "# The seal already exists and cannot be recreated. See launch.json for the actual tmux launch command.",
        "CUDA_VISIBLE_DEVICES=0 python -m scripts.node_sem.batch_na_controller run",
        "```", "", "Work stopped after the N-A report. The next batch did not start automatically.", ""]
    return "\n".join(lines), primary

def finalize():
    need_complete()
    delivery = read(BATCH / "delivery_revision.json")
    for item in delivery["sources"] + delivery["documents_before_final_append"]:
        check(item)
    if (BATCH / "delivery_complete.json").exists():
        raise ValueError("Delivery already completed; do not overwrite")
    revision = read(BATCH / "execution_revision.json")
    auth = read(BATCH / "authorization.json")
    check(auth["execution_revision"]); check(revision["plan"]); check(revision["seal"])
    plan = read(BATCH / "plan.json")
    for rel, sha in dict(plan["runtime"], **revision["runtime"]).items():
        if digest(ROOT / rel) != sha:
            raise ValueError("Frozen runtime differs: " + rel)
    for reference in revision["gates"].values():
        if not read(check(reference))["passed"]:
            raise ValueError("Acceptance gate failed")
    final = read(BATCH / "complete.json")
    if final["formal_fits"] != 240 or not final["passed"] or len(final["receipts"]) != 240:
        raise ValueError("Formal matrix incomplete")
    receipts = [read(check(r)) for r in final["receipts"]]
    keys = [(r["job"]["task_id"], r["job"]["profile"], r["job"]["name"], r["job"]["fold"]) for r in receipts]
    if len(set(keys)) != 240:
        raise ValueError("Duplicate formal identity")
    for r in receipts:
        if r["actual_device"] != r["job"]["device_policy"]:
            raise ValueError("Device comparison differs")
        for item in r["artifacts"]:
            check(item)
    attention = read(BATCH / "attention/complete.json")
    if not attention["passed"] or attention["count"] != 120 or len(attention["artifacts"]) != 120:
        raise ValueError("Attention matrix incomplete")
    for item in attention["artifacts"]:
        check(item)
    report_receipt = read(BATCH / "reports/receipt.json")
    for item in report_receipt["artifacts"]:
        check(item)
    result = read(BATCH / "reports/report.json")
    if not result["passed"] or result["formal_fits"] != 240 or result["selection"]["outer_test_used"]:
        raise ValueError("Report/selection identity differs")
    before = read(BATCH / "before_P5A.json")
    for name, old in before["documents"].items():
        if hashlib.sha256((ROOT/name).read_bytes()[:old["size"]]).hexdigest() != old["sha256"]:
            raise ValueError("Historical document prefix differs: " + name)
    ev = dict(input_head=before["head"], formal_fits=240, attention_evals=120,
        fit_wall_seconds=sum(r["total_seconds"] for r in receipts),
        max_allocated_mib=max(r["resources"]["peak_allocated_mib"] for r in receipts),
        max_reserved_mib=max(r["resources"]["peak_reserved_mib"] for r in receipts),
        min_free_mib=min(r["resources"]["minimum_free_mib"] for r in receipts),
        memory_tight_fits=sum(bool(r["resources"]["memory_tight"]) for r in receipts),
        failures=len(list((BATCH/"runs").glob("*/attempt_*/failure.json"))),
        external_interruptions=len(list((BATCH/"runs").glob("*/attempt_*/external_interruption.json"))),
        finalized_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    report_text, primary = render(result, ev)
    with REPORT.open("x", encoding="utf8") as f:
        f.write(report_text)
    title = "\n\n## NS-P5A N-A completed in full (edited by Codex)\n\n<!-- " + MARKER + " -->\n\n"
    body = ("All 240/240 formal original-name fits and 120/120 G3R attention evaluations at the best checkpoint passed acceptance. The two formal pilots count toward the 240 fits and were each run only once. "
        "All 32 carrier/model pairs passed bitwise checks and 6 CPU fits passed equivalence checks. Unit regression tests yielded 3759 passes, 0 failures or skips and 42 pre-existing warnings. "
        "The formal configuration matched every field of the plan. All checkpoint and prediction reload checks and device/TF32 consistency checks passed.\n\n"
        "For the primary endpoint, reentrancy nodes on G3R, S4−S0o was {:+.4f} percentage points, with {}/{}/{} folds improving/tying/declining and Holm-adjusted p={:.6g}. "
        "S*={} was selected solely on inner_val. Results distinguish best from last, fold means from OOF, and original labels from L-audit. "
        "See NS_P5A_REPORT.md and batch_NA_v1/reports for full tables, limits of inference and commands.\n\n"
        "The final server replication will use the same preregistration in a separate batch. The local 4 GiB limit applies only to current work. The batches will remain separate without selection of the better result. "
        "This round excluded N-B, multiple seeds, seven-class expansion and server runs. No automatic push occurred.\n").format(
            primary["difference_mean_pp"], primary["improved"], primary["tied"], primary["worsened"],
            result["holm"]["p_adjusted"]["S4-S0o"], result["selection"]["selected"])
    sizes = {}
    for name in DOCS:
        p = ROOT/name
        if MARKER in p.read_text(encoding="utf8"):
            raise ValueError("Final record already present: " + name)
        sizes[name] = p.stat().st_size
        extra = ""
        if name.startswith("docs/"):
            extra = ("\n### 85.5 Supplementary final acceptance record\n\n" + json.dumps(ev, ensure_ascii=False, indent=2) +
                "\n\nThis section follows the earlier record stating that acceptance checks and training had yet to begin. It preserves that historical status. "
                "execution_revision SHA=" + digest(BATCH/"execution_revision.json") +
                ". The original plan/seal SHA values remain as recorded in §85.1. Counts of formal failures and external interruptions include preserved incidents. Reruns do not count as new seeds. "
                "Only after controller completion and verification of the 240/120 indices and file SHA values does the finalization script write the report, append the documentation and commit locally. It performs no training, leaves previous artifacts intact and does not launch the next batch.\n")
        with p.open("a", encoding="utf8") as f:
            f.write(title + body + extra)
    python = "/home/zhao/miniconda3/envs/mando/bin/python"
    subprocess.run([python, "-B", "-m", "scripts.node_sem.doc_check",
        str(REPORT)] + [str(ROOT/n)+":"+str(sizes[n]) for n in DOCS],
        cwd=str(ROOT), check=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CUDA_VISIBLE_DEVICES=""))
    write(BATCH/"delivery_evidence.json", ev)
    write(BATCH/"delivery_documents.json", dict(files=[dict(path=str(p),sha256=digest(p))
        for p in [REPORT]+[ROOT/n for n in DOCS]], old_sizes=sizes))
    # Stage only reviewed NodeSem code/docs and compact evidence, never checkpoints or user changes.
    if git("rev-parse", "HEAD") != before["head"] or git("diff", "--cached", "--name-only"):
        raise ValueError("HEAD/index changed: reports complete, local commit requires review")
    code = ["na_carrier.py","batch_na_worker.py","batch_na_controller.py","p5a_acceptance.py","reporting.py","na_attention.py",
            "tests/test_batch_na_worker.py","tests/test_na_reporting.py","NS_P5A_REPORT.md"]
    paths = [ROOT/"scripts/node_sem"/n for n in code] + [ROOT/n for n in DOCS] + [Path(__file__)]
    names = ["execution_revision.json","authorization.json","decisions_P5A.json","power_check.json",
        "pilot_acceptance.json","complete.json","selection.json","selection.seal.json","launch.json",
        "delivery_evidence.json","delivery_documents.json","delivery_revision.json",
        "acceptance/carriers/carrier_proof.json","acceptance/cpu/cpu_proof.json",
        "acceptance/regressions_final.json","acceptance/comparator_provenance.json",
        "attention/complete.json"]
    paths += [BATCH/n for n in names if (BATCH/n).is_file()]
    paths += [p for p in (BATCH/"reports").iterdir()
        if p.is_file() and p.suffix in (".md",".json",".csv") and p.stat().st_size < 5000000]
    for p in paths:
        p.resolve().relative_to(ROOT)
        if p.stat().st_size >= 10000000:
            raise ValueError("Unexpected large archive file: " + str(p))
    subprocess.run(["git","-C",str(ROOT),"add","-f","--"]+
        [str(p.relative_to(ROOT)) for p in paths], check=True)
    subprocess.run(["git","-C",str(ROOT),"diff","--cached","--check"],check=True)
    subprocess.run(["git","-C",str(ROOT),"commit","-m","Complete NS-P5A original-name N-A execution and results"],check=True)
    write(BATCH/"delivery_complete.json",dict(passed=True,commit=git("rev-parse","HEAD"),
        report=dict(path=str(REPORT),sha256=digest(REPORT)),pushed=False,
        completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))

def main():
    p=argparse.ArgumentParser();p.add_argument("--wait",action="store_true");a=p.parse_args()
    if a.wait:
        while True:
            s=read(BATCH/"controller_status.json")
            if s["state"]=="stopped":
                raise RuntimeError("Controller stopped; no successful final delivery claimed")
            if s["state"]=="complete":break
            # Read-only polling; does not inspect scores before training completes.
            time.sleep(30)
    finalize()

if __name__=="__main__":
    try: main()
    except BaseException as error:
        failure=BATCH/("delivery_failure_"+str(os.getpid())+".json")
        if not failure.exists():
            write(failure,dict(error=repr(error),traceback=traceback.format_exc()))
        raise
