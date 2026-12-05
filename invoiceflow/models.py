"""Data models for InvoiceFlow."""

from dataclasses import dataclass, field


@dataclass
class LineItem:
    """One line on an invoice."""

    description: str
    quantity: float
    unit_price: float

    @property
    def amount(self) -> float:
        return round(self.quantity * self.unit_price, 2)


@dataclass
class Invoice:
    """A parsed invoice, plus the issues found while validating it."""

    vendor: str
    number: str
    date: str  # ISO date, YYYY-MM-DD
    currency: str
    items: list[LineItem] = field(default_factory=list)
    total: float | None = None
    source_file: str = ""
    issues: list[str] = field(default_factory=list)

    @property
    def subtotal(self) -> float:
        """Sum of line-item amounts."""
        return round(sum(item.amount for item in self.items), 2)

    @property
    def status(self) -> str:
        return "FLAGGED" if self.issues else "OK"

    def to_dict(self) -> dict:
        return {
            "vendor": self.vendor,
            "number": self.number,
            "date": self.date,
            "currency": self.currency,
            "subtotal": self.subtotal,
            "total": self.total,
            "status": self.status,
            "issues": list(self.issues),
            "source_file": self.source_file,
            "items": [
                {
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "amount": item.amount,
                }
                for item in self.items
            ],
        }
