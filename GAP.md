# Gap analysis

FRAUDGUESS (arXiv 2509.15493v2), read in full; page and figure numbers refer to that version. Facts about the code come from the files listed in SOURCES.md and READ_COVERAGE.json.

## Demonstrated

What the paper shows. FRAUDGUESS-D computes four features per card: the number of transactions, the number of distinct inter-arrival times, the number of distinct amounts and the median amount (Section 3.3, p3). It draws three heatmaps, each of the other three features against the number of transactions, with log axes and a log color scale (Figure 2a, p4). An analyst then marks points in the top-left of each plot, meaning cards with many transactions and few distinct gaps (MG-t), few distinct amounts (MG-$) or a small median (Small-$). A Venn rule names three behaviors: MG-t with MG-$ is "Double Machine-gun", MG-t with Small-$ is "Penny Hunter", MG-t alone is "Bursty Poster" (Figure 2b). Every label needs MG-t. The source keeps a commented-out version of the same rule as set formulas, and Figure 2b hatches the triple intersection as both of the first two labels. FRAUDGUESS-J is a dashboard per card: two-step egonet with its main core, a plot of each gap against the next, a spreadsheet of the transactions and the time of day (Section 3.4).

On what data. One private dataset, AFI-txns, described as million-scale. Card ids, merchant ids, years and months are obfuscated; amounts, day of month and time of day are real (p1). The window over which a card's features are computed is not stated. Timestamps are kept to the second or finer: the gap axis of Figure 1b runs from below 10^-1 to above 10^4 seconds.

The evidence. Three case studies of one card each, all on AFI-txns:

- card '93522', 66 transactions in one day, mostly $0.99 at one small merchant, about 3 minutes apart; confirmed as fraud by the AFI after FRAUDGUESS raised it (Figure 1b, Section 4.1);
- card '6269035', 65 transactions of small round amounts such as $1, $1.5 and $2 at one merchant, about 15 seconds apart; "highly suspicious" (Figure 4b, Section 4.2);
- card '5653936', 16 transactions at two merchants within one minute at about 10 PM; the experts could not tell fraud from honest (Figure 5b, Section 4.3).

The heatmaps show ellipses over "several" or "tens" of cards. The paper gives no count of marked cards per heatmap or per behavior, no precision and no count of marked cards that proved honest. The abstract's "hundreds of fraudulent transactions" has no breakdown.

Appendix A (Table 2, p8) is a separate experiment on the AFI's transaction-level labels. Isolation Forest on 5 features reaches an average precision of 21.4 against 24.2 for XGBoost on more than 400 features; 85.6 against 86.6 (Random Forest) at Prec@100; 47.9 against 71.2 (XGBoost) at Prec@1000. Random scoring gives an average precision of 0.2, which implies that about 0.2% of the labelled transactions are fraud. The 5 features were picked by forward selection with the class labels (Section 3.1), and the paper does not name them or describe a held-out split.

Figure 3 reports run time on 0.4M, 0.8M, 1.6M and 3.2M transactions, under 10 minutes at 3.2M on a stock CPU server.

Assumptions the method rests on:

- lockstep shows as fewer distinct values than a card with that many transactions normally has, and only that side of the dense band matters (the analyst marks the top-left only);
- counting distinct values is good enough, which the paper says it will show against entropy (p3) but does not;
- the per-card window holds the burst, and one card carries the lockstep;
- an analyst can place each ellipse; no rule for it is given.

## Reproducible here

The four features, the three heatmaps and the Venn rule can be reimplemented faithfully (R2) on IBM TabFormer. The archive has 24,386,900 transactions on 6,139 cards of 2,000 users, 1991 to 2020, with timestamps in whole minutes (scout profile, `results/scout/tabformer-profile.json`). The unit here is the card-month: 590,698 of them, with a median of 32 transactions, 81 at the 90th percentile, 162 at the 99th and 465 at most. That range covers the paper's heatmap axis, which ends near 100 transactions. The shape of Figure 3 can be checked on this laptop at the same four sizes and on the full 24.4M; absolute times cannot be compared across machines.

The analyst's marks can only be reproduced with a stand-in: a rule, fixed in advance, in place of the ellipse. Choosing and testing that rule is the extension (IDEAS.md).

Nothing that depends on the institution's data can be reproduced, here or by anyone outside it: the three discoveries and their confirmations, the case cards, Table 2, the AFI's 400+ features and its counts of suspicious activity (the `#_sa1` to `#_sa3` columns of the dashboards).

Setting differences and what each one changes:

- Clock. TabFormer has minutes; the AFI has seconds or finer. Two transactions in the same minute are 0 minutes apart here, and the paper's "Penny Hunter" (about 15 s apart) and "Bursty Poster" (about 1 s apart) turn into runs of 0-minute gaps.
- Window. The paper does not give one. The card-month is a choice made here, with the card-day as a sensitivity check.
- Fraud. TabFormer's generator (Altman 2019) makes fraud in two ways: fraudster agents with their own schedules, places and preferences, and fraud at random times on each consumer's cards. Neither is built to produce machine-gun bursts. The CardHistory-Fraud dataset card states that 96% of IBM's fraud from July 2018 to March 2020 is a purchase abroad; this was not checked here. The native labels are therefore a weak test of lockstep features and serve only as a secondary, descriptive check.
- Amounts. They are strings such as "$134.09", and 1,244,689 rows are negative (refunds). Whether refunds enter the median and the distinct-amount count must be fixed before any feature is computed.
- Fields. Merchant ids are integers, the only card-present field is "Use Chip", and "Errors?" holds error and decline codes. Nothing matches the dashboards' suspicious-activity counts.

Ground truth for lockstep has to be planted, from either of these sources:

- bursts built from the paper's own printed rows: the gaps and amounts visible in the spreadsheets of cards '93522', '6269035' and '5653936' (Figures 1b, 4b, 5b), injected into host card-months;
- CardHistory-Fraud (Apache-2.0, released 24 Nov 2026), an independent benchmark built from the same IBM file. Its card-testing bursts are 3 to 7 probes of $0.10 to $3 about 3 minutes apart, then a purchase (6,025 rows in all); its network testing waves test 20 to 60 cards at one small online shop within hours (12,158 probe rows); its legit look-alikes include 114,217 rows of new subscriptions with repeated amounts. Its rebuild can be checked against a published sha256 of IBM's CSV and of its core arrays.

## Weakness

The detection step is manual, and the automation the authors plan has not been tested. Section 3.3 (p4) says the marking is done by hand and that Isolation Forest, gen2Out or similar methods will be used later.

That step carries a reading that a generic detector does not have. The analyst marks one side of each plot: few distinct values for the number of transactions. In Figures 1a, 2a, 4a and 5a a sparse point at the top right carries the label "1 card": a very active card with many distinct values or an ordinary median. None of these points is marked. Isolation Forest, as implemented in scikit-learn 1.9.1, grows each tree on 256 sampled rows to a depth of 8, picks one feature at random at each node and cuts at a uniform random value between that node's minimum and maximum. A row that ends up alone after few cuts scores as anomalous, whichever side of the dense band it is on. Nothing in the method knows which side is suspicious. This predicts that on FRAUDGUESS's features Isolation Forest spends part of a fixed review budget on busy honest cards and misses cards an analyst would mark. IDEAS.md chooses this as the test.

Other weaknesses, which the chosen test does not address:

- The evidence is three single-card case studies with no counts, precision or false positives.
- Parameters a reimplementation needs are missing: the window, the time unit for distinct gaps, how zero gaps count and where the ellipses go. The figures do not settle them. The 13 visible gaps of card '93522' are 13 different values in seconds; at 66 transactions that places it at or past the edge of the MG-t ellipse if counting were in seconds. Card '5653936' shows gaps of 0, 1 and 2 s yet sits at 2 distinct values in Figure 5a.
- Algorithm 1 loops over all 6 pairs of the 4 features; Section 3.3 uses 3 pairs, all against the number of transactions.
- Table 2's "unsupervised" model used labels to choose its features, and no held-out protocol is described.
- The claim that distinct counts work about as well as entropy is not shown.
- A distinct count changes with any one-cent or one-second change. A fraudster who adds small jitter to amounts or timing escapes it. The paper cites FRAUDAR (its reference 10), a method built around that kind of camouflage, but does not test it.
- The insights on pages 2 and 3 name sock-puppet accounts that each make the same small charge at the same few merchants. With per-card features and MG-t required for every label, a ring whose cards make one or two charges each cannot be marked.
- At a coarse clock, a dense random burst also has few distinct gaps. The visible gaps of the "Double Machine-gun" example run from 45 to 1,423 seconds. Whether MG-t measures regular timing or only density at a given clock has not been tested.

## Prior work

In the paper itself: the automation is announced as future work (p4). Table 2's Isolation Forest scores transactions on label-selected AFI features, which is a different task from marking cards on the four heatmap features.

Later work by the authors, from Semantic Scholar's author lists and GitHub (checked 30 Nov 2026):

- HeatPair (GitHub, 13 Oct 2025, Cordeiro and Faloutsos) draws pair plots of heatmaps with outliers that the user has already labelled. It does not detect them.
- gen2Out, the second automation the paper names, was turned into an installable package in July 2026, with a heatmap step and per-point group labels. It contains no FRAUDGUESS code and no rule for the four features.
- Papers from Sep 2025 to Nov 2026 include FraudFox (arXiv 2603.13014), a benchmark of outlier detection on categorical data (Ferreira and Cordeiro 2026) and RoleMine (CIKM 2026). None automates FRAUDGUESS-D.
- Semantic Scholar lists one citing paper, a 2026 review in JIDMIS that does not extend the method.

Ideas that exist elsewhere and enter this study as parts or controls:

- OddBall (Akoglu, McGlohon, Faloutsos, PAKDD 2010) scores a point by its distance to a power-law fit between two paired features in log-log space, in both directions, and adds LOF for points far out along the line. A one-sided version of that score is the rule proposed here.
- Lenz and van Leeuwen (arXiv 2410.23158, v3 of Sep 2026) show that one-sided scoring helps when anomalies lie on one side of a monotonic attribute. For Isolation Forest they skip right-hand splits on such attributes and count left-hand ones twice. Their setting trains on normal data only; this study is unsupervised on contaminated data.
- Extended Isolation Forest (Hariri et al., IEEE TKDE 2021) documents score artifacts from axis-parallel cuts.
- RSC-SPOTTER (Costa et al., KDD 2015) compares an account's gap histogram with gaps simulated for the same number of posts, and Chu et al. (ACSAC 2010) use the entropy of posting delays to detect automation. Both bear on the distinct-count and density questions above.
- Lockstep detection on graphs (CopyCatch 2013, CatchSync 2014, FRAUDAR 2016) works across accounts, where per-card features cannot.

On the data side, CardHistory-Fraud's own baselines are supervised (transformers and an XGBoost model with 46 hand-made features). It was released on 24 Nov 2026, and no unsupervised lockstep detector has been reported on it.

No public work found in these searches tests whether Isolation Forest can stand in for FRAUDGUESS's analyst, or what the analyst's one-sided reading adds. Each part of the test exists on its own; none of the work found puts them together on FRAUDGUESS's features.

## Outcomes

IDEAS.md sets out the primary comparison. It counts the share of planted lockstep card-months that fall within the top 100 card-months of each ranking, for a one-sided residual rule and for Isolation Forest given the same six features, compares the two card-month by card-month, and uses a margin of 5 percentage points.

- Useful, a win: the one-sided rule finds at least 5 points more planted card-months, with a 95% interval above 0, and the decomposition arms point to the one-sidedness. The authors would then automate FRAUDGUESS-D with a one-sided rule rather than plain Isolation Forest.
- Useful, a tie: the difference and its 95% interval lie inside plus or minus 5 points. Isolation Forest is then an adequate stand-in for the analyst on these features at this budget, which answers the question behind the authors' planned step.
- Useful, a reversal: Isolation Forest finds at least 5 points more. The one-sided reading is then not what makes the analyst's marking work here, and the result is reported as a negative finding.
- Failure of the design, distinct from a negative result: before the seal, the development slice shows a ceiling or a floor (every method finds at least 95% of planted card-months, or none finds 5%), or the reimplemented heatmaps lack the paper's shape (a dense band next to the diagonal and a sparse top-left). After the seal, the result is inconclusive if the interval spans both 0 and one of the margins or if fewer than 20 planted card-months are found by one method and missed by the other. Each case is reported as it happened; a design change before the seal is recorded, and none is made after it.

The secondary checks (the CardHistory-Fraud test bed, IBM's native labels, and planted random bursts of the same size) are reported as descriptions, with no claim of a test.
