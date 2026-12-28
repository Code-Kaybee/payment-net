import json
import unittest
from pathlib import Path

from stellar_payment_net import analyze, statement


class StatementTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("example.json").read_text())
        self.rows = self.data["_embedded"]["records"]
        self.rows[0]["id"] = "1"

    def test_counterparty_and_overlap(self):
        self.rows.append(self.rows[0].copy())
        report = statement(self.data, "A")
        self.assertEqual(
            report["entries"],
            [{"id": "1", "asset": "XLM", "delta": -10000001, "counterparty": "B"}],
        )

    def test_self_transfer(self):
        self.rows[0]["to"] = "A"
        self.assertEqual(statement(self.data, "A")["net"], {"XLM": 0})

    def test_failed(self):
        self.rows[0]["transaction_successful"] = False
        self.assertEqual(statement(self.data, "A")["entries"], [])

    def test_muxed(self):
        self.rows[0]["to_muxed"] = "M1"
        self.assertEqual(statement(self.data, "B", True)["net"], {})
        self.assertEqual(statement(self.data, "M1", True)["net"], {"XLM": 10000001})

    def test_issuers(self):
        for issuer in ("C", "D"):
            self.rows.append(
                dict(
                    self.rows[0],
                    id=issuer,
                    asset_type="credit_alphanum4",
                    asset_code="USD",
                    asset_issuer=issuer,
                )
            )
        self.assertEqual(
            statement(self.data, "B")["net"],
            {k: v["B"] for k, v in analyze(self.data)["flows"].items()},
        )
