"""The cohort-retention and funnel analytics, expressed in SQL over DuckDB."""

from __future__ import annotations

from typing import Any

import duckdb

from cohort.data.generate import Events
from cohort.types import FunnelStep, RetentionAtAge

# Per (cohort, age) retention, with each cohort's observed maturity in weeks.
_MATRIX_SQL = """
with signups as (
    select user_id, cohort_week, event_day as signup_day
    from events where event_type = 'signup'
),
horizon as (select max(event_day) // 7 as max_week from events),
activity as (
    select s.cohort_week, s.user_id,
           cast(floor((e.event_day - s.signup_day) / 7.0) as int) as age_weeks
    from events e join signups s using (user_id)
    where e.event_type = 'active' and e.event_day > s.signup_day
),
cohort_size as (select cohort_week, count(*) as n from signups group by 1),
retained as (
    select cohort_week, age_weeks, count(distinct user_id) as retained
    from activity group by 1, 2
)
select c.cohort_week, r.age_weeks, r.retained, c.n as cohort_size,
       r.retained::double / c.n as retention,
       (select max_week from horizon) - c.cohort_week as observed_weeks
from cohort_size c join retained r using (cohort_week)
order by c.cohort_week, r.age_weeks
"""

# Blended (all cohorts, immature ones contribute 0) vs mature-only retention at one age.
_AGE_SQL = """
with signups as (
    select user_id, cohort_week, event_day as signup_day from events where event_type = 'signup'
),
horizon as (select max(event_day) // 7 as max_week from events),
cohort_size as (select cohort_week, count(*) as n from signups group by 1),
retained as (
    select s.cohort_week, count(distinct e.user_id) as retained
    from events e join signups s using (user_id)
    where e.event_type = 'active'
      and cast(floor((e.event_day - s.signup_day) / 7.0) as int) = {age}
    group by 1
)
select
    sum(coalesce(r.retained, 0))::double / sum(c.n) as blended,
    sum(case when (select max_week from horizon) - c.cohort_week >= {age}
             then coalesce(r.retained, 0) else 0 end)::double
      / nullif(sum(case when (select max_week from horizon) - c.cohort_week >= {age}
                        then c.n else 0 end), 0) as mature_only
from cohort_size c left join retained r using (cohort_week)
"""

# Funnel: unordered counts any occurrence; ordered requires signup < activate < convert.
_FUNNEL_SQL = """
with fs as (select user_id, min(event_day) as d from events where event_type = 'signup' group by 1),
fa as (select user_id, min(event_day) as d from events where event_type = 'activate' group by 1),
fc as (select user_id, min(event_day) as d from events where event_type = 'convert' group by 1)
select
    (select count(*) from fs) as signup_unordered,
    (select count(*) from fs) as signup_ordered,
    (select count(*) from fa) as activate_unordered,
    (select count(*) from fa a join fs s using (user_id) where a.d >= s.d) as activate_ordered,
    (select count(*) from fc) as convert_unordered,
    (select count(*) from fc c join fa a using (user_id) join fs s using (user_id)
        where s.d <= a.d and a.d <= c.d) as convert_ordered
"""


def connect(events: Events) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    ev = events.as_columns()  # noqa: F841 -- referenced by DuckDB replacement scan
    con.execute("create table events as select * from ev")
    return con


def retention_matrix(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    rel = con.sql(_MATRIX_SQL)
    cols = [d[0] for d in rel.description]
    return [dict(zip(cols, row, strict=True)) for row in rel.fetchall()]


def retention_at_ages(con: duckdb.DuckDBPyConnection, ages: list[int]) -> list[RetentionAtAge]:
    out: list[RetentionAtAge] = []
    for a in ages:
        row = con.sql(_AGE_SQL.format(age=a)).fetchone()
        assert row is not None
        blended = float(row[0] or 0.0)
        mature = float(row[1] or 0.0)
        out.append(
            RetentionAtAge(age_weeks=a, blended=blended, mature_only=mature, bias=mature - blended)
        )
    return out


def funnel(con: duckdb.DuckDBPyConnection) -> list[FunnelStep]:
    row = con.sql(_FUNNEL_SQL).fetchone()
    assert row is not None
    return [
        FunnelStep(step="signup", unordered=int(row[0]), ordered=int(row[1])),
        FunnelStep(step="activate", unordered=int(row[2]), ordered=int(row[3])),
        FunnelStep(step="convert", unordered=int(row[4]), ordered=int(row[5])),
    ]
