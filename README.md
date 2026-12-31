# Isolation Forest in place of the analyst in FRAUDGUESS

[Study website](https://harsh23kashyap.github.io/fraud-pattern-discovery-in-transactions/)

An independent study of FRAUDGUESS (Cordeiro, Lee and Faloutsos, arXiv 2509.15493v2, https://arxiv.org/abs/2509.15493v2). FRAUDGUESS finds suspicious credit cards with a step done by hand: an analyst marks the top-left corner of three heatmaps of per-card features. Section 3.3 of the paper names Isolation Forest and gen2Out as the planned automation of that step. The paper's code and data are not released, so this repository reimplements the detection step from the text (reproduction mode R2, an independent reimplementation) on IBM's synthetic TabFormer card transactions, and measures Isolation Forest against an automatic version of the analyst's reading. It also holds a static website that replays saved cases from the run.

Sentences in quotation blocks are claims from `claims.json`, shown word for word with their ids.

## Question

> Does Isolation Forest, the automation FRAUDGUESS names for its manual heatmap step, put as many planted lockstep card-months in a top-100 review list as an automatic version of the analyst's one-sided reading? (C1)

PROTOCOL.md fixed the question, the arms, the endpoint and the decision rules, and `results/freeze.json` sealed them before the run.

> The test bed is IBM's synthetic TabFormer transactions: 1,598 held-out users with 19,677,620 transactions in 478,382 card-months, 444,821 of them with at least 10 charges. (C2)

> Each of 220 replicates plants 30 bursts into card-months drawn at random, 10 built from each of the paper's three printed case cards and cut to TabFormer's one-minute clock, for 6,600 planted card-months in all. (C3)

> A1 scores each card-month by how far it lies below the fitted line of the MG-t heatmap, using OddBall's out-line score on one side only. B2, the control, is Isolation Forest at scikit-learn's defaults on the paper's four features plus two ratio features. (C4)

The endpoint is recall at 100: the share of planted card-months that rank among an arm's 100 highest-scoring card-months, with tied scores counted at their expected share under a random order.

## Result

> A1 placed 63.4% of 6,600 planted card-months in its top 100. Isolation Forest (B2) placed 53.9%. (C5)

> A1 minus B2 was 9.5 points, with a 95% interval of 7.3 to 11.8 over 220 replicates, which meets the protocol's target of at least 5 points with the interval above 0. (C6)

> Everything here is measured on synthetic transactions with planted bursts, and none of it is a statement about real fraud or the institution's data. (C43)

The secondary comparisons form one Holm-adjusted family:

> Made one-sided on its two ratio features with the path length of Lenz and van Leeuwen (B3), the forest placed 66.7%, 12.7 points above B2 (95% interval 10.8 to 14.9). (C10)

> B3 and A1 tie under the protocol's 5-point margin, though B3's recall was 3.3 points higher (95% interval 2.4 to 4.1). (C14)

> On the four features alone, Isolation Forest (B1) placed 0.06% of planted card-months in its top 100, and adding the two ratio features raised it by 53.8 points (95% interval 51.5 to 56.0). (C16)

> Without the floor of 10 charges, on all card-months over 60 replicates (1,800 planted card-months), A1 placed 57.8% and B2 13.8%, and 94.3% of B2's top 100 had 3 or fewer transactions. (C17)

On a benchmark that this study did not build, no method found the bursts, and the line rule's list held a smaller share of fraud card-months than the population did:

> On CardHistory-Fraud, an independent benchmark built from the same IBM file, 767 of 448,814 card-months with at least 10 charges hold a card-testing burst of 3 to 7 probes and a purchase, and no arm placed any of them in its top 100, averaged over 10 forest seeds. (C26)

> In that benchmark, card-months with any fraud row made up 4.3% of the card-months with at least 10 charges, 1.0% of A1's top 100 and 4.8% of B2's. (C27)

FINDINGS.md gives every result with its denominators, the control's result beside it, what failed and the limits. CLAIMS.md and `claims.json` hold every sentence the site shows, with its evidence label and the files it rests on.

## What was reproduced, what was extended and measured, what the site does

### Reproduced

The four per-card features, the three heatmaps against the number of transactions and the Venn rule that names the paper's three behaviors were reimplemented from Sections 3.2 and 3.3 and checked on a development slice before the protocol was sealed. BASELINE_FIDELITY.md holds the tolerances, written before the baseline ran, and the decision on the two checks that fell outside them.

> On a development slice of 402 users, the features, heatmaps and Venn rule met the tolerances written before the baseline ran: all 27 unit tests passed, the hand-computed feature cases among them, the heatmaps met 6 of 6 shape rules and the Venn rule was exact on all 8 combinations of marks. (C33)

> Two checks fell outside tolerance: the paper's case-card labels came out for 73, 0 and 6 of 100 planted bursts where 80 were needed, and run time grew with a log-log slope of 1.39 against an upper bound of 1.35. (C34)

> The paper's code and data are not released, so its three discoveries cannot be checked outside the institution. (C41)

### Extended and measured

Six arms ran on the held-out cohort, all sealed before the run. A1 is the one-sided out-line rule on the MG-t heatmap and A2 its two-sided twin. A3 is the same reading measured against the distinct gaps that random timing gives at a one-minute clock. B1 is Isolation Forest on the paper's four features, B2 (the control) adds two ratio features, and B3 is B2's forest with a one-sided path length. The run, its validation and its rerun:

> A separately written validator, which imports none of the study's code, recomputed the primary and secondary results from the raw records: 53 of 53 checks passed and 16 of 16 planted corruptions were caught. (C28)

> The validator is separate context, not independent replication: it was written within the same project, and its author had read the headline numbers. (C29)

> A clean rerun in a fresh environment with caches disabled matched every compared value of the first run exactly: 1,460,443 values, 0 differences. (C30)

> The rerun used the same machine and the same locked library versions, so it does not test the protocol's tolerances for another machine. (C31)

### The site

The site is a static page in `website/`, built with Vite and TypeScript and no framework. Its first screen states the question, the result with its denominator, the control's result and the main limit. Its case desk replays 36 saved planted card-months from the run. A visitor picks an outcome of A1 against B2 and a case, steps through the burst on its minute rule, sees where the card-month sits on the MG-t plane, compares the decisions of A1, B2 and B3, writes a note and downloads a review packet. The page only replays saved outputs and computes nothing that enters the study's numbers. `tools/check_review_packet.py` checks a downloaded packet against the saved run.

## Repository layout

| Path | What it holds |
|---|---|
| `PROTOCOL.md`, `results/freeze.json` | the sealed protocol, and the seal: the sha256 of the protocol, the code, the tests and the environment files |
| `src/fgd/` | the reimplementation and the six arms |
| `scripts/` | the runners; each expensive step writes a gzip receipt under `results/<stage>/receipts/` |
| `tests/` | unit tests |
| `validate/` | the separate validator and the rerun comparison |
| `tools/` | checkers for the claims, the review packet and a deployed copy of the site |
| `results/` | first outputs, receipts, logs, the validation record and the rerun record |
| `website/` | the site's source and its build in `website/dist/` |
| `qa/` | the local QA report, screenshots, axe and Lighthouse summaries, and a saved review packet |
| `environment/` | lockfiles, the pinned inputs and the sandbox profile |
| other documents | SELECTION.md (paper choice), SOURCES.md, READ_COVERAGE.json, GAP.md, IDEAS.md, FEASIBILITY.md, BASELINE_FIDELITY.md, FINDINGS.md, CLAIMS.md, SUBSTANCE.md |

Each code folder has a README of its own.

## Install

You need uv 0.11.31 or later, Python 3 for the checks, Node 24 for the site, network access for the first install, about 700 MB of disk for the environment and about 600 MB for the two datasets. The study ran on macOS (arm64), and every step after the download ran in the macOS sandbox (`sandbox-exec`); `environment/README.md` says what to do on Linux.

```
cd environment
uv sync --frozen
cd ..
environment/.venv/bin/python scripts/fetch_inputs.py --inputs environment/inputs.json
```

`uv sync --frozen` builds `environment/.venv` from `uv.lock` with wheels only: CPython 3.13.14, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, pyarrow 26.0.1, matplotlib 3.11.2 and pytest 9.2.0. `fetch_inputs.py` downloads TabFormer and CardHistory-Fraud into `../../cache/`, relative to the repository root, and keeps a file only if its sha256 matches `environment/inputs.json`.

## Check the saved results

These read only files in this repository and need Python 3 and no download. Each printed PASS on a copy of this release on 1 Dec 2026.

```
python3 tools/check_claims.py
python3 tools/test_check_claims.py
python3 tools/check_review_packet.py qa/exports/review-packet-r1p2.json
python3 tools/test_check_review_packet.py
python3 tools/test_check_hosted.py
```

`check_claims.py` recomputes each number in `claims.json` from the file it comes from. `check_review_packet.py` checks a review packet against the saved replicate records, and the two test scripts plant errors that their checker must reject.

`python3 scripts/check_seal.py` compares every sealed file with `results/freeze.json`. In this copy it prints `changed: PROTOCOL.md` and exits 1. The sealed PROTOCOL.md names a local folder in two command lines (under "Run order and commands" and "Unrun"), and this copy shows `<workspace>` there instead. The rest of PROTOCOL.md and the other 52 sealed files are as sealed. Every sealed runner repeats this check before it starts, so the runners in `scripts/` refuse to start from this copy, and a rerun of the sealed chain needs the sealed PROTOCOL.md, which is kept with the study's private records.

## Tests, validator and rerun

The unit tests need the environment and no data:

```
environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

On 1 Dec 2026 they gave 49 passed and 1 skipped, on this release and on the study's own folder. The skipped test runs the whole chain through the sandbox and needs `FGD_CHAIN_TEST=1`.

The run was one chain, `bash scripts/run_extension_chain.sh 001`: the seal check, the tests, the cohort build, 260 replicates, the analysis and CardHistory-Fraud, with one gzip receipt per step in `results/extension/receipts/`. It took 24 minutes from its first step and peaked at 7.41 GB of memory. The separate validator is `validate/validate_extension.py` (`validate/README.md`). The clean rerun was the same chain into `results/rerun/`, compared field by field by `validate/compare_rerun.py`, which wrote `results/rerun.json`. From this copy, the chain stops at its seal check. The validator also needs the cohort arrays that the chain writes to `work/`, and `compare_rerun.py` needs two file lists of the rebuilt environment that hold local paths and are not published. Their saved outputs are in `results/`.

## Build and preview the site

```
cd website
npm ci
npm run build
npm run check
npm run preview
```

`npm run build` first runs `build/project_data.py`, which writes `public/data.json` only if the separate validation passed, the files it projects still have the sha256 the validation recorded and the clean rerun matched. It then type-checks the code and writes `website/dist/`. On 1 Dec 2026 a build from a copy of this release gave the same bytes as the `website/dist/` in this repository, in all 11 files. `npm run check` runs the projection check, the claims check and the packet checker's test, and `npm run preview` serves `dist/` on 127.0.0.1 only.

`SITE_BASE` sets the base path, by default `./`, so every URL is relative. A host that serves the site at the root of its address should build with `SITE_BASE=/`, so that the 404 page loads its files from any missing path.

`qa/qa-report.json` is the local QA run of the built site: 48 of 48 checks passed, at 1440, 768 and 390 px wide, at 200% and 250% text, by keyboard, through loading, a one-shot 503 and Retry, missing and corrupt data, denied storage, reduced motion, a hidden tab, light and dark schemes, the export read by its checker, the 404 page, axe-core and the declared contrast pairs. Its Lighthouse scores come from a localhost lab, not from hosted PageSpeed. A spoken screen-reader session and a usability study with people were not done. The QA runner is not part of this repository.

## Evidence labels

Every claim carries one or more of these labels, and a claim carries a label only if all of it has that status.

- `locally frozen`: fixed in PROTOCOL.md and sealed in `results/freeze.json` before the run.
- `actual local execution`: computed by the sealed code on the study's laptop, with a receipt.
- `authored diagnostic`: measured on bursts this study built and planted, not on a natural test set.
- `separately implemented local validation`: recomputed from the raw records by `validate/`, which imports no study code; separate context, not independent replication.
- `clean rerun`: matched exactly by the rerun in a fresh environment with caches disabled, on the same machine.
- `unrun`: not run here. The statements about the paper (C38 to C42) carry it, because this study ran none of the paper's experiments.

## Limits

- The data are synthetic and the bursts are planted (C43). TabFormer comes from a simulator, and the bursts are built from three printed cards.
- TabFormer records time to the minute and the unit is the card-month, where the paper's clock is seconds or finer and its window is not stated. At this clock the busiest card-months fall below the fitted MG-t line and fill most of the one-sided rule's list.
- The plants have the property the one-sided rule scores, few distinct gaps for their size, as the paper's own examples do. The advantage is shown only for bursts of this kind, and B3 reaches A1's recall once the forest is one-sided.
- Isolation Forest ran only at library defaults, and tuned settings, other review budgets and finer clocks were not run (C45). gen2Out was not tested (C44).
- A2 never differed from A1, so the line rules cannot separate the side of the line from the line itself (C46).
- The floor of 10 charges, A3 and the number of replicates were chosen on the development slice after its results were seen.
- The validator is separate context, not independent replication (C29), and the rerun ran on the same machine (C31).
- From this public copy the sealed chain cannot be rerun, as explained under "Check the saved results".

## Licenses and credits

The study's code, documents and outputs are under the MIT License (`LICENSE`). The fonts (SIL Open Font License 1.1), the icon path data (ISC and MIT) and Vite's preload helper (MIT) keep their own licenses, listed in THIRD_PARTY_NOTICES.md. Neither dataset is included; DATA_AND_LICENSES.md gives their sources, versions, hashes and licenses (both Apache-2.0).

The study builds on FRAUDGUESS by Robson L. F. Cordeiro, Meng-Chieh Lee and Christos Faloutsos; IBM's TabFormer transactions, generated with Altman's simulator; CardHistory-Fraud by Toloka; OddBall's out-line score by Akoglu, McGlohon and Faloutsos; the one-sided path length of Lenz and van Leeuwen; and scikit-learn's Isolation Forest. The site's design review used Unslop by Damir Sokolovsky (CC BY 4.0).

Built by Harsh Kashyap.

An independent study of FRAUDGUESS (arXiv 2509.15493v2); not affiliated with or endorsed by its authors.
