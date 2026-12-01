# Paper selection

Christos Faloutsos, Carnegie Mellon University. Checked on 30 Nov 2026.

## Machine and gate

The study has to run on one Apple M4 Pro laptop: 14 CPU cores, 48 GB RAM, no CUDA GPU, free tools only, about 4 CPU hours for the primary run and the same again for the rerun, and at most 3 GB of working data.

A paper passes the gate only if all six checks hold: authorship (settled by affiliation and co-authors, never by name alone), an open-access text, a runnable or reimplementable artifact, licensed data, a compute fit on this machine, and a scale at which the paper's effect should still appear. Survivors are then scored on substance out of 100: scientific value 30, centrality to his current work 25, extension headroom 20, scale invariance 15, application and fit 10. The scores are judgments made at selection time, not measurements.

## How candidates were found

Semantic Scholar's author record 1702392 lists 990 entries, 74 of them dated 2023 or later; some papers appear twice, as preprint and as published version. The shortlist follows the first research interest on his homepage, "Anomaly and fraud detection in graphs and time series", and adds HybGRAG and a TrustCom 2025 novelty-detection paper, which were listed as possible picks before this check. Authors and dates come from arXiv metadata and from the PDF title blocks where a PDF was read. Licenses come from each repository's LICENSE file, read on 30 Nov 2026.

DBLP, the AAAI proceedings site and the ACM Digital Library answered command-line requests with bot checks or HTTP 403, so they were not used. Where that left a fact unchecked, the entry says so.

FRAUDGUESS is considered first: his homepage lists it as ongoing work, under "Fraud detection in financial networks".

## Candidates

### 1. FRAUDGUESS: Spotting and Explaining New Types of Fraud in Million-Scale Financial Data

arXiv preprint 2509.15493, v1 of 19 Sep 2025 and v2 of 4 Oct 2025, with no venue listed. Authors: Robson L. F. Cordeiro, Meng-Chieh Lee, Christos Faloutsos (3 of 3, last). The v2 title block gives Carnegie Mellon University for all three.

- Text: https://arxiv.org/abs/2509.15493v2, 8 pages, under the arXiv non-exclusive distribution license, so the PDF is kept privately and not redistributed.
- Code: none. The paper says on page 1, and again in its conclusion, that code and synthetic data will be open-sourced pending approval by the anonymous financial institution that owns the data. A GitHub search for "fraudguess" on 30 Nov 2026 returned no repositories.
- Data: the paper's AFI-txns transactions are private. The substitute is the IBM TabFormer synthetic card-transaction set (https://github.com/IBM/TabFormer). The repository's LICENSE is Apache-2.0 and the data file sits in the same repository; no separate data license is stated. Last commit ebb7cd6, 3 Feb 2022; the repository is archived. The archive downloaded here matches its Git LFS pointer: sha256 e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2, 278,576,638 bytes.
- Measured on that archive with `scripts/scout_profile_tabformer.py` (output in `results/scout/tabformer-profile.json`, 43 seconds): 24,386,900 transactions, 2,000 users, 6,139 cards, 100,343 merchant IDs, years 1991 to 2020, and 590,698 card-months, with a median of 32 transactions per card-month and a maximum of 465. 29,757 rows are labelled fraud, on 2,752 cards. All 24,386,900 timestamps are HH:MM, so inter-arrival times have one-minute resolution.
- Gate, authorship: pass. Access: pass.
- Gate, artifact: no code, so the study is an independent reimplementation (R2). Algorithm 1, the four per-card features (number of transactions, number of distinct inter-arrival times, number of distinct amounts, median amount) and the Venn rule that names the three behaviors are given in Sections 3.2 and 3.3. The detection step itself is manual: a person marks outlying points on each heatmap. A reimplementation needs a fixed automatic rule in its place; Section 3.3 names Isolation Forest and gen2Out as methods the authors plan to use for this.
- Gate, data: pass with the substitute, which is synthetic.
- Gate, compute: pass. The paper reports under 10 minutes for 3.2M transactions on a stock CPU server, and every feature needs one pass over a card's transactions.
- Gate, scale: pass. TabFormer's 24.4M rows exceed the 3.2M transactions of the paper's timing run. The paper computes features per card over its data window but does not say how long that window is, so the unit here (a card over all 30 years, or a card-month) is a design choice for the gap stage.
- Scores: scientific value 23, centrality 25, headroom 18, scale invariance 12, application and fit 9. Total 87. Centrality is full because this is his ongoing financial-fraud project, from 2025, with him as last author. Scale invariance loses 3 points because TabFormer's minute timestamps cannot show the seconds-scale bursts in the paper's examples.

### 2. CallMine: Fraud Detection and Visualization of Million-Scale Call Graphs

CIKM 2023, pages 4509 to 4515, DOI 10.1145/3583780.3614662. Authors: Mirela Cazzolato, Saranya Vijayakumar, Meng-Chieh Lee, Catalina Vajiac, Namyong Park, Pedro Fidalgo, Agma J. M. Traina, Christos Faloutsos (8 of 8, last). The title block gives Carnegie Mellon University for him.

- Text: author copy at https://namyongpark.github.io/assets/pdf/CallMine-CIKM2023.pdf, 7 pages.
- Code: https://github.com/mtcazzolato/callmine, MIT (LICENSE: "Copyright (c) 2023 mtcazzolato"), last commit c393923 of 23 Aug 2023. It bundles gen2Out and LookOut code taken from other repositories, whose licenses were not checked.
- Data: the telecom data are private. The repository ships one synthetic sample of 11,000 calls: 10,000 random calls plus a planted cluster of 1,000 calls among 10 sources and 10 destinations. No public call graph with fraud labels and a clear license was found.
- Gate: authorship, access, artifact (R1, the released code on the sample) and compute pass. Data and scale are weak. The sample is a toy, the claim of about 35 million records in about an hour can be tested only on generated graphs, and every finding in the paper (the call-duration cut-off at exactly 30 minutes, the missing reciprocity, the two "ghost" groups, detection about 7,000 times faster than analysts) comes from the private data.
- Scores: 17, 19, 13, 11, 8. Total 68.

### 3. RoleMine: Mining Behavioral Patterns in Heterogeneous Call Graphs

CIKM 2026, DOI 10.1145/3799682.3840789, published 6 Nov 2026 according to Semantic Scholar. Authors: Koki Kawabata, Pedro Fidalgo, Mirela Cazzolato, Saranya Vijayakumar, Yasuko Matsubara, Yasushi Sakurai, Christos Faloutsos (7 of 7, last). Authorship rests on the co-authors he shares with CallMine and on the repository's citation; the PDF was not read, because the ACM Digital Library refused the download.

- Text: https://doi.org/10.1145/3799682.3840789, which Semantic Scholar marks open access under CC BY. Not downloaded here.
- Code: https://github.com/kokikwbt/rolemine, MIT (LICENSE: "Copyright (c) 2026 RoleMine authors").
- Data: a bundled subset of 3,600 call records from the Copenhagen Networks Study. The repository's data README says the Figshare record lists the license as MIT; the Figshare page itself was not opened. The paper's CarrierCDR data are private.
- Gate: authorship passes on co-author evidence; access is not fully checked; artifact passes (R1); data passes as the repository states it; compute should fit (PyTorch on CPU, 3,600 calls; not run). Scale is the weak point, since the public experiment has 3,600 calls with injected anomalies. The README gives the expected public rows of Table 7: micro AUC-ROC 0.972 for RoleMine and 0.960 for EdgeCentric.
- Scores: 20, 20, 13, 9, 7. Total 69.

### 4. McCatch: Scalable Microcluster Detection in Dimensional and Nondimensional Datasets

ICDE 2024, pages 1407 to 1420; arXiv 2403.08027v1. Authors: Braulio V. Sánchez Vinces (University of São Paulo), Robson L. F. Cordeiro and Christos Faloutsos (both SCS, Carnegie Mellon; 3 of 3, last), from the arXiv title block.

- Text: https://arxiv.org/abs/2403.08027, 14 pages; the arXiv comment carries an IEEE copyright notice.
- Code: https://github.com/BraulioSanchez/McCatch has no LICENSE file, so it may be read privately but not reused. It has C++ (Slim-tree) and Java (R*-tree) implementations.
- Data: 31 real and synthetic datasets according to the abstract; their licenses were not checked one by one.
- Gate: authorship, access, compute (the paper reports about 3 minutes for 222K elements on a stock desktop) and scale pass. The artifact allows R2 only, and data licenses are unchecked, so this is a conditional pass. Reimplementing the Oracle plot and its automatic cut-offs is a larger job than FRAUDGUESS's four features.
- Scores: 21, 17, 13, 12, 6. Total 69.

### 5. TgrApp: Anomaly Detection and Visualization of Large-Scale Call Graphs

AAAI 2023, demonstration track, volume 37, pages 16410 to 16412, DOI 10.1609/aaai.v37i13.27062. Ten authors, Christos Faloutsos last (10 of 10); the author list comes from the repository README and Semantic Scholar.

- Text: https://ojs.aaai.org/index.php/AAAI/article/view/27062 in the open-access AAAI proceedings. The site answered with a bot check, so the PDF was not read.
- Code: https://github.com/mtcazzolato/tgrapp, MIT (LICENSE: "Copyright (c) 2022 mtcazzolato"). It bundles cross-associations and gen2Out code from other repositories.
- Data: a toy sample in the repository; the telecom data are private.
- Gate: authorship passes on the repository's author list, which FRAUDGUESS also cites as reference 4. Access is not checked. The artifact passes (R1, a Streamlit app), and the data pass only as the toy sample. Compute should fit (not run). A three-page demo makes no quantitative claim, so there is no effect to look for at any scale. It passes conditionally, as a demo rerun, and its score reflects that.
- Scores: 8, 12, 8, 10, 7. Total 45.

<!-- slopscan-ignore: ai-vocab (exact paper title) -->
### 6. CurvGAD: Leveraging Curvature for Enhanced Graph Anomaly Detection

ICML 2025; arXiv 2502.08605v2. Authors: Karish Grover, Geoffrey J. Gordon, Christos Faloutsos (3 of 3, last), all Carnegie Mellon according to the title-page footnote.

- Text: https://arxiv.org/abs/2502.08605v2, 19 pages.
- Code: https://github.com/karish-grover/curvgad, MIT (LICENSE: "Copyright (c) 2025 Karish Grover, Geoffrey J. Gordon, Christos Faloutsos").
- Data: ten benchmark graphs that the code downloads; licenses not checked per dataset. Edge counts from the paper's Table 6: Amazon 4,398,392, YelpChi 3,846,979, T-Finance 21,222,543, T-Social 73,105,508, Elliptic 234,355.
- Gate: authorship, access and artifact pass; data licenses are unchecked. It fails on compute fit at the paper's setting. The paper ran on A6000 GPUs with 48 GB, it computes Ollivier-Ricci curvature for every edge first, and the README recommends a CUDA GPU. Elliptic and the citation graphs are small enough that they might fit on this CPU (not measured), but Elliptic's license was not checked and the citation graphs do not test fraud. Not scored.

### 7. HybGRAG: Hybrid Retrieval-Augmented Generation on Textual and Relational Knowledge Bases

ACL 2025; arXiv 2412.16311v2. Authors: Meng-Chieh Lee, Qi Zhu, Costas Mavromatis, Zhen Han, Soji Adeshina, Vassilis N. Ioannidis, Huzefa Rangwala, Christos Faloutsos (8 of 8, last; Carnegie Mellon and Amazon).

- Text: https://arxiv.org/abs/2412.16311v2, 15 pages.
- Code: none found; a GitHub search matched one unrelated blog repository.
- Data: the STaRK benchmark; license not checked.
- Gate: authorship and access pass; there is no artifact to run. It fails on compute fit. Its experiments run Claude 3 models through Amazon Bedrock, a paid API, and Llama 3.1 70B through Ollama, on A100 GPUs (Appendix C.1). A local model of about 8B parameters would not test the paper's effect. Not scored.

### 8. NetInfoF Framework: Measuring and Exploiting Network Usable Information

ICLR 2024 (spotlight); arXiv 2402.07999v3. Authors: Meng-Chieh Lee, Haiyang Yu, Jian Zhang, Vassilis N. Ioannidis, Xiang Song, Soji Adeshina, Da Zheng, Christos Faloutsos (8 of 8, last; Carnegie Mellon, Texas A&M, Amazon).

- Text: https://arxiv.org/abs/2402.07999v3, 19 pages.
- Code: https://github.com/amazon-science/Network-Usable-Info-Framework, Apache-2.0 (LICENSE and NOTICE files).
- Data: public graph benchmarks and synthetic graphs; per-dataset licenses not checked.
- Gate: authorship (title block), access and artifact (R1) pass; data licenses are unchecked. Compute and scale should fit, since the paper describes a closed-form method that scales linearly (not run here). It measures how much usable information a graph holds, which is outside the fraud line.
- Scores: 18, 11, 12, 12, 4. Total 57.

### 9. Less is More: SlimG for Accurate, Robust, and Interpretable Graph Mining

KDD 2023, DOI 10.1145/3580305.3599413. Authors: Jaemin Yoo, Meng-Chieh Lee, Shubhranshu Shekhar, Christos Faloutsos (4 of 4, last), from Semantic Scholar; the PDF was not read.

- Text: https://dl.acm.org/doi/pdf/10.1145/3580305.3599413, listed by Semantic Scholar as a free PDF; not downloaded.
- Code: https://github.com/mengchillee/SlimG has no LICENSE file, so it can only be reimplemented.
- Data: a sample graph in the repository plus public benchmarks; licenses not checked.
- Gate: conditional pass. Authorship rests on co-authors (the PDF was not read), access is not checked, the artifact allows R2 only, data licenses are unchecked, and a small linear model should fit this CPU at the paper's scale (not run). Outside the fraud line.
- Scores: 14, 11, 10, 13, 4. Total 52.

### 10. EBV: Electronic Bee-Veterinarian for Principled Mining and Forecasting of Honeybee Time Series

SDM 2024; arXiv 2402.01902v1; DOI 10.1137/1.9781611978032.34. Authors: Mst. Shamima Hossain, Christos Faloutsos, Boris Baer, Hyoseung Kim, Vassilis J. Tsotras (2 of 5). The title-page footnote gives him the School of Computer Science, Carnegie Mellon, and the co-authors match the bee-veterinarian project on his homepage.

- Text: https://arxiv.org/abs/2402.01902v1, 9 pages.
- Code and data: https://github.com/rtenlab/EBeeVet. There is no LICENSE file; the README carries a UCR "Academic Software License" that grants use only to academic or nonprofit researchers and allows redistribution only to them.
- Gate: authorship and access pass. It fails on the artifact and data license: a public package built outside an academic institution cannot meet those terms. Not scored.

### 11. Prototype-Integrated Representation Learning for Novelty Detection

TrustCom 2025, DOI 10.1109/Trustcom66490.2025.00108. Authors: Saranya Vijayakumar, Christos Faloutsos, Matt Fredrikson (2 of 3), from Semantic Scholar. The abstract describes CentroidEmbed, a detector for unseen malware families.

- Text: Semantic Scholar marks it closed access, and an arXiv title search found no preprint.
- Code: none found; a GitHub search for "CentroidEmbed" returned nothing.
- Gate: authorship rests on Semantic Scholar's record only, and it fails on access. Not scored.

## Substance scores of the gate survivors

| Paper | Scientific value (30) | Centrality (25) | Headroom (20) | Scale invariance (15) | Application and fit (10) | Total |
|---|---:|---:|---:|---:|---:|---:|
| FRAUDGUESS (2025) | 23 | 25 | 18 | 12 | 9 | 87 |
| RoleMine (2026) | 20 | 20 | 13 | 9 | 7 | 69 |
| McCatch (2024) | 21 | 17 | 13 | 12 | 6 | 69 |
| CallMine (2023) | 17 | 19 | 13 | 11 | 8 | 68 |
| NetInfoF (2024) | 18 | 11 | 12 | 12 | 4 | 57 |
| SlimG (2023) | 14 | 11 | 10 | 13 | 4 | 52 |
| TgrApp (2023) | 8 | 12 | 8 | 10 | 7 | 45 |

## Chosen paper

Selected: FRAUDGUESS: Spotting and Explaining New Types of Fraud in Million-Scale Financial Data (arXiv 2509.15493v2), studied as an independent reimplementation (R2) on IBM TabFormer.

Why it won:

- It is the financial-fraud project his homepage lists as ongoing, from 2025, with him as last author, so it was considered first and it passes the gate.
- Its evidence for detection is three case studies and one table, all on private data, and the detection step is done by eye. The paper lists automating that step as planned work. A public test of whether the four count features, with a fixed automatic rule in place of the analyst, recover lockstep cards and labelled fraud is evidence the paper does not have.
- The method fits this machine with room to spare: the features need one pass over the data, and reading the whole TabFormer archive once took 43 seconds here.
- The per-card dashboard in Section 3.4 (egonet, inter-arrival plot, transaction table, time-of-day chart) maps directly onto an in-browser case inspector, which gives the package its application.

Compared with CallMine: CallMine has MIT-licensed code, so its released component could be rerun as is (R1), and it is peer-reviewed. Its only public input, though, is an 11,000-call synthetic sample with one planted cluster, and every finding in the paper comes from private telecom data, so an R1 rerun would show that the code runs and little more. FRAUDGUESS has no code, but its method is short enough to reimplement from the text, and TabFormer gives it a public test bed of 24.4M rows with fraud labels. CallMine is the runner-up.

Weak points of the choice:

- FRAUDGUESS is a preprint, not a peer-reviewed paper.
- R2 only: any result describes our reimplementation, not the authors' code.
- TabFormer is synthetic, its timestamps stop at minutes, and nothing yet shows that its generator produces lockstep fraud. Cards with planted lockstep patterns and known labels may be needed next to the native labels; that is for the gap stage to decide.

## What cannot be reproduced

The paper's real-data results cannot be reproduced here, or by anyone without the institution's data. That covers the three behaviors it reports ("Double Machine-gun", "Penny Hunter", "Bursty Poster"), the experts' confirmation of the first two, the example cards, the timing curve in Figure 3, and Table 2, where on private data Isolation Forest with 5 features reaches an average precision of 21.4 against 24.2 for XGBoost with more than 400 features. Every claim this package makes will be about a reimplementation run on synthetic data.

## Considered and left out before scoring

- FraudFox: Adaptable Fraud Detection in the Real World (Matthew Butler, Yi Fan, Christos Faloutsos) was posted to arXiv in March 2026 (2603.13014), but its journal reference is the MLHat 2020 workshop, so it falls outside the 2023-onward window.
- His papers with Amazon co-authors on tabular foundation models, table search and question answering with LLMs were not gate-checked. They sit outside the anomaly and fraud line this study targets.

The v2 PDF is kept privately under the arXiv license; its sha256 is recorded in CONTINUATION.md.
