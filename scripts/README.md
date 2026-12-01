# scripts

Run from the package root with the environment's interpreter, `environment/.venv/bin/python`. Every expensive step goes through `with_receipt.py`, which runs it in the sandbox and writes a gzip receipt and a log under `results/<stage>/`. Outputs are created in exclusive mode, so a rerun needs a new attempt id.

| Script | What it does |
|---|---|
| `with_receipt.py` | runs one step in the sandbox (`environment/sandbox.sb`) and records the command, exit code, time, peak memory, input, code and output hashes, stdout and stderr |
| `fetch_inputs.py` | downloads the inputs listed in `environment/inputs.json` into the shared cache and checks their hashes (needs the network, so it runs with `--no-sandbox`) |
| `preflight.py` | hashes every input, reads the CardHistory-Fraud parquet metadata, records versions and tests the sandbox |
| `build_dev_slice.py` | streams the TabFormer archive and keeps the development slice's rows in `work/dev_slice.npz` |
| `run_baseline.py` | features, heatmaps, shape criteria, line fits and the placement of the paper's three case cards |
| `run_scaling.py` | CPU time of the feature and heatmap step at 0.4M to 3.2M rows (the shape of Figure 3) |
| `run_dev_check.py` | the pre-seal discriminating-power check of the five arms on planted bursts |
| `investigate_fidelity.py` | the follow-up on the baseline items outside tolerance: run time by part, distinct gaps under random timing, two changed marking rules, and each arm's top units in the dev check's first replicate |
| `run_stages_5_to_7.sh` | the preflight, tests, slice build, baseline, run time and dev check, in order, under one attempt id |
| `scout_profile_tabformer.py` | the scout stage's whole-archive counts (already run; its output is `results/scout/tabformer-profile.json`) |
| `run_design_check.py` | the protocol's design check on the development slice before the seal (already run; output in `results/dev/run-002/`) |
| `check_seal.py` | checks `results/freeze.json` from the package alone and that every runner, `src/fgd` and the lockfile are in it |
| `build_cohort.py` | sealed: streams the archive and keeps the evaluation cohort's rows in `work/<stage>-cohort.npz` with a summary |
| `run_extension.py` | sealed: the extension's replicates on the cohort, written to `replicates.jsonl` and `extension.json` |
| `analyze_extension.py` | sealed: the analysis plan of PROTOCOL.md, written to `analysis.json` |
| `run_cardhistory.py` | sealed: the CardHistory-Fraud test bed, written to `cardhistory.json` |
| `run_extension_chain.sh` | sealed: the seal check, tests, cohort build, extension, analysis and CardHistory-Fraud steps, in order; arguments are the attempt id (it names every receipt, log and output folder, so a new attempt never touches earlier outputs), the results folder (default `extension`; the clean rerun uses its own) and any options for `run_extension.py`, which records every value that differs from the protocol |

On this laptop the chain runs through the toolkit's heavy-job queue:

```
cd ../../toolkit && python3 -m prt heavy -- /bin/bash ../projects/fraud-pattern-discovery-in-transactions/scripts/run_stages_5_to_7.sh <id>
```

Elsewhere, run `bash scripts/run_stages_5_to_7.sh <id>` from the package root. The investigation ran on its own:

```
environment/.venv/bin/python scripts/with_receipt.py --stage baseline --name investigation-<id> \
  --input work/dev_slice.npz --input results/dev/run-001/dev-check.json --output results/baseline/investigation-<id> -- \
  python scripts/investigate_fidelity.py --npz work/dev_slice.npz --summary results/baseline/run-001/dev-slice.json \
    --dev-check results/dev/run-001/dev-check.json --out results/baseline/investigation-<id>
```

The sealed extension (PROTOCOL.md, Methods) runs as one chain through the heavy-job queue; the sealed runners refuse to start if any file in `results/freeze.json` changed, and never overwrite an output:

```
cd ../../toolkit && python3 -m prt heavy -- /bin/bash ../projects/fraud-pattern-discovery-in-transactions/scripts/run_extension_chain.sh 001
```

The design check of the protocol ran before the seal:

```
environment/.venv/bin/python scripts/with_receipt.py --stage dev --name design-check-002 --input work/dev_slice.npz \
  --input results/baseline/run-001/dev-slice.json --output results/dev/run-002 -- \
  python scripts/run_design_check.py --npz work/dev_slice.npz --summary results/baseline/run-001/dev-slice.json \
    --out results/dev/run-002 --replicates 40 --card-day-replicates 10 --random-replicates 20 --per-template 3 --seed 20261206
```
