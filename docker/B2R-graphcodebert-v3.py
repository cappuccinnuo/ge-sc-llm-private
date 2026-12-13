"""Codex. Frozen GraphCodeBERT features for the accepted B2R V3 contract benchmark.
Run from the clean training checkout with the AutoDL GPU Python. No graph rebuild,
checkpoint export, external inference endpoint or automatic results publication.
"""
import argparse
import collections
import csv
import fcntl
import gc
import hashlib
import math
import os
from pathlib import Path
import re
import statistics
import subprocess as sp
import sys
import time
import zipfile

ROOT = Path.cwd().resolve()
SELF = Path(__file__).resolve()
sys.path.insert(0, str(ROOT))
from mandohgt import b2r_folds as folds, config, graphs, training, compat
from semgraph import b2r_contract as contract, b2r_line as line

REV = '288ab422f129e3be2f0e97643e0bb0895ddb28a7'
OLD = ROOT / 'data/mandohgt-b2r-contract-4090'
REF = ROOT / 'runs/b2r-contract-4090'
WORK = ROOT / 'data/mandohgt-b2r-contract-4090-gcb-v3'
OUT = ROOT / 'runs/b2r-contract-4090-gcb-v3'
CACHE = ROOT.parent / 'graphcodebert-base'
MODEL_REV = '2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d'
MODEL = CACHE / MODEL_REV
DIGESTS = {
    'config.json': '9db18719a4fa71bde36793df49c00b03642b57d0bd4cbd513fbd0a548eda3933',
    'merges.txt': '1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5',
    'special_tokens_map.json': 'c611b1f7d416eb001ee4f293d903ea8c88e703463f1d403f1866a0352743fd00',
    'tokenizer_config.json': '994f46754c5bf4014f1aa92d34b1374319c3a6b3f702105cd5b742beaecd18ce',
    'vocab.json': '06b4d46c8e752d410213d9548eb27a54db70fda0319b6271fb8d59dead5e1cab',
    'pytorch_model.bin': 'fc542850abf74be2df516bcdedfc2dcdb9bd02c8098a6d5f4d63da73cbcb9e71',
}
SEEDS = (1,)
BATCH = 128
EPOCHS = 50
TOTAL = 35
DEVICE = 'cuda:0'
WIDTH = 768
FEATURE = dict(node_feature='graphcodebert', encoder='microsoft/graphcodebert-base',
               revision=MODEL_REV, frozen=True, max_tokens=128, pooling_tokens='last_non_special_mean',
               input_policy='expression-signature-ir-type-v1', helper_sha256=line.file_hash(SELF))
BANK = WORK / 'features' / folds.digest(FEATURE)
read, write, sha = line.read, line.write, line.file_hash


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def preflight():
    require(sp.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() == REV
            and (REF / 'accepted_commit').read_text().strip() == REV, 'Expected accepted 288ab42 checkout')
    sp.run(['git', 'diff', '--quiet', 'HEAD', '--', 'mandohgt', 'semgraph', 'docker', 'hcg'], check=True)
    require(config.REPO.resolve() == ROOT and config.DEFAULT_POOLING == 'authors'
            and folds.N_FOLDS == 5 and len(config.CATEGORIES) == 7, 'Wrong checkout or protocol')
    selection = read(REF / 'selection.json')
    compat.install()
    require(selection['commit'] == REV and selection['stack'] == training.software_stack(DEVICE)
            and selection['evidence_sha256'] == contract.evidence_key(REF, REV, selection['stack']),
            'Accepted reference, environment or evidence changed')
    contract.VARIANTS = ('V3',)
    for c in config.CATEGORIES:
        print('CHECK_V3', c, flush=True)
        contract.frozen_graphs(OLD, REF, c)
        meta = read(line.graph_dir(OLD, c, 'V3', 'contract') / 'manifest.json')
        evidence = read(REF / 'graphs' / (c + '.json'))['variants']
        require(meta['variant'] == 'V3' and meta['category'] == c and meta['level'] == 'contract'
                and meta['dataset'] == 'B2R' and meta['labels'] == 'category'
                and meta['base']['content_sha256'] == evidence['V0']['content_sha256']
                and evidence['V3']['labels_sha256'] == evidence['V0']['labels_sha256'],
                'V3 graph has a different baseline or label set for ' + c)
        doc = folds.category_split(c, 'contract')
        require(read(OLD / 'splits/B2R' / folds.PROTOCOL / 'contract' / (c + '.json')) == doc,
                'Original split changed for ' + c)
    require(not WORK.is_symlink() and not OUT.is_symlink(), 'Expected dedicated V3 directories')
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print('PREFLIGHT_OK V3 only, 7 categories, fixed 5 folds, seeds', SEEDS, 'authors batch', BATCH)


def fetch_model():
    MODEL.mkdir(exist_ok=True, parents=True)
    for name, expected in DIGESTS.items():
        final = MODEL / name
        if final.exists():
            require(sha(final) == expected, 'Wrong SHA-256 for ' + str(final))
            continue
        # Reuse exact local Hub snapshots when available.
        from huggingface_hub import constants
        source = Path(constants.HF_HUB_CACHE) / 'models--microsoft--graphcodebert-base' / 'snapshots'
        local = next((p for p in source.glob('*/' + name) if p.is_file() and sha(p) == expected), None)
        if local is not None:
            import shutil
            shutil.copyfile(local, MODEL / (name + '.local'))
            (MODEL / (name + '.local')).replace(final)
            continue
        print('DOWNLOAD', name, flush=True)
        tmp = MODEL / (name + '.part')
        for host, rev in [('hf-mirror.com', MODEL_REV), ('huggingface.co', MODEL_REV),
                          ('hf-mirror.com', 'main'), ('huggingface.co', 'main')]:
            url = f'https://{host}/microsoft/graphcodebert-base/resolve/{rev}/{name}'
            args = ['curl', '-fLsS', '--proto', '=https', '--proto-redir', '=https',
                    '--connect-timeout', '10', '--max-time', '900', '--speed-limit', '1024',
                    '--speed-time', '40', '-o', str(tmp)]
            print('  source', host, rev, flush=True)
            resumable = tmp.is_file() and tmp.stat().st_size > 0
            rc = sp.run(args + (['-C', '-'] if resumable else []) + [url]).returncode
            if resumable and rc in (22, 33):
                rc = sp.run(args + [url]).returncode
            if not tmp.exists():
                continue
            if sha(tmp) == expected:
                tmp.replace(final)
                break
            if not rc:
                tmp.unlink()
        require(final.is_file(), 'Download failed. Rerun to retry or place verified files in ' + str(MODEL))
    require(all(sha(MODEL / name) == digest for name, digest in DIGESTS.items()), 'Model hash mismatch')
    print('MODEL_SHA256_OK', MODEL_REV)


def node_input(d):
    # Never use display labels, source filenames, annotations, split IDs or targets.
    kind = d['node_type']
    for key in ('node_expression', 'function_fullname', 'node_irs'):
        if key == 'function_fullname' and kind.upper() not in (
                'FUNCTION_NAME', 'CONTRACT_FUNCTION', 'FALLBACK_FUNCTION'):
            continue
        val = d.get(key)
        if isinstance(val, str) and val.strip():
            return key, val.strip()
    return 'structure', kind


def vocabulary(g):
    counts = collections.Counter()
    unique = set()
    for _, data in g.nodes(data=True):
        source, text = node_input(data)
        counts[source] += 1
        unique.add(text)
    require(counts['node_expression'] > 0, 'Graph has no expression text. Refusing a type-only run.')
    ordered = sorted(unique, key=lambda x: (len(x), x))
    return ordered, dict(counts)


def encoder():
    import torch
    from transformers import RobertaConfig, RobertaModel, RobertaTokenizerFast
    fetch_model()
    tok = RobertaTokenizerFast(vocab_file=str(MODEL / 'vocab.json'), merges_file=str(MODEL / 'merges.txt'))
    network = RobertaModel(RobertaConfig.from_json_file(str(MODEL / 'config.json')), add_pooling_layer=False)
    weights = torch.load(MODEL / 'pytorch_model.bin', weights_only=True, map_location='cpu')
    network.load_state_dict({k[8:]: v for k, v in weights.items()
                             if k.startswith('roberta.') and k != 'roberta.embeddings.position_ids'}, strict=True)
    require(network.config.hidden_size == WIDTH and len(tok) == network.config.vocab_size, 'Encoder mismatch')
    network.requires_grad_(False).eval().to(DEVICE)
    return tok, network


def encode(texts, path, tok, network):
    import numpy as np
    import torch
    tmp = path.with_suffix('.part.npy')
    matrix = np.lib.format.open_memmap(tmp, mode='w+', dtype='float32', shape=(len(texts), WIDTH))
    with torch.inference_mode():
        for i in range(0, len(texts), 64):
            chunk = texts[i:i + 64]
            batch = tok(chunk, max_length=FEATURE['max_tokens'], padding=True, return_tensors='pt',
                        truncation=True, return_special_tokens_mask=True)
            mask = batch['attention_mask'].bool() & ~batch.pop('special_tokens_mask').bool()
            require(mask.any(dim=1).all().item(), 'Empty text encoding')
            h = network(**batch.to(DEVICE)).last_hidden_state
            keep = mask.to(DEVICE).unsqueeze(-1)
            matrix[i:i + len(chunk)] = ((h * keep).sum(1) / keep.sum(1)).cpu().numpy()
            if i % 12800 == 0:
                print('  encoded', i + len(chunk), '/', len(texts), flush=True)
    require(np.isfinite(matrix).all() and (len(texts) == 1 or not np.array_equal(matrix[0], matrix[-1])),
            'Invalid encoder output')
    matrix.flush()
    del matrix
    tmp.replace(path)


def build_features():
    import transformers, tokenizers
    require((transformers.__version__, tokenizers.__version__) == ('4.46.3', '0.20.3'),
            'Expected the accepted transformers 4.46.3 and tokenizers 0.20.3 environment')
    BANK.mkdir(parents=True, exist_ok=True)
    net = None
    for c in config.CATEGORIES:
        path, meta = BANK / (c + '.npy'), BANK / (c + '.json')
        graph_sha = read(REF / 'graphs' / (c + '.json'))['variants']['V3']['file_sha256']
        if path.is_file() and meta.is_file():
            record = read(meta)
            require(record['graph'] == graph_sha and record['feature'] == FEATURE
                    and record['matrix'] == sha(path), 'Embedding cache changed for ' + c)
            print('CACHE_OK', c)
            continue
        if net is None:
            tok, net = encoder()
        start = time.monotonic()
        root = line.graph_dir(OLD, c, 'V3', 'contract')
        graph = graphs._load(root / 'cfg_cg_compressed_graphs.gpickle')
        texts, counts = vocabulary(graph)
        del graph
        gc.collect()
        print('ENCODE_V3', c, 'sources', counts, 'distinct', len(texts), flush=True)
        encode(texts, path, tok, net)
        write(meta, dict(feature=FEATURE, graph=graph_sha, vocabulary=folds.digest(texts),
                         count=len(texts), sources=counts, matrix=sha(path), seconds=time.monotonic()-start))
    print('FEATURES_OK 7/7')


def configuration(seed):
    return training.run_config('contract', 'category', EPOCHS, seed, 'authors', 'B2R', 'V3', folds.PROTOCOL, BATCH)


def install():
    import numpy as np
    import torch
    training.PROTOCOL_CONSTANTS.update(FEATURE)
    training.REPORTS['contract'] = Path(str(training.REPORTS['contract']).replace('/nodetype/', '/graphcodebert/'))
    original = training._paired_model

    def with_embeddings(cfg, graph_path, device):
        require(cfg['seed'] in SEEDS and cfg == configuration(cfg['seed']), 'Unexpected training config')
        category, = (c for c in config.CATEGORIES if c in Path(graph_path).parts)
        expected = line.graph_dir(OLD, category, 'V3', 'contract') / 'cfg_cg_compressed_graphs.gpickle'
        require(Path(graph_path).samefile(expected), 'Unrecognized graph')
        model, index, files, labels = original(cfg, graph_path, device)
        graph = model.symmetrical_global_graph
        texts, counts = vocabulary(model.nx_graph)
        meta = read(BANK / (category + '.json'))
        require(meta['sources'] == counts and meta['vocabulary'] == folds.digest(texts), 'Node text mismatch')
        table = np.load(BANK / (category + '.npy'), mmap_mode='r', allow_pickle=False)
        require(table.shape == (len(texts), WIDTH) and table.dtype == np.float32, 'Wrong embedding shape')
        lookup = {s: i for i, s in enumerate(texts)}
        # Preserve the original seeded HGT, head and dropout stream. In authors mode
        # the input projections never update, so apply them once before slicing files.
        with torch.random.fork_rng(devices=[]), torch.no_grad():
            project = torch.nn.ModuleList([torch.nn.Linear(WIDTH, model.hidden_size)
                                           for _ in model.ntypes_dict]).to(device)
            for kind in graph.ntypes:
                ids = model.node_ids_dict[kind]
                data = graph.nodes[kind].data
                require(len(ids) == graph.num_nodes(kind), 'DGL node count mismatch')
                refs = []
                for pos, node in enumerate(ids):
                    row = model.nx_graph.nodes[node]
                    require(row['node_type'] == kind and row['node_hetero_id'] == pos, 'DGL order mismatch')
                    refs.append(lookup[node_input(row)[1]])
                projected = torch.empty((len(ids), model.hidden_size), device=device)
                linear = project[model.ntypes_dict[kind]]
                for lo in range(0, len(refs), 8192):
                    projected[lo:lo + 8192] = linear(torch.from_numpy(table[refs[lo:lo + 8192]]).to(device))
                del data['feat']
                data['inp'] = projected
            # FileIndex.hidden applies GELU exactly once, then the original HGT layers.
            model.adapt_ws = torch.nn.ModuleList([torch.nn.Identity() for _ in model.ntypes_dict])
        model.node_feature = 'graphcodebert'
        model.in_size = model.hidden_size
        return model, index, files, labels

    training._paired_model = with_embeddings
    contract.TOTAL = TOTAL


def jobs():
    for seed in SEEDS:
        job, = contract.jobs(OLD, list(config.CATEGORIES), ('V3',), BATCH)
        job.update(work=WORK, pooling='authors', seed=seed, epochs=EPOCHS)
        options = {k: v for k, v in job.items() if k not in ('categories', 'repeat', 'work', 'graph_root')}
        require(training.run_config(**options) == configuration(seed) and job['repeat'] == 5,
                'Expected five V3-only folds per category')
        yield job


def summarize():
    raw, by_seed, results = [], [], {}
    stack = read(REF / 'selection.json')['stack']
    for seed in SEEDS:
        cfg = configuration(seed)
        root = training.run_root(cfg, WORK)
        run = read(root / 'run.json')
        require(run['config'] == cfg, 'Run configuration changed')
        results[str(seed)] = dict(run=run, categories={})
        for c in config.CATEGORIES:
            evidence = read(REF / 'graphs' / (c + '.json'))
            require(run['graphs'][c] == evidence['variants']['V3']['content_sha256'], 'Graph mismatch')
            path = root / str(training.REPORTS['contract']).format(category=c)
            rows = read(path)
            doc = folds.category_split(c, 'contract')
            require(folds.checked_results(rows, doc, seed) == set(range(5)), 'Missing or duplicate fold')
            results[str(seed)]['categories'][c] = rows
            for row in rows:
                k = row['fold']
                require(row['stack'] == stack and not row.get('capacity_only') and
                        [row[x]['support'] for x in ('0', '1')] == evidence['test_support'][k],
                        'Stack, class support or report type mismatch')
                metrics = dict(buggy_f1=100*row['1']['f1-score'], macro_f1=100*row['macro avg']['f1-score'],
                               train_seconds=float(row['train_time']), test_seconds=float(row['test_time']))
                require(all(math.isfinite(x) and x >= 0 for x in metrics.values()) and
                        max(metrics['buggy_f1'], metrics['macro_f1']) <= 100, 'Invalid metrics')
                raw.append(dict(variant='V3', feature='graphcodebert', category=c, seed=seed, fold=k,
                                pooling='authors', batch_files=BATCH, epochs=EPOCHS, test_files=row['test_files'],
                                split_sha256=row['split_sha256'], run_id=run['id'], **metrics))
        for c in [*config.CATEGORIES, 'ALL']:
            group = [r for r in raw if r['seed'] == seed and (c == 'ALL' or r['category'] == c)]
            by_seed.append(dict(category=c, seed=seed, folds=len(group),
                                buggy_f1=statistics.mean(r['buggy_f1'] for r in group),
                                macro_f1=statistics.mean(r['macro_f1'] for r in group),
                                train_seconds=sum(r['train_seconds'] for r in group)))
    require(len(raw) == TOTAL and len({(r['category'], r['fold'], r['seed']) for r in raw}) == TOTAL,
            'Incomplete results')
    summary = []
    for c in [*config.CATEGORIES, 'ALL']:
        group = [r for r in by_seed if r['category'] == c]
        row = dict(category=c, seeds=len(group), fits=sum(r['folds'] for r in group))
        for field in ('buggy_f1', 'macro_f1'):
            values = [r[field] for r in group]
            row[field + '_mean'] = statistics.mean(values)
            row[field + '_seed_sd'] = statistics.stdev(values) if len(values) > 1 else ''
        row['train_seconds_sum'] = sum(r['train_seconds'] for r in group)
        summary.append(row)
    line.csv_rows(OUT / 'fold_metrics.csv', raw)
    line.csv_rows(OUT / 'by_seed.csv', by_seed)
    line.csv_rows(OUT / 'summary.csv', summary)
    write(OUT / 'results.json', dict(commit=REV, results=results,
          features={c: read(BANK / (c + '.json')) for c in config.CATEGORIES}))
    print('V3_SEED1', summary[-1])
    return raw


def compare_v0(raw):
    # Only use the already reported V0 benchmark, after all V3 fits are final.
    src = REF.parent / 'b2r-contract-4090-gcb-v0/fold_metrics.csv'
    if not src.is_file():
        print('V0_COMPARE_SKIPPED no local baseline CSV')
        return False
    content = src.read_text(encoding='utf-8')
    if hashlib.sha256(content.encode()).hexdigest() != 'af68e0e1bcd45c4e084368ae7e76daf7b0bcf7864b8fca28f678d1c0ff5262b0':
        print('V0_COMPARE_SKIPPED local baseline differs from the verified V0 export')
        return False
    base = {(r['category'], int(r['fold'])): r for r in csv.DictReader(content.splitlines()) if r['seed'] == '1'}
    pairs = []
    for r in raw:
        v = base.get((r['category'], r['fold']))
        if not v or r['seed'] != 1 or any(str(r[k]) != v[k] for k in
                ('split_sha256', 'test_files', 'epochs', 'pooling', 'batch_files', 'feature')):
            print('V0_COMPARE_SKIPPED fold or protocol mismatch')
            return False
        pairs.append((v, r))
    rows = []
    for c in [*config.CATEGORIES, 'ALL']:
        group = [(v, r) for v, r in pairs if c == 'ALL' or r['category'] == c]
        row = dict(category=c, seed=1, fits=len(group))
        for field in ('buggy_f1', 'macro_f1'):
            a = statistics.mean(float(v[field]) for v, r in group)
            b = statistics.mean(r[field] for v, r in group)
            row.update({f'v0_{field}': a, f'v3_{field}': b, f'delta_{field}_pp': b-a})
        rows.append(row)
    line.csv_rows(OUT / 'vs_v0_seed1.csv', rows)
    print('PAIRED_V3_MINUS_V0', rows[-1])
    return True


def main():
    import torch
    with (OLD / '.stage.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('An existing B2R job is active. Nothing stopped.')
        start = time.monotonic()
        print('CHECKING accepted V3 graphs and file folds', flush=True)
        preflight()
        spec = dict(commit=REV, feature=FEATURE, seeds=list(SEEDS), epochs=EPOCHS, pooling='authors',
                    variant='V3', batch=BATCH, total=TOTAL, split_seed=folds.SPLIT_SEED)
        if (OUT / 'protocol.json').exists():
            require(read(OUT / 'protocol.json') == spec, 'Existing output has a different protocol')
        write(OUT / 'protocol.json', spec)
        os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
        build_features()
        gc.collect()
        torch.cuda.empty_cache()
        install()
        ready = time.monotonic()
        workers = 2
        print('TRAIN_GCB V3 only, authors, 2x128, seed 1, 35 fits')
        try:
            contract.run_folds(WORK, list(jobs()), workers, DEVICE)
        except Exception as exc:
            if not re.search(r'CUDA out of memory|cudaErrorMemoryAllocation|CUDA_ERROR_OUT_OF_MEMORY|'
                             r'CUBLAS_STATUS_ALLOC_FAILED|CUDA error: out of memory', str(exc), re.I):
                raise
            print('CUDA_OOM: resuming with 1 worker, batch unchanged, retaining completed folds')
            workers = 1
            contract.run_folds(WORK, list(jobs()), workers, DEVICE)
        end = time.monotonic()
        raw = summarize()
        try:
            compared = compare_v0(raw)
        except (OSError, UnicodeError) as exc:
            print('V0_COMPARE_SKIPPED', exc)
            compared = False
        write(OUT / 'last_invocation.json', dict(preparation_seconds=ready-start,
              schedule_seconds=end-ready, final_workers=workers, note='Only this invocation, including resumed runs'))
        tmp = OUT / 'results.tmp'
        with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name in ('protocol.json', 'fold_metrics.csv', 'by_seed.csv', 'summary.csv',
                         'results.json', 'last_invocation.json'):
                archive.write(OUT / name, name)
            if compared:
                archive.write(OUT / 'vs_v0_seed1.csv', 'vs_v0_seed1.csv')
        tmp.replace(OUT / 'results.zip')
        print('GCB_V3_DONE 35/35 verified', OUT / 'results.zip')


if __name__ == '__mp_main__':
    install()
elif __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--run', action='store_true', required=True)
    args.parse_args()
    main()
