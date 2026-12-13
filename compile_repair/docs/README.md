# CompileRepair documentation and record-keeping policy

This directory contains the CompileRepair handover, execution and change log, and decision history. It follows the NodeSem format in the repository’s `HANDOVER.md` and `docs/training_changes_2026-10-07.md`, with handover paragraphs and numbered five-part records. CompileRepair maintains its own records here to avoid conflicts during parallel development. See the final section.

## Files and responsibilities

| File | Purpose | Update policy | When to update |
|---|---|---|---|
| `HANDOVER.md` | Starting point for a new maintainer or Codex or Claude session. The first part describes the current state and essential reading. The second is a chronological handover log. | Update the first part when the state changes. Append to the log. | End of each task |
| `CHANGE_LOG.md` | Detailed task records analogous to `docs/training_changes_2026-10-07.md`. Runs here cover compilation, Slither, LLM calls and evaluation. They exclude HGT training. | Append a numbered subsection. | End of each task |
| `DECISIONS.md` | Decisions D1–D13 and subsequent decisions | Update the current table and append a history row for every status change. | When a decision changes |
| `../PROGRESS.md` | One section per prompt recording work, files, tests and acceptance figures | Append only. | End of each prompt |
| `../CPn_REPORT.md` | Full report for one prompt, following `../REPORT_TEMPLATE.md` | Create a new file. | End of each prompt |
| `../PROMPTS.md` | Design and full prompts, revised as a whole under successive revision numbers (r1, r2, …) | Claude revises the document. | When the design changes |

## Required records for each coding task

A coding task includes executing a CPn prompt, even if execution stops early, applying a fix or running additional tests outside the prompt, revising a proposal, or executing a run that produces new artifacts. Read-only discussions are excluded.

Complete every applicable item before committing.

1. Append a numbered subsection to `CHANGE_LOG.md` with all five parts of the detailed template below.
2. Append an entry to `HANDOVER.md` using the handover template. If the current state, next steps or essential reading changed, update the corresponding items in the first part and identify those changes in the entry.
3. Append a section to `PROGRESS.md`. For a CPn prompt, also write `CPn_REPORT.md`.
4. When a decision changes, update the current table in `DECISIONS.md` and append a history row.
5. The original protocol requires `python -B -m scripts.node_sem.doc_check --expect-cjk <file>:<byte-count-before-append> ...` for each new or extended document. Omit the byte count for new files. All checks must pass. Report their outcomes in part 5 of the change log.

> Translation note. The command above records the original Chinese-language acceptance criterion. Its CJK requirement does not validate the language of this English edition.

Additional requirements follow.

- Keep earlier records intact. To correct an error, append a correction that identifies the original location, the error, the corrected statement and its basis.
- Cite a command, artifact path, SHA256 digest or count file for every number. Mark an unexecuted item as “not run”.
- Identify the contributor as Codex, Claude or the user, as applicable.
- Use America/New_York local time. The November records use EST (UTC−05:00). For precise timestamps, state the source, such as command output, file modification time or commit time.
- Distinguish implemented changes from proposals awaiting implementation.
- For approvals, rejections and departures from the plan, record the substance of the user's wording, the date and the affected scope.
- Exclude LLM keys, personal information and full source listings from external corpora. Record only paths, commits, SHA256 digests and counts for external corpora.

## Handover template for HANDOVER.md

```text
### YYYY-MM-DD CompileRepair <task, e.g. CP0> completed (modified by Codex)

<Paragraph 1. State the branch, initial HEAD and documents consulted, including the PROMPTS revision. List files added or changed and identify the existing material left unchanged.>

<Paragraph 2. Report the main results and figures with sources. State the acceptance outcome.>

<Paragraph 3. Describe departures from PROMPTS.md, user approvals and unresolved questions. Identify the stopping point and prerequisites for further work.>

<Paragraph 4. Report results of test and verification commands. State whether the work was committed locally and pushed. Identify work omitted, including training, downloads, installation and LLM calls.>
```

Use complete sentences at the level of detail found in NodeSem handovers. Each paragraph should contain three to six sentences, each identifying a concrete object or quantity.

## Detailed record template for CHANGE_LOG.md

```text
## N. YYYY-MM-DD CompileRepair <task> — <one-sentence title> (modified by Codex)

### N.1 Task, basis and scope
Record the user request, PROMPTS revision and sections consulted, initial branch and HEAD, and pull outcome. Define inclusions and exclusions. List all new or changed files and identify frozen content left untouched.

### N.2 Implementation and material decisions
Describe the implementation by module. For each nontrivial decision, explain the alternatives and rationale. Identify reused functions by path and SHA256. Document equivalence tests for copied frozen functions. Record problems and resolutions, including rejected actions and alternatives used.

### N.3 Measurements and conclusions
For each run, give input identities (corpus, version and SHA256), counts, results, elapsed time and resources. Prefer tables. Limit conclusions to what the data support and mark unsupported claims as unproven.

### N.4 User decisions, departures and open design questions
Record user approvals and rejections with dates, substance and impact. Explain differences from PROMPTS.md and their resolution. Number proposals recorded without implementation.

### N.5 Acceptance, resources, omitted work and stopping point
For each criterion give the expected outcome, observation and decision. Include test commands, pass, failure and skip counts, doc_check results, omitted work, commit identifier, push status and stopping point.
```

## Relationship to the repository-level records

NodeSem and EdgeSem append entries to `HANDOVER.md` and `docs/training_changes_2026-10-07.md` at the repository level. The `compile-repair` and `edge-sem` branches developed in parallel. Appending to the ends of both documents from each branch would cause merge conflicts. CompileRepair therefore records its work only in this directory and leaves those two files unchanged. When merging into the integration branch under Section 5 of `PROMPTS.md`, append a paragraph to the root `HANDOVER.md` pointing readers here.
