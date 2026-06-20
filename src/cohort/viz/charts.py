"""Six charts for the cohort/funnel engine. Palette 'Cohort Plum', unique to this repo."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cohort.types import FunnelStep, RetentionAtAge

_COLORS = ["#3B2C4F", "#6D5A8C", "#9B8AB8", "#C9BBD9", "#E0A458", "#C0473E"]
_BG, _GRID, _ACCENT, _OK = "#F5F2F8", "#DDD5E4", "#C0473E", "#4E8A6B"


def _style() -> None:
    matplotlib.rcParams.update(
        {
            "figure.facecolor": _BG,
            "axes.facecolor": _BG,
            "savefig.facecolor": _BG,
            "axes.edgecolor": _GRID,
            "axes.grid": True,
            "grid.color": _GRID,
            "grid.alpha": 0.6,
            "font.size": 10,
            "axes.titlesize": 13,
        }
    )


def render_all(
    ages: list[RetentionAtAge],
    funnel: list[FunnelStep],
    matrix: list[dict[str, Any]],
    weeks: int,
    out: Path,
) -> None:
    _style()
    out.mkdir(parents=True, exist_ok=True)

    # 1. cohort retention triangle (heatmap): cohort_week x age -> retention.
    max_age = max((int(r["age_weeks"]) for r in matrix), default=1)
    grid = np.full((weeks, max_age + 1), np.nan)
    for r in matrix:
        cw, a = int(r["cohort_week"]), int(r["age_weeks"])
        if a <= max_age:
            grid[cw, a] = float(r["retention"])
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    im = ax.imshow(grid, aspect="auto", cmap="BuPu", vmin=0, vmax=1, origin="upper")
    ax.set(
        xlabel="age (weeks since signup)",
        ylabel="cohort (signup week)",
        title="Cohort retention triangle",
    )
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="retention")
    fig.tight_layout()
    fig.savefig(out / "chart_1.png", dpi=130)
    plt.close(fig)

    # 2. retention curve: mature-only retention by age (the honest decay).
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    xs = [a.age_weeks for a in ages]
    ax.plot(
        xs,
        [a.mature_only for a in ages],
        "o-",
        color=_OK,
        lw=2,
        label="mature cohorts only (honest)",
    )
    ax.plot(
        xs,
        [a.blended for a in ages],
        "s--",
        color=_ACCENT,
        lw=2,
        label="blended over all cohorts (biased)",
    )
    ax.set(xlabel="age (weeks)", ylabel="retention", title="Retention decay: honest vs blended")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "chart_2.png", dpi=130)
    plt.close(fig)

    # 3. maturation bias per age.
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    xs2 = np.arange(len(ages))
    ax.bar(xs2 - 0.2, [a.blended for a in ages], 0.4, label="blended", color=_ACCENT)
    ax.bar(xs2 + 0.2, [a.mature_only for a in ages], 0.4, label="mature only", color=_OK)
    ax.set_xticks(xs2)
    ax.set_xticklabels([f"{a.age_weeks}w" for a in ages])
    ax.set(ylabel="retention", title="Immature cohorts bias blended retention downward")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "chart_3.png", dpi=130)
    plt.close(fig)

    # 4. funnel: ordered vs unordered counts.
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    steps = [f.step for f in funnel]
    xs3 = np.arange(len(steps))
    ax.bar(
        xs3 - 0.2,
        [f.unordered for f in funnel],
        0.4,
        label="unordered (any occurrence)",
        color=_ACCENT,
    )
    ax.bar(
        xs3 + 0.2, [f.ordered for f in funnel], 0.4, label="ordered (in sequence)", color=_COLORS[1]
    )
    ax.set_xticks(xs3)
    ax.set_xticklabels(steps)
    ax.set(ylabel="users", title="Funnel: unordered over-counts conversions")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "chart_4.png", dpi=130)
    plt.close(fig)

    # 5. conversion rate ordered vs unordered (relative to signups).
    sign = funnel[0].ordered
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    conv = funnel[2]
    u = conv.unordered / sign
    o = conv.ordered / sign
    overstate = (conv.unordered / conv.ordered - 1) * 100
    b = ax.bar(["unordered", "ordered"], [u * 100, o * 100], color=[_ACCENT, _OK])
    ax.set(
        ylabel="conversion rate (%)",
        title=f"Convert rate overstated {overstate:.1f}% by unordered counting",
    )
    for bar, v in zip(b, [u * 100, o * 100], strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2, v, f"{v:.2f}%", ha="center", va="bottom", fontsize=9
        )
    fig.tight_layout()
    fig.savefig(out / "chart_5.png", dpi=130)
    plt.close(fig)

    # 6. cohort sizes by signup week.
    sizes = {}
    for r in matrix:
        sizes[int(r["cohort_week"])] = int(r["cohort_size"])
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    weeks_x = sorted(sizes)
    ax.bar(weeks_x, [sizes[w] for w in weeks_x], color=_COLORS[2])
    ax.set(
        xlabel="cohort (signup week)", ylabel="signups", title="Cohort sizes (growing over time)"
    )
    fig.tight_layout()
    fig.savefig(out / "chart_6.png", dpi=130)
    plt.close(fig)
