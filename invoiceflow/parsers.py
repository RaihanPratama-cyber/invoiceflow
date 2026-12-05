"""Parsers for invoice files.

Supported inputs
----------------
* ``.txt`` — plain-text invoice, one field per line::

      VENDOR: PT Sinar Jaya Abadi
      INVOICE: INV-2026-0042
      DATE: 2026-11-20
      CURRENCY: IDR
      ITEM: Kertas A4 80gsm | 10 | 52000
      ITEM: Tinta printer hitam | 2 | 185000
      TOTAL: 890000

  ``ITEM`` lines are ``description | quantity | unit_price``.
  Numbers may use ``.`` or ``,`` as the decimal separator and may contain
  thousand separators (``1.250.000`` or ``1,250,000`` — the parser takes the
  *last* separator as the decimal point when it is followed by exactly
  1–2 digits, otherwise it treats all separators as thousand separators).

* ``.csv`` — one row per line item, header::

      vendor,invoice_number,date,currency,item_description,quantity,unit_price,total

  Rows sharing ``(vendor, invoice_number)`` belong to one invoice; ``total``
  is the invoice total (repeated on every row of that invoice).

* ``.pdf`` — text is extracted with ``pypdf`` when installed and then
  parsed as a ``.txt`` invoice. Without ``pypdf`` the file is skipped with
  a clear warning (never a crash).
"""

from __future__ import annotations

import csv
import os
from datetime import datetime

from .models import Invoice, LineItem

SUPPORTED_EXTENSIONS = (".txt", ".csv", ".pdf")


def parse_number(raw: str) -> float:
    """Parse a human-written number with thousand/decimal separators."""
    text = raw.strip().replace(" ", "").replace("_", "")
    if not text:
        raise ValueError("empty number")
    # Last separator followed by 1-2 digits is the decimal point.
    for sep in (".", ","):
        if sep in text:
            head, _, tail = text.rpartition(sep)
            if tail.isdigit() and len(tail) in (1, 2) and head:
                text = head.replace(".", "").replace(",", "") + "." + tail
                break
    else:
        text = text.replace(".", "").replace(",", "")
    return float(text)


def _valid_date(raw: str) -> str:
    """Return the date unchanged if it is ISO, else record it as-is."""
    text = raw.strip()
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return text  # kept verbatim; validate.py flags it
    return text


def parse_txt(text: str, source_file: str = "") -> Invoice:
    """Parse one plain-text invoice document."""
    fields: dict[str, str] = {}
    items: list[LineItem] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().upper()
        value = value.strip()
        if key == "ITEM":
            parts = [p.strip() for p in value.split("|")]
            if len(parts) != 3:
                raise ValueError(f"bad ITEM line: {raw_line!r}")
            description, quantity, unit_price = parts
            items.append(
                LineItem(
                    description=description,
                    quantity=parse_number(quantity),
                    unit_price=parse_number(unit_price),
                )
            )
        elif key in ("VENDOR", "INVOICE", "DATE", "CURRENCY", "TOTAL"):
            fields[key] = value
    total = None
    if "TOTAL" in fields:
        total = parse_number(fields["TOTAL"])
    return Invoice(
        vendor=fields.get("VENDOR", ""),
        number=fields.get("INVOICE", ""),
        date=_valid_date(fields.get("DATE", "")),
        currency=fields.get("CURRENCY", ""),
        items=items,
        total=total,
        source_file=source_file,
    )


def parse_csv_file(path: str) -> list[Invoice]:
    """Parse a CSV invoice export; returns one Invoice per invoice number."""
    invoices: dict[tuple[str, str], Invoice] = {}
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {
            "vendor",
            "invoice_number",
            "date",
            "currency",
            "item_description",
            "quantity",
            "unit_price",
            "total",
        }
        if reader.fieldnames is None or not required.issubset(
            {name.strip() for name in reader.fieldnames}
        ):
            raise ValueError(
                "CSV header must contain: " + ", ".join(sorted(required))
            )
        for row in reader:
            key = (
                (row.get("vendor") or "").strip(),
                (row.get("invoice_number") or "").strip(),
            )
            invoice = invoices.get(key)
            if invoice is None:
                total_raw = (row.get("total") or "").strip()
                invoice = Invoice(
                    vendor=key[0],
                    number=key[1],
                    date=_valid_date(row.get("date") or ""),
                    currency=(row.get("currency") or "").strip(),
                    total=parse_number(total_raw) if total_raw else None,
                    source_file=os.path.basename(path),
                )
                invoices[key] = invoice
            invoice.items.append(
                LineItem(
                    description=(row.get("item_description") or "").strip(),
                    quantity=parse_number(row.get("quantity") or "0"),
                    unit_price=parse_number(row.get("unit_price") or "0"),
                )
            )
    return list(invoices.values())


def parse_pdf_file(path: str) -> Invoice:
    """Extract text from a PDF with pypdf and parse it as a .txt invoice."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError(
            "PDF support needs pypdf (pip install pypdf); "
            f"skipping {os.path.basename(path)}"
        ) from exc
    reader = PdfReader(path)
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    return parse_txt(text, source_file=os.path.basename(path))


def parse_file(path: str) -> list[Invoice]:
    """Parse one invoice file; returns a list (CSV may hold several)."""
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    if ext == ".txt":
        with open(path, encoding="utf-8") as handle:
            return [parse_txt(handle.read(), source_file=name)]
    if ext == ".csv":
        return parse_csv_file(path)
    if ext == ".pdf":
        return [parse_pdf_file(path)]
    raise ValueError(f"unsupported invoice file: {name}")


def parse_inbox(inbox: str) -> tuple[list[Invoice], list[str]]:
    """Parse every supported file in a folder (non-recursive).

    Returns ``(invoices, warnings)``. A file that fails to parse is
    skipped with a warning instead of aborting the whole run.
    """
    invoices: list[Invoice] = []
    warnings: list[str] = []
    for name in sorted(os.listdir(inbox)):
        path = os.path.join(inbox, name)
        if not os.path.isfile(path):
            continue
        if os.path.splitext(name)[1].lower() not in SUPPORTED_EXTENSIONS:
            continue
        try:
            invoices.extend(parse_file(path))
        except (OSError, ValueError, RuntimeError) as exc:
            warnings.append(f"{name}: {exc}")
    return invoices, warnings
