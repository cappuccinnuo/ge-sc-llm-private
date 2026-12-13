"""Codex, 2026-12-13. Rank authors-only 4090 probes using the accepted B2R checkout."""
import argparse
import errno
import hashlib
import math
import os
from pathlib import Path
import runpy
import signal
import sys
import time
from types import SimpleNamespace

BASE = Path('/root/autodl-tmp/B2R-authors4090.py')
SHA = '2f9c0aa1c37e76748bc31eba94358c17d435596b6add545c182828c4618ca527'
CHOICES = ((2,32),(2,64),(2,128),(1,256))


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity(h, pid):
    d = Path('/proc') / str(pid)
    try:
        start = (d/'stat').read_bytes().rsplit(b') ',1)[1].split()[19]
        args = (d/'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        if args[1:] != ['-u',str(BASE),'train','2','32',str(h.OUT/'batch32')]:
            return
        parent = (d/'status').read_text().split('PPid:')[1].split()[0]
        p = d.parent/parent
        cmd = (p/'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        if (cmd[1:] != ['-u',str(BASE),'--now'] or not (p/'cwd').samefile(h.ROOT)
                or not (d/'exe').samefile(sys.executable) or not (p/'exe').samefile(sys.executable)):
            return
        if not any(os.path.realpath(f)==str(h.OLD/'.stage.lock') for f in (d/'fd').iterdir()):
            return
        return (parent,start)
    except (OSError,ValueError,IndexError,UnicodeError):
        return


def exclusive(h, own, stage, state):
    if h.getlock(own):
        require(h.getlock(stage),'A different training stage is active. No signal sent.')
        return
    matches=[(int(p.name),s) for p in Path('/proc').glob('[0-9]*') if (s:=identity(h,p.name))]
    require(len(matches)==1,'Cannot verify a unique authors 2x32 scheduler. No signal sent.')
    pid, stamp=matches[0]
    fd=None
    try:
        if callable(getattr(os,'pidfd_open',None)) and callable(getattr(signal,'pidfd_send_signal',None)):
            try:
                fd=os.pidfd_open(pid)
                signal.pidfd_send_signal(fd,0)
            except OSError as e:
                if e.errno not in (errno.ENOSYS,errno.ENOTSUP):
                    raise
                if fd is not None:
                    os.close(fd)
                fd=None
        require(h.read(h.OUT/'status.json')==state and identity(h,pid)==stamp,'Trainer changed. No signal sent.')
        print('STOP_2x32 scheduler',pid,'retaining completed folds',flush=True)
        if fd is None:
            os.kill(pid,signal.SIGTERM)
        else:
            signal.pidfd_send_signal(fd,signal.SIGTERM)
    finally:
        if fd is not None:
            os.close(fd)
    for _ in range(480):
        if h.getlock(own) and h.getlock(stage):
            return
        time.sleep(.25)
    raise RuntimeError('Previous job still owns GPU locks. No new training started.')


def score(h, path, w, b, pairs, stack):
    d=h.read(path)
    require((d['commit'],d['pooling'],d['workers'],d['batch_files'])==(h.REV,'authors',w,b),
            'Wrong probe configuration')
    require([p['pair'] for p in d['probes']]==pairs,'Different probe folds')
    wall=0.
    peak=0
    for group in d['probes']:
        rows=group['folds']
        require(len(rows)==2 and sorted([[r['category'],r['repeat']] for r in rows])==sorted(group['pair']),
                'Incomplete probe')
        elapsed=float(group['wall_seconds'])
        require(math.isfinite(elapsed) and elapsed>0,'Invalid timing')
        wall+=elapsed
        if w==2:
            require(len({r['worker_pid'] for r in rows})==2 and
                    max(r['started'] for r in rows)<min(r['finished'] for r in rows),'Missing overlap')
        for r in rows:
            meta=h.read(h.REF/'graphs'/(r['category']+'.json'))
            require(r['stack']==stack and r['split_sha256']==meta['split_sha256'] and
                    r['capacity_only'] is True and '1' not in r and r['training_seed']==1 and
                    r['inference_files']==sum(meta['test_support'][r['repeat']]) and
                    r['peak_allocated_bytes']>0,'Invalid probe evidence')
            peak=max(peak,r['peak_allocated_bytes'])
    return dict(workers=w,batch_files=b,wall_seconds=wall,peak_worker_gib=peak/2**30,status='passed')


def get_pairs(h):
    pressure=[(v,c,i) for c in h.config.CATEGORIES for i,v in
              enumerate(h.read(h.REF/'graphs'/(c+'.json'))['v3_training_pressure'])]
    big=[[c,i] for _,c,i in sorted([(v[2],c,i) for v,c,i in pressure],reverse=True)[:2]]
    small=[[c,i] for _,c,i in sorted(pressure,reverse=True)[:2]]
    return [big] if sorted(big)==sorted(small) else [big,small]


def compare(h, q, stage, ref, pairs, baseline):
    results=[baseline]
    print('CACHED 2x32 %.2fs'%baseline['wall_seconds'],flush=True)
    for w,b in CHOICES[1:]:
        path=q/f'probe-w{w}-b{b}.json'
        print('TEST',w,'x',b,flush=True)
        if path.exists() or h.execute(stage,'probe',w,b,path):
            row=score(h,path,w,b,pairs,ref['stack'])
            print('PASS %dx%d %.2fs peak %.2f GiB/worker'%(w,b,row['wall_seconds'],row['peak_worker_gib']))
        else:
            print('OOM',w,b)
            row=dict(workers=w,batch_files=b,status='oom')
        results.append(row)
    ranked=sorted((r for r in results if r['status']=='passed'),key=lambda x:x['wall_seconds'])
    for r in ranked:
        print('RANK %dx%d %.2fs %.2fx vs 2x32'%(r['workers'],r['batch_files'],r['wall_seconds'],
                                               baseline['wall_seconds']/r['wall_seconds']))
    winner=ranked[0]
    print('FASTEST %dx%d'%(winner['workers'],winner['batch_files']),flush=True)
    h.save(q/'comparison.json',dict(commit=h.REV,pooling='authors',pairs=pairs,results=results,winner=winner,
                                    evidence_sha256=ref['evidence_sha256'],probe_epochs=2))
    return ranked


def finish(h,q,stage,ranked):
    for r in ranked:
        w,b=r['workers'],r['batch_files']
        dest=h.OUT/f'batch{b}'
        dest.mkdir(exist_ok=True)
        state=dict(workers=w,batch_files=b,stage='formal',pooling='authors',commit=h.REV,seed=1,epochs=50)
        h.save(q/'status.json',state)
        print('TRAIN_AUTHORS %dx%d V0 + V3'%(w,b),flush=True)
        if h.execute(stage,'train',w,b,dest):
            state.update(stage='complete',summary=str(dest/'summary.csv'))
            h.save(q/'status.json',state)
            h.save(h.OUT/'complete.json',state)
            return
        print('FORMAL_OOM',w,b,'trying next passing configuration')
    raise RuntimeError('No configuration completed. Saved folds retained.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--now',action='store_true',help='interrupt the verified 2x32 trainer, compare and resume')
    ap.add_argument('--fastest',action='store_true',help='train the winner instead of resuming 2x32 after timing')
    args=ap.parse_args()
    require(digest(BASE)==SHA,'Original B2R-authors4090.py hash mismatch')
    h=SimpleNamespace(**runpy.run_path(str(BASE)))
    q=h.OUT/'quick-v1'
    require(not h.OUT.is_symlink() and not h.WORK.is_symlink() and not q.is_symlink(),'Unexpected symlink')
    q.mkdir(exist_ok=True)
    with (q/'.lock').open('a') as guard,(h.WORK/'.authors.lock').open('a') as own,(h.OLD/'.stage.lock').open('a') as stage:
        require(h.getlock(guard),'Quick run already active')
        if (h.OUT/'complete.json').exists():
            print('Already complete',h.read(h.OUT/'complete.json'))
            return
        state=h.read(h.OUT/'status.json')
        require((state['commit'],state['pooling'],state['stage'],state['workers'],state['batch_files'],
                 state['launcher_sha256'])==(h.REV,'authors','formal',2,32,SHA),'Expected authors 2x32')
        ref=h.read(h.REF/'selection.json')
        require(h.execute(stage,'preflight'),'Preflight failed')
        from mandohgt import config
        h.config=config
        pairs=get_pairs(h)
        baseline=score(h,h.OUT/'probe-w2-b32.json',2,32,pairs,ref['stack'])
        require(ref==h.read(h.REF/'selection.json') and digest(BASE)==SHA,'Inputs changed')
        print('READY',pairs,'2x32 seconds',baseline['wall_seconds'],flush=True)
        if not args.now:
            return
        exclusive(h,own,stage,state)
        if (h.OUT/'complete.json').exists():
            return
        require(ref==h.read(h.REF/'selection.json') and state==h.read(h.OUT/'status.json'),'State changed')
        h.save(q/'status.json',dict(stage='benchmark',pairs=pairs))
        try:
            ranked=compare(h,q,stage,ref,pairs,baseline)
        except Exception:
            import traceback
            traceback.print_exc()
            print('TEST_FAILED: resuming original authors 2x32')
            ranked=[baseline]
        finish(h,q,stage,ranked if args.fastest else [baseline])


if __name__=='__main__':
    main()
