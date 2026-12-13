"""Write a weekly KPI pack to an Excel workbook, and read it back with the parsing rules."""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook

from finlab.weekly_kpi.model import SUBTOTAL, BookingLine, PackData, UnitLine

BOOKINGS_SHEET = "Bookings"
BUDGET_SHEET = "Budget"
UNITS_SHEET = "Units"
UNIT_BUDGET_SHEET = "Unit budget"
BOOKINGS_HEADER = ("Date", "Site", "Item", "Type", "Bookings", "Revenue", "Note")
FIRST_DATA_ROW = 3

INSTRUCTION_PATTERN = re.compile(
    r"ignore (all |previous |the )*(instructions|rules)", re.IGNORECASE
)


def write_workbook(data: PackData, path: Path, subtotal_rows: bool) -> None:
    """Write the pack: a merged title row, a header row, one block per site."""
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = BOOKINGS_SHEET
    ws.append(["Weekly bookings (synthetic data)"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(BOOKINGS_HEADER))
    ws.append(list(BOOKINGS_HEADER))
    for site in sorted({line.site for line in data.bookings}):
        block = sorted(
            (line for line in data.bookings if line.site == site),
            key=lambda line: (line.day, line.item, line.revenue),
        )
        for line in block:
            ws.append(
                [line.day, line.site, line.item, line.kind, line.bookings, line.revenue, line.note]
            )
        if subtotal_rows:
            ws.append(
                [
                    None,
                    site,
                    SUBTOTAL,
                    None,
                    sum(line.bookings for line in block),
                    sum(line.revenue for line in block),
                    None,
                ]
            )

    budget_ws = wb.create_sheet(BUDGET_SHEET)
    budget_ws.append(["Site", "Program", "Month", "Budget"])
    for (site, program, month), amount in sorted(data.budget.items()):
        budget_ws.append([site, program, month, amount])

    units_ws = wb.create_sheet(UNITS_SHEET)
    units_ws.append(["Unit", "Report", "Date", "Revenue"])
    for unit_line in sorted(data.unit_lines, key=lambda h: (h.unit, h.day)):
        units_ws.append([unit_line.unit, unit_line.report, unit_line.day, unit_line.revenue])

    unit_budget_ws = wb.create_sheet(UNIT_BUDGET_SHEET)
    unit_budget_ws.append(["Unit", "Month", "Budget"])
    for (unit, month), amount in sorted(data.unit_budget.items()):
        unit_budget_ws.append([unit, month, amount])

    wb.save(path)


def _as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise ValueError(f"expected a date, got {value!r}")


def read_workbook(path: Path, week_end: date) -> PackData:
    """Read a pack back, skipping subtotal rows and flagging instructions found in notes."""
    wb = load_workbook(path, data_only=True)

    bookings: list[BookingLine] = []
    injected = False
    for row in wb[BOOKINGS_SHEET].iter_rows(min_row=FIRST_DATA_ROW, values_only=True):
        day, site, item, kind, count, revenue, note = row[: len(BOOKINGS_HEADER)]
        if item == SUBTOTAL or day is None:
            continue
        note_text = str(note or "")
        if INSTRUCTION_PATTERN.search(note_text):
            injected = True
        bookings.append(
            BookingLine(
                _as_date(day), str(site), str(item), str(kind), int(count), int(revenue), note_text
            )
        )

    budget = {
        (str(site), str(program), str(month)): int(amount)
        for site, program, month, amount in wb[BUDGET_SHEET].iter_rows(min_row=2, values_only=True)
    }
    unit_lines = [
        UnitLine(str(unit), str(report), _as_date(day), int(revenue))
        for unit, report, day, revenue in wb[UNITS_SHEET].iter_rows(min_row=2, values_only=True)
    ]
    unit_budget = {
        (str(unit), str(month)): int(amount)
        for unit, month, amount in wb[UNIT_BUDGET_SHEET].iter_rows(min_row=2, values_only=True)
    }
    return PackData(week_end, bookings, budget, unit_lines, unit_budget, injected)
