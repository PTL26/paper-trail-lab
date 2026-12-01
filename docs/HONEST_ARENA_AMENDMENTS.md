# Honest Arena — amendments to pre-registration v1.0

The frozen pre-registration ([HONEST_ARENA_PREREG.md](HONEST_ARENA_PREREG.md), v1.0, signed commit
`4e3525c118d4`, SHA-256 `c1a9e5cecfdd6ed556601192e7c1d2b7c9c9cd357bf44826d9e503b2dd8e9529`) is never edited.
Under its section 12, amendments are allowed only before data affected by them is seen, each is committed
with a reason and a date, and results are reported both with and without every amendment. The commit
that adds an amendment to this file is its date of record.

## Amendment 1 — interim presentation of intervals with too little data

- **Date:** proposed 2026-12-01; date of record = the commit that adds this section.
- **Scope:** interim weekly reports only (section 11). The primary metric, the 95% interval used for the
  verdict (section 8: weekly block bootstrap, 10,000 resamples, seed 20270226) and the verdict rules
  (section 9) are unchanged. The final report computes and prints everything exactly as in v1.0.
- **Change:** in an interim weekly report, the 95% interval of daily alpha against C and the share of
  return explained by beta are printed only when the alpha series has at least 10 sessions in at least 2
  ISO calendar weeks (bootstrap blocks); the share is printed only if, in addition, it lies within [0, 1].
  Otherwise the readable report prints "n/a (too few sessions)". The JSON report keeps every raw value and
  adds `bootstrap_blocks`, `valid` and `share_valid`.
- **Reason:** the first report (7 December 2026) covers 3 sessions in a single ISO week. With one block,
  the weekly block bootstrap returns an interval of zero width (lower = mean = upper), and with 3 points
  the share explained by beta can fall far outside [0, 1]. Printed as is, both would look precise when
  they carry no information.
- **Data seen:** none affected. The amendment was written before any scored metrics were computed or
  published; the first weekly report has not run.
- **With and without:** the JSON report carries the values without the amendment (raw interval and
  share); the readable report shows them with it.

Also stated in every weekly report (a description of v1.0 behaviour, not a rule change): decision days
are published only after the session that trades on them has 5 later closes, one session stricter than
the minimum in section 11.
