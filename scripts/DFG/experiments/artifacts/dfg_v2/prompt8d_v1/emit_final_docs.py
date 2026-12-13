"""Write final docs from completed and independently reviewed evidence."""
from pathlib import Path
import json,hashlib
R=Path('/home/zhao/SmartContract/ge-sc-llm-ddg-v11')
A=R/'scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1'
def read(p):return json.loads(Path(p).read_text())
def main():
 f=read(A/'report_facts.json');done=read(A/'BC_run/execution_complete.json')
 assert done['jobs']==300 and len(done['statuses'])==300 and all(s['returncode']==0 for s in done['statuses'])
 assert read(A/'tests/final_summary.json')['total_unique_passed']==2643
 assert read(A/'protected_pre_documentation.json')['status']=='passed'
 # Independent review is checked by root before this writer is called.
 def mean(row,mode,metric='buggy_f1'):return row[mode][metric]['mean']
 names={'reentrancy_node':'Reentrancy, node','access_control_node':'Access control, node'}
 table=['|Task|Profile|Original features|8C idN|B full, length-preserving|B matched markers|C matched ordinary names|','|---|---|---:|---:|---:|---:|---:|']
 for r in f['main']:
  b=mean(r,'B_full');delta=r['Bfull_minus_idN']['buggy_f1']['mean']
  table.append('|{}|{}|{:.4f}|{:.4f}|{:.4f}|{:.4f}|{:.4f}|'.format(names[r['task']],r['profile'],mean(r,'original'),b-delta,b,mean(r,'B_matched'),mean(r,'C_matched')))
 tabletext='\n'.join(table);short='\n'.join(table[:2]+[x for x in table[2:] if '|G0|' in x or '|G3R|' in x])
 v=f['resources']
 resources='Internal timings across 300 workers totaled {:.2f} seconds ({:.2f} minutes, including loading, verification and forward passes). Subprocess wall times totaled {:.2f} seconds. Peak allocated/reserved memory reached {:.2f}/{:.2f} MiB. There were 0 failures, 0 retries and 0 formal training runs.'.format(v['worker_internal_seconds_sum'],v['worker_internal_seconds_sum']/60,v['subprocess_seconds_sum'],v['peak_allocated_bytes']/1048576,v['peak_reserved_bytes']/1048576)
 interpretation=(A/'documentation_drafts/result_interpretation.md').read_text()
 intro="""# Prompt 8D | Identifier and displacement diagnostics and grouped benchmark preparation

Date 2026-10-29. Codex implemented and reviewed the work in worktree ge-sc-llm-ddg-v11, branch dfg-v2, starting at dd70fb966b64df43ac9e75a6f94f0b675fcaa593. The updated §4.1/§4.10e were read first and git pull --ff-only was verified. No branch switch, reset or migration of historical batches occurred.

**The A–E diagnostics and preparation of the candidate plan for F are complete. All 300 inference runs passed acceptance checks. The 170 formal fits remain unexecuted. Selective idN replacement in F still leaves a strong injection marker. Lexical shortcuts cannot be considered eliminated. Consult the user about alternative naming strategies before formal execution.**

## B/C | Results of the 300 approved comparisons

The original C design required matching every marker name. All 80 SolidiFI instances lacked enough ordinary names of matching token lengths. The user approved 100 B_full, 100 B_matched and 100 C_matched runs. All three groups used the same 100 best node checkpoints in eval/no_grad mode. A separate identity check with 1 run on the current GPU reproduced the historical argmax classes and float32 positive-class probabilities bit for bit. The archive contained no logits, so verification of archived logits cannot be claimed.

The table gives equally weighted mean Buggy-F1 (%) over 10 folds using orig labels, all original HCG nodes and the best checkpoints. These test-time input interventions diagnose model behavior without retraining on new features. The summary retains per-fold MF1/P/R, sample standard deviations, pooled results, flip rates, probabilities and file distributions.
"""
 details="""

Matching preserves the number of unique names per file and the histogram of token lengths for names in isolation. It does not match occurrence frequencies, semantic roles or the number of affected nodes. All 10 AC files without matchable names were retained unchanged. No samples were removed.

|Intervention|Unique names, reentrancy/AC|Modified code nodes, reentrancy/AC|Replacements in node text, reentrancy/AC|
|---|---:|---:|---:|
|B_full|2585/2222|5678/2328|14790/7777|
|B_matched|100/146|310/224|522/514|
|C_matched|100/146|845/393|2135/1115|

Nested node text may include the same source code, so lexical counts do not correspond to distinct source locations. All views were checked for full untruncated token length, the token span of each edit and every token ID outside edited spans. Independent CPU re-encoding of 9778 modified records confirmed consistency with the frozen 512-dimensional procedure. In the three groups, respectively, 1/8/15 replacements for R and 1/1/11 for AC fell beyond the truncation boundary. Their code changed while their vectors remained identical.

Non-SolidiFI predictions remained bitwise identical across all three groups. Across five profiles per group, the 5725 R rows and 2595 AC rows had 0 class or probability changes. Aggregation aligns by task, fold, file, source SHA and node identity. It rejects missing, duplicate, misaligned or mixed-source records and binds results to the current environment gate and original checkpoints and state. Relative to 8C idN, B_full changes both replacement token values and displacement behavior. The entire score difference cannot be attributed causally to displacement alone. The matched C group exposes more code to intervention, precluding attribution of all differences to the special character of marker terms.

"""
 fixed=(A/'documentation_drafts/report_fixed.md').read_text()
 fixed=fixed[fixed.index('## '):]
 end="""

## Execution and evidence for this phase

"""+resources+"""

The GPU gate and CPU identity checks are counted separately and excluded from formal fits. See [diagnostics8d/README.md](diagnostics8d/README.md) for executed commands and [benchmark_v2/README.md](benchmark_v2/README.md) for the candidate preparation interface. Existing directories reject overwrites. Do not reuse commands to overwrite historical artifacts.

- [Complete summary of 300 runs](../experiments/artifacts/dfg_v2/prompt8d_v1/BC_run/summary/summary.json)
- [Independent review of 300 results](../experiments/artifacts/dfg_v2/prompt8d_v1/BC_final_summary_review/REVIEW.md)
- [Test results](../experiments/artifacts/dfg_v2/prompt8d_v1/tests/final_summary.json)
- [Final historical preservation checks](../experiments/artifacts/dfg_v2/prompt8d_v1/protected_final.json)
- [Detailed implementation record](../../../docs/training_changes_2026-10-07.md)

This phase uses a local commit without automatic push. It excludes the 170 fits, additional seeds and the remaining five categories. The original manual checks of 512/111 dependences remain incomplete. Neither complete Solidity semantics nor external generalization has been established.
"""
 commands="\n\nActual test commands in the existing mando environment (PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2, existing TREE_SITTER_LIB_DIR):\n\n    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests\n    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py\n"
 report=intro+'\n'+tabletext+'\n\n'+interpretation+details+fixed+commands+end
 output=R/'scripts/DFG/dfg_v2/PROMPT8D_REPORT.md'
 assert not output.exists()
 impl=(A/'documentation_drafts/implementation.md').read_text()
 impl=impl[impl.index('Date'):]
 lines=[];n=0
 for line in impl.splitlines():
  if line.startswith('## '):
   n+=1;line='### 66.{} {}'.format(n,line[3:])
  lines.append(line)
 detailed='\n\n## 66. 2026-10-29 Prompt 8D | 300 diagnostic runs and grouped benchmark preparation (Codex)\n\n'+'\n'.join(lines)
 detailed+='\n\n### 66.{} Completed results and methodological limitations\n\n'.format(n+1)+tabletext+'\n\n'+interpretation+details+'\n\n'+resources
 detailed+='\n\n### 66.{} New finding | The naming policy for F still permits shortcuts\n\n'.format(n+2)+(A/'F_naming_risk/CAVEAT.md').read_text()
 detailed+='\n\n### 66.{} Full acceptance checks for A/D/E and F\n\n'.format(n+3)+fixed.replace('../experiments/artifacts/dfg_v2/', '../scripts/DFG/experiments/artifacts/dfg_v2/')
 detailed+='\n\n### 66.{} Closing record\n\n'.format(n+4)
 detailed+='The executed commands are recorded in full in diagnostics8d/README.md and benchmark_v2/README.md. All 300 inference receipts, recomputed metrics and checks of unchanged non-SolidiFI predictions passed verification. The 4071 historical references and 298 computational SHA digests matched. The existing contents of three documents were preserved, with additions appended only. The additions include 14 code modules, 7 test groups, 2 README files and a report. Large weights are excluded from commits, and previous archives remain unchanged. F170 still lacks authorization. The naming strategy requires prior discussion. Labels, seeds and execution location remain undecided. This phase uses a local commit without automatic push.\n'
 note="""**Formal training remains blocked because replacing only injected names with idN leaves a recognizable marker.** The original text contained 0 idN occurrences. After renaming, a training-free idN rule on SolidiFI C2 achieved BF1 of 99.983625 for AC and 99.977786 for R. The evidence was recorded without silently changing the approach or altering the F seal. Consult the user first about alternatives such as treating ordinary and injected names consistently. C1/C2 themselves are only diagnostic hypotheses.
"""
 final="""The final run yielded 2643 test passes (2420 v2 + 223 legacy), 0 failures, errors or skips and 8/29 existing deprecation warnings. All 4071 historical references and SHA digests of 298 computational files matched. Changes to the three existing documents were append-only. The F170 plan, 30 grouped nested folds, verification of 51490 feature rows and identity-view evidence are ready, with execution_authorized=false. Each of the two branches ran 1 CPU epoch for 2 optimizer-update acceptance checks in total. Formal fits = 0. The initial scheduler address comparison failure was retained. Numerical rechecking required no retraining. See PROMPT8D_REPORT.md, training_changes §66 and the README files for detailed results, decisions and commands.
The user plans to run the final formal experiment as a single batch on a server with sufficient GPU memory. The RTX3050 with 4 GiB is a local constraint only. The server has yet to be provisioned or tested. Results from the two environments must remain separate. Work stops at F without the 170 fits, additional seeds or expansion to five further categories. Manual checks of 512/111 dependences remain incomplete. This phase uses a local commit without push.
"""
 progress='\n\n## 2026-10-29 Prompt 8D completed (Codex)\n\n'
 progress+='The additions include separate diagnostics8d/benchmark_v2 workflows, 7 test groups, two README files and a report. The original DDG, HGT, tokenizer, trainer, graphs, labels, historical folds, 150 results and 8C remain unchanged. With user approval, the full B, matched marker B and matched ordinary-name C conditions each completed 100 runs, yielding 300 diagnostic inference runs at the best checkpoints. An additional GPU identity check with 1 run matched bit for bit. The table gives equally weighted fold means for orig node BF1 without retraining.\n\n'+short+'\n\n'+interpretation+'\n\n'+note+'\n\n'
 progress+='A verified the assignment of 19746 nodes. D did not establish that the list in question was copied from buggy24. E showed that simple keyword rules remained strong after renaming. Matching guarantees only the number and lengths of names. Replacement counts and node exposure can differ. '+resources+'\n\n'+final
 hand='\n\n## 2026-10-29 | DFG v2 Prompt 8D completed (changes by Codex)\n\n'
 hand+='New separate workflows cover diagnostics and the candidate grouped benchmark. The original algorithm, graphs, labels, historical folds, 150 results and 8C remain unchanged. The user approved 300 completed best-checkpoint inference runs (100 each for all length-preserving marker names, a matched marker subset and matched ordinary names). Formal training runs totaled 0. The table gives equally weighted fold means for orig node BF1 (%) without retraining on new features.\n\n'+short+'\n\n'+note+'\n\n'
 hand+='A/D/E are complete. No evidence establishes that the line list supplied by the authors came from buggy24. See PROMPT8D_REPORT for full P/R, flips, probabilities, independent review and resources. Differences in matching coverage preclude a purely causal interpretation.\n\n'+final
 progress+=commands
 detailed+=commands
 start=read(A/'protected_start.json')
 additions={'docs/training_changes_2026-10-07.md':detailed,'scripts/DFG/dfg_v2/PROGRESS.md':progress,'HANDOVER.md':hand}
 for name in additions:
  assert hashlib.sha256((R/name).read_bytes()).hexdigest()==start['docs'][name],name
 with output.open('x',encoding='utf-8') as h:h.write(report)
 for name,text in additions.items():
  with (R/name).open('ab') as h:h.write(text.encode('utf-8'))
 print(json.dumps({'report':str(output),'appended':list(additions),'report_bytes':output.stat().st_size},indent=2))
if __name__=='__main__':main()
