# src

`fgd` is the reimplementation of FRAUDGUESS-D (arXiv 2509.15493v2, Section 3.3) on IBM TabFormer, plus the arms of the planned extension. Import it with `PYTHONPATH=src`; the scripts and tests set the path themselves.

| Module | What it holds |
|---|---|
| `split.py` | the hash rule that puts a user in the development slice (buckets 0 to 19) or the evaluation cohort (20 to 99) |
| `tabformer.py` | streaming reader for the TabFormer archive; parses kept users only and never reads the fraud label |
| `features.py` | the four features per card-month or card-day: transactions, distinct gaps in minutes, distinct amounts, median amount |
| `pool.py` | all units of one window with their rows, used to add bursts to a host unit |
| `plants.py` | the three burst templates copied from the paper's printed spreadsheets, the burst generator, and its random-timing counterpart |
| `heatmap.py` | the cells and the PNG of the three heatmaps of Figure 2a |
| `lines.py` | OddBall's power-law line fit on log-bin medians and its out-line score, two-sided or below the line only |
| `iforest.py` | Isolation Forest feature matrices and path lengths, with the one-sided rule of Lenz and van Leeuwen |
| `arms.py` | the arms (A1, A2, B1, B2, B3, and A3 for the extension) and the one-sided scores of the MG-$ and Small-$ heatmaps |
| `clock.py` | distinct gaps expected under random timing at a one-minute clock, and the A3 score below that curve |
| `venn.py` | the Venn rule of Figure 2b |
| `ranking.py` | top-k probability with random tie order, rank counts, the k highest scores, and the exact McNemar test |
| `study.py` | one replicate of the sealed extension: plants, planted units, every arm in each population, the per-unit record |
| `stats.py` | the analysis plan: replicate means, bootstrap interval, sign-flip test, decision table, Holm, mechanism reading |
| `protocol.py` | the settings PROTOCOL.md fixes (seeds, k, replicates, the primary and secondary comparisons) |
| `seal.py` | the seal check every runner makes before it starts, and write-once outputs |
| `cohort.py` | content hash of row arrays, and loading them with the split-side check |
| `cardhistory.py` | CardHistory-Fraud rows for the feature code, with labels kept apart, and per-unit label flags |

The path lengths reproduce scikit-learn 1.9.1's `score_samples` to within 1e-12 (`tests/test_iforest.py`). Every module here is covered by `results/freeze.json`; PROTOCOL.md says how the extension uses them.
