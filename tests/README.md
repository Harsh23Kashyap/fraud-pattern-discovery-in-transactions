# tests

Unit tests for `src/fgd`, run from the package root:

```
environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

They use small hand-made or random inputs and never read TabFormer. They cover the four features on hand-computed cases, the card-month and card-day keys, the refund filter, the archive reader on a tiny archive with an AppleDouble member and a quoted field, the line fit and OddBall's out-line formula, the Venn rule on all 8 membership combinations, the path lengths against scikit-learn's `score_samples`, the one-sided weights on a single split, top-k probabilities with ties, the McNemar counts, the burst templates and generator, planting into a pool, and the split rule.

`test_extension_parts.py` and `test_stats.py` cover the extension's parts: the random-timing curve and the A3 score, random-timing bursts, rank counts and the k highest scores, the split's two sides, a replicate's record (reproducible, complete, features equal to a direct computation), the population floor, the schedule, and the analysis plan's decision table, Holm adjustment, sign-flip test and variance components.

`test_runners.py` builds a temporary copy of the package with a synthetic archive and synthetic CardHistory-Fraud files under `../../cache`, and checks that the sealed runners refuse to start without a seal or with a changed sealed file, refuse to overwrite outputs, refuse a cohort with a development-slice user and a tampered `replicates.jsonl`, and produce complete outputs end to end. Its chain test runs `scripts/run_extension_chain.sh` through the sandbox and needs `FGD_CHAIN_TEST=1`, because the chain's own test step runs this suite inside the sandbox, where a second sandbox cannot start:

```
FGD_CHAIN_TEST=1 environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_runners.py
```

`synthetic_archive.py` writes a random archive in TabFormer's layout, for running every script end to end without the real data:

```
environment/.venv/bin/python tests/synthetic_archive.py --out work/smoke/synthetic.tgz --users 200 --seed 0
```
