# N3 pilot G4 evidence review

**Decision — G4 failed.** The review supports 45 of 102 sampled fields (44.12%). The 95% Wilson lower bound is 34.87%. The original protocol requires at least 100 fields and a lower bound of 60%. With 102 fields, the minimum passing count is 71. The cached training command checks this decision before fitting. No override was used.

[Blind input](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/fef17ce490c711a7da93848082b6c3cdae1040ea/n3-g4/blind.json) · [102 verdicts and notes](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/21e7405f7579e245a79b37a4226d1756d0be3189/n3-g4/verdicts.json) · [G4 and G5 implementation](../semgraph/stage2/teacher/n3data.py#L176-L211) · [Training check](../semgraph/stage2/n3_pilot_train.py#L162-L169)

This is one AI-assisted review. Independent human adjudication remains outstanding. The review used the supplied function header, anchor, operand, proposed field and original citations. The private mapping, file labels, raw contracts and original identifiers were unavailable to the reviewer. Category names were visible in the payload. The result measures support in this stratified sample of answered fields. It does not estimate whole-corpus semantic accuracy or downstream HGT performance.

## Counts

| Category | Supported | Contradicted | Indeterminate | Reviewed |
|---|---:|---:|---:|---:|
| Arithmetic | 12 | 12 | 10 | 34 |
| Denial of service | 16 | 7 | 11 | 34 |
| Front running | 17 | 7 | 10 | 34 |
| Total | 45 | 26 | 31 | 102 |

| Field | Supported | Contradicted | Indeterminate | Reviewed |
|---|---:|---:|---:|---:|
| Role | 7 | 11 | 15 | 33 |
| Purpose | 21 | 7 | 8 | 36 |
| Effect | 17 | 8 | 8 | 33 |

Indeterminate fields count in the denominator. Multiple fields can refer to the same statement or file. The Wilson interval of 34.87%–53.79% implements the protocol's field-level screen. It does not address clustering.

## Interpretation

- The [teacher glossary](../semgraph/stage2/teacher/llm.py#L26-L44) defines an identifier as a key into stored data. For an indexed expression the collection and its key have different roles. Arithmetic item 9 uses S35 as the source collection and V18 as the key. The [rule teacher](../semgraph/stage2/teacher/rules.py) uses a broader heuristic for indexed containers. Resolve that discrepancy before treating rule and model labels as interchangeable.
- An address type alone does not show that the operand acts or receives. Seven account proposals were indeterminate. As a sensitivity check only, granting all seven and the seven indexed-container cases (arithmetic 4 and 9, denial of service 4, 12 and 22, front running 17 and 32) would produce 59/102 and a lower bound of 48.15%. The recorded verdicts remain unchanged.
- A storage change needs evidence of a persistent write. Arithmetic item 16 changes a memory pointer and item 33 returns a cast in a pure function. Both conflict with a proposed storage change. When several effects are claimed together, each must be supported. An explicit conflict in the set counts as contradicted.
- An opaque helper call or a comparison without its enclosing control flow can leave the purpose or effect unresolved. Denial of service item 5 cites a revert but omits the connection to the proposed condition. Front running item 13 shows a comparison without its consequence.

The next useful check is a separate review with the minimal missing context for the indeterminate fields, especially operand declarations, control dependencies and callee signatures. Preserve this review as the original evidence-only result. Version any revised schema and evaluate it on fresh training-side cases. The existing G5 probe separately flags role (79.60%) and purpose (66.00%) for review.

## Verification

Input SHA-256 is `f8556f1a09c33e4a061a7a8c9228a9e1864c8f8dda3ac550d02841bcad048680`. The upload matches the published pilot fingerprint. All three sets of 34 item IDs match. Local replay of the returned verdicts preserved all original blind fields. The pinned scoring code reproduced the decision using category totals and the public pilot probes. File-level counts, actual AutoDL receipt and the remote process status require the original disk.
