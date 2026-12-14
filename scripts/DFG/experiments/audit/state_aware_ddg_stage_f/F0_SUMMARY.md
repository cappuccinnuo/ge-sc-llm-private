# F0 census of the complete pilot corpus

The file list was derived from the sealed formal plan, prepared manifest and fixed task folds. Each SHA digest was verified.
Original sources, graphs, labels and features remained unchanged. The corpus comprised 256 file paths and 254 source SHA digests.
Reentrancy comprised 142 contract-level and 71 node-level files. Access control comprised 114 contract-level and 57 node-level files. Each node-level set was a subset of its contract-level counterpart.

| Task | Files/functions | Syntax write-before-read | READ/WRITE | RMW reads | HAVOC | EXACT/MAY |
|---|---|---|---|---|---|---|
| reentrancy_author/contract | 142/3404 | 441 | 878/658 | 142 | 696 | 10/4 |
| reentrancy_author/node | 71/2045 | 209 | 777/577 | 138 | 566 | 5/4 |
| access_control_author/contract | 114/3148 | 407 | 155/158 | 11 | 420 | 12/5 |
| access_control_author/node | 57/1958 | 164 | 85/91 | 7 | 386 | 7/3 |

Textual write-before-read counts provide an AST-based inventory of syntactic candidates. These may involve shadowing, unreachable code or calls with side effects.
They do not establish valid data dependencies. Location binding, CFG order, aliasing, RD and projection were checked separately.
The 7 difficult files are unrepresentative of the full corpus. On the full corpus, frozen Stage E already yielded 10 EXACT facts for reentrancy and 12 for access control.

The main existing coverage constraints were inheritance and complete B1 binding, modifiers, multiple pragmas, complex storage and nonscalar types.
This stage prioritized recovery of single-inheritance chains within a compilation unit and intersection of pragma ranges. It made no assumptions about modifiers or complex references.

F0_CORPUS_INVENTORY.csv records distributions for file parsing, pragmas, imports, inheritance and modifiers.
F0_FUNCTION_SUPPORT.csv covers 6,552 functions, the first reason for fallback and other potential limitations.
Syntactic candidates and semantic events are stored separately. Successful tree-sitter parsing does not establish successful compilation.
