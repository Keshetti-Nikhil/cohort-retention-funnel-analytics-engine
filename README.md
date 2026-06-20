# cohort-retention-funnel-analytics-engine

[![CI](https://github.com/Keshetti-Nikhil/cohort-retention-funnel-analytics-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/Keshetti-Nikhil/cohort-retention-funnel-analytics-engine/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000.svg)](https://duckdb.org/)
[![mypy strict](https://img.shields.io/badge/mypy-strict-2a6db2.svg)](https://mypy-lang.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A **SQL + Python** cohort-retention and funnel engine over **1.2M events** (260k users,
20 weekly cohorts). The analytics are DuckDB SQL — a cohort retention triangle, blended-vs-
mature retention, and an ordered-vs-unordered funnel — wrapped in a small Python runner that
generates the events and renders the charts.

> **Headline finding — two everyday analytics defaults quietly report the wrong number.**
> A blended "8-week retention" averaged across *all* cohorts reads **8.6%**, but the honest
> figure — averaged only over cohorts that have actually been observed for eight weeks —
> is **15.3%**. The blended number is **44% too low** (off by 1.8×) because recent cohorts
> are censored, not churned: they simply haven't existed for eight weeks, and counting their
> absent week-8 activity as zero drags the average down. Separately, a funnel that counts
> conversions *anywhere* reports **51,362**, but a strictly time-ordered funnel
> (signup → activate → convert) counts **47,033** — the unordered version **overstates
> conversions by 9.2%** by including users who converted without ever activating.

## Retention: blended (biased) vs mature-only (honest)

| Cohort age | Blended (all cohorts) | Mature only (observed) | Bias |
|---|---|---|---|
| 1 week | 0.752 | 0.752 | +0.000 |
| 2 weeks | 0.559 | 0.600 | +0.041 |
| 4 weeks | 0.305 | 0.381 | +0.076 |
| **8 weeks** | **0.086** | **0.153** | **+0.067** |
| 12 weeks | 0.022 | 0.061 | +0.040 |

*At one week every cohort is observed, so there is no bias; the gap grows with age because
more cohorts are too young to have reached it. Report retention only over cohorts old enough
to have been observed at that age.*

## Funnel: unordered vs ordered

| Step | Unordered (any occurrence) | Ordered (in sequence) |
|---|---|---|
| signup | 260,000 | 260,000 |
| activate | 160,601 | 160,601 |
| **convert** | **51,362** | **47,033** |

*The 4,329-user gap is people with a `convert` event but no preceding `activate` — a skipped
or out-of-order step. An unordered `count(distinct user)` per step silently includes them.*

## Why each number is wrong

- **Cohort maturation (the triangle trap).** Retention is naturally reported as a triangle:
  cohort × age. The triangle is *lower-right-empty* — a cohort that signed up three weeks
  before the data ends has no week-8 cell yet. Averaging a fixed-age column down the whole
  triangle mixes real retention with structurally-missing cells, and the missing cells read
  as zero. The fix is to average each age only over the cohorts whose `observed_weeks ≥ age`.
- **Funnel ordering.** A funnel step is not "did the user ever do X"; it is "did the user do
  X *after* the previous step". Counting occurrences ignores order, so a user who converted
  without activating (a logging quirk, a back-channel purchase, a bug) is counted as a
  conversion the funnel never actually produced. Enforcing `signup ≤ activate ≤ convert` by
  timestamp removes them.

## Architecture

```mermaid
flowchart LR
    G[generate 1.2M events: cohorts + funnel + censoring] --> D[(DuckDB: events)]
    D --> R[retention triangle SQL]
    D --> A[blended vs mature SQL]
    D --> F[ordered vs unordered funnel SQL]
    R & A & F --> J[runs/latest/summary.json]
    R & A & F --> C[results/figures/*.png]
```

## Charts

| | |
|---|---|
| ![retention triangle](results/figures/chart_1.png) | ![decay honest vs blended](results/figures/chart_2.png) |
| ![maturation bias](results/figures/chart_3.png) | ![funnel counts](results/figures/chart_4.png) |
| ![conversion rate](results/figures/chart_5.png) | ![cohort sizes](results/figures/chart_6.png) |

## Test pyramid

- `test_generate.py` — one signup per user, determinism, events within the horizon, skip-step converters exist, later cohorts larger
- `test_analytics.py` — retention decreases with age, **blended understates mature at older ages**, no bias at age 1, **unordered funnel over-counts conversions**, funnel monotone, matrix shape
- `test_runner.py` — end-to-end summary + 6 figures, both findings hold

13 tests, `mypy --strict` clean, `ruff` clean.

## Quickstart

```bash
make install        # uv sync --extra dev
make bench          # 1.2M events -> runs/latest/summary.json + results/figures/*.png
make bench-fast     # 40k users
make test           # 13 tests
```

Deterministic (seeded) generation; the analytics are plain DuckDB SQL in
`src/cohort/bench/analytics.py`, runnable against any warehouse.

## Report

A deep write-up — the cohort triangle and censoring, why blended retention is biased, the
funnel-ordering correction, and the SQL behind each — is at
[`docs/research_report.pdf`](docs/research_report.pdf).

## License

MIT
