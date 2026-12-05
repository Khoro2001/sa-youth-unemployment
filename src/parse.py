"""Parse Stats SA's QLFS trends workbook into a single long table.

Each sheet is a 'block' table: a title row, a row of quarter labels ('Jul-Sep 2026'),
a units row, then rows of indicators. Rows with no values are section headings
(e.g. 'Western Cape', '15-24 years'); indented rows are breakdowns of the row above
(e.g. '  Women' under 'Both sexes').
"""
from __future__ import annotations

import re

import pandas as pd

MONTHS_TO_Q = {"Jan-Mar": 1, "Apr-Jun": 2, "Jul-Sep": 3, "Oct-Dec": 4}
SUBHEADINGS = ("Key rates", "Labour underutilization", "Labour underutilisation")
FOOTNOTES = ("For all values", "Due to rounding", "Table ")


def quarter_from_label(label: str) -> tuple[pd.Timestamp, str] | None:
    m = re.match(r"\s*(Jan-Mar|Apr-Jun|Jul-Sep|Oct-Dec)\s+(\d{4})", str(label))
    if not m:
        return None
    q, y = MONTHS_TO_Q[m.group(1)], int(m.group(2))
    return pd.Timestamp(year=y, month=q * 3, day=1) + pd.offsets.MonthEnd(0), f"{y} Q{q}"


def parse_sheet(df: pd.DataFrame, table: str) -> pd.DataFrame:
    header_row = next(i for i in range(min(6, len(df))) if quarter_from_label(df.iloc[i, 1]))
    quarters = {c: quarter_from_label(df.iloc[header_row, c]) for c in range(1, df.shape[1])}
    quarters = {c: q for c, q in quarters.items() if q}
    rows, section, parent = [], None, None
    for i in range(header_row + 1, len(df)):
        raw = df.iloc[i, 0]
        if not isinstance(raw, str) or not raw.strip():
            continue
        label = raw.strip()
        if label.startswith(FOOTNOTES):
            continue
        values = pd.to_numeric(df.iloc[i, list(quarters)], errors="coerce")
        if values.isna().all():
            if not label.startswith(SUBHEADINGS):
                section, parent = label, None
            continue
        indented = raw.startswith(" ")
        if not indented:
            parent = label
        for c, v in zip(quarters, values):
            if pd.notna(v):
                date, qlabel = quarters[c]
                rows.append({"table": table, "section": section, "parent": parent if indented else None,
                             "indicator": label, "quarter_end": date, "quarter": qlabel, "value": float(v)})
    return pd.DataFrame(rows)


def parse_workbook(path) -> pd.DataFrame:
    xls = pd.ExcelFile(path)
    frames = []
    for sheet in xls.sheet_names:
        if sheet.lower().startswith("table of"):
            continue
        df = xls.parse(sheet, header=None)
        try:
            frames.append(parse_sheet(df, sheet.replace(" ", "")))
        except StopIteration:
            continue
    return pd.concat(frames, ignore_index=True)
