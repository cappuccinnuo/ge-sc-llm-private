# Mythril 0.24.8 source and report evidence

Use [README.md](README.md) for this benchmark's scoring rules and
[HANDOFF.md](HANDOFF.md) for the implementation and validation record.
The references below describe behavior at a fixed upstream revision.

## Release identity

| Item | Verified value |
| --- | --- |
| [ConsenSysDiligence/mythril](https://github.com/ConsenSysDiligence/mythril/tree/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa) | Tag `v0.24.8`, commit `9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa` |
| Git tree for the `mythril/` package | `e4e06546b6d7ff0040c8e5c2990603838b09b571` |
| [License](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/LICENSE) | MIT, Bernhard Mueller |
| [PyPI source distribution](https://pypi.org/project/mythril/0.24.8/#files) | `mythril-0.24.8.tar.gz`, 4,561,643 bytes, March 27, 2024 |
| Archive SHA-256 | `6631ffaad0342c9b2a6b82dbe12106ab38512be45b6c8e0a364e9d4cb146874a` |

The downloaded archive matched the published SHA-256. For each regular file
under the archive's `mythril/` package, we computed the Git blob ID over the
original bytes and compared it with the corresponding path at the pinned
commit. All 166 shipped files matched, including 162 Python files, three
templates and `support/assets/signatures.db`. The one package file present
only in Git was `mythril/config.ini`. We also verified the four top-level
files `LICENSE`, `README.md`, `setup.py` and `requirements.txt` by blob ID.
This check covers source provenance only. It establishes neither dependency
resolution nor a completed benchmark run.

The PyPI description lists Python 3.7–3.10. Package metadata gives a lower
bound of 3.7.0. Upstream [requirements](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/requirements.txt)
include `py-evm==0.7.0a1`, `py-solc-x<2.0.0` and
`z3-solver>=4.8.8.0,<=4.12.5.0`. These constraints allow multiple environments.
Record the resolved versions when comparing runs.

## Local build and verification

[upstream/](upstream/) contains the official Git package, `LICENSE`,
`README.md`, `setup.py`, `requirements.txt` and `MANIFEST.in`.
All 172 Git blob IDs and modes are listed in [UPSTREAM.tsv](UPSTREAM.tsv).
The package tree matches the tag, including the original executable bit and
the binary signature database. The combined selected tree has Git ID
`ac27f8f8efd83537bb827dc4dd2fe714ac968764`. This snapshot excludes upstream
CI, tests and unrelated project files. Preserve the [MIT license](upstream/LICENSE).

[snapshot.py](snapshot.py) validates the inventory digest, exact file set
and blob identities before setup builds a temporary copy. The serialized
installed package digest remains
`0c4496d65698525d490f78440867e0ff7876ce747d9ed423c1fea9638bf1ec4e`.
The original PyPI artifact remains an independent reference. Setup needs no
remote Mythril source archive. Other Python dependencies come from the
[version pins](../../envs/tool-mythril/requirements.txt).

## What the modules actually report

The [module loader](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/module/loader.py#L75-L116)
registers 17 modules. The [SWC table](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/swc_data.py)
also contains identifiers without a corresponding registered detector, such
as SWC-128. The following evidence comes from the
[module implementations](https://github.com/ConsenSysDiligence/mythril/tree/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/module/modules).
SWC numbers identify the emitted alert. Translating alerts into dataset labels
is a separate experimental decision.

| SWC | Upstream module | Interpretation and limits |
| --- | --- | --- |
| 101 | `IntegerArithmetics` | Checks integer overflow and underflow. Whether the module runs depends on compiler and source information. |
| 104 | `UncheckedRetval` | Reports unchecked return values of external calls. |
| 105, 106, 115 | `EtherThief`, `AccidentallyKillable`, `TxOrigin` | Covers unprotected withdrawals, unprotected self-destruction and control flow influenced by transaction origin. Application-specific authorization can fall outside these checks. |
| 107 | `ExternalCalls`, `StateChangeAfterCall` | An external call to a user-supplied address and a state access after an external call have distinct titles but share an ID. Either warning alone can overstate reentrancy risk. |
| 113 | `MultipleSends` | Warns about multiple external calls in one transaction. The Low severity warning is evidence for a possible failure dependency. It cannot establish general denial-of-service coverage. |
| 114 | `TransactionOrderDependence` | Checks a call value's dependence on balance or storage. This addresses a subset of transaction-order risks. |
| 116, 120 | `PredictableVariables` | The same title covers both. The [issue assignment](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/module/modules/dependence_on_predictable_vars.py#L105-L123) distinguishes timestamp dependence (116) from weak randomness (120). |
| 112 | `ArbitraryDelegateCall` | Flags a delegate call to a user-supplied address. |
| 124 | `ArbitraryStorage` | Reports possible writes to an arbitrary storage location. Different taxonomies group this finding differently. |
| 132 | `UnexpectedEther` | Flags a strict Ether balance check. Both B manifests group this under denial of service. |

### Compiler and file scope

The [Solidity loader](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/mythril/mythril_disassembler.py#L234-L304)
looks for the literal substring `unchecked` anywhere in the source, including
comments. Without it, a missing compiler version (`None`) or one matching
`^0.8.0` disables `IntegerArithmetics`. The disabling flag is process-wide
and the positive branch does not reset it. A file with no SWC-101 alert can
therefore have had no integer check. The [automatic compiler selector](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/ethereum/util.py#L170-L229)
depends on available versions and explicitly skips 0.5.17.

For a source file without a named contract selection,
[get_contracts_from_file](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/solidity/soliditycontract.py#L110-L138)
iterates the definitions in that file with nonempty deployed bytecode.
This can yield zero, one or several definitions. Evidence about analyzed
definitions matters for file coverage. An empty list of issues cannot tell
those cases apart.

## Reading the classic JSON report

1. **Process outcome.** The [CLI](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/interfaces/cli.py#L869-L893)
   exits with status 1 when it reports findings and 0 when it reports none.
   The [error handler](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/interfaces/cli.py#L71-L93)
   can also exit with status 0 and emit `success=false` with an empty issue list.
2. **Completeness.** [MythrilAnalyzer](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/mythril/mythril_analyzer.py#L148-L201)
   catches some exceptions, keeps available findings and records exceptions
   separately. [Report.as_json](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/report.py#L320-L337)
   still emits `success=true`, `error=null` and `issues`. The
   [execution engine](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/laser/ethereum/svm.py#L310-L343)
   can return early at creation or execution time limits with only a debug
   message. Classic JSON alone cannot certify completion. Timeout and abort
   evidence must come from the execution record.
3. **Locations.** [Issue.as_dict and add_code_info](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/report.py#L108-L179)
   use the key `swc-id`. The fields `filename` and `lineno` appear together
   when both values are available. [Solidity source mapping](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/solidity/soliditycontract.py#L308-L394)
   counts newlines before the UTF-8 byte offset and adds one. The result is
   the starting source line. A compressed `sourceMap` fragment can inherit
   fields from previous instructions or be empty. An unmapped issue can
   carry a numeric bytecode address in the same field. [JSONv2 locations](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/mythril/analysis/report.py#L343-L369)
   also use bytecode positions. Never interpret these numbers as source lines.

The release tests include [CLI failure handling](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/tests/cmd_line_test.py#L41-L60),
[a mocked SWC-101 issue](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/tests/mythril/mythril_analyzer_test.py)
and [multi-contract and constructor source positions](https://github.com/ConsenSysDiligence/mythril/blob/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/tests/solidity_contract_test.py).
The tagged [expected outputs](https://github.com/ConsenSysDiligence/mythril/tree/9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa/tests/testdata/outputs_expected)
contain disassemblies and graph HTML. They provide no archived classic JSON
results for the three benchmark datasets.

## Independent comparison with SmartBugs

At SmartBugs commit `27d5de6aea4c2be7489d279b368f74111edf8c91`,
the [0.24.8 classifications](https://github.com/smartbugs/smartbugs/blob/27d5de6aea4c2be7489d279b368f74111edf8c91/tools/mythril-0.24.8/findings.yaml)
put 114 in DASP-7, 116 in DASP-8 and 120 in DASP-6. They include 124 in
DASP-2 alongside 105, 106 and 115. They split the two SWC-107 titles,
assigning the external-call warning to DASP-5 and the state-access warning
to DASP-1. These distinctions show why the paper or benchmark must name its
mapping explicitly. The [corresponding parser](https://github.com/smartbugs/smartbugs/blob/27d5de6aea4c2be7489d279b368f74111edf8c91/tools/mythril-0.24.8/parser.py)
also recognizes exit code 1, checks for analysis aborts and discards
locations in compiler-generated `#utility.yul`. The separate
[0.24.8+ profile](https://github.com/smartbugs/smartbugs/blob/27d5de6aea4c2be7489d279b368f74111edf8c91/tools/mythril-0.24.8+/config.yaml)
identifies a different revision, `125914a`.
