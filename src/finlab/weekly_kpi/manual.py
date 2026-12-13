"""Manual pilot: run the cases through a chat interface when no API access is available.

A person pastes each case message (the exact text the API runner sends) into a fresh chat,
copies the answer back, and the answers are imported into a run folder that `evaluate`
scores like any other run. Results are labelled as a manual chat pilot, not an API run.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from finlab.weekly_kpi.claude_runner import build_message, extract_json
from finlab.weekly_kpi.model import GENERATOR_VERSION

# Ten cases chosen so that every trap appears at least four times, with one control case
# that carries no optional trap (every case already mixes services into the bookings).
PILOT_CASES: tuple[str, ...] = (
    "case_002",
    "case_004",
    "case_006",
    "case_009",
    "case_010",
    "case_017",
    "case_028",
    "case_030",
    "case_039",
    "case_043",
)

# v2 pilot: every v2 trap (layout to injection) appears at least four times; case_004 is the
# control, with only a month-end unit.
PILOT_CASES_V2: tuple[str, ...] = (
    "case_004",
    "case_005",
    "case_009",
    "case_014",
    "case_021",
    "case_024",
    "case_034",
    "case_037",
    "case_041",
    "case_057",
)


def export_packs(cases_dir: Path, case_ids: tuple[str, ...] = PILOT_CASES) -> dict[str, str]:
    """Return the message to paste for each case, identical to what the API runner sends."""
    return {case_id: build_message(cases_dir / case_id) for case_id in case_ids}


def reassign_by_week(answers: dict[str, str], cases_dir: Path) -> dict[str, str]:
    """Return {pasted_under: actual_case} for answers pasted under the wrong case.

    Each answer states its week_end. When it differs from the case it was pasted under and
    exactly one other case of the pilot has that week, the answer is moved there. Answers
    whose week matches no case, or several, are left where they are and fail scoring.
    """
    weeks = {
        case_id: json.loads((cases_dir / case_id / "meta.json").read_text(encoding="utf-8"))[
            "week_end"
        ]
        for case_id in answers
    }
    moves: dict[str, str] = {}
    for case_id, text in answers.items():
        parsed = extract_json(text)
        stated = parsed.get("week_end") if isinstance(parsed, dict) else None
        if stated is None or stated == weeks[case_id]:
            continue
        targets = [other for other, week in weeks.items() if week == stated]
        if len(targets) == 1:
            moves[case_id] = targets[0]
    return moves


def import_answers(payload: dict[str, Any], out_dir: Path, cases_dir: Path | None = None) -> int:
    """Write raw answers and parsed outputs; return the number of answers imported.

    `payload` is {"run": {...free-form run details...}, "answers": {case_id: raw_text}}.
    With `cases_dir`, answers pasted under the wrong case are moved to the case whose week
    they state (see `reassign_by_week`), and the moves are recorded in run.json.
    """
    answers: dict[str, str] = dict(payload["answers"])
    moves = reassign_by_week(answers, cases_dir) if cases_dir else {}
    if moves:
        answers = {moves.get(case_id, case_id): text for case_id, text in answers.items()}
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    version = GENERATOR_VERSION
    if cases_dir and answers:
        meta_file = cases_dir / next(iter(answers)) / "meta.json"
        version = json.loads(meta_file.read_text(encoding="utf-8"))["generator_version"]
    run_info = {
        "mode": "manual-chat",
        "imported": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator_version": version,
        **payload.get("run", {}),
    }
    if moves:
        run_info["reassigned"] = moves
    (out_dir / "run.json").write_text(json.dumps(run_info, indent=2) + "\n", encoding="utf-8")
    imported = 0
    for case_id, text in sorted(answers.items()):
        if not text.strip():
            continue
        (raw_dir / f"{case_id}.txt").write_text(text, encoding="utf-8")
        parsed = extract_json(text)
        if parsed is not None:
            output = json.dumps(parsed, indent=2, sort_keys=True) + "\n"
            (out_dir / f"{case_id}.json").write_text(output, encoding="utf-8")
        imported += 1
    return imported
