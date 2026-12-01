"""Which TabFormer users belong to the development slice and which to the evaluation cohort.

A user's bucket is the first 8 bytes of sha256("fgd-tabformer-split-v1:<user>"), read as a
big-endian integer, modulo 100. The user id is the CSV's User field as written (for example "0"
or "1999"). Buckets 0 to 19 are the development slice; buckets 20 to 99 are the evaluation cohort,
the rule PROTOCOL.md fixes at the seal. Every user is in exactly one of the two.
"""
import hashlib

SALT = "fgd-tabformer-split-v1"
DEV_BUCKETS = 20


def bucket(user: str) -> int:
    digest = hashlib.sha256(f"{SALT}:{user}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 100


def is_dev(user: str) -> bool:
    return bucket(user) < DEV_BUCKETS


def is_cohort(user: str) -> bool:
    return bucket(user) >= DEV_BUCKETS
