"""Codex 2026-12-13. Snapshot saved B2R contract folds without touching the training Git index."""
import csv, hashlib, json, math, os, re, secrets, statistics, subprocess, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path

REV='288ab422f129e3be2f0e97643e0bb0895ddb28a7'
BASE='b2r-contract-4090'
CATS='access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls'.split()
REPORT='experiments/logs/graph_classification/byte_code/source_code/source/hgt/cfg_cg/nodetype'
DEST={'PUBLIC':'cappuccinnuo/ge-sc-llm-private'}
SECRET=re.compile(rb'github_pat_[a-zA-Z0-9_]{12,}|gh[pousr]_[a-zA-Z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY|https?://[^/\s]+:[^/\s]+@|(?i:bearer)\s+[A-Za-z0-9_.-]{12,}|(?i:"(?:password|authorization|access_token|api_key|secret|token)"\s*:)')

def check(test,message):
    if not test: raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def digest(x):
    return sha(json.dumps(x,sort_keys=True).encode())

def writecsv(path,rows):
    with path.open('w',newline='',encoding='utf-8') as out:
        w=csv.DictWriter(out,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def gather(root,stage):
    ref=root/'runs'/BASE
    old=root/'data'/('mandohgt-'+BASE)
    files={}
    def take(p):
        check(p.resolve()==p and p.is_file() and p.stat().st_size<16*1024**2,'Unexpected result path or file size: '+str(p))
        b=p.read_bytes()
        check(not SECRET.search(b),'Possible secret in '+str(p))
        dst=stage/p.relative_to(root)
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(b)
        files[p]=sha(b)
        if p.suffix=='.json':return json.loads(b)
        return b
    check(take(ref/'accepted_commit').decode().strip()==REV,'Unexpected accepted commit')
    evidence={c:take(ref/'graphs'/(c+'.json')) for c in CATS}
    split=old/'splits/B2R/file_kfold5'
    global_hash=digest(take(split/'global.json'))
    docs={c:take(split/'contract'/(c+'.json')) for c in CATS}
    for c in CATS:
        check(global_hash==docs[c]['global_sha256']==evidence[c]['global_sha256'] and
              digest(docs[c])==evidence[c]['split_sha256'],'Split mismatch: '+c)
    selection=take(ref/'selection.json')
    check(selection['commit']==REV,'Selection commit mismatch')
    rows=[]; groups=[]; counters={}
    for suffix,mode in (('', 'differentiable'),('-authors','authors')):
        work=root/'data'/('mandohgt-'+BASE+suffix)
        out=root/'runs'/(BASE+suffix)
        patterns=['fold_counts.json','summary.csv','seed_means.csv','fold_metrics.csv',
                  'status.json','complete.json','probe-w*-b*.json',
                  'full/summary.csv','full/fold_metrics.csv','batch[0-9]*/summary.csv','batch[0-9]*/fold_metrics.csv',
                  'quick-v[0-9]*/probe-w*-b*.json','quick-v[0-9]*/comparison.json','quick-v[0-9]*/status.json',
                  'test-2x32-*/selection.json','test-2x32-*/previous.json','full-fallback-*/selection-b32.json',
                  'full-fallback-*/*/selection.json','full-fallback-*/*/stress.json']
        for pattern in patterns:
            for p in sorted(out.glob(pattern)): take(p)
        for p in sorted((work/'runs').glob('B2R-contract-*/run.json')):
            meta=take(p); cfg=meta['config']; rid=p.parent.name
            if cfg.get('capacity_only'):continue
            b=cfg.get('batch_files',0); v=cfg.get('variant') or 'V0'
            check(meta['id']==rid and rid.endswith('-'+digest(cfg)[:8]) and cfg['level']=='contract' and
                  cfg['dataset']=='B2R' and cfg['split']=='file_kfold5' and cfg['epochs']==50 and
                  cfg['seed']==1 and v in ('V0','V3') and cfg.get('pooling','authors')==mode,
                  'Unexpected run '+rid)
            key=(mode,b,v)
            check(key not in counters,'Multiple configurations for '+str(key))
            counters[key]=0
            for c in CATS:
                path=p.parent/REPORT/c/'test_report.json'
                if not path.exists():continue
                records=take(path)
                check(meta['graphs'][c]==evidence[c]['variants'][v]['content_sha256'],'Graph mismatch: '+c)
                seen=set(); part=[]
                for r in records:
                    f=r['fold']
                    check(f in range(5) and f not in seen and f==r['repeat'] and r['training_seed']==1 and
                          r['split_protocol']=='file_kfold5' and r['split_sha256']==evidence[c]['split_sha256']
                          and r['global_sha256']==global_hash and not r.get('capacity_only') and
                          r['test_files']==len(docs[c]['repeats'][f]['test']) and
                          [r[k]['support'] for k in ('0','1')]==evidence[c]['test_support'][f],
                          'Fold mismatch: '+rid+' '+c)
                    seen.add(f)
                    scores=dict(buggy_f1_pct=100*r['1']['f1-score'],macro_f1_pct=100*r['macro avg']['f1-score'],
                                train_seconds=float(r['train_time']),test_seconds=float(r['test_time']))
                    check(all(math.isfinite(x) and x>=0 for x in scores.values()) and
                          max(scores['buggy_f1_pct'],scores['macro_f1_pct'])<=100,'Invalid metric')
                    part.append(scores)
                    rows.append(dict(pooling=mode,batch=b,variant=v,category=c,fold=f,seed=1,
                                     test_files=r['test_files'],run_id=rid,**scores))
                counters[key]+=len(seen)
                if part:
                    groups.append(dict(pooling=mode,batch=b,variant=v,category=c,folds=len(seen),
                                       status='complete' if len(seen)==5 else 'partial',
                                       **{'mean_'+k:round(statistics.mean(x[k] for x in part),6) for k in part[0]}))
    check(rows,'No saved formal folds found')
    writecsv(stage/'all_folds.csv',rows)
    writecsv(stage/'by_category.csv',groups)
    report=['# AutoDL RTX 4090 B2R contract results','',f'Training commit {REV}', '',
            'Each experiment uses seven categories, five folds per category, V0 and V3, and seed 1.',
            'Counts include saved formal folds only. Partial means cover the listed folds only.',
            'Worker counts may change mid-run. Batch size and pooling mode identify separate experiments.',
            'The quick-v1 comparison and its probe files are timing evidence. They do not count toward the 70 fits.',
            'A snapshot taken during training excludes outputs saved after collection.','',
            '| Pooling | Batch | V0 | V3 | Saved |','|---|---:|---:|---:|---:|']
    for mode,b in sorted(set(k[:2] for k in counters)):
        a,z=(counters.get((mode,b,v),0) for v in ('V0','V3'))
        report.append(f'| {mode} | {b} | {a}/35 | {z}/35 | {a+z}/70 |')
        print(f'{mode:16s} Batch {b:3d}   V0 {a}/35   V3 {z}/35   TOTAL {a+z}/70')
    (stage/'README.md').write_text('\n'.join(report)+'\n')
    if any(sha(p.read_bytes())!=sig for p,sig in files.items()):
        raise RuntimeError('A result changed during collection. Run the command again.')
    paths=sorted(x for x in stage.rglob('*') if x.is_file())
    (stage/'SHA256SUMS').write_text(''.join(f'{sha(x.read_bytes())}  {x.relative_to(stage)}\n' for x in paths))
    return len(rows)

def git(cwd,*args,capture=False):
    return subprocess.run(['git','-c','core.hooksPath=/dev/null','-c','http.version=HTTP/1.1',
             '-c','credential.helper=','-c','credential.username=cappuccinnuo',*args],
             cwd=cwd,check=True,stdout=subprocess.PIPE if capture else None,text=True).stdout

def publish(stage,url,branch):
    git(stage,'init','-q')
    git(stage,'add','-f','--','.')
    git(stage,'-c','user.name=B2R results','-c','user.email=cappuccinnuo@users.noreply.github.com',
        '-c','commit.gpgsign=false','commit','-qm','Snapshot saved B2R contract folds and timing evidence on RTX 4090')
    local=git(stage,'rev-parse','HEAD',capture=True).strip()
    ref='refs/heads/'+branch
    print('Branch:',branch,'  Commit:',local,flush=True)
    git(stage,'push','--porcelain','--force-with-lease='+ref+':',url,'HEAD:'+ref)
    print('PUSH_OK',flush=True)
    try:
        match=git(stage,'ls-remote','--exit-code',url,ref,capture=True).split()[0]
        check(match==local,'Remote commit mismatch. Check GitHub before retrying.')
        print('VERIFIED',local)
    except subprocess.CalledProcessError:
        print('Push succeeded. Could not independently read the branch. Check GitHub before retrying.')

def main():
    root=Path.cwd().resolve()
    check(not any(k in os.environ for k in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY')),
          'Unset external Git workspace variables first.')
    check(git(root,'rev-parse','HEAD',capture=True).strip()==REV,'Run in the accepted 288ab42 checkout')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%SZ')+'-'+secrets.token_hex(3)
    branch='results/b2r-4090-'+stamp
    output=root.parent.parent/('B2R-results-'+stamp+'.zip')
    with tempfile.TemporaryDirectory(dir=root.parent.parent,prefix='b2r-export-') as d:
        stage=Path(d)
        n=gather(root,stage)
        with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(stage.rglob('*')):
                if p.is_file():z.write(p,p.relative_to(stage))
        with zipfile.ZipFile(output) as z:check(z.testzip() is None,'Archive failed verification')
        print('Saved folds:',n,'   ZIP:',output)
        print('PUBLIC  -> cappuccinnuo/ge-sc-llm-private (public, visible to everyone)')
        private=os.environ.get('B2R_PRIVATE_REPO','')
        if re.fullmatch(r'cappuccinnuo/[A-Za-z0-9_-]+',private) and private.lower()!=DEST['PUBLIC']:
            DEST['PRIVATE']=private
            print('PRIVATE ->',private,'(verify that the destination is private first. Separate authorization is required)')
        choice=input('Enter '+ ' or '.join(DEST) +' to upload, or press Enter to keep only the ZIP file: ').strip()
        if choice not in DEST:
            print('LOCAL_ONLY');return
        repo=DEST[choice]
        print('Paste your GitHub token at the password prompt. Verification of a private repository may prompt you again.',flush=True)
        publish(stage,'https://github.com/'+repo+'.git',branch)
        print('https://github.com/'+repo+'/tree/'+branch)

if __name__=='__main__':
    os.umask(0o077)
    try:main()
    except (ValueError,OSError,RuntimeError,KeyError,subprocess.CalledProcessError) as e:
        sys.exit('STOP: '+str(e))
