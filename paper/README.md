# Paper

`turnshift.tex` is the LaTeX source for the arXiv submission:

> **TurnShift: Sequential Detection of Mid-Conversation Author Substitution via Behavioral User Profiling**
> Dinmukhammed Mynzhassar — Independent Research, 2026
> arXiv: cs.CR (primary), cs.CL, cs.LG
>
> **Preprint, not peer reviewed.**
>
> **Build (2026-12-04):** builds cleanly with three `pdflatex turnshift.tex` passes
> (TeX Live 2026; no BibTeX step, the bibliography is inline). Needs IEEEtran plus
> microtype, multirow, cleveref, algorithmicx, caption, enumitem and xurl. The PDF is
> not tracked in git; the published copy is on Zenodo.

The paper is archived at
[https://doi.org/10.5281/zenodo.22636670](https://doi.org/10.5281/zenodo.22636670)
(PDF and LaTeX source; version 2, December 2026:
[https://doi.org/10.5281/zenodo.24818474](https://doi.org/10.5281/zenodo.24818474)).
The code and evaluation artifacts are archived at
[https://doi.org/10.5281/zenodo.22636274](https://doi.org/10.5281/zenodo.22636274)
(all versions; resolves to the latest release. v1.0.1, September 2026:
[https://doi.org/10.5281/zenodo.22636275](https://doi.org/10.5281/zenodo.22636275)).
See [`CITATION.cff`](../CITATION.cff) for citation metadata.

The primary-table score export and its user-clustered bootstrap intervals are in
`paper/data/primary_table_scores.csv` and `paper/data/primary_table_ci.json`,
produced by `scripts/export_primary_table_scores.py` and
`scripts/primary_table_ci.py`.

Table numbers change between revisions, so the docs and code refer to tables by
their LaTeX label:

| Label | Table |
|---|---|
| `tab:primary-results` | Primary per-message results (BST, Anthropic-HH) |
| `tab:override-ablation` | Override ablation on the primary slices |
| `tab:cusum` | Sequential author-substitution detection (headline result) |
| `tab:controls` | Donor controls (topic-matched, paraphrase, mimicry) |
| `tab:main` | Archived per-message table (diagnosed artifact). Called "Table III" in early drafts and "Table V" in v1.0.1 |
| `tab:override-ablation-enriched-artifact` | Archived enriched-protocol override attribution |

---

## Compiling

The paper uses a **manual bibliography** (`\thebibliography`), so no BibTeX or
Biber run is required. The PDF is built with [Tectonic](https://tectonic-typesetting.github.io/),
which fetches the required packages on first run and handles the re-runs needed
to resolve cross-references:

```bash
cd paper
tectonic turnshift.tex
```

The output is `turnshift.pdf`.

---

## Required LaTeX Packages

All packages are available in any standard TeX distribution
([TeX Live](https://www.tug.org/texlive/) 2022+ or [MiKTeX](https://miktex.org/) 22+):

| Package | Purpose |
|---|---|
| `geometry` | Page margins |
| `times` | Times New Roman font |
| `microtype` | Microtypography |
| `amsmath`, `amssymb` | Math symbols and equations |
| `graphicx` | Figure inclusion |
| `booktabs` | Publication-quality tables |
| `multirow` | Multi-row table cells |
| `xcolor` | Colour definitions |
| `hyperref` | Clickable cross-references and URLs |
| `cleveref` | Smart cross-references (`\Cref`) |
| `algorithm`, `algpseudocode` | Algorithm 1 pseudocode |
| `natbib` | Author-year citation style |
| `caption`, `subcaption` | Figure/table captions |
| `enumitem` | Compact lists |
| `url` | URL formatting |

On Debian/Ubuntu with TeX Live:

```bash
sudo apt install texlive-latex-extra texlive-fonts-recommended
```

---

## Relation to the Codebase

The paper describes exactly the system implemented in `src/turnshift/`.
To reproduce the reported numbers, follow the steps in
[`docs/reproducibility.md`](../docs/reproducibility.md).
