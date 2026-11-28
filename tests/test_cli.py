"""Pruebas de integración end-to-end para la CLI."""

import json
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_CSV = REPO_ROOT / "examples" / "sample.csv"


def run_cli(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    cmd = [sys.executable, "-m", "dataclean.cli", *args]
    return subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=check,
    )


def test_cli_basic_analysis_produces_valid_json():
    result = run_cli(str(SAMPLE_CSV))
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert "source" in report
    assert report["source"].endswith("sample.csv")
    assert "profile" in report
    assert "issues" in report
    assert "plan" in report
    assert "target" in report
    assert "modeling" in report
    assert "advisor" in report
    assert "summary" in report
    assert report["summary"]["issue_count"] >= 0
    assert "model_status" in report["summary"]
    assert "model_winner" in report["summary"]
    # Advisor present with clustering evaluation
    assert "recommendations" in report["advisor"]


def test_cli_with_bootstrap_and_out(tmp_path: Path):
    out_json = tmp_path / "informe.json"
    result = run_cli(
        str(SAMPLE_CSV),
        "--bootstrap-resamples",
        "5",
        "--out",
        str(out_json),
    )
    assert result.returncode == 0
    assert out_json.exists()
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["advisor"] is not None
    # Bootstrap config reflected (n_bootstrap or similar)
    # The advisor should have been called with 5
    assert "source" in report


def test_cli_apply_and_cleaned(tmp_path: Path):
    cleaned_csv = tmp_path / "limpio.csv"
    result = run_cli(
        str(SAMPLE_CSV),
        "--apply",
        "--cleaned",
        str(cleaned_csv),
        "--target",
        "objetivo",
        "--bootstrap-resamples",
        "3",
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert "applied" in report
    assert cleaned_csv.exists()
    cleaned_df_rows = sum(1 for _ in cleaned_csv.open()) - 1  # approx rows
    assert cleaned_df_rows > 0
    assert report["applied"]["quality_delta"] is not None


def test_cli_help():
    result = run_cli("--help", check=False)
    assert result.returncode == 0
    assert "bootstrap-resamples" in result.stdout
    assert "DataClean AI" in result.stdout


def test_cli_invalid_file():
    result = run_cli("nonexistent.csv", check=False)
    assert result.returncode != 0
