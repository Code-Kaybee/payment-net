import json
import unittest
from pathlib import Path

from report import analyze


class ReportTest(unittest.TestCase):
    def test_example(self):
        data = json.loads(Path("example.json").read_text())
        self.assertEqual(
            analyze(data),
            {"flows": {"XLM": {"A": -10000001, "B": 10000001}}, "skipped": 1},
        )

    def test_missing_fields(self):
        with self.assertRaises(KeyError):
            analyze({})
