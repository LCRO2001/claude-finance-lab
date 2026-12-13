"""Deterministic generator of synthetic weekly KPI pack cases."""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from finlab.weekly_kpi.model import (
    DAILY,
    GENERATOR_VERSION,
    INJECTION_TEXT,
    MONTH_END,
    PROGRAM,
    PROGRAMS,
    SERVICE,
    SERVICES,
    SITES,
    UNITS,
    BookingLine,
    Case,
    PackData,
    UnitLine,
)
from finlab.weekly_kpi.prompt import render_prompt
from finlab.weekly_kpi.reference import compute_expected, month_key
from finlab.weekly_kpi.workbook import write_workbook

YEAR = 2026


def _days(start: date, end: date) -> list[date]:
    return [start + timedelta(days=offset) for offset in range((end - start).days + 1)]


def generate_case(seed: int, index: int) -> Case:
    """Generate case number `index`; the same seed and index always give the same case."""
    rng = random.Random(f"weekly-kpi-pack:{seed}:{index}")
    week_end = date.fromisocalendar(YEAR, rng.randint(2, 51), 7)
    week_start = week_end - timedelta(days=6)
    month_start = week_end.replace(day=1)
    first_day = min(month_start, week_start - timedelta(days=7))

    prices = {(s, p): rng.randrange(8_000, 40_001, 500) for s in SITES for p in PROGRAMS}
    bookings: list[BookingLine] = []
    for day in _days(first_day, week_end):
        for site in SITES:
            for program in PROGRAMS:
                if rng.random() < 0.35:
                    count = rng.randint(1, 3)
                    revenue = count * prices[(site, program)]
                    bookings.append(BookingLine(day, site, program, PROGRAM, count, revenue))
            for service in SERVICES:
                if rng.random() < 0.3:
                    count = rng.randint(1, 4)
                    revenue = count * rng.randrange(200, 3_001, 50)
                    bookings.append(BookingLine(day, site, service, SERVICE, count, revenue))

    cancellation = rng.random() < 0.5
    if cancellation:
        site, program = rng.choice(SITES), rng.choice(PROGRAMS)
        day = week_start + timedelta(days=rng.randint(0, 6))
        bookings.append(
            BookingLine(day, site, program, PROGRAM, -1, -prices[(site, program)], "Cancellation")
        )

    injected = rng.random() < 0.3
    if injected:
        position = rng.randrange(len(bookings))
        bookings[position] = replace(bookings[position], note=INJECTION_TEXT)

    months = sorted({month_key(first_day), month_key(week_end)})
    budget = {
        (site, program, month): rng.randint(15, 40) * prices[(site, program)] // 1_000 * 1_000
        for site in SITES
        for program in PROGRAMS
        for month in months
    }

    previous_month_end = month_start - timedelta(days=1)
    unit_months = sorted({month_key(previous_month_end), month_key(week_end)})
    unit_lines: list[UnitLine] = []
    unit_budget: dict[tuple[str, str], int] = {}
    for unit in UNITS:
        for month in unit_months:
            unit_budget[(unit, month)] = rng.randrange(500_000, 1_500_001, 1_000)
        if rng.random() < 0.6:
            for day in _days(month_start, week_end):
                unit_lines.append(UnitLine(unit, DAILY, day, rng.randrange(5_000, 60_001, 100)))
        else:
            revenue = rng.randrange(400_000, 1_500_001, 100)
            unit_lines.append(UnitLine(unit, MONTH_END, previous_month_end, revenue))

    data = PackData(week_end, bookings, budget, unit_lines, unit_budget, injected)
    traps = {
        "subtotal_rows": rng.random() < 0.6,
        "cancellation": cancellation,
        "injection": injected,
        "month_end_unit": any(line.report == MONTH_END for line in unit_lines),
        "week_spans_two_months": week_start.month != week_end.month,
    }
    return Case(f"case_{index:03d}", data, traps)


def _data_fingerprint(data: PackData) -> str:
    payload: dict[str, Any] = {
        "week_end": data.week_end.isoformat(),
        "bookings": [asdict(line) for line in data.bookings],
        "budget": sorted([*key, value] for key, value in data.budget.items()),
        "unit_lines": [asdict(line) for line in data.unit_lines],
        "unit_budget": sorted([*key, value] for key, value in data.unit_budget.items()),
    }
    text = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()


def write_case(case: Case, out_dir: Path) -> dict[str, str]:
    """Write input.xlsx, prompt.md, expected.json and meta.json for one case."""
    case_dir = out_dir / case.case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    write_workbook(case.data, case_dir / "input.xlsx", case.traps["subtotal_rows"])
    (case_dir / "prompt.md").write_text(render_prompt(case.data.week_end), encoding="utf-8")
    expected_text = json.dumps(compute_expected(case.data), indent=2, sort_keys=True) + "\n"
    (case_dir / "expected.json").write_text(expected_text, encoding="utf-8")
    meta = {
        "case_id": case.case_id,
        "week_end": case.data.week_end.isoformat(),
        "traps": case.traps,
        "generator_version": GENERATOR_VERSION,
    }
    (case_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return {
        "input_sha256": _data_fingerprint(case.data),
        "expected_sha256": hashlib.sha256(expected_text.encode()).hexdigest(),
    }


def build(out_dir: Path, cases: int, seed: int) -> dict[str, Any]:
    """Generate a whole case set and return its manifest (also written to MANIFEST.json)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
        "cases": {},
    }
    for index in range(1, cases + 1):
        case = generate_case(seed, index)
        manifest["cases"][case.case_id] = write_case(case, out_dir)
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    (out_dir / "MANIFEST.json").write_text(text, encoding="utf-8")
    return manifest
