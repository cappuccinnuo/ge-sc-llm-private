"""Per-file report of a compiled view: what was changed in each file, and why.

    python -m hcg.compiled.report --previous OLD_OVERLAY.json --out REPORT.md

Covers the files the previous overlay left out (``unfixed``/``unbuildable``): for each,
the outcome, the compiler, every changed line, where every imported file came from,
the hand decisions with their reasons (``hcg.compiled.manual``), and, for a file
still left out, why.
"""
import argparse
import json
from collections import Counter, OrderedDict
from pathlib import Path

from hcg.compiled import build, manual

EXCLUDED = ("unfixed", "unbuildable")
STEPS = OrderedDict([
    ("pragma", "pragma pinned to a release the pragma admits"),
    ("imports", "imported files flattened onto one unlabelled import line"),
    ("pragma-outside", "pragma pinned to a release outside its range"),
    ("imports-relaxed", "imports flattened; an imported file's own pragma not enforced"),
])


def _short(text, limit=110):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def _provenance(sources):
    """Lines summarising where the flattened files came from, grouped."""
    groups = OrderedDict()
    for record in sources:
        kind = record["kind"]
        if kind == "DAppSCAN":
            key = "DAppSCAN `%s`" % "/".join(record["path"].split("/")[2:4])
        elif kind == "GitHub":
            key = "GitHub `%s@%s`" % (record["repository"], record["commit"][:12])
        elif kind == "npm":
            key = "npm `%s@%s`" % (record["package"], record["version"])
        else:
            key = "URL `%s`" % record.get("url", "?")
        groups[key] = groups.get(key, 0) + 1
    return ["%s: %d file%s" % (k, n, "" if n == 1 else "s") for k, n in groups.items()]


def _edits(entry):
    lines = []
    imports = sorted(e["line"] for e in entry["edits"] if e["kind"] == "imports")
    for e in entry["edits"]:
        if e["kind"] == "pragma":
            lines.append("line %d: `%s` → `pragma solidity %s;`" % (e["line"], _short(e["before"], 70),
                                                                   entry["compiler"]))
        elif e["kind"] == "manual":
            lines.append("line %d (hand edit): %s" % (e["line"], e.get("reason", "")))
        elif e["kind"] == "rename":
            pairs = ", ".join("`%s` → `%s`" % kv for kv in e["names"].items())
            where = "every imported file" if e["package"] == "*" else "the files of `%s`" % e["package"]
            lines.append("renamed in %s (not in this file): %s" % (where, pairs))
    if imports:
        bundle = [e for e in entry["edits"] if e["kind"] == "imports" and e["after_chars"]]
        target = bundle[0]["line"] if bundle else imports[0]
        rest = [n for n in imports if n != target]
        lines.append("line %d: import directive replaced by the imported code (%d characters, one line)"
                     % (target, bundle[0]["after_chars"] if bundle else 0))
        if rest:
            lines.append("line%s %s: import directive%s emptied" % ("s" if len(rest) > 1 else "",
                                                                    ", ".join(map(str, rest)),
                                                                    "s" if len(rest) > 1 else ""))
    return lines


def file_section(origin, entry, previous):
    name = entry["name"]
    labels = entry.get("labels", {})
    roles = ("buggy in %s" % ", ".join(sorted(labels))) if labels else "clean in every category it appears in"
    source = "DAppSCAN" if entry["source"].startswith("DAppSCAN") else entry["source"]
    out = ["### %s" % name, "",
           "- Source: %s, %s; `%s`" % (source, roles, origin.split("cleaned_SWCsource/")[-1]),
           "- Before: %s — %s" % (previous["step"], _short(previous.get("error") or "", 160))]
    step = entry["step"]
    if step in EXCLUDED:
        reason = manual.LEFT_OUT.get(name)
        if step == "unbuildable":
            out.append("- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** "
                       "(left out of MANDO-HGT builds): %s" % _short(entry.get("error") or "", 200))
        else:
            out.append("- **Left as it is.** %s" % (reason or _short(entry.get("error") or "", 200)))
        if step == "unbuildable" and entry.get("sources"):
            out.append("- Imports resolved: " + "; ".join(_provenance(entry["sources"])))
        return out + [""]
    out.append("- **Fixed** (%s), compiler %s%s" % (STEPS.get(step, step), entry["compiler"],
               "; graph built: %d CFG nodes" % entry["graph_nodes"]["cfg"] if entry.get("graph_nodes") else ""))
    out.append("- Changes to the file:")
    out += ["  - %s" % line for line in _edits(entry)] or ["  - none"]
    if entry.get("sources"):
        out.append("- Imported files (%d): %s" % (len(entry["sources"]), "; ".join(_provenance(entry["sources"]))))
    for spec, choice in manual.SOURCES.get(origin, {}).items():
        out.append("- Hand-chosen source%s: %s" % ("" if spec == "*" else " for `%s`" % spec, choice["reason"]))
    flat = sorted({n for ls in labels.values() for n in ls})
    if flat:
        touched = sorted({e["line"] for e in entry["edits"] if e.get("line")} & set(flat))
        out.append("- Labels: %d labelled lines, all at their original numbers; %s" % (
            len(flat), "no edit on a labelled line" if not touched else
            "pragma pinned on labelled line %s (no node lies on a pragma)" % touched))
    if any(r.get("note") for r in entry.get("sources", [])):
        out.append("- Note: some imports name a GitHub repository but no version; they were taken "
                   "from its default branch when fetched (commit recorded in the overlay), which may "
                   "be newer than the audited code")
    if step in ("pragma-outside", "imports-relaxed"):
        out.append("- Note: the compiler is outside what a pragma states (%s), so an evaluation can "
                   "leave this file out" % ("the file's own" if step == "pragma-outside" else "an imported file's"))
    return out + [""]


def render(overlay, previous):
    files, before = overlay["files"], previous["files"]
    chosen = [o for o, e in sorted(before.items(), key=lambda x: x[1]["name"]) if e["step"] in EXCLUDED]
    outcome = Counter()
    for origin in chosen:
        step = files[origin]["step"]
        outcome["left out" if step == "unfixed" else "Slither-limited" if step == "unbuildable" else "fixed"] += 1
    steps = Counter(e["step"] for e in files.values())
    moves = Counter((before[o]["step"], "fixed" if files[o]["step"] not in EXCLUDED else files[o]["step"])
                    for o in chosen)
    lines = ["# Dataset B: repair report for the files left out before", "",
             "%d files were left out of the compiled view before this pass: %d did not compile and %d "
             "compiled but Slither 0.8.0 (upstream's generators) could not build them." % (
                 len(chosen), sum(n for (a, _), n in moves.items() if a == "unfixed"),
                 sum(n for (a, _), n in moves.items() if a == "unbuildable")), "",
             "Of the %d that did not compile: **%d fixed**, %d now compile but Slither 0.8.0 cannot "
             "build them, %d left as they are (reasons below). Of the Slither-limited ones, %d is now "
             "built; the other %d compile and need a newer Slither, not a change to the file." % (
                 sum(n for (a, _), n in moves.items() if a == "unfixed"), moves[("unfixed", "fixed")],
                 moves[("unfixed", "unbuildable")], moves[("unfixed", "unfixed")],
                 moves[("unbuildable", "fixed")], moves[("unbuildable", "unbuildable")]),
             "",
             "Whole view: " + ", ".join("%s %d" % (k, steps[k]) for k in
                                        ("as-is", "pragma", "imports", "pragma-outside", "imports-relaxed",
                                         "unbuildable", "unfixed") if steps[k]) + ".",
             "",
             "Every fixed file keeps every line at its original number; only the version-pragma line "
             "and import directives change, imported code sits on one unlabelled import line, and "
             "renames (where two flattened packages declare the same name, or a file imports `{A as "
             "B}`) are made in the imported files only. Rules: `hcg/compiled/README.md`.", ""]
    lines += _summary_table(chosen, files)
    for group, title in (("fixed", "Fixed"), ("Slither-limited", "Compile, but Slither 0.8.0 cannot build them"),
                         ("left out", "Left as they are")):
        members = [o for o in chosen if
                   ("left out" if files[o]["step"] == "unfixed" else
                    "Slither-limited" if files[o]["step"] == "unbuildable" else "fixed") == group]
        if not members:
            continue
        lines += ["## %s (%d)" % (title, len(members)), ""]
        for origin in members:
            lines += file_section(origin, files[origin], before[origin])
    lines += _changed_section(files, before)
    return "\n".join(lines) + "\n"


def _how(entry, origin):
    if entry["step"] in EXCLUDED:
        return entry["step"]
    kinds = {r["kind"] for r in entry.get("sources", [])}
    hand = "hand-chosen source" if origin in manual.SOURCES else None
    renamed = "rename" if any(e["kind"] == "rename" for e in entry["edits"]) else None
    return ", ".join(x for x in [entry["step"], hand, renamed,
                                  "GitHub" if "GitHub" in kinds else None] if x)


def _summary_table(chosen, files):
    rows = ["| File | Outcome | Compiler | How |", "|---|---|---|---|"]
    for origin in chosen:
        e = files[origin]
        outcome = {"unfixed": "left as is", "unbuildable": "compiles; Slither 0.8.0 cannot build"}.get(e["step"], "fixed")
        rows.append("| %s | %s | %s | %s |" % (e["name"], outcome, e["compiler"], _how(e, origin)))
    return ["## Summary", ""] + rows + [""]


def _changed_section(files, before):
    """Files compiled before whose text changed under this pass's rules."""
    ok = [o for o, e in before.items() if e["step"] not in EXCLUDED and files[o]["step"] not in EXCLUDED
          and e["sha256"] != files[o]["sha256"]]
    if not ok:
        return []
    out = ["## Files fixed before whose compiled text changed (%d)" % len(ok), "",
           "The rules added in this pass also apply to files that compiled before. Their own lines "
           "are unchanged; only the imported code on the import line differs:", ""]
    for origin in sorted(ok, key=lambda o: files[o]["name"]):
        old, new = Counter(_provenance(before[origin]["sources"])), Counter(_provenance(files[origin]["sources"]))
        gone, came = sorted(old - new), sorted(new - old)
        why = ("now from %s (was %s)" % ("; ".join(came), "; ".join(gone)) if came or gone
               else "same files; a duplicate declaration (formatting only) is kept once, or files are "
                    "reordered so bases come first")
        out.append("- %s: %s" % (files[origin]["name"], why))
    return out + [""]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--overlay", type=Path, default=build.DOCUMENT)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("REPAIR_REPORT.md"))
    args = parser.parse_args()
    args.out.write_text(render(json.loads(args.overlay.read_text()), json.loads(args.previous.read_text())))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
