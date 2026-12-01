# Exposure ledger

What any agent of this package saw of the data before the protocol seal. The development slice is the 402 users whose hash bucket is below 20 of 100 (`src/fgd/split.py`). The other 1,598 users are held back; the protocol fixes the evaluation cohort among them at the seal. Nothing in this ledger came from those users except the whole-archive counts of the scout stage, listed first.

## Scout stage, 30 Nov 2026

- Whole-archive counts only, in `results/scout/tabformer-profile.json`: rows, users, cards, merchants, year range, time format, negative amounts, 29,757 fraud rows on 2,752 cards and 5,398 card-months, and quantiles of transactions per card-month.
- No per-card features, no method output, no split.

## Reader and Analyst stage, 30 Nov to 1 Dec 2026

- No per-card or per-transaction TabFormer data.
- Third-party statements about TabFormer's labels, read and not checked: the CardHistory-Fraud dataset card (96% of IBM's fraud from July 2018 to March 2020 is a purchase abroad), a search excerpt of the masenka31/fraud-benchmark README (almost all fraud in its validation and test periods has Merchant State Italy) and a search excerpt of the sflender/pragma-ffm README (the fraud rate swings by year; 2020 has none).
- CardHistory-Fraud's FINGERPRINT.json counts per split and per scenario.
- No method output of any kind.

## Engineer stage, 1 Dec 2026 (environment, baseline, discriminating power)

How the archive was read:

- The preflight streamed the whole CSV member once to hash it and count its lines. No field was parsed.
- The slice build streamed it once more. For each line of a held-back user only the User field was decoded, to decide that the line is skipped; nothing else of those lines was parsed, kept or printed.
- The "Is Fraud?" column was not read for any user, so no label of any kind was seen in this stage.

What was computed and looked at, development slice only:

- Counts of the slice (`results/baseline/run-001/dev-slice.json`): 402 users, 4,709,280 rows, 1,174 cards, 215,379 refund rows, 4,739 rows of $0.00, 112,316 card-months, 2,174,029 card-days of charges.
- The four features per card-month and per card-day, the three heatmaps (both PNG files were viewed), the shape metrics and the fitted lines, the ten busiest card-months, and the positions and Venn labels of 100 bursts per template placed on random host card-months (`results/baseline/run-001/`).
- CPU time of the feature step at four sizes (`results/baseline/run-001/scaling.json`).
- The dev check (`results/dev/run-001/`): for 20 replicates of 9 planted units and both windows, every arm's top-k probability for every planted unit, the paired counts, and the share of each arm's top 23 that is planted, above the MG-t line, or at or above the 99th percentile of n. The arms' results on the slice were therefore seen before the seal; for example, of 180 planted card-months A1 found 96, B2 21 and B3 124.
- The investigation of the items outside tolerance (`results/baseline/investigation-001/`): CPU time of each part of the feature step and of plain numpy sorts of random integers; distinct gaps under simulated random timing against the slice's card-months; the case-card labels under two changed stand-in rules; and the features of the natural units in each arm's top 23 in the dev check's first replicate.

CardHistory-Fraud: file hashes and sizes, and parquet metadata (column names and row counts per file). No row was read.

## Decisions made after seeing development-slice outputs

These were taken before the seal, on the development slice only, and are recorded here so that the protocol stage can see what they rest on.

- The verdict and the design recommendations in BASELINE_FIDELITY.md (Verdict) rest on the baseline, the dev check and the investigation above.
- No setting fixed in BASELINE_FIDELITY.md (Ours and Tolerance) was changed after the runs. The prefix hash in `results/baseline/fidelity-prerun.json` checks this.

## Protocol stage, 1 Dec 2026 (design check before the seal)

- The design check `results/dev/run-002/` ran on the development slice only: `work/dev_slice.npz`, sha256 99aca10968c1a1f4b22b3ea2f0124d9f71cb791588bf6ea23f1cc5b2e339d75f, the file recorded in `results/baseline/run-001/dev-slice.json`. The script refuses any other arrays and any user outside the slice.
- Seen, per replicate and in aggregate: every arm's score, rank counts and top-23 probability for each planted unit, each arm's 23 highest scores, and the make-up of each arm's top 23. This covers 40 lockstep replicates of 9 planted card-months and 20 random-timing replicates, plus card-days with at least 10 charges for the first 10 lockstep replicates. On card-months with at least 10 charges, for example, A1 found 63.3%, B2 44.7%, B3 66.7% and A3 77.5% of 360 planted card-months.
- Three of those replicates were recomputed in memory to check that the final code reproduces them; nothing new was written to `results/`.
- The runner tests used synthetic archives and synthetic parquet files only (`tests/test_runners.py`).
- CardHistory-Fraud: the column types of one part and of `episodes.parquet` were read from parquet metadata. No row was read.
- The evaluation cohort was not touched: no cohort row was parsed and no cohort feature exists.
- The decisions taken after seeing these outputs are listed in PROTOCOL.md (Design check and changes before the seal). The floor of 10 charges was chosen after run-001 and before run-002 ran.

## After the seal: extension run, 1 Dec 2026

The seal was written at 03:22:44 +05:30. Everything in this section happened later, inside the sealed chain. The protocol text, code and settings were the same at the end of the chain as at the seal: its closing seal check passed.

- Cohort rows were first parsed by `scripts/build_cohort.py`, receipt `results/extension/receipts/build-cohort-001.json.gz`, which started at 03:32:19. The "Is Fraud?" column of TabFormer was not read in this stage either.
- CardHistory-Fraud rows were first read by `scripts/run_cardhistory.py` (receipt `cardhistory-001`). Its `is_fraud` and `scenario_id` columns were joined to card-months only after scoring, as PROTOCOL.md (Leakage boundaries) fixes.
- The cohort build printed the cohort's row, user and card-month counts at 03:34:44. While the replicates ran, only the replicate counter and per-replicate run times were watched. The first method output anyone saw was the analysis step's printout at 03:53:00.

## After the seal: separate validation and clean rerun, 1 Dec 2026

- The validator (`validate/validate_extension.py`, receipt `results/validation/receipts/validation-001.json.gz`) streamed the TabFormer CSV member once for all 2,000 users and kept nine columns: User, Card, Year, Month, Day, Time, Amount, Merchant Name and MCC. The "Is Fraud?" and "Errors?" columns and the merchant location columns were not converted or kept.
- Its author read every stage 9 output while writing it, `cardhistory.json` included, whose shares of fraud rows in each arm's top 100 come from CardHistory-Fraud's labels.
- The clean rerun (`results/rerun/`) rebuilt the cohort arrays from the archive and ran every step of the chain again. Its CardHistory-Fraud step joins `is_fraud` and `scenario_id` to card-months after scoring, as in stage 9.
