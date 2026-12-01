# UI spec: Isolation Forest against the analyst's one-sided reading

Written on 1 Dec 2026, before any site code. The build follows this file; where the build departs from it, the change is recorded at the end.

## Audience and job

Readers: Christos Faloutsos, his co-authors and students, and data-mining researchers who know FRAUDGUESS or OddBall. They read heatmaps of card features in their own work and will check whether the test is fair.

The page has one job: let such a reader see, within the first screen, what was tested and what happened, and then open real saved cases to check how the automatic one-sided reading and Isolation Forest decided on the same planted card-month.

First screen, in this order: the question; the finding with its denominator (A1 63.4% of 6,600 planted card-months in its top 100) and the control beside it (B2 53.9%); the limit that every number comes from synthetic transactions with planted bursts; one saved example (a planted card-month that A1 found and B2 missed, shown as statement rows with the three decisions); one action (open the case desk).

## Direction

- Product: a study page and case desk that tests whether Isolation Forest, the automation FRAUDGUESS plans for its manual heatmap step, finds the planted lockstep card-months that an automatic one-sided reading of the MG-t heatmap finds.
- Character: exact, procedural, unhurried.
- World: a card issuer's review desk at a one-minute clock. Printed statements with HH:MM times, a review list with room for 100 card-months, and heatmap printouts that an analyst marks by hand.
- Moments: the minute comb of one planted burst with its gap tally, and the MG-t plane drawn the way the paper draws it, with the case's distance from the fitted line.
- Signature: a highlighter band on repeated gap lengths, the way an analyst marks repeats on a statement. It marks statement rows whose gap repeats an earlier one and the tally columns that hold more than one gap. Nowhere else.

## Type

- Red Hat Text (MCKL, SIL Open Font License), variable, weights 400, 500 and 600, for headings, prose and controls. Its figures are plain and even, and its narrow apertures keep long claim sentences compact at a review desk's reading distance.
- Red Hat Mono (same designers and license), weights 400 and 500, only for statement rows, times, amounts, gap lengths and minute labels on the comb, the places where a printed statement would use fixed columns. Labels elsewhere use the text face.
- Self-hosted woff2, Latin subset, with the license file beside each family. `font-display: swap`, the text face preloaded.
- Scale in rem so that 200% and 250% text scale everything: 0.8125 (captions), 0.875 (small text, statement rows), 1 (controls), 1.0625 (prose), 1.25 (h3), 1.625 (h2), `clamp(2rem, 1.2rem + 2.4vw, 3rem)` (h1), 2.75 (the two finding figures). Line height 1.55 for prose, 1.1 for headings. Weights 400 and 500, 600 for h3 only. No uppercase labels, no italic for emphasis, tabular figures wherever numbers sit in a column.

## Palette

One neutral ramp tinted toward pale statement paper, one accent (stamp mulberry, the ink of a reviewer's stamp pad) and a yellow highlighter used only for the signature. Contrast is computed by `python3 -m prt contrast website/palette.json`, not estimated.

| Role | Light | Dark | Measured |
|---|---|---|---|
| Page, statement paper | #eef0ec | #141917 | |
| Sheet (case desk, statement) | #f8f9f6 | #1b211f | |
| Inset (tally well, pressed control) | #e2e6e0 | #252c29 | |
| Ink, primary text | #1d2421 | #e6ebe8 | 13.80 and 14.74 on page |
| Secondary text | #46504b | #b5beb9 | 7.30 and 9.34 on page |
| Muted text, captions only | #58625d | #959f9a | 5.52 and 6.52 on page |
| Rule (control borders, chart axes and lines) | #6c7570 | #7f8984 | 4.15 and 4.92 on page, 3.77 and 3.95 on inset |
| Stamp mulberry, accent as text and marks | #8a2153 | #eaaecb | 7.56 and 9.66 on page |
| Mulberry fill for the primary button | #8a2153 with white text | #eaaecb with #141917 text | 8.67 and 9.66 |
| Highlighter band | #f1d68a under ink | #5c4413 under ink | 11.1 and 7.6 |

The accent marks the primary action, the selected case, the keyboard focus ring and the case point on the MG-t plane. Decisions are told apart by shape and words (a filled square and "in the top 100", a ring and "outside"), not by red and green. Decorative hairlines between sections are ink at 14% and carry no information.

Light and dark follow `prefers-color-scheme`. There is no toggle, so the chrome stays quiet.

## Spacing and shape

A 4 px grid in rem: 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6. Space inside a group is smaller than space between groups. Page edges 1.5rem on phones and 2rem on wider screens; content capped at 76rem; prose capped at 68ch.

Radius by size: 4 px for small marks and keycaps, 6 px for controls, 10 px for the case desk sheet and the statement excerpt. Inner radius is the outer radius minus the padding, never below 4 px. One shadow, used once, under the case desk sheet: `0 1px 2px rgba(29,36,33,.06)`.

## Layout archetype

Statement excerpt beside the finding on the first screen, then a case desk, then the study sections in the order of the plan (extension experiment, the paper and what was reproduced, limits, evidence, sources and licenses), each with a visible summary in claim sentences and its depth in disclosures.

```
desktop 1440                                       phone 390
+--------------------------------------------+     +----------------+
| skip link, quiet header with section links |     | header, links  |
+----------------------+---------------------+     | wrap           |
| question (h1)        | saved example:      |     +----------------+
| 63.4%  A1            | statement rows of   |     | question       |
| 53.9%  B2 (control)  | one planted burst,  |     | figures        |
| C5, C6, C43          | highlighter on      |     | C5 C6 C43      |
| [Open the case desk] | repeats, 3 decisions|     | [action]       |
+----------------------+---------------------+     | example        |
| case desk sheet                            |     +----------------+
| +---------+--------------------------------+     | desk: rail     |
| | outcome | case title, facts               |     | stacks above   |
| | radios  | minute comb across the column   |     | the comb; the  |
| |         | gap tally, playback controls    |     | plane and the  |
| | case    +----------------+---------------+     | decisions      |
| | radios  | MG-t plane     | decisions,    |     | stack below    |
| |         |                | rank rail     |     |                |
| |         | note, review packet download   |     |                |
+-+---------+--------------------------------+     +----------------+
| extension experiment | the paper and what was reproduced | limits |
| evidence drawer | sources and licenses | footer lines              |
+--------------------------------------------+
```

Long headlines align left. The first screen is a split, text on the left and the example given at least two fifths of the width, centered against each other.

## Signature visualisation: the minute comb

One planted burst drawn on its own time rule, from its first charge to its last, at TabFormer's one-minute clock. Each charge is a tick at its minute; charges that share a minute stack upward, so a 0-minute gap is visible as a taller tick. Under the rule sits the gap tally: one column per distinct gap length in minutes, its height the number of gaps of that length. The tally shows the MG-t feature directly, since dozens of gaps take only a handful of lengths. Columns that hold more than one gap carry the highlighter band.

Playback: user-started, finite (one step per charge, 120 ms each), with Play and Pause on one button, step back, step forward, Reset and a labelled range slider for direct stepping. Two counters advance with it: charges so far and distinct gap lengths so far. Playback pauses when the tab is hidden. Under reduced motion the comb is drawn complete, Play is hidden and the step controls stay.

Second, smaller chart, different in kind: the MG-t plane in the paper's orientation (distinct inter-arrival gaps across, transactions up, both on log axes), with the replicate's fitted line, the ceiling where every gap is distinct, the 99th percentile of transactions, the other planted card-months of that replicate as small marks and the case in mulberry with a short horizontal segment to the line. The side of the line with fewer distinct gaps than the line predicts is labelled as the side the analyst marks.

Third element, a list rather than a chart: three decision rows (A1, B2, B3) with rank, the number of card-months ranked and "in the top 100" or "outside", over one shared log rank rail with the list's cut at 100. A disclosure adds A3 and B1.

## The application

Mode: replay of saved run records. Every case is one planted card-month from `results/extension/run-001/replicates.jsonl` (lockstep replicates, card-months with at least 10 charges). The selection rule is fixed: for each of the three printed cards and each of the four outcomes of A1 against B2 (both found it, A1 only, B2 only, neither), the first three planted card-months in replicate order, 36 cases in all. `build/project_data.py` applies the rule, and `build/check_projection.py` applies it again from the raw records and compares every field.

- Select: an outcome radio group, then a case radio group (native radios, so arrow keys move and select, as in the APG radio group pattern). A link of the form `#case=r1p2` opens a case directly.
- Inspect: the case title (card, replicate, plant), the facts of the card-month (charges, distinct gaps, distinct amounts, median amount, the burst's charges and the host's own), the minute comb with its tally, the statement rows of the burst, and the MG-t plane.
- Compare: the decision rows and the rank rail for A1, B2 and B3, and the other arms in a disclosure.
- Export: a review packet (JSON) with the case, its decisions, the visitor's note, the package version, the sha256 of `data.json`, the sha256 of the replicate file and the claim ids the case bears on. `tools/check_review_packet.py <packet>` checks it against `data.json`, `claims.json` and the raw replicate record, and `tools/test_check_review_packet.py` shows that the checker rejects planted errors.
- Storage: the selected case and the visitor's notes under one key, `fgd-desk-v1`, read and written inside try/catch; denied or corrupt storage falls back to defaults.

The visitor's note is a manual input, labelled as such, and never enters any study number.

## Control states

| Control | States |
|---|---|
| Outcome and case radios | unchecked, checked (mulberry ring around an ink dot, plus the row's sheet step), hover (inset surface), focus-visible (3 px mulberry outline), an empty list message if a filter has no case |
| Buttons (Play or Pause, step back, step forward, Reset, Retry, download) | default, hover (surface step), focus-visible, pressed (inset), disabled (step back at the first charge, step forward at the last, muted with `aria-disabled`) |
| Range slider | track in rule color, thumb in mulberry, focus-visible, value read out as "charge 12 of 66" |
| Note textarea | empty with a plain label, focus-visible, a character count of 280 |
| Disclosures | closed, open (summary marker turns), focus-visible |
| Data | loading (status line with `aria-busy="true"` in a box of fixed size), error with what went wrong and a Retry button, ready |

Every primary target is at least 44 px tall. Nothing depends on hover.

## Motion

No entrance animation and no scroll effects. Hover and focus change color or surface in 150 ms with `cubic-bezier(0.22, 1, 0.36, 1)`. The only movement is the comb playback described above. No number counts up, nothing loops.

## Copy

Claim sentences appear word for word from `claims.json`, filled into the HTML at build time, and every number on the page comes from a claim's display values or from a saved record. Each limit sits next to the claim it limits. Sentence case everywhere, no exclamation marks, no hype words, no trailing periods on labels. The case desk says plainly that it replays saved records. Footer lines: "Built by Harsh Kashyap." and "An independent study of FRAUDGUESS (arXiv 2509.15493v2); not affiliated with or endorsed by its authors."

## Use of the /ui skill

The /ui skill's Site mode applies: no floating toolbar, no in-page editor and no custom cursor, because this is a published study page and those tools would change what a reader sees and add focus stops. Its colour rule, the five default looks it warns against, SVG icons only and the focus, contrast and clipping checks all apply.

## References used

| Reference | Decision it informed |
|---|---|
| Unslop by Damir Sokolovsky, `signs.md` and `tokens.md` (CC BY 4.0, commit 620163e) | One accent in the chrome and one bright element (the comb); the neutral ramp tinted toward the world; weights 400 to 600; sentence case labels; 4 px spacing; nested radii; the screenshot review after the first QA pass |
| W3C ARIA Authoring Practices, radio group and disclosure patterns (read 1 Dec 2026) | The case picker as native radio groups, where arrow keys move and check; the depth of each section in native `details` and `summary`, toggled by Enter and Space |
| web.dev, "prefers-reduced-motion" (read 1 Dec 2026) | A reduced-motion branch that carries the same information: the comb complete, Play hidden, stepping kept |
| Lucide icons (ISC) | One icon family at one size and stroke for the playback and download controls |

The research object informed the rest. The paper's Figure 2a sets the orientation of the MG-t plane, and the FRAUDGUESS-J spreadsheet of Figure 1b sets the statement excerpt with repeated values marked. Both were read in the private copy and neither is copied: every figure on the site is drawn from this package's own saved results.

## Distinctness

Archetype, signature and type pairing differ from every entry in the design registry. Two first choices were dropped before any code, because `prt registry-check` found them too close to registered accents: a ledger ochre (#8a5600) with Atkinson Hyperlegible Next and Mono, 4.9 CIEDE2000 units from a registered accent that already uses that type pairing, and then a ballpoint blue (#2a4a86), 8.4 units from another. The mulberry accent sits 22.8 units or more from the four registered accents (`python3 -m prt registry-check website/design-entry.json`).

## Changes during the build

Recorded after the build and the Unslop review of the QA screenshots (`UNSLOP_REVIEW.md`); the sections above stay as written before the code.

- The gap tally is a list with bars, one row per gap length with its count, not a column chart on a minute axis. On a linear axis a burst whose gaps were all 0 min drew one slab, and one with gaps of 0, 1 and 228 min drew hairlines. The highlighter band now sits behind each row whose length occurs more than once.
- The comb's rule is at least ten minutes wide, so a burst inside one minute shows as one stack at the left of the rule; its ticks are thicker when there are five distinct minutes or fewer. The accent marks the current charge only while the visitor plays or steps.
- The highlighter appears only on repeated gap lengths: the top-100 zone of the rank lanes and the marked side of the MG-t plane use the inset surface, and the paper schematic marks its corners with drawn ellipses in the accent.
- The three decision rows each carry a lane on one shared log scale of rank, in place of a single rail.
- Links are ink with a rule-colored underline and turn mulberry on hover, so the accent stays on the primary action, the A1 figure, the selection, the focus ring and the case point.
- The type scale is 13, 14 (mono statement rows only), 15, 17, 20 and 26 px, the h1 clamp and 44 px for the two finding figures.
- Horizontal page edges and sheet paddings are in px (20 on phones, 32 from 48rem), so text at 250% keeps a readable column; vertical spacing stays in rem.
- The saved example on the first screen sits in a named scroll region and keeps only its hairline; the case desk sheet carries the one shadow.
- The recall chart sits beside the primary result sentences, and the limits, evidence claims and sources use the full width in two or three columns.
