"""Exchange this pilot's blinded fields via GitHub, then run the pinned cache-only pilot."""
import base64
import csv
import fcntl
import getpass
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

REPO = 'cappuccinnuo/ge-sc-llm-private'
BRANCH = 'review/n3-g4-cb272af09bfe7720'
PILOT = 'cb272af09bfe7720d4b245caf11f025456574129d621de6b555736b4d885056c'
REV = '943aba6f11c653595ee9c1575d73973957d599f5'
LAUNCH_SHA = '8bc9364dcc3f7ee2de75ac4997411ff7ffdd4f0ee22b5e0c638e969fdbfb599b'
API = 'https://api.github.com/repos/' + REPO + '/contents/'
HOME = Path(os.environ.get('B2R_HOME', '/root/autodl-tmp/b2r4090')).resolve()
T = HOME / 'semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090/semgraph/stage2/teacher/V2s'
WORK = HOME / 'semgraph-stage2-n3-v1/g4-cb272af09bfe7720'
CATS = ('arithmetic', 'denial_of_service', 'front_running')
COLS = 'item source length anchor operand field value evidence function'.split()
INPUT = 'n3-g4/blind.json'
REVIEW = 'n3-g4/verdicts.json'
VALID = {'supported','contradicted','indeterminate'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def packed(x):
    return (json.dumps(x, ensure_ascii=False, indent=1) + '\n').encode()


def read_file(path, ref=BRANCH, token=''):
    headers = {'Accept': 'application/vnd.github.raw+json', 'Cache-Control': 'no-cache'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urlopen(Request(API + path + '?' + urlencode({'ref': ref}), headers=headers), timeout=35) as r:
            return r.read()
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def local():
    raw = (T / 'n3-pilot.json').read_bytes()
    require(sha(raw) == PILOT, 'Unexpected pilot identity')
    pilot = json.loads(raw)
    snapshot, blind = {}, {}
    for c in CATS:
        folder = T / c
        data = (folder / 'audit-sample.csv').read_bytes()
        reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline=''))
        require(reader.fieldnames == COLS + ['verdict', 'note'], 'Unexpected CSV schema')
        rows = list(reader)
        items = {r['item']: {k:r[k] for k in COLS} for r in rows}
        require(len(rows) == len(items) == 34 and all(r['source'] == '' for r in rows), c)
        # Local check only. The mapping and all free-form review fields stay off the wire.
        mapping = json.loads((folder / 'audit-key.json').read_bytes())
        fingerprint = sha(json.dumps([mapping, items], sort_keys=True, default=str).encode())
        require(fingerprint == pilot['sheets'][c], 'Sheet mismatch: ' + c)
        snapshot[c] = (data, rows)
        blind[c] = list(items.values())
    return packed({'pilot_sha256': PILOT, 'samples': blind}), snapshot


def submit(payload, token):
    current = read_file(INPUT, token=token)
    if current is None:
        body = packed({'message': 'Submit 102 blinded N3 pilot fields for review', 'branch': BRANCH,
                       'content': base64.b64encode(payload).decode()})
        req = Request(API + INPUT, data=body, method='PUT', headers={
            'Authorization': 'Bearer ' + token, 'Content-Type':'application/json'})
        with urlopen(req, timeout=60) as resp:
            rev = json.load(resp)['commit']['sha']
        current = read_file(INPUT, rev, token)
    require(current == payload, 'Remote input differs. No overwrite.')
    print('G4_UPLOAD_OK 102/102', sha(payload), flush=True)


def apply_review(answer, expected):
    payload, old = local()
    require(expected == sha(payload) == answer['input_sha256'], 'Mismatched review')
    require(answer['reviewer_type'] == 'AI-assisted', 'Missing review provenance')
    tables = answer['verdicts']
    require(set(tables) == set(CATS), 'Category mismatch')
    pending = {}
    for c, (data, rows) in old.items():
        require(set(tables[c]) == {r['item'] for r in rows}, 'Incomplete review ' + c)
        for row in rows:
            verdict, note = tables[c][row['item']]
            require(verdict in VALID and isinstance(note, str) and note.strip()
                    and not note.lstrip().startswith(('=', '+', '-', '@')), 'Invalid review row')
            for col, val in [('verdict',verdict), ('note',note)]:
                require(row[col] in ('', val), 'Local verdict or note already edited. No overwrite.')
                row[col] = val
        buf = io.StringIO(newline='')
        writer = csv.DictWriter(buf, fieldnames=COLS + ['verdict','note'])
        writer.writeheader()
        writer.writerows(rows)
        pending[c] = buf.getvalue().encode()
    backup = WORK / 'backup'
    backup.mkdir(exist_ok=True)
    for c, (data, _) in old.items():
        out = backup / (c + '-' + sha(data) + '.csv')
        if not out.exists():
            out.write_bytes(data)
        require(out.read_bytes() == data, 'Backup mismatch')
    for c, new in pending.items():
        p = T / c / 'audit-sample.csv'
        require(p.read_bytes() == old[c][0], 'Concurrent edit')
        with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
            f.write(new)
        os.replace(f.name, p)
    (WORK / 'applied-review.json').write_bytes(packed(answer))
    print('G4_APPLIED 102/102 AI-assisted. The original G4 gate will score the sheets.', flush=True)


def launcher():
    dst = WORK / 'stage2_n3.sh'
    for path in [dst, *HOME.parent.glob('n3*.sh'), *HOME.parent.glob('stage2_n3*.sh')]:
        if path.is_file() and path.stat().st_size < 200000:
            data = path.read_bytes()
            if sha(data) == LAUNCH_SHA:
                break
    else:
        data = read_file('docker/stage2_n3.sh', REV)
    require(data and sha(data) == LAUNCH_SHA, 'Launcher checksum mismatch')
    dst.write_bytes(data)
    return dst


def wait_review(expected):
    with (WORK / 'run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print('G4_WAITING_FOR_REVIEW', flush=True)
        end = time.monotonic() + 7200
        while time.monotonic() < end:
            try:
                result = read_file(REVIEW)
                if result:
                    script = launcher()
                    break
            except (TimeoutError, URLError) as exc:
                print('Retrying GitHub read:', type(exc).__name__, flush=True)
            time.sleep(75)
        else:
            raise SystemExit('Review wait timed out. Rerun the same command to resume.')
        apply_review(json.loads(result), expected)
        os.environ.update(B2R_HOME=str(HOME), DEVICE='auto', WORKERS='auto', N3_REVISION=REV,
                          AUTO_OFF='0', N3_RETUNE='0')
        for key in ('STAGE2_N3_OVERRIDE','POLICY','CUDA_ARCH'):
            os.environ.pop(key, None)
        raise SystemExit(subprocess.call(['bash', str(script), 'pilot-train']))


def main():
    os.umask(0o077)
    WORK.mkdir(exist_ok=True, parents=True)
    if len(sys.argv) == 3 and sys.argv[1] == 'wait':
        wait_review(sys.argv[2])
        return
    payload, _ = local()
    token = os.environ.pop('GH_TOKEN','') or os.environ.pop('GITHUB_TOKEN','') or getpass.getpass('GitHub Token: ')
    submit(payload, token.strip())
    del token
    env = {k:v for k,v in os.environ.items() if k not in ('GH_TOKEN','GITHUB_TOKEN')}
    log = WORK / 'pilot.log'
    with log.open('ab') as stream:
        p = subprocess.Popen([sys.executable, '-u', str(Path(__file__).resolve()), 'wait', sha(payload)],
                             stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                             start_new_session=True, env=env)
    print('G4_WAITER_PID', p.pid, 'LOG', log)


if __name__ == '__main__':
    main()
