"""InvoiceFlow — automated invoice intake for small businesses.

Reads invoice files from an inbox folder (plain-text invoices, CSV
exports, and PDFs when ``pypdf`` is installed), parses them, validates
line-item totals, flags duplicates and missing data, and writes a
consolidated report (CSV + JSON + Markdown summary).

Standard library only. PDF support is optional (``pip install pypdf``).
"""

__version__ = "1.0.0"
__all__ = ["__version__"]
