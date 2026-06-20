"""Tests for the event generator."""

from __future__ import annotations

import numpy as np

from cohort.data.generate import generate
from cohort.types import DataSpec


def test_columns_and_signup_per_user() -> None:
    e = generate(DataSpec(n_users=2000))
    assert set(np.unique(e.event_type)) <= {"signup", "activate", "convert", "active"}
    # exactly one signup per user.
    signups = (e.event_type == "signup").sum()
    assert signups == 2000


def test_determinism() -> None:
    a = generate(DataSpec(n_users=1500, seed=4))
    b = generate(DataSpec(n_users=1500, seed=4))
    assert a.n == b.n
    assert np.array_equal(a.event_day, b.event_day)


def test_events_within_horizon() -> None:
    spec = DataSpec(n_users=3000, weeks=20)
    e = generate(spec)
    assert e.event_day.max() <= spec.weeks * 7


def test_some_users_convert_without_activating() -> None:
    # the skip-step anomaly that makes an unordered funnel over-count.
    e = generate(DataSpec(n_users=5000, skip_convert_frac=0.1))
    activated = set(e.user_id[e.event_type == "activate"].tolist())
    converters = set(e.user_id[e.event_type == "convert"].tolist())
    assert len(converters - activated) > 0


def test_later_cohorts_are_larger() -> None:
    e = generate(DataSpec(n_users=20000, weeks=20))
    signup_weeks = e.cohort_week[e.event_type == "signup"]
    early = (signup_weeks < 5).sum()
    late = (signup_weeks >= 15).sum()
    assert late > early
