"""Report writers: consolidated CSV, JSON dump and Markdown summary."""

from __future__ import annotations

import csv
import json
import os
from collections import defaultdict

from .models import Invoice

CSV_FIELDS = [
    "vendor",
    "invoice_number",
    "date",
    "currency",
    "items",
    "subtotal",
    "total",
    "status",
    "issues",
    "source_file",
]


def write_csv(invoices: list[Invoice], path: str) -> None:
    """One row per invoice, sorted by vendor then number."""
    rows = sorted(invoices, key=lambda inv: (inv.vendor.lower(), inv.number))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for inv in rows:
            writer.writerow(
                {
                    "vendor": inv.vendor,
                    "invoice_number": inv.number,
                    "date": inv.date,
                    "currency": inv.currency,
                    "items": len(inv.items),
                    "subtotal": f"{inv.subtotal:.2f}",
                    "total": "" if inv.total is None else f"{inv.total:.2f}",
                    "status": inv.status,
                    "issues": "; ".join(inv.issues),
                    "source_file": inv.source_file,
                }
            )


def write_json(invoices: list[Invoice], path: str) -> None:
    """Full structured dump of every invoice and its line items."""
    rows = sorted(invoices, key=lambda inv: (inv.vendor.lower(), inv.number))
    with open(path, "w", encoding="utf-8") as handle:
        json.dump([inv.to_dict() for inv in rows], handle, indent=2)


def spend_by_vendor(invoices: list[Invoice]) -> dict[str, float]:
    """Total of stated invoice totals per vendor (invoices with a total)."""
    totals: dict[str, float] = defaultdict(float)
    for inv in invoices:
        if inv.total is not None:
            totals[inv.vendor or "(unknown vendor)"] += inv.total
    return dict(sorted(totals.items(), key=lambda kv: -kv[1]))


def write_summary(invoices: list[Invoice], path: str) -> None:
    """Human-readable Markdown summary."""
    flagged = [inv for inv in invoices if inv.issues]
    by_vendor = spend_by_vendor(invoices)
    by_currency: dict[str, float] = defaultdict(float)
    for inv in invoices:
        if inv.total is not None:
            by_currency[inv.currency or "?"] += inv.total

    lines = [
        "# Invoice intake summary",
        "",
        f"- Invoices processed: **{len(invoices)}**",
        f"- Clean: **{len(invoices) - len(flagged)}**",
        f"- Flagged: **{len(flagged)}**",
        "",
        "## Spend by vendor",
        "",
    ]
    if by_vendor:
        lines.append("| Vendor | Total (stated) |")
        lines.append("| --- | ---: |")
        for vendor, total in by_vendor.items():
            lines.append(f"| {vendor} | {total:,.2f} |")
    else:
        lines.append("No invoice totals found.")
    lines += ["", "## Spend by currency", ""]
    if by_currency:
        lines.append("| Currency | Total |")
        lines.append("| --- | ---: |")
        for currency, total in sorted(by_currency.items()):
            lines.append(f"| {currency} | {total:,.2f} |")
    else:
        lines.append("No invoice totals found.")
    lines += ["", "## Flagged invoices", ""]
    if flagged:
        for inv in sorted(flagged, key=lambda i: (i.vendor.lower(), i.number)):
            lines.append(f"- **{inv.vendor or '?'}** {inv.number or '?'} "
                         f"({inv.source_file}):")
            for issue in inv.issues:
                lines.append(f"  - {issue}")
    else:
        lines.append("None — every invoice passed validation.")
    lines.append("")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def write_reports(invoices: list[Invoice], out_dir: str) -> dict[str, str]:
    """Write all three reports; returns the paths that were written."""
    os.makedirs(out_dir, exist_ok=True)
    paths = {
        "csv": os.path.join(out_dir, "invoices.csv"),
        "json": os.path.join(out_dir, "report.json"),
        "summary": os.path.join(out_dir, "summary.md"),
    }
    write_csv(invoices, paths["csv"])
    write_json(invoices, paths["json"])
    write_summary(invoices, paths["summary"])
    return paths
