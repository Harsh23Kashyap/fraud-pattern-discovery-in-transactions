# Claims

`claims.json` holds every sentence and number meant for the site or the email, in the exact wording to show. This file lists the same 47 claims with their labels, evidence pointers and display values. The site shows a claim only word for word, and every number on the site must be one of a claim's display values or, for structural numbers such as step numbers, a line of `website/claims-allow.txt`. A sentence that the site or the email needs and that is missing here gets a new claim first.

## Labels as used here

- `actual local execution`: computed on this laptop by the sealed code, with a receipt.
- `authored diagnostic`: measured on bursts this study built and planted, not on a natural test set.
- `separately implemented local validation`: recomputed from the raw records by `validate/`, which imports no producer code. It is separate context, not independent replication.
- `clean rerun`: matched exactly by the rerun in a fresh environment with caches disabled, on the same machine.
- `locally frozen`: fixed in PROTOCOL.md and sealed in `results/freeze.json` before the run.
- `unrun`: not run here. The paper's own statements (C38 to C42) carry this label because this study ran none of them. Their evidence is the reading notes in GAP.md, SOURCES.md and BASELINE_FIDELITY.md (Reported), since the paper PDF stays in `private/`.

A claim carries a label only if all of it has that status. Three things were not checked by the validator, so claims built on them have no validation label: the top-100 make-up of B1, B2 and B3 beyond the planted share, the CardHistory-Fraud results and the findings-stage tabulation in `results/findings/tables.json`.

## Checking

From the package root, `python3 tools/check_claims.py` resolves every evidence pointer, recomputes each display value from the source named in `tools/claim-values.json` with the stated rounding, and checks that the site's number scanner would find no number in a claim's text outside its display values. On 1 Dec 2026 it printed `PASS claims check: 47 claims, 148 display values checked, 0 problem(s)`. `python3 tools/test_check_claims.py` plants seven errors in a scratch copy (a wrong number, an unbacked number, a label outside the vocabulary, a dangling pointer, a dropped sign, a source missing from the evidence, a maximum replaced by one arm) and printed `PASS planted errors: 0 missed`.

Evidence pointers are a file path, then `#` and either a JSON pointer into a `.json` file or a heading of a `.md` file.

## Question, setting and arms

### C1

> Does Isolation Forest, the automation FRAUDGUESS names for its manual heatmap step, put as many planted lockstep card-months in a top-100 review list as an automatic version of the analyst's one-sided reading?

- Label: locally frozen
- Evidence: `PROTOCOL.md#Question`, `results/freeze.json#/files/PROTOCOL.md`, `results/extension/run-001/analysis.json#/settings/k`
- Display values: 100

### C2

> The test bed is IBM's synthetic TabFormer transactions: 1,598 held-out users with 19,677,620 transactions in 478,382 card-months, 444,821 of them with at least 10 charges.

- Label: actual local execution; separately implemented local validation; clean rerun
- Evidence: `results/extension/cohort-001/cohort.json#/cohort_users`, `results/extension/cohort-001/cohort.json#/cohort_rows`, `results/extension/cohort-001/cohort.json#/card_months_charges`, `results/extension/cohort-001/cohort.json#/card_months_charges_n_ge_10`, `results/extension/run-001/analysis.json#/primary/population`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 1,598, 19,677,620, 478,382, 444,821, 10

### C3

> Each of 220 replicates plants 30 bursts into card-months drawn at random, 10 built from each of the paper's three printed case cards and cut to TabFormer's one-minute clock, for 6,600 planted card-months in all.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/settings/replicates`, `results/extension/run-001/analysis.json#/settings/per_template`, `results/extension/run-001/analysis.json#/primary/planted_units`, `PROTOCOL.md#Plants`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 220, 30, 10, 6,600

### C4

> A1 scores each card-month by how far it lies below the fitted line of the MG-t heatmap, using OddBall's out-line score on one side only. B2, the control, is Isolation Forest at scikit-learn's defaults on the paper's four features plus two ratio features.

- Label: locally frozen
- Evidence: `PROTOCOL.md#Arms`, `PROTOCOL.md#Control`, `results/freeze.json#/files/PROTOCOL.md`
- Display values: none

## Primary result

### C5

> A1 placed 63.4% of 6,600 planted card-months in its top 100. Isolation Forest (B2) placed 53.9%.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/primary/recall_first_points`, `results/extension/run-001/analysis.json#/primary/recall_second_points`, `results/extension/run-001/analysis.json#/primary/planted_units`, `results/extension/run-001/analysis.json#/settings/k`, `results/extension-validation.json#/recomputed/primary`, `results/rerun.json#/matched`
- Display values: 63.4%, 6,600, 100, 53.9%

### C6

> A1 minus B2 was 9.5 points, with a 95% interval of 7.3 to 11.8 over 220 replicates, which meets the protocol's target of at least 5 points with the interval above 0.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/primary/delta_points`, `results/extension/run-001/analysis.json#/primary/ci95`, `results/extension/run-001/analysis.json#/primary/replicates`, `results/extension/run-001/analysis.json#/primary/category`, `results/extension/run-001/analysis.json#/decision_rule/margin_points`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/primary`, `results/rerun.json#/matched`
- Display values: 9.5, 95%, 7.3, 11.8, 220, 5, 0

### C7

> None of 100,000 random sign flips of the replicate means reached the observed difference (p = 1/100,001), and 1,154 planted card-months were found by one arm only, 890 by A1 and 264 by B2.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/decision_rule/sign_flips`, `results/extension/run-001/analysis.json#/primary/p_sign_flip`, `results/extension/run-001/analysis.json#/primary/discordant`, `results/extension/run-001/analysis.json#/primary/only_first`, `results/extension/run-001/analysis.json#/primary/only_second`, `results/extension-validation.json#/recomputed/primary/flips_at_least_observed`, `results/rerun.json#/matched`
- Display values: 100,000, 1/100,001, 1,154, 890, 264
- Note: 1/100,001 is the recorded sign-flip p, 9.9999e-06, written as the count it comes from: 1 plus the 0 flipped means that reached the observed one, over 100,001.

### C8

> Both arms found 3,294 of the 6,600 planted card-months, and neither found 2,152.

- Label: actual local execution; authored diagnostic; clean rerun
- Evidence: `results/findings/tables.json#/first_run/lockstep_primary/A1_vs_B2_found`, `results/findings/tables.json#/first_run/lockstep_primary/planted`, `results/findings/tables.json#/rerun_equal`
- Display values: 3,294, 6,600, 2,152
- Note: From the findings-stage tabulation (`tools/tabulate_findings.py`), which reads the replicate records of both runs and found them equal. Every A1 and B2 top-100 probability in the primary lockstep records is 0 or 1, so found and missed are exact counts. The validator checked the probabilities and the 890 and 264, and these two cells follow from them.

### C9

> With 1,154 discordant card-months against a floor of 20, and the whole 95% interval above the 5-point margin, the result clears the protocol's precision floor.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/primary/discordant`, `results/extension/run-001/analysis.json#/primary/ci95`, `results/extension/run-001/analysis.json#/decision_rule/discordant_floor`, `results/extension/run-001/analysis.json#/decision_rule/margin_points`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/primary`, `results/rerun.json#/matched`
- Display values: 1,154, 20, 95%, 5

## Mechanism and secondary comparisons

### C10

> Made one-sided on its two ratio features with the path length of Lenz and van Leeuwen (B3), the forest placed 66.7%, 12.7 points above B2 (95% interval 10.8 to 14.9).

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/secondary/B3 vs B2/recall_first_points`, `results/extension/run-001/analysis.json#/secondary/B3 vs B2/delta_points`, `results/extension/run-001/analysis.json#/secondary/B3 vs B2/ci95`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/secondary/B3 vs B2`, `results/rerun.json#/matched`
- Display values: 66.7%, 12.7, 95%, 10.8, 14.9

### C11

> B3 found all 841 planted card-months on which it and B2 disagreed.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/secondary/B3 vs B2/discordant`, `results/extension/run-001/analysis.json#/secondary/B3 vs B2/only_first`, `results/extension/run-001/analysis.json#/secondary/B3 vs B2/only_second`, `results/extension-validation.json#/recomputed/secondary/B3 vs B2`, `results/rerun.json#/matched`
- Display values: 841

### C12

> With A1 and B3 both ahead of B2, the protocol's mechanism table attributes Isolation Forest's deficit to the one-sided reading it lacks.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/mechanism_reading`, `results/extension/run-001/analysis.json#/primary/category`, `results/extension/run-001/analysis.json#/secondary/B3 vs B2/category`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/mechanism_reading`, `results/rerun.json#/categories/rerun/mechanism_reading`
- Display values: none

### C13

> B3 is one-sided on both ratios, transactions to distinct gaps and transactions to distinct amounts, so this result does not show whether the gap ratio, the amount ratio or both account for the gain.

- Label: locally frozen
- Evidence: `PROTOCOL.md#Arms`, `results/freeze.json#/files/PROTOCOL.md`
- Display values: none

### C14

> B3 and A1 tie under the protocol's 5-point margin, though B3's recall was 3.3 points higher (95% interval 2.4 to 4.1).

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/secondary/A1 vs B3/delta_points`, `results/extension/run-001/analysis.json#/secondary/A1 vs B3/ci95`, `results/extension/run-001/analysis.json#/secondary/A1 vs B3/category`, `results/extension/run-001/analysis.json#/decision_rule/margin_points`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/secondary/A1 vs B3`, `results/rerun.json#/matched`
- Display values: 5, 3.3, 95%, 2.4, 4.1
- Note: The recorded comparison is A1 minus B3, -3.26 points (-4.08 to -2.41). The claim states it as B3 minus A1, which negates the difference and swaps the interval ends.

### C15

> A3, which compares each card-month with the distinct gaps that random timing gives at a one-minute clock, also tied A1, with a recall 2.9 points higher (95% interval 2.5 to 3.4).

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/secondary/A3 vs A1/delta_points`, `results/extension/run-001/analysis.json#/secondary/A3 vs A1/ci95`, `results/extension/run-001/analysis.json#/secondary/A3 vs A1/category`, `PROTOCOL.md#Arms`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/secondary/A3 vs A1`, `results/rerun.json#/matched`
- Display values: 2.9, 95%, 2.5, 3.4

### C16

> On the four features alone, Isolation Forest (B1) placed 0.06% of planted card-months in its top 100, and adding the two ratio features raised it by 53.8 points (95% interval 51.5 to 56.0).

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/secondary/B2 vs B1/recall_second_points`, `results/extension/run-001/analysis.json#/secondary/B2 vs B1/delta_points`, `results/extension/run-001/analysis.json#/secondary/B2 vs B1/ci95`, `results/extension/run-001/analysis.json#/settings/k`, `PROTOCOL.md#Primary endpoint`, `results/extension-validation.json#/recomputed/secondary/B2 vs B1`, `results/rerun.json#/matched`
- Display values: 0.06%, 100, 53.8, 95%, 51.5, 56.0

### C17

> Without the floor of 10 charges, on all card-months over 60 replicates (1,800 planted card-months), A1 placed 57.8% and B2 13.8%, and 94.3% of B2's top 100 had 3 or fewer transactions.

- Label: actual local execution; authored diagnostic; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/secondary/A1 vs B2, all units/recall_first_points`, `results/extension/run-001/analysis.json#/secondary/A1 vs B2, all units/recall_second_points`, `results/extension/run-001/analysis.json#/secondary/A1 vs B2, all units/replicates`, `results/extension/run-001/analysis.json#/secondary/A1 vs B2, all units/planted_units`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, all/composition_mean/B2/n_le_3`, `results/extension/run-001/analysis.json#/primary/population`, `results/extension/run-001/analysis.json#/settings/k`, `PROTOCOL.md#Secondary measures`, `results/rerun.json#/matched`
- Display values: 10, 60, 1,800, 57.8%, 13.8%, 94.3%, 100, 3
- Note: 94.3% is part of B2's top-100 make-up, which the validator did not check (it needs every unit's forest score). The rerun matched it.

### C18

> The floor was set on the development slice before the seal, where at the slice's budget of 23 it raised B2 from 10.3% to 44.7% of planted card-months.

- Label: actual local execution
- Evidence: `results/dev/run-002/design-check.json#/budget`, `results/dev/run-002/design-check.json#/evaluations/lockstep, card-month, all/recall_points/B2/recall_points`, `results/dev/run-002/design-check.json#/evaluations/lockstep, card-month, n>=10/recall_points/B2/recall_points`, `PROTOCOL.md#Design check and changes before the seal`
- Display values: 23, 10.3%, 44.7%

### C19

> The busiest card-months took most places in A1's and B2's lists: card-months at or above the 99th percentile of transactions made up 75.2% of A1's top 100 and 82.6% of B2's, against 25.5% of A3's.

- Label: actual local execution; authored diagnostic; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/composition_mean/A1/n_ge_p99`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/composition_mean/B2/n_ge_p99`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/composition_mean/A3/n_ge_p99`, `results/extension/run-001/analysis.json#/settings/k`, `PROTOCOL.md#Secondary measures`, `results/rerun.json#/matched`
- Display values: 99th, 75.2%, 100, 82.6%, 25.5%
- Note: B2's share is part of the forest make-up that the validator did not check; the rerun matched it. A1's and A3's shares were recomputed by the validator.

### C20

> Card-months above the MG-t line, with more distinct gaps than the line predicts for their size, made up 0.67% of B2's top 100, so they can explain at most 0.67 of the 2.85 planted card-months per replicate by which B2 trailed A1.

- Label: actual local execution; authored diagnostic; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/composition_mean/B2/above_MG-t_line`, `results/extension/run-001/analysis.json#/primary/delta_points`, `results/extension/run-001/analysis.json#/settings/k`, `results/extension/run-001/analysis.json#/settings/per_template`, `results/rerun.json#/matched`
- Display values: 0.67%, 100, 0.67, 2.85
- Note: 2.85 is A1 minus B2 in points (9.4848) times 30 plants per replicate over 100. 0.67 is B2's above-line share (0.0067) times 100 places. B2's make-up was not validated; the rerun matched it.

## By card and the paper's labels

### C21

> By card, A1 found 87.5% of the bursts built from card '93522', 90.1% of those from card '6269035' and 12.5% of those from card '5653936'. B2 found 86.6%, 73.2% and 1.9%.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/recall_by_template_points/A1`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/recall_by_template_points/B2`, `PROTOCOL.md#Plants`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 87.5%, 93522, 90.1%, 6269035, 12.5%, 5653936, 86.6%, 73.2%, 1.9%

### C22

> No arm found more of the bursts built from the 16-transaction card '5653936' than A1 and A2, which each found 12.5%.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/recall_by_template_points`, `PROTOCOL.md#Plants`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 16, 5653936, 12.5%
- Note: 12.5% is the highest recall for card '5653936' over the six arms (A1 and A2, 12.545%). The audit stage reworded the claim, which said "in more than 12.5%", because 12.545% is more than 12.5%.

### C23

> With the paper's Venn rule and a fixed top-100 marking rule, bursts from card '93522' got its paper label, Double Machine-gun, in 71.8% of plants, those from card '6269035' its label, Penny Hunter, in 0% and those from card '5653936' its label, Bursty Poster, in 12.5%.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/venn`, `results/extension/run-001/analysis.json#/settings/k`, `PROTOCOL.md#Plants`, `PROTOCOL.md#Arms`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 100, 93522, 71.8%, 6269035, 0%, 5653936, 12.5%

## Random-timing bursts

### C24

> Bursts with random timing, the same sizes and the host's own amounts were found less often by the two arms that read only transactions and gaps: A1 found 27.7% of 1,200 such bursts against 63.4% of lockstep ones, and A3 35.7% against 66.3%.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/random, card-month, n>=10/recall_points/A1`, `results/extension/run-001/analysis.json#/descriptive/random, card-month, n>=10/recall_points/A3`, `results/extension/run-001/analysis.json#/descriptive/random, card-month, n>=10/planted_units`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/recall_points/A1`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/recall_points/A3`, `PROTOCOL.md#Plants`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 27.7%, 1,200, 63.4%, 35.7%, 66.3%

### C25

> B3 found random-timing bursts almost as often as lockstep ones, 64.5% against 66.7%. Those bursts reuse the host's amounts, which raises the ratio of transactions to distinct amounts that B3 also reads, so this comparison does not isolate timing for B3.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/descriptive/random, card-month, n>=10/recall_points/B3`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/recall_points/B3`, `PROTOCOL.md#Plants`, `PROTOCOL.md#Arms`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 64.5%, 66.7%

## CardHistory-Fraud

### C26

> On CardHistory-Fraud, an independent benchmark built from the same IBM file, 767 of 448,814 card-months with at least 10 charges hold a card-testing burst of 3 to 7 probes and a purchase, and no arm placed any of them in its top 100, averaged over 10 forest seeds.

- Label: actual local execution; clean rerun
- Evidence: `results/extension/run-001/cardhistory.json#/populations/n>=10/units`, `results/extension/run-001/cardhistory.json#/populations/n>=10/units_with/burst`, `results/extension/run-001/cardhistory.json#/populations/n>=10/mean_over_seeds`, `results/extension/run-001/cardhistory.json#/seed_replicates`, `results/extension/run-001/cardhistory.json#/k`, `PROTOCOL.md#Secondary measures`, `results/rerun.json#/matched`
- Display values: 767, 448,814, 10, 3, 7, 100
- Note: CardHistory-Fraud is outside the validation scope. The rerun matched every field of `cardhistory.json`.

### C27

> In that benchmark, card-months with any fraud row made up 4.3% of the card-months with at least 10 charges, 1.0% of A1's top 100 and 4.8% of B2's.

- Label: actual local execution; clean rerun
- Evidence: `results/findings/tables.json#/cardhistory_unit_shares/n>=10/fraud`, `results/extension/run-001/cardhistory.json#/populations/n>=10/mean_over_seeds/A1/fraud_share_at_k`, `results/extension/run-001/cardhistory.json#/populations/n>=10/mean_over_seeds/B2/fraud_share_at_k`, `results/extension/run-001/cardhistory.json#/k`, `PROTOCOL.md#Inclusion and exclusion`, `results/rerun.json#/matched`
- Display values: 4.3%, 10, 1.0%, 100, 4.8%
- Note: 4.3% is 19,331 of 448,814 card-months, from the findings-stage tabulation.

## Validation, rerun and seal

### C28

> A separately written validator, which imports none of the study's code, recomputed the primary and secondary results from the raw records: 53 of 53 checks passed and 16 of 16 planted corruptions were caught.

- Label: separately implemented local validation
- Evidence: `results/extension-validation.json#/passed`, `results/extension-validation.json#/checks`, `results/extension-validation.json#/corruption_tests`, `results/extension-validation.json#/recomputed`, `results/extension-validation.json#/independence`
- Display values: 53, 16

### C29

> The validator is separate context, not independent replication: it was written within the same project, and its author had read the headline numbers.

- Label: separately implemented local validation
- Evidence: `results/extension-validation.json#/independence`
- Display values: none

### C30

> A clean rerun in a fresh environment with caches disabled matched every compared value of the first run exactly: 1,460,443 values, 0 differences.

- Label: clean rerun
- Evidence: `results/rerun.json#/matched`, `results/rerun.json#/values_compared`, `results/rerun.json#/differences`, `results/rerun.json#/environment`
- Display values: 1,460,443, 0

### C31

> The rerun used the same machine and the same locked library versions, so it does not test the protocol's tolerances for another machine.

- Label: clean rerun
- Evidence: `results/rerun.json#/tolerances`, `results/rerun.json#/environment`, `PROTOCOL.md#Rerun tolerance`
- Display values: none

### C32

> The protocol, code, tests and environment files were sealed by hash before any feature, label or method output was computed for the evaluation cohort on its own; before that, its rows had entered only counts over the whole archive.

- Label: locally frozen
- Evidence: `results/freeze.json#/sealed_at`, `results/freeze.json#/files`, `results/exposure-ledger.md`
- Display values: none
- Note: Before the seal the scout computed counts over the whole archive, cohort users included, such as the number of fraud rows and quantiles of transactions per card-month (`results/exposure-ledger.md`). The audit stage added the second half of the sentence, which said only "before any feature, label or method output of the evaluation cohort was computed".

## Baseline against the paper, and cost

### C33

> On a development slice of 402 users, the features, heatmaps and Venn rule met the tolerances written before the baseline ran: all 27 unit tests passed, the hand-computed feature cases among them, the heatmaps met 6 of 6 shape rules and the Venn rule was exact on all 8 combinations of marks.

- Label: actual local execution
- Evidence: `results/baseline/run-001/dev-slice.json#/dev_users`, `results/baseline/run-001/baseline.json#/shapes/card-month, charges only (primary)/criteria`, `BASELINE_FIDELITY.md#Verdict`, `BASELINE_FIDELITY.md#Tolerance`, `results/preflight/logs/pytest-003.log`
- Note: 27 is the whole test suite at the baseline stage (`pytest-003`: 27 passed); 7 of those tests, in `tests/test_features.py`, are the hand-computed feature cases that the R1 tolerance names. The audit stage reworded the claim, which said "the features passed 27 of 27 unit tests".
- Display values: 402, 27, 6, 8

### C34

> Two checks fell outside tolerance: the paper's case-card labels came out for 73, 0 and 6 of 100 planted bursts where 80 were needed, and run time grew with a log-log slope of 1.39 against an upper bound of 1.35.

- Label: actual local execution
- Evidence: `results/baseline/run-001/baseline.json#/placement_criteria`, `results/baseline/run-001/baseline.json#/plants_per_template`, `results/baseline/run-001/scaling.json#/loglog_slope_cpu_min`, `results/baseline/run-001/scaling.json#/criteria`, `BASELINE_FIDELITY.md#Verdict`
- Display values: 73, 0, 6, 100, 80, 1.39, 1.35

### C35

> Computing the heatmap features for 3.2 million transactions took 5.6 s of CPU on the study's laptop, the fastest of 5 runs. Reading the data was not timed, and the paper does not say what its time covers, so the two times cannot be compared.

- Label: actual local execution
- Evidence: `results/baseline/run-001/scaling.json#/sizes`, `results/baseline/run-001/scaling.json#/per_size/3200000/cpu_min_s`, `results/baseline/run-001/scaling.json#/repeats`, `BASELINE_FIDELITY.md#Verdict`, `BASELINE_FIDELITY.md#Ours`
- Display values: 3.2, 5.6, 5
- Note: 3.2 million is the largest size in `scaling.json`, 3,200,000 rows; 5.6 s is the minimum CPU time over 5 repeats.
- Note: The audit stage added the second sentence. The timed step starts from rows already in memory (BASELINE_FIDELITY.md, Ours), and the paper's Section 3.5 and Figure 3 do not say what its time includes.

### C36

> The three line fits and their scores took 0.14 s of CPU per evaluation of about 444,800 card-months, against 1.47 s for Isolation Forest on four features (B1) and 1.37 s for B2 and B3 together.

- Label: actual local execution
- Evidence: `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/cpu_s_mean`, `results/extension/run-001/analysis.json#/descriptive/lockstep, card-month, n>=10/units_mean`
- Display values: 0.14, 444,800, 1.47, 1.37
- Note: 444,800 is the mean population size, 444,823, to the nearest hundred. Timings ran while other packages' jobs shared the machine, the validator only re-averaged them and the rerun excluded them.

### C37

> TabFormer records time to the minute, and at that clock the busiest card-months have fewer distinct gaps than the fitted MG-t line predicts.

- Label: actual local execution
- Evidence: `BASELINE_FIDELITY.md#Verdict`, `results/baseline/investigation-001/investigation.json`
- Display values: none

## The paper

### C38

> FRAUDGUESS (Cordeiro, Lee and Faloutsos, arXiv 2509.15493v2) computes four features per card, draws three heatmaps of them against the number of transactions, and has an analyst mark the cards in the top-left corner of each.

- Label: unrun
- Evidence: `SOURCES.md#The paper`, `GAP.md#Demonstrated`
- Display values: 2509.15493v2

### C39

> The paper names Isolation Forest and gen2Out as the planned automation of that manual step.

- Label: unrun
- Evidence: `GAP.md#Weakness`
- Display values: none

### C40

> It reports three new behaviors in a private dataset from an anonymous financial institution, each shown on the heatmaps and through one card studied in depth: card '93522' with 66 transactions, card '6269035' with 65 and card '5653936' with 16.

- Label: unrun
- Evidence: `GAP.md#Demonstrated`, `SELECTION.md`
- Display values: 93522, 66, 6269035, 65, 5653936, 16
- Note: The audit stage reworded this claim, which said "Its evidence is three case studies of one card each". Besides the three cards studied in depth, the paper shows ellipses over "several" or "tens" of cards on its heatmaps and reports the institution's review of each behavior, without counts (GAP.md, Demonstrated).

### C41

> The paper's code and data are not released, so its three discoveries cannot be checked outside the institution.

- Label: unrun
- Evidence: `SOURCES.md#The paper`, `GAP.md#Reproducible here`
- Display values: none

### C42

> The paper reports that FRAUDGUESS runs in under 10 minutes on 3.2 million transactions on a stock CPU server.

- Label: unrun
- Evidence: `BASELINE_FIDELITY.md#Reported`, `GAP.md#Demonstrated`
- Display values: 10, 3.2

## Limits

### C43

> Everything here is measured on synthetic transactions with planted bursts, and none of it is a statement about real fraud or the institution's data.

- Label: authored diagnostic
- Evidence: `PROTOCOL.md#Application and publication boundary`, `SOURCES.md#Papers read for context`
- Display values: none

### C44

> gen2Out, the paper's second named method, was not tested, because its code has no license and does not fit the compute budget.

- Label: unrun
- Evidence: `PROTOCOL.md#Unrun`, `SOURCES.md#Code read`
- Display values: none

### C45

> Isolation Forest ran only at library defaults, and tuned settings, other review budgets and finer clocks were not run.

- Label: unrun
- Evidence: `PROTOCOL.md#Arms`, `FINDINGS.md#Unrun`
- Display values: none

### C46

> A2, A1's score counted on both sides of the line, never differed from A1 on any of the 6,600 planted card-months, so the line rules cannot separate the side of the line from the line itself.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/a1_vs_a2_structural`, `results/extension-validation.json#/checks`, `results/rerun.json#/matched`
- Display values: 6,600

## Summary sentence for the email

### C47

> On bursts built from the paper's three printed cards and planted into IBM's synthetic transactions, an automatic one-sided reading of the MG-t heatmap placed 63.4% of 6,600 planted card-months in a top-100 list, against 53.9% for Isolation Forest on the paper's four features plus two ratios, and a one-sided path length raised the forest to 66.7%.

- Label: actual local execution; authored diagnostic; separately implemented local validation; clean rerun
- Evidence: `results/extension/run-001/analysis.json#/primary/recall_first_points`, `results/extension/run-001/analysis.json#/primary/recall_second_points`, `results/extension/run-001/analysis.json#/primary/planted_units`, `results/extension/run-001/analysis.json#/secondary/B3 vs B2/recall_first_points`, `results/extension/run-001/analysis.json#/settings/k`, `results/extension-validation.json#/recomputed`, `results/rerun.json#/matched`
- Display values: 63.4%, 6,600, 100, 53.9%, 66.7%
- Note: The audit stage replaced "on the same features plus two ratios" with "on the paper's four features plus two ratios": A1 reads two of the four features, and B2 reads all four plus the two ratios.
