"""Recomputation functions for the separate validation, written from PROTOCOL.md and Section 3.3 of the paper."""
import gzip
import hashlib
import json
import math
import tarfile
from fractions import Fraction

import numpy as np

SALT = "fgd-tabformer-split-v1"
COHORT_MIN_BUCKET = 20
K = 100
PLANT_SEED = 20261210
ANALYSIS_SEED = 20261211
BOOTSTRAP_DRAWS = 10_000
SIGN_FLIPS = 100_000
FLIP_CHUNK = 10_000
MARGIN = 5.0
DISCORDANT_FLOOR = 20
ALPHA = 0.05
DAY_MINUTES = 1440

LINE_ARMS = ("A1", "A2", "A3", "V-MG-$", "V-Small-$")
FOREST_ARMS = ("B1", "B2", "B3")
ARMS = ("A1", "A2", "A3", "B1", "B2", "B3")
HEATMAPS = ("MG-t", "MG-$", "Small-$")
MARK_ARM = {"MG-t": "A1", "MG-$": "V-MG-$", "Small-$": "V-Small-$"}


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def read_receipt(path):
    with gzip.open(path, "rb") as f:
        return json.loads(f.read())


def bucket(user):
    digest = hashlib.sha256(f"{SALT}:{user}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 100


# Record keys, inferred from the run records and confirmed by every host's charge count:
# host_key = (16 user + card) * 10**4 + months since January 1900; card_day_key = (16 user + card) * 10**6 + days since 1970-01-01.
def card_id(user, card):
    return user * 16 + card


def unit_key(user, card, year, month):
    return card_id(user, card) * 10_000 + (year - 1900) * 12 + (month - 1)


def split_host_key(key):
    return key // 10_000, key % 10_000


def split_card_day_key(key):
    return key // 1_000_000, key % 1_000_000


def month_of_day(days):
    d = np.datetime64("1970-01-01") + np.timedelta64(int(days), "D")
    y, m, dd = (int(v) for v in str(d).split("-"))
    return y, m, dd


def days_in_month(year, month):
    start = np.datetime64(f"{year:04d}-{month:02d}")
    nxt = start + np.timedelta64(1, "M")
    return int((nxt.astype("datetime64[D]") - start.astype("datetime64[D]")).astype(np.int64))


def days_since_epoch(year, month, day):
    months = (year - 1970) * 12 + (month - 1)
    lo = int(months.min())
    first_day = np.arange(lo, int(months.max()) + 1).astype("datetime64[M]").astype("datetime64[D]").astype(np.int64)
    return first_day[months - lo] + day - 1


def unit_features(key, ts, amt):
    """Per unit key: n, distinct minute gaps between consecutive charges, distinct amounts, median in dollars."""
    order = np.lexsort((ts, key))
    key_s, ts_s, amt_s = key[order], ts[order], amt[order]
    uk, start, n = np.unique(key_s, return_index=True, return_counts=True)
    gid = np.repeat(np.arange(len(uk), dtype=np.int64), n)
    inner = gid[1:] == gid[:-1]
    gaps = (ts_s[1:] - ts_s[:-1])[inner]
    gap_gid = gid[1:][inner]
    dg = np.bincount(np.unique((gap_gid << 20) | gaps) >> 20, minlength=len(uk))
    by_amt = np.lexsort((amt_s, gid))
    amt_g = amt_s[by_amt]
    da = np.bincount(np.unique((gid << 22) | amt_g) >> 22, minlength=len(uk))
    lo, hi = amt_g[start + (n - 1) // 2], amt_g[start + n // 2]
    return {"key": uk, "n": n, "dg": dg, "da": da, "median": (lo + hi) / 2 / 100}


def one_unit_features(ts, amt):
    ts = np.sort(np.asarray(ts, dtype=np.int64))
    s = np.sort(np.asarray(amt, dtype=np.int64))
    n = len(ts)
    return {"n": n, "dg": len(np.unique(np.diff(ts))), "da": len(np.unique(s)),
            "median": (s[(n - 1) // 2] + s[n // 2]) / 2 / 100}


def fit_line(x, y):
    """Least squares through the medians of log10 bins of width 0.1 holding at least 10 units; returns (C, theta)."""
    keep = (x > 0) & (y > 0)
    lx = np.log10(x[keep].astype(float))
    ly = np.log10(y[keep].astype(float))
    b = np.floor(lx / 0.1).astype(np.int64)
    order = np.argsort(b, kind="stable")
    bs, lxs, lys = b[order], lx[order], ly[order]
    _, first, count = np.unique(bs, return_index=True, return_counts=True)
    bx, by = [], []
    for f, c in zip(first, count):
        if c >= 10:
            bx.append(np.median(lxs[f:f + c]))
            by.append(np.median(lys[f:f + c]))
    theta, intercept = np.polyfit(bx, by, 1)
    return 10 ** intercept, theta


def outline(y, e):
    """OddBall's out-line score max(y, e) / min(y, e) * ln(|y - e| + 1), 0 when y equals e."""
    y = np.asarray(y, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.maximum(y, e) / np.minimum(y, e) * np.log(np.abs(y - e) + 1)
    return np.where(y == e, 0.0, s)


def below(y, e):
    return np.where(np.asarray(y) < e, outline(y, e), 0.0)


def line_value(line, x):
    return line["C"] * np.asarray(x, dtype=float) ** line["theta"]


def line_arm_scores(n, dg, da, median, lines, lut):
    e_t = line_value(lines["MG-t"], n - 1)
    two_sided = outline(dg, e_t)
    return {
        "A1": np.where(dg < e_t, two_sided, 0.0),
        "A2": two_sided,
        "A3": below(dg, lut[n]),
        "V-MG-$": below(da, line_value(lines["MG-$"], n)),
        "V-Small-$": below(np.maximum(median, 0.01), line_value(lines["Small-$"], n)),
    }


def rank_counts(ascending, values):
    right = np.searchsorted(ascending, values, "right")
    left = np.searchsorted(ascending, values, "left")
    return len(ascending) - right, right - left


def topk_probability(above, tied, k=K):
    return np.clip((k - np.asarray(above, dtype=float)) / np.asarray(tied, dtype=float), 0.0, 1.0)


def topk_weights(scores, ascending, k=K):
    """Expected membership of every unit in the top k when tied scores are put in random order."""
    kth = ascending[len(ascending) - k]
    above = int(np.count_nonzero(scores > kth))
    tied = int(np.count_nonzero(scores == kth))
    return np.where(scores > kth, 1.0, 0.0) + np.where(scores == kth, (k - above) / tied, 0.0), kth, tied


def makeup_readings(recorded, above_counts, tied_masks, places, k=K, tol=1e-9):
    """'expected' when the shares give tied units their expected membership, 'tie order' when they fit one fixed choice
    of `places` tied units, else None."""
    keys = list(recorded)
    t = len(next(iter(tied_masks.values()))) if tied_masks else 0
    expected = {key: (above_counts[key] + (places * sum(tied_masks[key]) / t if t else 0)) / k for key in keys}
    if all(abs(recorded[key] - expected[key]) <= tol for key in keys):
        return "expected"
    targets = {key: recorded[key] * k - above_counts[key] for key in keys}
    if any(abs(v - round(v)) > 1e-6 for v in targets.values()):
        return None
    if t <= 12:
        from itertools import combinations
        for chosen in combinations(range(t), places):
            if all(round(targets[key]) == sum(tied_masks[key][i] for i in chosen) for key in keys):
                return "tie order"
        return None
    ok = all(max(0, places - (t - sum(tied_masks[key]))) <= round(targets[key]) <= min(places, sum(tied_masks[key])) for key in keys)
    return "tie order" if ok else None


def venn_labels(marks):
    """Figure 2b: MG-t with MG-$ is Double Machine-gun, MG-t with Small-$ is Penny Hunter, MG-t alone is Bursty Poster."""
    t, m, s = marks
    if not t:
        return set()
    labels = set()
    if m:
        labels.add("Double Machine-gun")
    if s:
        labels.add("Penny Hunter")
    return labels or {"Bursty Poster"}


def lockstep_minutes_feasible(minutes, gaps_s):
    """True when some start second and some sequence of printed gaps in seconds give these whole-minute times."""
    # Bit q of the state set means the current transaction sits at second q of its minute.
    gaps = sorted(set(int(g) for g in gaps_s))
    full = (1 << 60) - 1
    states = full
    for d in np.diff(np.asarray(minutes, dtype=np.int64)).tolist():
        nxt = 0
        for g in gaps:
            lo, hi = max(0, 60 * d - g), min(59, 60 * d + 59 - g)
            if lo > hi:
                continue
            part = states & (((1 << (hi - lo + 1)) - 1) << lo)
            shift = g - 60 * d
            nxt |= part << shift if shift >= 0 else part >> -shift
        states = nxt & full
        if not states:
            return False
    return True


def bootstrap_ci(means, seed=ANALYSIS_SEED, draws=BOOTSTRAP_DRAWS):
    r = len(means)
    idx = np.random.default_rng([seed, 0]).integers(0, r, size=(draws, r))
    boot = means[idx].mean(axis=1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return [float(lo), float(hi)]


def sign_flip_count(means, construction="integers", seed=ANALYSIS_SEED, flips=SIGN_FLIPS, chunk=FLIP_CHUNK):
    """Number of random sign vectors whose flipped mean is at least as far from 0 as the observed mean."""
    rng = np.random.default_rng([seed, 1])
    r = len(means)
    observed = abs(means.mean())
    count = 0
    for _ in range(flips // chunk):
        if construction == "integers":
            signs = rng.integers(0, 2, size=(chunk, r)) * 2 - 1
        elif construction == "choice":
            signs = rng.choice([-1.0, 1.0], size=(chunk, r))
        else:
            signs = np.where(rng.random((chunk, r)) < 0.5, -1.0, 1.0)
        count += int(np.count_nonzero(np.abs((signs * means).mean(axis=1)) >= observed))
    return count


def sign_flip_p(count, flips=SIGN_FLIPS):
    return (1 + count) / (flips + 1)


def mcnemar_exact(b, c):
    m = b + c
    if m == 0:
        return 1.0
    tail = sum(math.comb(m, i) for i in range(min(b, c) + 1))
    return min(1.0, float(Fraction(2 * tail, 2 ** m)))


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def category(delta, ci, p, discordant):
    lo, hi = ci
    if discordant < DISCORDANT_FLOOR:
        return "inconclusive, below the discordant floor"
    if lo > 0 and delta >= MARGIN and p < ALPHA:
        return "first better"
    if hi < 0 and delta <= -MARGIN and p < ALPHA:
        return "second better"
    if lo > -MARGIN and hi < MARGIN:
        return "tie"
    return "inconclusive"


def mechanism(primary, s1):
    if primary == "first better":
        return {"first better": "one-sided reading", "tie": "the line, not the side"}.get(s1, "no claim about the mechanism")
    return {"tie": "adequate stand-in", "second better": "negative finding"}.get(primary, "inconclusive")


def compare_arms(p_first, p_second):
    """Paired comparison of two arms from top-k probabilities shaped (replicates, plants)."""
    means = (p_first - p_second).mean(axis=1) * 100
    f1, f2 = p_first >= 0.5, p_second >= 0.5
    only_first, only_second = int(np.count_nonzero(f1 & ~f2)), int(np.count_nonzero(~f1 & f2))
    count = sign_flip_count(means)
    return {
        "delta_points": float(means.mean()),
        "ci95": bootstrap_ci(means),
        "p_sign_flip": sign_flip_p(count),
        "flips_at_least_observed": count,
        "replicates": int(p_first.shape[0]),
        "planted_units": int(p_first.size),
        "recall_first_points": float((p_first.mean(axis=1) * 100).mean()),
        "recall_second_points": float((p_second.mean(axis=1) * 100).mean()),
        "sd_replicate_means_points": float(means.std(ddof=1)),
        "discordant": only_first + only_second,
        "only_first": only_first,
        "only_second": only_second,
        "p_mcnemar_exact": mcnemar_exact(only_first, only_second),
        "_means": means,
    }


def read_archive_columns(archive, member="card_transaction.v1.csv"):
    """Stream the CSV member once, hash it, and keep nine columns; the label columns are never converted."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.csv as pacsv

    class Hashing:
        def __init__(self, f):
            self.f, self.h, self.size, self.closed = f, hashlib.sha256(), 0, False

        def read(self, size=-1):
            block = self.f.read(size)
            self.h.update(block)
            self.size += len(block)
            return block

        def readable(self):
            return True

        def close(self):
            self.closed = True

    ints = ("User", "Card", "Year", "Month", "Day", "Merchant Name", "MCC")
    types = {c: pa.int64() for c in ints} | {"Time": pa.string(), "Amount": pa.string()}
    with tarfile.open(archive, "r|gz") as tf:
        for m in tf:
            if m.name == member:
                break
        else:
            raise FileNotFoundError(member)
        src = Hashing(tf.extractfile(m))
        reader = pacsv.open_csv(src, read_options=pacsv.ReadOptions(block_size=64 << 20),
                                convert_options=pacsv.ConvertOptions(include_columns=list(types), column_types=types))
        parts = {c: [] for c in ("user", "card", "year", "month", "day", "minute", "amount_cents", "merchant", "mcc")}
        for batch in reader:
            hhmm = pc.split_pattern(batch.column("Time"), ":")
            hours = pc.cast(pc.list_element(hhmm, 0), pa.int64()).to_numpy()
            mins = pc.cast(pc.list_element(hhmm, 1), pa.int64()).to_numpy()
            dollars = pc.cast(pc.replace_substring(batch.column("Amount"), "$", ""), pa.float64()).to_numpy()
            parts["user"].append(batch.column("User").to_numpy())
            parts["card"].append(batch.column("Card").to_numpy())
            parts["year"].append(batch.column("Year").to_numpy())
            parts["month"].append(batch.column("Month").to_numpy())
            parts["day"].append(batch.column("Day").to_numpy())
            parts["minute"].append(hours * 60 + mins)
            parts["amount_cents"].append(np.round(dollars * 100).astype(np.int64))
            parts["merchant"].append(batch.column("Merchant Name").to_numpy())
            parts["mcc"].append(batch.column("MCC").to_numpy())
        out = {c: np.concatenate(v).astype(np.int64) for c, v in parts.items()}
        out["line"] = np.arange(1, len(out["user"]) + 1, dtype=np.int64)
        return out, src.h.hexdigest(), src.size


def simulate_clock_curve(max_n, sims, seed, minutes=30 * DAY_MINUTES):
    """Mean and standard deviation of distinct gaps among n uniform random minutes, for n = 0 to max_n."""
    rng = np.random.default_rng(seed)
    mean, sd = np.zeros(max_n + 1), np.zeros(max_n + 1)
    for n in range(2, max_n + 1):
        t = np.sort(rng.integers(0, minutes, size=(sims, n)), axis=1)
        g = np.sort(np.diff(t, axis=1), axis=1)
        distinct = 1 + np.count_nonzero(np.diff(g, axis=1), axis=1)
        mean[n], sd[n] = distinct.mean(), distinct.std(ddof=1)
    return mean, sd
