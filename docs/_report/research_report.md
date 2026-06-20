---
title: "The Triangle Lies Below the Diagonal: A 1.2M-Event Cohort & Funnel Engine"
subtitle: "Why blended retention is biased low and unordered funnels over-count"
author: "Nikhil Keshetti"
date: "2025-07-09"
---

# 1. The premise

Cohort retention and conversion funnels are the two charts every product team lives by, and
both have a default computation that is quietly wrong. Retention reported as a single blended
number mixes mature cohorts with ones too young to have been observed, biasing it downward;
funnels counted by occurrence rather than by order over-count conversions that never followed
the funnel. This engine builds 1.2M events across 260,000 users and 20 weekly cohorts in
DuckDB and quantifies both errors against their honest counterparts.

# 2. The event model

The generator gives each user a signup week (cohorts grow over time, as real products do), a
funnel — signup, then activate with probability 0.62, then convert with probability 0.34 given
activation — and a weekly retention process: the user returns each week with survival
probability 0.80 until they churn. Two structural facts are built in. First, the observation
window ends at a fixed horizon, so a user who signs up in week 18 can be observed for at most
two weeks; their week-8 retention is *censored*, not zero. Second, a small fraction of users
emit a convert event without ever activating — a skipped or out-of-order step — so an unordered
funnel has something to over-count. `test_generate.py` verifies both: events stay within the
horizon and skip-step converters exist.

# 3. Retention is a triangle, not a column

Retention data is naturally a triangle indexed by cohort (signup week) and age (weeks since
signup). The cells below the diagonal are structurally empty: a cohort that signed up three
weeks before the data ends has no week-8 cell because week 8 has not happened for it. The
naive blended retention at age *a* averages the age-*a* column down the whole triangle,
treating those empty cells as zeros.

| Cohort age | Blended | Mature only | Bias |
|---|---|---|---|
| 1 week | 0.752 | 0.752 | +0.000 |
| 2 weeks | 0.559 | 0.600 | +0.041 |
| 4 weeks | 0.305 | 0.381 | +0.076 |
| 8 weeks | 0.086 | 0.153 | +0.067 |
| 12 weeks | 0.022 | 0.061 | +0.040 |

At one week of age every cohort has been observed, so the blended and mature numbers are
identical — there is no bias. As age grows, more cohorts are too young to have reached it, so
more zeros enter the blended average and the gap widens: at eight weeks the blended 8.6%
understates the honest 15.3% by 44%. The correct query averages each age only over cohorts
whose observed maturity (`max_observed_week − cohort_week`) is at least that age. It is one
`where` clause, and it is the difference between a retention number a board can trust and one
that silently punishes you for growing.

![Cohort retention triangle](../../results/figures/chart_1.png){width=49%}
![Decay: honest vs blended](../../results/figures/chart_2.png){width=49%}

![Maturation bias by age](../../results/figures/chart_3.png){width=49%}
![Cohort sizes](../../results/figures/chart_6.png){width=49%}

# 4. The maturation bias grows then shrinks

The bias is not monotonic in age — it peaks in the middle (around four weeks here) and shrinks
at twelve. The reason is two competing effects. As age grows, more cohorts are censored, which
*increases* the share of zeros and the bias. But true retention also decays toward zero with
age, which *shrinks* the absolute gap between "some retention" and "zero". At very old ages the
honest retention is itself small, so even though almost every cohort is censored, the
difference in percentage points is modest. The largest absolute distortion is in the mid-range
ages that teams quote most often — exactly the four-to-eight-week retention figures that drive
activation and onboarding decisions.

# 5. Funnels are about order, not occurrence

A funnel step is a conditional event: the user did X *after* the previous step, not merely that
the user did X at some point. Counting occurrences ignores that condition.

| Step | Unordered | Ordered |
|---|---|---|
| signup | 260,000 | 260,000 |
| activate | 160,601 | 160,601 |
| convert | 51,362 | 47,033 |

The unordered funnel reports 51,362 conversions; the ordered funnel, which requires a user's
signup, activate, and convert timestamps to be non-decreasing, reports 47,033. The 4,329-user
difference is exactly the users who converted without a preceding activate — the skipped-step
population. Unordered counting inflates the conversion rate by 9.2%, and in real data the
inflation is often larger, because back-channel purchases, replayed events, and clock skew all
manufacture out-of-order steps. The ordered query is a chain of self-joins enforcing
`signup ≤ activate ≤ convert`; `test_analytics.py` pins that the ordered convert count is
strictly below the unordered one and that the funnel is monotone.

![Funnel counts](../../results/figures/chart_4.png){width=49%}
![Conversion rate](../../results/figures/chart_5.png){width=49%}

# 6. Why both defaults are seductive

Neither mistake throws an error or looks obviously wrong. The blended retention number is a
clean single figure that trends down as you add cohorts, which reads like honest conservatism
rather than bias. The unordered funnel is the simpler SQL — one `count(distinct user)` per
event type — and it always produces a plausible decreasing funnel. Both are the path of least
resistance in a notebook, and both are wrong in the same direction every time: blended
retention is biased low, unordered funnels are biased high. Knowing the direction is half the
defense.

# 7. Threats to validity

The data is synthetic, so the exact percentages depend on the retention and conversion
parameters and the share of skip-step converters. What is structural is the direction and
mechanism: any retention triangle with growing cohorts and a fixed horizon biases blended
retention downward, and any funnel with out-of-order events over-counts when steps are matched
by occurrence rather than order. Both corrections are warehouse-agnostic SQL; the DuckDB engine
here is a stand-in for any analytics database the same queries would run against.

# 8. Takeaways

1. **Report retention only over observed cohorts.** Filter each age to cohorts mature enough to
   have reached it; the blended number understated true 8-week retention by 44% here.
2. **The maturation bias is worst in the mid-range ages teams quote most.**
3. **Match funnel steps by order, not occurrence.** Enforce non-decreasing timestamps; the
   unordered funnel over-counted conversions by 9.2%.
4. **Both defaults fail silently and in a known direction** — low for retention, high for
   funnels.
