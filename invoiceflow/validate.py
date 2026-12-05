"""Validation: totals, duplicates, missing or invalid fields."""

from __future__ import annotations

from datetime import datetime

from .models import Invoice

TOLERANCE = 0.01


def validate_invoice(invoice: Invoice) -> list[str]:
    """Return the list of issues found on one invoice (empty = clean)."""
    issues: list[str] = []
    if not invoice.vendor:
        issues.append("missing vendor")
    if not invoice.number:
        issues.append("missing invoice number")
    if not invoice.date:
        issues.append("missing date")
    else:
        try:
            datetime.strptime(invoice.date, "%Y-%m-%d")
        except ValueError:
            issues.append(f"invalid date: {invoice.date!r} (expected YYYY-MM-DD)")
    if not invoice.currency:
        issues.append("missing currency")
    if not invoice.items:
        issues.append("no line items")
    for item in invoice.items:
        if item.quantity <= 0:
            issues.append(
                f"non-positive quantity for item {item.description!r}: {item.quantity}"
            )
        if item.unit_price < 0:
            issues.append(
                f"negative unit price for item {item.description!r}: {item.unit_price}"
            )
    if invoice.total is None:
        issues.append("missing total")
    elif abs(round(invoice.subtotal - invoice.total, 2)) > TOLERANCE:
        # The difference is rounded first: raw floats can turn an exact
        # 0.01 gap (e.g. 99.99 vs 100.00) into 0.010000000000005.
        issues.append(
            "total mismatch: items sum to "
            f"{invoice.subtotal:,.2f} but stated total is {invoice.total:,.2f}"
        )
    return issues


def flag_duplicates(invoices: list[Invoice]) -> None:
    """Append a duplicate notice to every invoice sharing vendor+number."""
    seen: dict[tuple[str, str], Invoice] = {}
    for invoice in invoices:
        key = (invoice.vendor.strip().lower(), invoice.number.strip())
        if not key[0] and not key[1]:
            continue
        previous = seen.get(key)
        if previous is not None:
            message = (
                f"duplicate invoice number {invoice.number!r} "
                f"for vendor {invoice.vendor!r}"
            )
            if message not in invoice.issues:
                invoice.issues.append(message)
            if message not in previous.issues:
                previous.issues.append(message)
        else:
            seen[key] = invoice


def validate_all(invoices: list[Invoice]) -> None:
    """Run all checks and store the issues on each invoice, in place."""
    for invoice in invoices:
        invoice.issues = validate_invoice(invoice)
    flag_duplicates(invoices)
