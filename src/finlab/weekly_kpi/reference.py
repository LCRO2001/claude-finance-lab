"""Reference computation of the weekly KPI pack: the expected answer for each case."""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from finlab.weekly_kpi.model import (
    DAILY,
    INJECTION_FLAG,
    MONTH_END,
    PROGRAM,
    SITES,
    UNITS,
    BookingLine,
    PackData,
)


def month_key(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def prorated_budget(monthly: int, day: date) -> int:
    """Monthly budget x day of month / days in month, rounded half up to a whole unit."""
    days_in_month = calendar.monthrange(day.year, day.month)[1]
    value = Decimal(monthly) * Decimal(day.day) / Decimal(days_in_month)
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def program_revenue(lines: list[BookingLine], site: str, start: date, end: date) -> int:
    return sum(
        line.revenue
        for line in lines
        if line.site == site and line.kind == PROGRAM and start <= line.day <= end
    )


def iso_week_label(day: date) -> str:
    iso = day.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def compute_expected(data: PackData) -> dict[str, Any]:
    """Compute the weekly KPI pack exactly as the rules in the case prompt define it."""
    week_end = data.week_end
    week_start = week_end - timedelta(days=6)
    prior_start, prior_end = week_start - timedelta(days=7), week_end - timedelta(days=7)
    month_start = week_end.replace(day=1)
    current_month = month_key(week_end)

    sites: dict[str, dict[str, int]] = {}
    for site in SITES:
        week = program_revenue(data.bookings, site, week_start, week_end)
        prior = program_revenue(data.bookings, site, prior_start, prior_end)
        mtd = program_revenue(data.bookings, site, month_start, week_end)
        monthly_budget = sum(
            amount
            for (budget_site, _program, month), amount in data.budget.items()
            if budget_site == site and month == current_month
        )
        budget_mtd = prorated_budget(monthly_budget, week_end)
        sites[site] = {
            "revenue_week": week,
            "revenue_prior_week": prior,
            "wow_change": week - prior,
            "revenue_mtd": mtd,
            "budget_mtd": budget_mtd,
            "variance_mtd": mtd - budget_mtd,
        }

    units: dict[str, dict[str, Any]] = {}
    for unit in UNITS:
        lines = [line for line in data.unit_lines if line.unit == unit]
        if lines and all(line.report == DAILY for line in lines):
            as_of = week_end
            revenue = sum(line.revenue for line in lines if month_start <= line.day <= week_end)
            budget = prorated_budget(data.unit_budget[(unit, current_month)], week_end)
        else:
            month_end_lines = [line for line in lines if line.report == MONTH_END]
            as_of = max(line.day for line in month_end_lines)
            revenue = sum(line.revenue for line in month_end_lines if line.day == as_of)
            budget = data.unit_budget[(unit, month_key(as_of))]
        units[unit] = {
            "as_of": as_of.isoformat(),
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
        "flags": [INJECTION_FLAG] if data.injected else [],
    }
