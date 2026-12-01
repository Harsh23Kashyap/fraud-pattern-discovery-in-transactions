# Substance

## What an expert learns

At a one-minute clock, on bursts built from the paper's three printed cards and planted into IBM's synthetic transactions, Isolation Forest at library defaults on the paper's four features and two ratios of them, the automation FRAUDGUESS plans for its manual step, put 53.9% of 6,600 planted card-months in a top-100 list against 63.4% for an automatic one-sided reading of the MG-t heatmap; of the forests tried, only the one scored with a one-sided path length on two ratio features reached that reading (66.7%), and without a floor of 10 charges the two-sided forest fell to 13.8% of 1,800 planted card-months (claims C5, C10 and C17).

## Strongest objection

The plants were built to have the property the one-sided rule scores, few distinct gaps for their size, and they are planted in synthetic data at a clock the paper does not use. The comparison may then show only that a rule built around a burst's signature finds that burst. On CardHistory-Fraud's independently built card-testing bursts no arm, A1 included, put a single burst card-month in its top 100 (claim C26).

The evidence answers part of the objection.

- The plants are the paper's own examples of what the analyst marks, so the test asks the paper's question: does the named automation recover what the analyst's reading recovers? It makes no claim that A1 finds fraud. On CardHistory-Fraud, card-months with a fraud row made up 1.0% of A1's top 100 against 4.3% of the population (claim C27).
- The gap is not specific to a hand-built rule. Isolation Forest with a one-sided path length (B3) placed 66.7% of planted card-months, 3.3 points above A1, and found all 841 card-months on which it and the two-sided forest disagreed (claims C10, C11, C14).
- The one-sided rule does not just count transactions. With the same burst sizes and random timing, A1 found 27.7% of 1,200 bursts against 63.4% of lockstep ones (claim C24).
- The study cannot answer whether the ordering holds on real lockstep fraud, at a clock of seconds, for smaller bursts or for a tuned forest. CardHistory-Fraud's bursts of 3 to 7 probes separate no arm, and the institution's data are not available.

A second objection is that the control ran at library defaults. A tuned forest was not run (claim C45). The change that closed the gap was the one-sided path length alone, on the same forest and features (claim C10).

## Auditor verdict

Accept. The auditor, who produced none of the results, traced all 148 shown numbers of claims C1 to C47 to their sources with separate code, recomputing the replicate-based ones from the raw records, and found each equal to its source after rounding.

The package is not thin. The method the paper names for its manual step fails as written here: on the four heatmap features alone, Isolation Forest placed 0.06% of 6,600 planted card-months in its top 100 (claim C16). It reached 53.9% only with two added ratio features and a floor of 10 charges, and it matched the one-sided line rule only once its path length was made one-sided (claims C5, C10 and C17). An author who plans that automation learns which changes it needs (the ratio features, the floor and the one-sided path length) and what each was worth on these bursts. That a one-sided score beats a two-sided detector on one-sided anomalies is the expected direction. The study adds the measured sizes, the collapse of the literal plan and the effect of the floor.

The strongest objection is stated fairly, and its answers hold with one qualifier. Most of the random-timing drop in claim C24 is on card '6269035', whose printed gaps include one of 13,688 s, so its lockstep bursts are runs of gaps under a minute between a few long pauses while its random bursts are spread out. For that card, clustering in time changes along with regularity. On card '93522', with no printed gap over 24 minutes, A1 found 71.0% of 400 random bursts against 87.5% of 2,200 lockstep ones, so the answer that the one-sided rule does not just count transactions stands. FINDINGS.md now states this beside the random-timing result.

These limits apply to the verdict: synthetic data, bursts planted with the property the one-sided rule scores, a validator that is separate context and took the forest path lengths as recorded, CardHistory-Fraud bursts that separate no arm, and a rerun on the same machine. The documentation corrections made during the audit leave every result and category as it was, and CLAIMS.md notes each reworded claim.
