import hashlib
import io
import tarfile

import numpy as np

from fgd import tabformer

HEADER = ",".join(tabformer.HEADER)
ROWS = [
    '0,0,2002,9,1,06:21,$134.09,Swipe Transaction,3527213246127876953,La Verne,CA,91750.0,5300,,No',
    '0,0,2002,9,1,06:42,$38.48,Swipe Transaction,-727612092139916043,Monterey Park,CA,91754.0,5411,,No',
    '1,1,2019,2,28,23:59,$-77.00,Chip Transaction,123,ONLINE,,,4829,"Bad PIN,Insufficient Balance",Yes',
    '2,0,2020,1,5,00:00,$0.00,Online Transaction,5,ONLINE,,,5311,,No',
]


def make_archive(path, apple_double=True):
    payload = ("\n".join([HEADER] + ROWS) + "\n").encode()
    with tarfile.open(path, "w:gz") as tar:
        if apple_double:
            junk = tarfile.TarInfo("._card_transaction.v1.csv")
            junk.size = 4
            tar.addfile(junk, io.BytesIO(b"junk"))
        info = tarfile.TarInfo("card_transaction.v1.csv")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    return payload


def test_reads_kept_users_only(tmp_path):
    archive = tmp_path / "t.tgz"
    make_archive(archive)
    rows, stats = tabformer.read_users(str(archive), lambda u: u in {"0", "1"})
    assert stats["rows_total"] == 4 and stats["rows_kept"] == 3 and stats["users_total"] == 3
    assert list(rows["amount_cents"]) == [13409, 3848, -7700]
    assert list(rows["minute"]) == [6 * 60 + 21, 6 * 60 + 42, 23 * 60 + 59]
    assert list(rows["mcc"]) == [5300, 5411, 4829]
    assert rows["merchant"][1] == -727612092139916043
    assert rows["ts_min"][1] - rows["ts_min"][0] == 21
    assert rows["ts_min"][2] == tabformer.days_since_epoch(2019, 2, 28) * 1440 + 23 * 60 + 59
    assert "fraud" not in " ".join(rows).lower()


def test_member_hash_skips_apple_double(tmp_path):
    archive = tmp_path / "t.tgz"
    payload = make_archive(archive)
    name, size, digest, newlines = tabformer.member_sha256(str(archive))
    assert name == "card_transaction.v1.csv" and size == len(payload)
    assert digest == hashlib.sha256(payload).hexdigest()
    assert newlines == 5


def test_line_iteration_across_small_chunks(tmp_path):
    archive = tmp_path / "t.tgz"
    make_archive(archive, apple_double=False)
    lines = list(tabformer.MemberLines(str(archive), chunk=7))
    assert lines[0].decode() == HEADER and len(lines) == 5
    assert np.all([b"\n" not in line for line in lines])
