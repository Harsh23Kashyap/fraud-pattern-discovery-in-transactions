# Unslop review of the QA screenshots

Method: Unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), `references/signs.md` read group by group against the screenshots, with `tokens.md` for the values of each fix. The screenshots are the ones the first passing QA run wrote (2026-12-01T03:14 UTC, 48 of 48 checks, report kept in `qa/history/qa-report-2026-12-01T03-22-21-379Z.json`). Before the fixes they were copied to `qa/unslop-before/`; they were opened as images, the full-page ones in tiles. After the fixes the site was rebuilt and QA ran again, and the after views are in `qa/screenshots/` (QA's own) and `qa/unslop-after/` (the same views cropped to the parts that changed).

The audit read as light slop: a designed page with a few signs left, so the direction in UI-SPEC.md stayed and only the signs below were fixed.

## Signs found and fixed

| Sign (signs.md group) | Where it was | Fix | Before | After |
|---|---|---|---|---|
| Every element highlighted (Surfaces and color) | Mulberry on the A1 figure and its bar, the primary button, every text link ("How the test was run", "Inspect this case in the case desk", all source links) and the cut line of all three rank lanes | Links in ink with a rule-colored underline, mulberry on hover only; the lanes' cut line in secondary ink. Mulberry is left on the primary button, the A1 figure and bar, the checked radios, the focus ring, the case point on the MG-t plane and A1's marker | `unslop-before/desktop-home.png` | `unslop-after/desktop-fold.png`, `screenshots/desktop-home.png` |
| A chart that answers nothing at a glance (Components: pick the chart type for the data) | The gap tally was a column chart on a linear minute axis. For card '5653936' (15 gaps, all 0 min) it drew one slab across half the well; for card '6269035' (gaps of 0, 1 and 228 min) its columns were hairlines at the two ends | A list with bars: one row per gap length with its count at the right, the highlighter band on lengths that occur more than once, rows filling as the burst plays | `unslop-before/step-choose-a-card-5653936-case.png`, `unslop-before/phone-home.png` | `unslop-after/desk-card-5653936.png`, `unslop-after/desk-card-6269035.png`, `unslop-after/desk-card-93522.png`, `unslop-after/phone-desk.png` |
| Data drawn so it cannot be read (Components) | A burst inside one minute drew all 16 ticks as a dotted column in the middle of an empty rule, captioned "spans 0 minutes" | The rule is at least ten minutes wide from the first charge, ticks are thicker when there are five distinct minutes or fewer, and the caption says that all 16 charges fall in one minute | `unslop-before/step-choose-a-card-5653936-case.png` | `unslop-after/desk-card-5653936.png` |
| Accent with no meaning (Surfaces and color) | At rest the last tick of the comb was mulberry, as if selected | The accent marks the current charge only while the visitor plays or steps | `unslop-before/desktop-home.png` | `unslop-after/desk-card-93522.png` |
| Too many sizes on one screen (Type) | Eleven sizes: 13, 14, 15, 16, 17, 19, 20, 24, 26, 42 and 44 px | Eight: 13 for meta, 14 for statement rows in mono only, 15 for interface text and captions, 17 for body, 20 for h3, the lead and desk figures, 26 for h2, the h1 clamp and 44 for the two finding figures; strong text set to 600 | `unslop-before/desktop-home.png` | `screenshots/desktop-home.png` |
| Arbitrary values (Spacing) | 10 px padding on the case choices and the note field, 6 px gaps in the verdicts and decision lists, 2 px row gaps | Steps of 4 px | `unslop-before/desktop-expanded.png` | `screenshots/desktop-expanded.png` |
| Trailing periods on labels and captions (Copy) | The case subtitle, the comb's span caption, the statement-row note and the Venn line, each a single sentence | Periods removed; paragraphs of several sentences and the claim sentences keep theirs | `unslop-before/step-open-the-statement-rows.png` | `screenshots/step-open-the-statement-rows.png` |
| Icons in more than one stroke (Icons) | Lucide icons at stroke 1.75 against the 1.5 of the tokens | Stroke 1.5 on every icon | `unslop-before/step-step-through-the-burst.png` | `screenshots/step-step-through-the-burst.png` |
| A layout that read as unfinished | The recall chart stacked each arm's label over its track even at desktop width, because the container rule's threshold (44rem) was wider than the figure, which left a narrow column of rows beside the results | Label, track and value on one row; the rows stack only when the figure is narrower than 36rem | `unslop-before/desktop-home.png` | `unslop-after/test-section.png` |
| Depth used twice where the spec allows once | The saved example and the case desk both carried the soft shadow | The example keeps only its hairline | `unslop-before/desktop-home.png` | `unslop-after/desktop-fold.png` |

## Signs looked for and not found

No purple or blue gradients, gradient text, glows, blobs, glass, neon borders or colored shadows. No uppercase tracked labels, headings at 800 or 900, italic emphasis or negative tracking on small text. No emoji, sparkles, badges, glowing pills or everything-a-pill shapes. No greeting or hype copy, exclamation marks or unverifiable claims; the case data are saved run records, not mock data. No centered stacked hero, no third button, no trust row, no parallax, no looping or bouncy motion, no `transition: all` and no hover scale on cards (buttons only shrink to 0.98 when pressed). The template check passes: with another product's name, the minute comb, the MG-t plane and the decision rows would not fit it.

## Kept on purpose

- The two share bars beside 63.4% and 53.9%. Unslop warns against mini bars on stat figures; these show the share of 6,600 planted card-months on one 0 to 100% scale, which is the list-with-bars form Unslop gives for a share.
- Two equal boxes side by side under "What we reproduced": the paper's reported run time beside the one measured here. It is a comparison of two sentences, not a card grid.
- The light pink step of mulberry in dark mode (#eaaecb, 8.30 to 9.66 to 1 on the dark surfaces), used as sparingly as the light accent.

## Before the first QA pass

The design pass on development renders, which are not kept, had already removed three uses of the highlighter outside the signature (the top-100 zone of the rank lanes, the marked side of the MG-t plane, the corners of the paper schematic, which became hand-drawn ellipses), cut the first screen so that the action sits above the fold at 1440 by 900, and turned off hyphenation at widths above 40rem.

## Result

After the fixes the site was rebuilt, `build/check_projection.py` and `python3 -m prt gate site` passed, and QA passed again; the reports of every run are kept in `qa/history/` and the last one is `qa/qa-report.json`.
