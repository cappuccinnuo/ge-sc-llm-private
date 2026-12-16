#!/usr/bin/env bash
set -euo pipefail
base=/root/autodl-tmp
export B2R_HOME="$base/b2r4090"
export MANDO_DATA_DIR="$B2R_HOME/semgraph-4090/data"
export SEMGRAPH_EXPERIMENT=stage1 REPEATS=1 PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
unset MANDOHGT_WORK WORKERS BATCH
cd "$B2R_HOME/semgraph-stage1"
sha=b2154a0020ed93ff5af240bdfc3561c792eda7cc
[[ $(git rev-parse HEAD) == "$sha" ]] || { echo "Unexpected checkout"; exit 1; }
work=data/mandohgt-b2r-stage1-contract-4090
out=runs/b2r-stage1-contract-4090
driver=docker/semgraph-b2r-contract.sh
exec 7>"$B2R_HOME/contract-stage1-launch.lock"
flock -n 7 || { echo "Launcher already running"; exit 1; }
echo "Waiting for Stage 1 line/audit lock..."
exec 8>>"$B2R_HOME/stage1-line.lock"
flock 8
source docker/b2r-autodl.sh
mkdir -p "$work/solc"
build_cpu - "$work" <<'PY'
import os,sys,shutil
from pathlib import Path
from mandohgt import dataset_b as b,config
from hcg.sources import repos
repos.verify(b.LABEL_ROOT,b.REPOSITORIES+('LLMAV',))
dst=Path(sys.argv[1])/'solc'
src=Path(os.environ['MANDO_DATA_DIR'])/'mandohgt-b2r-contract-4090/solc'
for v in config.compilers('B2R'):
    p=dst/('solc-'+v)
    if not p.exists(): shutil.copy2(src/p.name,p)
PY
df -h "$base"
if [[ -s "$out/accepted_commit" && $(cat "$out/accepted_commit") == "$sha" && -s "$out/selection.json" ]]; then
    echo "Reusing existing acceptance. The driver validates selection and graph evidence."
else
    bash "$driver" --4090 accept
fi
bash "$driver" --4090 final | sed -u 's/^70\/70 verified\./Driver finished. Checking 140 fits./'
tmp=$(mktemp -d "$base/contract-export.XXXXXXXX")
gpu python -m semgraph.b2r_contract bundle --work "$work" --out "$out" --dest "$tmp" --commit "$sha"
python3 - "$tmp" "$out" <<'PY'
import sys,csv,itertools,statistics,zipfile
from pathlib import Path
tmp=Path(sys.argv[1])
out=tmp/sys.argv[2]
cats='access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls'.split()
vs=['V0','V2s','V3s','Ps']
rows=list(csv.DictReader((out/'fold_metrics.csv').open()))
scores={(r['category'],r['variant'],int(r['fold'])):float(r['buggy_f1']) for r in rows}
if len(rows)!=140 or set(scores)!=set(itertools.product(cats,vs,range(5))) or any(r['seed']!='1' for r in rows):
    raise SystemExit('Incomplete or duplicate fits')
with (out/'paired_buggy_f1.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['category','fold',*vs,'V2s-V0','V3s-V2s','V3s-Ps'])
    for c in cats:
        lines=[]
        for i in range(5):
            a,b,d,p=[scores[c,v,i] for v in vs]
            lines.append([a,b,d,p,b-a,d-b,d-p])
            w.writerow([c,i,*lines[-1]])
        w.writerow([c,'mean',*map(statistics.mean,zip(*lines))])
z=tmp.with_suffix(tmp.suffix+'.zip')
with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED) as f:
    for p in tmp.rglob('*'):
        if p.is_file(): f.write(p,p.relative_to(tmp))
with zipfile.ZipFile(z) as f:
    if f.testzip(): raise SystemExit('ZIP verification failed')
print('CONTRACT_STAGE1_DONE 140/140',z)
PY
