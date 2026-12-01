"""CardHistory-Fraud (toloka/CardHistory-Fraud, Apache-2.0) as rows for the feature code, and its unit labels.

Only the columns the features and the evaluation need are read. Timestamps (milliseconds) are cut to
whole minutes, TabFormer's clock, and amounts are rounded to cents. The rows the arms see carry no
label: is_fraud and scenario_id come back in a separate dict aligned with the rows. Scenario ids are
the generator's (generator/build.py at commit 6057b62): 1 IBM's original fraud, 2 legit trip abroad,
3 card-testing burst, 6 legit domestic trip, 7 legit new subscription.
"""
import numpy as np

from . import features

ROW_COLUMNS = ("user", "card_index", "timestamp", "amount")
LABEL_COLUMNS = ("is_fraud", "scenario_id")
SCENARIO_IBM_FRAUD = 1
SCENARIO_BURST = 3
SCENARIO_LOOK_ALIKES = (2, 6, 7)


def read(paths, keep_user):
    import pyarrow.parquet as pq

    parts = {c: [] for c in ROW_COLUMNS + LABEL_COLUMNS}
    decided = {}
    rows_total = 0
    for path in paths:
        t = pq.read_table(path, columns=list(ROW_COLUMNS + LABEL_COLUMNS))
        rows_total += t.num_rows
        user = t.column("user").to_numpy()
        for u in np.unique(user):
            if int(u) not in decided:
                decided[int(u)] = bool(keep_user(str(int(u))))
        kept = np.fromiter((u for u, keep in decided.items() if keep), dtype=np.int64)
        mask = np.isin(user, kept)
        for c in parts:
            v = t.column(c).to_numpy()
            if c == "timestamp":
                v = v.astype("datetime64[ms]").astype(np.int64)
            parts[c].append(v[mask])
    col = {c: np.concatenate(v) for c, v in parts.items()}
    ms = col["timestamp"]
    months = ms.astype("datetime64[ms]").astype("datetime64[M]").astype(np.int64)
    rows = {"user": col["user"].astype(np.int64), "card": col["card_index"].astype(np.int64),
            "year": 1970 + months // 12, "month": months % 12 + 1, "ts_min": np.floor_divide(ms, 60_000),
            "amount_cents": np.round(col["amount"] * 100).astype(np.int64)}
    labels = {"is_fraud": col["is_fraud"].astype(np.int8), "scenario_id": col["scenario_id"].astype(np.int8)}
    stats = {"rows_total": rows_total, "rows_kept": int(len(ms)), "users_total": len(decided),
             "users_kept": int(sum(decided.values()))}
    return rows, labels, stats


def charges_only(rows, labels):
    keep = rows["amount_cents"] >= 0
    return {k: v[keep] for k, v in rows.items()}, {k: v[keep] for k, v in labels.items()}


def unit_flags(rows, labels, table, unit):
    """For each unit of the table: does any of its rows hold a burst, any fraud, IBM's fraud, a legit look-alike."""
    keys = features.unit_keys(rows["user"], rows["card"], rows["year"], rows["month"], rows["ts_min"], unit)
    idx = np.searchsorted(table["key"], keys)
    if np.any(idx >= len(table["key"])) or np.any(table["key"][idx] != keys):
        raise ValueError("a row's unit is missing from the table")
    sc = labels["scenario_id"]

    def any_row(mask):
        return np.bincount(idx[mask], minlength=len(table["key"])) > 0

    return {"burst": any_row(sc == SCENARIO_BURST), "fraud": any_row(labels["is_fraud"] == 1),
            "ibm_fraud": any_row(sc == SCENARIO_IBM_FRAUD), "look_alike": any_row(np.isin(sc, SCENARIO_LOOK_ALIKES))}
