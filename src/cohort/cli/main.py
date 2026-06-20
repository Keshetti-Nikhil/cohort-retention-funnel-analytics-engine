"""Typer CLI: ``cohort info`` and ``cohort bench``."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import typer
from rich.console import Console
from rich.table import Table

from cohort.runner import run
from cohort.types import DataSpec

app = typer.Typer(add_completion=False, help="Cohort-retention & funnel analytics engine.")
console = Console()


@app.command()
def info() -> None:
    spec = DataSpec()
    console.print(f"[bold]Users:[/bold] {spec.n_users:,}  weeks: {spec.weeks}")
    console.print(f"activate {spec.activate_frac}  convert {spec.convert_frac}  seed {spec.seed}")


@app.command()
def bench(
    out_dir: Path = typer.Option(Path("runs/latest")),
    n_users: int = typer.Option(260_000),
    seed: int = typer.Option(20617),
) -> None:
    spec = DataSpec(n_users=n_users, seed=seed)
    summary = run(out_dir, spec)
    console.print(f"events = {summary['n_events']:,}")

    rt = Table(title="Retention: blended (biased) vs mature-only (honest)")
    for c in ("age", "blended", "mature only", "bias"):
        rt.add_column(c)
    for a in cast("list[dict[str, Any]]", summary["retention_at_ages"]):
        rt.add_row(
            f"{a['age_weeks']}w",
            f"{a['blended']:.3f}",
            f"{a['mature_only']:.3f}",
            f"{a['bias']:+.3f}",
        )
    console.print(rt)

    ft = Table(title="Funnel: unordered vs ordered")
    for c in ("step", "unordered", "ordered"):
        ft.add_column(c)
    for s in cast("list[dict[str, Any]]", summary["funnel"]):
        ft.add_row(s["step"], f"{s['unordered']:,}", f"{s['ordered']:,}")
    console.print(ft)


if __name__ == "__main__":
    app()
