"""Command line: gulf-date-dim --start 2020-01-01 --end 2030-12-31 -o dim_date.csv"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date

from . import __version__
from .calendar import COUNTRIES
from .dimension import build_rows
from .writers import DIALECTS, write_csv, write_jsonl, write_sql


def _load_overrides(path: str) -> dict:
    """CSV with columns date,holiday_name. Empty holiday_name removes a holiday."""
    overrides = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            overrides[date.fromisoformat(row["date"].strip())] = (row.get("holiday_name") or "").strip() or None
    return overrides


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="gulf-date-dim",
        description="Generate a date dimension for Saudi Arabia and the GCC: Hijri (Umm al-Qura), "
                    "weekend history, Saudi holidays, Ramadan flags, Arabic labels.",
    )
    p.add_argument("--start", required=True, type=date.fromisoformat, help="first date, YYYY-MM-DD")
    p.add_argument("--end", required=True, type=date.fromisoformat, help="last date, YYYY-MM-DD")
    p.add_argument("--country", default="SA", choices=COUNTRIES, type=str.upper)
    p.add_argument("--fiscal-start-month", type=int, default=1, help="1-12, default 1 (January)")
    p.add_argument("--holidays", help="CSV of date,holiday_name to add or correct holidays")
    p.add_argument("--format", choices=["csv", "jsonl", "sql"], default="csv")
    p.add_argument("--dialect", choices=DIALECTS, default="postgres", help="for --format sql")
    p.add_argument("--table", default="dim_date", help="table name for --format sql")
    p.add_argument("-o", "--output", help="output file (default: stdout)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = p.parse_args(argv)

    try:
        rows = build_rows(
            args.start, args.end, country=args.country,
            fiscal_year_start_month=args.fiscal_start_month,
            holiday_overrides=_load_overrides(args.holidays) if args.holidays else None,
        )
        out = open(args.output, "w", newline="", encoding="utf-8") if args.output else sys.stdout
        try:
            if args.format == "csv":
                n = write_csv(rows, out)
            elif args.format == "jsonl":
                n = write_jsonl(rows, out)
            else:
                n = write_sql(rows, out, table=args.table, dialect=args.dialect)
        finally:
            if args.output:
                out.close()
    except ValueError as e:
        p.error(str(e))
    if args.output:
        print(f"Wrote {n} days to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
