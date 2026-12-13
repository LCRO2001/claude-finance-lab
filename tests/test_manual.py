from __future__ import annotations

import json
from pathlib import Path

import pytest

from finlab.weekly_kpi.claude_runner import build_message
from finlab.weekly_kpi.generate import build
from finlab.weekly_kpi.manual import PILOT_CASES, export_packs, import_answers
from finlab.weekly_kpi.score import evaluate


@pytest.fixture(scope="module")
def cases_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("cases")
    build(out, cases=60, seed=2026)
    return out


def test_pilot_covers_every_trap_and_a_control(cases_dir: Path) -> None:
    traps = [
        json.loads((cases_dir / case_id / "meta.json").read_text())["traps"]
        for case_id in PILOT_CASES
    ]
    assert len(set(PILOT_CASES)) == 10
    for name in traps[0]:
        assert sum(t[name] for t in traps) >= 4, name
    assert any(not any(t.values()) for t in traps)


def test_packs_match_the_api_message(cases_dir: Path) -> None:
    packs = export_packs(cases_dir)
    assert list(packs) == list(PILOT_CASES)
    assert all(packs[c] == build_message(cases_dir / c) for c in PILOT_CASES)


def test_import_round_trip_scores_expected_answers(cases_dir: Path, tmp_path: Path) -> None:
    answers = {
        case_id: "Here you go:\n```json\n"
        + (cases_dir / case_id / "expected.json").read_text()
        + "```"
        for case_id in PILOT_CASES
    }
    answers["case_009"] = "   "  # an empty answer is skipped, not imported
    payload = {"run": {"model": "test"}, "answers": answers}
    assert import_answers(payload, tmp_path) == 9
    run = json.loads((tmp_path / "run.json").read_text())
    assert run["mode"] == "manual-chat" and run["model"] == "test"
    _, summary = evaluate(cases_dir, tmp_path, present_only=True)
    assert all(item.passed == item.total == 9 for item in summary)


def test_answers_pasted_under_the_wrong_case_are_moved(cases_dir: Path, tmp_path: Path) -> None:
    a, b, c = "case_002", "case_004", "case_006"
    expected = {case: (cases_dir / case / "expected.json").read_text() for case in (a, b, c)}
    rotated = {a: expected[b], b: expected[c], c: expected[a]}
    payload = {"run": {}, "answers": rotated}
    assert import_answers(payload, tmp_path, cases_dir) == 3
    moves = json.loads((tmp_path / "run.json").read_text())["reassigned"]
    assert moves == {a: b, b: c, c: a}
    _, summary = evaluate(cases_dir, tmp_path, present_only=True)
    assert all(item.passed == item.total == 3 for item in summary)
