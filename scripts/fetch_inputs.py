"""Download the pinned inputs into the shared cache and check each against its sha256 and size.

    python scripts/fetch_inputs.py --inputs environment/inputs.json

Needs the network, so it runs outside the sandbox. A file already present with the right hash is
left alone; a download is written to a .part file and renamed only after its hash matches.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def fetch(url, dest, digest, size):
    if os.path.exists(dest) and os.path.getsize(dest) == size and sha256(dest) == digest:
        return "present"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=120) as resp, open(part, "wb") as out:
        while block := resp.read(1 << 20):
            h.update(block)
            out.write(block)
    if h.hexdigest() != digest or os.path.getsize(part) != size:
        os.remove(part)
        raise RuntimeError(f"{url}: hash or size mismatch")
    os.replace(part, dest)
    return "downloaded"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default="environment/inputs.json")
    args = ap.parse_args()
    os.chdir(PKG)
    spec = json.load(open(args.inputs))
    t = spec["tabformer"]
    jobs = [(t["url"], t["path"], t["sha256"], t["bytes"])]
    c = spec["cardhistory_fraud"]
    jobs += [(f["url"], os.path.join(c["root"], rel), f["sha256"], f["bytes"]) for rel, f in sorted(c["files"].items())]
    for url, dest, digest, size in jobs:
        print(f"{fetch(url, dest, digest, size):10s} {dest}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
