"""Compare 2x32 with the accepted 1x32 timing on the same two V3 folds."""
import argparse
import hashlib
import os
import runpy
import shutil
import tempfile
from pathlib import Path

V3 = '78d4ad45c818a0bec25b8f518d397d6af11dc9bfacc36e303f94d42768d03907'


def compare(h, run, backup, base):
    read = h['read']
    prior = read(backup)
    shutil.copytree(h['OUT'] / 'graphs', run / 'graphs')
    print('TEST_2x32: comparing two workers against %.2fs on one worker' % base['wall_seconds'])
    rc, oom = h['execute'](h['GPU'] + ['-m', 'semgraph.b2r_contract', 'benchmark',
                                      '--work', str(h['WORK']), '--out', str(run), '--workers', '2',
                                      '--batch-files', '32', '--commit', h['COMMIT']])
    if rc:
        print('PROBE_OOM' if oom else 'PROBE_FAILED', rc)
        return False
    selection = read(run / 'selection.json')
    candidate = selection['candidates'][0]
    if (any(selection[k] != prior[k] for k in ('commit', 'stack', 'evidence_sha256'))
            or (selection['workers'], selection['batch_files']) != (2, 32)
            or (candidate['workers'], candidate['batch_files'], candidate['status']) != (2, 32, 'passed')):
        raise ValueError('inconsistent benchmark environment or selection')

    def folds(row):
        return sorted((f['category'], f['repeat'], f['split_sha256']) for f in row['folds'])

    if len(candidate['folds']) != 2 or folds(candidate) != folds(base):
        raise ValueError('benchmark folds differ')
    seconds = candidate['wall_seconds']
    for row in candidate['folds']:
        print('WORKER_PEAK', row['worker_pid'], row['category'],
              '%.2f GiB allocated' % (row['peak_allocated_bytes'] / 2**30))
    print('COMPARE: 1x32 %.2fs | 2x32 %.2fs' % (base['wall_seconds'], seconds))
    return 0 < seconds < base['wall_seconds']


def main(h, pid):
    os.chdir(h['ROOT'])
    for key in ('WORKERS', 'BATCH', 'REPEATS', 'PYTHONPATH', 'PYTHONHOME'):
        os.environ.pop(key, None)
    os.environ.update(PYTHONHASHSEED='0', PYTHONUNBUFFERED='1', B2R_HOME=str(h['ROOT'].parent))
    work, out, require = h['WORK'], h['OUT'], h['require']
    with (work / '.w2b32.lock').open('a') as own, (work / '.switch-full.lock').open('a') as guard, \
            (work / '.stage.lock').open('a') as stage:
        require(h['lock'](own), 'a 2x32 test or its training job is already active')
        base = h['baseline']()
        run = Path(tempfile.mkdtemp(prefix='compare-w2b32-', dir=out)).resolve()
        backup = run / 'previous.json'
        shutil.copy2(h['SEL'], backup)
        print('BACKUP', backup)
        if not h['lock'](stage):
            started = h['birth'](pid)
            require(started is not None and h['matching_job'](pid),
                    'PID is not the expected Batch 32 trainer. No signal sent.')
            fd = h['open_handle'](pid)
            try:
                print('STOP_1x32: releasing GPU now. Saved folds are retained. PID', pid)
                h['stop_saved_job'](pid, started, fd, backup)
            finally:
                if fd is not None:
                    os.close(fd)
        # The old full-graph controller holds guard while its restored 1x32 job runs.
        h['reacquire'](guard)
        h['reacquire'](stage)
        require(h['SEL'].read_bytes() == backup.read_bytes(), 'selection changed while releasing GPU')
        try:
            faster = compare(h, run, backup, base)
        except Exception as exc:
            print('PROBE_INVALID:', exc)
            faster = False
        candidate = run / 'selection.json'
        if faster:
            h['install'](candidate, backup)
            print('SWITCH_2x32: same Batch 32 run IDs, two workers')
            rc, oom = h['train'](stage)
            if not rc:
                return
            require(oom, 'formal training error unrelated to memory. Inspect log.')
            h['reacquire'](stage)
            h['install'](backup, candidate)
            print('FORMAL_OOM: restoring single worker')
        require(h['SEL'].read_bytes() == backup.read_bytes(), 'unexpected selection change')
        print('RESUME_1x32: reusing saved folds')
        rc, _ = h['train'](stage)
        require(not rc, 'single-worker training exited. Inspect log.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--now', required=True, type=int, metavar='BATCH32_PYTHON_PID')
    args = parser.parse_args()
    tool = Path('/root/autodl-tmp/full4090-v3.py')
    if hashlib.sha256(tool.read_bytes()).hexdigest() != V3:
        raise SystemExit('STOP: expected the verified full4090-v3.py helper')
    main(runpy.run_path(str(tool)), args.now)
