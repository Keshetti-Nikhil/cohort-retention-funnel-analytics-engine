"""Deterministic generator of a signup + activity event stream with cohorts and a funnel.

Each user signs up in some week (their cohort), then returns on later weeks with a
decaying probability until they churn -- the retention signal. A funnel runs
signup -> activate -> convert. Two realities are built in on purpose:

  - the observation window ends at a fixed horizon, so recent cohorts are only observed
    for a few weeks (their later-week retention is censored, not zero); and
  - a small fraction of users convert WITHOUT activating first (a skipped/out-of-order
    step), so an unordered funnel over-counts conversions a strict ordered funnel rejects.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from cohort.types import DataSpec


@dataclass
class Events:
    user_id: np.ndarray
    event_type: np.ndarray  # signup | activate | convert | active
    event_day: np.ndarray  # integer day index from study start
    cohort_week: np.ndarray  # signup week

    @property
    def n(self) -> int:
        return int(self.user_id.shape[0])

    def as_columns(self) -> dict[str, np.ndarray]:
        return {
            "user_id": self.user_id,
            "event_type": self.event_type,
            "event_day": self.event_day,
            "cohort_week": self.cohort_week,
        }


def generate(spec: DataSpec) -> Events:
    rng = np.random.default_rng(spec.seed)
    horizon = spec.weeks * 7
    uid: list[int] = []
    etype: list[str] = []
    eday: list[int] = []
    cweek: list[int] = []

    # cohorts grow over time (linear ramp), so later weeks have more signups.
    week_weights = np.linspace(1.0, 2.2, spec.weeks)
    week_weights /= week_weights.sum()
    cohorts = rng.choice(spec.weeks, size=spec.n_users, p=week_weights)

    for u in range(spec.n_users):
        cw = int(cohorts[u])
        signup_day = cw * 7 + int(rng.integers(0, 7))
        uid.append(u)
        etype.append("signup")
        eday.append(signup_day)
        cweek.append(cw)

        activated = rng.random() < spec.activate_frac
        activate_day = signup_day + int(rng.integers(0, 3))
        if activated and activate_day <= horizon:
            uid.append(u)
            etype.append("activate")
            eday.append(activate_day)
            cweek.append(cw)

        # weekly retention: alive until a geometric churn; emit 'active' each surviving week.
        alive = True
        k = 1
        while alive:
            wk_day = signup_day + k * 7
            if wk_day > horizon:
                break  # censored: not yet observed, NOT a churn
            if rng.random() < spec.weekly_retention:
                active_day = wk_day + int(rng.integers(0, 7))
                if active_day <= horizon:  # only emit events actually observed in-window
                    uid.append(u)
                    etype.append("active")
                    eday.append(active_day)
                    cweek.append(cw)
                k += 1
            else:
                alive = False

        # conversion: normally only activated users convert...
        if activated and rng.random() < spec.convert_frac:
            cday = activate_day + int(rng.integers(1, 30))
            if cday <= horizon:
                uid.append(u)
                etype.append("convert")
                eday.append(cday)
                cweek.append(cw)
        # ...but a few users convert without activating (skipped step / dirty data).
        elif (not activated) and rng.random() < spec.skip_convert_frac:
            cday = signup_day + int(rng.integers(1, 30))
            if cday <= horizon:
                uid.append(u)
                etype.append("convert")
                eday.append(cday)
                cweek.append(cw)

    return Events(
        user_id=np.array(uid, dtype=np.int64),
        event_type=np.array(etype, dtype=object),
        event_day=np.array(eday, dtype=np.int64),
        cohort_week=np.array(cweek, dtype=np.int64),
    )
