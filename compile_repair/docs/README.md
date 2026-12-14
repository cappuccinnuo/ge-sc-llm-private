# CompileRepair documentation and recordkeeping

This directory contains the CompileRepair handover, run and change log, and decision records. It follows the format used by NodeSem in the repository’s `HANDOVER.md` and `docs/training_changes_2026-10-07.md`, with handover entries and numbered records in five parts. Keep module records in this directory only. The final section explains why the two repository-level files receive no further entries from this module.

## Files and purposes

| File | Purpose | Maintenance | When to update |
|---|---|---|---|
| `HANDOVER.md` | New contributors and new Codex or Claude sessions should start here. The first part covers current status and essential information. The second contains chronological handover entries. | Update the first part as status changes. Append only to the historical record. | At the end of each task |
| `CHANGE_LOG.md` | Detailed run and change records corresponding to `docs/training_changes_2026-10-07.md` at repository level. Runs cover compilation, Slither, LLM calls and evaluation. This module does not train HGT. | Append numbered sections only | At the end of each task |
| `DECISIONS.md` | Decisions D1–D13 and subsequent decisions, with one historical entry per status change | Update the current table and append only to the history table | When a decision changes |
| `../PROGRESS.md` | One brief section per prompt covering work, files, tests and quantitative acceptance results | Append only | At the end of each prompt |
| `../CPn_REPORT.md` | Full report for a single prompt in the format defined in `../REPORT_TEMPLATE.md` | Create a new file | At the end of each prompt |
| `../PROMPTS.md` | The original design and prompts, revised as a whole under successive revision numbers (r1, r2, …) | Revised by Claude | When the design changes |
| `AGENT_INTERFACE.md` | LLM agent interface, including model API requirements, configuration fields, execution, cost controls and records retained after each run | Update when the interface changes | When modifying agents/ |

## Mandatory records for every coding task

Coding tasks include executing any CPn prompt, even if interrupted, making fixes or running additional tests outside a prompt, revising the design and running procedures that produce new artifacts. Read-only discussions are excluded.

Complete all of the following at the end of each coding task before committing. Do not commit an incomplete record.

1. Append a numbered section to `CHANGE_LOG.md` using all five parts of the detailed record template below.
2. Append an entry to the historical portion of `HANDOVER.md` using the handover template below. If current status, next steps or essential information change, update the corresponding items in the first part and identify them in the new entry.
3. Append a section to `PROGRESS.md`. For a CPn task, also write `CPn_REPORT.md`.
4. When a decision changes status, update the current table in `DECISIONS.md` and append one row to the history table.
5. Run `python -B -m scripts.node_sem.doc_check --expect-cjk <file>:<byte_count_before_append> ...` on every new or extended document. Omit the byte count for new files. All checks must pass. Record the results in part 5 of CHANGE_LOG.

### Recordkeeping requirements
- Append entries without rewriting earlier records. To correct an error, append a correction identifying the original location, error, correction and supporting evidence.
- Cite the source for every number, such as a command, artifact path, SHA256 digest or count file. Mark unexecuted checks as “not run.”
- Identify the author of each modification as Codex, Claude or the user for edits made personally by the user.
- Use America/New_York time (EST from November, UTC−05:00). Cite command output, file mtime or commit time when reporting precise timestamps.
- Distinguish implemented changes from proposals awaiting implementation.
- For user approvals, refusals and adjustments outside the design, record the key wording, date and scope of impact.
- Exclude LLM keys, personal information and full source listings from external corpora. For external corpora, record only paths, commits, SHA256 digests and counts.

## Handover template (HANDOVER.md)

```text
### YYYY-MM-DD CompileRepair <task name, e.g. CP0> completed (modified by Codex)

<Paragraph 1. Identify the branch, initial HEAD, documents reviewed including the PROMPTS revision, files added or modified, and existing material explicitly left unchanged.>

<Paragraph 2. Report key results and figures with sources and state whether acceptance checks passed.>

<Paragraph 3. Record deviations from PROMPTS.md, user approvals, unresolved questions, the stopping point and prerequisites for the next step.>

<Paragraph 4. Report test and verification results, local commit and push status and actions omitted, including training, downloads, installation and LLM calls.>
```

Write complete sentences at a level of detail comparable to the NodeSem handover. Use 3–6 sentences per paragraph, each referring to a specific item or number.

## Detailed record template (CHANGE_LOG.md)

```text
## N. YYYY-MM-DD CompileRepair <task name> — <one-sentence title> (modified by Codex)

### N.1 Task, rationale and scope
Record the user request, PROMPTS revision and sections consulted, starting branch and HEAD, pull result, scope and exclusions, a complete list of added and modified files and all frozen material that remained unchanged.

### N.2 Implementation and consequential choices
Describe each module. For each nontrivial decision, describe alternatives and justify the choice. List reused functions with paths and SHA256 digests, equivalence tests for copies of frozen functions, problems and resolutions, including rejected operations and replacement procedures.

### N.3 Measurements and conclusions
For every run, record input identities (corpus, version and SHA256), counts, outcomes, elapsed time and resource usage. Prefer tables. Limit conclusions to those supported by the data and mark unsupported claims as unproven.

### N.4 User approvals, deviations and pending design decisions
Record user approvals and refusals with dates, key points and effects. Describe deviations from PROMPTS.md and their resolution. Number proposals recorded but still awaiting implementation.

### N.5 Acceptance, resources, outstanding work and stopping point
Report expected and observed outcomes and pass status for each criterion. Include test commands, pass/fail/skip counts, doc_check results, actions omitted, commit ID, push status and stopping point.
```

## Relationship to repository-level records

NodeSem and EdgeSem append entries to `HANDOVER.md` and `docs/training_changes_2026-10-07.md` at repository level. The `compile-repair` and `edge-sem` branches are developed in parallel. Appending to the same two files on both branches would cause merge conflicts. Keep this module’s records only in this directory and leave both repository-level files unchanged. On eventual integration (PROMPTS.md section 5), a single paragraph in the root `HANDOVER.md` pointing to this directory will suffice.
