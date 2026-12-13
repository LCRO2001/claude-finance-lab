"""Command line: build the case set, run a baseline, evaluate a set of outputs.

python -m finlab.weekly_kpi.cli build --out evals/weekly-kpi-pack/synthetic
python -m finlab.weekly_kpi.cli build --set v2 --out evals/weekly-kpi-pack-v2/synthetic
python -m finlab.weekly_kpi.cli baseline oracle --cases ... --out runs/oracle
python -m finlab.weekly_kpi.cli claude --model <model id> --cases ... --out runs/<name>
python -m finlab.weekly_kpi.cli manual-pack --pilot v2 --cases ... --out packs.json
python -m finlab.weekly_kpi.cli manual-import --answers answers.json --out runs/<name>
python -m finlab.weekly_kpi.cli evaluate --cases ... --outputs runs/oracle
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from finlab.weekly_kpi import baselines
from finlab.weekly_kpi.claude_runner import run_claude
from finlab.weekly_kpi.generate import build
from finlab.weekly_kpi.manual import PILOT_CASES, PILOT_CASES_V2, export_packs, import_answers
from finlab.weekly_kpi.score import evaluate, render_report
from finlab.weekly_kpi.v2 import CARELESS, build_v2, read_pack_v2
from finlab.weekly_kpi.v2 import DEFAULT_SEED as DEFAULT_SEED_V2

DEFAULT_CASES = 60
DEFAULT_SEED = 2026


def _case_dirs(cases_dir: Path) -> list[Path]:
    return sorted(p for p in cases_dir.iterdir() if (p / "meta.json").is_file())


def _baseline(kind: str, version: str, workbook: Path, week_end: date) -> dict[str, Any]:
    if version.startswith("2."):
        if kind == "naive":
            raise ValueError("v2 has no naive baseline: use careless")
        return read_pack_v2(workbook, week_end, CARELESS if kind == "careless" else None)
    if kind == "careless":
        raise ValueError("v1 has no careless baseline: use naive")
    return {"oracle": baselines.oracle, "naive": baselines.naive}[kind](workbook, week_end)


def run_baseline(kind: str, cases_dir: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for case_dir in _case_dirs(cases_dir):
        meta = json.loads((case_dir / "meta.json").read_text(encoding="utf-8"))
        week_end = date.fromisoformat(meta["week_end"])
        output = _baseline(kind, meta["generator_version"], case_dir / "input.xlsx", week_end)
        text = json.dumps(output, indent=2, sort_keys=True) + "\n"
        (out_dir / f"{case_dir.name}.json").write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="finlab.weekly_kpi")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="generate the synthetic case set")
    p_build.add_argument("--out", type=Path, required=True)
    p_build.add_argument("--set", choices=("v1", "v2"), default="v1")
    p_build.add_argument("--cases", type=int, default=DEFAULT_CASES)
    p_build.add_argument("--seed", type=int, default=None)

    p_base = sub.add_parser("baseline", help="write the outputs of a non-model baseline")
    p_base.add_argument("kind", choices=("oracle", "naive", "careless"))
    p_base.add_argument("--cases", type=Path, required=True)
    p_base.add_argument("--out", type=Path, required=True)

    p_claude = sub.add_parser("claude", help="answer the cases with Claude (Anthropic API)")
    p_claude.add_argument("--model", required=True)
    p_claude.add_argument("--cases", type=Path, required=True)
    p_claude.add_argument("--out", type=Path, required=True)
    p_claude.add_argument("--limit", type=int, default=None)

    p_pack = sub.add_parser("manual-pack", help="write the pilot messages to paste in a chat")
    p_pack.add_argument("--pilot", choices=("v1", "v2"), default="v1")
    p_pack.add_argument("--cases", type=Path, required=True)
    p_pack.add_argument("--out", type=Path, required=True)

    p_import = sub.add_parser("manual-import", help="import answers collected from a chat")
    p_import.add_argument("--answers", type=Path, required=True)
    p_import.add_argument("--out", type=Path, required=True)
    p_import.add_argument(
        "--cases", type=Path, default=None, help="check each answer's week against its case"
    )

    p_eval = sub.add_parser("evaluate", help="score a folder of outputs (<case_id>.json)")
    p_eval.add_argument("--cases", type=Path, required=True)
    p_eval.add_argument("--outputs", type=Path, required=True)
    p_eval.add_argument("--label", default=None)
    p_eval.add_argument("--present-only", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "build":
        if args.set == "v2":
            manifest = build_v2(args.out, args.cases, args.seed or DEFAULT_SEED_V2)
        else:
            manifest = build(args.out, args.cases, args.seed or DEFAULT_SEED)
        print(f"{len(manifest['cases'])} cases written to {args.out}")
    elif args.command == "baseline":
        run_baseline(args.kind, args.cases, args.out)
        print(f"{args.kind} outputs written to {args.out}")
    elif args.command == "claude":
        written = run_claude(args.cases, args.out, args.model, limit=args.limit)
        print(f"{written} new answers written to {args.out}")
    elif args.command == "manual-pack":
        pilot = PILOT_CASES_V2 if args.pilot == "v2" else PILOT_CASES
        packs = export_packs(args.cases, pilot)
        args.out.write_text(json.dumps(packs, indent=2) + "\n", encoding="utf-8")
        print(f"{len(packs)} messages written to {args.out}")
    elif args.command == "manual-import":
        payload = json.loads(args.answers.read_text(encoding="utf-8"))
        imported = import_answers(payload, args.out, args.cases)
        print(f"{imported} answers imported to {args.out}")
        moves = json.loads((args.out / "run.json").read_text(encoding="utf-8")).get("reassigned")
        if moves:
            print(f"answers pasted under the wrong case, moved by stated week: {moves}")
    else:
        _, summary = evaluate(args.cases, args.outputs, present_only=args.present_only)
        print(render_report(summary, args.label or args.outputs.name))


if __name__ == "__main__":
    main()
