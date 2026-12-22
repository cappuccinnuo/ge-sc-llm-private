"""Recalculate the Slither row of MANDO (DSAA 2022), Table IV, from archived node masks."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Used only to check the displayed results after scoring.
PAPER = {
    "access_control": (32, 61.5),
    "arithmetic": (0, 45.2),
    "denial_of_service": (13, 42.7),
    "front_running": (26, 56.9),
    "reentrancy": (15, 49.4),
    "time_manipulation": (44, 57.3),
    "unchecked_low_level_calls": (10, 53.3),
}


def score(files, field="alert"):
    """Local ordinals are valid within one file only. Pool counts before computing F1."""
    tp = fp = fn = tn = 0
    for row in files.values():
        n = row["nodes"]
        gold, alert, typed = (set(row[k]) for k in ("gold", "alert", "typed"))
        if n <= 0 or not typed <= alert or not (gold | alert) <= set(range(n)):
            raise ValueError("Inconsistent archived node masks")
        predicted = {"alert": alert, "typed": typed}[field]
        tp += len(gold & predicted)
        fp += len(predicted - gold)
        fn += len(gold - predicted)
        tn += n - len(gold | predicted)
    buggy = 2 * tp / (2 * tp + fp + fn)
    clean = 2 * tn / (2 * tn + fp + fn)
    return tp, fp, fn, tn, 100 * buggy, 50 * (buggy + clean)


def read_masks():
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    masks = json.loads((HERE / "nodes.json").read_text(encoding="utf-8"))
    if masks.keys() != manifest["cats"].keys() or masks.keys() != PAPER.keys():
        raise ValueError("Unexpected category set")
    for cat, files in masks.items():
        expected = manifest["cats"][cat]["files"]
        if files.keys() != expected.keys():
            raise ValueError(f"File set mismatch in {cat}")
        if any(files[name]["alert"] for name, sha in expected.items() if sha is None):
            raise ValueError(f"Predictions without an archived report in {cat}")
    return masks


def main():
    masks = read_masks()
    print("Historical SmartBugs reports on MANDO Curated nodes, pooled per category")
    print("Category                   TP   FP   FN   TN   Buggy-F1  Macro-F1  Published B/M (%)")
    matches = 0
    for cat, reference in PAPER.items():
        tp, fp, fn, tn, buggy, macro = score(masks[cat])
        matches += int(round(buggy) == reference[0]) + int(round(macro, 1) == reference[1])
        print(f"{cat:25} {tp:3} {fp:4} {fn:4} {tn:4} {buggy:10.5f} {macro:9.5f}"
              f"  {reference[0]:4.1f}/{reference[1]:4.1f}")
    print(f"Display matches {matches}/14 (whole percent for Buggy-F1, tenths for Macro-F1)")
    tp, fp, fn, tn, buggy, macro = score(masks["front_running"], "typed")
    print(f"FR with type matching   TP={tp} FP={fp} FN={fn} TN={tn} "
          f"Buggy-F1={buggy:.5f}% Macro-F1={macro:.5f}%")
    if matches != 2 * len(PAPER):
        raise SystemExit("Published score mismatch")


if __name__ == "__main__":
    main()
