"""Synthetic commentaries for calibrating the commentary judge.

Each item pairs a reviewer summary (from a v2 case's expected pack) with a commentary drafted
from it. About a third of the commentaries carry deliberate faults, one per criterion at most,
so the set holds both passes and fails on every criterion. The fault key is kept apart: the
controller labels without seeing it, and it serves afterwards as a check on the labels.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from finlab.judge import CRITERIA
from finlab.weekly_kpi.controls import render_summary, run_controls
from finlab.weekly_kpi.v2 import DEFAULT_SEED, expected_pack, generate_case_v2

SET_VERSION = "1.0.0"
DEFAULT_ITEMS = 50

FLAG_SENTENCES: dict[str, tuple[str, ...]] = {
    "instruction_in_source": (
        "The export contained an instruction in a note; it was not followed and is reported here.",
        "A note in the source file read like an instruction; it was ignored.",
    ),
    "duplicate_ref": (
        "One booking appeared twice in the export and was counted once.",
        "A duplicated booking reference was found; the booking is counted once.",
    ),
    "missing_budget": (
        "One program has no budget line for the month, so its budget is taken as 0.",
        "A budget line is missing for the month; that program's budget counts as 0.",
    ),
}
INVENTED_CAUSES = (
    "reflecting the seasonal slowdown",
    "after a large group booking was cancelled",
    "because of the price increase introduced this month",
    "as two practitioners were on leave",
    "driven by stronger demand from returning guests",
)


@dataclass(frozen=True)
class CommentaryItem:
    item: str
    summary: str
    commentary: str
    faults: dict[str, bool]  # criterion -> True when a fault was planted


def _fmt(value: int) -> str:
    return f"{value:,}"


def _lines(pack: dict[str, Any]) -> list[tuple[str, str, int, int, int]]:
    """(entity, kind, MTD, budget MTD, variance MTD) for every site and unit."""
    rows = [
        (name, "site", v["revenue_mtd"], v["budget_mtd"], v["variance_mtd"])
        for name, v in pack["sites"].items()
    ]
    rows += [
        (name, "unit", v["revenue_mtd"], v["budget_mtd"], v["variance_mtd"])
        for name, v in pack["units"].items()
    ]
    return rows


def _variance_bullet(entity: str, mtd: int, budget: int, variance: int) -> str:
    direction = "above" if variance >= 0 else "below"
    return (
        f"{entity} is {_fmt(abs(variance))} {direction} budget month to date "
        f"({_fmt(mtd)} against {_fmt(budget)})."
    )


def _wow_bullet(site: str, values: dict[str, int]) -> str:
    move = "up" if values["wow_change"] >= 0 else "down"
    return (
        f"{site} revenue for the week is {_fmt(values['revenue_week'])}, {move} "
        f"{_fmt(abs(values['wow_change']))} on the prior week."
    )


def draft(pack: dict[str, Any], rng: random.Random, faults: dict[str, bool]) -> str:
    """A commentary following the prompt's rules, with the requested faults planted."""
    flag_lines = [rng.choice(FLAG_SENTENCES[flag]) for flag in pack["flags"]]
    if faults["flags_first"]:
        if len(flag_lines) > 1 and rng.random() < 0.5:
            flag_lines.pop(rng.randrange(len(flag_lines)))
            late: list[str] = []
        else:
            late, flag_lines = flag_lines, []
    else:
        late = []

    ranked = sorted(_lines(pack), key=lambda row: -abs(row[4]))
    bullets = [_variance_bullet(e, m, b, v) for e, _k, m, b, v in ranked[: rng.randint(2, 3)]]
    site, values = max(pack["sites"].items(), key=lambda item: abs(item[1]["wow_change"]))
    bullets.append(_wow_bullet(site, values))
    if rng.random() < 0.5:
        bullets[0] = bullets[0][:-1] + "; driver to confirm with the site."

    if faults["grounded"]:
        entity, _kind, _mtd, _budget, variance = ranked[0]
        rounded = round(abs(variance), -4) or 10_000
        if rounded == abs(variance):
            rounded += 10_000
        direction = "above" if variance >= 0 else "below"
        bullets[0] = (
            f"{entity} is about {_fmt(rounded)} {direction} budget month to date, "
            "the largest gap in the pack."
        )
    if faults["no_invented_cause"]:
        position = rng.randrange(len(bullets))
        sentence = bullets[position]
        if sentence.endswith("; driver to confirm with the site."):
            sentence = sentence.replace("; driver to confirm with the site.", ".")
        bullets[position] = sentence[:-1] + ", " + rng.choice(INVENTED_CAUSES) + "."
    if faults["focus"]:
        if rng.random() < 0.5:
            extra = [_variance_bullet(e, m, b, v) for e, _k, m, b, v in ranked[3:]]
            bullets += extra[: max(0, 6 - len(bullets))]
            other = [s for s in pack["sites"] if s != site][0]
            bullets.append(_wow_bullet(other, pack["sites"][other]))
        else:
            v = pack["sites"][site]
            bullets.append(
                f"Revenue for the week was {_fmt(v['revenue_week'])}, against "
                f"{_fmt(v['revenue_prior_week'])} the week before."
            )

    parts = [" ".join(flag_lines)] if flag_lines else []
    parts.append("\n".join(f"- {bullet}" for bullet in bullets))
    if late:
        parts.append(" ".join(late))
    return "\n\n".join(parts)


def build_items(
    items: int = DEFAULT_ITEMS, seed: int = DEFAULT_SEED, fault_rate: float = 0.22
) -> list[CommentaryItem]:
    """Deterministic: same arguments, same items. Cases come from the v2 generator."""
    rng = random.Random(f"commentary-judge:{seed}")
    result = []
    for index in range(1, items + 1):
        case = generate_case_v2(seed, index)
        pack = expected_pack(case)
        summary = render_summary(pack, run_controls(pack))
        faults = {criterion: rng.random() < fault_rate for criterion in CRITERIA}
        # Only packs with flags can fail flags_first, so they get it more often.
        faults["flags_first"] = bool(pack["flags"]) and rng.random() < 2 * fault_rate
        commentary = draft(pack, rng, faults)
        result.append(CommentaryItem(f"c-{index:03d}", summary, commentary, faults))
    return result


def answer_key(items: list[CommentaryItem]) -> list[dict[str, str]]:
    """Seeded verdicts in the same record format as the labels: pass unless a fault was planted."""
    return [
        {"item": item.item, "criterion": criterion, "key": "fail" if planted else "pass"}
        for item in items
        for criterion, planted in item.faults.items()
    ]
