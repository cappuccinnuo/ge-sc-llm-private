"""Linux integration tests for the actual launcher with a simulated GPU module."""
import json
import os
import runpy
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = '288ab422f129e3be2f0e97643e0bb0895ddb28a7'
FAKE = """
from pathlib import Path
from types import SimpleNamespace
import json, sys, time, os

config = SimpleNamespace(CATEGORIES=list("abcdefg"))
case = os.environ['SIMULATED']
def read(p):
    return json.loads(p.read_text())
def probe(scratch, out, w, batch, path):
    assert probe_folds(out, w) == [('g', 1), ('g', 0)]
    assert (scratch / 'graphs-B2R').exists() and batch == 0
    if case == 'stress' and w == 2:
        sys.exit('CUDA out of memory')
    path.write_text(json.dumps(dict(workers=w, batch_files=0, folds=[{'stack':1}]*2)))
if __name__ == '__main__':
    out = Path(sys.argv[sys.argv.index('--out')+1])
    if sys.argv[1] == 'final':
        if os.environ.get('OLD'):
            Path('ready').touch()
            for _ in range(200):
                if Path('go').exists():
                    break
                time.sleep(.05)
            Path('saved').touch()
            print('[1/70] B2R result (worker %s)' % os.getpid(), flush=True)
            time.sleep(5)
        else:
            s = read(out/'selection.json')
            w, b = s['workers'], s['batch_files']
            print('SIM', w, b)
            if case in ('final', 'both_final') and b == 0 and (w == 2 or case == 'both_final'):
                sys.exit('CUDA out of memory')
            if case == 'bad_final':
                sys.exit('input mismatch')
    else:
        assert sys.argv[1]=='benchmark'
        w = int(sys.argv[sys.argv.index('--workers')+1])
        assert sys.argv[sys.argv.index('--batch-files')+1]=='0'
        if case=='both' or (case=='timing' and w==2):
            sys.exit('no measured combination fit')
        s=read(Path('runs/b2r-contract-4090/selection.json'))
        s.update(workers=w, batch_files=0)
        s['candidates'][0].update(workers=w, batch_files=0, wall_seconds=170 if case=='slow' else 100)
        (out/'selection.json').write_text(json.dumps(s))
"""


class FullGraphSwitch(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        home = Path(scratch.name)
        repo = self.repo = home / 'semgraph-4090'
        repo.mkdir()
        (home / 'train/bin').mkdir(parents=True)
        (home / 'train/bin/python').symlink_to(sys.executable)
        (repo / 'docker').mkdir()
        for name in ('b2r-autodl.sh', 'semgraph-b2r-common.sh', 'semgraph-b2r-contract.sh'):
            shutil.copy2(ROOT / 'docker' / name, repo / 'docker' / name)
        (repo / 'semgraph').mkdir()
        (repo / 'semgraph/__init__.py').touch()
        (repo / 'semgraph/b2r_contract.py').write_text(FAKE)
        for cmd in [['init','-q'], ['add','.'], ['-c','user.name=Test','-c','user.email=test@example.invalid',
                                             '-c','commit.gpgsign=false','commit','-qm','fixture']]:
            sp.run(['git', *cmd], cwd=repo, check=True)
        rev = sp.check_output(['git','rev-parse','HEAD'], cwd=repo, text=True).strip()
        script = home / 'switch.py'
        text = (ROOT / 'docker/b2r4090_full.py').read_text()
        script.write_text(text.replace('/root/autodl-tmp/b2r4090/semgraph-4090',str(repo)).replace(BASE,rev))
        self.command = [sys.executable, str(script), '--auto']
        for d in ['graphs-B2R','semgraph']:
            (repo / 'data/mandohgt-b2r-contract-4090' / d).mkdir(parents=True)
        self.out = repo / 'runs/b2r-contract-4090'
        (self.out / 'graphs').mkdir(parents=True)
        (self.out / 'accepted_commit').write_text(rev)
        for i, cat in enumerate('abcdefg'):
            (self.out / 'graphs' / (cat+'.json')).write_text(json.dumps(
                dict(v3_training_pressure=[[0,0,2*i], [0,0,2*i+1]])))
        self.prev = dict(commit=rev, workers=1, batch_files=32, evidence_sha256='abc', stack=1, candidates=[
            dict(workers=1, batch_files=32, status='passed', wall_seconds=160,
                 folds=[dict(category='a', repeat=2), dict(category='b', repeat=0)])])
        self.sel = self.out / 'selection.json'
        self.sel.write_text(json.dumps(self.prev))
        self.env = dict(os.environ, B2R_HOME=str(home))
        for k in ['BATCH', 'WORKERS', 'REPEATS', 'OLD']:
            self.env.pop(k, None)

    def run_switch(self, case):
        return sp.run(self.command, cwd=self.repo, env=dict(self.env, SIMULATED=case), text=True,
                      capture_output=True, timeout=15)

    def test_order(self):
        expected = {'pass': ['2 0'], 'timing': ['1 0'], 'stress': ['1 0'], 'final': ['2 0', '1 0'],
                    'both': ['1 32'], 'slow': ['1 32'], 'both_final': ['2 0', '1 0', '1 32']}
        for case, order in expected.items():
            with self.subTest(case=case):
                self.sel.write_text(json.dumps(self.prev))
                (self.out / 'logs/final.log').unlink(missing_ok=True)
                r = self.run_switch(case)
                self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
                self.assertEqual([s[4:] for s in r.stdout.splitlines() if s.startswith('SIM ')],order)
                if case != 'pass':
                    self.assertLess(r.stdout.index('TEST_2_FULL'), r.stdout.index('TEST_1_FULL'))
                if order[-1] == '1 32':
                    self.assertLess(r.stdout.index('TEST_1_FULL'), r.stdout.index('RESUME_1x32'))
                    self.assertEqual(json.loads(self.sel.read_text()), self.prev)

    def test_non_oom_stops(self):
        r = self.run_switch('bad_final')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('non-memory error', r.stderr)
        self.assertNotIn('RESUME_1x32', r.stdout)

    def test_wait_for_saved_fold(self):
        self.check_saved_fold()

    def test_conda_without_pidfd(self):
        script = Path(self.command[1])
        script.write_text(script.read_text().replace(
            'import signal\n', 'import signal\nif hasattr(signal, "pidfd_send_signal"):\n    del signal.pidfd_send_signal\n'))
        self.check_saved_fold(fallback=True)

    def test_no_pidfd_open(self):
        script = Path(self.command[1])
        script.write_text(script.read_text().replace(
            'import signal\n', 'import signal\nif hasattr(os, "pidfd_open"):\n    del os.pidfd_open\n'))
        self.check_saved_fold(fallback=True)

    def test_guard_rejects_pid_reuse_or_wrong_process(self):
        tool = runpy.run_path(self.command[1])
        stop = tool['stop_saved_job']
        started = tool['birth'](os.getpid())
        self.assertIsInstance(started, int)
        with patch.dict(stop.__globals__, {'SEL': self.sel}), patch('os.kill') as send:
            with self.assertRaisesRegex(SystemExit, 'No signal sent'):
                stop(os.getpid(), started, None, self.sel)
            with patch.dict(stop.__globals__, {'matching_job': lambda pid: True}):
                with self.assertRaisesRegex(SystemExit, 'No signal sent'):
                    stop(os.getpid(), started - 1, None, self.sel)
            send.assert_not_called()

    def check_saved_fold(self, fallback=False):
        cmd = ['bash','docker/semgraph-b2r-contract.sh','--4090','final']
        with sp.Popen(cmd, cwd=self.repo, env=dict(self.env, SIMULATED='pass', OLD='1'),
                      stdout=sp.DEVNULL) as old:
            for _ in range(100):
                if (self.repo / 'ready').exists():
                    break
                time.sleep(.03)
            self.assertTrue((self.repo / 'ready').is_file())
            with sp.Popen(self.command, cwd=self.repo, env=dict(self.env, SIMULATED='timing'),
                          stdout=sp.PIPE, stderr=sp.STDOUT, text=True) as helper:
                log = helper.stdout.readline() + helper.stdout.readline()
                self.assertIn('WAIT_FOLD',log)
                if fallback:
                    self.assertIn('verified PID and start time', log)
                self.assertIsNone(old.poll())
                self.assertIn('another switch helper',self.run_switch('pass').stderr)
                (self.repo / 'go').touch()
                log += helper.communicate(timeout=12)[0]
                self.assertEqual(helper.returncode, 0, log)
                self.assertTrue((self.repo / 'saved').exists())
                self.assertIn('SWITCH_1_FULL',log)
                self.assertNotEqual(old.wait(timeout=3), 0)


if __name__ == '__main__':
    unittest.main()
