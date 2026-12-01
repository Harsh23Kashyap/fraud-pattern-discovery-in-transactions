# validate

The separate validation of the extension run (stage 10) and the comparison of the clean rerun (stage 11). Nothing here imports the producer's package `fgd`, and `python3 -m prt gate validation <package> --producer fgd` checks that.

The validator was written from PROTOCOL.md, the raw outputs in `results/extension/`, Section 3.3 of the paper and its Figures 1b, 2b, 4b and 5b. Its author never read the code under `src/fgd`. Before the validator's code was frozen, the author had read the README files of `src/`, `scripts/` and `tests/` and three orchestration scripts (`run_extension_chain.sh`, `with_receipt.py`, `check_seal.py`). The four sealed runners were read only after that, to check them before the clean rerun. The author had also read CONTINUATION.md, which quotes the extension's headline numbers, so the check is not blind to them. It is separate context, not independent replication.

| File | What it does |
|---|---|
| `validate_extension.py` | recomputes the split, the cohort arrays, every planted card-month, the line arms over all units, every top-100 probability and the analysis, then runs 16 planted corruptions. Writes `results/extension-validation.json` |
| `vlib.py` | the functions it uses: split rule, features, OddBall line fit and score, ranking, Venn rule, burst feasibility, bootstrap, sign flips, McNemar, Holm, decision table, and a stream reader for the TabFormer archive |
| `templates.json` | the three printed spreadsheets (cards '93522', '6269035' and '5653936'), transcribed from the arXiv source figures at full resolution |
| `compare_rerun.py` | compares the clean rerun with the first run field by field and writes `results/rerun.json` |
| `env_manifest.py` | sha256 and size of every file under a folder, used to compare the rebuilt environment with the first one |
| `receipt.py` | runs one step in the package sandbox and writes a gzip receipt and a log under `results/validation/` |

## Run

From the package root, with the environment built (`environment/README.md`) and the inputs fetched:

```
environment/.venv/bin/python validate/receipt.py --name validation-<id> --output results/extension-validation.json -- \
  environment/.venv/bin/python validate/validate_extension.py --out results/extension-validation.json
```

On this laptop it runs through the heavy-job queue (`cd ../../toolkit && python3 -m prt heavy -- ...`). It reads the 279 MB archive in `../../cache/tabformer/` and `work/extension-cohort.npz`, and it refuses to overwrite its output, so a second run needs another `--out` path. The run of 1 Dec 2026 (`results/validation/receipts/validation-001.json.gz`) took 242 s and peaked at 10.5 GB of memory.

What it checks:

- Hashes: each output against its receipt, the seal, the archive against the protocol's pin, and that the receipts ran the sealed code.
- Split and cohort: the bucket of all 2,000 users, the cohort and development lists, every cohort array value against a separate parse of the archive, and every count in `cohort.json`.
- Plants: forest seeds, template order, hosts and their charge counts, burst sizes, order and placement inside one day, printed amounts, whether the minute gaps of each lockstep burst can come from the printed gaps in seconds, and random-timing amounts drawn from the host.
- Evaluations: population sizes, the 99th percentile of n, every fitted line, the scores, top-100 lists, rank counts and top-100 make-up of A1, A2, A3 and the two Venn heatmaps over all units, the consistency of the forest arms' records, every top-100 probability, and the Venn marks and labels.
- The generator's draws against the protocol's description, each at alpha 1e-6.
- The analysis: primary and secondary comparisons with Holm, the decision table, the mechanism reading and every descriptive measure.

Not checked: Isolation Forest path lengths, which PROTOCOL.md leaves out of scope. Also not checked are the B arms' top-100 make-up beyond the planted share, the value of the cohort arrays' content hash (its definition is in producer code), and `cardhistory.json`.

## Clean rerun

```
environment/.venv/bin/python validate/compare_rerun.py --out results/rerun.json
```

It needs `results/rerun/` from `scripts/run_extension_chain.sh 001 rerun`, the two environment manifests and `commands.jsonl` in `results/rerun-environment/`, and the chain log `results/chain/rerun-001.log`.
