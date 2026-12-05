"""Tests for invoiceflow.report."""

import csv
import json
import os
import tempfile
import unittest

from invoiceflow.models import Invoice, LineItem
from invoiceflow.report import spend_by_vendor, write_reports


def _invoice(vendor, number, total, flagged=False):
    inv = Invoice(
        vendor=vendor,
        number=number,
        date="2026-11-20",
        currency="IDR",
        items=[LineItem("Barang", 1, total)],
        total=total,
    )
    if flagged:
        inv.issues.append("total mismatch")
    return inv


class TestReports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.invoices = [
            _invoice("PT Sinar Jaya", "INV-1", 520000.0),
            _invoice("Kopi Nusantara", "KN-1", 865000.0),
            _invoice("PT Sinar Jaya", "INV-2", 100000.0, flagged=True),
        ]

    def tearDown(self):
        self.tmp.cleanup()

    def test_csv_has_one_row_per_invoice(self):
        paths = write_reports(self.invoices, self.tmp.name)
        with open(paths["csv"], encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 3)
        flagged = [r for r in rows if r["status"] == "FLAGGED"]
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0]["invoice_number"], "INV-2")

    def test_json_round_trip(self):
        paths = write_reports(self.invoices, self.tmp.name)
        with open(paths["json"], encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(len(data), 3)
        self.assertEqual(data[0]["vendor"], "Kopi Nusantara")  # sorted
        self.assertEqual(data[0]["items"][0]["amount"], 865000.0)

    def test_summary_counts_and_flagged_section(self):
        paths = write_reports(self.invoices, self.tmp.name)
        with open(paths["summary"], encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("Invoices processed: **3**", text)
        self.assertIn("Flagged: **1**", text)
        self.assertIn("PT Sinar Jaya", text)
        self.assertIn("INV-2", text)
        self.assertIn("total mismatch", text)

    def test_spend_by_vendor_sorted_descending(self):
        totals = spend_by_vendor(self.invoices)
        self.assertEqual(
            list(totals), ["Kopi Nusantara", "PT Sinar Jaya"]
        )
        self.assertEqual(totals["PT Sinar Jaya"], 620000.0)


if __name__ == "__main__":
    unittest.main()
