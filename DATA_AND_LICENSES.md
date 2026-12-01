# Data and licenses

Which license covers each part of this repository, which data the study used, and where that data comes from. Neither dataset is redistributed here. Third-party notices are in THIRD_PARTY_NOTICES.md.

## This study's own work

The code in `src/`, `scripts/`, `tests/`, `validate/`, `tools/` and `website/` (source and build scripts), the documents, and the study's outputs in `results/` and `qa/` are released under the MIT License in `LICENSE`, copyright 2026 Harsh Kashyap. The outputs hold counts, scores, ranks, the planted burst rows the study generated and the keys of the card-months they were planted into. They hold no transaction row of either dataset.

Parts of the repository that keep their own license:

| Part | Where | License |
|---|---|---|
| Red Hat Text and Red Hat Mono fonts | `website/public/fonts/`, copied into `website/dist/fonts/` by the build | SIL Open Font License 1.1, full text beside each font |
| Icon path data from Lucide, and the download icon Lucide takes from Feather | `website/src/icons.ts` | ISC (Lucide), MIT (Feather) |
| Vite's module preload helper, added to the bundle by the build | `website/dist/assets/` | MIT |

## Values taken from the paper

The burst templates in `src/fgd/plants.py` and `validate/templates.json` hold the 14 amounts and 13 gaps that FRAUDGUESS (arXiv 2509.15493v2) prints for each of its three case cards in Figures 1b, 4b and 5b, transcribed as numbers. Only those amounts and gaps are copied, and the card ids are the obfuscated ones the paper prints. No text or image of the paper is in this repository; the paper is at https://arxiv.org/abs/2509.15493v2 under arXiv's non-exclusive distribution license.

## Datasets used and not included

| Dataset | Identity | License | Used for |
|---|---|---|---|
| IBM TabFormer card transactions, `transactions.tgz` | https://github.com/IBM/TabFormer at commit ebb7cd68ee1897599568107740bc452104bbbaf8; file sha256 e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2, 278,576,638 bytes; its one member `card_transaction.v1.csv` has sha256 68c438319cf27614d5564b7b520814036f0d7e087b3a17d8c15081848e0f02de | Apache-2.0, the repository's license; no separate data license is stated | the test bed: 24,386,900 synthetic transactions of 2,000 users, from a simulator |
| CardHistory-Fraud | https://huggingface.co/datasets/toloka/CardHistory-Fraud at revision 71136b34bbb14fc7b6e96de86f3a8dc9c6d9ef2a; 15 files, 311,239,601 bytes, each sha256 in `environment/inputs.json` | Apache-2.0, with a NOTICE file | a secondary, descriptive test bed built from the same IBM file |

`scripts/fetch_inputs.py` downloads both into `../../cache/`, relative to the repository root, and keeps a file only if its size and sha256 match `environment/inputs.json` (`environment/README.md`). The study recruited no participants and used no personal data; both datasets are synthetic.

## Software installed, not included

The Python packages are installed from the wheels pinned in `environment/uv.lock` (and `environment/requirements.lock.txt` for pip), and the site's build tools from `website/package-lock.json`. Their licenses are listed in THIRD_PARTY_NOTICES.md. Two repositories that the study read have no license, gen2Out and HeatPair; nothing from them was copied or run.
