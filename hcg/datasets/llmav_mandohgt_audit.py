"""Consolidate pinned recheck and repair evidence without admitting disputed contracts.
The R2 notes are an independent local-context triage, not a full semantic audit.
"""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

FIRST_SHA = "6dc26fb7a7c40cb738688aea0f79da2332d9b30903dce960d4223a7d8fa737ca"
REPAIR_SHA = "0403c25b1ece35467b179d27c3f94067b9ca060d77b13031a3e9c0a4e48f9469"
MANIFEST_SHA = "3a84407147ea0a35508b76baa4f7cc053d2fbec429b959508d4e70b6d4329da9"
NOTES = json.loads(r'''{"0":["uncertain","Dividend transfer at 254; trace who controls _customerAddress, amount and caller authorization."],"1":["context_relevant","225 invokes transferFrom after the timestamp/lock-bypass guard at 224; authorization and time dependence are plausible, not proof of either class."],"2":["uncertain","18 is division a/b, not a non-arithmetic statement. Need denominator bounds and the arithmetic vulnerability definition."],"3":["no_direct_support","262 reads allowance; surrounding adjustment logic must establish a denial-of-service path rather than an ordinary balance read."],"5":["context_relevant","1537 obtains vesting-entry count used by loop at 1539; loop bound and reachable gas exhaustion require proof."],"7":["context_relevant","385 compares discount/start/end parameters next to the now-based guard at 384; trace whether the comparison itself depends on block time."],"8":["uncertain","581 is a reward cap inside state/token-manager restrictions; trace modifier authorization and arithmetic bounds, not just a lexical class match."],"10":["context_relevant","184/187/190 and 196/198 occur in bonus branches under outer time-window conditions. Control dependence makes context relevant; individual vulnerable statements remain unconfirmed."],"11":["uncertain","427 invokes transfer from an owner-gated time-lock path; inspect transfer restrictions and authorization of the ultimate state change."],"13":["uncertain","744 opens a multiline return, not a bare brace. Review the complete returned expression and the provenance of time-related state."],"15":["context_relevant","276 is a later else-if in a chain containing timestamp-dependent branches; control dependence is plausible."],"16":["context_relevant","491 checks start/end ordering; 718 checks tier participation after a now guard; 781/813 bound time parameters. Distinguish parameter validation and state-derived time dependence."],"18":["uncertain","404 is the mintExtendedTokens header, not an identified DoS sink; inspect full body and reachability. 376 orders start/newEnd parameters, not a direct timestamp read."],"20":["uncertain","247 is a constructor header. The function body, initialization expressions and bounds are needed before ruling on arithmetic."],"21":["no_direct_support","197 begins allowance's declaration; the shown signature and mapping return do not establish a time manipulation."],"22":["context_relevant","103 gates progress on lockOver() before the later external transfer/state update; inspect the complete call/state ordering for reentrancy."],"23":["no_direct_support","232 assigns decimals; adjacent owner initialization requires separate access-control analysis."],"24":["context_relevant","497 orders closing/opening time following timestamp guard 496; distinguish ordinary parameter check from time-sensitive behavior."],"25":["context_relevant","276 orders time parameters after a now condition; need a dependence path, not mere lexical adjacency."],"28":["context_relevant","333 begins a multiline return containing time checks at 334/335. Rejecting it solely as a brace is not justified."],"31":["no_direct_support","229 is freezeAccount declaration; shown body updates a boolean and does not establish arithmetic vulnerability."],"32":["context_relevant","385 is date ordering following a now-based gate. Verify actual timestamp dependence."],"35":["context_relevant","150 orders block-number bounds after a block.number guard. Class definition (block dependence vs timestamp manipulation) must be checked."],"36":["uncertain","543 orders ICO start/end under onlyOwner and preceding isIcoFinished logic; trace actual time source."],"41":["context_relevant","487 orders time parameters after a block.timestamp constraint; not independently proof of time manipulation."],"43":["no_direct_support","337 is renounceOwnership; displayed owner-reset body does not show a time source."],"45":["context_relevant","194 checks whitelist membership inside now-controlled presale bonus logic; control dependence requires review."],"46":["context_relevant","195 compares time parameters next to a now gate; actual time dependence unresolved."],"49":["context_relevant","367 checks end/start order following now guard; ordinary validation is not automatically a vulnerability."],"50":["uncertain","58 gates ambassadors using total balance and quota arithmetic; analyze reachable quota bypass and modifier semantics."],"51":["uncertain","163 combines release state and timestamp before transfer, following a loop; examine whether external transfer or loop can block progress."],"53":["no_direct_support","26 is approve's header and allowance assignment in the shown body; no direct arithmetic operation establishing the label."],"54":["uncertain","139 transfers value to fundsWallet; trace wallet assignment and calling permissions to decide access-control relevance."],"57":["context_relevant","16 is a hash-based authorization predicate following a tx.origin check; security of secret and caller binding require proof."],"58":["uncertain","180 checks ico_finish near a timestamp guard; trace writes to ico_finish and time dependence."],"61":["uncertain","180 uses mul and integer division by constants. Precision/truncation and overflow are distinct; verify actual arithmetic class and bounds."],"62":["context_relevant","206 divides by a dynamic exchange-rate price; 207 uses the derived result in a cap. Need denominator constraints and class definition."],"63":["context_relevant","389 orders closing/opening time after timestamp-based validation; establish dependency rather than assume vulnerability."],"64":["context_relevant","334 orders time parameters following now check; verify actual time dependency."],"66":["uncertain","116 tests code size at a network-specific address; full resolution/fallback path is needed to establish availability failure."],"67":["no_direct_support","334 checks sale cap, followed by now condition at 335; the cap test alone is not a time source."],"68":["context_relevant","143 is an else branch delimiter with control-flow context, not solely a brace. Review the complete time-tier branch."],"72":["no_direct_support","50 is a balance addition; displayed statement has no direct time source."],"73":["context_relevant","778 bounds time by endsAt adjacent to a now check; trace actual state dependence."],"74":["no_direct_support","130 bounds minted by supply; need a privilege/caller path for an access-control claim."],"77":["no_direct_support","113 defines a string symbol constant; displayed statement does not establish arithmetic."],"78":["uncertain","241 uses SafeMath-style subtraction after a balance check; inspect the actual library implementation, bounds and class."],"81":["context_relevant","257 tests strike price in a branch nested under time checks; control relevance is not direct proof."],"82":["uncertain","399 orders start/end parameters; trace their origin and subsequent time-based decisions."],"83":["context_relevant","454 writes unlockTime under an earlier now-based constraint; relevant state/control path requires analysis."],"84":["context_relevant","436 orders start/end; 567 orders start and input time after a now guard. Need trace of data provenance."],"85":["uncertain","73 transfers to a fixed icoHolder; permissionless trigger is not necessarily unauthorized recipient control. Inspect intended privilege and holder assignment."],"86":["no_direct_support","128 checks allowance adjacent to overflow check at 127; determine whether it contributes to arithmetic failure rather than assigning the neighboring label."],"88":["uncertain","232 closes a multiline expression; inspect the complete sale-return call, not the punctuation alone."],"89":["uncertain","91 pays icoHolder. Distinguish permissionless trigger from unauthorized balance/recipient control."],"92":["no_direct_support","248 checks positive funding goal before a time guard; no direct timestamp dependency shown."],"93":["uncertain","161/163 update balances in transfer-related code; trace caller authorization, allowance and state invariants."],"94":["uncertain","342 compares supplied start time with privateEndTime; trace time-variable provenance."],"95":["context_relevant","488 emits Refund in a refund path. It is not itself an external call; inspect balance reset and transfer ordering."],"96":["context_relevant","241 emits TokenPurchase near a wallet transfer. Event emission is not itself the reentrant sink."],"98":["context_relevant","334 orders time parameters after a now check; establish actual time dependence."],"100":["no_direct_support","70 emits Transfer after balance updates. The event is not the arithmetic calculation."],"101":["no_direct_support","104 adds to totaldeposited; inspect surrounding privilege restrictions before assigning access-control."],"105":["uncertain","317 is a minimum-selection comparison, not an arithmetic failure by itself; inspect callers and operands."],"108":["uncertain","96 checks block.number against race start plus deadline; distinguish block/time dependence from competing transaction ordering."],"109":["context_relevant","123 gates a branch containing send at 124; inspect return-value use and label granularity."],"112":["no_direct_support","72 assigns a string status near a balance addition; no arithmetic in the labelled statement itself."],"113":["context_relevant","30/36 gate payment branches; inspect sends and ignored returns within each branch. 52 accumulates a fee; it is not a low-level call."],"114":["context_relevant","82 records payouts after send at 81; possible consequence of ignoring a return, not the call itself."],"115":["no_direct_support","72 checks registration fee or preregistration; need a concrete arithmetic failure path."],"117":["uncertain","58 uses now and secretSum for a jackpot condition; distinguish randomness/time manipulation from transaction-order dependence."],"119":["uncertain","44 checks balance against payout amount; identify actual competing transactions and order-sensitive outcome before assigning front-running."],"120":["uncertain","117 tests dealAmount against a threshold after multiplication; establish competing transaction ordering rather than a numeric predicate alone."],"125":["no_direct_support","209 is a caller/owner modifier; shown predicate has no direct time source."],"127":["context_relevant","41 guards a branch containing send at 42; inspect whether return value is ignored and whether the annotation marks the control path."],"129":["uncertain","17 compares a random-number result with guess; examine random source and competing transactions before distinguishing front-running from randomness."],"130":["no_direct_support","22/23 are fallback declaration and throw; separate low-level calls at 11/16/17 must not be silently substituted."],"131":["uncertain","76 is owner guard before arithmetic at 77/78; 179 is send after time-related logic, not itself a clock read. Both need a full path."],"132":["uncertain","60 divides jackpot_ by minimumRollDiv; inspect divisor setters/bounds and label taxonomy."],"133":["uncertain","180 sends a stored balance; trace balance calculation before concluding arithmetic relevance."]}''')
EXPECTED = {"R2": 134, "R6": 135, "R7": 14, "R8": 10}
PASS = "cfg_cg_pass"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path, sha):
    assert digest(path) == sha, f"Unexpected input hash: {path}"
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--first", type=Path, required=True)
    p.add_argument("--repair", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    first = load(a.first / "recheck.json", FIRST_SHA)
    repair = load(a.repair / "repair.json", REPAIR_SHA)
    assert digest(Path("hcg/datasets/llmav_vetting.json")) == MANIFEST_SHA
    assert first["complete"] and repair["complete"]
    assert repair["prior_report_sha256"] == FIRST_SHA
    assert first["provenance"]["manifest_sha256"] == MANIFEST_SHA
    assert first["provenance"]["llmav_commit"] == repair["source"]
    assert first["provenance"]["git_head"] == repair["first_pass_commit"]
    for k, v in repair["versions"].items():
        assert first["provenance"]["versions"][k] == v
    f = {r["name"]: r for r in first["contracts"]}
    s = {r["name"]: r for r in repair["contracts"]}
    assert len(f) == len(first["contracts"]) == 293
    assert len(s) == len(repair["contracts"]) == 162
    assert set(s) == {n for n, r in f.items() if r["technical_status"] != PASS}
    assert collections.Counter(r["previous_rule"] for r in f.values()) == EXPECTED
    for folder, records in [(a.first, f), (a.repair, s)]:
        for n, r in records.items():
            assert json.loads((folder / "contracts" / (n + ".json")).read_text()) == r
            if r["technical_status"] == PASS:
                assert r["cfg_nodes"] > 0 and r["cg_nodes"] > 0
                if r.get("edits"):
                    assert digest(folder / "overlays" / n) == r["compiled_sha256"]
                    target_lines = set(x for m in (r["labels"], r["other_labels"]) for ls in m.values() for x in ls)
                    assert not target_lines.intersection(e["line"] for e in r["edits"])
    for n, r in s.items():
        for k in ("name", "original_sha256", "labels", "other_labels", "kind", "previous_rule"):
            assert r[k] == f[n][k], (n, k)
    totals = {k: collections.Counter() for k in EXPECTED}
    dispositions = collections.Counter()
    class_additions = collections.Counter()
    records = []
    for n, r in sorted(f.items()):
        last = s.get(n, r)
        ok = last["technical_status"] == PASS
        rule = r["previous_rule"]
        t = totals[rule]
        t["checked"] += 1
        t["first_pass"] += r["technical_status"] == PASS
        t["repair_pass"] += n in s and ok
        t["total_pass"] += ok
        t["failed"] += not ok
        if rule == "R2":
            disposition = "R2_label_review_hold"
        elif not ok:
            disposition = "technical_failure"
        elif n in s:
            disposition = "historical_semantics_hold"
        else:
            assert r["admission"] == "technical_candidate_only"
            assert all(r["target_line_coverage"].values())
            disposition = "strict_technical_candidate_not_admitted"
            class_additions.update(r["labels"].keys())
        dispositions[disposition] += 1
        records.append({"name":n, "rule":rule, "kind":r["kind"],
                        "labels":r["labels"], "other_labels":r["other_labels"],
                        "original_sha256":r["original_sha256"],
                        "first_status":r["technical_status"],
                        "final_status":last["technical_status"],
                        "all_target_lines_covered": ok and all(last["target_line_coverage"].values()),
                        "compiler":last.get("compiler"), "disposition":disposition,
                        "equivalence_evidence":last.get("equivalence_evidence")})
    review = []
    used = set()
    flag_counts = collections.Counter()
    label_count = 0
    position_contracts = set()
    for i, r in enumerate(r for _, r in sorted(f.items()) if r["previous_rule"] == "R2"):
        flags = []
        for reason in r["previous_reasons"]:
            m = re.search(r"(\w+) line (\d+)", reason)
            assert m, reason
            c, ln = m.group(1), int(m.group(2))
            coord = next(x for x in r["coordinates"][c] if x["line"] == ln)
            typ = coord["coordinate"]
            if typ in ("out_of_range","blank_or_comment","brace_only"):
                status = "coordinate_or_structure_issue"
                note = {"out_of_range":"Original coordinate is outside the pinned source; do not guess a replacement.",
                        "blank_or_comment":"Original coordinate has no executable statement; do not relocate automatically.",
                        "brace_only":"Original coordinate contains only a brace; exact statement localization is unestablished."}[typ]
                position_contracts.add(r["name"])
            else:
                status, note = NOTES[str(i)]
                used.add(str(i))
            flag_counts[status] += 1
            flags.append({"category":c, "line":ln, "prior_reason":reason,
                          "coordinate":typ,"code":coord["code"],"context":coord["context"],
                          "review_status":status,"context_note":note})
        final = s.get(r["name"],r)
        all_labels = []
        for c, xs in r["coordinates"].items():
            for x in xs:
                all_labels.append({"category":c,"line":x["line"],"coordinate":x["coordinate"],
                                   "code":x["code"],"cfg_covered": x["line"] in final.get("cfg_lines",[]),
                                   "disputed":any(y["category"]==c and y["line"]==x["line"] for y in flags)})
        label_count += len(all_labels)
        review.append({"name":r["name"],"original_sha256":r["original_sha256"],
                       "labels":r["labels"],"other_labels":r["other_labels"],"flags":flags,
                       "all_original_labels":all_labels,"technical_status":final["technical_status"],
                       "admission":"hold_pending_full_semantic_adjudication"})
    assert used == set(NOTES)
    assert len(review) == 134 and sum(flag_counts.values()) == 157 and label_count == 621
    summary = {"checked":293,"graph_pass":sum(t["total_pass"] for t in totals.values()),
               "graph_failed":sum(t["failed"] for t in totals.values()),"by_rule":totals,
               "dispositions":dispositions,"strict_class_additions":class_additions,
               "r2":{"contracts":len(review),"original_label_entries":label_count,
                     "flagged_entries":sum(flag_counts.values()),"flag_statuses":flag_counts,
                     "position_issue_contracts":len(position_contracts),"admitted":0},
               "base_manifest_sha256":MANIFEST_SHA,"source_commit":repair["source"],
               "first_report_sha256":FIRST_SHA,"repair_report_sha256":REPAIR_SHA,
               "no_semgraph_or_training_validation":True}
    a.out.mkdir(parents=True,exist_ok=True)
    for name, obj in [("summary.json",summary),("contracts.json",records),("r2_review.json",review)]:
        (a.out/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
    lines=["# Consolidated LLMAV MANDO-HGT audit","",
           "| Rule | Checked | First pass | Repair pass | Total pass | Failed |",
           "|---|---:|---:|---:|---:|---:|"]
    for k,t in totals.items():
        lines.append("| "+k+" | "+" | ".join(str(t[x]) for x in ("checked","first_pass","repair_pass","total_pass","failed"))+" |")
    lines += ["","## Dispositions",""] + [f"- {k}: {v}" for k,v in dispositions.items()]
    lines += ["","## R2 review","",f"- {len(review)} contracts; {label_count} original label entries; {sum(flag_counts.values())} original flagged entries.",
              f"- {len(position_contracts)} contracts have a coordinate/structure issue among flagged entries.",
              "- Local-context notes are independent triage, not a definitive vulnerability verdict.",
              "- All R2 contracts remain on hold; all labels unchanged.","",
              "No final dataset admission, deduplication/grouping, SemGraph V3 or training validation was performed."]
    (a.out/"REPORT.md").write_text("\n".join(lines)+"\n")
    print(json.dumps(summary,indent=2))
if __name__ == "__main__":
    main()
