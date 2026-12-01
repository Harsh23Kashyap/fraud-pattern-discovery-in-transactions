# website

The study's site: a static page in Vite and TypeScript with no framework. It states the question and the result, explains the paper and what was reproduced, and holds the case desk, which replays 36 saved planted card-months with their ranks and decisions and exports a review packet.

## Build and check

From this folder, with Node 24 and Python 3:

```
npm ci
npm run build    # build/project_data.py writes public/data.json, then tsc and vite build write dist/
npm run check    # projection check, the claims check, and the review packet checker's own test
```

`SITE_BASE` sets the base path (default `./`, relative, so the page works under any folder). A host that serves the site at the root of its address should build with `SITE_BASE=/`, so that the 404 page loads its files from any missing path. Preview on this machine only with `npm run preview`, which binds 127.0.0.1. After deployment, `python3 tools/check_hosted.py --url <address>` from the package root compares the hosted files with `dist/`.

## Where the numbers come from

- `build/project_data.py` reads only validated results: it stops unless `results/extension-validation.json` passed, every file it reads still has the sha256 the validation recorded, and `results/rerun.json` matched. The validation's other inputs, which it does not read, are listed but not re-hashed, so the public copy builds too. It writes `public/data.json` with the claims, the 36 cases chosen by the fixed rule and the replicate context each case needs.
- Claim sentences and figures are written into `index.html` at build time from `../claims.json` (the plugin in `vite.config.ts`).
- `build/check_projection.py` compares `dist/data.json` back to `claims.json` and to the raw records in `results/extension/run-001/replicates.jsonl`, applying the case rule again with its own code; checks every claim sentence and figure in `dist/index.html`; and fails on any number in the interface text of `src/copy.ts` that is neither a claim display value nor listed in `claims-allow.txt`.
- `python3 -m prt gate site <package>` (toolkit) scans every number in the built HTML against `claims.json` and `claims-allow.txt`.

## Files

- `UI-SPEC.md` is the design contract, written before the code; `UNSLOP_REVIEW.md` is the review of the QA screenshots; `palette.json` holds the declared contrast pairs; `design-entry.json` is the registry entry; `qa.config.json` drives the toolkit's QA runner.
- `src/main.ts` loads the data (with Retry on failure), `src/desk.ts` is the case desk, `src/comb.ts` the minute comb and gap tally, `src/plane.ts` the MG-t plane, `src/example.ts` the saved example on the first screen, `src/recall.ts` the recall chart, `src/copy.ts` all interface text, `src/playback.ts` the finite playback, `src/prefs.ts` storage that survives being denied, `src/export.ts` the packet download.
- `public/fonts/` holds the two Red Hat faces with their licenses.

The review packet is checked by `python3 tools/check_review_packet.py <packet.json>` from the package root.
