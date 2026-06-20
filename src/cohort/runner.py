"""Orchestration: generate events, run the SQL analytics, summarize, chart."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cohort.bench import analytics
from cohort.data.generate import generate
from cohort.types import DataSpec

AGES = [1, 2, 4, 8, 12]


def run(out_dir: Path, spec: DataSpec) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    events = generate(spec)
    con = analytics.connect(events)
    try:
        matrix = analytics.retention_matrix(con)
        ages = analytics.retention_at_ages(con, AGES)
        steps = analytics.funnel(con)
    finally:
        con.close()

    summary: dict[str, Any] = {
        "spec": spec.model_dump(),
        "n_events": events.n,
        "retention_at_ages": [a.model_dump() for a in ages],
        "funnel": [s.model_dump() for s in steps],
        "retention_matrix": matrix,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))

    from cohort.viz.charts import render_all

    render_all(ages, steps, matrix, spec.weeks, Path("results/figures"))
    return summary
