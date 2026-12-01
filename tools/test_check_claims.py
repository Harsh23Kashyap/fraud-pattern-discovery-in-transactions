"""Planted errors that tools/check_claims.py must reject, run on a scratch copy. Exit 1 if any is missed.

From the package root: python3 tools/test_check_claims.py
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINKED = ("results", "PROTOCOL.md", "GAP.md", "SOURCES.md", "BASELINE_FIDELITY.md", "SELECTION.md", "FINDINGS.md")


def by_id(claims, cid):
    return next(c for c in claims["claims"] if c["id"] == cid)


def cases(claims, values):
    c, v = copy.deepcopy(claims), copy.deepcopy(values)
    target = by_id(c, "C5")
    target["text"] = target["text"].replace("63.4%", "63.5%")
    target["display_values"][0] = v["C5"][0][0] = "63.5%"
    yield "wrong number with matching text", c, v
    c = copy.deepcopy(claims)
    by_id(c, "C6")["text"] += " Over 7 days."
    yield "number in the text without a display value", c, values
    c = copy.deepcopy(claims)
    by_id(c, "C1")["label"] = "verified"
    yield "label outside the vocabulary", c, values
    c = copy.deepcopy(claims)
    by_id(c, "C2")["evidence"][0] = "results/extension/cohort-001/cohort.json#/no_such_key"
    yield "dangling evidence pointer", c, values
    v = copy.deepcopy(values)
    v["C14"][1][3] = 1
    yield "sign of a negated difference dropped", claims, v
    c = copy.deepcopy(claims)
    by_id(c, "C8")["evidence"] = ["results/rerun.json#/matched"]
    yield "value source missing from the evidence", c, values
    v = copy.deepcopy(values)
    v["C22"][2] = v["C22"][2][:3]
    v["C22"][2][1] = v["C22"][2][1].replace("*", "B2")
    yield "maximum over arms replaced by one arm", claims, v


def run(root, claims, values):
    with open(os.path.join(root, "claims.json"), "w") as f:
        json.dump(claims, f)
    with open(os.path.join(root, "tools", "claim-values.json"), "w") as f:
        json.dump(values, f)
    return subprocess.run([sys.executable, os.path.join(root, "tools", "check_claims.py")], capture_output=True, text=True)


def main():
    claims = json.load(open(os.path.join(PKG, "claims.json")))
    values = json.load(open(os.path.join(PKG, "tools", "claim-values.json")))
    missed = 0
    with tempfile.TemporaryDirectory() as root:
        for name in LINKED:
            os.symlink(os.path.join(PKG, name), os.path.join(root, name))
        os.mkdir(os.path.join(root, "tools"))
        shutil.copy(os.path.join(PKG, "tools", "check_claims.py"), os.path.join(root, "tools"))
        if run(root, claims, values).returncode != 0:
            print("FAIL the unmodified claims do not pass")
            return 1
        for name, c, v in cases(claims, values):
            caught = run(root, c, v).returncode == 1
            missed += not caught
            print("caught" if caught else "MISSED", name)
    print(f"{'FAIL' if missed else 'PASS'} planted errors: {missed} missed")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
