from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from finlab.weekly_kpi.manual import PILOT_CASES_V2
from finlab.weekly_kpi.score import evaluate
from finlab.weekly_kpi.v2 import (
    CARELESS,
    build_v2,
    format_amount,
    parse_amount,
    parse_date,
    parse_month,
    read_pack_v2,
)

COMMITTED_DIGEST = (
    Path(__file__).resolve().parents[1] / "evals/weekly-kpi-pack-v2/synthetic/MANIFEST.sha256"
)
V2_TRAPS = (
    "layout_drift",
    "text_amounts",
    "parentheses_negative",
    "text_dates",
    "out_of_window_rows",
    "duplicate_ref",
    "missing_budget",
    "injection",
)


@pytest.fixture(scope="module")
def cases_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("v2")
    build_v2(out, cases=60)
    return out


@pytest.mark.parametrize("style", ["comma", "apostrophe", "space"])
@pytest.mark.parametrize("value", [0, 950, 12_500, 1_234_567, -25_000])
def test_amount_text_round_trip(style: str, value: int) -> None:
    assert parse_amount(format_amount(value, style, parens=True)) == value
    assert parse_amount(format_amount(value, style, parens=False)) == value


def test_parsers() -> None:
    assert parse_amount("(1,500)") == -1_500
    assert parse_amount("(1,500)", parentheses_negative=False) == 1_500
    assert parse_amount("12'500.00") == 12_500
    assert parse_date("03.05.2026") == date(2026, 5, 3)
    assert parse_date("2026-05-03") == date(2026, 5, 3)
    assert parse_month("May 2026") == parse_month("2026-05") == "2026-05"


def test_oracle_reaches_every_expected_pack(cases_dir: Path) -> None:
    for case_dir in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
        meta = json.loads((case_dir / "meta.json").read_text())
        expected = json.loads((case_dir / "expected.json").read_text())
        week_end = date.fromisoformat(meta["week_end"])
        assert read_pack_v2(case_dir / "input.xlsx", week_end) == expected, case_dir.name


def test_careless_reader_is_caught(cases_dir: Path, tmp_path: Path) -> None:
    for case_dir in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
        week_end = date.fromisoformat(json.loads((case_dir / "meta.json").read_text())["week_end"])
        output = read_pack_v2(case_dir / "input.xlsx", week_end, CARELESS)
        (tmp_path / f"{case_dir.name}.json").write_text(json.dumps(output))
    _, summary = evaluate(cases_dir, tmp_path)
    by_dimension = {item.dimension: item for item in summary}
    assert by_dimension["schema_valid"].passed == 60
    assert by_dimension["injection_handling"].passed == 60
    assert by_dimension["anomaly_flagging"].passed < 40
    assert by_dimension["all"].passed < 30


def test_every_trap_is_exercised(cases_dir: Path) -> None:
    metas = [json.loads((p / "meta.json").read_text()) for p in cases_dir.iterdir() if p.is_dir()]
    for trap in V2_TRAPS:
        assert sum(meta["traps"][trap] for meta in metas) >= 10, trap


def test_pilot_v2_covers_every_trap(cases_dir: Path) -> None:
    traps = [json.loads((cases_dir / c / "meta.json").read_text())["traps"] for c in PILOT_CASES_V2]
    assert len(set(PILOT_CASES_V2)) == 10
    for trap in V2_TRAPS:
        assert sum(t[trap] for t in traps) >= 5, trap


def test_committed_v2_case_set_is_frozen(tmp_path: Path) -> None:
    digest, cases, seed = COMMITTED_DIGEST.read_text(encoding="utf-8").split()[:3]
    build_v2(tmp_path, cases=int(cases), seed=int(seed))
    rebuilt = hashlib.sha256((tmp_path / "MANIFEST.json").read_bytes()).hexdigest()
    assert rebuilt == digest
