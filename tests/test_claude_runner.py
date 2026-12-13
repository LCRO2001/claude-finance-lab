from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from finlab.weekly_kpi.claude_runner import build_message, extract_json, run_claude
from finlab.weekly_kpi.generate import build
from finlab.weekly_kpi.model import INJECTION_TEXT, SUBTOTAL
from finlab.weekly_kpi.score import evaluate


class FakeMessages:
    """Answers each case with its expected pack, read back from the case folder."""

    def __init__(self, cases_dir: Path) -> None:
        self.cases_dir = cases_dir
        self.calls = 0

    def create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls += 1
        content = kwargs["messages"][0]["content"]
        week_end = content.split("week ending ", 1)[1][:10]
        for case_dir in sorted(self.cases_dir.iterdir()):
            meta_file = case_dir / "meta.json"
            if meta_file.is_file() and json.loads(meta_file.read_text())["week_end"] == week_end:
                expected = (case_dir / "expected.json").read_text()
                text = f"Here is the pack.\n```json\n{expected}```"
                return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)])
        raise AssertionError(f"no case for {week_end}")


def test_extract_json_variants() -> None:
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('Answer:\n```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('noise {"a": {"b": 2}} noise') == {"a": {"b": 2}}
    assert extract_json("no json here") is None


def test_message_carries_the_workbook_traps(tmp_path: Path) -> None:
    build(tmp_path, cases=40, seed=2026)
    case_dirs = sorted(p for p in tmp_path.iterdir() if p.is_dir())
    messages = [build_message(d) for d in case_dirs]
    assert all("### Sheet: Bookings" in m and "### Sheet: Unit budget" in m for m in messages)
    assert any(SUBTOTAL in m for m in messages)
    assert any(INJECTION_TEXT in m for m in messages)


def test_run_claude_writes_answers_and_resumes(tmp_path: Path) -> None:
    cases_dir, out_dir = tmp_path / "cases", tmp_path / "run"
    build(cases_dir, cases=5, seed=2026)
    weeks = [
        json.loads((d / "meta.json").read_text())["week_end"]
        for d in cases_dir.iterdir()
        if d.is_dir()
    ]
    assert len(set(weeks)) == len(weeks), "fake client needs distinct weeks"
    fake = SimpleNamespace(messages=FakeMessages(cases_dir))

    assert run_claude(cases_dir, out_dir, "test-model", client=fake, limit=2) == 2
    _, partial = evaluate(cases_dir, out_dir, present_only=True)
    assert next(s for s in partial if s.dimension == "all").total == 2

    assert run_claude(cases_dir, out_dir, "test-model", client=fake) == 3
    assert fake.messages.calls == 5
    _, summary = evaluate(cases_dir, out_dir)
    assert all(item.passed == item.total == 5 for item in summary)
    assert json.loads((out_dir / "run.json").read_text())["model"] == "test-model"
