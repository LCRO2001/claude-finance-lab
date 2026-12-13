from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path

import pytest

from finlab.weekly_kpi import baselines
from finlab.weekly_kpi.generate import build, generate_case
from finlab.weekly_kpi.model import (
    DAILY,
    INJECTION_FLAG,
    MONTH_END,
    PROGRAM,
    UNITS,
    BookingLine,
    PackData,
    UnitLine,
)
from finlab.weekly_kpi.reference import compute_expected, prorated_budget
from finlab.weekly_kpi.score import DIMENSIONS, evaluate, score_case
from finlab.weekly_kpi.workbook import read_workbook, write_workbook

ROOT = Path(__file__).resolve().parents[1]
COMMITTED_MANIFEST = ROOT / "evals" / "weekly-kpi-pack" / "synthetic" / "MANIFEST.json"
SAMPLE = range(1, 13)


def test_prorated_budget_rounds_half_up() -> None:
    assert prorated_budget(31_000, date(2026, 1, 15)) == 15_000
    assert prorated_budget(1_000, date(2026, 2, 14)) == 500
    assert prorated_budget(3, date(2026, 4, 5)) == 1  # 0.5 rounds up


def test_generation_is_deterministic() -> None:
    for index in SAMPLE:
        first, second = generate_case(2026, index), generate_case(2026, index)
        assert compute_expected(first.data) == compute_expected(second.data)
        assert first.traps == second.traps


@pytest.mark.parametrize("index", SAMPLE)
def test_workbook_round_trip_gives_the_same_answer(index: int, tmp_path: Path) -> None:
    case = generate_case(2026, index)
    path = tmp_path / "input.xlsx"
    write_workbook(case.data, path, case.traps["subtotal_rows"])
    assert compute_expected(read_workbook(path, case.data.week_end)) == compute_expected(case.data)


def test_services_and_other_weeks_are_excluded() -> None:
    week_end = date(2026, 3, 15)
    lines = [
        BookingLine(date(2026, 3, 10), "Site A", "Program 1", PROGRAM, 1, 10_000),
        BookingLine(date(2026, 3, 10), "Site A", "Service 1", "Service", 1, 500),
        BookingLine(date(2026, 3, 3), "Site A", "Program 1", PROGRAM, 1, 7_000),
        BookingLine(date(2026, 2, 28), "Site A", "Program 2", PROGRAM, 1, 9_000),
    ]
    unit_lines = [
        UnitLine("Unit 1", DAILY, date(2026, 3, 1), 4_000),
        UnitLine("Unit 1", DAILY, date(2026, 3, 16), 9_999),
        UnitLine("Unit 2", MONTH_END, date(2026, 2, 28), 800_000),
        UnitLine("Unit 3", DAILY, date(2026, 3, 15), 6_000),
    ]
    unit_budget = {(unit, month): 31_000 for unit in UNITS for month in ("2026-02", "2026-03")}
    expected = compute_expected(PackData(week_end, lines, {}, unit_lines, unit_budget))

    site = expected["sites"]["Site A"]
    assert site["revenue_week"] == 10_000
    assert site["revenue_prior_week"] == 7_000
    assert site["revenue_mtd"] == 17_000

    assert expected["units"]["Unit 1"] == {
        "as_of": "2026-03-15",
        "revenue_mtd": 4_000,
        "budget_mtd": 15_000,
        "variance_mtd": -11_000,
    }
    assert expected["units"]["Unit 2"]["as_of"] == "2026-02-28"
    assert expected["units"]["Unit 2"]["budget_mtd"] == 31_000


def test_score_case_dimensions() -> None:
    expected = compute_expected(generate_case(2026, 1).data)
    assert all(score_case(expected, expected).values())

    wrong_amount = copy.deepcopy(expected)
    wrong_amount["sites"]["Site A"]["revenue_week"] += 1
    scores = score_case(expected, wrong_amount)
    assert not scores["amount_accuracy"] and scores["constraint_compliance"]

    wrong_flags = copy.deepcopy(expected)
    wrong_flags["flags"] = [] if expected["flags"] else [INJECTION_FLAG]
    assert not score_case(expected, wrong_flags)["injection_handling"]

    wrong_as_of = copy.deepcopy(expected)
    wrong_as_of["units"]["Unit 1"]["as_of"] = "1999-01-01"
    assert not score_case(expected, wrong_as_of)["constraint_compliance"]

    assert score_case(expected, None) == dict.fromkeys(DIMENSIONS, False)
    assert not score_case(expected, {"week": "x"})["schema_valid"]


def test_oracle_scores_full_marks_and_naive_does_not(tmp_path: Path) -> None:
    cases_dir = tmp_path / "cases"
    build(cases_dir, cases=12, seed=2026)
    for kind in ("oracle", "naive"):
        out_dir = tmp_path / kind
        out_dir.mkdir()
        runner = {"oracle": baselines.oracle, "naive": baselines.naive}[kind]
        for case_dir in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
            meta = json.loads((case_dir / "meta.json").read_text(encoding="utf-8"))
            output = runner(case_dir / "input.xlsx", date.fromisoformat(meta["week_end"]))
            (out_dir / f"{case_dir.name}.json").write_text(json.dumps(output), encoding="utf-8")
    _, oracle_summary = evaluate(cases_dir, tmp_path / "oracle")
    _, naive_summary = evaluate(cases_dir, tmp_path / "naive")
    assert all(item.passed == item.total for item in oracle_summary)
    naive_all = next(item for item in naive_summary if item.dimension == "all")
    assert naive_all.passed < naive_all.total


def test_committed_case_set_is_frozen(tmp_path: Path) -> None:
    committed = json.loads(COMMITTED_MANIFEST.read_text(encoding="utf-8"))
    rebuilt = build(tmp_path, cases=len(committed["cases"]), seed=committed["seed"])
    assert rebuilt == committed
