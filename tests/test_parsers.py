"""Tests for invoiceflow.parsers."""

import os
import tempfile
import unittest

from invoiceflow.parsers import (
    parse_csv_file,
    parse_inbox,
    parse_number,
    parse_txt,
)

TXT = """VENDOR: PT Sinar Jaya Abadi
INVOICE: INV-2026-0042
DATE: 2026-11-20
CURRENCY: IDR
ITEM: Kertas A4 80gsm | 10 | 52000
ITEM: Tinta printer hitam | 2 | 185000
TOTAL: 890000
"""


class TestParseNumber(unittest.TestCase):
    def test_plain_integer(self):
        self.assertEqual(parse_number("890000"), 890000.0)

    def test_decimal_point(self):
        self.assertEqual(parse_number("120.00"), 120.0)

    def test_decimal_comma(self):
        self.assertEqual(parse_number("120,50"), 120.5)

    def test_thousand_separators(self):
        self.assertEqual(parse_number("1.250.000"), 1250000.0)
        self.assertEqual(parse_number("1,250,000"), 1250000.0)

    def test_mixed_separators(self):
        self.assertEqual(parse_number("1.250.000,50"), 1250000.5)


class TestParseTxt(unittest.TestCase):
    def test_fields_and_items(self):
        inv = parse_txt(TXT, source_file="a.txt")
        self.assertEqual(inv.vendor, "PT Sinar Jaya Abadi")
        self.assertEqual(inv.number, "INV-2026-0042")
        self.assertEqual(inv.date, "2026-11-20")
        self.assertEqual(inv.currency, "IDR")
        self.assertEqual(inv.total, 890000.0)
        self.assertEqual(len(inv.items), 2)
        self.assertEqual(inv.subtotal, 890000.0)
        self.assertEqual(inv.items[0].amount, 520000.0)

    def test_bad_item_line_raises(self):
        with self.assertRaises(ValueError):
            parse_txt("VENDOR: X\nITEM: only one part\n")

    def test_missing_total_is_none(self):
        inv = parse_txt("VENDOR: X\nINVOICE: 1\nDATE: 2026-01-01\n")
        self.assertIsNone(inv.total)


class TestParseCsv(unittest.TestCase):
    def test_groups_rows_into_invoices(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write(
                "vendor,invoice_number,date,currency,item_description,"
                "quantity,unit_price,total\n"
                "Toko A,TA-1,2026-11-19,IDR,Cat,3,210000,730000\n"
                "Toko A,TA-1,2026-11-19,IDR,Kuas,5,20000,730000\n"
                "Toko B,TB-2,2026-11-20,IDR,Paku,10,5000,50000\n"
            )
            path = handle.name
        try:
            invoices = parse_csv_file(path)
            self.assertEqual(len(invoices), 2)
            first = [i for i in invoices if i.number == "TA-1"][0]
            self.assertEqual(len(first.items), 2)
            self.assertEqual(first.subtotal, 730000.0)
            self.assertEqual(first.total, 730000.0)
        finally:
            os.unlink(path)

    def test_bad_header_raises(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("vendor,number\nX,1\n")
            path = handle.name
        try:
            with self.assertRaises(ValueError):
                parse_csv_file(path)
        finally:
            os.unlink(path)


class TestParseInbox(unittest.TestCase):
    def test_skips_bad_file_with_warning(self):
        with tempfile.TemporaryDirectory() as inbox:
            good = os.path.join(inbox, "good.txt")
            bad = os.path.join(inbox, "bad.txt")
            ignored = os.path.join(inbox, "notes.md")
            with open(good, "w", encoding="utf-8") as handle:
                handle.write(TXT)
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write("VENDOR: X\nITEM: broken line\n")
            with open(ignored, "w", encoding="utf-8") as handle:
                handle.write("not an invoice")
            invoices, warnings = parse_inbox(inbox)
            self.assertEqual(len(invoices), 1)
            self.assertEqual(len(warnings), 1)
            self.assertIn("bad.txt", warnings[0])


if __name__ == "__main__":
    unittest.main()
