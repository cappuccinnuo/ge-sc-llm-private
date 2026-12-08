"""Produce conservative R2 screening dispositions; never edit the original labels."""
import argparse, collections, csv, json
from pathlib import Path
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,x): p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--screen',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True)
 a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
 notes=read(Path(__file__).with_name('llmav_r2_manual_review.json'))
 rows=read(a.screen/'contracts.json'); categories=read(a.screen/'categories.json')
 summary=read(a.screen/'summary.json')
 assert len(rows)==134 and len(categories)==938 and summary['original_label_entries']==621
 assert summary['counts']=={'disputed':91,'has_contract_only_candidate':4,'has_line_and_contract_candidate':3,'held_by_dataset_or_graph_gate':36}
 byname={x['name']:x for x in rows}; assert len(byname)==134
 manual={x['name']:x for x in notes['manual_reviews']}; assert len(manual)==11
 for n,m in manual.items():
  r=byname[n]; assert r['graph']=='pass' and not r['hold'],n
  ev=read(a.screen/'evidence'/(n+'.json'))
  cr=next(x for x in r['category_reviews'] if x['category']==m['category'])
  assert set(m['supported_or_context_lines'])<=set(cr['original_lines']),n
  for line in m['supported_or_context_lines']:
   match=[x for x in ev['labels_review'] if x['category']==m['category'] and x['line']==line]
   assert len(match)==1 and any(h['direct_statement'] for h in match[0]['all_cfg_hits']),(n,line)
  assert set(m['additional_review_lines']).isdisjoint(cr['original_lines']),n
  if m['category']=='unchecked_low_level_calls':
   assert r['outcome'] in ('has_contract_only_candidate','has_line_and_contract_candidate')
  else: assert r['outcome']=='disputed'
 final=[]
 for r in rows:
  m=manual.get(r['name'])
  if m: disposition=m['decision']
  elif r['hold']: disposition='existing_dataset_or_graph_hold'
  else: disposition='disputed_requires_semantic_review'
  final.append(dict(r,screening_disposition=disposition,manual_review=m,final_admission=False,line_training_allowed=False,unknown_negative_allowed=False))
 counts=dict(collections.Counter(r['screening_disposition'] for r in final))
 assert counts=={'contract_positive_candidate':6,'historical_semantics_hold':5,'existing_dataset_or_graph_hold':36,'disputed_requires_semantic_review':87},counts
 index={r['name']:r for r in final}
 for c in categories:
  r=index[c['name']]; m=r['manual_review']
  c['screening_disposition']=r['screening_disposition']
  c['positive_candidate']=bool(m and m['decision']=='contract_positive_candidate' and c['category']==m['category'])
  c['line_training_allowed']=False
  c['negative_label_allowed']=False
  c['final_admission']=False
 with (a.screen/'labels.csv').open(newline='',encoding='utf-8') as f:
  labels=list(csv.DictReader(f))
 assert len(labels)==621
 for l in labels:
  r=index[l['contract']]; m=r['manual_review']; l['screening_disposition']=r['screening_disposition']
  l['manual_context_review']=''
  if m and l['category']==m['category']:
   l['manual_context_review']='supported_or_context' if int(l['line']) in m['supported_or_context_lines'] else 'unresolved'
  l['line_training_allowed']=False
 with (a.out/'labels.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(labels[0])); w.writeheader(); w.writerows(labels)
 with (a.out/'contracts.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.writer(f); w.writerow(['name','graph','disposition','positive_candidate_category','hold','final_admission','line_training_allowed','negative_label_allowed'])
  for r in final:
   m=r['manual_review']; w.writerow([r['name'],r['graph'],r['screening_disposition'],m['category'] if m and m['decision']=='contract_positive_candidate' else '',json.dumps(r['hold']),False,False,False])
 write(a.out/'contracts.json',final); write(a.out/'categories.json',categories)
 out={'source_run':notes['source_run'],'counts':counts,'contract_positive_candidates_by_category':dict(collections.Counter(c['category'] for c in categories if c['positive_candidate'])),'original_label_entries':len(labels),'category_rows':len(categories),'line_ready':0,'final_admitted':0,'original_labels_unchanged':True,'manual_reviewed_contracts_in_this_manifest':len(manual),'automatic_screened_contracts':len(final)}
 write(a.out/'summary.json',out); print(json.dumps(out,indent=2))
if __name__=='__main__': main()
