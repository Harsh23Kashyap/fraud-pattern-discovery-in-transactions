"""FRAUDGUESS-D's four features (Section 3.3 of the paper), per card-month or per card-day.

For each unit: the number of transactions n, the number of distinct inter-arrival times dg,
the number of distinct amounts da and the median amount. Gaps are taken between consecutive
transactions of the same unit, in whole minutes, so a unit with n transactions has n - 1 gaps.
"""
import numpy as np

UNITS = ("card-month", "card-day")


def card_ids(user, card):
    if np.any(card >= 16) or np.any(card < 0):
        raise ValueError("card index outside 0..15")
    return user.astype(np.int64) * 16 + card


def unit_keys(user, card, year, month, ts_min, unit):
    cid = card_ids(user, card)
    if unit == "card-month":
        return cid * 10_000 + (year - 1900) * 12 + (month - 1)
    if unit == "card-day":
        return cid * 1_000_000 + ts_min // 1440
    raise ValueError(unit)


def decode_key(key, unit):
    """Return (user, card, a, b): for card-month a, b = year, month; for card-day a = days since 1970, b = 0."""
    if unit == "card-month":
        cid, ym = np.divmod(key, 10_000)
        a, b = 1900 + ym // 12, ym % 12 + 1
    else:
        cid, a = np.divmod(key, 1_000_000)
        b = np.zeros_like(a)
    user, card = np.divmod(cid, 16)
    return user, card, a, b


def _count_distinct(group, values, n_groups):
    """Number of distinct values per group; group and values must be sorted by (group, value)."""
    new = np.ones(len(group), dtype=bool)
    if len(group) > 1:
        new[1:] = (group[1:] != group[:-1]) | (values[1:] != values[:-1])
    return np.bincount(group[new], minlength=n_groups)


def compute(keys, ts_min, amount_cents, drop_zero_gaps=False):
    """Features of every unit present in keys. Inputs need not be sorted.

    Returns a dict of arrays aligned on the sorted unique keys: key, n, dg, da, median (dollars).
    """
    keys = np.asarray(keys, dtype=np.int64)
    ts_min = np.asarray(ts_min, dtype=np.int64)
    amount_cents = np.asarray(amount_cents, dtype=np.int64)
    if len(keys) == 0:
        empty = np.zeros(0, dtype=np.int64)
        return {"key": empty, "n": empty, "dg": empty, "da": empty, "median": np.zeros(0)}

    order = np.lexsort((ts_min, keys))
    k = keys[order]
    t = ts_min[order]
    starts = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    n = np.diff(np.r_[starts, len(k)])
    n_groups = len(starts)
    group = np.repeat(np.arange(n_groups), n)

    same = k[1:] == k[:-1]
    gaps = (t[1:] - t[:-1])[same]
    gap_group = group[1:][same]
    if drop_zero_gaps:
        keep = gaps != 0
        gaps, gap_group = gaps[keep], gap_group[keep]
    gap_order = np.lexsort((gaps, gap_group))
    dg = _count_distinct(gap_group[gap_order], gaps[gap_order], n_groups)

    a = amount_cents[np.lexsort((amount_cents, keys))]
    da = _count_distinct(group, a, n_groups)
    median_cents = (a[starts + (n - 1) // 2] + a[starts + n // 2]) / 2.0

    return {"key": k[starts], "n": n.astype(np.int64), "dg": dg.astype(np.int64),
            "da": da.astype(np.int64), "median": median_cents / 100.0}


def charges_only(rows):
    """Primary transaction set: rows with amount >= 0 (refunds, the negative amounts, are left out)."""
    mask = rows["amount_cents"] >= 0
    return {k: v[mask] for k, v in rows.items()}


def table(rows, unit, drop_zero_gaps=False):
    keys = unit_keys(rows["user"], rows["card"], rows["year"], rows["month"], rows["ts_min"], unit)
    return compute(keys, rows["ts_min"], rows["amount_cents"], drop_zero_gaps=drop_zero_gaps)
