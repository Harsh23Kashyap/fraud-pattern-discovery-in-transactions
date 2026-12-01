# Sources

Every source this package read or depends on, with its version, license and what it was used for. Fetches were made on 30 Nov 2026 unless a row says otherwise. Raw API answers, search results and downloaded files are kept in `private/` (`private/papers/`, `private/src-clone/`, `private/novelty/`, `private/reading/`) and are never published.

## The paper

| Source | Version and hash | License | Used for |
|---|---|---|---|
| FRAUDGUESS: Spotting and Explaining New Types of Fraud in Million-Scale Financial Data, Cordeiro, Lee, Faloutsos. https://arxiv.org/abs/2509.15493v2 | arXiv v2 of 4 Oct 2025. PDF `private/papers/fraudguess-arxiv-2509.15493v2.pdf`, sha256 3ea8bb70943bd15cc1c29d0ea39ba1b56442c61da869a1f96dec750ed7f36745, 8 pages, 7,868,419 bytes | arXiv non-exclusive distribution license 1.0 (private copy only) | Read in full: all 8 pages, Figures 1 to 5, Tables 1 and 2, Algorithm 1, Appendix A |
| The same paper's LaTeX source, https://arxiv.org/src/2509.15493v2 | `private/papers/arXiv-2509.15493v2.tar.gz`, sha256 5e5a8035e39a10d0221637ac6f6bccb00c8f9bfc567a8c14e98806e9339f19f3, 7,666,782 bytes (the uncompressed tar is 8,417,280 bytes, sha256 805c25d9d31195f57eac22f1d85547d1746b4df2468ccfa20b18252a89d3c112) | arXiv non-exclusive distribution license 1.0 | Every `.tex` file read; figure files opened at full resolution where the PDF rendering was too small to read the dashboards' spreadsheets and axes |

The paper's code and synthetic data are not released. The paper says so on page 1 and again on page 7 ("Pending approval by the AFI"). A GitHub repository search for "fraudguess" returned 0 results on 30 Nov 2026; neither the first author's GitHub account (robsoncordeiro) nor the second author's (mengchillee) lists a FRAUDGUESS repository. The study is therefore an independent reimplementation (R2).

## Code read

| Repository | Commit | License | Files read | Used for |
|---|---|---|---|---|
| IBM TabFormer, https://github.com/IBM/TabFormer | ebb7cd68ee1897599568107740bc452104bbbaf8 (3 Feb 2022), cloned without the Git LFS data | Apache-2.0 (standard text, sha256 c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4) | README.md, data/credit_card/README.md, dataset/card.py, main.py, args.py, misc/utils.py, setup.yml, LICENSE, misc/cc_trans_dataset.png | How the authors of the data parse time (Year, Month, Day plus HH:MM), amounts (leading "$" stripped) and the fraud label |
| scikit-learn 1.9.1, wheel `scikit_learn-1.9.1-cp314-cp314-macosx_12_0_arm64.whl` from PyPI, kept in the shared `cache/wheels/` | wheel sha256 8893bc6331f60f18d4ac75e12ed356e2dcf6a564bf767918b5b7ca54c8c8be49; tag 1.9.1 is commit 866c0f51e7560ef0303cbcc5f159df5382ea9e3f | BSD-3-Clause | `sklearn/ensemble/_iforest.py` to the end, `_bagging.py` (helpers and BaseBagging), `_base.py` (estimator seeding and job split), `_bootstrap.py`, `tree/_classes.py` (BaseDecisionTree._fit, ExtraTreeRegressor defaults), and `tree/_splitter.pyx` from the 1.9.1 tag (sample filtering and the random split) | Isolation Forest is the automation the paper names for its manual step and the method of its Table 2; the code fixes how it splits, subsamples and scores |
| Toloka CardHistory-Fraud, https://github.com/Toloka/CardHistory-Fraud | 6057b622462f274853c08bf4a0730bc947e6c975 (25 Nov 2026) | Apache-2.0, with a NOTICE file | README.md, NOTICE, CITATION.cff, requirements.txt, generator/build.py and generator/make_dataset.py to the end, evaluate.py | An independent benchmark built on the same IBM archive, with planted card-testing bursts, testing waves across cards and legit look-alikes; considered as a second test bed (IDEAS.md) |
| gen2Out, https://github.com/mengchillee/gen2Out | 0a88d57b11dbc7e04f6570781470ae1230d15abc (17 Jul 2026) | No LICENSE file: read only, nothing copied | README.md, gen2out/gen2out.py, gen2out/main.py, pyproject.toml, requirements.txt, run_install.sh, makefile; gen2out/iforest.py skimmed for its rotation step | The second automation the paper names; checked whether its 2026 update automates FRAUDGUESS (it does not) and what it would cost to reimplement |
| HeatPair_package, https://github.com/robsoncordeiro/HeatPair_package | 02c9989d112a66424c01f883e3febbfcb93a79c3 (13 Oct 2025) | No LICENSE file: read only, nothing copied | README.md, plot.py, makefile, plot.png | Later work by the first and last authors: a pair-plot of heatmaps that draws outliers the user already labelled; it does not detect them |

## Data

| Source | Version and hash | License | Used for |
|---|---|---|---|
| IBM TabFormer card transactions, `transactions.tgz` from https://media.githubusercontent.com/media/IBM/TabFormer/main/data/credit_card/transactions.tgz, in the shared `cache/tabformer/` | sha256 e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2, 278,576,638 bytes, matching the Git LFS pointer at commit ebb7cd6 | Apache-2.0 (the repository's license; no separate data license) | The test bed. Only the scout's whole-file counts were seen; no per-card data was read in this stage |
| CardHistory-Fraud dataset card and fingerprint, https://huggingface.co/datasets/toloka/CardHistory-Fraud | dataset revision 71136b34bbb14fc7b6e96de86f3a8dc9c6d9ef2a; README.md and FINGERPRINT.json only (data files not downloaded; the 13 data parts total 312 MB) | Apache-2.0 | Pattern counts, splits, library versions and the sha256 of IBM's CSV that a rebuild must match (68c438319cf27614d5564b7b520814036f0d7e087b3a17d8c15081848e0f02de) |

## Papers read for context

| Paper | Version and hash | What was read | Used for |
|---|---|---|---|
| Altman, Synthesizing Credit Card Transactions, https://arxiv.org/abs/1910.03033 | v1, sha256 aa3b145438d6616911cfed236a7da6a52de9a696c869cf31b4e1af47088273b3 | All 7 pages | How the data's fraud was generated: fraudster agents with schedules, plus fraud at random times on each consumer's cards |
| Padhi et al., Tabular Transformers for Modeling Multivariate Time Series, https://arxiv.org/abs/2011.01843 | v2, sha256 0615b65c8fcea9a1554b3578ed94305b0a70ac689fd2f568d309a48f7adcb8aa | Section 2.3 (dataset and fraud task) | The dataset's description; it says 20,000 users where the archive has 2,000 |
| Stotsky, Development of New Methods for Detection and Control of Credit Card Fraud Attacks, https://arxiv.org/abs/2503.20477 | v1, sha256 78df087d19b16c1b0fabd75a70bbf30a2d8a5ece8256012af11e07ef6d6d6a19 | All 5 pages | A reading of the same 24.4M transactions that describes their fraud as short bursts with high rates |
| Lenz and van Leeuwen, Monotonic anomaly detection, https://arxiv.org/abs/2410.23158 | v3 of 1 Sep 2026, sha256 fb307dc24ab6d715b0a633d61664fd53d29fb815ce5acf70aad0ea5d136340d7 | Abstract, Section 3 (including 3.3 on Isolation Forest), conclusion | Prior work on one-sided scoring: a path-length rule that makes Isolation Forest count only one direction of a monotonic attribute |
| Akoglu, McGlohon, Faloutsos, OddBall: Spotting Anomalies in Weighted Graphs, PAKDD 2010, https://doi.org/10.1007/978-3-642-13672-6_40 (camera-ready PDF https://www.andrew.cmu.edu/user/lakoglu/pubs/OddBall_cameraready.pdf) | camera-ready PDF sha256 8a9fb527413b7d7f6b9976e681d260af93f7b21d8f5482a446aa9efe3dece2c6 | Sections 3.2 and 3.3 | The out-line score (distance to a power-law fit on paired features in log-log space), the basis of the one-sided rule proposed in IDEAS.md |

## Related work checked by metadata or excerpt

These were found in the novelty search. Identifiers were confirmed through the Crossref API or the arXiv API on 30 Nov 2026; "excerpt" means only the passage returned by a web search was read.

| Work | Identifier | How it was read |
|---|---|---|
| Hariri, Carrasco Kind, Brunner, Extended Isolation Forest, IEEE TKDE 2021 | https://doi.org/10.1109/TKDE.2019.2947676, https://arxiv.org/abs/1811.02141 | Excerpt (score-map artifacts of axis-parallel cuts) |
| Liu, Ting, Zhou, Isolation Forest, ICDM 2008 | https://doi.org/10.1109/ICDM.2008.17 | Metadata; the mechanism was read in the scikit-learn code |
| Lee, Shekhar, Faloutsos, Hutson, Iasemidis, gen2Out, IEEE BigData 2021 | https://doi.org/10.1109/BigData52589.2021.9671550, https://arxiv.org/abs/2109.02704 | Metadata and the repository README |
| Vinces, Cordeiro, Faloutsos, McCatch, ICDE 2024 | https://arxiv.org/abs/2403.08027 | Read by the scout stage; not re-read |
| Jiang, Cordeiro, Akoglu, D.MCA, ICDM 2022 | https://doi.org/10.1109/ICDM54844.2022.00119 | Metadata |
| Costa, Yamaguchi, Traina, Traina, Faloutsos, RSC, KDD 2015 | https://doi.org/10.1145/2783258.2783294 | Excerpt (RSC-SPOTTER compares a user's gap histogram with gaps simulated for the same count) |
| Chu, Gianvecchio, Wang, Jajodia, Who is tweeting on Twitter, ACSAC 2010; extended in IEEE TDSC 2012 | https://doi.org/10.1145/1920261.1920265, https://doi.org/10.1109/TDSC.2012.75 | Excerpt (corrected conditional entropy of inter-tweet delays as an automation signal, on accounts with at least 100 tweets) |
| Beutel et al., CopyCatch, WWW 2013 | https://doi.org/10.1145/2488388.2488400 | Metadata |
| Jiang et al., CatchSync, KDD 2014 | https://doi.org/10.1145/2623330.2623632 | Metadata |
| Hooi et al., FRAUDAR, KDD 2016 (the paper's reference 10) | https://doi.org/10.1145/2939672.2939747 | Metadata |
| Song, Wu, Jermaine, Ranka, Conditional Anomaly Detection, IEEE TKDE 2007 | https://doi.org/10.1109/TKDE.2007.1009 | Metadata |
| Sharma, AI-Powered Fraud Detection in Banking: A Big Data Analytics Perspective, JIDMIS 2026 (the only paper Semantic Scholar lists as citing FRAUDGUESS) | https://doi.org/10.59543/jidmis.v3.1616 | Abstract through Semantic Scholar |
| Ferreira and Cordeiro, A comparative evaluation of outlier detection in categorical and mixed data, Artificial Intelligence Review 2026 | https://doi.org/10.1007/s10462-026-11687-3 | Metadata |
| Butler, Fan, Faloutsos, FraudFox, arXiv March 2026 | https://arxiv.org/abs/2603.13014 | Metadata |
| Gopalakrishnan, SilIF, arXiv May 2026 | https://arxiv.org/abs/2605.26135 | Excerpt (Isolation Forest variant for transaction fraud, with Precision@k) |
| Ahmed and Shafi, Beat the Counter First, arXiv August 2026 | https://arxiv.org/abs/2608.15965 | Excerpt (a single count feature beat Isolation Forest on all 6 of their datasets) |
| Sajja, Synthetic Tabular Generators Fail to Preserve Behavioral Fraud Patterns, arXiv April 2026 | https://arxiv.org/abs/2604.13125 | Excerpt (gap and burst statistics as fraud fingerprints) |
| Visa, Guidance to Guard Against Enumeration Attacks and Account Testing Schemes | https://usa.visa.com/content/dam/VCOM/global/support-legal/documents/visa-guidance-to-guard-against-enumeration-attacks.pdf | Excerpt (account testing: one to two low-amount transactions per account) |

## Search services

| Service | Queries | Raw output |
|---|---|---|
| Semantic Scholar Graph API | paper record and citations of arXiv:2509.15493; author records and full paper lists of Robson L. F. Cordeiro (8631174), Meng-Chieh Lee (151121638) and Christos Faloutsos (1702392) | `private/novelty/s2_*.json` |
| GitHub REST API | repository search "fraudguess", "fraud-guess", "FraudGuess transactions"; user search "robson cordeiro"; repository metadata and file trees of the repositories above | `private/novelty/gh_*.json` |
| Crossref and arXiv APIs | identifier checks for the related work | `private/novelty/crossref_checks.json`, `private/novelty/arxiv_*.xml` |
| Exa web search | automation of FRAUDGUESS's heatmap step; distinct-count features for lockstep fraud; OddBall; Extended Isolation Forest; gap-based bot detection; entropy of posting delays; Isolation Forest on TabFormer; card-testing detection; planted fraud on TabFormer; one-sided scoring with Isolation Forest | results quoted where used |

## Statements about the data read but not checked here

These were read in third-party documents. No per-card data was opened to check them, and they are recorded so the exposure ledger is complete.

- The CardHistory-Fraud dataset card says 96% of IBM's own fraud in the test years (July 2018 to March 2020) is a purchase abroad.
- The README of https://github.com/masenka31/fraud-benchmark (read as a search excerpt) says almost all fraud in its validation and test periods has Merchant State Italy.
- The README of https://github.com/sflender/pragma-ffm (read as a search excerpt) says the fraud rate swings by year and that 2020 has no fraud.

## Rules applied to these sources

- The paper PDF and its source stay in `private/`; no text or figure is copied into public files. Numbers quoted from its figures are cited to the figure.
- Apache-2.0 and BSD-3-Clause code may be used with its license and notice kept. No such code has been copied yet.
- gen2Out and HeatPair have no license. They are read only, and any idea taken from them is reimplemented from published descriptions.
