# Protocol: can Isolation Forest stand in for the analyst of FRAUDGUESS-D?

Study of FRAUDGUESS (Cordeiro, Lee and Faloutsos, arXiv 2509.15493v2, PDF sha256 3ea8bb70943bd15cc1c29d0ea39ba1b56442c61da869a1f96dec750ed7f36745). The detection step of its FRAUDGUESS-D half is reimplemented from the paper (reproduction mode R2) on IBM's synthetic TabFormer transactions. IDEAS.md chose the question, BASELINE_FIDELITY.md records the baseline, and this file fixes the extension.

## Status at registration

UNRUN; locally frozen. Written on 1 Dec 2026. The sha256 of this file, of the code, the tests and the environment files is in `results/freeze.json`, written by `python3 -m prt seal`. "Locally frozen" means sealed on this laptop; the study is not pre-registered anywhere public.

Nothing has been computed on the evaluation cohort. Every statement here about the cohort is `proposed` and `unrun`. The development-slice numbers quoted below are `actual local execution` (`results/dev/run-001/` and `results/dev/run-002/`), and they were seen before the seal.

## Question

FRAUDGUESS-D has an analyst mark the top-left of three heatmaps of card features, and Section 3.3 of the paper names Isolation Forest as the planned replacement. On the paper's four features, does Isolation Forest rank first the card-months that an analyst reading the heatmaps would mark? If it does not, is the one-sided reading of the heatmap what it lacks?

## Hypothesis

The analyst marks one side of the MG-t heatmap: card-months with fewer distinct gaps than card-months with the same number of transactions usually have. Isolation Forest isolates sparse regions on every side of the data. Busy card-months sit in a sparse region too and separate early, whatever their gaps look like. If the one-sided reading is the missing piece, then on card-months that carry bursts built from the paper's three printed cards:

- the one-sided out-line rule A1 places at least 5 percentage points more planted card-months in the top 100 than Isolation Forest with the same features and two ratios (B2), and
- making Isolation Forest one-sided on those ratios (B3) raises its recall by at least 5 points.

If A1 beats B2 but B3 ties B2 within 5 points, the line (conditioning on the number of transactions) matters and the side does not. If A1 and B2 tie within 5 points, Isolation Forest is an adequate stand-in at this budget.

The novelty search of IDEAS.md found no work that measures the authors' named automation against an automatic version of their heatmap reading. This study measures it and splits the gap into the line and the side. It says nothing about real fraud or the AFI's data, and it does not test gen2Out, the authors' second named method. Its lockstep cases are bursts built from three printed cards and planted into synthetic transactions with a one-minute clock.

## Data

| Input | Identity | sha256 | License |
|---|---|---|---|
| IBM TabFormer `transactions.tgz` | Git LFS object of IBM/TabFormer at commit ebb7cd68ee1897599568107740bc452104bbbaf8, 278,576,638 bytes | e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2 | Apache-2.0 |
| its member `card_transaction.v1.csv`, read as a stream | 2,354,626,737 bytes, 24,386,900 rows, 2,000 users | 68c438319cf27614d5564b7b520814036f0d7e087b3a17d8c15081848e0f02de | Apache-2.0 |
| CardHistory-Fraud, 13 parts `data/part-00.parquet` to `part-12.parquet` | Hugging Face toloka/CardHistory-Fraud at revision 71136b34bbb14fc7b6e96de86f3a8dc9c6d9ef2a | one per file in `environment/inputs.json` | Apache-2.0 |
| Environment lock | `environment/uv.lock`: CPython 3.13.14, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, pyarrow 26.0.1, pytest 9.2.0 | 45b7c900eb056bf2e185b280d789e1cb5e2b5ba185fc9ff8c2b1f95a0e20b50f | see FEASIBILITY.md |

`environment/inputs.json` (sha256 3aba6ebb12ae0d6f04894f9b76710688de903533649904b94b49f6edb895ade3) pins every input. The cohort build refuses an archive with any other sha256, and the CardHistory-Fraud runner refuses any part whose sha256 differs.

### Inclusion and exclusion

All rows of cohort users are read. Features use charges only (amount at least $0.00), so the 1,244,689 refund rows of the archive stay out, as BASELINE_FIDELITY.md (Ours) fixed. Rows with $0.00 and rows with an error code stay in. A gap of 0 minutes counts as a value. The unit is the card-month, (User, Card, Year, Month). The primary population is every card-month with at least 10 charges; the secondary population is every card-month with at least one charge.

### Leakage boundaries

No arm sees a label. The TabFormer reader never reads the "Is Fraud?" column. CardHistory-Fraud's `is_fraud` and `scenario_id` are returned in a separate dict and are joined to units only after scoring, to measure rankings. A planted unit replaces its host unit in the feature table, and nothing in the table marks it as planted. No seed depends on any outcome.

## Evaluation cohort

The rule, fixed now: a user belongs to the evaluation cohort when the first 8 bytes of sha256("fgd-tabformer-split-v1:<user>"), read as a big-endian integer, modulo 100, are 20 or more (`src/fgd/split.py`, `is_cohort`). The user id is the CSV's User field as written. The same rule applies to the `user` column of CardHistory-Fraud.

The development slice is the complement, buckets 0 to 19: 402 users, 4,709,280 rows, 112,316 card-months and 2,174,029 card-days of charges (`results/baseline/run-001/dev-slice.json`). It served the baseline, the preflight, the first discriminating-power check (`results/dev/run-001/`) and the design check of this protocol (`results/dev/run-002/`). The slice and the cohort share no user (`tests/test_extension_parts.py` checks the 2,000 ids).

The cohort is the other 1,598 users. From the scout's whole-archive counts minus the slice it should hold 19,677,620 rows and 478,382 card-months; `scripts/build_cohort.py` records the actual counts. The cohort runs once, through the commands under Methods.

### Exposure before the seal

`results/exposure-ledger.md` lists everything any agent saw before the seal. For cohort users that is the scout's whole-archive counts, the stream hash of the CSV member, and the User field of each line, decoded so the slice build could skip the line. No cohort feature, label or method output has been computed or seen. No CardHistory-Fraud row has been read; only file hashes and parquet metadata.

## Design check and changes before the seal

`results/dev/run-002/` holds the design check of this protocol on the development slice: receipt `results/dev/receipts/design-check-002.json.gz`, exit 0, 104.5 s, peak memory 1.9 GB; `design-check.json` sha256 dc3372e0c069be3fe69d76db0751b92facf9dd1f51ab548290467ba543209ff1. It ran the replicate code of `src/fgd/study.py` at the slice's budget k = 23 with 3 bursts per template: 40 lockstep replicates (360 planted card-months), 10 of them with a card-day evaluation, and 20 random-timing replicates. After it ran, `study.schedule` gained an `all_units_replicates` argument whose default gives the design check's plan; three of its replicates rerun with the sealed code matched their records exactly (CONTINUATION.md, stage 8).

Results of the check on the primary evaluation (card-months with at least 10 charges, 360 planted, recall at 23):

| Arm | A1 | A2 | A3 | B1 | B2 | B3 |
|---|---|---|---|---|---|---|
| Recall, % | 63.3 | 63.3 | 77.5 | 0.4 | 44.7 | 66.7 |

A1 minus B2 was 18.6 points (95% interval 11.1 to 26.7, 93 discordant card-months), and all five criteria of the discriminating-power check passed: no ceiling, no floor, 232.5 discordant card-months projected to 900 planted, 96.4% of planted card-months below the MG-t line, and T1 (84.2%) and T2 (90.0%) recalled more often than T3 (15.8%) under A1.

Changes from IDEAS.md, all decided on development-slice evidence before the seal:

1. The primary population is card-months with at least 10 charges, and lines and forests are fitted on those units only. Ten transactions is the lower edge of the MG-t ellipse in Figure 2a (10 to about 75 transactions) and the floor that BASELINE_FIDELITY.md used for its shape tolerances before any data was read. Without it, 95.8% of B2's top 23 in run-002 were card-months of 1 to 3 transactions and B2 found 10.3% of planted card-months; with it, B2 found 44.7%. The floor makes the control stronger, and since every planted card-month has at least 16 charges, it removes no plant. The floor was chosen after run-001 and before run-002 ran. IDEAS.md's version on all card-months stays as secondary comparison S5.
2. A2 stays in the run but leaves the outcome rules. It differed from A1 on 0 planted units in run-001 and in run-002. A unit has at most n - 1 distinct gaps, so no unit sits far above the MG-t line, and in both checks the two-sided score did not change the top k.
3. A3 is added as a secondary arm. In run-001 the one-minute clock bent the MG-t band left above about 100 transactions and filled A1's budget with busy card-months. A3 compares each unit with the distinct gaps expected under random timing at that clock.
4. The outcome rules use B3 against B2, Isolation Forest with and without the one-sided path length, in place of A1 against A2.
5. The card-day window is dropped. With the floor, all six arms found 90 of 90 planted card-days in run-002, a ceiling. On all card-days A1 and A2 found 180 of 180 in run-001, and one cohort replicate there would take an estimated 2 minutes.
6. The number of replicates is 220, not the 30 of IDEAS.md. B2's recall per replicate ranged from 0% to 78% in run-002, because each replicate fits a new forest (Analysis plan).
7. IBM's native fraud labels are read through CardHistory-Fraud's `scenario_id` 1 ("IBM's original fraud") instead of a second pass over the TabFormer archive.

## Methods

### Units and features

`src/fgd/features.py` computes, for each card-month of charges, n transactions, dg distinct gaps in whole minutes between consecutive transactions, da distinct amounts in cents, and the median amount: the four features of the paper's Section 3.3, with the choices listed under Data.

### Plants

The code is in `src/fgd/plants.py` and `src/fgd/study.py`. Three templates come from the visible spreadsheet rows of Figures 1b, 4b and 5b: T1 ('93522', 66 transactions), T2 ('6269035', 65) and T3 ('5653936', 16), each with 13 printed gaps in seconds and 14 printed amounts. A lockstep replicate draws 30 distinct host card-months uniformly from the cohort's card-months, assigns them to T1, T2 and T3, 10 each in that order, then for each plant in turn draws:

- n - 1 gaps with replacement from the printed gaps, redrawn until the burst spans less than one day;
- a start second uniform on the day;
- n amounts with replacement from the printed amounts;
- a uniform day of the host's month.

The times are cut to whole minutes, and the burst is added to the host's own charges. A random-timing replicate draws the same way but takes gaps from an exponential with the template's mean printed gap (T1 356.2 s, T2 1,070.1 s, T3 1.0 s), floored to whole seconds, and amounts with replacement from the host's own charges.

### Arms

The code is in `src/fgd/arms.py`, `src/fgd/lines.py`, `src/fgd/iforest.py` and `src/fgd/clock.py`. Each arm scores every unit of the population; a higher score is more suspicious.

| Arm | Score | Role |
|---|---|---|
| A1 | OddBall's out-line score max(y, e)/min(y, e) x ln(abs(y - e) + 1) on the MG-t pair, x = n - 1, y = dg, e = C x^theta, the least-squares line through the medians of log10 bins of width 0.1 that hold at least 10 units; units on or above the line score 0 | the analyst's one-sided reading, automated |
| A2 | A1's score on both sides of the line | descriptive check of one-sidedness on the line |
| A3 | the same formula with e = the mean number of distinct gaps of n uniform random minutes in 30 days (400 simulations per n, seed 20261205); 0 on or above that curve | the reading with the clock's own curve in place of a fitted line |
| B1 | minus the mean path length of scikit-learn 1.9.1's IsolationForest on log10 n, log10 max(dg, 1), log10 max(da, 1), log10 max(median, $0.01), library defaults (100 trees, 256 samples per tree, max_features 1.0) | the authors' plan as written |
| B2 | the same on six features: B1's four plus log10 n - log10 max(dg, 1) and log10 n - log10 max(da, 1) | the control |
| B3 | B2's forest with the path length of Lenz and van Leeuwen (arXiv 2410.23158v3, Section 3.3) on the two ratio features: a split that sends the unit to the higher side adds 0, to the lower side 2, any other split 1 | Isolation Forest made one-sided |

The Venn labels of Figure 2b use A1's marks on MG-t plus the same below-the-line score on MG-$ (x = n, y = da) and Small-$ (x = n, y = max(median, $0.01)). A unit is marked on a heatmap when its top-k probability there is at least 0.5. The labels are descriptive only: under this stand-in rule T2 never got its paper label on card-months in either development check.

### Ranking

k = 100. A planted unit's top-k probability is clip((k - a)/t, 0, 1), where a counts units with a strictly higher score and t counts units with an equal score, the unit included. This is the expected membership when tied scores are put in random order. Each record keeps, per arm, the k highest scores and how many units share the k-th, so every probability can be checked from the record.

### Fixed settings and seeds

These are the values in `src/fgd/protocol.py`:

- 220 lockstep replicates. Every one is evaluated on the primary population, and the first 60 also on all card-months.
- 40 random-timing replicates, evaluated on the primary population only.
- 10 bursts per template per replicate, and k = 100.
- Plant seed 20261210. Replicate r of kind c (0 lockstep, 1 random) draws from numpy's default_rng([20261210, c, r]), and its two forest seeds, for B1 and for B2 and B3, are the first two integers below 2^31 from default_rng([20261210, c, r, 1]).
- Analysis seed 20261211; CardHistory-Fraud seed 20261212.

### Run order and commands

From the toolkit folder, through the heavy-job queue:

```
cd <workspace>/toolkit && python3 -m prt heavy -- /bin/bash ../projects/fraud-pattern-discovery-in-transactions/scripts/run_extension_chain.sh 001
```

The chain checks the seal (`scripts/check_seal.py`), runs the tests, then runs each of the following under `scripts/with_receipt.py`, which applies the sandbox (network off, writes only inside the package) and writes one gzip receipt per step in `results/extension/receipts/`:

1. `scripts/build_cohort.py` writes `work/extension-cohort.npz` and `results/extension/cohort-001/cohort.json`.
2. `scripts/run_extension.py` writes `results/extension/run-001/replicates.jsonl`, one line per replicate as it finishes, and then `extension.json`.
3. `scripts/analyze_extension.py` writes `analysis.json`.
4. `scripts/run_cardhistory.py` writes `cardhistory.json`.

Each runner checks the seal before it starts, refuses to start when a file it depends on is missing from the seal, and opens every output in exclusive mode.

## Control

B2 on card-months with at least 10 charges is the strongest equally informed control. It is the method the authors name, at the library's defaults. It sees everything A1 sees (n and dg) and more (da, the median and both ratios), and the ratios encode the same position against the diagonal that A1 reads. The floor removes the corner of 1 to 3 transaction card-months that took almost all of its budget in run-002, which moved its recall from 10.3% to 44.7%, against 0.4% for B1. B3 and A3 scored higher on the slice, but each one carries a reading under test (the one-sided path length, the clock's curve), so neither can be the control.

## Primary endpoint

Recall at 100 of planted lockstep card-months: for each planted card-month, the probability that it is among the arm's 100 highest-scoring card-months of the primary population (tied scores in random order), averaged over the replicate's 30 plants and then over replicates. The primary comparison is A1 minus B2 in percentage points over the 220 lockstep replicates (6,600 planted card-months), paired by planted card-month.

Numerical target: A1 minus B2 is at least +5.0 points, with the 95% interval above 0 and a sign-flip p-value below 0.05.

Decision table, applied in this order to the primary comparison (`src/fgd/stats.py`, `classify`):

| Condition | Category |
|---|---|
| fewer than 20 discordant planted card-months (found by one arm, at probability 0.5 or more, and not the other) | inconclusive, below the discordant floor |
| lower bound above 0, difference at least +5, p below 0.05 | A1 better: target met |
| upper bound below 0, difference at most -5, p below 0.05 | B2 better: a reversal, reported as a negative finding |
| lower bound above -5 and upper bound below +5 | tie: Isolation Forest is an adequate stand-in at this budget |
| anything else | inconclusive |

Reading of the mechanism, from the primary category and the Holm-adjusted category of B3 against B2 (`stats.mechanism`):

| A1 vs B2 | B3 vs B2 | Reading |
|---|---|---|
| A1 better | B3 better | the one-sided reading accounts for Isolation Forest's deficit |
| A1 better | tie | conditioning on the number of transactions (the line), not the side, is what Isolation Forest lacks |
| A1 better | other | no claim about the mechanism |
| tie | any | Isolation Forest is an adequate stand-in |
| B2 better | any | negative finding |
| inconclusive | any | inconclusive |

## Analysis plan

### Independent unit

The independent unit is the replicate. Each one draws new hosts, new bursts and new forests.

### Clustering

The 30 planted card-months of a replicate share one fitted line and one forest per arm and compete for the same 100 places. Every interval and test therefore works on replicate means: for a pair of arms, the mean over a replicate's planted card-months of the difference of their top-100 probabilities, in points. The intraclass correlation of that difference was 0.19 in run-002.

### Minimum detectable effect and sample size

In run-002 the between-replicate variance of the A1 minus B2 difference was 419 points squared and the within-replicate variance 1,833. If the arms were equal with run-002's discordance (25.8% of planted card-months), the within-replicate variance would be 2,583. At 30 plants per replicate that gives a standard deviation of 21.9 to 22.5 points for one replicate mean. With 220 replicates the standard error is at most 1.52 points, so:

- the minimum detectable effect at 80% power and a two-sided 5% level is 4.25 points;
- 151 to 159 replicates would give 80% power at 5 points;
- 202 to 213 replicates give an 80% chance that the 95% interval lies inside plus or minus 5 when the arms are equal.

220 meets both. These are planning numbers from the slice at k = 23 and may not hold on the cohort at k = 100; the analysis uses the cohort's own spread.

### Discordant-pair floor

The floor is 20 planted card-months found by exactly one of the two arms. Below it, the comparison is inconclusive whatever its interval.

### Equivalence margin for a tie

The margin is plus or minus 5 percentage points. A tie needs the whole 95% interval inside it.

### Method

- Interval: a percentile bootstrap over replicates, 10,000 draws. The indices are default_rng([20261211, 0]).integers(0, R, size=(10000, R)), and the bounds are numpy's linear-interpolation quantiles at 0.025 and 0.975.
- Test: two-sided sign flips of the replicate means, 100,000 random sign vectors from default_rng([20261211, 1]) in chunks of 10,000. p = (1 + the number of flipped means at least as far from 0 as the observed one) / 100,001.
- The exact McNemar test on planted card-months is reported beside them; it ignores clustering and decides nothing.

### Seeds

The seeds are listed under Methods, and every one is fixed. No result chooses a seed, and none is rerun with a new seed.

### What counts as inconclusive

A result is inconclusive when it falls in either inconclusive row of the decision table. An inconclusive result is reported as inconclusive with its interval and is never described as favourable. Replicates are not added after the result is seen.

### Secondary comparisons

One family, with Holm adjustment over the five sign-flip p-values; each comparison is classified with the same table using its Holm-adjusted p.

| Id | Comparison | Population | What it tells |
|---|---|---|---|
| S1 | B3 vs B2 | primary | whether the one-sided path length closes Isolation Forest's gap (enters the mechanism reading) |
| S2 | A1 vs B3 | primary | what remains between the line rule and a one-sided forest |
| S3 | A3 vs A1 | primary | whether the clock's curve beats a fitted line at a one-minute clock |
| S4 | B2 vs B1 | primary | what the two ratio features add to Isolation Forest |
| S5 | A1 vs B2 | all card-months, first 60 replicates | IDEAS.md's original comparison, without the floor |

## Secondary measures

Descriptive only, with no test (`scripts/analyze_extension.py`):

- every arm's recall at 100 with its bootstrap interval, in both populations, and per template;
- A1 against A2: the count of discordant planted units, expected to be 0;
- the Venn labels: per template, the share that gets the paper's label and the share marked on each heatmap;
- the make-up of each arm's top 100, averaged over replicates: the shares that are planted, lie above the MG-t line, have 3 or fewer transactions, sit at or above the population's 99th percentile of n, or have a $0.00 median;
- random-timing bursts: each arm's recall at 100 of the 1,200 random-timing plants of the 40 random replicates, per template, beside its lockstep recall. An arm that finds random bursts as often as lockstep ones responds to density in time rather than to regular timing. In run-002, A1 found 31.7% of random against 63.3% of lockstep plants, and A3 75.6% against 77.5%;
- CardHistory-Fraud (`scripts/run_cardhistory.py`): cohort users' card-months at the one-minute clock, both populations, 10 forest seeds. For each arm: the expected share of its top 100 that holds a card-testing burst (scenario 3), any fraud row, IBM's original fraud (scenario 1), or a legit trip or new subscription (scenarios 2, 6 and 7), and the R-precision of burst card-months. These are bursts built by someone else, of 3 to 7 probes and a purchase, so they test whether the ordering carries beyond our templates. They decide nothing;
- cost: each arm's CPU seconds per evaluation, recorded per replicate.

## Costs

The design check measured, per evaluation of about 104,000 card-months: 0.03 s for the three line fits and scores, 0.001 s for A3, 0.43 s for B1 and 0.40 s for B2 and B3 together, and 1.9 s per lockstep replicate with two evaluations. The cohort's primary population should hold about 4.3 times as many units. If time scales with units, which is an assumption, a lockstep replicate takes about 8 s with both populations and 4 s with one. The extension run would then take about 20 minutes of CPU, the cohort build about 2 to 3 minutes (the slice build took 35 s while parsing a fifth of the rows), the analysis about 1 minute and CardHistory-Fraud about 2 to 4 minutes. Peak memory should be about 4 to 8 GB, under the 16 GB cap: the cohort's 19.7 million rows take about 1.7 GB as int64 arrays, and the design check peaked at 1.9 GB on a quarter of the rows.

The raw output is about 30 MB of JSON lines in `results/extension/run-001/`, and the cohort arrays about 0.2 GB in `work/`. No model is downloaded and no paid service is used. The clean rerun costs the same again. Receipts record the actual times and memory.

## Rerun tolerance

The clean rerun recreates `environment/.venv` from the lock with caches disabled (`UV_NO_CACHE=1 uv sync --frozen` in `environment/`), then runs the same chain with its own results folder and a fresh cohort build: `bash scripts/run_extension_chain.sh 001 rerun`. It writes to `results/rerun/` and is compared with `results/extension/run-001/`.

Every random draw is seeded, the sandbox sets one BLAS and OpenMP thread, Isolation Forest runs in one process, and the arrays are compared by content hash. On this machine with the locked versions, the rerun must therefore match exactly in every field except these:

- `wall_s`, `cpu_s`, `seconds`, `setup_s`, `parse_seconds`;
- the receipts' times and memory;
- the paths of its own output files and the sha256 values of those files.

On another machine or BLAS build:

- line parameters and scores may differ by a relative 1e-9;
- top-k probabilities by 1e-6 absolute;
- recall and every difference by 0.05 points;
- every category (primary, secondary and mechanism reading) must be identical.

A category that changes between run and rerun is reported as not reproduced.

## Failure handling

- Seal check fails: nothing starts and no output is written. Sealed files are never edited. A correction is new code under a new name, an `AMENDMENT-<n>.md` that says what changed and why, a seal of those files (`python3 -m prt seal <pkg> AMENDMENT-<n>.md <new files> --out results/freeze-amendment-<n>.json`), and a new run directory. The first outputs stay.
- An output already exists: the runner refuses. A new attempt takes a new id (`run-002`), and the earlier attempt's partial outputs, receipt and log stay.
- Crash or kill mid-run: `replicates.jsonl` keeps every finished replicate and `extension.json` is not written, so the analysis refuses the run. There is no resume; a new attempt starts from replicate 0 with the same seeds.
- Input mismatch (archive or parquet sha256, cohort arrays hash, a development user among the cohort's users): the runner stops. The cause is recorded before any new attempt.
- CardHistory-Fraud fails alone: the TabFormer results stand, and the test bed is reported as unrun with its command.
- Stopping rule: all 220 lockstep and 40 random replicates run. There is no interim look and no early stop, and the analysis runs once on the complete run.
- A missed target, a tie, a reversal or an inconclusive result is reported as the protocol defines it. A result that contradicts the paper's published claims sets `sensitive_finding` in LOCAL_STATUS.json (plan section 5.8).

## Validation scope

A separate agent writes the validator in `validate/` from the raw outputs, this file and the paper's Section 3.3. It does not import `fgd`. It should:

1. Recompute every user's bucket and check `cohort.json`'s user list, the absence of development users, and the cohort arrays' content hash.
2. For every plant, rebuild the planted card-month from the host's charges in the cohort arrays plus the recorded burst rows. Recompute n, dg, da and the median from the paper's definitions and the choices under Data, and check the recorded values.
3. Check every lockstep burst against its template: count, amounts in the printed set, minute times within one day and in order. Check every random burst: count, amounts among the host's charges.
4. Recompute A1, A2 and A3 for every planted unit from n, dg, the recorded lines and the recorded A3 curve with OddBall's formula.
5. Recompute every top-100 probability from the unit's score, the recorded top-100 scores and the count of units at the 100th.
6. Recompute the primary comparison, its interval, sign-flip p-value, discordant count and category, the five secondary comparisons with Holm, and the mechanism reading.
7. Reject planted corruptions: two replicates swapped, one score changed, one plant dropped, one template label flipped, one probability changed.

Out of scope: Isolation Forest path lengths, which would need scikit-learn's fitted trees. B1, B2 and B3 scores are taken as recorded, and only their probabilities and the statistics built on them are checked. In run-001 the path-length code matched scikit-learn's `score_samples` to within 2.2e-16. The validator is separate context, not independent replication.

## Application and publication boundary

A result may say: at a one-minute clock, on bursts built from the paper's three printed cards and planted into IBM's synthetic transactions, arm X placed Y% of 6,600 planted card-months in its top 100 against Z% for Isolation Forest. It may not say anything about real fraud, the AFI's data, the paper's three discoveries, or gen2Out. CardHistory-Fraud numbers are descriptive. The website replays saved outputs and keeps any live computation out of the study's totals. The data stay where their licenses put them: neither archive is copied into the public release.

## Unrun

At the seal everything in this protocol is unrun:

- The extension chain, all four steps: `cd <workspace>/toolkit && python3 -m prt heavy -- /bin/bash ../projects/fraud-pattern-discovery-in-transactions/scripts/run_extension_chain.sh 001`.
- The separate validation and the clean rerun (stages 10 and 11): `bash scripts/run_extension_chain.sh 001 rerun` from a fresh environment.

Outside this protocol, and not run by it:

- the card-day window (change 5);
- a test of the Venn labels, which needs a marking rule this protocol does not define;
- gen2Out, which has no license and does not fit the budget;
- the timing run with the machine to itself, from BASELINE_FIDELITY.md (Verdict).
