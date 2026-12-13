"""Small protocol checks for the external V0 helper. No model downloads or GPU."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

from mandohgt import training, b2r_folds


def helper():
    script = Path(__file__).resolve().parents[1] / 'docker/B2R-graphcodebert.py'
    spec = importlib.util.spec_from_file_location('b2r_gcb', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GraphCodeBertV0Tests(unittest.TestCase):
    def test_node_text_allowlist(self):
        mod = helper()
        ignored = dict(source_file='private.sol', label='not an input', node_info_vulnerabilities='ignored')
        for kind in ['FUNCTION_NAME', 'CONTRACT_FUNCTION', 'FALLBACK_FUNCTION']:
            item = dict(node_type=kind, function_fullname='add(uint256)', **ignored)
            self.assertEqual(mod.node_input(item), ('function_fullname', 'add(uint256)'))
        item = dict(node_type='EXPRESSION', function_fullname='foo()', **ignored)
        self.assertEqual(mod.node_input(item), ('structure', 'EXPRESSION'))
        item['node_irs'] = 'i = i + 1'
        self.assertEqual(mod.node_input(item), ('node_irs', 'i = i + 1'))
        item['node_expression'] = ' i++ '
        self.assertEqual(mod.node_input(item), ('node_expression', 'i++'))

    def test_only_v0_fixed_folds_and_three_separate_identities(self):
        mod = helper()
        baseline = training.run_id(mod.configuration(1))
        with patch.dict(training.PROTOCOL_CONSTANTS, mod.FEATURE):
            jobs = list(mod.jobs())
            self.assertEqual([j['seed'] for j in jobs], [1, 2, 3])
            self.assertEqual(sum(len(j['categories'])*j['repeat'] for j in jobs), 105)
            for j in jobs:
                self.assertIsNone(j['variant'])
                self.assertFalse(j['capacity_only'])
                self.assertEqual((j['epochs'], j['repeat'], j['batch_files']), (50, 5, 128))
                self.assertEqual(j['pooling'], 'authors')
                cfg = mod.configuration(j['seed'])
                self.assertEqual(cfg['node_feature'], 'graphcodebert')
                self.assertEqual(cfg['split_seed'], b2r_folds.SPLIT_SEED)
            identities = {training.run_id(mod.configuration(j['seed'])) for j in jobs}
            self.assertEqual(len(identities), 3)
            self.assertNotIn(baseline, identities)


if __name__ == '__main__':
    unittest.main()
