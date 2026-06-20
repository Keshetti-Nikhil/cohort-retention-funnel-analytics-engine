"""End-to-end smoke test for the runner."""

from __future__ import annotations

import json
from pathlib import Path

from cohort.runner import run
from cohort.types import DataSpec


def test_run_writes_summary_and_figures(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "runs" / "latest"
    run(out, DataSpec(n_users=30000))
    assert (out / "summary.json").exists()
    data = json.loads((out / "summary.json").read_text())
    assert len(data["retention_at_ages"]) == 5
    assert len(data["funnel"]) == 3
    figs = list((tmp_path / "results" / "figures").glob("chart_*.png"))
    assert len(figs) == 6


def test_findings_hold_end_to_end(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    summary = run(tmp_path / "r", DataSpec(n_users=40000))
    by_age = {a["age_weeks"]: a for a in summary["retention_at_ages"]}
    assert by_age[8]["mature_only"] > by_age[8]["blended"]  # maturation bias
    convert = next(s for s in summary["funnel"] if s["step"] == "convert")
    assert convert["unordered"] > convert["ordered"]  # unordered over-counts
