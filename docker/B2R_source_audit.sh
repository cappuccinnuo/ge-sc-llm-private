#!/usr/bin/env bash
# AutoDL B2R Stage 1, V3s seed 1. Run with bash outside the pinned checkout.
# --wait queues behind the original launcher. --mapping-only reads graph labels only.
set -eo pipefail
export B2R_HOME=/root/autodl-tmp/b2r4090
export MANDO_DATA_DIR="$B2R_HOME/semgraph-4090/data"
unset MANDOHGT_WORK
cd "$B2R_HOME/semgraph-stage1"
test "$(git rev-parse HEAD)" = b2154a0020ed93ff5af240bdfc3561c792eda7cc || { echo "Unexpected checkout"; exit 1; }
source docker/b2r-autodl.sh
export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 SEMGRAPH_EXPERIMENT=stage1
gpu python - "$@" <<'PY'
import argparse, csv, fcntl, gc, gzip, hashlib, json, sys, zipfile
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean

repo = Path.cwd()
sys.path.insert(0, str(repo))
work = repo/'data/mandohgt-b2r-stage1-line'
root = work/'runs/B2R-node-category-V3s-file_kfold5-e50-lr0.0002-0.005-s1-73d53497'
out = repo.parent.parent/'B2R-source-node-73d53497'
cats = ('denial_of_service', 'arithmetic')
sources = ('SolidiFI', 'DAppSCAN', 'LLMAV')
groups = ('statement', 'other_cfg', 'function')
header = ['category','source','node_group','fold','nodes','positive_nodes','TN','FP','FN','TP',
          'precision_pct','recall_pct','f1_pct','mean_fold_f1_pct','defined_folds']

def check(ok, message):
    if not ok:
        raise RuntimeError(message)

def read(p):
    return json.loads(p.read_text())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def writecsv(name, rows):
    p = out/name
    tmp = p.with_suffix('.tmp')
    with tmp.open('w', newline='') as f:
        csv.writer(f).writerows(rows)
    tmp.replace(p)

def group(d, config):
    if d['node_type'] in config.AUXILIARY_NODE_TYPES:
        return None
    if d['node_type'] in config.FUNCTION_NODE_TYPES:
        return 'function'
    check(str(d.get('label','')).startswith('Node Type:'), 'Unknown scored type: '+d['node_type'])
    return 'statement' if d.get('node_expression') or d.get('node_irs') else 'other_cfg'

def metrics(n):
    tn, fp, fn, tp = n
    def pct(a,b):
        return 100*a/b if b else None
    return [pct(tp,tp+fp), pct(tp,tp+fn), pct(2*tp,2*tp+fp+fn)]

def counts_at(counts, src, kind):
    return [sum(counts[s][g][j] for s in sources if src in ('ALL',s)
                for g in groups if kind in ('ALL',g)) for j in range(4)]

def summarize(c, parts):
    rows = []
    for s in (*sources,'ALL'):
        for g in (*groups,'ALL'):
            folds = [counts_at(part['counts'],s,g) for part in parts]
            totals = list(map(sum,zip(*folds)))
            fs = [metrics(n)[2] for n in folds if metrics(n)[2] is not None]
            for i,n in enumerate(folds+[totals]):
                pool = i == len(folds)
                rows.append([c,s,g,'pooled' if pool else i,sum(n),sum(n[2:]),*n,*metrics(n),
                             mean(fs) if pool and len(fs)==5 else None,len(fs) if pool else None])
    return rows

def mapping(c, records, overlay, graph, config):
    files = {r['name']:r['source'] for r in records}
    lines = {r['name']:set(overlay[r['origin']]['labels'][c]) for r in records}
    hit = defaultdict(set)
    bins = {s:Counter() for s in sources}
    support = Counter()
    for _,d in graph.nodes(data=True):
        g = group(d,config)
        if g is None:
            continue
        name = d['source_file']
        s = files[name]
        positive = int(d['node_info_vulnerabilities'] is not None)
        support[s,g,positive] += 1
        bins[s]['nodes'] += 1
        bins[s]['positive'] += positive
        hit[name,g].update(lines[name].intersection(d.get('node_source_code_lines') or []))
    for name,remaining in lines.items():
        count = bins[files[name]]
        count['marked'] += len(remaining)
        for g in groups:
            count[g] += len(remaining & hit[name,g])
            remaining -= hit[name,g]
        count['uncovered'] += len(remaining)
    rows = [[c,s,n['marked'],*[n[g] for g in groups],n['uncovered'],n['positive'],n['nodes']]
            for s,n in bins.items()]
    return rows,support

def replay(c,i,doc,files,stack,cfg,tr,batching,torch):
    pred = out/f'{c}-{i}.csv.gz'
    dest = out/f'{c}-{i}.json'
    if dest.exists() and pred.exists():
        obj = read(dest)
        check(obj['sha256']==digest(pred) and obj['fold']==i and obj['category']==c, 'Invalid cache')
        print('Reusing',c,i)
        return obj
    print('Training',c,i,'of folds 0..4')
    counts = {s:{g:[0]*4 for g in groups} for s in sources}
    original_eval = batching.evaluate_node
    tmp = pred.with_suffix('.part')
    def capture(model,index,test,targets,batch_size):
        check(sorted(test)==doc['repeats'][i]['test'], 'Test split mismatch')
        ids,logits = batching.scored_logits(model,index,test,batch_size)
        check(torch.isfinite(logits).all().item(), 'Nonfinite logits')
        y = targets[ids]
        check(len(ids)==len(set(ids))==len(y), 'Repeated or missing node')
        # Match sco_models.utils.get_classification_report, including its softmax.
        guess = torch.softmax(logits,dim=1).argmax(1).tolist()
        with gzip.open(tmp,'wt',newline='') as f:
            w = csv.writer(f)
            w.writerow(['category','fold','file','source','node','node_type','node_group','lines','truth','prediction'])
            for node,t,p in zip(ids,y.tolist(),guess,strict=True):
                d = model.nx_graph.nodes[node]
                name = d['source_file']
                s,g = files[name],group(d,tr.config)
                check(t in (0,1) and p in (0,1), 'Unexpected label')
                counts[s][g][int(t)*2+int(p)] += 1
                w.writerow([c,i,name,s,node,d['node_type'],g,
                            ';'.join(map(str,d.get('node_source_code_lines') or [])),t,p])
        return y,logits
    batching.evaluate_node = capture
    try:
        result = tr.train_repeat(root,cfg,c,i,'cuda:0',out/'replay-work',stack)
    finally:
        batching.evaluate_node = original_eval
    total = counts_at(counts,'ALL','ALL')
    score = result['1']['f1-score']*100
    check(abs(metrics(total)[2]-score)<1e-6 and sum(total[2:])==result['1']['support'], 'Metric mismatch')
    tmp.replace(pred)
    obj = dict(category=c,fold=i,counts=counts,split=result['split_sha256'],score=score,sha256=digest(pred))
    tmp = dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj))
    tmp.replace(dest)
    gc.collect()
    torch.cuda.empty_cache()
    return obj

def run(mapping_only):
    from mandohgt import b2r_folds as folds, training as tr, graphs, batching, splits, sources as storage, dataset_b
    import torch
    record = read(root/'run.json')
    cfg = record['config']
    check(tr.run_id(cfg)==root.name, 'Wrong run configuration')
    overlay = read(repo/'hcg/datasets/dataset_b2r_compiled.json')['files']
    maps = [['category','source','marked','direct','other_cfg_only','function_only','uncovered','positive_nodes','scored_nodes']]
    supports = {}
    for c in cats:
        path = tr._graph_path(root,cfg,c)
        check(record['graphs'][c]==read(path.parent/'manifest.json')['graphs']['cfg_cg']['content_sha256'],
              'Graph manifest changed')
        rows,supports[c] = mapping(c,folds.eligible(c),overlay,graphs._load(path),tr.config)
        maps.extend(rows)
        gc.collect()
    writecsv('mapping_by_source.csv',maps)
    if mapping_only:
        print('Mapping saved',out/'mapping_by_source.csv')
        return
    checks = [['category','fold','original_f1_pct','replay_f1_pct','match_2dp','original_split_sha256']]
    summary = [header]
    with tr.exclusive([work]), graphs._upstream_cwd(root):
        if torch.cuda.mem_get_info()[0]<20*1024**3:
            raise RuntimeError('GPU busy')
        for c in cats:
            doc = folds.category_split(c)
            files = {r['name']:r['source'] for r in folds.eligible(c)}
            original = read(root/str(tr.REPORTS['node']).format(category=c))
            check(folds.checked_results(original,doc,1)==set(range(5)), 'Original folds incomplete')
            stack = tr.bind_stack(root,cfg,c,'cuda:0')
            parts = []
            for i in range(5):
                old = next(x for x in original if x['repeat']==i)
                obj = replay(c,i,doc,files,stack,cfg,tr,batching,torch)
                total = counts_at(obj['counts'],'ALL','ALL')
                check(obj['split']==old['split_sha256'] and sum(total[2:])==old['1']['support'],
                      'Original split or support mismatch')
                parts.append(obj)
                a,b = old['1']['f1-score']*100,obj['score']
                same = round(a,2)==round(b,2)
                checks.append([c,i,a,b,same,obj['split']])
                print(c,i,'original',a,'replay',b,'OK' if same else 'WARNING: replay score differs')
                writecsv('comparison.csv',checks)
            for s in sources:
                for g in groups:
                    ns = [part['counts'][s][g] for part in parts]
                    for t in (0,1):
                        check(sum(n[2*t]+n[2*t+1] for n in ns)==supports[c][s,g,t],
                              f'OOF support mismatch {c} {s} {g} {t}')
            summary.extend(summarize(c,parts))
            writecsv('by_source_node.csv',summary)
            main = [r for r in summary[1:] if r[3]=='pooled' and 'ALL' not in r[1:3]]
            writecsv('summary_18.csv',[header]+main)
            writecsv('replay_by_source.csv',[header]+[r for r in summary[1:] if r[2]=='ALL'])
            for r in main:
                if r[0]==c:
                    print(*r[:3],'P/R/F1 (%)',*r[10:13])
    check(len(main)==18,'Missing groups')
    archive = out/'B2R_source_node_results.zip'
    with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED) as z:
        for name in ('summary_18.csv','by_source_node.csv','mapping_by_source.csv','comparison.csv','replay_by_source.csv'):
            z.write(out/name,name)
        for c in cats:
            for i in range(5):
                name = f'{c}-{i}.csv.gz'
                z.write(out/name,name)
    archive.with_suffix('.tmp').replace(archive)
    print('DONE',archive)

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--wait',action='store_true')
    parser.add_argument('--mapping-only',action='store_true')
    args = parser.parse_args()
    out.mkdir(exist_ok=True)
    with (out/'audit.lock').open('a') as audit_lock, (repo.parent/'stage1-line.lock').open('a') as stage:
        try:
            fcntl.flock(audit_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit('Audit already running')
        if not args.mapping_only:
            if args.wait:
                print('Waiting for Stage 1 launcher lock...')
            try:
                fcntl.flock(stage,fcntl.LOCK_EX | (0 if args.wait else fcntl.LOCK_NB))
            except BlockingIOError:
                sys.exit('Stage 1 in progress. Use --wait to queue.')
        print('Starting audit',out)
        run(args.mapping_only)
PY
