# Extension ideas

Everything in this file is `proposed` and `unrun`. No feature has been computed and no model has been fitted. The only data seen so far are the scout's whole-file counts of the IBM archive.

## Candidates

Each candidate answers a weakness in GAP.md. The first is chosen, and each of the others says why it was not.

### 1. Isolation Forest as a stand-in for the analyst (chosen)

The paper's detection step is an analyst marking the top-left of three heatmaps, and the authors plan to replace the analyst with Isolation Forest or gen2Out (p4). This candidate asks whether Isolation Forest, given the same features, finds the card-months an analyst would mark. The answer decides how FRAUDGUESS-D gets automated, which is the authors' own next step, and the test names a mechanism (below) that predicts which way the answer goes.

It needs the four features per card-month on TabFormer, lockstep ground truth from bursts built out of the paper's three printed cards, and five scoring arms; the CPU, scikit-learn and numpy are enough. No public test of the question was found (Novelty check). Its parts are published: OddBall's line-distance score, a one-sided Isolation Forest and Isolation Forest itself.

### 2. Regular timing against density

At a given clock, a dense random burst also has few distinct gaps. Does MG-t separate bursts with regular gaps from random bursts of the same size and span? A score that compares the observed number of distinct gaps with the number expected for a random burst of that count, span and clock would separate them by design. RSC-SPOTTER (Costa et al., KDD 2015) makes the same kind of comparison for social-media posts, by simulating gaps for each account's post count.

It is not the primary study because at TabFormer's one-minute clock much of the answer follows from counting, and the interesting case, a seconds-level clock like the AFI's, cannot be built from minute data without inventing the seconds. The chosen design keeps it as a secondary check: random bursts of the same size and span as each printed template.

### 3. Distinct counts against entropy

The paper says counting distinct values is simpler than entropy "and still very effective, as we show later" (p3), and never shows it. This study would compare the distinct count, the Shannon entropy of the gap and amount values, and the corrected conditional entropy that Chu et al. (ACSAC 2010) used on posting delays, each as the y-axis of MG-t and MG-$.

It was not chosen because it tests the form of a feature and not the detection step, and Chu et al. already showed that entropy works for posting delays. For the same cost it would tell an expert less than candidate 1.

### 4. Camouflage by jitter

A fraudster can vary amounts by a cent and timing by a minute. How fast does each feature lose planted bursts as the jitter grows, and do binned counts hold up?

It was not chosen because a raw distinct count fails by construction once the jitter exceeds one unit of the clock or the currency. The open part is the binned version, whose bin widths would be a new tuning choice for which the paper gives no value. FRAUDAR's camouflage argument (KDD 2016, the paper's reference 10) concerns graphs and does not transfer directly.

### 5. Sock-puppet rings seen from the merchant

The paper's insight names sock-puppet cards that each make the same small charge at the same few merchants (pages 2 and 3), yet every Venn label needs MG-t on a single card. This study would compute the same four features per merchant-day (transactions, distinct cards, distinct amounts, median amount) and test them on CardHistory-Fraud's network testing waves, which probe 20 to 60 cards at one small online shop within hours.

It was not chosen now because the per-card side of the comparison is known in advance: each waved card carries one or two probes, which no per-card heatmap can mark. Only the merchant side is open. It is the study to run after candidate 1, which already uses the CardHistory-Fraud data as a secondary test bed. Lockstep across accounts is well studied on graphs (CopyCatch 2013, CatchSync 2014); the new part would be FRAUDGUESS's features computed per merchant.

### 6. Table 2 on public data

Does Isolation Forest on a few features come close to a supervised model on all fields, as Table 2 reports for the AFI?

It was not chosen because, by the CardHistory-Fraud card's account, 96% of TabFormer's native fraud from 2018 to 2020 is purchases abroad. A supervised model would win on that one field, and the comparison would say little about lockstep features. Table 2 also scores transactions on label-chosen features, which is not what FRAUDGUESS-D does.

### 7. Window and clock sweep

How much do the marked sets change between card-day, card-week and card-month windows, and between 1, 5, 15 and 60 minute clocks?

It is descriptive, with no mechanism to confirm or refute, and was not chosen. The chosen design keeps the card-day window as a sensitivity check.

### 8. gen2Out as the automation

gen2Out is the authors' other named method. Would its micro-cluster scoring recover the analyst's marks better than Isolation Forest?

The repository has no license, so gen2Out would have to be reimplemented from its paper: Isolation Forest scores at 12 sampling rates times 10 trials for 590,698 card-months, rotated trees grown on whole subsamples, then DBSCAN grouping with a radius to choose. That does not fit about 4 CPU hours plus a clean rerun, and the reimplementation could not be checked against the authors' code. The chosen study records it as a limitation.

## Novelty check

Searched on 30 Nov 2026. Raw outputs are in `private/novelty/`.

Citing papers. Semantic Scholar's citation list for arXiv:2509.15493 has one entry: Sharma, "AI-Powered Fraud Detection in Banking: A Big Data Analytics Perspective", JIDMIS 2026, https://doi.org/10.59543/jidmis.v3.1616, a review whose abstract does not mention FRAUDGUESS's method. Semantic Scholar records the paper itself as an arXiv preprint with no other venue (paper id 37f458e9890a164a2c554e8ba8f2d92e76629175).

The authors' later work. Full Semantic Scholar paper lists for Cordeiro (8631174), Lee (151121638) and Faloutsos (1702392), filtered to September 2025 onward, plus their GitHub accounts:

- FraudFox, https://arxiv.org/abs/2603.13014 (March 2026; its journal reference is a 2020 workshop);
- Ferreira and Cordeiro, a comparative evaluation of outlier detection in categorical and mixed data, https://doi.org/10.1007/s10462-026-11687-3;
- RoleMine (CIKM 2026) on call graphs;
- HeatPair, https://github.com/robsoncordeiro/HeatPair_package (13 Oct 2025, no license): heatmap pair plots that draw outliers the user has labelled; it does not detect them;
- gen2Out, https://github.com/mengchillee/gen2Out, repackaged in July 2026 with a heatmap step and per-point group labels; it contains no FRAUDGUESS code.

None of these automates FRAUDGUESS-D or evaluates its features. A GitHub search for "fraudguess" returned no repositories.

Web search (Exa) for automation of FRAUDGUESS's heatmap step returned only the paper and two summary pages (lacuna.tiptreesystems.com, emergentmind.com) that restate it.

Methods the chosen design builds on, all published:

- OddBall, https://doi.org/10.1007/978-3-642-13672-6_40: distance to a least-squares power-law fit between paired features in log-log space, scored in both directions and added to LOF;
- Monotonic anomaly detection, https://arxiv.org/abs/2410.23158: one-sided Isolation Forest by modified path length, shown to help on monotonic attributes when training on normal data only;
- Extended Isolation Forest, https://arxiv.org/abs/1811.02141: score artifacts from axis-parallel cuts;
- Isolation Forest, https://doi.org/10.1109/ICDM.2008.17, as implemented in scikit-learn 1.9.1;
- RSC, https://doi.org/10.1145/2783258.2783294, and Chu et al., https://doi.org/10.1145/1920261.1920265: gap-based detection of automated accounts;
- Ahmed and Shafi, https://arxiv.org/abs/2608.15965: one well-chosen count feature beat Isolation Forest on all six of their temporal-graph datasets.

Public test beds on the same base data. CardHistory-Fraud, https://github.com/Toloka/CardHistory-Fraud and https://huggingface.co/datasets/toloka/CardHistory-Fraud (Apache-2.0, released 24 Nov 2026), plants card-testing bursts, testing waves across cards and legit look-alikes on IBM's TabFormer file. Its reported baselines are supervised. No unsupervised or lockstep-feature result on it was found. Other work on TabFormer: Padhi et al., https://arxiv.org/abs/2011.01843 (the dataset paper), and Stotsky, https://arxiv.org/abs/2503.20477, which describes its fraud as short bursts but evaluates no detector of the FRAUDGUESS kind.

Status of each candidate after the search: candidate 1 is a new test assembled from published parts, with the authors' own planned method as the control; 2 is an integration of RSC-SPOTTER's idea; 3 extends Chu et al.'s entropy feature to a new setting; 4 and 5 are new for FRAUDGUESS but borrow known concepts (camouflage, cross-account lockstep); 6 re-runs the paper's appendix on other data; 7 is a sensitivity analysis; 8 applies the authors' own method.

## Chosen hypothesis

### Question

On FRAUDGUESS's four features, does Isolation Forest, the automation the authors name, recover the card-months an analyst reading the heatmaps would mark, and if not, is the missing piece the one-sided reading?

### Mechanism

The analyst marks one side of each heatmap: card-months with fewer distinct gaps, fewer distinct amounts or a smaller median than card-months with the same number of transactions usually have. The figures show the analyst leaving the sparse top-right point ("1 card") unmarked. Isolation Forest scores how early random axis-parallel cuts separate a row from the rest. Busy card-months with many distinct values sit in a sparse region too, and separate early. If this is what matters, Isolation Forest spends a fixed review budget partly on busy honest card-months and misses card-months that the analyst's reading would rank first.

### Hypothesis

If the one-sided reading is what Isolation Forest lacks, then on card-months that carry bursts built from the paper's three printed cards, a one-sided residual rule places at least 5 percentage points more of them in the top 100 card-months than Isolation Forest given the same six features. Making each method one-sided should move it by at least 5 points in the same direction. If the one-sided reading is not the reason, each one-sided arm ties its two-sided twin within 5 points.

### Arms

All arms see the same card-months and the same four features (B2 and B3 add two ratios computed from them); none sees a label.

| Arm | Score | Role |
|---|---|---|
| A1 | OddBall's out-line on the MG-t pair (distinct gaps against the number of gaps, log-log least-squares fit on medians of log-spaced bins, as in OddBall), counted only for card-months below the line | the analyst's reading made automatic |
| A2 | the same out-line counted on both sides of the line | separates one-sidedness from fitting a line |
| B1 | Isolation Forest on the four log-scaled features, scikit-learn 1.9.1 defaults | the authors' plan as written |
| B2 | Isolation Forest on six features: the four plus log(transactions) minus log(distinct gaps) and log(transactions) minus log(distinct amounts) | the strongest equally informed control |
| B3 | B2 with the path-length rule of Lenz and van Leeuwen applied to the two ratio features (splits toward higher ratios not counted, splits toward lower ratios counted twice) | Isolation Forest made one-sided |

The Venn labels follow Figure 2b with MG-$ and Small-$ scored like A1 on their own heatmaps; they are reported but do not enter the primary endpoint.

### Data and ground truth

- Base: the IBM TabFormer archive (sha256 e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2), one row per card-month.
- Development slice and evaluation cohort: disjoint sets of users chosen by a hash of the user id; the rule is fixed at the seal, and the cohort is untouched before it.
- Planted bursts, three templates taken from the paper's printed rows: 66 transactions with gaps resampled from the 13 gaps shown for card '93522' and amounts from its printed amounts; 65 transactions with gaps and amounts from card '6269035'; 16 transactions with gaps and amounts from card '5653936'. Each burst goes into one host card-month of the cohort on one day, and its times are cut to whole minutes as TabFormer's are.
- Planted per replicate: a fixed number of bursts per template (the provisional figure is 10, for 30 per replicate), over a fixed number of replicates (provisionally 30), each with its own seed. The protocol fixes both after the development check.

### Primary endpoint

For each arm, recall at 100: the share of a replicate's planted card-months that fall within the top 100 card-months of the cohort ranking. The primary comparison is A1 against B2, paired by planted card-month (each is found or missed by each arm), with a 95% interval from a bootstrap over replicates and an exact McNemar test on the discordant planted card-months. A tie is a difference whose interval lies inside plus or minus 5 points. Score ties at the cut-off count fractionally, as the expected recall under a random order of the tied card-months.

### Outcomes that can be told apart

| Pattern | What it means |
|---|---|
| A1 beats B2 by at least 5; A1 beats A2 by at least 5; B3 beats B2 by at least 5 | the one-sided reading is the missing piece; automate with a one-sided rule |
| A1 and A2 within 5 of each other, both at least 5 above B2; B3 close to B2 | the line fit (conditioning on the number of transactions) matters, not the side |
| all arms within 5 of each other | Isolation Forest is an adequate stand-in on these features |
| B2 beats A1 by at least 5 | the one-sided reading does not explain the analyst's advantage here; a negative finding |
| any other combination | reported as observed, with no claim about the mechanism |

A further diagnostic is the share of each arm's top 100 that lies above the fitted line (busier and more varied than usual). The mechanism predicts a large share for B1 and B2 and a small one for A1.

The result is inconclusive if the interval spans 0 and one margin, or if fewer than 20 planted card-months are found by one of A1 and B2 and missed by the other. GAP.md (Outcomes) defines useful results, ties and failures.

### Secondary measures, descriptive

- recall at 100 per template, and how often the Venn rule gives each template the paper's label;
- planted random bursts with the same count and span as each template, gaps drawn from an exponential with the template's mean gap and amounts from the host card: how many of each arm's top 100 they take (candidate 2), run in separate replicates so they do not change the primary endpoint;
- CardHistory-Fraud as an independent test bed: the same arms on its card-months, recall at 100 of card-months holding a card-testing burst, and the share of each arm's top 100 that holds legit subscriptions or trips;
- IBM's own labels: precision at 100 and average precision of card-months that contain fraud;
- the card-day window in place of the card-month.

### Before the seal

A development run on the development slice must show that the reimplemented heatmaps have the paper's shape (a dense band next to the diagonal and a sparse top-left), that planted bursts fall in the top-left, and that the arms disagree on enough planted card-months. If any of these fails, the design changes before the seal. If every arm finds at least 95% of the planted card-months, or none finds 5%, the burst sizes or the budget are changed and the change is recorded.

### Cost and tractability

Nothing here has been timed; these are estimates. The scout read the whole archive in 43.4 s, so building card-month features is one pass plus a sort per card. Each Isolation Forest fit uses 100 trees of 256 rows, and scoring touches every cohort card-month once per tree. Five arms over 30 replicates should take well under 4 CPU hours, with the same again for the clean rerun. The CardHistory-Fraud data are 312 MB of parquet. Everything runs on this laptop's CPU with free tools, and no model is downloaded.

### What this study is not

It makes no claim about real fraud or about the AFI's data. It does not test gen2Out. Its lockstep cases are bursts built from three printed cards on synthetic transactions. A result describes those bursts at a one-minute clock and no other lockstep pattern.
