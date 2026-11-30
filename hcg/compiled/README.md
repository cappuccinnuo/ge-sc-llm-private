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
hcg/datasets/dataset_b_compiled/*.sol  the text of every changed file (461 files, 12 MB)
```

| Module | Role |
|---|---|
| `pragma.py` | version pragmas: which releases a pragma admits; upstream's compiler rule |
| `solidity.py` | lexical helpers: comments, import and pragma directives, top-level names, one-line text |
| `sources.py` | where an imported file comes from: DAppSCAN project tree, the audited commit, npm, URL |
| `flatten.py` | imported files onto one import line; pragma pin; the edits record |
| `repair.py` | the steps, smallest first |
| `manual.py` | the two hand edits, with their reasons |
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
| `imports` | imported files put on one import line (+ pragma pin if needed) | 342 |
| `pragma-outside` | pragma pinned to the nearest release it does not admit | 10 |
| `imports-relaxed` | as `imports`, an imported file's own pragma not enforced | 0 |
| `unfixed` | no step compiles it | 61 |
| `unbuildable` | compiles, but Slither 0.8.0 / upstream's generators fail under every release | 39 |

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
- a name declared by two different flattened files, an aliased import (`import {A as
  B}`, `* as X`) or a file whose every import line is labelled is left unfixed.

**Where imported files come from** (`sources.py`, first that has it):

1. the audited project's tree at the pinned DAppSCAN commit
   (InPlusLab/DAppSCAN@66a56619): the path the import names, else the closest file
   whose path ends with it (vendored packages, build-tool roots, case-insensitive);
2. the audited commit of the project's repository, when the snapshot lacks the file:
   DAppSCAN names snapshots `<repo>-<40-hex commit>`; the commit is found with
   GitHub's commit search and the file taken from that commit (including pinned
   submodules and `remappings.txt`);
3. npm: the newest release that has the file, whose files' pragmas admit the compiler
   and, if the audited `package.json` names the package, within its range; project
   aliases (`openzeppelin-solidity-2.3.0`, `@openzeppelinV3`, `contracts-v4.4`) read as
   that release line;
4. URL imports (GitHub blob URLs, brownie `owner/repo@version/path`).

Flattened files used: 2,075 from DAppSCAN projects, 1,660 from npm, 169 from audited
commits (provenance and SHA-256 of each in the overlay). Every imported file's own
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

## Hand edits (`manual.py`)

Two SmartBugs Wild clean contracts, neither labelled: a Golem token whose internal
constructor only pre-0.4.10 compilers accepted (`internal` removed), and a NatSpec
`@param` naming no parameter (comment text only).

## What is left out (100 files)

| Reason | DAppSCAN | DAppSCAN-clean | Other |
|---|---|---|---|
| Slither 0.8.0: solc >= 0.8.10 (crytic-compile 0.2.0 asks for `compact-format`) | 14 | 7 | |
| Slither 0.8.0: IR / parser defects (`Function not found`, ternaries, ...) | 8 | 3 | |
| Slither 0.8.0: custom errors, user-defined value types | 2 | 3 | |
| Slither 0.8.0: no node lines under solc 0.4.10/0.4.11 | | | 2 (SmartBugs Wild) |
| imported project file in neither the snapshot nor the audited commit | 12 | 11 | |
| package not on npm under that name or layout (yearn, EthPM `tokens`, `ens`) | 7 | 8 | |
| compiler error after flattening (likely dependency release drift) | 7 | 5 | |
| every import line labelled (whole-file labels) | 5 | | |
| name declared twice / aliased import / URL gone | 4 | 2 | |

The 39 Slither-limited files compile; they need a newer Slither (the open 0.8.0 vs
0.11.6 decision), not a change to the files. Exclusions are close to 1:1 between buggy
and clean rows in every category (`python -m mandohgt.dataset_b` lists them).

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
