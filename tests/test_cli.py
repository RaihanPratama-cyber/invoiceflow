"""End-to-end tests: sample data -> CLI run -> reports on disk."""

import csv
import json
import os
import tempfile
import unittest

from invoiceflow.cli import main
from invoiceflow.sample import generate_samples


class TestCliEndToEnd(unittest.TestCase):
    def test_sample_then_run(self):
        with tempfile.TemporaryDirectory() as root:
            inbox = os.path.join(root, "inbox")
            out = os.path.join(root, "out")
            self.assertEqual(main(["sample", "--out", inbox]), 0)
            self.assertEqual(main(["run", "--inbox", inbox, "--out", out]), 0)
            # 4 txt invoices + 2 csv invoices = 6 invoices.
            with open(os.path.join(out, "invoices.csv"), encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 6)
            flagged = [r for r in rows if r["status"] == "FLAGGED"]
            # 1 total mismatch + 2 duplicates of INV-2026-0042.
            self.assertEqual(len(flagged), 3)
            flagged_numbers = {r["invoice_number"] for r in flagged}
            self.assertEqual(
                flagged_numbers, {"INV-2026-0044", "INV-2026-0042"}
            )
            with open(os.path.join(out, "report.json"), encoding="utf-8") as handle:
                data = json.load(handle)
            self.assertEqual(len(data), 6)
            summary = os.path.join(out, "summary.md")
            self.assertTrue(os.path.exists(summary))
            with open(summary, encoding="utf-8") as handle:
                self.assertIn("Flagged: **3**", handle.read())

    def test_missing_inbox_returns_error(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(
                main(["run", "--inbox", os.path.join(root, "nope"),
                      "--out", os.path.join(root, "out")]),
                2,
            )

    def test_empty_inbox_produces_empty_reports(self):
        with tempfile.TemporaryDirectory() as root:
            inbox = os.path.join(root, "inbox")
            out = os.path.join(root, "out")
            os.makedirs(inbox)
            self.assertEqual(main(["run", "--inbox", inbox, "--out", out]), 0)
            with open(os.path.join(out, "invoices.csv"), encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
