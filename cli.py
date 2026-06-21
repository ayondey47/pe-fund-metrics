#!/usr/bin/env python3
"""Compute PE/VC fund metrics (DPI, RVPI, TVPI, MOIC, IRR) from a cashflow CSV.

CSV schema: date,amount   (contributions negative, distributions positive)

Examples:
    python cli.py flows.csv --nav 1200000
    python cli.py flows.csv --nav 1200000 --nav-date 2026-06-30 --json
"""
import argparse
import csv
import json
import sys

from pefund import CashFlow, fund_report


def main(argv=None):
    p = argparse.ArgumentParser(description="Private-equity fund metrics.")
    p.add_argument("csv", help="cashflow CSV: date,amount")
    p.add_argument("--nav", type=float, default=0.0, help="residual value (NAV)")
    p.add_argument("--nav-date", default=None, help="valuation date YYYY-MM-DD")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    try:
        with open(args.csv, newline="", encoding="utf-8") as fh:
            flows = [CashFlow.create(r["date"], float(r["amount"]))
                     for r in csv.DictReader(fh)]
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        rep = fund_report(flows, args.nav, args.nav_date)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"paid-in capital : {rep['paid_in']:,.2f}")
        print(f"distributed     : {rep['distributed']:,.2f}")
        print(f"NAV             : {rep['nav']:,.2f}")
        print(f"DPI             : {rep['dpi']:.3f}x")
        print(f"RVPI            : {rep['rvpi']:.3f}x")
        print(f"TVPI            : {rep['tvpi']:.3f}x")
        print(f"MOIC            : {rep['moic']:.3f}x")
        print(f"IRR             : {rep['irr'] * 100:.2f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
