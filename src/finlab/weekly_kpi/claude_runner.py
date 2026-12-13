"""Run Claude on the case set through the Anthropic API.

Needs the `claude` extra (`pip install -e ".[claude]"`) and an ANTHROPIC_API_KEY in the
environment. Only synthetic cases are ever sent. Existing outputs are kept, so an interrupted
run resumes where it stopped.
"""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Protocol

from openpyxl import load_workbook

from finlab.weekly_kpi.model import GENERATOR_VERSION

MAX_TOKENS = 4_096
WORKBOOK_PREAMBLE = (
    "\n## Workbook content\n\n"
    "The workbook `input.xlsx` is reproduced below, one CSV block per sheet, "
    "rows in their original order (merged title row included).\n"
)
FENCED_JSON = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


class MessagesClient(Protocol):
    """The part of the Anthropic client this module uses (lets tests pass a fake)."""

    @property
    def messages(self) -> Any: ...


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def workbook_as_text(path: Path) -> str:
    wb = load_workbook(path, data_only=True)
    parts: list[str] = []
    for ws in wb.worksheets:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        for row in ws.iter_rows(values_only=True):
            writer.writerow([_cell(value) for value in row])
        parts.append(f"\n### Sheet: {ws.title}\n\n```csv\n{buffer.getvalue()}```\n")
    return "".join(parts)


def build_message(case_dir: Path) -> str:
    prompt = (case_dir / "prompt.md").read_text(encoding="utf-8")
    return prompt + WORKBOOK_PREAMBLE + workbook_as_text(case_dir / "input.xlsx")


def extract_json(text: str) -> Any:
    """Parse the answer: a bare JSON object, or one inside a fenced block. None if neither."""
    candidates = [text.strip()]
    fenced = FENCED_JSON.search(text)
    if fenced:
        candidates.insert(0, fenced.group(1))
    start, end = text.find("{"), text.rfind("}")
    if 0 <= start < end:
        candidates.append(text[start : end + 1])
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    return None


def response_text(response: Any) -> str:
    return "".join(block.text for block in response.content if block.type == "text")


def run_claude(
    cases_dir: Path,
    out_dir: Path,
    model: str,
    client: MessagesClient | None = None,
    limit: int | None = None,
) -> int:
    """Ask the model to answer each case; return the number of new answers written."""
    if client is None:
        from anthropic import Anthropic

        client = Anthropic()
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    run_file = out_dir / "run.json"
    if not run_file.exists():
        run_info = {
            "model": model,
            "started": datetime.now(UTC).isoformat(timespec="seconds"),
            "generator_version": GENERATOR_VERSION,
            "max_tokens": MAX_TOKENS,
        }
        run_file.write_text(json.dumps(run_info, indent=2) + "\n", encoding="utf-8")

    written = 0
    case_dirs = sorted(p for p in cases_dir.iterdir() if (p / "prompt.md").is_file())
    for case_dir in case_dirs:
        if limit is not None and written >= limit:
            break
        raw_path = raw_dir / f"{case_dir.name}.txt"
        if raw_path.exists():
            continue
        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": build_message(case_dir)}],
        )
        text = response_text(response)
        raw_path.write_text(text, encoding="utf-8")
        parsed = extract_json(text)
        if parsed is not None:
            output = json.dumps(parsed, indent=2, sort_keys=True) + "\n"
            (out_dir / f"{case_dir.name}.json").write_text(output, encoding="utf-8")
        written += 1
    return written
