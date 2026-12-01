# Baseline fidelity

Written on 1 Dec 2026, before the baseline ran. Reported, Ours and Tolerance were fixed first; the sha256 of the file up to the Verdict heading at that moment is in `results/baseline/fidelity-prerun.json`. The Verdict was added after the runs, and nothing above it changed.

The baseline is an independent reimplementation (R2) of FRAUDGUESS-D, the detection half of FRAUDGUESS (arXiv 2509.15493v2). The paper released no code and no data, so every item below is a figure or a sentence of the paper.

## Reported

R1. Four features per card (Section 3.3, p3): the number of transactions, the number of distinct inter-arrival times between consecutive transactions, the number of distinct amounts and the median amount.

R2. Heatmap shapes (Figure 2a, p4; the same panels appear in Figures 1a, 4a and 5a). Each panel puts the number of transactions on a log y-axis against one other feature on a log x-axis, with a log colour scale of cards per point.

- MG-t, x = distinct inter-arrival times. Points lie on or above the line y = x + 1, the dense band lies along it, and the densest cells are at the bottom left (2 to about 5 transactions). The top left is sparse. The ellipse covers 1 to about 12 distinct gaps at 10 to 75 transactions and holds a few points, each one card.
- MG-$, x = distinct amounts. The band is wider than MG-t's, and columns at 1, 2 and 3 distinct amounts reach 30 to 90 transactions. The circle covers 1 to 3 distinct amounts at about 30 to 90 transactions.
- Small-$, x = median amount. The mass lies between about $1 and the '$100' tick (the tick is in quotes, so amounts may be rescaled), densest at one transaction. The ellipse covers medians below about $1 at 5 to 100 transactions and holds "tens" of cards.
- Each panel labels a sparse point at its top right "1 card" and leaves it unmarked. The paper gives no count of marked cards on any panel.

R3. The Venn rule (Figure 2b, p4, and the set formulas in a commented-out algorithm of the LaTeX source). MG-t with MG-$ is Double Machine-gun, MG-t with Small-$ is Penny Hunter, the triple intersection is both, MG-t alone is Bursty Poster, and a card outside MG-t gets no label.

R4. The three case cards sit in the marked top left (Figures 1, 4 and 5; Sections 4.1 to 4.3):

- '93522': 66 transactions in one day, mostly $0.99, about 3 minutes apart; marked on MG-$ at 3 distinct amounts; a Double Machine-gun.
- '6269035': 65 transactions of $1 to $2.58, about 15 seconds apart; marked on Small-$ near $1; a Penny Hunter.
- '5653936': 16 transactions within 15 seconds at about 10 PM; marked on MG-t at 2 distinct gaps; a Bursty Poster.

Section 3.3 calls Bursty Posters less suspicious than the other two classes, since no second sign of automation shows.

R5. Run time (Figure 3, p5, and Lemma 1): linear in the input size, under 10 minutes for 3.2M transactions on a stock CPU server. Read off the plot by eye, the four points are about 40, 95, 240 and 575 s at 0.4M, 0.8M, 1.6M and 3.2M transactions: a log-log slope of about 1.29, or 2.4 times per doubling. These readings are approximate.

The three discoveries and their confirmation, Table 2 (Appendix A), and anything built on the AFI's own features and labels need the institution's data and are not reproduced here.

## Ours

Every setting below was fixed before any feature was computed.

- Data. IBM TabFormer, a synthetic set (Altman 2019): 24,386,900 transactions on 6,139 cards of 2,000 users, 1991 to 2020, archive sha256 e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2. The paper's AFI-txns is real and private.
- Slice. Only the development slice is used: users whose hash bucket (`src/fgd/split.py`) is below 20 of 100, about a fifth of the users. The other users are held back for the evaluation cohort; for their lines only the User field is decoded. The fraud label column is not read.
- Unit. The card-month, (User, Card, Year, Month), because the paper does not state its window. The card-day is the sensitivity check. The paper's examples are single days and its transaction axis ends near 100; TabFormer card-months have a median of 32 transactions and a maximum of 465 (scout profile).
- Clock. Whole minutes, the resolution of TabFormer's times; the paper's clock is seconds or finer. A gap of 0 minutes counts as a value, and a sensitivity run drops zero gaps.
- Refunds. Rows with a negative amount (1,244,689 in the whole archive) are left out of all four features in the primary set: the features describe charges, a refund's time is set by the merchant, and a month with many refunds would get a small median for a reason unrelated to card testing. A sensitivity run keeps them with their sign. Rows of $0.00 stay, as do rows with an error or decline code, which are attempts on the card.
- Marking. A fixed rule replaces the analyst's ellipse: a unit is marked on a heatmap when its one-sided OddBall out-line score (fitted line from `src/fgd/lines.py`, scored below the line only) is among the top k units of the slice. k is the slice's share of a top-100 budget on the rest of the archive, round(100 * dev card-months / (590,698 - dev card-months)); about 25 is expected.
- Case cards. Each card is rebuilt as a burst from the 13 gaps and 14 amounts printed in its spreadsheet (Figures 1b, 4b, 5b), resampled to the card's transaction count (66, 65 and 16). A burst starts at a uniform second of a uniform day of a random host card-month, is redrawn if it would pass midnight, and is cut to whole minutes. The host's own transactions stay in the unit. A burst therefore never has its unit to itself, as each of the paper's cards does. Each of the 100 bursts per template is ranked against the natural units only, one at a time.
- Run time. The implementation sorts (numpy lexsort), which is O(N log N); Lemma 1 claims linear time without saying how transactions are grouped by card. The timed step runs from unsorted rows in memory to the three heatmaps' cells and is measured as CPU time of the process on an Apple M4 Pro laptop; reading the archive is not timed. The four sizes are drawn from the development slice by whole cards. Absolute times are not comparable with the paper's server.

## Tolerance

Shares are taken over the slice's card-months with at least 10 transactions, the range where the paper's ellipses sit.

| Item | Within tolerance when | Basis |
|---|---|---|
| R1 features | the unit tests on hand-computed cases pass (`tests/test_features.py`) | the definitions in Section 3.3 |
| R2 MG-t band | median of dg/(n - 1) at least 0.80 | the band hugs the diagonal |
| R2 MG-t top left | at most 1% have dg at or below (n - 1)/5 | the ellipse spans ratios up to about 1/5 and holds a handful of cards |
| R2 MG-$ band | median of da/n at least 0.50 | a wider band, mostly above half distinct |
| R2 MG-$ top left | at most 1% have da at or below n/10 | the circle spans 1 to 3 distinct amounts at 30 to 90 transactions |
| R2 Small-$ band | the middle half of medians lies between $1 and $1,000 | the bulk of the panel |
| R2 Small-$ top left | at most 1% have a median below $1 | the ellipse covers medians below about $1 |
| R3 Venn rule | exact on all 8 membership combinations (`tests/test_lines_and_venn.py`) | the source's set formulas |
| R4 case cards | each template gets the paper's label for at least 80% of its 100 bursts, card-month window, budget k | each card sits inside its ellipse |
| R5 run time | the log-log slope of the minimum CPU time lies between 0.85 and 1.35, and 3.2M rows take under 600 s | Figure 3 reads about 1.29; linear is 1.0 |

The card-day window and the two sensitivity variants are reported against the same rules; only the primary card-month set decides the verdict. If an item falls outside tolerance, the plan (section 5.4) asks for an investigation and then either a recorded setting difference that the extension has to carry or a design change before the seal.

## Verdict

Written on 1 Dec 2026 after the runs, from the receipts `baseline-001`, `scaling-001`, `dev-check-001` and `investigation-001` and the outputs in `results/baseline/run-001/`, `results/dev/run-001/` and `results/baseline/investigation-001/`. All of it is on the development slice: 402 users, 112,316 card-months (104,341 with at least 10 transactions) and 2,174,029 card-days. The budget k came out at 23. Every number in this section is an actual local execution on the development slice, before any protocol seal.

R1, R2 and R3 are within tolerance. R4 is outside for all three case cards, and R5 is outside by a small margin. The decision is to keep the paper and the study design, record both discrepancies as setting differences that the protocol has to carry, and hand the design points at the end of this section to the protocol stage. Neither discrepancy contradicts a published result of the paper. R4 comes from the stand-in marking rule, the one-minute clock, the window and the data; R5 comes from sorting on this machine. The checks below show how.

| Item | Result on the primary card-month set | Within tolerance |
|---|---|---|
| R1 features | 27 of 27 unit tests passed | yes |
| R2 MG-t band | median dg/(n - 1) is 1.000 | yes |
| R2 MG-t top left | 0 of 104,341 card-months at or below (n - 1)/5 | yes |
| R2 MG-$ band | median da/n is 1.000 | yes |
| R2 MG-$ top left | 0 of 104,341 at or below n/10 | yes |
| R2 Small-$ band | middle half of medians from $15.92 to $45.50 | yes |
| R2 Small-$ top left | 227 of 104,341 (0.22%) with a median below $1 | yes |
| R3 Venn rule | exact on all 8 combinations | yes |
| R4 '93522' (T1) | Double Machine-gun for 73 of 100 bursts | no |
| R4 '6269035' (T2) | Penny Hunter for 0 of 100 | no |
| R4 '5653936' (T3) | Bursty Poster for 6 of 100 | no |
| R5 run time | slope 1.39; 3.2M rows in 5.6 s of CPU | no for the slope, yes for the time |

The two sensitivity variants and the card-day window pass the same six shape rules. Three differences show in the images (`heatmaps-card-month.png`, `heatmaps-card-day.png`) that the rules do not test:

- Above about 100 transactions the MG-t band bends left of the diagonal. The ten busiest card-months have 320 to 357 transactions and 168 to 183 distinct gaps, about half their gaps. Random timing at a one-minute clock does the same: in simulated months the median dg/(n - 1) is 0.92 at 120 transactions and 0.62 at 320, against 0.90 and 0.56 in the slice. The paper's panel has no such bend; its transaction axis ends near 100 and its clock is seconds or finer.
- The densest cells lie at 10 to 60 transactions, not at 2 to 5, because the unit is a card-month (median 32 transactions).
- The MG-$ band is as tight as the MG-t band, because TabFormer's amounts carry cents and rarely repeat. The paper's MG-$ band is wider.

R4. The bursts sit below the fitted lines, on the top-left side of each panel: below the MG-t line for 100 of 100 T1, 100 of 100 T2 and 97 of 100 T3 bursts. The misses come from the budget of 23. The shares below are from the baseline's 100 bursts per template; the two changed rules were tried in the investigation on its own 100 bursts per template.

- T1 is marked on MG-$ for 98 of 100 bursts but on MG-t for only 73. Card-months bent left by the clock take the places: in the dev check's first replicate, all 18 natural units in A1's top 23 had 150 or more transactions, the slice's 99th percentile. At a budget of 100 the label holds for 96 of 100, and at the card-day window for 100 of 100.
- T2 is never marked on Small-$ (0 of 100 in both windows), so it is never a Penny Hunter. It is marked on MG-t and MG-$ and comes out as a Double Machine-gun for 87 of 100. The fitted Small-$ line is flat (theta = -0.001), so the out-line score depends on the median alone, and 227 natural card-months with at least 10 transactions have a median below $1, against a planted median of $2.00. That median comes from the 14 printed rows; the paper places the card near $1. Marking Small-$ only among units with at least 10 transactions left the card-month result at 0 of 100 and gave 100 of 100 at the card-day window.
- T3 adds 16 transactions to a host card-month with a median of 32 of its own and is marked on MG-t for 6 of 100 (14 at a budget of 100). At the card-day window it is always marked on MG-t, but also on MG-$: its 16 amounts are drawn from 14 printed values and repeat, and only 4,658 card-days have 10 or more transactions. It then counts as a Double Machine-gun. Drawing each printed amount once before resampling did not change this (0 of 100 Bursty Posters at the card-day window).

R5. The minimum CPU time over 5 repeats was 0.29, 0.79, 1.70 and 5.57 s at 0.4M, 0.8M, 1.6M and 3.2M rows, or 2.6 times per doubling, against the 2.4 read off Figure 3. The investigation ran while other packages' heavy jobs shared the machine (load average up to 42 over 15 minutes): the same step took about three times as long and kept a slope of 1.39. Plain numpy sorts of random integers at the same sizes had slopes of 1.35 (argsort) and 1.56 (two-key lexsort), and the linear part of the step (unit keys) had 1.01. The excess over linear comes from sorting on this machine, not from the features. A timing run with the machine to itself was not done; its command is at the end of this section.

What the decision means for the protocol stage:

- The paper and the primary comparison stay. The case cards fall below the MG-t line, and the two cards the paper calls more suspicious are found far more often than the third (dev check below).
- The Venn labels are descriptive only. Under the stand-in rule (one-sided out-line, top k) only T1 gets its label. A label test would need a marking rule fixed before the seal, for example the ellipse ranges read off Figure 2a.
- The clock bend is a setting difference for A1: on card-months, A1 spends most of its budget on busy honest card-months.
- The run-time slope is a setting difference. Run time is not part of the extension.

### Discriminating-power check

`results/dev/run-001/dev-check.json`: 20 replicates, each with 3 bursts per template on distinct random host card-months, so 180 planted units per window (60 per template), budget 23. All five checks of the script passed in both windows.

| Arm | Card-months found, of 180 | T1, of 60 | T2, of 60 | T3, of 60 | Card-days found, of 180 |
|---|---|---|---|---|---|
| A1, line below MG-t | 96 | 45 | 48 | 3 | 180 |
| A2, line on both sides | 96 | 45 | 48 | 3 | 180 |
| B1, Isolation Forest on 4 features | 0 | 0 | 0 | 0 | 7 |
| B2, Isolation Forest on 6 features | 21 | 14 | 7 | 0 | 106 |
| B3, B2 with the one-sided path length | 124 | 59 | 59 | 6 | 160 |

- 178 of 180 planted card-months and all 180 planted card-days lie below the MG-t line, the top-left side the paper marks.
- A1 and B2 disagree on 81 of 180 planted card-months (78 found by A1 only, 3 by B2 only) and on 74 of 180 card-days (all 74 by A1 only). The design asks for at least 20 discordant units out of 900; the dev rate projects to 405.
- No ceiling: in neither window does every arm reach 95%, although A1 and A2 find all 180 card-days. No floor.
- Under A1, T1 (45 of 60) and T2 (48 of 60) are found far more often than T3 (3 of 60) on card-months. That is the order the paper gives, with two signs of automation against one.

Points for the protocol stage, from the development slice only (see the exposure ledger):

- A2 never differs from A1: 0 discordant units in either window. A unit has at most n - 1 distinct gaps, so no unit can sit far above the MG-t line and the two-sided score adds nothing. The outcome rule "A1 beats A2 by at least 5 points" cannot be met as designed.
- B3 finds more card-months than A1 (124 against 96 of 180), because the clock bend fills A1's budget with busy card-months. A score that compares distinct gaps with the number expected under random timing at the clock (candidate 2 of IDEAS.md) would address this; the investigation's simulation gives that expectation.
- B1 and B2 spend their card-month budget on card-months of 1 to 3 transactions. In the first replicate, all 23 natural units in B1's top 23 had at most 3 transactions and 20 of them a median of $0.00. The $0.01 floor on the median makes those card-months an isolated extreme of the log-median feature. On card-days the picture is the one IDEAS.md predicted. In the first replicate all 23 natural units in B1's top 23 and all 20 in B2's are at or above the 99th percentile of size (7 transactions), and over the 20 replicates 65% of B1's top 23 and 46% of B2's lie above the MG-t line.
- On card-days A1 and A2 sit at the ceiling, so that window can rank only the arms below them.
- T3 on card-months is near the floor for every arm (at most 6 of 60).

Unrun: a timing run with the machine to itself. From the package root, with the marker that makes the heavy queue run the job alone:

```
touch .timing-sensitive
(cd ../../toolkit && python3 -m prt heavy -- /bin/bash -c 'cd ../projects/fraud-pattern-discovery-in-transactions && environment/.venv/bin/python scripts/with_receipt.py --stage baseline --name scaling-exclusive-001 -- python scripts/run_scaling.py --npz work/dev_slice.npz --out results/baseline/run-exclusive-001 --repeats 5')
rm .timing-sensitive
```
