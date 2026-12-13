"""Run outside the accepted checkout. Only --auto authorizes a switch at a fold boundary."""
import argparse
import errno
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess as sp
import tempfile
import time
from pathlib import Path

ROOT = Path('/root/autodl-tmp/b2r4090/semgraph-4090')
COMMIT = '288ab422f129e3be2f0e97643e0bb0895ddb28a7'
WORK = Path('data/mandohgt-b2r-contract-4090')
OUT = Path('runs/b2r-contract-4090')
SEL = OUT / 'selection.json'
FINAL = OUT / 'logs/final.log'
CMD = ['bash', 'docker/semgraph-b2r-contract.sh', '--4090', 'final']
GPU = ['bash', '-ec', 'source docker/b2r-autodl.sh\ngpu python -u "$@"', 'b2r']
OOM = re.compile(r'out of memory|OutOfMemoryError|cudaErrorMemoryAllocation|CUBLAS_STATUS_ALLOC_FAILED|'
                 r'CUDA_ERROR_OUT_OF_MEMORY|exceeds available memory|no measured combination fit', re.I)


def say(*parts):
    print(*parts, flush=True)


def require(ok, msg):
    if not ok:
        raise SystemExit('STOP: ' + msg)


def read(path):
    return json.loads(path.read_text())


def install(path, expected):
    require(SEL.read_bytes() == expected.read_bytes(), 'selection changed unexpectedly')
    if path != expected:
        with tempfile.NamedTemporaryFile(dir=OUT, delete=False) as f:
            f.write(path.read_bytes())
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name, SEL)


def lock(handle):
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def reacquire(stage):
    for _ in range(240):
        if lock(stage):
            return
        time.sleep(.25)
    raise SystemExit('STOP: another job holds the stage lock. No concurrent job started.')


def baseline():
    require(sp.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() == COMMIT
            and (OUT / 'accepted_commit').read_text().strip() == COMMIT, 'checkout or acceptance changed')
    sp.run(['git', 'diff', '--quiet', 'HEAD', '--', 'docker', 'semgraph', 'mandohgt', 'hcg'], check=True)
    s = read(SEL)
    require(s['commit'] == COMMIT and (s['workers'], s['batch_files']) == (1, 32),
            'expected the accepted Batch 32 job with one worker')
    require(len(list((OUT / 'graphs').glob('*.json'))) == 7, 'expected seven graph reports')
    if FINAL.is_file():
        last = FINAL.read_text(errors='replace').split('B2R contract RTX 4090 final at')[-1]
        require('70/70 verified' not in last and '[70/70]' not in last, 'formal run already complete')
    return next(c for c in s['candidates'] if (c['workers'], c['batch_files'], c['status']) == (1, 32, 'passed'))


def matching_job(pid):
    # The launcher shares descriptor 9 with its foreground Python job.
    d = Path('/proc') / str(pid)
    try:
        args = (d / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        if args[1:] != ['-u', '-m', 'semgraph.b2r_contract', 'final', '--work', str(WORK),
                       '--out', str(OUT), '--commit', COMMIT]:
            return False
        parent = (d / 'status').read_text().split('PPid:')[1].split()[0]
        p = Path('/proc') / parent
        wrapper = (p / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        return ((d / 'exe').samefile(ROOT.parent / 'train/bin/python') and (p / 'cwd').samefile(ROOT)
                and wrapper[1:] == CMD[1:] and (d / 'fd/9').samefile(WORK / '.stage.lock'))
    except (OSError, IndexError, UnicodeError):
        return False


def birth(pid):
    # stat field 22. The command name in parentheses may itself contain spaces or ')'.
    try:
        return int((Path('/proc') / str(pid) / 'stat').read_bytes().rsplit(b') ', 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def open_handle(pid):
    # Some Conda Python builds omit one of these functions even on recent kernels.
    if not callable(getattr(os, 'pidfd_open', None)) or not callable(getattr(signal, 'pidfd_send_signal', None)):
        return None
    try:
        fd = os.pidfd_open(pid)
    except OSError as exc:
        if exc.errno in (errno.ENOSYS, errno.ENOTSUP):
            return None
        raise
    try:
        signal.pidfd_send_signal(fd, 0)
    except OSError as exc:
        os.close(fd)
        if exc.errno in (errno.ENOSYS, errno.ENOTSUP):
            return None
        raise
    return fd


def stop_saved_job(pid, started, fd, original):
    require(SEL.read_bytes() == original.read_bytes() and matching_job(pid)
            and started is not None and birth(pid) == started, 'job or selection changed. No signal sent.')
    if fd is None:
        os.kill(pid, signal.SIGTERM)
    else:
        signal.pidfd_send_signal(fd, signal.SIGTERM)


def wait_fold(stage, original):
    if lock(stage):
        say('IDLE: training lock is free.')
        return
    jobs = [int(p.name) for p in Path('/proc').glob('[0-9]*') if matching_job(p.name)]
    require(len(jobs) == 1, 'could not identify exactly one 4090 final job. No signal sent.')
    pid = jobs[0]
    started = birth(pid)
    require(started is not None and matching_job(pid), 'job changed. No signal sent.')
    fd = open_handle(pid)
    try:
        with FINAL.open('rb') as log:
            log.seek(0, 2)
            say('WAIT_FOLD: waiting for the current Batch 32 fold to be saved. PID', pid,
                '(pidfd)' if fd is not None else '(verified PID and start time)')
            start = time.monotonic()
            line = b''
            while True:
                line += log.readline()
                if not line.endswith(b'\n'):
                    require(matching_job(pid) and birth(pid) == started, 'job changed or exited. No signal sent.')
                    require(time.monotonic() - start < 12 * 3600, 'wait timed out. No signal sent.')
                    time.sleep(.25)
                    continue
                m = re.match(rb'^\[(\d+)/70\] .*\(worker (\d+)\)', line)
                line = b''
                if m and int(m[2]) == pid:
                    require(int(m[1]) < 70, 'already finished. Leaving the final report alone.')
                    stop_saved_job(pid, started, fd, original)
                    say('FOLD_SAVED:', int(m[1]), '/70. Releasing GPU after the recorded fold.')
                    break
    finally:
        if fd is not None:
            os.close(fd)
    reacquire(stage)


# In the temporary test process only, choose two whole training folds by total V3 nodes.
# These are separate from the original timing folds selected by 16-file pressure.
STRESS = """
from pathlib import Path
from semgraph import b2r_contract as m
import tempfile, sys
work, out = [Path(x).resolve() for x in sys.argv[1:3]]
workers = int(sys.argv[3])
ranked = [(p[2], c, i) for c in m.config.CATEGORIES
          for i, p in enumerate(m.read(out / 'graphs' / (c + '.json'))['v3_training_pressure'])]
selected = [(c, i) for _, c, i in sorted(ranked, reverse=True)[:2]]
print('Largest V3 folds by training node count:', selected)
m.probe_folds = lambda out, workers: selected
with tempfile.TemporaryDirectory(dir=work, prefix='full-check-') as d:
    scratch = Path(d)
    for name in ('graphs-B2R', 'semgraph'):
        (scratch / name).symlink_to(work / name)
    m.probe(scratch, out, workers, 0, out / 'stress.json')
"""


def execute(cmd):
    oom = False
    with sp.Popen(cmd, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors='replace') as child:
        for line in child.stdout:
            print(line, end='', flush=True)
            oom = oom or bool(OOM.search(line))
        return child.wait(), oom


def trial(folder, workers, base, original):
    shutil.copytree(OUT / 'graphs', folder / 'graphs')
    say(f'TEST_{workers}_FULL: WORKERS={workers} BATCH=0')
    rc, oom = execute(GPU + ['-m', 'semgraph.b2r_contract', 'benchmark', '--work', str(WORK),
                             '--out', str(folder), '--workers', str(workers), '--batch-files', '0',
                             '--commit', COMMIT])
    if rc:
        say('PROBE_OOM' if oom else 'PROBE_FAILED', 'workers', workers, 'exit', rc)
        return False
    s = read(folder / 'selection.json')
    old = read(original)
    require(all(s[k] == old[k] for k in ('commit', 'stack', 'evidence_sha256')), 'runtime or graph mismatch')
    require((s['workers'], s['batch_files']) == (workers, 0), 'wrong trial selection')
    result = s['candidates'][0]
    require((result['workers'], result['batch_files'], result['status']) == (workers, 0, 'passed')
            and len(result['folds']) == 2, 'incomplete test')

    def ids(r):
        return sorted((f['category'], f['repeat']) for f in r['folds'])

    require(ids(base) == ids(result), 'probes used different folds')
    elapsed = result['wall_seconds']
    say('COMPARE: %d x full %.2fs, 1 x 32 %.2fs' % (workers, elapsed, base['wall_seconds']))
    if not 0 < elapsed < base['wall_seconds']:
        say('NO_SPEED_GAIN: keeping this candidate out of formal training.')
        return False
    say(f'STRESS_{workers}_FULL: two largest training folds by node count.')
    rc, oom = execute(GPU + ['-c', STRESS, str(WORK), str(folder), str(workers)])
    if rc:
        say('STRESS_OOM' if oom else 'STRESS_FAILED', 'workers', workers, 'exit', rc)
        return False
    check = read(folder / 'stress.json')
    require((check['workers'], check['batch_files']) == (workers, 0) and len(check['folds']) == 2
            and all(f['stack'] == s['stack'] for f in check['folds']), 'bad stress result')
    return True


def train(stage):
    fcntl.flock(stage, fcntl.LOCK_UN)
    return execute(CMD)


def main():
    os.chdir(ROOT)
    for k in ('WORKERS', 'BATCH', 'REPEATS', 'PYTHONPATH', 'PYTHONHOME'):
        os.environ.pop(k, None)
    os.environ.update(PYTHONHASHSEED='0', PYTHONUNBUFFERED='1', B2R_HOME=str(ROOT.parent))
    with (WORK / '.switch-full.lock').open('a') as guard, (WORK / '.stage.lock').open('a') as stage:
        require(lock(guard), 'another switch helper is active')
        base = baseline()
        run = Path(tempfile.mkdtemp(prefix='full-fallback-', dir=OUT)).resolve()
        original = run / 'selection-b32.json'
        shutil.copy2(SEL, original)
        say('Backup and separate probe logs:', run)
        wait_fold(stage, original)
        current = original
        for workers in (2, 1):
            require(SEL.read_bytes() == current.read_bytes(), 'selection changed while waiting')
            folder = run / f'w{workers}'
            if not trial(folder, workers, base, original):
                continue
            candidate = folder / 'selection.json'
            install(candidate, current)
            current = candidate
            say(f'SWITCH_{workers}_FULL: reusing only recorded full-graph folds.')
            rc, oom = train(stage)
            if not rc:
                return
            require(oom, f'formal training stopped with non-memory error {rc}. Inspect log.')
            say(f'FINAL_OOM: {workers} worker(s), preserving completed full-graph results.')
            reacquire(stage)
        install(original, current)
        say('RESUME_1x32: both full-graph options ruled out. Reusing saved Batch 32 folds.')
        rc, _ = train(stage)
        require(not rc, f'Batch 32 exited with status {rc}. Inspect log.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--auto', required=True, action='store_true',
                        help='switch after one saved fold, or begin when idle')
    parser.parse_args()
    main()
