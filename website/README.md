# TurnShift website

A two-page static site for TurnShift, a research prototype that detects a change of author in the middle of an LLM chat. This is a proxy for account takeover. The site is built on the MIT-licensed [shadcn-dashboard-landing-template](https://github.com/shadcnstore/shadcn-dashboard-landing-template) by ShadcnStore (Vite + React + Tailwind v4 + shadcn/ui). See TEMPLATE-LICENSE.md.

## Pages

- `/` : landing page (hero, how it works, results, limitations, FAQ).
- `/demo` : replays five real message streams from the paper's Blended Skill Talk experiment. Nothing is computed in the browser and there is no server. The scores are the paper's cached scores.

## Run

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # type-check, build to dist/, copy index.html to 404.html
npm run preview    # serve dist/
npm run lint
```

## Demo data

- `src/data/demo-traces.json` is generated. Do not edit it by hand.
- Regenerate from the repository root: `python scripts/export_demo_traces.py`
- Verify it against the cached scores: `python scripts/export_demo_traces.py --check`
- The export picks streams by a fixed rule in user-id order. It includes a missed substitution and a benign stream, so the demo does not show hits only.
- The alarm line is the paper's threshold for one false alarm per 1,000 benign messages on Blended Skill Talk. It is specific to that corpus and was calibrated on the same data.
- Messages are from Blended Skill Talk (CC BY 4.0), shown unmodified.

## Deploy as static files

- The build output in `dist/` is plain static files.
- For a subfolder, such as GitHub Pages at `/turnshift`, build with `VITE_BASENAME=/turnshift npm run build` (no trailing slash). Leave it unset for a domain root.
- `dist/404.html` is a copy of `index.html`. A direct visit to `/demo` works on hosts that serve 404.html for unknown paths.
- Fonts are bundled (Inter, via `@fontsource-variable/inter`). The site makes no requests to other hosts.

## Content policy

- Every number on the site must appear in the paper (DOI 10.5281/zenodo.22636671) with the same qualifier.
- Do not write "detects account takeover" without "proxy". Do not describe the project as production-ready.
- The experiments are proxies, not real account-takeover incidents. Say so wherever results are shown.
- Do not add marketing claims that the paper does not support.
