"""Weekly KPI pack pipeline: extraction, processing, controls, distribution.

The model reasons, Python computes: every amount in the pack comes from the reader in
`finlab.weekly_kpi.v2`, never from a language model. Claude's part (the commentary) starts
from the summary this script writes, and a controller signs off before anything is sent.

    python pipelines/weekly-kpi-pack/run.py --config pipelines/weekly-kpi-pack/config.yaml
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import yaml

from finlab.weekly_kpi.controls import render_summary, run_controls, status
from finlab.weekly_kpi.v2 import read_pack_v2


def load_config(path: Path) -> dict[str, Any]:
    config: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    for key in ("input", "week_end", "output_dir"):
        if key not in config:
            raise ValueError(f"config is missing '{key}'")
    return config


def run(config: dict[str, Any], launched_by: str = "manual") -> dict[str, Any]:
    started = time.perf_counter()
    workbook = Path(config["input"])
    week_end = date.fromisoformat(str(config["week_end"]))
    out_dir = Path(config["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    pack = read_pack_v2(workbook, week_end)  # extraction and processing
    controls = run_controls(pack)  # controls
    state = status(pack, controls)
    (out_dir / "pack.json").write_text(json.dumps(pack, indent=2) + "\n", encoding="utf-8")
    (out_dir / "summary.md").write_text(render_summary(pack, controls), encoding="utf-8")

    duration = time.perf_counter() - started
    entry = (
        f"| {datetime.now(UTC).date().isoformat()} | {launched_by} "
        f"| {week_end.isoformat()}, {config.get('entity', 'all sites')} | none (no model call) "
        f"| {config.get('skill_version', '-')} | {duration:.1f} s | 0 | {state} |\n"
    )
    log = out_dir / "runs.md"
    if not log.exists():
        log.write_text(
            "| Date | Launched by | Data | Model | Skill version | Duration | Manual fixes "
            "| Status |\n|---|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    with log.open("a", encoding="utf-8") as handle:
        handle.write(entry)
    return {"status": state, "pack": pack, "controls": [c.__dict__ for c in controls]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--input", help="override the workbook path")
    parser.add_argument("--week-end", help="override the week end (YYYY-MM-DD)")
    parser.add_argument("--output-dir", help="override the output folder")
    parser.add_argument("--launched-by", default="manual")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    for key in ("input", "week_end", "output_dir"):
        override = getattr(args, key)
        if override:
            config[key] = override
    result = run(config, args.launched_by)
    print(f"status: {result['status']}")
    return 1 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
