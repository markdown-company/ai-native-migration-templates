#!/usr/bin/env python3
"""Convert XLS/XLSX files to Markdown tables.

Handles .xls (xlrd) and .xlsx (openpyxl). Each sheet becomes a Markdown
table section. Supports --summary mode for a structured summary with row/column counts.

Usage:
    uv run convert_xls_to_md.py input.xls -o output.md
    uv run convert_xls_to_md.py input.xlsx                           # prints to stdout
    uv run convert_xls_to_md.py input.xls --sheet "Sheet1"
    uv run convert_xls_to_md.py input.xls --summary                  # structured summary
    uv run convert_xls_to_md.py input.xls --summary --name "Client Leads"
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import openpyxl
import tabulate
import xlrd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert XLS/XLSX sheets to Markdown.")
    parser.add_argument("input", type=Path, help="Input .xls or .xlsx file")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output .md file (default: stdout)")
    parser.add_argument("--sheet", type=str, default=None, help="Specific sheet name to convert (default: all)")
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Output structured summary instead of raw table",
    )
    parser.add_argument("--name", type=str, default=None, help="Name for the data set (used in --summary header)")
    parser.add_argument(
        "--csv",
        action="store_true",
        help="Read from CSV instead of Excel (ignores --sheet)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Max rows to output per sheet (0 = all)",
    )
    return parser.parse_args()


def read_xls(path: Path) -> dict[str, list[list[str]]]:
    book = xlrd.open_workbook(str(path))
    sheets: dict[str, list[list[str]]] = {}
    for name in book.sheet_names():
        sheet = book.sheet_by_name(name)
        rows: list[list[str]] = []
        for row_idx in range(sheet.nrows):
            row = []
            for col_idx in range(sheet.ncols):
                cell = sheet.cell(row_idx, col_idx)
                val = cell.value
                if cell.ctype == xlrd.XL_CELL_DATE:
                    val = xlrd.xldate_as_datetime(val, book.datemode).isoformat()
                elif val is None or val == "":
                    val = ""
                else:
                    val = str(val).strip()
                row.append(val)
            rows.append(row)
        sheets[name] = rows
    return sheets


def read_xlsx(path: Path) -> dict[str, list[list[str]]]:
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheets: dict[str, list[list[str]]] = {}
    for name in book.sheetnames:
        ws = book[name]
        rows: list[list[str]] = []
        for row in ws.iter_rows():
            row_vals = [str(c.value).strip() if c.value is not None else "" for c in row]
            rows.append(row_vals)
        sheets[name] = rows
    book.close()
    return sheets


def read_csv_file(path: Path) -> dict[str, list[list[str]]]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        rows = [[c.strip() for c in row] for row in reader]
    return {"CSV": rows}


def strip_trailing_empty_columns(rows: list[list[str]]) -> list[list[str]]:
    if not rows:
        return rows
    max_cols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < max_cols:
            r.append("")
    if max_cols == 0:
        return rows
    last_col = max_cols - 1
    while last_col >= 0 and all(r[last_col] == "" for r in rows):
        last_col -= 1
    return [[c for i, c in enumerate(r) if i <= last_col] for r in rows]


def strip_trailing_empty_rows(rows: list[list[str]]) -> list[list[str]]:
    while rows and all(c == "" for c in rows[-1]):
        rows.pop()
    return rows


def to_markdown_table(rows: list[list[str]], limit: int = 0) -> str:
    rows = strip_trailing_empty_rows(strip_trailing_empty_columns(rows))
    if not rows:
        return "*empty sheet*"
    header = rows[0]
    data = rows[1:]
    if limit > 0 and len(data) > limit:
        data = data[:limit]
    return tabulate.tabulate(data, headers=header, tablefmt="github")


def to_summary(rows: list[list[str]], name: str | None, limit: int = 0) -> str:
    rows = strip_trailing_empty_rows(strip_trailing_empty_columns(rows))
    if not rows:
        return f"## {name or 'Data'}\n\n*empty*"
    header = rows[0]
    data = rows[1:]
    if limit > 0 and len(data) > limit:
        data = data[:limit]

    lines: list[str] = []
    lines.append(f"## {name or 'Data'}")
    lines.append("")
    lines.append(f"- **Rows:** {len(data)}")
    lines.append(f"- **Columns:** {', '.join(header)}")
    lines.append("")
    lines.append("### Table")
    lines.append("")
    lines.append(tabulate.tabulate(data, headers=header, tablefmt="github"))
    lines.append("")

    if len(header) == 2:
        lines.append("### Key-Value Pairs")
        lines.append("")
        for row in data:
            k, v = row[0], row[1] if len(row) > 1 else ""
            lines.append(f"- **{k}:** {v}")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    args = parse_args()

    if not args.input.is_file():
        print(f"ERROR: input file not found: {args.input}", file=sys.stderr)
        return 2

    ext = args.input.suffix.lower()

    if args.csv or ext == ".csv":
        sheets = read_csv_file(args.input)
    elif ext == ".xls":
        sheets = read_xls(args.input)
    elif ext == ".xlsx":
        sheets = read_xlsx(args.input)
    else:
        print(f"ERROR: unsupported format: {ext} (use .xls, .xlsx, or .csv)", file=sys.stderr)
        return 2

    output_lines: list[str] = []
    sheet_names = [args.sheet] if args.sheet else list(sheets.keys())

    for name in sheet_names:
        if name not in sheets:
            print(f"ERROR: sheet '{name}' not found. Available: {list(sheets.keys())}", file=sys.stderr)
            return 2
        rows = sheets[name]
        if args.summary:
            header = f"{args.input.stem} - {name}" if not args.name else args.name
            output_lines.append(to_summary(rows, header, args.limit))
        else:
            if len(sheet_names) > 1:
                output_lines.append(f"## Sheet: {name}")
                output_lines.append("")
            output_lines.append(to_markdown_table(rows, args.limit))
            output_lines.append("")

    result = "\n".join(output_lines)

    if args.output:
        args.output.write_text(result, encoding="utf-8")
        print(f"Written: {args.output}")
    else:
        sys.stdout.write(result)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
