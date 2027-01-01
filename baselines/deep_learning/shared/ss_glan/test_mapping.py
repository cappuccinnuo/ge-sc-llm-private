"""Check SS-GLAN coordinates without loading the neural models."""
import unittest

from baselines.common.inputs import Benchmark
from baselines.common.sources import SourceView
from baselines.deep_learning.shared.ss_glan.mapping import clean, targets
from baselines.deep_learning.shared.ss_glan.upstream.data import datapreprocess as release


class MappingTests(unittest.TestCase):
    def test_release_equivalence(self):
        text = ("  // header\n  x(); // trailing\n\n  /* block\n     */ y();\n"
                "z();/* first\nrest */w();\n  \nend();")
        stripped, expected = release.remove_comments_and_empty_lines(text)
        positions = (2, 5, 7, 9)
        doc = {"vulnerabilities": [{"lines": positions}]}
        original = release.adjust_vulnerability_tags(stripped, expected, doc)
        for newline in ("\n", "\r\n"):
            lines, rows = clean(text.replace("\n", newline).encode())
            self.assertEqual((lines, rows), (expected, [2, 5, 6, 7, 9]))
            bits = targets(positions, rows)
            self.assertEqual([i for i, bit in enumerate(bits, 1) if bit], original)
            self.assertEqual([rows[i - 1] for i in original], list(positions))

    def test_quoted_delimiters_and_repeated_lines(self):
        code = r"""  string s = "https://example.org/\"/*";"""
        single = r"""'\''; '*/'; '//';"""
        source = f"{code}// comment\n/* é */{single}\n\nrepeat();\nrepeat();\n"
        lines, rows = clean(source.encode())
        self.assertEqual(lines, [code, single, "repeat();", "repeat();"])
        self.assertEqual(rows, [1, 2, 4, 5])
        self.assertEqual(targets([3, 5], rows), [0, 0, 0, 1])
        with self.assertRaises(ValueError):
            clean(b"x\ry")

    def test_slash_star_inside_single_line_comment(self):
        # A real header pattern in the benchmark. A regex that strips block
        # comments first can erase entire declarations between two banners.
        source = b"//*** header\nlibrary A {\n/* doc */\n}\n"
        self.assertEqual(clean(source), (["library A {", "}"], [2, 4]))

    def _check_grid(self, dataset, expected):
        bench, view = Benchmark(dataset), SourceView(dataset)
        files = physical = native = annotations = retained = 0
        for category, task in bench.tasks:
            if task != "line":
                continue
            for name in bench.split(category, task)["files"]:
                source = bench.data.sources[category][name]
                material = view.resolve(category, source)
                if dataset == "B2R" and not material.path.exists():
                    self.skipTest("B2R sources have not been fetched")
                data = material.read()
                lines, rows = clean(data)
                nlines = data.count(b"\n") + int(not data.endswith(b"\n"))
                self.assertEqual(len(lines), len(rows))
                self.assertEqual(rows, sorted(set(rows)))
                self.assertTrue(1 <= rows[0] <= rows[-1] <= nlines)
                truth = bench.data.labels[category, name].lines
                bits = targets(truth, rows)
                self.assertTrue(any(bits))
                self.assertEqual({r for r, bit in zip(rows, bits) if bit},
                                 set(truth).intersection(rows))
                files += 1
                physical += nlines
                native += len(rows)
                annotations += len(truth)
                retained += sum(bits)
        self.assertEqual((files, physical, native, annotations, retained), expected)

    def test_a_grid(self):
        self._check_grid("A", (423, 140265, 99290, 52136, 46661))

    def test_b2r_grid(self):
        self._check_grid("B2R", (1891, 601032, 408926, 68481, 61987))
