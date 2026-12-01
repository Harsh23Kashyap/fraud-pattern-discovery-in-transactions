"""Check results/freeze.json from the package alone; exit 1 if any sealed file changed or is missing.

    python scripts/check_seal.py

The same check as the toolkit's `python3 -m prt check-seal <package>`, plus a check that every runner,
every module of src/fgd and the lockfile are in the seal.
"""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import seal  # noqa: E402

RUNNERS = ("scripts/build_cohort.py", "scripts/run_extension.py", "scripts/analyze_extension.py",
           "scripts/run_cardhistory.py", "scripts/run_extension_chain.sh", "scripts/with_receipt.py",
           "scripts/check_seal.py")


def main():
    cover = sorted(set(RUNNERS) | set(seal.runner_files(PKG, RUNNERS[0])))
    problems = seal.check(PKG, must_cover=cover)
    if problems:
        print("FAIL seal\n  " + "\n  ".join(problems))
        return 1
    print(f"PASS seal ({len(cover)} required files covered)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
