# CPn report template

Replace the heading with the CP number and title. At the end of each prompt, write `compile_repair/CPn_REPORT.md` using this template. Follow `compile_repair/docs/README.md` to update CHANGE_LOG, HANDOVER, PROGRESS and, where necessary, DECISIONS. The structure follows the EdgeSem EPn_REPORT. Cite a command, artifact path, SHA256 digest or count file for every reported number.

## Implementation

- Identify each added or modified file by path and purpose. For files copied from a frozen module, give the original path and SHA256 digest.
- Document each deviation from PROMPTS.md, its rationale and its resolution. List decisions requiring user input separately and mark them as stopped.

## Empirical acceptance checks

- For every item in the prompt’s acceptance section, record the expected value, observed value and outcome.
- Report counts and causal explanations for failures, skipped checks and exceptions. Keep unexecuted checks distinct from passes.

## Testing and development record

- Give the test commands and the numbers of passed, failed and skipped tests.
- Retain the development failures and their corrections.

## Archiving and reproduction

- Record artifact directories, seals and their SHA256 digests, compiler versions and executable SHA256 digests, and the versions of Slither and crytic-compile.
- Include complete commands that the reader can run directly.

## Stopping point and scope of further work

- State what the current prompt did not cover and whether the prerequisites for the next prompt have been met.
