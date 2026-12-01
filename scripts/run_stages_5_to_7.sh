#!/bin/bash
# Preflight, tests, development slice, baseline, run time and the discriminating-power check.
#
#   cd ../../toolkit && python3 -m prt heavy -- /bin/bash ../projects/<slug>/scripts/run_stages_5_to_7.sh 001
#
# The attempt id names every receipt, log and output folder, so a rerun takes a new id and never
# touches earlier outputs. work/dev_slice.npz is built once and reused while it exists.
set -euo pipefail
id="$1"
cd "$(dirname "$0")/.."
run="environment/.venv/bin/python scripts/with_receipt.py"
archive="../../cache/tabformer/transactions.tgz"

$run --stage preflight --name "preflight-$id" --input "$archive" --output "results/preflight/run-$id" -- \
  python scripts/preflight.py --inputs environment/inputs.json --out "results/preflight/run-$id"
$run --stage preflight --name "pytest-$id" -- python -m pytest -q -p no:cacheprovider tests

if [ ! -e work/dev_slice.npz ]; then
  $run --stage baseline --name "build-dev-slice-$id" --input "$archive" --output "results/baseline/run-$id" -- \
    python scripts/build_dev_slice.py --archive "$archive" --npz work/dev_slice.npz --out "results/baseline/run-$id"
fi
summary=$(ls results/baseline/run-*/dev-slice.json | head -n 1)

$run --stage baseline --name "baseline-$id" --input work/dev_slice.npz --input BASELINE_FIDELITY.md \
  --output "results/baseline/run-$id" -- \
  python scripts/run_baseline.py --npz work/dev_slice.npz --summary "$summary" --out "results/baseline/run-$id" \
    --plants-per-template 100 --seed 20261201
$run --stage baseline --name "scaling-$id" --input work/dev_slice.npz -- \
  python scripts/run_scaling.py --npz work/dev_slice.npz --out "results/baseline/run-$id" --repeats 5 --seed 20261201
$run --stage dev --name "dev-check-$id" --input work/dev_slice.npz --output "results/dev/run-$id" -- \
  python scripts/run_dev_check.py --npz work/dev_slice.npz --summary "$summary" --out "results/dev/run-$id" \
    --replicates 20 --per-template 3 --seed 20261202
echo "stages 5 to 7 attempt $id finished"
