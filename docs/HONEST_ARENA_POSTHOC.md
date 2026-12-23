# Honest Arena — post hoc supplementary metrics

This file lists metrics that were added to Honest Arena **after** interim results had been seen. They are not
amendments: section 12 of the frozen pre-registration ([HONEST_ARENA_PREREG.md](HONEST_ARENA_PREREG.md), v1.0)
allows amendments only before affected data is seen. Nothing here changes the pre-registration, its
[amendments](HONEST_ARENA_AMENDMENTS.md) or any number defined there. The commit that adds an entry is its date
of record.

## Entry 1 — beta-adjusted daily alpha vs C

- **Date:** 2026-12-23.
- **Status:** post hoc, not an amendment. It never decides the verdict. The verdict stays exactly as in section 9 of the
  pre-registration: the 95% interval of A's daily alpha vs C (A − C).
- **What:** for A, and separately for D, over the days it has in common with C:

  `beta-adjusted daily alpha = mean(A) − beta × mean(C)`

  A, C and D are daily returns. Beta is the one already reported (`beta` in `arena/metrics.py`): the covariance
  of the participant's and C's daily returns divided by the variance of C's. Cash earns 0, as in section 6, so
  no interest term is needed.
- **Interval:** 95%, from the same weekly block bootstrap as the primary metric: ISO calendar weeks resampled
  whole with replacement, 10,000 resamples, seed 20270226, bounds taken as order statistics. The resampled
  units are (A, C) pairs of daily returns, or (D, C) pairs for D, and beta is re-estimated in every resample.
  Beta does not exist in a resample where C's return never varies; such a resample is drawn again.
- **Why:** the primary metric is A − C and is not beta-adjusted. A holds part of its money in cash. In a falling
  market that cash alone shows up as positive alpha, and in a rising market as negative alpha, whatever A
  picked. The same holds for D. This metric removes the part explained by average market exposure.
- **Data seen before this was defined:** the weekly reports of 7, 14 and 21 December 2026, which cover sessions
  through 11 December 2026 and show each participant's alpha vs C, beta and total return.
- **A rough version was already published before this definition was written.** On 21 December 2026 the Substack
  post [Honest Arena, week 4](https://papertraillab.substack.com/p/honest-arena-week-4-the-ai-agent) compared
  each participant's total return over the first 13 sessions with beta × C's total return. The difference was
  about **+0.6 percentage points for A** and **−1.4 percentage points for D**. The size and direction of the
  effect so far were therefore known when this entry was written. What was fixed before computing is only the
  exact daily formula and its interval.
- **Reporting:** in every weekly report published after this entry and in the final report, whatever it
  shows. It is printed in its own block under the main table, labelled "Post hoc, not part of the verdict".
  Reports already published are not changed.
- **Too little data:** as in Amendment 1, the readable weekly report prints the values only with at least 10
  sessions in at least 2 ISO calendar weeks, and "n/a" otherwise. The JSON report always keeps the raw values,
  with a `valid` flag.
- **Limits:** beta is an average over the period. If a participant's market exposure changes from day to day,
  the metric mixes stock choice with market timing. It is estimated from the same 60 days as the primary
  metric, so it is no more precise evidence than the primary metric is.
