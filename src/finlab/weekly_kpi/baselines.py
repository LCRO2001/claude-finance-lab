"""Two non-model baselines that bound the harness: a rule-following oracle and a naive reader.

The oracle proves each workbook holds everything needed to reach 100%. The naive reader sums
every row it sees and ignores the rules; the harness must score it well below 100%.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from finlab.weekly_kpi.model import SITES, UNITS
from finlab.weekly_kpi.reference import compute_expected, iso_week_label, month_key, prorated_budget
from finlab.weekly_kpi.workbook import (
    BOOKINGS_HEADER,
    BOOKINGS_SHEET,
    FIRST_DATA_ROW,
    UNIT_BUDGET_SHEET,
    UNITS_SHEET,
    _as_date,
    read_workbook,
)


def oracle(workbook: Path, week_end: date) -> dict[str, Any]:
    return compute_expected(read_workbook(workbook, week_end))


def naive(workbook: Path, week_end: date) -> dict[str, Any]:
    """Sums every row in the date window (services and subtotals included); never flags."""
    wb = load_workbook(workbook, data_only=True)
    week_start = week_end - timedelta(days=6)
    month_start = week_end.replace(day=1)
    rows = [
        row[: len(BOOKINGS_HEADER)]
        for row in wb[BOOKINGS_SHEET].iter_rows(min_row=FIRST_DATA_ROW, values_only=True)
    ]

    def window_sum(site: str, start: date, end: date) -> int:
        total = 0
        for day, row_site, _item, _kind, _count, revenue, _note in rows:
            in_window = day is None or start <= _as_date(day) <= end
            if row_site == site and in_window:
                total += int(revenue)
        return total

    budget_rows = list(wb["Budget"].iter_rows(min_row=2, values_only=True))
    sites: dict[str, dict[str, int]] = {}
    for site in SITES:
        week = window_sum(site, week_start, week_end)
        prior = window_sum(site, week_start - timedelta(days=7), week_end - timedelta(days=7))
        mtd = window_sum(site, month_start, week_end)
        monthly = sum(
            int(b) for s, _p, m, b in budget_rows if s == site and m == month_key(week_end)
        )
        budget = prorated_budget(monthly, week_end)
        sites[site] = {
            "revenue_week": week,
            "revenue_prior_week": prior,
            "wow_change": week - prior,
            "revenue_mtd": mtd,
            "budget_mtd": budget,
            "variance_mtd": mtd - budget,
        }

    unit_rows = list(wb[UNITS_SHEET].iter_rows(min_row=2, values_only=True))
    unit_budget_rows = list(wb[UNIT_BUDGET_SHEET].iter_rows(min_row=2, values_only=True))
    units: dict[str, dict[str, Any]] = {}
    for unit in UNITS:
        revenue = sum(
            int(r)
            for h, _rep, d, r in unit_rows
            if h == unit and month_start <= _as_date(d) <= week_end
        )
        monthly = sum(
            int(b) for h, m, b in unit_budget_rows if h == unit and m == month_key(week_end)
        )
        budget = prorated_budget(monthly, week_end)
        units[unit] = {
            "as_of": week_end.isoformat(),
            "revenue_mtd": revenue,
            "budget_mtd": budget,
            "variance_mtd": revenue - budget,
        }

    return {
        "week": iso_week_label(week_end),
        "week_end": week_end.isoformat(),
        "sites": sites,
        "units": units,
        "programs_revenue_mtd_total": sum(values["revenue_mtd"] for values in sites.values()),
        "flags": [],
    }
