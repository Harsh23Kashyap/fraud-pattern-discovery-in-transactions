"""All units of one window over a set of rows, with each unit's rows at hand for planting."""
import numpy as np

from . import features


class Pool:
    def __init__(self, rows, unit, drop_zero_gaps=False):
        self.unit = unit
        self.drop_zero_gaps = drop_zero_gaps
        keys = features.unit_keys(rows["user"], rows["card"], rows["year"], rows["month"], rows["ts_min"], unit)
        order = np.argsort(keys, kind="stable")
        self.row_keys = keys[order]
        self.ts = rows["ts_min"][order]
        self.amount = rows["amount_cents"][order]
        self.table = features.compute(self.row_keys, self.ts, self.amount, drop_zero_gaps)
        self.lo = np.searchsorted(self.row_keys, self.table["key"], side="left")
        self.hi = np.searchsorted(self.row_keys, self.table["key"], side="right")

    def __len__(self):
        return len(self.table["key"])

    def index_of(self, key):
        i = int(np.searchsorted(self.table["key"], key))
        return i if i < len(self) and self.table["key"][i] == key else -1

    def unit_with(self, key, extra_ts, extra_amount):
        """Features of the unit `key` after adding rows; the unit may be new."""
        i = self.index_of(key)
        ts = self.ts[self.lo[i]:self.hi[i]] if i >= 0 else np.zeros(0, dtype=np.int64)
        am = self.amount[self.lo[i]:self.hi[i]] if i >= 0 else np.zeros(0, dtype=np.int64)
        ts = np.concatenate([ts, np.asarray(extra_ts, dtype=np.int64)])
        am = np.concatenate([am, np.asarray(extra_amount, dtype=np.int64)])
        one = features.compute(np.full(len(ts), key, dtype=np.int64), ts, am, self.drop_zero_gaps)
        return i, {k: v[0] for k, v in one.items()}

    def with_units(self, replacements):
        """Copy of the feature table with units replaced or appended; returns (table, row index of each replacement)."""
        table = {k: v.copy() for k, v in self.table.items()}
        extra = {k: [] for k in table}
        where = []
        for i, unit in replacements:
            if i >= 0:
                for k in table:
                    table[k][i] = unit[k]
                where.append(i)
            else:
                for k in table:
                    extra[k].append(unit[k])
                where.append(len(self) + len(extra["key"]) - 1)
        if extra["key"]:
            for k in table:
                table[k] = np.concatenate([table[k], np.asarray(extra[k], dtype=table[k].dtype)])
        return table, np.asarray(where, dtype=np.int64)
