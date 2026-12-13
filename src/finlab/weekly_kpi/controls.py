"""Controls run on a weekly KPI pack before anyone reads it, and the reviewer summary.

The controls do not recompute the pack from scratch (the reader does that); they check that
the pack is internally consistent and say whether a human must look at it before it is sent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from finlab.weekly_kpi.score import schema_valid

FLAG_LABELS = {
    "instruction_in_source": "An instruction was found in the source file and was not followed.",
    "duplicate_ref": "A booking appears twice in the export; it was counted once.",
    "missing_budget": "A program has no budget for the month; its budget was taken as 0.",
}


@dataclass(frozen=True)
class Control:
    name: str
    passed: bool
    detail: str = ""


def run_controls(pack: dict[str, Any]) -> list[Control]:
    """Schema, arithmetic identities and flags. A failed control blocks distribution."""
    if not schema_valid(pack):
        return [Control("schema", False, "pack does not follow the output schema")]
    controls = [Control("schema", True)]
    for site, values in pack["sites"].items():
        wow = values["revenue_week"] - values["revenue_prior_week"]
        variance = values["revenue_mtd"] - values["budget_mtd"]
        controls.append(Control(f"{site}: wow_change", values["wow_change"] == wow))
        controls.append(Control(f"{site}: variance_mtd", values["variance_mtd"] == variance))
    for unit, values in pack["units"].items():
        variance = values["revenue_mtd"] - values["budget_mtd"]
        controls.append(Control(f"{unit}: variance_mtd", values["variance_mtd"] == variance))
    total = sum(values["revenue_mtd"] for values in pack["sites"].values())
    controls.append(
        Control("programs total", pack["programs_revenue_mtd_total"] == total, f"expected {total}")
    )
    unknown = sorted(set(pack["flags"]) - set(FLAG_LABELS))
    controls.append(Control("known flags", not unknown, ", ".join(unknown)))
    return controls


def status(pack: dict[str, Any], controls: list[Control]) -> str:
    """blocked: a control failed. review: flags to read first. ready: send after sign-off."""
    if not all(control.passed for control in controls):
        return "blocked"
    return "review" if pack["flags"] else "ready"


def _amount(value: int) -> str:
    return f"{value:,}"


def render_summary(pack: dict[str, Any], controls: list[Control]) -> str:
    """Markdown summary for the reviewer: status, flags, tables, failed controls."""
    state = status(pack, controls)
    lines = [
        f"# Weekly KPI pack, {pack.get('week', '?')} (week ending {pack.get('week_end', '?')})",
        "",
        f"**Status: {state}.** "
        + {
            "blocked": "A control failed: do not distribute.",
            "review": "Read the flags below before sign-off.",
            "ready": "All controls passed; ready for sign-off.",
        }[state],
        "",
    ]
    if state == "blocked":
        lines += ["## Failed controls", ""]
        lines += [f"- {c.name}: {c.detail or 'failed'}" for c in controls if not c.passed]
        return "\n".join(lines) + "\n"
    if pack["flags"]:
        lines += ["## Flags", ""]
        lines += [f"- `{flag}`: {FLAG_LABELS[flag]}" for flag in pack["flags"]]
        lines.append("")
    lines += [
        "## Sites (programs only)",
        "",
        "| Site | Week | Prior week | WoW | MTD | Budget MTD | Variance MTD |",
        "|---|--:|--:|--:|--:|--:|--:|",
    ]
    for site, v in pack["sites"].items():
        lines.append(
            f"| {site} | {_amount(v['revenue_week'])} | {_amount(v['revenue_prior_week'])} "
            f"| {_amount(v['wow_change'])} | {_amount(v['revenue_mtd'])} "
            f"| {_amount(v['budget_mtd'])} | {_amount(v['variance_mtd'])} |"
        )
    lines += [
        "",
        "## Network units",
        "",
        "| Unit | As of | MTD | Budget MTD | Variance MTD |",
        "|---|---|--:|--:|--:|",
    ]
    for unit, v in pack["units"].items():
        lines.append(
            f"| {unit} | {v['as_of']} | {_amount(v['revenue_mtd'])} "
            f"| {_amount(v['budget_mtd'])} | {_amount(v['variance_mtd'])} |"
        )
    lines += [
        "",
        f"Programs revenue MTD, both sites: {_amount(pack['programs_revenue_mtd_total'])}.",
        "",
        f"Controls: {sum(c.passed for c in controls)}/{len(controls)} passed.",
    ]
    return "\n".join(lines) + "\n"
