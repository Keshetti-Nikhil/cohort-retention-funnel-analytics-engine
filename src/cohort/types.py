"""Typed specs and results for the cohort-retention / funnel engine."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DataSpec(BaseModel):
    n_users: int = Field(default=260_000, ge=100)
    weeks: int = Field(default=20, ge=4)  # study horizon in weeks
    activate_frac: float = Field(default=0.62, ge=0.0, le=1.0)
    convert_frac: float = Field(default=0.34, ge=0.0, le=1.0)  # P(convert | activated)
    skip_convert_frac: float = Field(default=0.05, ge=0.0, le=1.0)  # convert without activating
    weekly_retention: float = Field(default=0.80, ge=0.0, le=1.0)  # weekly survival probability
    seed: int = Field(default=20617)


class RetentionAtAge(BaseModel):
    age_weeks: int
    blended: float  # average over ALL cohorts (immature ones drag it down) -- the biased number
    mature_only: float  # average over cohorts fully observed at this age -- the honest number
    bias: float  # mature_only - blended


class FunnelStep(BaseModel):
    step: str
    unordered: int  # users who ever did this step (ignores order)
    ordered: int  # users who did every prior step before it, in time order
