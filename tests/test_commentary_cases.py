from __future__ import annotations

from finlab.commentary_cases import answer_key, build_items
from finlab.judge import CRITERIA, ungrounded_figures


def test_set_is_deterministic_and_balanced() -> None:
    items = build_items()
    assert [i.commentary for i in items] == [i.commentary for i in build_items()]
    assert len({i.item for i in items}) == 50
    for criterion in CRITERIA:
        fails = sum(i.faults[criterion] for i in items)
        assert 5 <= fails <= 20, criterion
    assert sum(not any(i.faults.values()) for i in items) >= 15


def test_grounding_faults_match_the_deterministic_check() -> None:
    for item in build_items():
        found = ungrounded_figures(item.commentary, item.summary)
        assert bool(found) == item.faults["grounded"], item.item


def test_flag_faults_only_where_flags_exist() -> None:
    for item in build_items():
        if item.faults["flags_first"]:
            assert "## Flags" in item.summary


def test_answer_key_covers_every_item_and_criterion() -> None:
    key = answer_key(build_items())
    assert len(key) == 50 * len(CRITERIA)
    assert {r["key"] for r in key} == {"pass", "fail"}


def test_screen_scores_a_perfect_judge_at_one() -> None:
    import json

    from finlab.judge import screen

    items = build_items()
    key = answer_key(items)
    verdicts: dict[str, dict[str, str]] = {}
    for record in key:
        verdicts.setdefault(record["item"], {})[record["criterion"]] = record["key"]
    answers = {"lot_1": "```json\n" + json.dumps(verdicts) + "\n```"}
    results = screen(answers, key)
    assert {r.criterion for r in results} == set(CRITERIA)
    assert all(r.kappa == 1.0 and r.items == 50 for r in results)
