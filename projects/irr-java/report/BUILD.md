# Report build record

**Verified: 24 A4 pages (nine pages of report, then the appendix from page 10)**, compiled with `latexmk -pdf` and BibTeX, then rendered and inspected on 18 December 2026. The final build has no undefined references, missing citations or overfull boxes.

The report opens with an overview, a component-by-component summary of the improvements and a performance summary. It then states the IRR equation and the historical solver, takes the changes one at a time (cheaper evaluations, then a better search), each with its equation and measured effect, and ends with the optimised solver as a whole. The appendix covers the two solver designs, the twelve-stage ladder between them, and measurements in three layers (one NPV evaluation, preparation, complete solve) with a gap-order experiment, thread scaling, an accuracy comparison and a comparison with two open-source libraries. It uses 298 full benchmark configurations, 10,752 diagnostic rows and 2,304 library outcome rows. The author's account of who did what and the use of AI is `author-statement.tex`. Figures come from `scripts/analyze.py` (data) and `scripts/illustrations.py` (flowchart and existence sketch).

## Toolchain

The starting environment had no TeX compiler on `PATH`. A portable [TinyTeX v2026.11](https://github.com/rstudio/tinytex-releases/releases/tag/v2026.11) distribution was unpacked under `/tmp/irr-tex`, without a system-wide installation. The downloaded `TinyTeX-1-darwin-v2026.11.tar.xz` SHA-256 was `9416a257c4caea2f82351fa2f89252b8bd75dceeb0ce6e442d25530b1922a02d`. The missing `listings` and `microtype` packages were installed. Tool and package versions are in [tex-environment.txt](../results/tex-environment.txt); the build output is in [report-build.log](../results/report-build.log).

## Commands

From `projects/irr-java`, with a normal TeX installation:

```sh
.venv/bin/python scripts/verify_evidence.py
.venv/bin/python scripts/analyze.py
.venv/bin/python scripts/illustrations.py
cd report
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```

The invocation used in this environment:

```sh
cd report
PATH=/tmp/irr-tex/TinyTeX/bin/universal-darwin:$PATH \
  latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
cd ..
.venv/bin/python -m pip install -r scripts/review-requirements.txt
.venv/bin/python scripts/render_report.py
```

`render_report.py` asserts at least 10 pages and writes page previews and extracted text to `/tmp/irr-report-review`. The temporary compiler is not part of the repository.
