#!/bin/bash

# Sealed extension chain (PROTOCOL.md, Methods). Arguments: attempt id, results folder (default extension), run_extension.py options.
#   cd ../../toolkit && python3 -m prt heavy -- /bin/bash ../projects/fraud-pattern-discovery-in-transactions/scripts/run_extension_chain.sh 001
set -euo pipefail
id="$1"
stage="${2:-extension}"
shift $(( $# < 2 ? $# : 2 ))
cd "$(dirname "$0")/.."
py="environment/.venv/bin/python"
run="$py scripts/with_receipt.py"
archive="../../cache/tabformer/transactions.tgz"
npz="work/$stage-cohort.npz"
out="results/$stage/run-$id"

$py scripts/check_seal.py
$run --stage "$stage" --name "pytest-$id" -- python -m pytest -q -p no:cacheprovider tests
if [ ! -e "$npz" ]; then
  $run --stage "$stage" --name "build-cohort-$id" --input "$archive" --output "results/$stage/cohort-$id" -- \
    python scripts/build_cohort.py --archive "$archive" --npz "$npz" --out "results/$stage/cohort-$id"
fi
summary=$(ls results/"$stage"/cohort-*/cohort.json | head -n 1)
$run --stage "$stage" --name "extension-$id" --input "$npz" --input "$summary" --output "$out" -- \
  python scripts/run_extension.py --npz "$npz" --cohort-summary "$summary" --out "$out" "$@"
$run --stage "$stage" --name "analysis-$id" --input "$out/replicates.jsonl" --input "$out/extension.json" --output "$out" -- \
  python scripts/analyze_extension.py --run "$out"
$run --stage "$stage" --name "cardhistory-$id" --input environment/inputs.json --output "$out" -- \
  python scripts/run_cardhistory.py --inputs environment/inputs.json --out "$out"
$py scripts/check_seal.py
echo "extension attempt $id ($stage) finished"
