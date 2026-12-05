"""Command-line interface for InvoiceFlow."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .parsers import parse_inbox
from .report import write_reports
from .sample import generate_samples
from .validate import validate_all


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="invoiceflow",
        description=(
            "Automated invoice intake: parse an inbox of invoice files, "
            "validate totals, flag duplicates, and write a report."
        ),
    )
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser(
        "run", help="process an inbox folder and write reports")
    run.add_argument("--inbox", required=True,
                     help="folder with invoice files (.txt, .csv, .pdf)")
    run.add_argument("--out", required=True,
                     help="folder to write invoices.csv, report.json, summary.md")

    sample = sub.add_parser(
        "sample", help="generate sample invoices to try the tool")
    sample.add_argument("--out", required=True,
                        help="folder to write the sample invoice files into")
    return parser


def cmd_run(args: argparse.Namespace) -> int:
    if not os.path.isdir(args.inbox):
        print(f"error: inbox folder not found: {args.inbox}", file=sys.stderr)
        return 2
    invoices, warnings = parse_inbox(args.inbox)
    validate_all(invoices)
    paths = write_reports(invoices, args.out)
    flagged = sum(1 for inv in invoices if inv.issues)
    for warning in warnings:
        print(f"warning: skipped file — {warning}")
    print(f"processed {len(invoices)} invoice(s) from {args.inbox}")
    print(f"clean: {len(invoices) - flagged}, flagged: {flagged}")
    print(f"wrote {paths['csv']}")
    print(f"wrote {paths['json']}")
    print(f"wrote {paths['summary']}")
    return 0


def cmd_sample(args: argparse.Namespace) -> int:
    written = generate_samples(args.out)
    print(f"wrote {len(written)} sample invoice file(s) to {args.out}")
    for path in written:
        print(f"  {path}")
    print("Try it: python -m invoiceflow run "
          f"--inbox {args.out} --out out")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "sample":
        return cmd_sample(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
