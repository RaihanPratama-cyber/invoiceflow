"""Tests for invoiceflow.validate."""

import unittest

from invoiceflow.models import Invoice, LineItem
from invoiceflow.validate import flag_duplicates, validate_all, validate_invoice


def _invoice(**overrides):
    base = {
        "vendor": "PT Sinar Jaya",
        "number": "INV-1",
        "date": "2026-11-20",
        "currency": "IDR",
        "items": [LineItem("Kertas", 10, 52000.0)],
        "total": 520000.0,
    }
    base.update(overrides)
    return Invoice(**base)


class TestValidateInvoice(unittest.TestCase):
    def test_clean_invoice_has_no_issues(self):
        self.assertEqual(validate_invoice(_invoice()), [])

    def test_total_mismatch(self):
        issues = validate_invoice(_invoice(total=500000.0))
        self.assertTrue(any("total mismatch" in i for i in issues))

    def test_missing_fields(self):
        issues = validate_invoice(
            _invoice(vendor="", number="", date="", currency="", total=None)
        )
        self.assertIn("missing vendor", issues)
        self.assertIn("missing invoice number", issues)
        self.assertIn("missing date", issues)
        self.assertIn("missing currency", issues)
        self.assertIn("missing total", issues)

    def test_invalid_date(self):
        issues = validate_invoice(_invoice(date="20/11/2026"))
        self.assertTrue(any("invalid date" in i for i in issues))

    def test_no_items(self):
        issues = validate_invoice(_invoice(items=[], total=0.0))
        self.assertIn("no line items", issues)

    def test_bad_quantities_and_prices(self):
        inv = _invoice(
            items=[
                LineItem("A", 0, 100.0),
                LineItem("B", 2, -50.0),
            ],
            total=0.0,
        )
        issues = validate_invoice(inv)
        self.assertTrue(any("non-positive quantity" in i for i in issues))
        self.assertTrue(any("negative unit price" in i for i in issues))

    def test_tiny_rounding_difference_is_ok(self):
        # 3 x 33.33 = 99.99 vs stated 100.00 -> within tolerance.
        inv = _invoice(items=[LineItem("A", 3, 33.33)], total=100.0)
        self.assertEqual(validate_invoice(inv), [])


class TestDuplicates(unittest.TestCase):
    def test_same_vendor_and_number_flagged(self):
        first = _invoice()
        second = _invoice()
        third = _invoice(number="INV-2")
        flag_duplicates([first, second, third])
        self.assertTrue(any("duplicate" in i for i in first.issues))
        self.assertTrue(any("duplicate" in i for i in second.issues))
        self.assertFalse(any("duplicate" in i for i in third.issues))

    def test_same_number_different_vendor_not_duplicate(self):
        first = _invoice()
        second = _invoice(vendor="Toko Lain")
        flag_duplicates([first, second])
        self.assertFalse(any("duplicate" in i for i in first.issues))
        self.assertFalse(any("duplicate" in i for i in second.issues))

    def test_validate_all_combines_checks(self):
        first = _invoice(total=1.0)  # mismatch + duplicate
        second = _invoice(total=1.0)
        validate_all([first, second])
        self.assertTrue(any("total mismatch" in i for i in first.issues))
        self.assertTrue(any("duplicate" in i for i in first.issues))
        self.assertEqual(first.status, "FLAGGED")


if __name__ == "__main__":
    unittest.main()
