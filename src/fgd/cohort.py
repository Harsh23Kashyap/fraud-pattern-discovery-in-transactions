"""Row arrays of one side of the split: a content hash, and loading with the checks the runners rely on.

The hash covers each array's name, dtype, shape and bytes in name order, so it does not change when
numpy writes the same arrays into a new .npz file (zip entries carry timestamps, the file hash does).
"""
import hashlib
import json

import numpy as np


def arrays_sha256(rows):
    h = hashlib.sha256()
    for name in sorted(rows):
        a = np.ascontiguousarray(rows[name])
        h.update(f"{name}:{a.dtype.str}:{a.shape}:".encode())
        h.update(a.tobytes())
    return h.hexdigest()


def load(npz, summary_path, user_rule):
    """Rows of the .npz after checking them against the summary written with them and the split rule."""
    with np.load(npz) as z:
        rows = {name: z[name] for name in z.files}
    with open(summary_path) as f:
        summary = json.load(f)
    got = arrays_sha256(rows)
    if got != summary["arrays_sha256"]:
        raise SystemExit(f"{npz}: arrays sha256 {got} does not match {summary_path}")
    wrong = [int(u) for u in np.unique(rows["user"]) if not user_rule(str(int(u)))]
    if wrong:
        raise SystemExit(f"{npz}: {len(wrong)} users outside the split side, for example {wrong[:3]}")
    return rows, summary
