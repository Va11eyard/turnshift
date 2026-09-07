# Paper

`turnshift.tex` is the LaTeX source for the arXiv submission:

> **TurnShift: Sequential Detection of Mid-Conversation Author Substitution via Behavioral User Profiling**
> Dinmukhammed Mynzhassar — Independent Research, February 2026
> arXiv: cs.CR (primary), cs.CL, cs.LG

The paper is archived at
[https://doi.org/10.5281/zenodo.22636671](https://doi.org/10.5281/zenodo.22636671)
(PDF and LaTeX source). The v1.0.1 code and evaluation artifacts are archived at
[https://doi.org/10.5281/zenodo.22636275](https://doi.org/10.5281/zenodo.22636275).
See [`CITATION.cff`](../CITATION.cff) for citation metadata.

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
