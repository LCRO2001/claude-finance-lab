from __future__ import annotations

from finlab.judge import (
    CRITERIA,
    calibrate,
    merge_labels,
    parse_judge_batch,
    render_judge_batch,
    render_judge_prompt,
    ungrounded_figures,
)

SUMMARY = """\
| Site A | 382,000 | 724,000 | -342,000 | 360,500 | 690,400 | -329,900 |
Programs revenue MTD, both sites: 983,000.
"""


def test_grounded_commentary_passes() -> None:
    text = "Site A is 329,900 below budget month to date (360,500 against 690,400)."
    assert ungrounded_figures(text, SUMMARY) == []


def test_recomputed_or_rounded_figures_are_caught() -> None:
    text = "Site A is about 330,000 below budget; the week fell by 342000 and 47% (2026)."
    assert ungrounded_figures(text, SUMMARY) == [2026, 330_000]


def test_other_separators_are_read() -> None:
    assert ungrounded_figures("Total 983'000, week -342 000.", SUMMARY) == []


def test_prompt_lists_every_criterion() -> None:
    prompt = render_judge_prompt(SUMMARY, "commentary")
    assert all(name in prompt for name in CRITERIA)


def test_calibration_per_criterion() -> None:
    labels = []
    for i in range(10):
        verdict = "pass" if i % 2 else "fail"
        labels.append({"item": i, "criterion": "grounded", "human": verdict, "judge": verdict})
        judged = "pass" if i < 5 else "fail"
        labels.append({"item": i, "criterion": "focus", "human": verdict, "judge": judged})
    results = {r.criterion: r for r in calibrate(labels)}
    assert results["grounded"].kappa == 1.0 and results["grounded"].judge_can_be_used_alone
    assert results["focus"].items == 10 and not results["focus"].judge_can_be_used_alone


def test_batch_prompt_and_parsing() -> None:
    prompt = render_judge_batch([("c-001", SUMMARY, "text one"), ("c-002", SUMMARY, "text two")])
    assert "=== Item c-001 ===" in prompt and "=== Item c-002 ===" in prompt
    answer = """Here:
    {"c-001": {"grounded": "pass", "focus": "fail", "made_up": "pass"},
     "c-002": {"grounded": {"verdict": "fail"}, "flags_first": "maybe"}}"""
    records = parse_judge_batch(answer)
    assert {(r["item"], r["criterion"], r["judge"]) for r in records} == {
        ("c-001", "grounded", "pass"),
        ("c-001", "focus", "fail"),
        ("c-002", "grounded", "fail"),
    }
    assert parse_judge_batch("no json here") == []


def test_merge_pairs_human_and_judge() -> None:
    human = [
        {"item": "c-001", "criterion": "grounded", "human": "pass"},
        {"item": "c-002", "criterion": "grounded", "human": "fail"},
    ]
    judge = [{"item": "c-001", "criterion": "grounded", "judge": "fail"}]
    assert merge_labels(human, judge, "judge") == [
        {"item": "c-001", "criterion": "grounded", "human": "pass", "judge": "fail"}
    ]
