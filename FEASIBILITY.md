# Feasibility

Whether the study chosen in IDEAS.md can run on this laptop with free tools, how the environment was built, and what was checked before any feature was computed. Commands run from the package root unless a line says otherwise.

## Verdict

Feasible here. Every input is public and pinned by sha256, and all 27 preflight checks passed. The environment installs from wheels only and every run goes through a sandbox with the network off. On the development slice (402 of 2,000 users, 4,709,280 of 24,386,900 rows) the slice build took 35 s, the baseline 24 s and the 20-replicate dev check 472 s, and no step needed more than 2.6 GB of memory. The rest of the archive has 4.3 times as many card-months as the slice. If time grows linearly with the number of units, 30 replicates in both windows there would take about 50 minutes of CPU; that figure is an extrapolation, not a measurement.

## Machine

Apple M4 Pro with 14 cores and 48 GB of memory (51,539,607,552 bytes), macOS 26.7.3, arm64. Free disk at the preflight was 16.6 GB.

## Tools

| Tool | Version | Source | Used for |
|---|---|---|---|
| uv | 0.11.31 | Homebrew build of 22 Jul 2026 | lockfile and environment |
| CPython | 3.13.14 | uv's managed build | interpreter of `environment/.venv` |
| numpy | 2.5.5 | PyPI wheel | arrays, sorting, features |
| scipy | 1.18.1 | PyPI wheel | exact binomial test for paired counts |
| scikit-learn | 1.9.1 | PyPI wheel | Isolation Forest |
| matplotlib | 3.11.2 | PyPI wheel | heatmap images |
| pyarrow | 26.0.1 | PyPI wheel | parquet metadata of CardHistory-Fraud |
| pytest | 9.2.0 | PyPI wheel | unit tests |
| sandbox-exec | the macOS 26.7.3 system binary | `/usr/bin/sandbox-exec` | run isolation |

The lock holds 23 packages; 22 install on macOS (colorama is for Windows only). Licenses as the installed metadata and license files state them: BSD-3-Clause for scipy, scikit-learn, joblib, threadpoolctl, contourpy, cloudpickle, python-dateutil and cycler; BSD for kiwisolver; numpy's combined BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0; Apache-2.0 for pyarrow and tzdata; Apache-2.0 or BSD-2-Clause for packaging; MIT for pytest, pluggy, iniconfig, fonttools, narwhals and pyparsing; MIT-CMU for pillow; BSD-2-Clause for pygments; and the matplotlib license, which is based on the PSF license. All are free to use.

No Node package and no release binary is needed before the website stage, which adds its own `website/package-lock.json`.

## Install commands used

From `environment/`, on 1 Dec 2026, with the shared uv cache of the research folder:

```
UV_CACHE_DIR=../../../cache/uv uv lock
UV_CACHE_DIR=../../../cache/uv uv sync --frozen
UV_CACHE_DIR=../../../cache/uv uv export --frozen --format requirements-txt --no-emit-project -o requirements.lock.txt
```

`uv lock` resolved 24 entries (this project and its 23 dependencies) in 2.0 s. `uv sync --frozen` prepared 5 packages that were not yet in the cache (matplotlib, pyarrow and fonttools among them) in 32.6 s and installed 22 packages in 2.5 s.

Then, from the package root, the input download:

```
environment/.venv/bin/python scripts/with_receipt.py --stage preflight --name fetch-inputs-001 --no-sandbox -- \
  python scripts/fetch_inputs.py --inputs environment/inputs.json
```

It ran for 146.3 s and exited 0. The TabFormer archive was already in the cache with the right hash. The 15 CardHistory-Fraud files (311,239,601 bytes) were downloaded and each matched its size and sha256. Receipt: `results/preflight/receipts/fetch-inputs-001.json.gz`.

## Lockfiles

| File | sha256 |
|---|---|
| `environment/pyproject.toml` | 6f4aaf7710e7a176f197f2702ca51c89d73203d12f16c1ee90aa3c697d9ace5b |
| `environment/uv.lock` | 45b7c900eb056bf2e185b280d789e1cb5e2b5ba185fc9ff8c2b1f95a0e20b50f |
| `environment/requirements.lock.txt` | c91533929dcc0450d5c9622d70e3cc784d832e77e22c78591faa6ddb811fac43 |
| `environment/inputs.json` | 3aba6ebb12ae0d6f04894f9b76710688de903533649904b94b49f6edb895ade3 |
| `environment/sandbox.sb` | 5747055e381e5442a649e388e70cdec94962ca00c3d1ad374bb90b67c2fec054 |

## Pinned inputs

| Input | Revision | Size | sha256 | License |
|---|---|---|---|---|
| IBM TabFormer `transactions.tgz` | Git LFS object of IBM/TabFormer at commit ebb7cd68ee1897599568107740bc452104bbbaf8 | 278,576,638 bytes | e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2 | Apache-2.0 |
| its member `card_transaction.v1.csv`, read as a stream | as above | 2,354,626,737 bytes, 24,386,900 rows | 68c438319cf27614d5564b7b520814036f0d7e087b3a17d8c15081848e0f02de | Apache-2.0 |
| CardHistory-Fraud: 13 data parts, `episodes.parquet`, `reissues.parquet` | Hugging Face toloka/CardHistory-Fraud at 71136b34bbb14fc7b6e96de86f3a8dc9c6d9ef2a | 311,239,601 bytes | one per file in `environment/inputs.json` | Apache-2.0 |

The member's hash equals the `sha256_ibm_csv` in CardHistory-Fraud's FINGERPRINT.json. That benchmark was therefore built from the same IBM file.

## Preflight results

Receipt `results/preflight/receipts/preflight-001.json.gz`, output `results/preflight/run-001/preflight.json`. All 27 checks passed:

- the archive's sha256 and size;
- the CSV member's name, size, row count (24,386,900) and sha256, which equals CardHistory-Fraud's `sha256_ibm_csv`;
- the sha256 and size of all 15 CardHistory-Fraud files; their parquet metadata adds up to 24,937,300 rows, the count in FINGERPRINT.json;
- inside the sandbox, a request to pypi.org failed with URLError, a write to `/private/tmp` was refused, the probed credential folders were unreadable (with the current profile, 0 of 89 hidden entries in the home folder were readable), and the process saw 11 environment variables, none of them a credential;
- 16.6 GB of free disk, above the 10 GB floor.

The 27 unit tests passed in 1.84 s (receipt `results/preflight/receipts/pytest-001.json.gz`).

## Isolation

- Wheels only. `no-build = true` in `pyproject.toml` stops uv from building any source archive, so no package's build or install script ran. Every locked package resolved to a wheel.
- Every run went through `scripts/with_receipt.py`, which starts it under `environment/sandbox.sb`. The sandbox turns the network off after the inputs are fetched and hashed and refuses writes outside the package folder. The runs from `preflight-001` to `investigation-001` used a first profile (sha256 83b94e05...) that refused reads of a list of credential folders in the home directory. The current profile refuses reads of every hidden file and folder there except uv's Python installs, so it names no folder; `preflight-002` and `pytest-003` passed under it, with 0 of 89 hidden entries readable. The process starts from an empty environment plus 10 variables that the wrapper sets: PATH, HOME and TMPDIR (both inside `work/`), the matplotlib config folder, PYTHONPATH, PYTHONDONTWRITEBYTECODE, PYTHONHASHSEED, two thread-count variables and LC_ALL.
- No model file is downloaded or loaded.
- gen2Out and HeatPair, which have no license, were read and not run. CardHistory-Fraud's generator was not run either; only its released files are used.

## Compute and disk, measured

| Step | Receipt (in `results/<stage>/receipts/`) | Wall time | Peak memory |
|---|---|---|---|
| preflight | preflight-001 | 6.8 s | 0.19 GB |
| unit tests | pytest-001 | 2.1 s | 0.15 GB |
| slice build | build-dev-slice-001 | 34.7 s | 1.84 GB |
| baseline | baseline-001 | 24.1 s | 2.35 GB |
| run time at four sizes | scaling-001 | 53.7 s | 1.74 GB |
| dev check, 20 replicates, both windows | dev-check-001 | 472.1 s | 2.44 GB |
| investigation of the items outside tolerance | investigation-001 | 532.3 s | 2.58 GB |

The first six steps ran in one heavy-queue job (`scripts/run_stages_5_to_7.sh 001`), which waited 27 minutes for the lock before it started. The investigation ran as a second job after a 37-minute wait. Disk: the package takes 471 MB, most of it the environment; `work/dev_slice.npz` takes 51 MB and `results/` under 1 MB. The inputs in the shared cache take 266 MB (TabFormer) and 300 MB (CardHistory-Fraud).

## What cannot run here

- Anything that needs the AFI's data: the three case studies and their confirmation, Table 2, the AFI's features and labels.
- gen2Out, the paper's second named automation. It has no license, so it would have to be reimplemented from its paper (Isolation Forest scores at 12 sampling rates times 10 trials, then a grouping step) without the authors' code to check against.
- A byte-identical rebuild of CardHistory-Fraud, which needs Python 3.13.17, numpy 2.5.3, polars 1.36.1 and pyarrow 26.0.0. The package uses the released files, checked by sha256, instead.
- A timing run with the machine to itself. Other packages' heavy jobs may run alongside, so run time is the process's CPU time, the minimum of 5 repeats.
