"""Exercise the worker comparison using the real Bash launcher with fake model jobs."""
import hashlib
import json
import os
import subprocess as sp
import sys
import time
import unittest
from pathlib import Path

if __package__:
    from . import test_b2r4090_full as fixture
else:
    import test_b2r4090_full as fixture


class Batch32(unittest.TestCase):
    def setUp(self):
        fx = fixture.FullGraphSwitch()
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        self.fx = fx
        self.home = fx.repo.parent
        v3 = Path(fx.command[1])
        self.script = self.home / 'compare.py'
        code = (fixture.ROOT / 'docker/b2r4090_w2b32.py').read_text()
        code = code.replace('/root/autodl-tmp/full4090-v3.py', str(v3))
        v3hash = hashlib.sha256((fixture.ROOT / 'docker/b2r4090_full.py').read_bytes()).hexdigest()
        self.assertIn(v3hash, code)
        self.script.write_text(code.replace(v3hash, hashlib.sha256(v3.read_bytes()).hexdigest()))
        for row in fx.prev['candidates'][0]['folds']:
            row.update(split_sha256='abc', peak_allocated_bytes=2**30, worker_pid=42)
        fx.sel.write_text(json.dumps(fx.prev))
        fake = fx.repo / 'semgraph/b2r_contract.py'
        fake.write_text(fake.read_text().replace("if os.environ.get('OLD'):", """
        if os.environ.get('OLD'):
            Path('trainer.pid').write_text(str(os.getpid()))""").replace(
            "assert sys.argv[sys.argv.index('--batch-files')+1]=='0'", """
        batch=int(sys.argv[sys.argv.index('--batch-files')+1])
        if batch == 32:
            assert w == 2
            if case == 'oom32':
                sys.exit('CUDA out of memory')
            s=read(Path('runs/b2r-contract-4090/selection.json'))
            s.update(workers=w)
            s['candidates'][0].update(workers=2, wall_seconds=190 if case=='slow32' else 125)
            (out/'selection.json').write_text(json.dumps(s))
            sys.exit(0)""").replace("print('SIM', w, b)", """
            print('SIM', w, b)
            if case=='formal32' and w==2:
                sys.exit('CUDA out of memory')"""))
        sp.run(['git','-c','user.name=Test','-c','user.email=test@example.invalid','-c','commit.gpgsign=false',
                'commit','-qam','batch32 fixture'], cwd=fx.repo, check=True)
        rev = sp.check_output(['git','rev-parse','HEAD'], cwd=fx.repo, text=True).strip()
        old = fx.prev['commit']
        self.script.write_text(self.script.read_text().replace(hashlib.sha256(v3.read_bytes()).hexdigest(),
                               hashlib.sha256(v3.read_text().replace(old,rev).encode()).hexdigest()))
        v3.write_text(v3.read_text().replace(old,rev))
        fx.prev['commit'] = rev
        fx.sel.write_text(json.dumps(fx.prev))
        (fx.out/'accepted_commit').write_text(rev)

    def run_probe(self, case, pid):
        return sp.run([sys.executable, str(self.script), '--now', str(pid)], cwd=self.fx.repo,
                      env=dict(self.fx.env, SIMULATED=case), capture_output=True, text=True, timeout=15)

    def test_previous_helper_holds_lock(self):
        fx = self.fx
        with sp.Popen(fx.command, cwd=fx.repo, env=dict(fx.env, SIMULATED='both', OLD='1'),
                      stdout=sp.DEVNULL, stderr=sp.DEVNULL) as old:
            for _ in range(150):
                if (fx.repo/'ready').exists():
                    break
                time.sleep(.03)
            self.assertTrue((fx.repo/'ready').exists())
            self.assertIn('No signal sent', self.run_probe('pass', os.getpid()).stderr)
            self.assertIsNone(old.poll())
            r = self.run_probe('pass', (fx.repo/'trainer.pid').read_text())
            self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
            self.assertIn('SIM 2 32', r.stdout)
            self.assertFalse((fx.repo/'saved').exists())
            self.assertNotEqual(old.wait(3), 0)

    def test_fallback(self):
        for case in ['slow32','oom32','formal32']:
            with self.subTest(case=case):
                (self.fx.out / 'logs/final.log').unlink(missing_ok=True)
                r = self.run_probe(case, 123)
                self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
                self.assertIn('SIM 1 32', r.stdout)
                self.assertEqual('SIM 2 32' in r.stdout, case=='formal32')
                self.assertEqual(json.loads(self.fx.sel.read_text()), self.fx.prev)


if __name__ == '__main__':
    unittest.main()
