"""Lockstep bursts built from the transactions the paper prints for its three case cards.

Gaps (seconds) and amounts are the visible spreadsheet rows of Figures 1b, 4b and 5b of
arXiv 2509.15493v2: 13 gaps and 14 amounts per card. A burst has the card's transaction count from
the text, resamples gaps and amounts with replacement, starts at a uniform second of one day, is
redrawn if it would run past midnight, and is cut to whole minutes, the resolution of TabFormer's times.
make_random_burst is the random-timing counterpart used as a secondary check.
"""
import calendar
from dataclasses import dataclass

import numpy as np

from .features import decode_key
from .tabformer import days_since_epoch

DAY_SECONDS = 86_400


@dataclass(frozen=True)
class Template:
    name: str
    paper_card: str
    paper_label: str
    source: str
    n: int
    gaps_s: tuple
    amounts_cents: tuple


TEMPLATES = (
    Template("T1", "93522", "Double Machine-gun", "Figure 1b spreadsheet; 66 transactions (Section 4.1)", 66,
             (809, 453, 105, 45, 101, 1423, 799, 180, 200, 92, 132, 150, 141),
             (42,) + (99,) * 13),
    Template("T2", "6269035", "Penny Hunter", "Figure 4b spreadsheet; 65 transactions (Section 4.2)", 65,
             (23, 11, 19, 11, 22, 39, 17, 19, 13688, 22, 16, 13, 11),
             (200,) * 6 + (176, 150, 150, 100, 250, 258, 250, 100)),
    Template("T3", "5653936", "Bursty Poster", "Figure 5b spreadsheet; 16 transactions (Section 4.3)", 16,
             (1, 1, 2, 1, 0, 1, 2, 1, 1, 1, 1, 0, 1),
             (1692, 100, 1823, 100, 633, 100, 692, 100, 4948, 124, 2153, 2881, 100, 209)),
)
BY_NAME = {t.name: t for t in TEMPLATES}


def make_burst(template, rng, max_draws=10_000, amount_draw="with-replacement"):
    """amount_draw "printed-first" uses each printed amount once, in random order, before resampling the rest."""
    for draws in range(1, max_draws + 1):
        gaps = rng.choice(np.asarray(template.gaps_s, dtype=np.int64), size=template.n - 1, replace=True)
        span = int(gaps.sum())
        if span < DAY_SECONDS:
            break
    else:
        raise RuntimeError(f"{template.name}: no burst fitted in one day after {max_draws} draws")
    start = int(rng.integers(0, DAY_SECONDS - span))
    seconds = start + np.concatenate([[0], np.cumsum(gaps)])
    printed = np.asarray(template.amounts_cents, dtype=np.int64)
    if amount_draw == "with-replacement":
        amounts = rng.choice(printed, size=template.n, replace=True)
    elif amount_draw == "printed-first":
        first = rng.permutation(printed)[:template.n]
        rest = rng.choice(printed, size=template.n - len(first), replace=True)
        amounts = rng.permutation(np.concatenate([first, rest]))
    else:
        raise ValueError(amount_draw)
    return {"minute_of_day": seconds // 60, "amount_cents": amounts, "start_second": start,
            "span_seconds": span, "draws": draws}


def make_random_burst(template, host_amounts_cents, rng, max_draws=10_000):
    """A burst with the template's count and mean gap but random timing and the host's own amounts.

    Gaps are exponential with the mean of the printed gaps, floored to whole seconds; amounts are
    drawn with replacement from the host card-month's charges. Placement and the minute cut follow make_burst.
    """
    host = np.asarray(host_amounts_cents, dtype=np.int64)
    if len(host) == 0:
        raise ValueError("host unit has no charges")
    mean_gap = float(np.mean(template.gaps_s))
    for draws in range(1, max_draws + 1):
        gaps = np.floor(rng.exponential(mean_gap, size=template.n - 1)).astype(np.int64)
        span = int(gaps.sum())
        if span < DAY_SECONDS:
            break
    else:
        raise RuntimeError(f"{template.name}: no random burst fitted in one day after {max_draws} draws")
    start = int(rng.integers(0, DAY_SECONDS - span))
    seconds = start + np.concatenate([[0], np.cumsum(gaps)])
    amounts = rng.choice(host, size=template.n, replace=True)
    return {"minute_of_day": seconds // 60, "amount_cents": amounts, "start_second": start,
            "span_seconds": span, "draws": draws}


def place_on_host(burst, host_key, rng):
    """Put a burst on a uniformly chosen day of a host card-month; returns timestamps and the card-day key."""
    user, card, year, month = (int(v) for v in decode_key(np.int64(host_key), "card-month"))
    day = int(rng.integers(1, calendar.monthrange(year, month)[1] + 1))
    days = days_since_epoch(year, month, day)
    ts = days * 1440 + burst["minute_of_day"]
    card_day_key = (user * 16 + card) * 1_000_000 + days
    return {"ts_min": ts, "amount_cents": burst["amount_cents"], "day": day, "card_day_key": int(card_day_key)}
