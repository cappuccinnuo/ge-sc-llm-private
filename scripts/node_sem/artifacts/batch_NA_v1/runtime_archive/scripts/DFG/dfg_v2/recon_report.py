"""Render Prompt 0 evidence; no graph analysis or training is implemented here."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(headers, rows):
    def cell(value):
        return str(value).replace('|', r'\|').replace('\n', '<br>')
    return '\n'.join(['| ' + ' | '.join(headers) + ' |',
                      '| ' + ' | '.join(['---'] * len(headers)) + ' |'] +
                     ['| ' + ' | '.join(cell(x) for x in row) + ' |' for row in rows])


def write_new(path, content):
    with path.open('x', encoding='utf-8') as handle:
        handle.write(content)


def run(evidence):
    evidence = Path(evidence).resolve()
    for name in ('RECON.md', 'recon.json', 'PROGRESS.md'):
        if (HERE / name).exists():
            raise FileExistsError(str(HERE / name))
    before = read(evidence / 'before.json')
    graphs = read(evidence / 'graphs/summary.json')
    tokens = read(evidence / 'token/summary.json')
    protocol = read(evidence / 'protocol/protocol_resources.json')
    scalar = read(evidence / 'scalar/summary.json')
    protection = read(evidence / 'protection.json')
    tasks = graphs['tasks']
    task_ids = [t['task_id'] for t in tasks]
    for data in (tokens, protocol, scalar):
        assert [t['task_id'] for t in data['tasks']] == task_ids
    accepted = {t['task_id']: (not t['missing_sources'] and not t['parse_errors'] and
                t['source_paths_unique'] and
                t['supported_view']['anchor_fraction_all_parsed_declarations'] >= .9)
                for t in tasks}
    assert all(accepted.values()) and tokens['all_samples_exact']
    assert not protection['changed'] and protection['prompt_unchanged']
    approval = {
        'approved_by': 'user', 'response': '\u540c\u610f\u590d\u7528\u5df2\u6709 SupportedSourceView\uff08\u63a8\u8350\uff09',  # Translation: I agree to reuse the existing SupportedSourceView (recommended).
        'scope': 'DFG v2 source view policy and Prompt 0 anchor acceptance only',
        'class': 'scripts.DFG.state.stage_k.profile.SupportedSourceView',
        'use_existing_recorded_metadata': True, 'unverified_version_fallback_preserved': True,
        'new_state_nodes': False, 'old_scalar_baseline_unchanged': True,
        'original_policy': 'scripts.DFG.frontend.SourceView',
        'original_all_gates_passed': graphs['all_anchor_gates_passed'],
        'accepted_gates': accepted,
    }
    files = ['before.json', 'protection.json', 'regression.log', 'graphs/summary.json',
             'graphs/legacy_var_ast.json', 'token/summary.json', 'token/selection.json',
             'token/execution_receipt.json', 'protocol/protocol_resources.json',
             'protocol/fit_records.json', 'protocol/resource_summary.csv', 'scalar/summary.json']
    for task_id in task_ids:
        files += ['graphs/' + task_id + '.json', 'scalar/' + task_id + '/audit.json',
                  'scalar/' + task_id + '/inputs.json', 'scalar/' + task_id + '/manifest.json']
    refs = [{'path': str(evidence / f), 'sha256': sha(evidence / f)} for f in files]
    reasons = []
    for t in tasks:
        detail = read(evidence / 'graphs' / (t['task_id'] + '.json'))
        for f in detail['files']:
            if f['views']['supported_view']['status'] != 'verified':
                first = f['declarations'][:1]
                reasons.append({'task_id': t['task_id'], 'file': f['file'],
                    'reason': f['views']['supported_view']['reason'],
                    'declarations': len(f['declarations']), 'example': first})
    result = {
        'version': 'dfg-v2-prompt0-recon-v1', 'created_utc': datetime.now(timezone.utc).isoformat(),
        'base_head': before['head'], 'branch': before['branch'], 'prompt_sha256': before['prompt_sha256'],
        'status': 'passed_with_user_approved_source_view', 'scope': 'Prompt 0 only',
        'source_view_decision': approval, 'graphs': graphs, 'unverified_anchor_examples': reasons,
        'tokens': tokens, 'training_protocol_and_history': protocol, 'scalar_baseline': scalar,
        'protection': protection, 'evidence': refs,
        'tests': {'command': 'python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py',
                  'passed': 223, 'failed': 0, 'warnings': 29, 'seconds': 4.03,
                  'new_algorithm_tests': 'not applicable: Prompt 0 adds audit probes only'},
        'remote_refresh': before['remote_refresh'], 'training_executed': False,
        'new_dfg_algorithm_implemented': False,
        'pending_design_decisions': [
            'Do not select G* using outer-test F1 while claiming independent test evaluation; ask user before changing plan.',
            'v2 nested checkpoint binding requires an explicit adapter; paper_checkpoint is hard-coded to paper protocol.',
        ],
    }
    sections = ['# DFG v2 Prompt 0. Initial review and baseline verification',
        '**Conclusion. Prompt 0 data passed verification after the user approved reuse of the existing `SupportedSourceView`.** '
        'Under the original `SourceView`, the state declaration anchor rate for contract-level access control was 804/922 (87.20%). Work paused because this fell below the 90% threshold. '
        'The user explicitly replied, “I agree to reuse the existing SupportedSourceView (recommended).” Under the approved approach, the rate was 872/922 (94.58%). '
        'Both measurements and the original failure evidence are retained. No state nodes were added and no compiler versions were inferred by guesswork.',
        'Working tree `' + str(ROOT) + '`, branch `dfg-v2`, audit base commit `' + before['head'] + '`. '
        'This branch already existed at the outset. A GitHub DNS resolution failure prevented `git fetch origin dfg-v2` from confirming the latest remote state. '
        'Local HEAD matched the cached origin/dfg-v2 and included the documented ddg-v1.1-correctness baseline. Nothing was pushed.',
        'The evidence directory **B** is `' + str(evidence) + '`. See `recon.json` alongside the code for a machine-readable summary '
        'and `B/graphs/<task>.json` for per-file audits. R denotes reentrancy and AC denotes access control.',
        '## 1. Input graphs, source code and schema',
        'The entry point is `integration/rebuild.py::DEFAULT_MANIFEST`. The referenced manifest and every input SHA digest were verified. '
        '**Inputs for this batch combine author-released graph structures and node labels with locally frozen tokenizer features.** '
        'Node-level tasks use the subset of HCGs (CFG+CG) for vulnerable files. These differ from the separate CFG-only graphs released by the authors.',
        table(['Task', 'Files', 'Nodes', 'Edges', 'Node types', 'Edge types', 'Original canonical types'],
              [[t['task_id'], t['files'], t['nodes'], t['edges'], len(t['node_types']),
                len(t['edge_types']), len(t['canonical_counts'])] for t in tasks]),
        'Contract-level counts of files, nodes and edges agree with Table 1 of the paper as recorded in `audit_author_graphs.py::PAPER`. '
        'R=142/18312/19267 and AC=114/13432/15538. Node-level tasks use the corresponding subsets of 71 and 57 vulnerable files. '
        'These subset counts cannot be compared directly with the full corpora in Table 1 and do not establish complete reproduction of the label semantics in the paper.',
        'All four tasks have complete source code. The mapping from each source_file to a unique path and the source SHA digests were verified. All node IDs are integers. '
        'The original node attribute keys are `' + '`, `'.join(tasks[0]['node_attribute_keys']) + '`. '
        'Original canonical counts refer to (source type, edge type, target type) triples in NetworkX before reflection, distinct from the model schema after reflection.',
    ]
    for t in tasks:
        sections += ['### ' + t['task_id'],
            '- Graph: `' + t['graph']['path'] + '`\n- SHA256: `' + t['graph']['sha256'] + '`\n'
            '- Source manifest: `' + t['source_manifest']['path'] + '`',
            'Node type counts: `' + json.dumps(t['node_types'], ensure_ascii=False) + '`. \n\n'
            'Edge type counts: `' + json.dumps(t['edge_types'], ensure_ascii=False) + '`. \n\n'
            'Complete edge counts for each canonical type are in `recon.json → graphs.tasks[].canonical_counts`.']
    sections += ['## 2. State declaration anchors and source version policy',
        table(['Task', 'Total declarations', 'Original SourceView', 'Approved SupportedSourceView', 'Verified files', 'ordinary_nodes_checked'],
              [[t['task_id'], t['supported_view']['declarations'],
                '%d (%.2f%%)' % (t['source_view']['new_variable_anchors'], 100*t['source_view']['anchor_fraction_all_parsed_declarations']),
                '%d (%.2f%%)' % (t['supported_view']['new_variable_anchors'], 100*t['supported_view']['anchor_fraction_all_parsed_declarations']),
                '%d/%d' % (t['supported_view']['verified_files'], t['files']),
                t['supported_view']['ordinary_nodes_checked']] for t in tasks]),
        'The anchor chain is byte identity in the original source AST → view.mapping → compat_ids → Projector.by_ast. '
        'Every verified declaration maps to a `new_variable` node. Unverified items remain in the denominator. '
        'None of the four tasks had parsing failures. No verified file contained a state declaration confirmed to lack a corresponding node. '
        'In the contract tasks, the remaining R=9 and AC=50 declarations had unresolved versions or views. This does not establish missing declaration nodes in the original graphs.',
        'Reasons and counts for both the original and approved views are in `recon.json`. File-level fallbacks for the approved view follow.',
        table(['Task', 'File', 'Reason', 'Declarations', 'Example original line'],
              [[x['task_id'], x['file'], x['reason'], x['declarations'],
                x['example'][0]['line'] if x['example'] else 'No state declarations'] for x in reasons]),
        'The full declarations, byte ranges and original line numbers are in `recon.json → unverified_anchor_examples` and the per-file JSON files. '
        'Recovery for multiple pragmas reuses Stage K version intervals and existing metadata bound to source SHA digests. '
        'A pragma range does not identify an exact solc version. Unconfirmed cases retain the fallback. '
        'Approval covers only the subsequent v2 view policy. The previous scalar control still uses the original, unmodified pipeline.',
        '## 3. Statement node coverage and legacy ASTs',
        'Under the approved view, each cell lists **exact match / no separate exact node / unconfirmed view**. '
        'Classification comes directly from the AST of the current grammar. Modifier and constructor rows are contextual subsets of the preceding statements and must not be double-counted.',
    ]
    kinds = sorted(set(k for t in tasks for k in t['supported_view']['statement_coverage']) |
                   {'do_while_statement', 'throw_statement'})
    rows = []
    for kind in kinds:
        row = [kind]
        for t in tasks:
            counts = t['supported_view']['statement_coverage'].get(kind, {})
            row.append('/'.join(str(counts.get(k, 0)) for k in ('matched','no_exact_hcg_node','view_unverified')))
        rows.append(row)
    sections += [table(['AST/context', 'R contract', 'AC contract', 'R node', 'AC node'], rows),
        'Neither `emit_statement` nor `revert_statement` has a separate HCG anchor in the verified files. '
        'The AST type inventory contained no `do_while_statement` or `throw_statement` instances. '
        'The source text could still contain other syntactic representations. Constructor context counts only `constructor_definition` in the grammar. '
        'Legacy functions named after their contracts were not automatically classified as constructors. '
        'The separate for-update entry records whether the update AST itself has a distinct exact node. No mapping was inferred from the nearest line. '
        'A missing standalone statement node does not imply that all subordinate facts are unmappable. Future counts should measure exact projection per fact.',
        'Legacy example verified by parsing only, without Solidity compilation.',
        '```text\nvariable_declaration_statement: var acc = Acc[msg.sender];\n'
        '  [no field] variable_declaration\n    type: type_name -> primitive_type -> var\n'
        '    name: identifier acc\n  [no field] =\n  value: array_access\n'
        '    base: identifier Acc\n    index: member_expression\n'
        '      object: identifier msg\n      property: identifier sender\n```',
        'The full AST, including punctuation, child nodes and fields, is in `B/graphs/legacy_var_ast.json`.',
        '## 4. Tokenizer feature verification',
        'tokenizer: `Salesforce/codet5p-770m`, revision '
        '`3f7cc6e80aee6612f41253b5ee28f09f86faa35f`, loaded from the offline cache with `RobertaTokenizerFast`. '
        'The input is verbatim node `code` text, preserving DOT quotation marks and escapes without further normalization. '
        'After encoding with `add_special_tokens=True`, the existing `encode_ids` retains the first 512 IDs, pads on the right with ID 0 and converts to `float32[512]`. '
        'pad/bos/eos/unk=0/1/2/3. No encoder weights were loaded.',
        table(['Task','Sampled nodes','Exact elementwise matches','Truncated samples'],
              [[t['task_id'],t['sampled_nodes'],t['exact_matches'],t['sample_truncated_nodes']] for t in tokens['tasks']]),
        'Independent samples of 200 nodes per task with seed=0 yielded 800/800 exact matches. Feature shapes and dtypes were also enumerated across the full graphs. '
        'This does not establish re-encoding of every vector in the full graphs. The samples and vectors were sealed in `B/token/`. '
        'The original fused author graphs contained no tokens. These fixed features were added locally and should not be described as semantic vectors released by the authors. '
        'One warning for an 839-token sequence occurred before manual truncation. The final 512 dimensions matched. '
        'Setting tokenizer truncation=True cannot be assumed to yield the same EOS behavior for long sequences.',
        '## 5. Training protocol and frozen splits',
        'This section records existing numerical settings. No training was performed. Historical paper_kfold results remain cross-validation scores rather than independent test results. '
        'The v2 documentation proposes nested validation. Frozen outer and inner lists already exist, so no new splits are required.',
        table(['Task','Adam initial LR','OneCycle max LR','div_factor','weight_decay','Folds','fold0 train/inner val/outer test'],
              [[t['task_id'],t['config']['initial_lr'],t['config']['max_lr'],t['config']['div_factor'],
                t['config']['weight_decay'],t['k_folds'],
                '/'.join(str(t['fold_file_counts'][0][k]) for k in ('inner_train_files','inner_val_files','outer_test_files'))]
               for t in protocol['tasks']]),
        'Shared settings use the Adam defaults betas=(0.9,0.999), eps=1e-8 and amsgrad=False. '
        'The cosine OneCycle scheduler uses 50 steps, final_div_factor=1, cycle_momentum=True, '
        'base/max momentum=0.85/0.95, beta1=0.95 after scheduler creation and phase end steps 14/49. '
        'Each epoch consists of one optimizer step with full training supervision, one scheduler step and an evaluation forward pass for validation. '
        'The maximum is 50 epochs, with patience=7 and delta=0.001. The best checkpoint strictly minimizes validation loss. '
        'Saving it does not require a reduction of at least 0.001. Delta affects the stopping counter. Best and last checkpoints remain separate. '
        'Cross-entropy loss uses no class weights. HGT hidden=128, layers=2, heads=8, dropout=0.2.',
        'JSON split keys are `train_files/val_files` for paper folds and '
        '`inner_train_files/inner_val_files/outer_test_files` for retained nested folds. Original nested files exist for all four tasks. '
        'In-memory reconstruction with the existing make_fold_document matched 4/4 frozen files without rewriting them. '
        'graph_labels.json lists contract_name/targets records. Node supervision labels are stored as node attributes in frozen graphs.',
    ]
    for t in protocol['tasks']:
        sections += ['- `' + t['task_id'] + '`: \n'
            '  - paper: `' + t['paper_splits']['path'] + '`\n'
            '  - nested: `' + t['original_nested_splits']['path'] + '`\n'
            '  - Contract labels: `' + t['labels_file']['path'] + '`']
    sections += ['Seeds are split=1, inner=seed×1009+fold+1, constructor=10000+fold'
        ' (add 1000 for contract tasks), pair=constructor+77 and fit=constructor+1000000. '
        'See `B/protocol/protocol_resources.json` for all paths, SHA digests, per-fold list sizes and actual configurations. '
        'Configurations in 90 historical fit records matched the task manifests.',
        '## 6. Coverage baseline for the unmodified original scalar layer',
        'The actual call to `integration.pipeline.build_graph(profile="scalar")` wrote results only to a new directory. '
        'The original scalar control retained its original view. Total functions count FUNCTION_TYPES with bodies in the original AST. '
        'Functions subject to file-level fallback remain in the denominator to prevent bias toward successfully analyzed files.',
        table(['Task','Total functions','Eligible for legacy file analysis','Supported functions','Supported/total','Excluded by file criteria','Added DATA_DEF_USE edges'],
              [[t['task_id'],t['raw_functions_with_body'],t['functions_in_analyzable_files'],t['functions_supported'],
                '%.2f%%' % (100*t['functions_supported']/t['raw_functions_with_body']),
                t['functions_excluded_by_file_gate'],t['DATA_DEF_USE']] for t in scalar['tasks']]),
    ]
    for t in scalar['tasks']:
        sections += ['### ' + t['task_id'] + ' top 10 fallbacks',
                     table(['Function fallback reason (verbatim)','Count'],t['function_fallback_top10']),
                     'File-level fallbacks: `' + json.dumps(t['file_fallback_reasons'], ensure_ascii=False) + '`. ']
    sections += ['The `audit.json` in each new bundle verifies invariants for original nodes, attributes and base edges. '
        'Graph, input and audit SHA digests appear in `B/scalar/<task>/manifest.json`, and the new `hcg.gpickle` is written separately. '
        'All four graphs retain every original node and edge. Function support guarantees neither a projectable node for every fact nor predictive quality.',
        '## 7. Historical runtime and GPU memory',
        'Counts cover 60 actual fits in overall_cv_v1 and 30 new fits in guard_extension_v1. Referenced historical results are counted only once.',
        table(['Batch/variant','Task','Fits','Median time (s)','Peak allocated (MiB)','Peak reserved (MiB)','Minimum device-wide free memory (MiB)'],
              [[batch['batch']+'/'+row['variant'],row['task_id'],row['fits'],'%.2f'%row['median_seconds'],
                '%.2f'%row['maximum_peak_allocated_mib'],'%.2f'%row['maximum_peak_reserved_mib'],row['minimum_card_free_mib']]
               for batch in protocol['resource_batches'] for row in batch['by_task_variant']]),
        'The 30 new guard fits took 82.66 minutes in total, averaging 165.32 seconds. The 60 overall fits took 157.77 minutes. '
        'These historical measurements reflect differences in early stopping and device state across folds. They do not guarantee v2/G3 memory requirements. '
        'The prior estimate of about 7 hours for 150 fits is provisional and should be revised using Prompt 7 measurements. '
        'See `B/protocol/fit_records.json` and `resource_summary.csv`.',
        '## Future extensions to the other five categories (paths only)',
    ]
    for other in graphs['other_categories_paths_only']:
        sections.append('- `' + other['category'] + '`: \n' + '\n'.join(
            '  - '+key+': `'+next(p['path'] for p in other[key] if p['exists'])+'`'
            for key in ('author_hcg','author_cfg','sources')))
    sections += ['Only path existence was confirmed. Graphs in the other five categories were neither loaded nor verified or analyzed.',
        '## Acceptance, scope and recommendations awaiting user confirmation',
        '1. Anchor rates under the approved approach were ≥90% for all four tasks. All 800/800 token samples matched, all four original scalar tasks completed and input SHA digests were unchanged.\n'
        '2. The regression command was `python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py`. '
        '**223 passed, 0 failed, 29 warnings, 4.03s**. Warnings concerned existing DGL distutils and NetworkX gpickle deprecations.\n'
        '3. No analysis algorithm was introduced, so this phase added no DFG semantic unit tests. Audit scripts ran with the existing Python 3.7 environment '
        'and rejected overwriting existing output directories. Compilation checks, training and v2 model construction remained outside this phase and were not performed.\n'
        '4. All 11063 protected tracked files retained their SHA digests. PROMPTS.md was unchanged and all 15 existing untracked paths were preserved. '
        'New code and documentation reside only under dfg_v2. Prompt 0 also explicitly required the new artifact directory B. '
        'Consequently, git status still lists those prior untracked paths and the artifact directory. They must not be removed merely to show only new v2 files.\n'
        '5. This iteration prioritized the Prompt 0 requirement to leave all existing files unchanged. No entries were appended to the earlier HANDOVER/training_changes files. '
        'The new PROGRESS.md records the work, including this explicit departure from the shared requirement to append an entry after each iteration.',
        '**The following recommendations have not been implemented and require user confirmation before the corresponding phases.**\n\n'
        '- Selecting G* by outer-test F1 across four tasks, as documented, would involve the outer test in model selection. Use inner validation instead '
        'or report all profiles as fixed comparisons with G* rankings treated as exploratory only. A G* score selected on the outer test cannot be described as an independent test uninvolved in selection.\n'
        '- P7 cannot directly reuse the protocol binding in paper_checkpoint because it hard-codes paper_kfold/CV validation. '
        'A separate v2 adapter should bind the checkpoint to the protocol, scoring roles, auxiliary nodes and schema, while preserving numerical training rules '
        'and the original saving routine. Assertions about nonzero gradients for relations without training support should also account for the amount of training support.',
        'The only approved design adjustment was SupportedSourceView. This iteration stops here. Prompt 1 is next.',
        '## Reproduction commands (use a fresh output directory each time)',
        '```bash\nconda activate mando\ncd '+str(ROOT)+'\n'
        'export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64\n'
        'export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2\n'
        'python -B -m scripts.DFG.dfg_v2.recon_graphs --output /tmp/dfg-v2-p0-new/graphs\n'
        'HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python -B -m scripts.DFG.dfg_v2.recon_tokens --output /tmp/dfg-v2-p0-new/token --sample-size 200 --seed 0\n'
        'python -B -m scripts.DFG.dfg_v2.recon_protocol --output /tmp/dfg-v2-p0-new/protocol\n'
        'python -B -m scripts.DFG.dfg_v2.recon_scalar --output /tmp/dfg-v2-p0-new/scalar\n'
        'python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py\n```',
    ]
    progress = '''# DFG v2 implementation log

## 2026-10-23 · Prompt 0 · Codex

Scope is limited to the initial review, input verification and rerunning the original scalar baseline. Prompt 1 has not begun. No new DFG algorithm was implemented and no model was trained.

### New files

- `recon_graphs.py` verifies source identity, exact AST projection, graph/schema counts and the original and supported views separately.
- `recon_tokens.py` freezes offline samples, compares 800 re-encoded token vectors elementwise and verifies provenance.
- `recon_protocol.py` checks actual configurations, frozen inner and outer splits and resource records for 90 historical fits.
- `recon_scalar.py` invokes the unmodified legacy scalar profile, retaining file-level failures in the denominator and recording fallback reasons.
- `recon_report.py` renders existing evidence into a report without overwriting prior reports. It contains no analysis algorithm.
- `RECON.md` and `recon.json` provide human-readable and machine-readable verification results.
- `PROGRESS.md` contains this log. See `scripts/DFG/experiments/artifacts/dfg_v2/recon/` for the complete audit and new baseline graphs.

### Approved adjustment

The original SourceView anchored only 804/922=87.20% of AC contract declarations. Work paused at the threshold and the user was consulted. The user approved reuse of the existing SupportedSourceView and its bound version metadata. Coverage then reached 872/922=94.58%. R contracts reached 2360/2369=99.62%, R nodes 1788/1788 and AC nodes 403/403. Unknown versions retain the fallback and no state nodes were added. Evidence of the original failure is preserved. The previous scalar control does not incorporate the change.

### Acceptance results

- Tokens. All 800/800 samples (200 per task) matched elementwise. These locally added CodeT5p-770m tokenizer IDs have dtype and shape float32[512]. No encoder was loaded.
- The original scalar layer added 3561/4032/1894/2836 edges across the four tasks and supported 2035/3404, 2128/3148, 1210/2045 and 1550/1958 functions.
- Regression with `python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py` yielded 223 passed, 29 existing deprecation warnings and 0 failed.
- The existing algorithm reproduced 4/4 original nested splits exactly in memory. Frozen lists were not rewritten.
- SHA digests of 11063 protected tracked files matched, PROMPTS.md remained unchanged and 15 existing untracked paths were retained. New artifacts occupy the designated paths. The previous workspace was left intact.

### Decisions and limitations

- The current branch was already dfg-v2. No checkout was needed. A DNS failure prevented fetching, so the latest remote state could not be confirmed. No push, reset or migration was performed.
- Prompt 0 required leaving all existing files unchanged, conflicting with the shared requirement to append to HANDOVER/training_changes. Only new records were written under the specific Prompt 0 restriction. Earlier documents were unchanged.
- No solc compilation, model training or v2 model construction was performed. Parsing success does not establish compilation success.
- Recovery of missing emit/revert projections is not guaranteed. No new conclusions were drawn regarding the semantic correctness of the author labels.
- See RECON for subsequent protocol recommendations concerning outer-test selection of G* and nested checkpoint adaptation. Implementation awaits user consultation.

### Next step

Prompt 0 data and regression checks passed. Prompt 1 will cover the framework and model inputs. This iteration stops here without automatically advancing.
'''
    write_new(HERE / 'recon.json', json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    write_new(HERE / 'RECON.md', '\n\n'.join(sections) + '\n')
    write_new(HERE / 'PROGRESS.md', progress)
    print('Prompt 0 reports written; all approved gates pass')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', required=True)
    run(parser.parse_args().evidence)