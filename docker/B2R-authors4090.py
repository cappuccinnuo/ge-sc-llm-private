"""Codex, 2026-12-13. Offline B2R contract experiment with the authors pooling mode.
Run from the accepted 4090 checkout. --now pauses the identified differentiable trainer.
No repository edits, network, automatic publication or restart of differentiable runs.
"""
import argparse
import errno
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import statistics
import subprocess as sp
import sys
import tempfile
import time

SCRIPT = Path(__file__).resolve()
ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT))
REV = '288ab422f129e3be2f0e97643e0bb0895ddb28a7'
OLD = ROOT / 'data/mandohgt-b2r-contract-4090'
REF = ROOT / 'runs/b2r-contract-4090'
WORK = ROOT / 'data/mandohgt-b2r-contract-4090-authors'
OUT = ROOT / 'runs/b2r-contract-4090-authors'
DEVICE = 'cuda:0'
ORDER = [(2, 0), (1, 0), (2, 32)]
VARS = ('V0', 'V3')
OOM = re.compile(r'CUDA out of memory|torch(?:\.cuda)?\.OutOfMemoryError|cudaErrorMemoryAllocation|'
                 r'CUBLAS_STATUS_ALLOC_FAILED|CUDA_ERROR_OUT_OF_MEMORY|CUDA error: out of memory', re.I)


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_text())


def save(path, record):
    tmp = path.with_suffix('.tmp-' + str(os.getpid()))
    tmp.write_text(json.dumps(record, indent=2, allow_nan=False) + '\n')
    tmp.replace(path)


def getlock(f):
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def identity(pid):
    d = Path('/proc') / str(pid)
    try:
        args = (d / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        if args[1:] != ['-u', '-m', 'semgraph.b2r_contract', 'final',
                       '--work', str(OLD.relative_to(ROOT)), '--out', str(REF.relative_to(ROOT)), '--commit', REV]:
            return None
        parent = (d / 'status').read_text().split('PPid:')[1].split()[0]
        p = Path('/proc') / parent
        wrapper = (p / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        if (wrapper[1:] != ['docker/semgraph-b2r-contract.sh', '--4090', 'final']
                or not (p / 'cwd').samefile(ROOT)
                or not (d / 'exe').samefile(ROOT.parent / 'train/bin/python')
                or not (d / 'fd/9').samefile(OLD / '.stage.lock')):
            return None
        return (parent, int((d / 'stat').read_bytes().rsplit(b') ', 1)[1].split()[19]))
    except (OSError, ValueError, IndexError, UnicodeError):
        return None


def take_gpu(stage, previous):
    if getlock(stage):
        print('GPU_STAGE_IDLE')
        return
    found = [(int(p.name), stamp) for p in Path('/proc').glob('[0-9]*')
             if (stamp := identity(p.name)) is not None]
    check(len(found) == 1, 'Cannot identify exactly one accepted 4090 final trainer. No signal sent.')
    pid, stamp = found[0]
    fd = None
    try:
        if hasattr(os, 'pidfd_open') and hasattr(signal, 'pidfd_send_signal'):
            try:
                fd = os.pidfd_open(pid)
                signal.pidfd_send_signal(fd, 0)
            except OSError as exc:
                if exc.errno not in (errno.ENOSYS, errno.ENOTSUP):
                    raise
                if fd is not None:
                    os.close(fd)
                fd = None
        check((REF / 'selection.json').read_bytes() == previous and identity(pid) == stamp,
              'Trainer identity or selection changed. No signal sent.')
        print('PAUSE_FIXED: terminating only the differentiable scheduler PID', pid,
              'and preserving completed folds.')
        if fd is None:
            os.kill(pid, signal.SIGTERM)
        else:
            signal.pidfd_send_signal(fd, signal.SIGTERM)
    finally:
        if fd is not None:
            os.close(fd)
    for _ in range(480):
        if getlock(stage):
            print('FIXED_PAUSED')
            return
        time.sleep(.25)
    raise RuntimeError('Previous stage still holds the lock. No new training started.')


def load_project():
    global m, line, training, config, folds
    from semgraph import b2r_contract as m, b2r_line as line
    from mandohgt import training, config, b2r_folds as folds
    check(config.REPO.resolve() == ROOT and config.DEFAULT_POOLING == 'authors', 'Unexpected checkout or pooling')
    check(len(config.CATEGORIES) == 7 and folds.N_FOLDS == 5 and m.TOTAL == 70, 'Protocol mismatch')


def cfg(v, batch, probe=False):
    return training.run_config('contract', 'category', 2 if probe else 50, 1, 'authors', 'B2R',
                               None if v == 'V0' else v, folds.PROTOCOL, batch, capacity_only=probe)


def jobs(work, variants, cats, batch, probe=False):
    for j in m.jobs(work, cats, variants, batch, probe):
        j['pooling'] = 'authors'
        v = j['variant'] or 'V0'
        actual = training.run_config(j['level'], **{key: val for key, val in j.items()
            if key not in {'level','categories','repeat','graph_root','work'}})
        check(actual == cfg(v, batch, probe) and actual.get('pooling', 'authors') == 'authors',
              'Wrong pooling or training configuration')
        yield j


def preflight():
    check(sp.check_output(['git','rev-parse','HEAD'], text=True).strip() == REV and
          (REF / 'accepted_commit').read_text().strip() == REV, 'Expected accepted 288ab42 checkout')
    sp.run(['git','diff','--quiet','HEAD','--','mandohgt','semgraph','docker','hcg'], check=True)
    load_project()
    from mandohgt import batching, compat
    compat.install()
    import torch, dgl, torch_geometric
    check(torch.cuda.is_available() and '4090' in torch.cuda.get_device_name(0), '4090 is not visible')
    s = read(REF / 'selection.json')
    check(s['commit'] == REV and s['evidence_sha256'] == m.evidence_key(REF, REV, s['stack']),
          'Original graph evidence changed')
    check(s['stack'] == m.current_stack(), 'Training software or GPU environment differs')
    check(any(x['status']=='passed' and (x['workers'],x['batch_files'])==(s['workers'],s['batch_files'])
              for x in s['candidates']), 'No matching accepted runtime')
    print('PREFLIGHT: verifying graph and split digests for all 14 graphs.')
    for c in config.CATEGORIES:
        m.frozen_graphs(OLD, REF, c)
        doc = folds.category_split(c, 'contract')
        check(read(OLD / 'splits/B2R' / folds.PROTOCOL / 'contract' / (c+'.json')) == doc, 'Split changed: '+c)
    for batch in (0, 32):
        for v in VARS:
            original = line.formal_config(v, 1, batch, 'contract')
            check(original.pop('pooling') == 'differentiable' and cfg(v,batch) == original,
                  'Unexpected protocol difference')
        list(jobs(WORK, VARS, list(config.CATEGORIES), batch))
    print('PREFLIGHT_OK: authors / seed 1 / five folds / 50 epochs / V0 and V3')


def links(work):
    work.mkdir(parents=True, exist_ok=True)
    for name in ('graphs-B2R', 'semgraph'):
        path, source = work / name, OLD / name
        if not path.exists() and not path.is_symlink():
            path.symlink_to(source, target_is_directory=True)
        check(path.is_symlink() and path.resolve() == source.resolve() and source.is_dir(), 'Bad graph link: '+name)


def rows_for(work, v, batch, category, probe=False):
    conf = cfg(v,batch,probe)
    root = training.run_root(conf, work)
    meta = read(root / 'run.json')
    report = read(REF / 'graphs' / (category+'.json'))
    check(meta['config'] == conf and meta['graphs'][category] == report['variants'][v]['content_sha256'],
          'Unexpected graph or config for '+v+' '+category)
    return read(root / str(training.REPORTS['contract']).format(category=category))


def probe(workers, batch, dest):
    # Compare both the previous pressure pair and the largest complete training splits.
    ranked = [(p[2],c,i) for c in config.CATEGORIES
              for i,p in enumerate(read(REF/'graphs'/(c+'.json'))['v3_training_pressure'])]
    big = [(c,i) for _,c,i in sorted(ranked, reverse=True)[:2]]
    pairs = [big]
    earlier = m.probe_folds(REF, 2)
    if set(big) != set(earlier):
        pairs.append(earlier)
    evidence = []
    for pair in pairs:
        with tempfile.TemporaryDirectory(dir=WORK, prefix='capacity-') as tmp:
            work = Path(tmp)
            links(work)
            print('V3 authors 2-epoch probe', pair, 'workers',workers,'batch_files',batch)
            cats = sorted(set(c for c,_ in pair))
            started = time.monotonic()
            m.run_folds(work, jobs(work, ('V3',), cats, batch, True), workers, DEVICE, pair)
            seconds = time.monotonic()-started
            records = []
            for c in cats:
                doc = folds.category_split(c,'contract')
                for row in rows_for(work,'V3',batch,c,True):
                    f = row['repeat']
                    check((c,f) in pair and row.get('capacity_only') is True and '1' not in row and
                          row['training_seed']==1 and row['split_sha256']==folds.digest(doc) and
                          row['inference_files']==len(doc['repeats'][f]['test']), 'Invalid probe record')
                    records.append(dict(category=c,**row))
                    peak = row.get('peak_allocated_bytes')
                    if peak:
                        print('PEAK',c,'fold',f,round(peak/2**30,2),'GiB')
            check(len(records)==len(pair) and {(r['category'],r['repeat']) for r in records}==set(pair),
                  'Incomplete capacity probe')
            if workers == 2:
                check(len({r['worker_pid'] for r in records})==2 and
                      max(r['started'] for r in records) < min(r['finished'] for r in records),
                      'The two tasks did not actually overlap')
            evidence.append(dict(pair=pair,wall_seconds=seconds,folds=records))
    save(dest,dict(pooling='authors',workers=workers,batch_files=batch,probes=evidence,commit=REV))


def report(batch, target):
    ref = read(REF/'selection.json')
    raw, summary = [], []
    for v in VARS:
        for c in config.CATEGORIES:
            records = rows_for(WORK,v,batch,c)
            doc = folds.category_split(c,'contract')
            check(folds.checked_results(records,doc,1) == set(range(5)), 'Missing folds')
            support = read(REF/'graphs'/(c+'.json'))['test_support']
            group = []
            for r in sorted(records, key=lambda row:row['fold']):
                f = r['fold']
                check(r['stack']==ref['stack'] and [r[k]['support'] for k in ('0','1')]==support[f]
                      and not r.get('capacity_only'), 'Stack or support mismatch')
                metrics = dict(buggy_f1=100*r['1']['f1-score'], macro_f1=100*r['macro avg']['f1-score'],
                               train_seconds=float(r['train_time']),test_seconds=float(r['test_time']))
                check(all(math.isfinite(x) and x>=0 for x in metrics.values()) and
                      max(metrics['buggy_f1'],metrics['macro_f1'])<=100,'Invalid metrics')
                raw.append(dict(variant=v,category=c,fold=f,seed=1,pooling='authors',batch_files=batch,
                                test_files=r['test_files'],**metrics))
                group.append(metrics)
            summary.append(dict(variant=v,category=c,pooling='authors',batch_files=batch,
                                **{k+'_mean':statistics.mean(x[k] for x in group) for k in group[0]}))
    check(len(raw)==70,'Incomplete report')
    line.csv_rows(target/'fold_metrics.csv',raw)
    line.csv_rows(target/'summary.csv',summary)
    print('AUTHORS_DONE: 70/70 verified.', target/'summary.csv')


def action(mode, workers, batch, dest):
    load_project()
    if mode=='probe':
        probe(workers,batch,dest)
    elif mode=='train':
        m.run_folds(WORK,jobs(WORK,VARS,list(config.CATEGORIES),batch),workers,DEVICE)
        report(batch,dest)


def execute(stage, *args):
    # A fresh interpreter and allocator for each trial. Keep the shared stage lock in the child.
    cmd=[sys.executable,'-u',str(SCRIPT),*map(str,args)]
    oom=False
    with sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors='replace',pass_fds=(stage.fileno(),)) as p:
        for line in p.stdout:
            print(line,end='',flush=True)
            oom=oom or bool(OOM.search(line))
        code=p.wait()
    if code and not oom:
        raise RuntimeError('Stage failed without a recognized CUDA OOM. Inspect the preceding log.')
    return code==0


def control(now):
    check(not WORK.is_symlink() and not OUT.is_symlink(), 'Unexpected output symlink')
    WORK.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    with (WORK/'.authors.lock').open('a') as own, (OLD/'.stage.lock').open('a') as stage:
        check(getlock(own), 'Authors experiment already active')
        links(WORK)
        previous=(REF/'selection.json').read_bytes()
        check(execute(stage,'preflight'), 'Preflight failed. Original process unchanged.')
        check(previous==(REF/'selection.json').read_bytes(), 'Selection changed during preflight')
        if not now:
            return
        if (OUT/'complete.json').exists():
            print('Already complete:',read(OUT/'complete.json'))
            return
        take_gpu(stage,previous)
        check(previous==(REF/'selection.json').read_bytes(),'Original selection changed')
        time.sleep(2)
        record=OUT/'status.json'
        index=0
        if record.exists():
            state=read(record)
            check(state['commit']==REV and state['pooling']=='authors','Unrecognized prior state')
            index=state['candidate']
        for i in range(index,len(ORDER)):
            w,b=ORDER[i]
            mode='FULL' if b==0 else 'BATCH32'
            info=dict(commit=REV,pooling='authors',candidate=i,workers=w,batch_files=b,epochs=50,
                      seed=1,launcher_sha256=hashlib.sha256(SCRIPT.read_bytes()).hexdigest())
            save(record,dict(info,stage='probe'))
            print('TEST_AUTHORS',w,mode,flush=True)
            evidence=OUT/f'probe-w{w}-b{b}.json'
            if not execute(stage,'probe',w,b,evidence):
                print('PROBE_OOM',w,mode)
                continue
            target=OUT/mode.lower()
            target.mkdir(exist_ok=True)
            save(record,dict(info,stage='formal'))
            print('TRAIN_AUTHORS',w,mode,'V0 + V3, 70 fits, no differentiable jobs')
            if execute(stage,'train',w,b,target):
                save(record,dict(info,stage='complete'))
                save(OUT/'complete.json',dict(info,summary=str(target/'summary.csv')))
                return
            print('TRAIN_OOM',w,mode,'Saved folds kept. Trying next authors configuration.')
        raise RuntimeError('No authors configuration fit. Differentiable training remains paused.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['preflight','probe','train'],nargs='?')
    parser.add_argument('params',nargs='*')
    parser.add_argument('--now',action='store_true',help='pause the current repaired run and launch authors only')
    args=parser.parse_args()
    if args.action=='preflight':
        preflight()
    elif args.action:
        w,b,d=args.params
        action(args.action,int(w),int(b),Path(d))
    else:
        control(args.now)
