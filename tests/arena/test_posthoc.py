"""Post hoc entry 1 (docs/HONEST_ARENA_POSTHOC.md): beta-adjusted daily alpha vs C. Supplementary only: it
never decides the verdict, and every number and field that existed before it stays byte-identical.
All data here is synthetic."""

import json
import math
import random
from datetime import date
from pathlib import Path

import pytest

from arena import publish as pub
from arena.calendar import sessions_between
from arena.metrics import (_mean, alpha_series, beta, beta_adjusted_alpha, beta_adjusted_alpha_ci,
                           block_bootstrap_ci, daily_returns)
from tests.arena.test_publish import fake_fetch, scored  # noqa: F401  (fixture)

GOLDEN = Path(__file__).parent / "golden"
DOCS = Path(pub.__file__).parents[1] / "docs"
DAYS = sessions_between(date(2026, 11, 24), date(2027, 2, 22))  # the 60 scored sessions
SEED = 20270226


def _c(drift, seed=5):
    rng = random.Random(seed)
    return {d: drift + rng.gauss(0, 0.012) for d in DAYS}


# --- the definition ---

@pytest.mark.parametrize("drift", [-0.006, 0.006])
def test_60_percent_c_and_40_percent_cash_has_zero_adjusted_alpha(drift):
    c = _c(drift)
    a = {d: 0.6 * r for d, r in c.items()}  # cash earns 0
    plain = _mean(alpha_series(a, c).values())
    assert abs(plain) > 1e-3 and (plain > 0) == (drift < 0)  # A - C: cash looks like skill, sign set by the market
    m, lo, hi = beta_adjusted_alpha_ci(a, c, resamples=2_000, seed=SEED)
    assert beta(a, c) == pytest.approx(0.6)
    for x in (m, lo, hi):
        assert x == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize("drift", [-0.003, 0.003])
def test_unrebalanced_60_40_is_still_close_to_zero(drift):
    # bought once and left alone, so the cash share drifts with the market: near 0, not exactly 0
    c, level, nav = _c(drift), 1.0, {}
    for d in DAYS:
        level *= 1 + c[d]
        nav[d] = 40_000 + 60_000 * level
    a = daily_returns(nav, start=100_000)
    plain = _mean(alpha_series(a, c).values())
    adj = beta_adjusted_alpha(a, c)
    assert abs(adj) < 2e-4 and abs(adj) < abs(plain) / 5


def test_real_alpha_on_top_of_a_cash_position_is_recovered():
    c = _c(-0.002)
    a = {d: 0.6 * r + 0.001 for d, r in c.items()}
    for x in beta_adjusted_alpha_ci(a, c, resamples=1_000, seed=SEED):
        assert x == pytest.approx(0.001)


def test_bootstrap_resamples_week_pairs_and_reestimates_beta():
    rng = random.Random(8)
    c = _c(-0.002)
    a = {d: 0.6 * r + rng.gauss(0, 0.004) for d, r in c.items()}
    got = beta_adjusted_alpha_ci(a, c, resamples=1_000, seed=SEED)
    assert got == beta_adjusted_alpha_ci(a, c, resamples=1_000, seed=SEED)

    # an independent reference: whole ISO weeks of (A, C) pairs, OLS intercept refitted in every resample
    weeks = {}
    for d in DAYS:
        weeks.setdefault(d.isocalendar()[:2], []).append((a[d], c[d]))
    blocks, draw = [weeks[k] for k in sorted(weeks)], random.Random(SEED)

    def intercept(pairs, b=None):
        n = len(pairs)
        ma, mc = sum(p[0] for p in pairs) / n, sum(p[1] for p in pairs) / n
        if b is None:
            b = (sum((x - ma) * (y - mc) for x, y in pairs) / sum((y - mc) ** 2 for _, y in pairs))
        return ma - b * mc

    samples = [[p for _ in blocks for p in draw.choice(blocks)] for _ in range(1_000)]
    ref = sorted(intercept(s) for s in samples)
    assert got == pytest.approx((intercept(list(zip(a.values(), c.values()))), ref[25], ref[974]), abs=1e-12)
    fixed = sorted(intercept(s, beta(a, c)) for s in samples)
    assert abs(fixed[25] - got[1]) > 1e-9  # holding beta fixed would give a different interval


def test_undefined_without_variation_in_c():
    d1, d2 = DAYS[:2]
    assert math.isnan(beta_adjusted_alpha({d1: 0.01, d2: 0.02}, {d1: 0.1, d2: 0.1}))
    assert all(math.isnan(x) for x in beta_adjusted_alpha_ci({d1: 0.01, d2: 0.02}, {d1: 0.1, d2: 0.1}, resamples=5))


def test_resamples_without_variation_in_c_are_redrawn():
    # two one-day weeks: half of all draws repeat the same day, where beta does not exist
    a, c = {DAYS[2]: 0.01, DAYS[3]: 0.03}, {DAYS[2]: 0.01, DAYS[3]: 0.02}
    assert DAYS[2].isocalendar()[:2] != DAYS[3].isocalendar()[:2]
    for x in beta_adjusted_alpha_ci(a, c, resamples=200, seed=1):
        assert x == pytest.approx(-0.01)


# --- the weekly report ---

def _publish(scored, as_of):
    root, secret, commit = scored
    return pub.publish(root, date.fromisoformat(as_of), secret, fetch=fake_fetch, commit_times=lambda r, d: commit)


@pytest.mark.parametrize("as_of", ["2026-12-14", "2026-12-22"])  # too little data / enough data
def test_everything_outside_the_post_hoc_block_is_byte_identical(scored, as_of):  # noqa: F811
    path = _publish(scored, as_of)
    old = GOLDEN / f"weekly_before_posthoc_{as_of}.json"  # written by the publisher before the block existed
    rep = json.loads(path.read_text())
    block = "\n".join(pub.render_post_hoc(rep["post_hoc"])) + "\n"
    md = path.with_suffix(".md").read_text()
    assert md.count(block) == 1
    assert md.replace(block, "").encode() == old.with_suffix(".md").read_bytes()
    del rep["post_hoc"]
    assert (json.dumps(rep, indent=2, sort_keys=True) + "\n").encode() == old.read_bytes()


def test_block_sits_under_the_main_table_and_is_labelled(scored):  # noqa: F811
    path = _publish(scored, "2026-12-22")
    rep, md = json.loads(path.read_text()), path.with_suffix(".md").read_text()
    ph = rep["post_hoc"]
    assert ph["label"] == "Post hoc, not part of the verdict" and ph["label"] in md
    assert md.index("| Mean daily alpha vs S&P 500") < md.index(ph["label"]) < md.index("Reliability:")
    assert "HONEST_ARENA_POSTHOC.md" in md and ph["definition"] == "docs/HONEST_ARENA_POSTHOC.md"
    for k in ("A", "D"):
        v = ph["beta_adjusted_alpha_vs_C"][k]
        assert v["valid"] is rep[k]["vs_C"]["valid"] is True
        assert v["ci95_lo"] <= v["mean_daily"] <= v["ci95_hi"]
        assert f"{pub._pct(v['ci95_lo'])} to {pub._pct(v['ci95_hi'])}" in md


def test_too_little_data_prints_na_and_json_keeps_raw_values(scored):  # noqa: F811
    path = _publish(scored, "2026-12-14")
    ph = json.loads(path.read_text())["post_hoc"]
    assert all(v["valid"] is False and v["mean_daily"] is not None
               for v in ph["beta_adjusted_alpha_vs_C"].values())
    block = "\n".join(pub.render_post_hoc(ph))
    assert block.count("n/a") == 4 and "%" not in block.replace("95%", "")


# --- the definition file ---

def test_posthoc_file_states_what_was_seen_and_that_it_never_decides():
    text = " ".join((DOCS / "HONEST_ARENA_POSTHOC.md").read_text().split())
    for s in ("## Entry 1", "2026-12-23", "not an amendment", "7, 14 and 21 December 2026", "20270226",
              "10,000 resamples", "never decides the verdict", "whatever it shows", "+0.6 percentage points for A",
              "−1.4 percentage points for D", "21 December 2026", "honest-arena-week-4-the-ai-agent",
              "only the exact daily formula and its interval"):
        assert s in text, s


def test_the_seed_and_resamples_match_the_definition():
    cfg = json.loads((Path(pub.__file__).parent / "config.json").read_text())
    assert cfg["bootstrap_seed"] == SEED
    c = _c(0.001)
    a = {d: 0.5 * r + (0.001 if d.day % 2 else -0.001) for d, r in c.items()}
    v = pub._beta_adjusted_vs_c(a, c, SEED)
    assert (v["mean_daily"], v["ci95_lo"], v["ci95_hi"]) == beta_adjusted_alpha_ci(a, c, resamples=10_000, seed=SEED)
    assert v["days"] == 60 and v["bootstrap_blocks"] == pub._vs_c(a, c, SEED)["bootstrap_blocks"]


def test_primary_interval_is_unchanged_by_the_new_code():
    c = _c(0.001)
    a = {d: 0.5 * r for d, r in c.items()}
    before = block_bootstrap_ci(alpha_series(a, c), seed=SEED)
    beta_adjusted_alpha_ci(a, c, resamples=50, seed=SEED)
    assert block_bootstrap_ci(alpha_series(a, c), seed=SEED) == before
