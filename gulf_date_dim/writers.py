"""Write date dimension rows as CSV, JSON Lines or SQL."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterable
from typing import TextIO

from .dimension import COLUMNS

SQL_TYPES = {
    "date_key": "INTEGER", "date": "DATE",
    "month_name_en": "VARCHAR(10)", "month_name_ar": "NVARCHAR(10)",
    "day_name_en": "VARCHAR(9)", "day_name_ar": "NVARCHAR(10)",
    "holiday_name": "VARCHAR(40)", "hijri_date": "CHAR(10)",
    "hijri_month_name_en": "VARCHAR(20)", "hijri_month_name_ar": "NVARCHAR(20)",
}
BOOL_COLUMNS = {c for c in COLUMNS if c.startswith("is_")}
DIALECTS = ("postgres", "sqlserver", "mysql", "generic")


def _sql_type(column: str, dialect: str) -> str:
    if column in BOOL_COLUMNS:
        return "BIT" if dialect == "sqlserver" else "BOOLEAN"
    t = SQL_TYPES.get(column, "SMALLINT")
    if t.startswith("NVARCHAR") and dialect != "sqlserver":
        t = t[1:]
    return t


def write_csv(rows: Iterable[dict], out: TextIO) -> int:
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    n = 0
    for row in rows:
        writer.writerow({k: ("" if v is None else v) for k, v in row.items()})
        n += 1
    return n


def write_jsonl(rows: Iterable[dict], out: TextIO) -> int:
    n = 0
    for row in rows:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
        n += 1
    return n


def _literal(value, column: str, dialect: str) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        if dialect == "sqlserver":
            return "1" if value else "0"
        return "TRUE" if value else "FALSE"
    if isinstance(value, int):
        return str(value)
    text = str(value).replace("'", "''")
    if dialect == "sqlserver" and column.endswith("_ar"):
        return f"N'{text}'"
    return f"'{text}'"


def write_sql(rows: Iterable[dict], out: TextIO, table: str = "dim_date",
              dialect: str = "postgres", batch_size: int = 500) -> int:
    if dialect not in DIALECTS:
        raise ValueError(f"dialect must be one of {', '.join(DIALECTS)}")
    cols = ",\n".join(f"    {c} {_sql_type(c, dialect)}" + (" PRIMARY KEY" if c == "date_key" else "")
                      for c in COLUMNS)
    out.write(f"CREATE TABLE {table} (\n{cols}\n);\n\n")
    header = f"INSERT INTO {table} ({', '.join(COLUMNS)}) VALUES\n"
    batch: list[str] = []
    n = 0

    def flush():
        if batch:
            out.write(header + ",\n".join(batch) + ";\n")
            batch.clear()

    for row in rows:
        batch.append("(" + ", ".join(_literal(row[c], c, dialect) for c in COLUMNS) + ")")
        n += 1
        if len(batch) >= batch_size:
            flush()
    flush()
    return n
