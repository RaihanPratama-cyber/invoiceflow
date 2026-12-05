# InvoiceFlow

Automated invoice intake for small businesses: drop invoice files in a
folder, get a validated, consolidated report out.

Small businesses still process supplier invoices by hand: open each file,
type the vendor, date and amount into a spreadsheet, add up the line
items, and hope nobody types the same invoice twice. InvoiceFlow
automates that whole intake step, end to end.

## What it does

1. **Reads an inbox folder** of invoice files:
   - `.txt`: plain-text invoices (one field per line)
   - `.csv`: invoice exports (one row per line item)
   - `.pdf`: text is extracted when `pypdf` is installed (optional)
2. **Parses** vendor, invoice number, date, currency, line items and total.
   Numbers may use `.` or `,` as the decimal separator and may contain
   thousand separators.
3. **Validates** every invoice:
   - line-item sum vs. stated total (1-cent tolerance)
   - duplicate invoice numbers per vendor
   - missing vendor / number / date / currency / total / items
   - invalid dates, non-positive quantities, negative prices
4. **Writes a report** to an output folder:
   - `invoices.csv`: one row per invoice, with status and issues
   - `report.json`: full structured dump
   - `summary.md`: spend by vendor and by currency, flagged invoices

A file that fails to parse is skipped with a warning instead of aborting
the run. Standard library only: no dependencies to install.

## Quick start

```bash
python -m invoiceflow sample --out invoices
python -m invoiceflow run --inbox invoices --out out
```

Then open `out/summary.md`. The sample set has 6 invoices: 3 clean, 1
with a wrong total, and 1 invoice submitted twice (a duplicate).

## Invoice file formats

### Plain text (`.txt`)

```text
VENDOR: PT Sinar Jaya Abadi
INVOICE: INV-2026-0042
DATE: 2026-11-20
CURRENCY: IDR
ITEM: Kertas A4 80gsm | 10 | 52000
ITEM: Tinta printer hitam | 2 | 185000
TOTAL: 890000
```

`ITEM` lines are `description | quantity | unit_price`.

### CSV export (`.csv`)

Header: `vendor,invoice_number,date,currency,item_description,quantity,unit_price,total`

One row per line item; rows sharing `(vendor, invoice_number)` belong to
one invoice, and `total` is the invoice total (repeated on each row).

### PDF (`.pdf`, optional)

```bash
pip install pypdf
```

Text is extracted and parsed like a `.txt` invoice. Without `pypdf` the
file is skipped with a warning.

## Usage

```bash
# Process an inbox
python -m invoiceflow run --inbox path/to/invoices --out path/to/report

# Generate sample invoices
python -m invoiceflow sample --out path/to/invoices

# Version
python -m invoiceflow --version
```

## Tests

```bash
python -m unittest discover -s tests
```

28 tests, no external dependencies.

## The problem it solves

Accounts-payable intake is one of the most common manual processes in a
small business: every supplier invoice arrives as a separate file, and
someone has to open it, retype the numbers, check the arithmetic, and
watch out for double payments. That work is slow, boring, and exactly
where typos become real money lost. InvoiceFlow takes the folder of
invoices and returns a checked, consolidated report: the human only
looks at the flagged rows.

## Future plans

- Email inbox intake (watch an IMAP folder for new invoices)
- OCR for scanned image invoices
- Export to accounting formats (Xero / QuickBooks CSV)
- Webhook notification when a flagged invoice appears
- Multi-currency totals with an exchange-rate lookup

## License

MIT: see [LICENSE](LICENSE).

---

Built for the [Vlightsoft Codathon 2026: Automation Challenge](https://www.vlightsoft.com/codathon/?event=automation-codathon-2026).
Author: Raihan Pratama (Politeknik Caltex Riau, Indonesia).
