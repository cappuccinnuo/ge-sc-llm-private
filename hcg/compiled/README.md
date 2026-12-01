# hcg.compiled: Dataset B's compiled view (for Slither-based graph builders)

MANDO-HGT builds graphs with Slither, so every file must compile. Dataset B
(`hcg/datasets/dataset_b.json`) was composed for MANDO-LLM, whose tree-sitter graphs
need no compiler. Of its 1,190 distinct files, 549 do not compile as they are, even
with every compiler release installed: 435 DAppSCAN files import files the authors'
release does not contain, and 55 SolidiFI contracts carry injected 0.5 syntax under a
0.4 pragma (why Dataset A holds fewer SolidiFI contracts than the benchmark). Ten more
compile but Slither 0.8.0 cannot load them under the release their pragma names.

This package repairs each file with the smallest change that compiles it, without
moving any line, so the original line labels apply unchanged. The result is an
overlay: the original corpus (`composition.assemble`) is untouched and MANDO-LLM keeps
reading it.

```
hcg/datasets/dataset_b.json            composition (unchanged)
hcg/datasets/dataset_b_compiled.json   overlay: per distinct file, step, compiler, edits,
                                       flattened sources with provenance, labels, graph sizes
hcg/datasets/dataset_b_compiled/*.sol  the text of every changed file (504 files, 13 MB)
hcg/compiled/REPAIR_REPORT.md          per-file report for the files the first pass left out
```

| Module | Role |
|---|---|
| `pragma.py` | version pragmas: which releases a pragma admits; upstream's compiler rule |
| `solidity.py` | lexical helpers: comments, import and pragma directives, top-level names, one-line text |
| `sources.py` | where an imported file comes from: DAppSCAN project tree, the audited commit, npm, URL |
| `flatten.py` | imported files onto one import line; pragma pin; the edits record |
| `repair.py` | the steps, smallest first |
| `manual.py` | hand decisions with their reasons: edits, chosen sources, files left out |
| `report.py` | the per-file repair report (`REPAIR_REPORT.md`) |
| `check.py` | solc check, generator check (faithful environment), label safety |
| `worker.py` | runs upstream's generators on single files (Python 3.8, Slither 0.8.0) |
| `build.py` | compose / write / load / assemble the overlay |

## The rules

**Compiler.** Upstream's generators compile a file with the first `x.y.z` of its first
`pragma solidity` line (0.4.25 if none or not installed). Dataset B installs every
native solc release from 0.4.10 (95; `mandohgt/solc_releases.py`, hashes from
solc-bin), so the rule finds the release the pragma names. Dataset A keeps the
authors' set, which its graph reproduction depends on.

**Steps, smallest first** (`repair.py`):

| Step | Change | Files |
|---|---|---|
| `as-is` | none | 631 |
| `pragma` | the version-pragma line pinned to another release the pragma admits | 107 |
| `imports` | imported files put on one import line (+ pragma pin if needed) | 382 |
| `pragma-outside` | pragma pinned to the nearest release it does not admit | 10 |
| `imports-relaxed` | as `imports`, an imported file's own pragma not enforced | 3 |
| `unfixed` | no step compiles it | 14 |
| `unbuildable` | compiles, but Slither 0.8.0 / upstream's generators fail under every release | 43 |

1,133 of the 1,190 files compile and build. The first pass left 100 out; the second
(`REPAIR_REPORT.md`, per file) fixed 43 of them and added the rules marked
*(second pass)* below.

`pragma` is mostly SolidiFI (55: `>=0.4.22 <0.6.0` with 0.5 syntax: 0.5.0 instead of
0.4.22) and SmartBugs Wild clean contracts (40). `pragma-outside` is SmartBugs Wild
only: `^0.4.4`-style pragmas whose admitted releases (0.4.4-0.4.9) have no native
build, pinned to 0.4.12 or later; reported separately so evaluations can leave them out.

**Imports** (`flatten.py`). Kept as separate files, imported code would get nodes on
labelled line numbers (upstream labels a node by its line numbers alone, whatever file
it comes from). So the labelled file stays one file:

- every line keeps its number and its text, except import directives and the version
  pragma line;
- the first import directive on a line without a label receives every imported file
  (and what those import), dependencies first, as one line: comments, version pragmas
  and imports removed, whitespace collapsed, feature pragmas (`experimental`,
  `abicoder`) kept once; the other import directives become empty;
- every node of imported code therefore lies on that one unlabelled line;
- files, or colliding declarations, that differ only in formatting are kept once;
  `pragma abicoder v2` and `pragma experimental ABIEncoderV2` count as one feature;
  files are ordered so every base precedes what derives from it *(second pass)*;
- flattening puts names from separate scopes into one. When two npm packages declare
  the same name (OpenZeppelin's `Initializable` and its upgradeable copy), it is
  renamed in one package's files, kept only if the unit then compiles; `import {A as
  B}` in the labelled file renames A to B in the imported files; in an imported file,
  its alias is undone in that file. The labelled file is never renamed in *(second pass)*;
- left unfixed: namespace imports (`* as X`, `"f" as X`), names that still collide,
  and files whose every import line is labelled.

**Where imported files come from** (`sources.py`, first that has it):

1. the audited project's tree at the pinned DAppSCAN commit
   (InPlusLab/DAppSCAN@66a56619): the path the import names, else the closest file
   whose path ends with it (vendored packages, build-tool roots, case-insensitive);
2. the audited commit of the project's repository, when the snapshot lacks the file:
   DAppSCAN names snapshots `<repo>-<40-hex commit>`; the commit is found with
   GitHub's commit search, else among the repositories of that name (a fork network
   shares its commits) *(second pass)*, and the file taken from that commit (pinned
   submodules, nested ones too, `remappings.txt`, paths from the repository root);
3. what the audited commit declares *(second pass)*: monorepo workspace packages (a
   `package.json` with that name), `package.json` git dependencies (`owner/repo#ref`),
   brownie-config remappings (`@x=owner/repo@version`, tag v<version>), EthPM
   `ethpm.json` pins (`tokens`, `dll`, `attrstore`, `ens`: tag v<version>, else the
   commit whose ethpm.json states it);
4. npm: the newest release that has the file, whose files' pragmas admit the compiler
   and, if the audited `package.json` names the package, within its range (an exact
   pre-release pin is kept); project aliases (`openzeppelin-solidity-2.3.0`,
   `@openzeppelinV3`, `contracts-v4.4`) read as that release line. If the compiler
   rejects the unit, older releases are tried, one package at a time, up to 12; when
   another package imports a path the releases lack, an older release of that importing
   package is tried *(second pass)*; the two OpenZeppelin packages are kept on one
   release;
5. URL imports (GitHub blob URLs; plain GitHub URLs, read from the default branch as
   Remix does and recorded by commit; brownie `owner/repo@version/path`);
6. a hand-chosen source (`manual.SOURCES`) where none of the above has the file: another
   repository holding the audited commit, the commit whose copy of the file equals the
   target, or the package release the file is a copy of. Imports without `.sol` get it,
   as Truffle's resolver does.

Flattened files used: 2,325 from DAppSCAN projects, 1,766 from npm, 500 from GitHub
(provenance and SHA-256 of each in the overlay). Every imported file's own
pragma must admit the compiler chosen; the compiler alone decides only in
`imports-relaxed`.

**Generator check.** With `--faithful`, every compiled file is also built by
upstream's CFG and call-graph generators in the faithful environment. A file they
cannot build is repaired again without that release (for crytic-compile 0.2.0's
`compact-format` failure, without every release from 0.8.10; for the missing node
lines under 0.4.10/0.4.11, without those two), up to four rounds.

**Labels.** `check.label_safe` runs on every file: line count unchanged; only recorded
lines changed; no imported code and no hand edit on a labelled line; a pinned pragma
line keeps the rest of its text. Labels are the union over the categories in which the
file is buggy.

## Hand decisions (`manual.py`)

Edits: two SmartBugs Wild clean contracts, neither labelled: a Golem token whose
internal constructor only pre-0.4.10 compilers accepted (`internal` removed), and a
NatSpec `@param` naming no parameter (comment text only).

Chosen sources (9 files): Synthetix Issuer, FeePool and Synthetix from the audited
commits in a fork (Synthetixio/synthetix is no longer public); LayerZero Endpoint and
Relayer from the commit 18 hours after the audited one, which only adds the missing
interfaces; Pickle's strategy and the two Hyksos contracts from the commit whose copy
equals the target; Dare's ERC20.sol, a copy of OpenZeppelin 4.1.0's, from that release.
Each reason is in `manual.py` and in the report.

## What is left out (57 files)

| Reason | Files |
|---|---|
| Slither 0.8.0: solc >= 0.8.10 (crytic-compile 0.2.0 asks for `compact-format`) | 27 |
| Slither 0.8.0: IR / parser defects (`Function not found`, ternaries, literals, references) | 10 |
| Slither 0.8.0: custom errors, user-defined value types | 4 |
| Slither 0.8.0: no node lines under solc 0.4.10/0.4.11 | 2 (SmartBugs Wild) |
| every line labelled, import lines included | 5 |
| imported project files exist nowhere reachable (snapshot, DAppSCAN, GitHub) | 5 |
| the file uses a build-time macro preprocessor (Notional) | 2 |
| the audited code does not compile at its own commit (undeclared names) | 1 |
| compiles only with the optimizer (stack too deep); upstream compiles without | 1 |

The 43 Slither-limited files compile; they need a newer Slither (the open 0.8.0 vs
0.11.6 decision), not a change to the files. `REPAIR_REPORT.md` gives the reason for
each file.

## Running it

```bash
python -m mandohgt fetch --dataset B          # solc releases into $MANDOHGT_WORK/solc + pinned sources
python -m hcg compile --dataset B --label-root data \
    --solc $MANDOHGT_WORK/solc --faithful <faithful env>/bin/python
```

`compile` fetches the DAppSCAN projects it needs (partial checkout), npm releases and
audited commits into `--cache`, and rewrites the overlay. It needs `gh` for GitHub's
commit search. About 25 minutes on 2 cores with the generator check, 2 without.
Builds only read the committed overlay.
