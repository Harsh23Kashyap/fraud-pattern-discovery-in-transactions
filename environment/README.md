# Environment

How to rebuild this package's Python environment and inputs on a fresh machine. It was built on macOS 26.7.3 on Apple silicon; the lock is universal, so uv can also install it on Linux and Windows from wheels.

You need uv 0.11.31 or later, network access for the first install and the download, about 700 MB of disk for the environment and about 600 MB for the inputs (279 MB for TabFormer, 311 MB for CardHistory-Fraud).

## Install

From the package root:

```
cd environment
uv sync --frozen
cd ..
environment/.venv/bin/python scripts/fetch_inputs.py --inputs environment/inputs.json
```

`uv sync --frozen` creates `environment/.venv` from `uv.lock` with CPython 3.13 and refuses to change the lock. `fetch_inputs.py` downloads each input into `../../cache/`, the shared cache of the research folder, writes to a `.part` file first, and keeps a file only if its size and sha256 match `inputs.json`. A file already present with the right hash is left alone. On another folder layout, change the `path` and `root` entries in `inputs.json`; the hashes stay the same.

On this laptop the environment was built with the shared uv cache, `UV_CACHE_DIR=../../../cache/uv` from this folder, so packages that other environments had already downloaded were reused. Any cache works.

## Check

```
environment/.venv/bin/python scripts/with_receipt.py --stage preflight --name preflight-<id> -- \
  python scripts/preflight.py --inputs environment/inputs.json --out results/preflight/run-<id>
environment/.venv/bin/python scripts/with_receipt.py --stage preflight --name pytest-<id> -- \
  python -m pytest -q -p no:cacheprovider tests
```

Pick a new `<id>` for each attempt; receipts and logs are never overwritten. The preflight hashes every input (the TabFormer CSV member as it streams out of the archive, without extracting it), reads the parquet metadata of the CardHistory-Fraud files, prints the library versions and tests the sandbox. It exits 1 if any check fails.

## Files

- `pyproject.toml`: the six direct dependencies, each pinned exactly (numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, matplotlib 3.11.2, pyarrow 26.0.1, pytest 9.2.0). `no-build = true` makes uv install wheels only, so no package's build script ever runs.
- `uv.lock`: the resolved set with the hash of every wheel and source archive.
- `requirements.lock.txt`: the same set for pip, made with `uv export --frozen --format requirements-txt --no-emit-project`. Install it with `pip install --require-hashes --only-binary :all: -r requirements.lock.txt` into a Python 3.13 virtual environment.
- `.python-version`: 3.13.
- `inputs.json`: every input file with its URL, revision, size and sha256.
- `sandbox.sb`: the macOS sandbox profile for every run. It turns the network off, refuses writes outside the package folder and refuses reads of every hidden file and folder in the home directory, where credentials are kept, except uv's Python installs under `.local/share/uv/python/`. `scripts/with_receipt.py` applies it and starts the run with only the variables it sets.

Linux has no `sandbox-exec`. There, run `scripts/with_receipt.py` with `--no-sandbox` and isolate the run another way, for example a separate user account with no network and no credentials.
