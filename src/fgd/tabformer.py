"""Stream the IBM TabFormer archive and keep the rows of selected users as compact arrays.

The CSV member is read straight from the gzip stream; it is never extracted to disk. For rows of
users that are not kept, only the User field is decoded and nothing else is parsed or stored.
The fraud label column is never read.
"""
import array
import csv
import datetime
import hashlib
import os
import re
import tarfile

import numpy as np

HEADER = ["User", "Card", "Year", "Month", "Day", "Time", "Amount", "Use Chip", "Merchant Name",
          "Merchant City", "Merchant State", "Zip", "MCC", "Errors?", "Is Fraud?"]
AMOUNT = re.compile(r"^\$(-?)(\d+)\.(\d{2})$")
TIME = re.compile(r"^(\d{2}):(\d{2})$")
EPOCH = datetime.date(1970, 1, 1).toordinal()
CHUNK = 1 << 24


class MemberLines:
    """Iterate the lines (bytes, newline removed) of the one CSV member of a .tgz archive."""

    def __init__(self, archive, hash_member=False, chunk=CHUNK):
        self.archive = archive
        self.chunk = chunk
        self.hasher = hashlib.sha256() if hash_member else None
        self.name = None
        self.size = None

    def chunks(self):
        with tarfile.open(self.archive, "r|gz") as tar:
            for member in tar:
                base = os.path.basename(member.name)
                if not (member.isfile() and base.endswith(".csv") and not base.startswith("._")):
                    continue
                self.name, self.size = member.name, member.size
                f = tar.extractfile(member)
                while block := f.read(self.chunk):
                    if self.hasher is not None:
                        self.hasher.update(block)
                    yield block
                return
        raise ValueError(f"{self.archive}: no CSV member")

    def __iter__(self):
        carry = b""
        for block in self.chunks():
            lines = (carry + block).split(b"\n")
            carry = lines.pop()
            for line in lines:
                yield line.rstrip(b"\r")
        if carry:
            yield carry.rstrip(b"\r")


def days_since_epoch(year, month, day):
    return datetime.date(year, month, day).toordinal() - EPOCH


def read_users(archive, keep_user):
    """Return the kept rows as numpy arrays plus whole-file line counts.

    keep_user(user_id_string) -> bool decides which users are parsed.
    """
    lines = MemberLines(archive)
    it = iter(lines)
    header = next(it).decode("utf-8").split(",")
    if header != HEADER:
        raise ValueError(f"unexpected header {header}")
    cols = {"line": array.array("q"), "user": array.array("q"), "card": array.array("q"),
            "year": array.array("q"), "month": array.array("q"), "day": array.array("q"),
            "minute": array.array("q"), "ts_min": array.array("q"), "amount_cents": array.array("q"),
            "merchant": array.array("q"), "mcc": array.array("q")}
    decided = {}
    day_cache = {}
    bad = {"amount": 0, "time": 0}
    rows_total = 0
    for line in it:
        if not line:
            continue
        rows_total += 1
        user_raw = line[:line.index(b",")]
        keep = decided.get(user_raw)
        if keep is None:
            keep = decided[user_raw] = bool(keep_user(user_raw.decode("ascii")))
        if not keep:
            continue
        text = line.decode("utf-8")
        f = next(csv.reader([text])) if '"' in text else text.split(",")
        am = AMOUNT.match(f[6])
        tm = TIME.match(f[5])
        if am is None:
            bad["amount"] += 1
            continue
        if tm is None:
            bad["time"] += 1
            continue
        y, mo, d = int(f[2]), int(f[3]), int(f[4])
        dkey = (y, mo, d)
        days = day_cache.get(dkey)
        if days is None:
            days = day_cache[dkey] = days_since_epoch(y, mo, d)
        minute = int(tm.group(1)) * 60 + int(tm.group(2))
        cents = int(am.group(2)) * 100 + int(am.group(3))
        if am.group(1):
            cents = -cents
        cols["line"].append(rows_total)
        cols["user"].append(int(f[0]))
        cols["card"].append(int(f[1]))
        cols["year"].append(y)
        cols["month"].append(mo)
        cols["day"].append(d)
        cols["minute"].append(minute)
        cols["ts_min"].append(days * 1440 + minute)
        cols["amount_cents"].append(cents)
        cols["merchant"].append(int(f[8]))
        cols["mcc"].append(int(f[12]))
    arrays = {k: np.frombuffer(v, dtype=np.int64).copy() for k, v in cols.items()}
    stats = {"member": lines.name, "member_bytes": lines.size, "rows_total": rows_total,
             "users_total": len(decided), "users_kept": sum(decided.values()),
             "rows_kept": len(cols["line"]), "bad_format_rows_kept_users": bad}
    return arrays, stats


def member_sha256(archive):
    """Hash the CSV member as it streams out of the archive; return (name, size, sha256, newline count)."""
    lines = MemberLines(archive, hash_member=True)
    newlines = sum(block.count(b"\n") for block in lines.chunks())
    return lines.name, lines.size, lines.hasher.hexdigest(), newlines
