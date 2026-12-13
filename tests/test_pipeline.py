from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from finlab.weekly_kpi.controls import render_summary, run_controls, status
from finlab.weekly_kpi.v2 import build_v2

ROOT = Path(__file__).resolve().parents[1]


def _load_run() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "pipeline_run", ROOT / "pipelines/weekly-kpi-pack/run.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def cases_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("v2")
    build_v2(out, cases=12)
    return out


def test_pipeline_reproduces_every_expected_pack(cases_dir: Path, tmp_path: Path) -> None:
    run = _load_run()
    for case_dir in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
        meta = json.loads((case_dir / "meta.json").read_text())
        out = tmp_path / case_dir.name
        config = {"input": case_dir / "input.xlsx", "week_end": meta["week_end"], "output_dir": out}
        result = run.run(config, launched_by="test")
        expected = json.loads((case_dir / "expected.json").read_text())
        assert json.loads((out / "pack.json").read_text()) == expected
        assert result["status"] == ("review" if expected["flags"] else "ready")
        assert (out / "summary.md").read_text().startswith("# Weekly KPI pack")
        assert (out / "runs.md").read_text().count("| test |") == 1


def test_controls_block_an_inconsistent_pack(cases_dir: Path) -> None:
    pack = json.loads((cases_dir / "case_001" / "expected.json").read_text())
    assert status(pack, run_controls(pack)) in {"ready", "review"}
    pack["sites"]["Site A"]["variance_mtd"] += 1
    pack["flags"].append("made_up_flag")
    controls = run_controls(pack)
    assert status(pack, controls) == "blocked"
    failed = {c.name for c in controls if not c.passed}
    assert failed == {"Site A: variance_mtd", "known flags"}
    assert "do not distribute" in render_summary(pack, controls)


def test_controls_reject_a_broken_schema() -> None:
    controls = run_controls({"week": "2026-W01"})
    assert [c.passed for c in controls] == [False]
