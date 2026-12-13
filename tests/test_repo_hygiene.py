"""Repository guardrails: no secret and no real data file may be committed."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SECRET_SUFFIXES = {".pem", ".key", ".p12"}
DATA_SUFFIXES = {".xlsx", ".xlsm", ".xls", ".pdf", ".eml", ".csv"}
SYNTHETIC_DIR = "synthetic"

CREDENTIAL_PATTERNS = (
    re.compile(r'"type"\s*:\s*"service_account"'),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),
)


def tracked_files() -> list[Path]:
    """List the files tracked by git, as paths relative to the repository root."""
    result = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [Path(line) for line in result.stdout.splitlines() if line]


def is_env_file(path: Path) -> bool:
    return path.name.startswith(".env") and path.name != ".env.example"


def test_no_secret_files() -> None:
    offenders = [
        str(p) for p in tracked_files() if p.suffix.lower() in SECRET_SUFFIXES or is_env_file(p)
    ]
    assert not offenders, f"Secret files committed: {offenders}"


def test_data_files_are_synthetic() -> None:
    offenders = [
        str(p)
        for p in tracked_files()
        if p.suffix.lower() in DATA_SUFFIXES and SYNTHETIC_DIR not in p.parts
    ]
    assert not offenders, f"Data files outside a synthetic/ folder: {offenders}"


def test_no_credentials_in_content() -> None:
    offenders: list[str] = []
    for path in tracked_files():
        try:
            text = (ROOT / path).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        if any(pattern.search(text) for pattern in CREDENTIAL_PATTERNS):
            offenders.append(str(path))
    assert not offenders, f"Credentials found in: {offenders}"
