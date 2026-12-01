# Third-party notices

What this package uses from others, under which license, and where it sits. License names were read from the files and package metadata on 1 Dec 2026.

## In the built website (`website/dist/`)

| Item | Where | License | Notice |
|---|---|---|---|
| Red Hat Text, variable, Latin subset (MCKL), from Google Fonts | `website/public/fonts/red-hat-text/` | SIL Open Font License 1.1 | Copyright 2024 The Red Hat Project Authors (https://github.com/RedHatOfficial/RedHatFont). The full license ships beside the font as `LICENSE`. |
| Red Hat Mono, variable, Latin subset (MCKL), from Google Fonts | `website/public/fonts/red-hat-mono/` | SIL Open Font License 1.1 | Same copyright line; the full license ships beside the font as `LICENSE`. |
| Lucide icons 1.68.0: play, pause, step-back, step-forward, rotate-ccw, download (path data only) | `website/src/icons.ts` | ISC | Copyright (c) 2026 Lucide Icons and Contributors. Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted, provided that the above copyright notice and this permission notice appear in all copies. The software is provided "as is" and the author disclaims all warranties. |
| The download icon, which Lucide derives from Feather | `website/src/icons.ts` | MIT | Copyright (c) 2013-present Cole Bemis. Permission is granted free of charge to deal in the software without restriction, subject to including this copyright and permission notice; the software is provided "as is", without warranty of any kind. |
| Vite's module preload helper, which the build adds to the bundle | `website/dist/assets/` | MIT | Copyright (c) 2019-present, VoidZero Inc. and Vite contributors. Full text in `website/node_modules/vite/LICENSE.md` after `npm ci`. |

Build tools that do not ship in `dist/`: Vite 7.3.8 (MIT) and TypeScript 5.9.3 (Apache-2.0), pinned in `website/package-lock.json`.

## Design guidance

The site's design review used Unslop by Damir Sokolovsky (https://github.com/heydamir/unslop, commit 620163eedb3529d9cd23a3994ed8d287d06f760d), licensed under Creative Commons Attribution 4.0 International (https://creativecommons.org/licenses/by/4.0/). Its signs of AI-made design (`skills/unslop/references/signs.md`) and starting values (`tokens.md`) were applied to this site's own screenshots; the review is `website/UNSLOP_REVIEW.md`. No Unslop text, code or image is copied into the site. Credit as its CITATION.cff asks: unslop by Damir Sokolovsky (@heydamir).

## Research code dependencies

Installed from wheels pinned in `environment/uv.lock`; none is copied into this package.

| Package | Version | License |
|---|---|---|
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| scipy | 1.18.1 | BSD-3-Clause |
| scikit-learn | 1.9.1 | BSD-3-Clause |
| pyarrow | 26.0.1 | Apache-2.0 |
| matplotlib | 3.11.2 | Matplotlib license (PSF-based) |
| pytest | 9.2.0 | MIT |

Their own dependencies (joblib, threadpoolctl, contourpy, cycler, fonttools, kiwisolver, pillow, pyparsing, python-dateutil, packaging, pluggy, iniconfig, pygments, narwhals, cloudpickle, tzdata) carry BSD, MIT, Apache-2.0 or similar permissive licenses, recorded in each wheel's metadata.

`src/fgd/iforest.py` computes Isolation Forest path lengths the way scikit-learn 1.9.1's `IsolationForest` scores samples (edges from the root plus the average path length of the leaf's samples), so that the one-sided rule can be applied to scikit-learn's fitted trees. scikit-learn is under the BSD 3-Clause License, Copyright (c) 2007-2026 The scikit-learn developers. All rights reserved. Its redistribution conditions ask that copies of its code keep that notice, the license's conditions and its disclaimer; the full text is the `COPYING` file in the scikit-learn wheel's `licenses/` folder.

## Data

| Data | License | Use |
|---|---|---|
| IBM TabFormer card transactions (`transactions.tgz`, IBM/TabFormer at commit ebb7cd6) | Apache-2.0 | The synthetic test bed; not redistributed here |
| CardHistory-Fraud (Toloka, Hugging Face revision 71136b34bbb14fc7b6e96de86f3a8dc9c6d9ef2a) | Apache-2.0, with a NOTICE file | A secondary test bed; not redistributed here |

The paper, FRAUDGUESS (arXiv 2509.15493v2), is under arXiv's non-exclusive distribution license. Its PDF and source are not in this repository, and no text or image of it is copied. The only values taken from it are the amounts and gaps it prints for its three case cards, which the burst templates hold as numbers (DATA_AND_LICENSES.md).
