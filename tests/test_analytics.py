"""Tests for the SQL analytics and the headline findings."""

from __future__ import annotations

import pytest

from cohort.bench import analytics
from cohort.data.generate import generate
from cohort.types import DataSpec


@pytest.fixture(scope="module")
def con():  # type: ignore[no-untyped-def]
    c = analytics.connect(generate(DataSpec(n_users=40000, seed=3)))
    yield c
    c.close()


def test_retention_decreases_with_age(con) -> None:  # type: ignore[no-untyped-def]
    ages = {a.age_weeks: a.mature_only for a in analytics.retention_at_ages(con, [1, 2, 4, 8])}
    assert ages[1] > ages[2] > ages[4] > ages[8]


def test_blended_understates_mature_at_older_ages(con) -> None:  # type: ignore[no-untyped-def]
    # the maturation bias: immature cohorts drag the blended number below the honest one.
    for a in analytics.retention_at_ages(con, [4, 8, 12]):
        assert a.mature_only > a.blended
        assert a.bias > 0


def test_age_one_has_no_bias(con) -> None:  # type: ignore[no-untyped-def]
    # at one week every cohort is observed, so blended == mature.
    a = analytics.retention_at_ages(con, [1])[0]
    assert abs(a.bias) < 1e-9


def test_unordered_funnel_overcounts_conversions(con) -> None:  # type: ignore[no-untyped-def]
    steps = {s.step: s for s in analytics.funnel(con)}
    assert steps["convert"].unordered > steps["convert"].ordered
    assert steps["signup"].unordered == steps["signup"].ordered


def test_funnel_is_monotone_non_increasing(con) -> None:  # type: ignore[no-untyped-def]
    steps = analytics.funnel(con)
    ordered_counts = [s.ordered for s in steps]
    assert ordered_counts[0] >= ordered_counts[1] >= ordered_counts[2]


def test_retention_matrix_has_cohort_and_age(con) -> None:  # type: ignore[no-untyped-def]
    m = analytics.retention_matrix(con)
    assert len(m) > 0
    assert {"cohort_week", "age_weeks", "retention", "observed_weeks"} <= set(m[0].keys())
