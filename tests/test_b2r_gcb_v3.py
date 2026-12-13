"""CPU-only checks for the isolated V3 benchmark helper."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mandohgt import training, config, b2r_folds
from semgraph import build


def helper():
    script = Path(__file__).resolve().parents[1] / 'docker/B2R-graphcodebert-v3.py'
    spec = importlib.util.spec_from_file_location('b2r_gcb_v3', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class V3Test(unittest.TestCase):
    def test_v3_only(self):
        m = helper()
        original = training.run_id(m.configuration(1))
        with patch.dict(training.PROTOCOL_CONSTANTS, m.FEATURE):
            job, = m.jobs()
            self.assertEqual(job['categories'], list(config.CATEGORIES))
            self.assertEqual(job['graph_root'], build.variant_root('B2R', 'category', 'V3', m.OLD))
            self.assertEqual(job['work'], m.WORK)
            self.assertNotEqual(m.OLD, m.WORK)
            self.assertEqual((job['variant'], job['pooling'], job['seed']), ('V3', 'authors', 1))
            self.assertFalse(job['capacity_only'])
            self.assertEqual((job['epochs'], job['repeat'], job['batch_files']), (50, 5, 128))
            self.assertEqual(len(job['categories']) * job['repeat'], m.TOTAL)
            self.assertEqual(m.TOTAL, 35)
            cfg = m.configuration(1)
            self.assertEqual(cfg['node_feature'], 'graphcodebert')
            self.assertEqual(cfg['split_seed'], b2r_folds.SPLIT_SEED)
            self.assertEqual(cfg['variant'], 'V3')
            self.assertNotEqual(training.run_id(cfg), original)

    def test_no_display_or_target_text(self):
        m = helper()
        d = dict(node_type='REVERT', label='ignored', source_file='ignored',
                 function_fullname='ignored', node_info_vulnerabilities='ignored')
        self.assertEqual(m.node_input(d), ('structure', 'REVERT'))
        d.update(node_type='FUNCTION_NAME', function_fullname='f()')
        self.assertEqual(m.node_input(d), ('function_fullname', 'f()'))
        d.update(node_type='EXPRESSION', node_expression=' foo ', node_irs='abc')
        self.assertEqual(m.node_input(d), ('node_expression', 'foo'))

    def test_mismatched_baseline_is_optional(self):
        m = helper()
        with tempfile.TemporaryDirectory() as temp:
            m.REF = Path(temp) / 'ref'
            self.assertFalse(m.compare_v0([]))
            base = Path(temp) / 'b2r-contract-4090-gcb-v0'
            base.mkdir()
            (base / 'fold_metrics.csv').write_text('different')
            self.assertFalse(m.compare_v0([]))

    def test_single_seed_summary_and_five_folds(self):
        m = helper()
        with tempfile.TemporaryDirectory() as temp, patch.dict(training.PROTOCOL_CONSTANTS, m.FEATURE):
            m.REF = m.OUT = m.BANK = Path(temp)
            cfg = m.configuration(1)
            doc = dict(repeats=[dict(test=['x', 'y']) for _ in range(5)], global_sha256='global')
            records = [dict(fold=i, repeat=i, training_seed=1, test_files=2, train_time=1, test_time=1,
                            split_protocol=b2r_folds.PROTOCOL, split_sha256=b2r_folds.digest(doc),
                            global_sha256='global', stack={}, **{'0': {'support': 1},
                            '1': {'support': 1, 'f1-score': 0.5}, 'macro avg': {'f1-score': 0.5}})
                       for i in range(5)]

            def read(p):
                if p.name == 'selection.json':
                    return {'stack': {}}
                if p.name == 'run.json':
                    return dict(config=cfg, id='v3', graphs=dict.fromkeys(config.CATEGORIES, 'graph'))
                if p.parent.name == 'graphs':
                    return dict(variants={'V3': {'content_sha256': 'graph'}}, test_support=[[1, 1]]*5)
                if p.parent == m.BANK:
                    return {}
                return records

            m.read = read
            with patch.object(m.folds, 'category_split', return_value=doc):
                raw = m.summarize()
                self.assertEqual(len(raw), 35)
                self.assertEqual({(x['seed'], x['variant']) for x in raw}, {(1, 'V3')})
                summary = list(m.csv.DictReader((m.OUT / 'summary.csv').read_text().splitlines()))
                self.assertEqual(summary[-1]['buggy_f1_seed_sd'], '')
                records.pop()
                with self.assertRaisesRegex(RuntimeError, 'Missing or duplicate'):
                    m.summarize()


if __name__ == '__main__':
    unittest.main()
