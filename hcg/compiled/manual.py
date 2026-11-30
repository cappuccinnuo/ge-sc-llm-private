"""Hand edits, for the few files no automatic step can compile, each with its reason.

A patch replaces one exact fragment on one line of the corpus copy, keeping the line
count, and is refused on a labelled line. Patches are applied before the automatic
steps and recorded in the overlay as ``manual`` edits. Every entry here was written
after reading the file and the compiler's error; the reason says what the edit
changes in the program.
"""
SMARTBUGS = "ge-sc/data/smartbugs-wild-clean-contracts/"

PATCHES = {
    # Golem token (pragma ^0.4.4, written for solc < 0.4.10, which has no native build):
    # its internal constructor made the contract creatable only by solc of that era.
    SMARTBUGS + "0xa74476443119a942de498590fe1f2454d7d4ac0d.sol": [
        dict(line=232, old=") internal {", new=") {",
             reason="constructor visibility: 'internal' made GNTAllocation non-creatable for every "
                    "native compiler; the function body is unchanged"),
    ],
    # A NatSpec tag naming no parameter is a compile error since solc 0.4.21.
    SMARTBUGS + "0x4679fe9485980650cdd9301b8e260fcbe64e7289.sol": [
        dict(line=734, old="@param  {uint amount}", new="{uint amount}",
             reason="comment only: the doc tag @param names no parameter of calculatePrice"),
    ],
}


def apply(origin, text, labelled=()):
    """(patched text, edits) for one corpus file."""
    patches = PATCHES.get(origin, [])
    if not patches:
        return text, []
    lines = text.split("\n")
    edits = []
    for patch in patches:
        number = patch["line"]
        if number in set(labelled):
            raise ValueError("manual patch on labelled line %d of %s" % (number, origin))
        before = lines[number - 1]
        if before.count(patch["old"]) != 1:
            raise ValueError("manual patch for line %d of %s does not match" % (number, origin))
        lines[number - 1] = before.replace(patch["old"], patch["new"])
        edits.append(dict(line=number, kind="manual", before=before,
                          after_chars=len(lines[number - 1]), reason=patch["reason"]))
    return "\n".join(lines), edits
