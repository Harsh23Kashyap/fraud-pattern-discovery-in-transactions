# Findings

FRAUDGUESS (Cordeiro, Lee and Faloutsos, arXiv 2509.15493v2) finds suspicious cards with a manual step: an analyst marks the top-left corner of three heatmaps of card features, and Section 3.3 names Isolation Forest as the planned automation. This study reimplemented that step (reproduction mode R2) on IBM's synthetic TabFormer transactions. It asked whether Isolation Forest, given the same features, puts as many planted lockstep card-months in a top-100 review list as an automatic version of the analyst's one-sided reading. The planted bursts are built from the spreadsheet rows the paper prints for its three case cards and are planted into card-months of 1,598 held-out users at TabFormer's one-minute clock. PROTOCOL.md fixed the question, the arms, the endpoint and the decision rules, and `results/freeze.json` sealed it before any feature, label or method output was computed for those users on their own. Until then their rows had entered only the scout's counts over the whole archive (`results/exposure-ledger.md`).

Recall at 100 is the share of planted card-months that rank among an arm's 100 highest-scoring card-months, with tied scores counted as the expected membership under a random order. Unless a line says otherwise, every number here is an actual local execution, recomputed from the raw records by the separately implemented local validation (`results/extension-validation.json`: 53 of 53 checks passed, 16 of 16 planted corruptions rejected) and matched value for value by the clean rerun (`results/rerun.json`: 1,460,443 values compared, 0 differences). The planted bursts are an authored diagnostic, not a natural test set.

## Primary result

On the cohort's 444,821 card-months with at least 10 charges, over 220 replicates of 30 planted lockstep card-months each (6,600 planted card-months), the one-sided out-line rule A1 placed 63.4% of planted card-months in its top 100 (95% interval 62.7 to 64.2). The control B2, Isolation Forest (scikit-learn 1.9.1, library defaults) on the paper's four features plus two ratio features, placed 53.9% (51.6 to 56.1).

A1 minus B2 was +9.5 points, with a 95% replicate-bootstrap interval of 7.3 to 11.8. None of 100,000 random sign flips of the replicate means reached the observed mean, so the sign-flip p is 1/100,001, the smallest value the test can return. The protocol's target was at least +5.0 points with the interval above 0 and p below 0.05. The decision table gives "A1 better: target met".

Paired by planted card-month, both arms found 3,294, A1 alone 890, B2 alone 264 and neither 2,152. Every A1 and B2 top-100 probability in these records is 0 or 1, so each card-month is either found or missed (`results/findings/tables.json`, a post-hoc tabulation that gives the same counts on the rerun's records). The exact McNemar p on the 1,154 discordant card-months was 1.1e-79. It ignores clustering by replicate, and the protocol reports it without letting it decide anything.

The protocol's precision floor makes a paired result inconclusive with fewer than 20 discordant planted card-months, or when its interval spans 0 and one of the plus or minus 5-point margins. The primary comparison has 1,154 discordant card-months, and its whole interval lies above +5. The standard deviation of the replicate means was 17.2 points, below the 21.9 to 22.5 assumed when the protocol chose 220 replicates for a minimum detectable effect of 4.25 points. The result clears the floor.

## Mechanism and secondary comparisons

The five secondary comparisons are one Holm family. Every Holm-adjusted p was 5.0e-5, five times the smallest sign-flip p, so the p-values do not rank them. Each is classified with the primary decision table.

| Id | Comparison (card-months with at least 10 charges, 6,600 planted, unless noted) | Difference in points (95% interval) | Discordant (first only, second only) | Category |
|---|---|---|---|---|
| S1 | B3 vs B2 | +12.7 (10.8 to 14.9) | 841 (841, 0) | B3 better |
| S2 | A1 vs B3 | -3.3 (-4.1 to -2.4) | 679 (232, 447) | tie |
| S3 | A3 vs A1 | +2.9 (2.5 to 3.4) | 313 (254, 59) | tie |
| S4 | B2 vs B1 | +53.8 (51.5 to 56.0) | 3,556 (3,555, 1) | B2 better |
| S5 | A1 vs B2 on all card-months, first 60 replicates (1,800 planted) | +44.1 (38.7 to 49.1) | 839 (816, 23) | A1 better |

B3 is B2's forest scored with the one-sided path length of Lenz and van Leeuwen on the two ratio features. It placed 66.7% of the 6,600 planted card-months in its top 100, and B3 found all 841 card-months on which it and B2 disagreed. With the primary category "A1 better" and S1 "B3 better", the protocol's mechanism table gives the reading "the one-sided reading accounts for Isolation Forest's deficit".

### Limits of the mechanism reading

- B3 is one-sided on both ratios, transactions to distinct gaps and transactions to distinct amounts. S1 does not show whether the gap ratio, the amount ratio or both account for the gain. A1 reads the gaps alone.
- S2 and S3 count as ties because each whole interval lies inside plus or minus 5 points, and neither interval contains 0. B3's recall was 3.3 points above A1's (2.4 to 4.1), and A3's was 2.9 points above it (2.5 to 3.4). A3 measures each card-month against the distinct gaps that random timing gives at a one-minute clock, in place of a fitted line.
- IDEAS.md predicted that Isolation Forest would rank many card-months above the MG-t line, with more distinct gaps than the line predicts for their size, and the top-100 lists do not show it. Those card-months made up 0.67% of B2's top 100, 9.1% of B1's and none of A1's. Per replicate A1 placed 2.85 more planted card-months in its top 100 than B2 did (9.48 points of 30 plants), and above-line card-months took 0.67 of B2's 100 places, so they explain at most about a quarter of the gap. The rest is natural card-months that B2 ranked above plants that A1 found. B2's make-up beyond the planted share was not checked by the validator; the rerun matched it.

### Top-100 make-up and the two forest variants

The busiest card-months took most places in every list except A3's. Card-months at or above the population's 99th percentile of transactions made up 75.2% of A1's top 100, 82.6% of B2's, 80.2% of B3's, 93.4% of B1's and 25.5% of A3's. At TabFormer's one-minute clock busy card-months have fewer distinct gaps than the fitted MG-t line predicts (BASELINE_FIDELITY.md, Verdict), so the one-sided rule ranks them high, and A3's random-timing curve ranks most of them lower.

S4 shows that the two ratio features account for nearly all of the forest's recall. On the four features alone, B1 placed 0.06% of planted card-months in its top 100 (4 of 6,600), and 93.4% of its list were the busiest card-months.

S5 shows what the floor of 10 charges does. On all card-months over the first 60 replicates (1,800 planted card-months), A1 placed 57.8% and B2 13.8%, and 94.3% of B2's top 100 had 3 or fewer transactions. The floor was set before the seal on the development slice, where at the slice's budget of 23 it raised B2 from 10.3% to 44.7% (`results/dev/run-002/`, actual local execution, seen before the seal).

## Descriptive measures

The protocol defines no test for anything in this section.

### By card

Recall at 100 in the primary population, in percent, over 2,200 planted card-months per card:

| Arm | T1, card '93522' (66 transactions) | T2, card '6269035' (65) | T3, card '5653936' (16) |
|---|---|---|---|
| A1 | 87.5 | 90.1 | 12.5 |
| A3 | 94.0 | 94.7 | 10.3 |
| B1 | 0.05 | 0.09 | 0.05 |
| B2 | 86.6 | 73.2 | 1.9 |
| B3 | 98.4 | 96.5 | 5.0 |

A2 equals A1 on every card. A1 and A2 found the most T3 bursts, the 16-transaction ones, at 12.5% of their plants. 99.3% of the planted card-months lay below the MG-t line.

A card-month counts as marked on a heatmap when its top-100 probability there is at least 0.5. With that stand-in for the analyst's ellipses, the Venn rule of Figure 2b gave T1 its paper label, Double Machine-gun, in 71.8% of plants, T2 its label, Penny Hunter, in 0% and T3 its label, Bursty Poster, in 12.5%. T2 was never marked on the Small-$ heatmap.

### Random-timing bursts

The 40 random-timing replicates (1,200 planted card-months) draw gaps from an exponential with each card's mean printed gap and amounts from the host card-month's own charges. Recall at 100, random against lockstep, was 27.7% against 63.4% for A1, 35.7% against 66.3% for A3, 25.3% against 53.9% for B2, 64.5% against 66.7% for B3 and 0% against 0.06% for B1.

A1 and A3 read only the number of transactions and the distinct gaps, and a random-timing burst has the same size as its lockstep twin, so for these two arms the comparison changes timing alone. A1 found 44% as many random bursts as lockstep ones and A3 54% as many: both respond to repeated gaps beyond the average density of transactions in time.

Most of that drop is on card '6269035': A1 found 3.0% of its random bursts against 90.1% of its lockstep ones, and A3 13.0% against 94.7%. Its printed gaps are twelve of 11 to 39 s and one of 13,688 s. Its lockstep bursts are therefore runs of gaps under a minute broken by a few long pauses, while its random bursts, drawn with the same mean gap of 1,070.1 s, are spread out. For that card the comparison changes clustering in time as well as regularity. No printed gap of card '93522' is longer than 24 minutes, and there A1 found 71.0% of random bursts against 87.5% of lockstep ones (`results/extension/run-001/analysis.json`, recall by template; post-hoc reading added at the audit stage).

PROTOCOL.md (Secondary measures) reads an arm that finds random bursts as often as lockstep ones as responding to density in time. That reading cannot be applied to B3. A random burst draws its amounts from the host's own charges (the validator confirmed this for all 1,200), so it adds transactions without adding a distinct amount, and B3 also reads the ratio of transactions to distinct amounts. Random T2 bursts were marked on the MG-$ heatmap in 72.5% of plants and on MG-t in 3%. In a post-hoc check (`results/findings/tables.json`), the median ratio of transactions to distinct amounts was 2.47 for random plants and 2.25 for lockstep plants.

### CardHistory-Fraud

These numbers are an actual local execution matched by the clean rerun, and the validator did not check them. CardHistory-Fraud (Toloka, Hugging Face revision 71136b34) is built from the same IBM file. Among the cohort users' card-months, 767 of the 448,814 with at least 10 charges hold a card-testing burst (771 of all 479,162). Averaged over 10 forest seeds, no arm placed a burst card-month in its top 100 in either population, and the R-precision of burst card-months was at most 0.23% (B1, at least 10 charges). These bursts are 3 to 7 probes and a purchase, far smaller than the planted ones, and they separate no arm.

Card-months with any fraud row made up 4.3% of the population with at least 10 charges, 1.0% of A1's top 100, 0% of A3's, 7.6% of B1's, 4.8% of B2's and 4.7% of B3's. The line arms held fewer fraud card-months than the population, so nothing here supports A1 as a general fraud ranker.

### Cost

CPU per evaluation of about 444,800 card-months, averaged over the 220 lockstep evaluations of the primary population: 0.14 s for the three line fits and scores, 0.005 s for A3, 1.47 s for B1 and 1.37 s for B2 and B3 together. The 260 replicates took 1,092 s of wall time and the whole chain 24 minutes from its first step, while other packages' jobs shared the machine. The validator only re-averaged these timings and the rerun excluded them.

## Baseline against the paper

The baseline ran before the seal on the development slice of 402 users and 112,316 card-months (BASELINE_FIDELITY.md, Verdict; actual local execution). The four features (all 27 unit tests passed, the hand-computed feature cases among them), the heatmap shapes of Figure 2a (6 of 6 rules) and the Venn rule of Figure 2b (exact on all 8 combinations of marks) came within the tolerances written before it ran. Two checks fell outside. The case-card labels came out for 73 (T1), 0 (T2) and 6 (T3) of 100 planted bursts where 80 were needed. Run time grew with a log-log slope of 1.39 against an upper bound of 1.35, and 3.2 million transactions took 5.6 s of CPU, where the paper reports under 10 minutes on its own server. Reading the data was not timed here and the paper does not say what its time covers, so the two times cannot be compared. BASELINE_FIDELITY.md traces the labels to the stand-in marking rule, the one-minute clock, the card-month window and TabFormer's small-median card-months, and the slope to numpy's sorting on this machine. The paper and the design were kept, and both were recorded as setting differences.

## What failed

- A2, A1's score counted on both sides of the line, never differed from A1: 0 of 6,600 planted card-months were discordant. That is below the floor of 20, so A1 against A2 is inconclusive, and the line arms cannot separate the side of the line from the line itself. A card-month has at most n - 1 distinct gaps, so nothing lies far above the line. The development slice showed this before the seal, and A2 then left the outcome rules in favour of B3 against B2.
- The predicted make-up of Isolation Forest's top 100 did not appear (Limits of the mechanism reading, third point).
- The paper's labels for T2 and T3 were not reproduced (0% and 12.5% of plants), and the best arms, A1 and A2, found T3 in 12.5% of their plants.
- CardHistory-Fraud separated no arm.
- Two baseline checks, the case-card labels and the run-time slope, fell outside tolerance.
- The first request for the clean rerun waited 64 minutes in the heavy-job queue and was cancelled before any step ran. The second request ran the chain (`results/rerun.json`, commands).

## Limits

- The data are synthetic and the ground truth is planted. TabFormer comes from a simulator (Altman 2019), and the bursts are built from three printed cards. Nothing here is a statement about real fraud, the institution's data or the paper's three discoveries.
- TabFormer records time to the minute and the unit is the card-month, where the paper's clock is seconds or finer and its window is not stated. At this clock the busiest card-months fall below the fitted MG-t line and take most of the one-sided rule's list.
- The budget is a top 100 out of about 444,800 card-months with 30 plants per replicate. Other budgets were not run.
- Isolation Forest ran at scikit-learn's defaults (100 trees, 256 samples per tree), and no tuned version was tried. The protocol chose the defaults as the method the paper names and gave the control the two ratio features and the floor of 10 charges, which made it stronger on the development slice.
- The plants have the property the one-sided rule scores, few distinct gaps for their size, as the paper's own examples do. B3 reaches A1's recall once the forest is one-sided, so the advantage comes with one-sided scoring of either kind, and it is shown only for bursts of this kind.
- The validation is separate context, not independent replication. Its author read CONTINUATION.md, which quoted the headline numbers, so it was not blind to them, and it took the Isolation Forest path lengths as recorded.
- The clean rerun used the same machine and the same locked versions, and it matched exactly. The protocol's tolerances for another machine were not tested.
- The floor, A3 and the number of replicates were chosen on the development slice after its results were seen. The evaluation cohort's own features, labels and method outputs were first computed after the seal. Before it, the cohort's rows had entered only the scout's counts over the whole archive, among them 29,757 fraud rows and quantiles of transactions per card-month (`results/exposure-ledger.md`).
- Every burst lies inside one calendar day, and its start is uniform over the starts that keep it in its day, where PROTOCOL.md says "a start second uniform on the day".
- In 3 of 1,920 top-100 make-ups a unit tied at the 100th place is counted by a fixed order instead of by expected membership. The make-up is descriptive.

### Relation to the paper's published results

`sensitive_finding` stays false in LOCAL_STATUS.json, because no result here contradicts a published finding of the paper.

- FRAUDGUESS reports no result for Isolation Forest on its four heatmap features. Section 3.3 names it as planned work, and this study measures that plan on planted bursts in synthetic data.
- Table 2 (Appendix A) scores the institution's transactions against its own labels with Isolation Forest on five label-selected features, an average precision of 21.4 against 24.2 for XGBoost on more than 400 features. That is a different task, and B1's 0.06% here does not bear on it.
- The departures from the paper's case cards follow from setting differences that BASELINE_FIDELITY.md recorded before the seal. T2 ('6269035') never gets the Penny Hunter label because its 14 printed rows give a planted median of $2.00, while 227 natural card-months of the development slice with at least 10 transactions have medians below $1; the paper places the card near $1 on its own data. T3 ('5653936') adds 16 transactions to a host card-month that has a median of 32 transactions of its own, and at a one-minute clock its gaps of 0 to 2 seconds become gaps of 0 or 1 minute.

## Unrun

- A timing run of the baseline with the machine to itself, from the package root:

  ```
  touch .timing-sensitive
  (cd ../../toolkit && python3 -m prt heavy -- /bin/bash -c 'cd ../projects/fraud-pattern-discovery-in-transactions && environment/.venv/bin/python scripts/with_receipt.py --stage baseline --name scaling-exclusive-001 -- python scripts/run_scaling.py --npz work/dev_slice.npz --out results/baseline/run-exclusive-001 --repeats 5')
  rm .timing-sensitive
  ```

- The chain on another machine or BLAS build, which the protocol's cross-machine tolerances cover. After `cd environment && UV_NO_CACHE=1 uv sync --frozen`, from the toolkit folder: `python3 -m prt heavy -- /bin/bash ../projects/fraud-pattern-discovery-in-transactions/scripts/run_extension_chain.sh 001 rerun-machine2`, then from the package root `environment/.venv/bin/python validate/compare_rerun.py --rerun results/rerun-machine2 --out results/rerun-machine2.json`. That script compares exactly, so any difference has to be read against PROTOCOL.md (Rerun tolerance).
- The card-day window, dropped before the seal (PROTOCOL.md, change 5). No command was written for it.
- A test of the Venn labels. It needs a marking rule fixed in advance, and none is defined.
- gen2Out, the paper's second named automation. Its code has no license and does not fit the budget.
- A tuned Isolation Forest, budgets other than 100 and clocks finer than a minute. No command was written for any of them.

## Evidence

| File | sha256 | Label |
|---|---|---|
| `results/extension/run-001/analysis.json` | 965bb21b27928d71800ea3f9e25516f036a09ed34ea8a7f3bc5620e5f2e464ae | actual local execution |
| `results/extension/run-001/replicates.jsonl` | 5cc17e553fec59112ceeaa103e6f68d88c01b586717a9bdef3399ada4a792792 | actual local execution |
| `results/extension/run-001/cardhistory.json` | 622b96241d6c6706099921997cf2770c00b82c91343ebed737f233a97a7ee5e6 | actual local execution |
| `results/extension/cohort-001/cohort.json` | 3d312c5c0af2098d7ebb6d641687e35e15a4f6ce6bd4b9545b8dfabf9f047b12 | actual local execution |
| `results/extension-validation.json` | 130fe9af7dab0c8df29921baafce2d1a6c50d54468cb63fda88d6cd751d32490 | separately implemented local validation |
| `results/rerun.json` | a5217c00789172012c95f02d87ba2fac0eaf6b4e63c765d46b88a1d8ab617e56 | clean rerun |
| `results/freeze.json` | 5b314fbff2db171a21f44f7cf14858639f9e28cbd4be8fba4df194fb474ffab1 | locally frozen |
| `results/findings/tables.json` | 758ec7bcdf6e93627803e179fafc3b152a5368e46184253732a1d785a33e7d16 | actual local execution, post-hoc |

CLAIMS.md and claims.json hold every sentence and number meant for the site or the email, each with its evidence pointers.
