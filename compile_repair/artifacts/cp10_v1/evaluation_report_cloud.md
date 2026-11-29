# CompileRepair evaluation

Plan <scratch>/cp10/plan.json (sha256 d0ddfc1e6183), code da05961cae8107235b5b2fe00411133d20790402, seed 20261129, 120 units, 51 benchmark samples.

## Variants (baseline rules)

| variant | units | success | rate | gained | lost | LLM calls | cost USD |
|---|---|---|---|---|---|---|---|
| rules | 171 | 54 | 0.3158 | 0 | 0 | 0 | 0.0000 |
| agents_placeholder | 171 | 54 | 0.3158 | 0 | 0 | 0 | 0.0000 |

## Contribution by corpus: rules

| corpus | units | success | environment | deterministic | stage 1 | stage 2 |
|---|---|---|---|---|---|---|
| DAppSCAN | 25 | 7 | 3 | 4 | 0 | 0 |
| SOChecker | 88 | 16 | 0 | 16 | 0 | 0 |
| Trace_on_chain | 1 | 0 | 0 | 0 | 0 | 0 |
| Trace_repo | 6 | 4 | 0 | 4 | 0 | 0 |
| benchmark:codegen_only | 3 | 3 | 3 | 0 | 0 | 0 |
| benchmark:declaration_error | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:docstring_error | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:duplicate_definition | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:encoding | 3 | 1 | 1 | 0 | 0 | 0 |
| benchmark:missing_base_contract | 3 | 1 | 0 | 1 | 0 | 0 |
| benchmark:multiple_license_or_pragma | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:parser_error_other | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:pragma_missing_semicolon_candidate | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:syntax_error | 3 | 3 | 1 | 2 | 0 | 0 |
| benchmark:type_error_other | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:unbalanced_structure | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:undeclared_identifier | 3 | 2 | 0 | 2 | 0 | 0 |
| benchmark:unimplemented_feature | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:unsupported_disjunction | 3 | 2 | 2 | 0 | 0 | 0 |
| benchmark:unsupported_expression | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:unterminated_pragma | 3 | 3 | 0 | 3 | 0 | 0 |

## Contribution by corpus: agents_placeholder

| corpus | units | success | environment | deterministic | stage 1 | stage 2 |
|---|---|---|---|---|---|---|
| DAppSCAN | 25 | 7 | 3 | 4 | 0 | 0 |
| SOChecker | 88 | 16 | 0 | 16 | 0 | 0 |
| Trace_on_chain | 1 | 0 | 0 | 0 | 0 | 0 |
| Trace_repo | 6 | 4 | 0 | 4 | 0 | 0 |
| benchmark:codegen_only | 3 | 3 | 3 | 0 | 0 | 0 |
| benchmark:declaration_error | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:docstring_error | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:duplicate_definition | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:encoding | 3 | 1 | 1 | 0 | 0 | 0 |
| benchmark:missing_base_contract | 3 | 1 | 0 | 1 | 0 | 0 |
| benchmark:multiple_license_or_pragma | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:parser_error_other | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:pragma_missing_semicolon_candidate | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:syntax_error | 3 | 3 | 1 | 2 | 0 | 0 |
| benchmark:type_error_other | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:unbalanced_structure | 3 | 3 | 0 | 3 | 0 | 0 |
| benchmark:undeclared_identifier | 3 | 2 | 0 | 2 | 0 | 0 |
| benchmark:unimplemented_feature | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:unsupported_disjunction | 3 | 2 | 2 | 0 | 0 | 0 |
| benchmark:unsupported_expression | 3 | 0 | 0 | 0 | 0 | 0 |
| benchmark:unterminated_pragma | 3 | 3 | 0 | 3 | 0 | 0 |

## Damage-repair benchmark: rules

| operator | samples | repaired | exact | graph equal |
|---|---|---|---|---|
| codegen_only | 3 | 3 | 0 | 0 |
| declaration_error | 3 | 0 | 0 | 0 |
| docstring_error | 3 | 3 | 3 | 3 |
| duplicate_definition | 3 | 3 | 3 | 3 |
| encoding | 3 | 1 | 0 | 0 |
| missing_base_contract | 3 | 1 | 0 | 1 |
| multiple_license_or_pragma | 3 | 0 | 0 | 0 |
| parser_error_other | 3 | 0 | 0 | 0 |
| pragma_missing_semicolon_candidate | 3 | 3 | 3 | 3 |
| syntax_error | 3 | 3 | 3 | 3 |
| type_error_other | 3 | 0 | 0 | 0 |
| unbalanced_structure | 3 | 3 | 3 | 3 |
| undeclared_identifier | 3 | 2 | 2 | 2 |
| unimplemented_feature | 3 | 0 | 0 | 0 |
| unsupported_disjunction | 3 | 2 | 2 | 2 |
| unsupported_expression | 3 | 0 | 0 | 0 |
| unterminated_pragma | 3 | 3 | 3 | 3 |

## Damage-repair benchmark: agents_placeholder

| operator | samples | repaired | exact | graph equal |
|---|---|---|---|---|
| codegen_only | 3 | 3 | 0 | 0 |
| declaration_error | 3 | 0 | 0 | 0 |
| docstring_error | 3 | 3 | 3 | 3 |
| duplicate_definition | 3 | 3 | 3 | 3 |
| encoding | 3 | 1 | 0 | 0 |
| missing_base_contract | 3 | 1 | 0 | 1 |
| multiple_license_or_pragma | 3 | 0 | 0 | 0 |
| parser_error_other | 3 | 0 | 0 | 0 |
| pragma_missing_semicolon_candidate | 3 | 3 | 3 | 3 |
| syntax_error | 3 | 3 | 3 | 3 |
| type_error_other | 3 | 0 | 0 | 0 |
| unbalanced_structure | 3 | 3 | 3 | 3 |
| undeclared_identifier | 3 | 2 | 2 | 2 |
| unimplemented_feature | 3 | 0 | 0 | 0 |
| unsupported_disjunction | 3 | 2 | 2 | 2 |
| unsupported_expression | 3 | 0 | 0 | 0 |
| unterminated_pragma | 3 | 3 | 3 | 3 |

