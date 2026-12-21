"""Generate README.md and the side-by-side comparison document.

The document follows the corrplot vignette, "An Introduction to corrplot
Package": the same sections, examples, and page format. The
page format is prettydoc's cayman theme, the theme the vignette is built
with, so the stylesheet here is that theme's stylesheet. The colors, the text
font and the header image are different; ``THIRD_PARTY_NOTICES.md`` has
the notices for the stylesheet.

The code for each example is in ``compare/vignette.py`` and the text is in
``compare/prose.py``, so the document always shows the code that made the
figures.

Usage
-----
    python compare/make_docs.py [--embed PATH]
"""

from __future__ import annotations

import base64
import io
import os
import re
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import prose
from evidence import evidence
from references import REFERENCES
from vignette import SECTIONS, SETUP_PY, SETUP_R

from corrplotpy import __version__

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIG = os.path.join(ROOT, "docs", "vig")
HERE = os.path.dirname(os.path.abspath(__file__))
CSS_PATH = os.path.join(HERE, "cayman.css")
BANNER_PATH = os.path.join(HERE, "banner.jpg")
JS_PATH = os.path.join(HERE, "builder.js")
BUILDER_DATA = os.path.join(ROOT, "docs", "builder_data.json")

README_HIGHLIGHTS = ["i03", "i07", "i09", "r01", "v06", "n07"]

# What each highlight shows. Three of them come from one section, so the
# section title would repeat.
HIGHLIGHT_TITLES = {
    "i03": "The default symbol",
    "i07": "Ellipses, upper triangle, AOE sequence",
    "i09": "A different symbol in each half",
    "r01": "Hierarchical sequence with cluster rectangles",
    "v06": "Stars at three significance levels",
    "n07": "A matrix that is not a correlation matrix, with plotmath labels",
}

FUNCTION_MAP = [
    ("corrplot", "corrplot", "show a correlation matrix"),
    ("corrplot.mixed", "corrplot_mixed", "a different symbol in each half"),
    ("cor.mtest", "cor_mtest", "p-values and confidence limits"),
    ("corrMatOrder", "corrMatOrder", "AOE, FPC, hclust, and alphabet sequences"),
    ("corrRect", "corrRect", "rectangles by index, name, or corners"),
    ("corrRect.hclust", "corrRect_hclust", "rectangles around the clusters"),
    ("colorlegend", "colorlegend", "a color bar without a matrix"),
    ("COL1", "COL1", "sequential palettes"),
    ("COL2", "COL2", "diverging palettes"),
]

TITLE_BY_ID = {c["id"]: (s["title"], c) for s in SECTIONS for c in s["chunks"]}


def n_chunks() -> int:
    return sum(len(s["chunks"]) for s in SECTIONS)


# ----------------------------------------------------------------------
# README
# ----------------------------------------------------------------------
def readme() -> str:
    highlights = "".join(
        """### %s

<table>
<tr><th align="left">Python</th><th align="left">R</th></tr>
<tr><td valign="top">

```python
%s
```

</td><td valign="top">

```r
%s
```

</td></tr>
</table>

![%s](docs/vig/%s.png)

""" % (HIGHLIGHT_TITLES[i], TITLE_BY_ID[i][1]["py"], TITLE_BY_ID[i][1]["r"],
       HIGHLIGHT_TITLES[i], i)
        for i in README_HIGHLIGHTS)

    func_rows = "\n".join("| `%s` | `%s` | %s |" % (py, r, what)
                          for r, py, what in FUNCTION_MAP)
    ref_items = "__REF_ITEMS__"

    text = ("""# corrplotpy __VERSION__

[![PyPI version](https://img.shields.io/pypi/v/corrplotpy.svg)](https://pypi.org/project/corrplotpy/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22287087.svg)](https://doi.org/10.5281/zenodo.22287087)
[![tests](https://github.com/rowanterra/corrplotpy/actions/workflows/tests.yml/badge.svg)](https://github.com/rowanterra/corrplotpy/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-forestgreen.svg)](LICENSE)
![Python 3.10 to 3.14](https://img.shields.io/badge/python-3.10%%20to%%203.14-forestgreen.svg)

`corrplotpy` is a Python port of the R package
[corrplot](https://github.com/taiyun/corrplot) 0.95 (Wei & Simko, 2024b) on
`matplotlib`. `corrplotpy` has a Python function for each function in
`corrplot`, with the same argument names and defaults, and output that agrees
with R within the tolerances the Verification section reports. The one change
in syntax is that a dot in an R argument name is replaced with an underscore
in the Python implementation. [The comparison document](docs/comparison.html)
has a style builder that writes the Python code or the R code for a plot and
shows the examples of the `corrplot` vignette in Python and in R.

`corrplot` displays a correlation matrix with approximately 50 parameters,
seven symbols, four reordering algorithms, and a significance test in each
cell. `matplotlib` and `seaborn` draw a heatmap of a matrix, but neither
library draws the symbols, computes the orderings, or marks the cells that
fail a test. Two Python implementations have the `corrplot` name. The
`Corrplot` class of biokit (Cokelaer, 2021) draws eight symbols and orders by
a SciPy linkage, and the `corrplot` function of Louridas (2013) draws
ellipses and blanks cells by a p-value threshold. Neither implementation
follows the R argument list or reports agreement with R output, so switching
an analysis pipeline from R to Python has required writing the plot again,
and the new plot did not have the same formatting.

The examples in [the comparison document](docs/comparison.html) were run in
both languages at one figure size, 7 by 7 inches at 100 dpi with a 12
point font. The comparison script placed the two plots side by side, added
the labels and the divider, and reduced the combined PNG to a 192-color
palette; neither plot was retouched or rescaled. The cell table each call
returns was compared as well; the Verification section below reports the
recorded agreement.

## Install

```
pip install corrplotpy
```

The development version installs from the repository with
`pip install git+https://github.com/rowanterra/corrplotpy.git`, and a clone
installs with `pip install -e .`.

Dependencies: numpy 1.24 or later, scipy 1.10 or later, pandas 2.0 or later, and
matplotlib 3.7 or later; CI tests those floors and the current releases.

### Platforms

corrplotpy is Python code with no compiled part, so one wheel installs on
Windows, macOS, and Linux. CI runs the test suite on the systems below,
installs the built wheel on Windows, macOS, and Linux, and draws a plot in a
desktop window on those three systems.

| System | Processor | Python |
| --- | --- | --- |
| Linux (Ubuntu) | x86-64 | 3.10 to 3.14 |
| Linux (Ubuntu) | ARM64 | 3.14 |
| macOS | Apple silicon | 3.10 and 3.14 |
| macOS | Intel | 3.14 |
| Windows | x86-64 | 3.10 and 3.14 |
| Windows | ARM64 | 3.14 |

A computer without a display needs no setting, because the plot is drawn by
the matplotlib backend that is active, including the file-only backends
`agg`, `pdf`, `svg`, and `ps`. The figure can differ slightly between systems
because the installed fonts differ (see Differences from R).

## Translating R code

Replace each dot in an argument name with an underscore.

| Python | R |
| --- | --- |
| `corrplot(M, method='ellipse')` | `corrplot(M, method = 'ellipse')` |
| `corrplot(M, tl_col='black')` | `corrplot(M, tl.col = 'black')` |
| `corrplot(M, p_mat=p, sig_level=0.01)` | `corrplot(M, p.mat = p, sig.level = 0.01)` |
| `corrplot(M, addCoef_col='grey20')` | `corrplot(M, addCoef.col = 'grey20')` |
| `corrplot_mixed(M, lower='number')` | `corrplot.mixed(M, lower = 'number')` |
| `cor_mtest(mtcars())['p']` | `cor.mtest(mtcars)$p` |
| `res.corrPos` | `res$corrPos` |

R finds an argument name from a prefix, but Python does not. Write `plotCI`
and `lowCI_mat` in full, not `plotC` and `lowCI`.

corrplotpy provides nine corrplot-compatible entry points, one for each
public function of the R package, together with Python-specific helpers
(`cor_test`, `color_ramp_palette`, `plotmath_to_mathtext`, `mtcars`, and the
`CorrplotResult` class).

| Python | R | Function |
| --- | --- | --- |
%s

`compare/check_api.py` reads the R argument list with `formals()` and compares
it with the Python signatures. The full table is in
[docs/api_mapping.md](docs/api_mapping.md).

## Quick start

<table>
<tr><th align="left">Python</th><th align="left">R</th></tr>
<tr><td valign="top">

```python
%s

corrplot(M, method='ellipse', order='AOE')
```

</td><td valign="top">

```r
%s

corrplot(M, method = 'ellipse', order = 'AOE')
```

</td></tr>
</table>

`corrplot()` returns the three objects that R returns (`.corr`, the matrix in
the new order; `.corrPos`, one row for each cell; and `.arg`) together with
the matplotlib `.fig` and `.ax` and the `.canvas` that draws on the axes.
`res.save('plot.png')` writes the figure, with
options for format, resolution, size, and transparency; `res.fig.savefig()` is
the raw matplotlib call underneath.

## Documentation

[docs/comparison.html](docs/comparison.html) has two tabs. The first tab
shows how to use `corrplotpy`. A style builder writes the code for a plot (the
controls set the parameters, the preview shows the result, and the page writes
the Python code or the R code for that plot), and an anatomy figure numbers
each part of a corrplot with the parameter that changes that part. In the
second tab, the same examples are shown in Python and in R, to show that the
two packages agree for those examples. The examples come from the corrplot
vignette (Wei & Simko, 2024a), [An Introduction to corrplot
Package](https://cran.r-project.org/web/packages/corrplot/vignettes/corrplot-intro.html).
A vignette is the long-form documentation that an R package contains.

[docs/citation_audit.xlsx](docs/citation_audit.xlsx) has one row for each
reference in the document: the sentence that cites it, the full reference,
the source consulted, a quote from it, and the verification status.

## Examples

Six of the %d pairs from [the comparison document](docs/comparison.html),
which follows the corrplot vignette section by section. corrplotpy drew the
left figure and R drew the right figure.

%s
## Verification

The numbers below come from files that the comparison scripts wrote with
__R_VERSION__ and corrplot __CORRPLOT__ on __RECORDED__. The platform, locale,
and BLAS/LAPACK libraries are in `docs/r_environment.json`, and the scripts
stop if another corrplot version is loaded.

`compare/run_vignette.py` renders the figures of the comparison document in
both languages and compares the cell tables of the examples that return one.
__VIG_COMPARED__ of the __VIG_FIGURES__ figures return a table, and
__VIG_MATCHING__ of __VIG_COMPARED__ agree, largest difference __VIG_MAX__
(`docs/vignette_parity.json`). The scripts do not compare the other
__VIG_NOT_COMPARED__ figures. Six end in a legend, rectangles, or text drawn
on an existing plot and return no table, and the ordering of the other two
comes from the seriation package.

`compare/compare_values.py` does the same for a second set of __EX_COMPARED__
examples: __EX_MATCHING__ of __EX_COMPARED__ agree, largest difference
__EX_MAX__ (`docs/examples_parity.json`).

`compare/compare_tests.py` compares `cor_test()` with R's `cor.test()` over
__GRID_CASES__ cases: sample sizes __GRID_SIZES__, three methods, three
alternatives, exact and asymptotic, with and without ties, with and without
the continuity correction. __GRID_AGREE__ of __GRID_CASES__ agree within
__GRID_TOL__; the largest p-value difference is __GRID_MAX_P__ and the
largest estimate difference is __GRID_MAX_EST__ (`docs/tests_parity.json`).

`compare/check_api.py` reads each R argument list with `formals()` and compares
it with the Python signature: __ARGUMENTS__ named arguments, all present with
the same default; the __DOTS__ dots arguments become explicit keywords
(`docs/api_mapping.md`).

The __TESTS__ tests in `tests/` use values recorded from R and do not need R;
__TESTS_PASSED__ of __TESTS__ passed in the run that wrote this file.
They cover palettes color by color, the linkages compared with R's leaf order,
p-values and statistics from the three test methods including ties and the
continuity correction, cell tables, symbol dimensions, input validation, the
`save()` method, and the code the style builder generates, which one test runs
through the package.

Agreement with R required explicit handling of palette truncation, the
`hclust` linkages, `cor_test`, symbol geometry, and text layout.

`COL2('RdBu', 200)` returns the 200 color codes that R returns because the
port truncates each channel where R truncates it, and rounding instead would
change many of the codes. With `n` palette colors numbered from 1 as in R, the
cell for `r` takes color `min(n, floor((r + 1) / 2 * n) + 1)`.

The linkages of `hclust` needed a transform. R applies the Lance-Williams
equation to the distances for `ward.D`, `median`, and `centroid`; SciPy squares
the distances first. corrplotpy passes SciPy the square root of the distance for
those three, which reproduces R's merge sequence on the test matrices. R
accepts nine linkage names, of which `ward` and `ward.D` select the same
method.

`cor_test` follows R's `cor.test`. Pearson uses R's t statistic and Fisher z
interval. Kendall uses R's exact distribution below n = 50 without ties and
R's tie-corrected z statistic otherwise, with the continuity correction R
applies. Spearman uses exact enumeration through n = 9, the Edgeworth series
of Best and Roberts (1975) for 10 <= n <= 1290, and the t approximation above
that.

Symbol geometry is R's: radius `0.9 * sqrt(|r|) / 2` for the circle, side
`sqrt(|r|)` for the square, 99 points for the ellipse, R's angle and point
count for the pie, and R's dimensions for the marks on cells that fail the
test. R's `pch` symbols map to the nearest matplotlib markers.

Layout depends on text measurement. corrplotpy measures text in a
Helvetica-metric font, which is what the R device measures with, and the
comparisons here were rendered with Liberation Sans on both sides. corrplotpy
also widens the coordinate range to fill the plot area, as
`plot.window(asp = 1)` does. The font fallback is described under Differences
from R.

## Differences from R

The AOE and FPC sequences can come out reversed. Both use the signs of the
first two eigenvectors, and LAPACK leaves those signs arbitrary, so the result
depends on the LAPACK build, in R as well. The default `eigen_sign='lapack'`
takes the signs LAPACK returns, as R does, and agreed with R in the recorded
environment. `eigen_sign='max_abs'` normalizes the signs, which removes the
reversal; a matrix with repeated eigenvalues can still order differently.

plotmath is translated to matplotlib mathtext, within limits. A label that
starts with `:`, `=`, or `$` is treated as an R plotmath expression, and
`corrplotpy.plotmath` handles Greek names, subscripts, superscripts, `sqrt`,
`frac`, the font functions, and the usual operators. Other expressions stay as
plain text.

Python has no equivalent of R's dots argument. corrplotpy takes a keyword
argument for each parameter, and graphical parameters do not pass through to
`text()` or `title()`. Python also does not complete an argument name or an
argument value from a prefix, where R's `match.arg` accepts `'ell'` for
`'ellipse'`, so `plotC` becomes `plotCI`, `lowCI` becomes `lowCI_mat`, and
`method='ellipse'` is spelled out.

`corrMatOrder` always returns zero-based positions. For `order='alphabet'`, R
returns names. The alphabetical order ignores case and uses case only to
break ties, on every system. The order in R follows the locale.

Text layout depends on the installed fonts. corrplotpy prefers a font with
Helvetica metrics and takes the first it finds from Nimbus Sans, Helvetica,
Arial, Liberation Sans, and FreeSans. Without one of those it falls back to an
installed sans-serif font, usually DejaVu Sans, which is wider, so the space
around the labels changes. matplotlib 3.11 stops with an error for small text
in the Helvetica of macOS
([matplotlib issue 32650](https://github.com/matplotlib/matplotlib/issues/32650)),
so corrplotpy tests the font first and uses Arial, which has the same metrics,
where the error occurs.

R's `pch` symbols are drawn with the nearest matplotlib marker, and text with
an `adj` value other than 0, 0.5, and 1 is centered. Both are close
approximations of the R output.

## Rebuilding the comparison

R with corrplot 0.95 is necessary, and the seriation package for one section
of the comparison document.

```
python compare/run_vignette.py     # make the figures of the document
python compare/compare_values.py   # compare the second example set
python compare/compare_tests.py    # compare cor_test() with cor.test()
python compare/check_api.py --markdown docs/api_mapping.md
python compare/make_docs.py        # make this file and the document
pytest                             # R is not necessary
```

## Releasing

Run `python compare/bump_version.py X.Y.Z`, which writes the version into
`corrplotpy/__init__.py`, `CITATION.cff`, `README.md`, the paper's citation, and a new
section of `CHANGELOG.md`, then write the changelog entry and rerun the
three comparison scripts with R so that the recorded evidence names the new
version. Run `python compare/make_docs.py` and publish a GitHub release
tagged `vX.Y.Z`. A test fails when any file states a version other than the
package version, and the `publish` workflow refuses a tag that differs
from the package version. The `publish` workflow runs the checks in
[docs/checks.md](docs/checks.md), builds the wheel and the sdist, and
uploads them to PyPI through trusted publishing, so no token is stored in
the repository. Zenodo archives the same release and assigns a version DOI
under the concept DOI in the citation, with the metadata in `.zenodo.json`. The sdist contains the package and the tests but not `docs/` or
`compare/`, so the tests that read the comparison assets skip there.
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) has the notices for the
stylesheet of the comparison document.

## Citation

Terra, R. R. (2026). corrplotpy: Visualization of a correlation matrix in
Python with a style builder (Version __VERSION__) [Computer software].
Zenodo. https://doi.org/10.5281/zenodo.22287087

```bibtex
@Manual{corrplotpy,
  title  = {corrplotpy: Visualization of a Correlation Matrix in Python with a Style Builder},
  author = {Rowan R. Terra},
  year   = {2026},
  note   = {Version __VERSION__},
  doi    = {10.5281/zenodo.22287087},
  url    = {https://github.com/rowanterra/corrplotpy}
}
```

The DOI resolves to the newest release archived on Zenodo; each release
has a DOI of its own on the Zenodo record. `CITATION.cff` has the same
citation in the format GitHub reads. Please also cite Wei and Simko (2024) for the R package where applicable.

## License and credit

`corrplotpy` is a port of `corrplot` by Taiyun Wei and Viliam Simko (Wei & Simko, 2024b), with contributions
from Michael Levy, Yihui Xie, Yan Jin, Jeff Zemla, Moritz Freidank, Jun Cai,
and Tomas Protivinsky. The R package is MIT licensed and is at
[github.com/taiyun/corrplot](https://github.com/taiyun/corrplot). corrplotpy
has the same license and keeps the original copyright notice with its own.
corrplotpy is not an official part of the R package.

The ellipse is from Murdoch and Chow (1996). The pie and the shade are from
Friendly (2002). The R package records the same
credit.

The example data is `mtcars` (Henderson & Velleman, 1981) from R, so both
languages use the same numbers. Two examples use the Zoo data set (Forsyth,
1990) from the seriation package.

Claude (Anthropic, 2026a, 2026b), in sessions configured as Opus 5 and Fable
5.1, was used to audit and assist with the preparation of this package.

## References

%s
""" % (func_rows, SETUP_PY, SETUP_R, n_chunks(), highlights,
       ref_items)).replace("__VERSION__", __version__)
    # The reference list is the same list as the comparison document's:
    # the works that the package and the documentation cite.
    text = text.replace("__REF_ITEMS__", "\n".join(
        "- %s" % r["apa"] for r in sorted(REFERENCES, key=lambda r: r["apa"])))
    for key, value in evidence().items():
        text = text.replace("__%s__" % key.upper(), str(value))
    return absolute_links(text)


REPO = "https://github.com/rowanterra/corrplotpy"
RAW = "https://raw.githubusercontent.com/rowanterra/corrplotpy/main"
PAGES = "https://rowanterra.com/corrplotpy"


def absolute_links(text: str) -> str:
    """Point the relative links of the README at the repository on GitHub.

    PyPI shows the README as the project description and cannot resolve
    a relative path, so images use the raw file URL and other files the
    repository page; the same links work on GitHub.
    """
    def image(m):
        return "![%s](%s/%s)" % (m.group(1), RAW, m.group(2))

    def link(m):
        path = m.group(2)
        if path == "docs/comparison.html":
            # the rendered page, served by GitHub Pages from docs/
            return "[%s](%s)" % (m.group(1), PAGES + "/comparison.html")
        return "[%s](%s/blob/main/%s)" % (m.group(1), REPO, path)

    text = re.sub(r"!\[([^\]]*)\]\((?!https?://|#)([^)\s]+)\)", image, text)
    text = re.sub(r"(?<!!)\[([^\]]*)\]\((?!https?://|#)([^)\s]+)\)", link, text)
    # the license badge is an image link inside a link
    return text.replace("](LICENSE)", "](%s/blob/main/LICENSE)" % REPO)


# ----------------------------------------------------------------------
# comparison document
# ----------------------------------------------------------------------
# Additions to the cayman stylesheet: the code panes sit two to a row, and the
# figure pair sits below them. Everything else is the theme as shipped.
EXTRA_CSS = """
.main-content .pair {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.8rem;
  margin-bottom: 1rem;
}
.main-content .pair > div { min-width: 0; }
.main-content .pair pre { margin-bottom: 0; font-size: 0.8rem; }
/* long calls wrap inside the pane instead of running off the right edge */
.main-content .pair pre code,
.main-content .recipe-row pre code {
  white-space: pre-wrap;
}
/* a complete example: the code on the left, the plot on the right */
.main-content .recipe-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 330px;
  gap: 1rem;
  align-items: start;
  margin-bottom: 2rem;
}
.main-content .recipe-row pre { margin: 0; font-size: 0.74rem; }
.main-content .recipe-row figure.recipe { margin: 0; }
.main-content .recipe-row figure.recipe img { width: 100%; }
.main-content .lang {
  font-size: 0.75rem;
  letter-spacing: 0.08em;
  color: #24503d;
  margin-bottom: 0.25rem;
}
.main-content figure { margin: 0 0 2rem; }
.main-content figure.recipe { margin: 0.5rem 0 2.2rem; }
.main-content figure.recipe img { width: 420px; max-width: 100%; }
.main-content figure img {
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
}
.main-content .note {
  border-left: 0.3rem solid #cfc7d4;
  padding: 0 1rem;
  color: #6c7069;
  margin-bottom: 1rem;
}
.main-content .verification {
  padding: 1rem 1.5rem;
  background-color: #f0f2ee;
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
  margin-bottom: 1.5rem;
}
@media screen and (max-width: 42em) {
  .main-content .pair { grid-template-columns: 1fr; }
}
@media screen and (max-width: 56em) {
  .main-content .recipe-row { grid-template-columns: 1fr; }
  .main-content .recipe-row figure.recipe img { width: 360px; max-width: 100%; }
}

/* tabs */
.tabs {
  max-width: 64rem;
  margin: 0 auto;
  padding: 1.2rem 4rem 0;
  display: flex;
  gap: 0.5rem;
}
.tabs button {
  font: inherit;
  font-size: 1rem;
  color: #414a44;
  background-color: #f0f2ee;
  border: solid 1px #d7dbd4;
  border-bottom: none;
  border-radius: 0.3rem 0.3rem 0 0;
  padding: 0.55rem 1.2rem;
  cursor: pointer;
}
.tabs button[aria-selected="true"] {
  color: #24503d;
  background-color: #fff;
  font-weight: bold;
  box-shadow: inset 0 3px 0 #24503d;
}
.tabs-rule { max-width: 64rem; margin: 0 auto; padding: 0 4rem; }
.tabs-rule div { border-top: solid 1px #d7dbd4; }
.main-content, .toc { background-color: transparent; }
.main-content .verification { background-color: #f5f0f6;
  border-color: #e2dae5; }
[hidden] { display: none !important; }

/* style builder */
.builder {
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
  padding: 1.2rem;
  margin-bottom: 1.5rem;
  /* wider than the text column, so the controls and the preview sit side
     by side; the preview stays in view while the control groups scroll */
  --builder-width: min(78rem, 100vw - 2rem);
  width: var(--builder-width);
  margin-left: calc((100% - var(--builder-width)) / 2);
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  gap: 1.4rem;
  align-items: start;
}
.builder .controls { margin-bottom: 0; min-width: 0; }
.builder .group {
  background-color: #f7f6f2;
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
  padding: 0.5rem 0.9rem;
  margin-bottom: 0.5rem;
}
.builder .group[open] { background-color: #f0f2ee; }
.builder .group summary {
  cursor: pointer;
  font-size: 0.85rem;
  letter-spacing: 0.03em;
  color: #24503d;
  font-weight: 700;
  padding: 0.15rem 0;
}
.builder .group .grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.7rem 1rem;
  padding: 0.7rem 0 0.2rem;
}
.main-content details.feature {
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
  background-color: #f7f6f2;
  padding: 0.6rem 1.1rem;
  margin-bottom: 0.6rem;
}
.main-content details.feature[open] { background-color: #fff; }
.main-content details.feature > summary {
  cursor: pointer;
  font-size: 1.15rem;
  font-weight: 700;
  color: #24503d;
  padding: 0.2rem 0;
}
.main-content details.feature .count {
  float: right;
  font-size: 0.85rem;
  font-weight: normal;
  color: #6c7069;
  padding-top: 0.35rem;
}
.main-content details.feature > :nth-child(2) { margin-top: 1rem; }
.main-content details.guide { margin-top: 1.2rem; }
.main-content .contents {
  padding: 1rem 1.4rem;
  background-color: #f0f2ee;
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
  margin-bottom: 1.5rem;
}
.main-content .contents ul { margin: 0.3rem 0 0; padding-left: 1.3rem; }
.builder .info {
  position: relative;
  display: inline-block;
  margin-left: 0.4rem;
  vertical-align: -0.15em;
  color: #6a4a74;
  cursor: help;
}
.builder .info .tip {
  position: absolute;
  left: 0;
  top: 1.5em;
  z-index: 5;
  width: 24rem;
  max-width: 70vw;
  padding: 0.6rem 0.75rem;
  font-size: 0.85rem;
  font-weight: normal;
  line-height: 1.45;
  color: #262b26;
  background-color: #fff;
  border: solid 1px #cfc7d4;
  border-radius: 0.3rem;
  box-shadow: 0 2px 6px rgba(30, 42, 34, 0.15);
  visibility: hidden;
  opacity: 0;
}
.builder .info:hover .tip, .builder .info:focus .tip { visibility: visible;
  opacity: 1; }
.builder label.check {
  display: flex;
  gap: 0.35rem;
  align-items: center;
  align-self: end;
  padding-bottom: 0.4rem;
}
.builder label { display: block; font-size: 0.82rem; color: #414a44; }
.builder label span {
  display: block;
  font-size: 0.72rem;
  letter-spacing: 0.06em;
  color: #24503d;
  margin-bottom: 0.2rem;
}
.builder select, .builder input[type="number"], .builder input[type="text"] {
  font: inherit;
  font-size: 0.85rem;
  width: 100%;
  padding: 0.3rem;
  color: #4a544d;
  background-color: #f0f2ee;
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
}
.builder .picker { grid-column: 1 / -1; font-size: 0.82rem; }
.builder .picker span {
  display: block;
  font-size: 0.72rem;
  letter-spacing: 0.06em;
  color: #24503d;
  margin-bottom: 0.2rem;
}
.builder .chips { display: flex; flex-wrap: wrap; gap: 0.3rem; }
.builder .picker.symbols { display: flex; flex-wrap: wrap; gap: 0.4rem 1.6rem; }
.builder .picker label.under { display: inline-block; margin-top: 0.35rem; padding: 0; }
.builder .inline { display: flex; flex-wrap: wrap; gap: 0.5rem 1rem;
  align-items: center; }
.builder .inline label.check { padding: 0; align-self: center; }
.builder .checks-cell { align-self: end; padding-bottom: 0.45rem; }
.builder .inline .sub { font-size: 0.7rem; letter-spacing: 0.06em;
  color: #6c7069; }
.builder .inline label.size { display: flex; gap: 0.5rem;
  align-items: center; }
.builder .inline label.size input { width: 5.2rem; }
.builder .chip {
  padding: 0.15rem;
  line-height: 0;
  background-color: #f0f2ee;
  border: solid 1px #d7dbd4;
  border-radius: 0.3rem;
  cursor: pointer;
}
.builder .chip svg { width: auto; background: none; }
.builder .chip[aria-pressed="true"] {
  border-color: #6a4a74;
  box-shadow: 0 0 0 1px #6a4a74;
  background-color: #fff;
}
.builder .output {
  position: sticky;
  top: 1rem;
  min-width: 0;
}
.builder .output pre { margin: 0.8rem 0 0.6rem; min-height: 7rem;
  max-height: 16rem; overflow: auto; }
.builder .output pre code { white-space: pre; }
.builder svg { width: 100%; height: auto; background: #fff; }
.builder .bar { display: flex; gap: 0.8rem; align-items: center;
  flex-wrap: wrap; }
.builder .bar button {
  font: inherit;
  font-size: 0.85rem;
  color: #fff;
  background-color: #24503d;
  border: none;
  border-radius: 0.3rem;
  padding: 0.35rem 0.9rem;
  cursor: pointer;
  white-space: nowrap;
}
.builder .bar button.plain { color: #4a544d; background-color: #f0f2ee;
  border: solid 1px #d7dbd4; }
.builder .bar label { display: inline-flex; gap: 0.3rem; align-items: center; }
.builder .bar .status { font-size: 0.85rem; color: #4a544d; }
@media screen and (max-width: 60em) {
  .builder { grid-template-columns: 1fr; }
  .builder .group .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .builder .output { position: static; }
  .tabs, .tabs-rule { padding-left: 1rem; padding-right: 1rem; }
}
"""


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def recipe_images() -> dict:
    """Run each complete example and save the plot it draws.

    The code shown on the page is the code that ran, so the image beside it
    cannot drift from the text. The examples write their own files, so they
    run in a temporary directory; the figure is then saved again for the
    page at a smaller size.
    """
    import tempfile

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    outdir = os.path.join(ROOT, "docs", "recipes")
    os.makedirs(outdir, exist_ok=True)
    paths = {}
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            namespace: dict = {}
            exec(prose.RECIPE_SETUP, namespace)
            for recipe in prose.RECIPES:
                plt.close("all")
                exec(recipe["code"], namespace)
                fig = plt.figure(plt.get_fignums()[-1])
                path = os.path.join(outdir, "%s.png" % recipe["id"])
                fig.savefig(path, dpi=100, facecolor="white")
                paths[recipe["id"]] = path
        finally:
            os.chdir(cwd)
            plt.close("all")
    return paths


def data_uri(path: str, width: int = 1100) -> str:
    """Downscale and quantize a PNG, then encode it for inline embedding."""
    from PIL import Image

    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)),
                       Image.Resampling.LANCZOS)
    im = im.convert("P", palette=Image.Palette.ADAPTIVE, colors=192)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def code_pair(r_code: str, py_code: str) -> str:
    """Python on the left, R on the right, in that order everywhere."""
    return ('<div class="pair">'
            '<div><div class="lang">PYTHON</div><pre><code>%s</code></pre></div>'
            '<div><div class="lang">R</div><pre><code>%s</code></pre></div>'
            "</div>" % (esc(py_code), esc(r_code)))


# The controls of the style builder, in groups. Each group is a panel that
# opens and closes, so a user sees one subject at a time.
SELECT = "select"
NUMBER = "number"
TEXT = "text"
CHECK = "check"
PICKER = "picker"
SYMBOLS = "symbols"
PALETTES = "palettes"
NUMBERS_ROW = "numbers"
CHECKS = "checks"

GROUPS: list[dict[str, Any]] = [
    dict(
        title="Correlation method, symbol and sequence",
        open=True,
        note=("The correlation method is not a parameter of corrplot(). "
              "The method selects the step that computes the matrix, "
              "df.corr(method=...). Pearson measures how near the data is "
              "to a straight line. Spearman and Kendall measure a relation "
              "between the ranks, so Spearman or Kendall fits ordered data "
              "and data with large outliers. The symbol sets the shape "
              "drawn in each cell. The type 'mixed' draws one symbol in the "
              "upper triangle and another in the lower triangle, with "
              "corrplot_mixed()."),
        controls=[
            (SELECT, "cp-cormethod", "CORRELATION METHOD", [
                ("pearson", "Pearson"), ("spearman", "Spearman"),
                ("kendall", "Kendall")]),
            (SELECT, "cp-type", "TYPE", [("full", "full"), ("upper", "upper"),
                                         ("lower", "lower"),
                                         ("mixed", "mixed, two symbols")]),
            (SELECT, "cp-order", "ORDER", [
                ("original", "original"), ("AOE", "AOE"), ("FPC", "FPC"),
                ("hclust", "hclust"), ("alphabet", "alphabet")]),
            # the two symbol pickers share one row; the second is shown for
            # the mixed type
            (SYMBOLS, "cp-method-picker", "SYMBOL (method)",
             ("cp-lower-picker", "LOWER SYMBOL (lower)")),
            (SELECT, "cp-addrect", "CLUSTER OUTLINES",
             [(str(k), "none" if k == 0 else str(k))
              for k in (0, 2, 3, 4, 5, 6)]),
            (CHECKS, "cp-diag", "", [("cp-diag", "diagonal", True),
                                     ("cp-outline", "outline", False)]),
        ],
    ),
    dict(
        title="Color and numbers",
        open=True,
        note=("The color scale runs from -1 to +1 in a correlation "
              "plot. The scale is not a min-max scale of the matrix and "
              "not a z-score. With n palette colors counted from 1 as in "
              "R, the cell for r takes color number floor((r + 1) / 2 * n) "
              "+ 1, and r = 1 takes the last color, so the value 0 is the "
              "middle color. A matrix that is not a "
              "correlation matrix needs is_corr=False and a range in "
              "col_lim. The first row of palettes is the six diverging "
              "ColorBrewer palettes of COL2() and four perceptually "
              "uniform matplotlib colormaps, viridis, cividis, plasma, and "
              "magma. The second row is the ten sequential ColorBrewer "
              "palettes of COL1(). The ColorBrewer palettes in corrplot "
              "all have the colorblind-safe flag in ColorBrewer (Harrower "
              "& Brewer, 2003), and cividis was designed for color vision "
              "deficiency (Nu\u00f1ez et al., 2018). corrplot(col='viridis') "
              "takes a matplotlib colormap by name. The reverse switch "
              "turns the palette around, so the first color is at +1."),
        controls=[
            (PALETTES, "cp-palette-picker", "PALETTE", None),
            (NUMBERS_ROW, "cp-coefcol-picker", "NUMBERS", None),
        ],
    ),
    dict(
        title="Text labels",
        open=False,
        note="",
        controls=[
            (SELECT, "cp-tlpos", "LABEL PLACE", [
                ("auto", "match the layout"), ("lt", "left and top"),
                ("ld", "left, top on the diagonal"),
                ("td", "top, left on the diagonal"),
                ("d", "on the diagonal"), ("n", "none")]),
            (SELECT, "cp-tlcol", "LABEL COLOR", [
                ("red", "red"), ("black", "black"), ("grey20", "grey20"),
                ("navy", "navy")]),
            (SELECT, "cp-tlsrt", "COLUMN LABEL ANGLE", [
                ("90", "90 degrees"), ("45", "45 degrees"),
                ("0", "0 degrees")]),
            (SELECT, "cp-tlsrtrow", "ROW LABEL ANGLE", [
                ("0", "0 degrees"), ("45", "45 degrees"),
                ("90", "90 degrees")]),
            (NUMBER, "cp-tlcex", "LABEL SIZE", (0.4, 2.0, 0.1, 1)),
            (TEXT, "cp-title", "TITLE", "none"),
            (SELECT, "cp-font", "FONT", [
                ("default", "default (Helvetica metrics)"),
                ("Helvetica", "Helvetica"), ("Arial", "Arial"),
                ("Calibri", "Calibri"),
                ("Times New Roman", "Times New Roman")]),
        ],
    ),
    dict(
        title="Legend and significance",
        open=False,
        note="",
        controls=[
            (SELECT, "cp-clpos", "COLOR LEGEND", [
                ("auto", "match the layout"), ("r", "at the right"),
                ("b", "below"), ("n", "none")]),
            (SELECT, "cp-insig", "CELLS ABOVE THE LEVEL", [
                ("none", "no test"), ("pch", "mark with a cross"),
                ("blank", "leave blank"),
                ("label_sig", "stars on the significant")]),
            (NUMBER, "cp-siglevel", "LEVEL", (0.001, 0.5, 0.005, 0.05)),
        ],
    ),
    dict(
        title="File output",
        open=False,
        note="",
        controls=[
            (SELECT, "cp-format", "FILE FORMAT", [
                ("png", "PNG"), ("svg", "SVG"), ("pdf", "PDF")]),
            (NUMBER, "cp-dpi", "DPI", (72, 600, 1, 200)),
            (NUMBER, "cp-width", "WIDTH, INCH", (3, 20, 0.5, 7)),
            (NUMBER, "cp-height", "HEIGHT, INCH", (3, 20, 0.5, 7)),
            (CHECK, "cp-transparent", "transparent", False),
            (CHECK, "cp-utc", "UTC name", False),
        ],
    ),
]

# The rows that go dim when the control that they need is off.
ROW_IDS = {"cp-addrect": "cp-rect-row", "cp-siglevel": "cp-sig-row"}


def info_icon(text: str) -> str:
    """An (i) that gives the text when the pointer rests on it."""
    if not text:
        return ""
    return ('<span class="info" tabindex="0" role="note" aria-label="%s">'
            '<svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true">'
            '<circle cx="8" cy="8" r="7" fill="none" stroke="currentColor"/>'
            '<circle cx="8" cy="4.3" r="0.95" fill="currentColor"/>'
            '<rect x="7.2" y="6.5" width="1.6" height="5.6" rx="0.5" '
            'fill="currentColor"/></svg>'
            '<span class="tip">%s</span></span>' % (esc(text), esc(text)))


def _control(kind, cid, label, spec) -> str:
    """One control of the style builder."""
    row = ROW_IDS.get(cid, "")
    row_id = ' id="%s"' % row if row else ""

    if kind == PICKER:
        return ('<div class="picker"><span>%s</span>'
                '<div class="chips" id="%s"></div></div>' % (label, cid))
    if kind == PALETTES:
        # the chips and, under them, the switch that reverses the palette
        return ('<div class="picker"><span>%s</span>'
                '<div class="chips" id="%s"></div>'
                '<label class="check under"><input type="checkbox" '
                'id="cp-reverse"> reverse</label></div>' % (label, cid))
    if kind == SYMBOLS:
        lower_id, lower_label = spec
        return ('<div class="picker symbols">'
                '<div><span>%s</span><div class="chips" id="%s"></div></div>'
                '<div hidden><span>%s</span><div class="chips" id="%s"></div>'
                '</div></div>' % (label, cid, lower_label, lower_id))
    if kind == CHECKS:
        # several switches in one grid cell
        return ('<div class="inline checks-cell">%s</div>' % "".join(
            '<label class="check"><input type="checkbox" id="%s"%s> %s</label>'
            % (i, " checked" if on else "", text) for i, text, on in spec))
    if kind == NUMBERS_ROW:
        # the switch, the color and the size of the printed numbers, in one row
        return ('<div class="picker"><span>%s</span><div class="inline">'
                '<label class="check"><input type="checkbox" id="cp-coef"> '
                'show</label>'
                '<span class="sub">COLOR</span>'
                '<div class="chips" id="%s"></div>'
                '<label class="size"><span class="sub">SIZE</span>'
                '<input id="cp-numcex" type="number" min="0.3" max="1.5" '
                'step="0.1" value="0.7"></label>'
                '</div></div>' % (label, cid))
    if kind == SELECT:
        opts = "".join('<option value="%s">%s</option>' % (v, t)
                       for v, t in spec)
        return ('<label%s><span>%s</span><select id="%s">%s</select></label>'
                % (row_id, label, cid, opts))
    if kind == TEXT:
        return ('<label%s><span>%s</span><input id="%s" type="text" '
                'placeholder="%s" maxlength="60"></label>'
                % (row_id, label, cid, spec))
    if kind == NUMBER:
        lo, hi, step, value = spec
        return ('<label%s><span>%s</span><input id="%s" type="number" '
                'min="%s" max="%s" step="%s" value="%s"></label>'
                % (row_id, label, cid, lo, hi, step, value))
    checked = " checked" if spec else ""
    return ('<label class="check"><input type="checkbox" id="%s"%s> %s</label>'
            % (cid, checked, label))


def builder_markup() -> str:
    """The controls, the preview and the code block of the style builder."""
    panels = []
    for group in GROUPS:
        body = "".join(_control(*c) for c in group["controls"])
        panels.append(
            '<details class="group"%s><summary>%s%s</summary>'
            '<div class="grid">%s</div></details>'
            % (" open" if group["open"] else "", group["title"],
               info_icon(group["note"]), body))

    return (
        '<div class="builder">'
        '<div class="controls">%s</div>'
        '<div class="output">'
        '<div><svg id="cp-preview" role="img" '
        'aria-label="preview of the correlation plot"></svg></div>'
        '<div><pre><code id="cp-code"></code></pre>'
        '<div class="bar">'
        '<button type="button" id="cp-copy">Copy the code</button>'
        '<button type="button" class="plain" id="cp-copysvg">Copy the SVG</button>'
        '<button type="button" class="plain" id="cp-download">Download the SVG</button>'
        '<button type="button" class="plain" id="cp-reset">Reset</button>'
        '<label><input type="radio" name="cp-lang" value="python" checked>'
        ' Python</label>'
        '<label><input type="radio" name="cp-lang" value="r"> R</label>'
        '<span class="status" id="cp-status" role="status" aria-live="polite">'
        '</span>'
        "</div></div></div></div>" % "".join(panels))


# Names that the prose sets in code style, so that a package, a function or
# a parameter reads as code wherever it appears.
CODE_WORDS = ("corrplotpy", "corrplot", "matplotlib", "seaborn", "numpy",
              "scipy", "pandas", "SciPy", "NumPy", "LAPACK", "hclust",
              "mtcars", "DataFrame", "savefig", "cor_mtest", "corrMatOrder",
              "corrplot_mixed", "corrRect", "colorlegend", "COL1", "COL2")

_CODE_RE = re.compile(
    r"(?<![\w<>/])("
    r"(?:%s)(?:\(\))?"            # a listed name, with or without ()
    r"|[A-Za-z]+_[A-Za-z0-9_]+(?:=(?:'[^']*'|[\w.]+)?)?"  # snake_case, x=
    r"|[A-Za-z]\w*\(\)"           # any call with empty parentheses
    r")(?![\w<>])" % "|".join(sorted(CODE_WORDS, key=len, reverse=True)))


def code_words(text: str) -> str:
    """Wrap package, function and parameter names in <code>.

    Text inside double quotes is a title or a quotation and stays as it is.
    """
    # prose is plain text; an inequality such as 10 <= n <= 1290 must not
    # read as markup
    pieces = esc(text).split('"')
    for i in range(0, len(pieces), 2):
        pieces[i] = _CODE_RE.sub(lambda m: "<code>%s</code>" % m.group(0),
                                 pieces[i])
    return '"'.join(pieces)


def para(text: str) -> str:
    return "<p>%s</p>" % code_words(text)


def section(title: str, body: list, open_: bool = False) -> str:
    """A section of the guide that opens and closes."""
    return ('<details class="feature guide"%s><summary>%s</summary>%s'
            "</details>" % (" open" if open_ else "", esc(title),
                            "\n".join(body)))


def guide_tab(embed: bool = False) -> str:
    # The builder comes first so that the page opens on the plot and the
    # code; the statement of need and the anatomy follow.
    parts = [para(p) for p in prose.GUIDE["lead"]]

    parts.append("<h2>Style builder</h2>")
    parts += [para(p) for p in prose.GUIDE["builder"]]
    parts.append(builder_markup())
    parts += [para(p) for p in prose.GUIDE["builder_after"]]

    parts.append("<h2>Install</h2>")
    parts += [para(p) for p in prose.GUIDE["install"]]
    parts.append("<pre><code>pip install corrplotpy</code></pre>")

    parts.append("<h2>The first plot</h2>")
    parts += [para(p) for p in prose.GUIDE["first"]]
    parts.append("<pre><code>%s</code></pre>" % esc(
        "import pandas as pd\n"
        "from corrplotpy import corrplot\n"
        "\n"
        "df = pd.read_csv('my_data.csv')\n"
        "res = corrplot(df.corr())\n"
        "res.save('corrplot.png', dpi=200)"))

    parts.append("<h2>Why corrplotpy</h2>")
    parts += [para(p) for p in prose.INTRO]

    parts.append('<h2 id="anatomy">Anatomy of a corrplot in corrplotpy</h2>')
    src = (data_uri(os.path.join(ROOT, "docs", "anatomy.png"), width=1400)
           if embed else "anatomy.png")
    parts.append('<figure><img alt="A corrplot with each part named" '
                 'src="%s"></figure>' % src)
    parts += [para(p) for p in prose.ANATOMY]

    # The reference sections open and close, as the example panels do.
    body = [para(p) for p in prose.GUIDE["added"]]
    rows = "".join("<tr><td><code>%s</code></td><td><code>%s</code></td>"
                   "<td>%s</td></tr>" % (esc(n), esc(d), esc(t))
                   for n, d, t in prose.EXPORT_TABLE)
    body.append("<table><tr><th>save() parameter</th><th>Default</th>"
                "<th>Function</th></tr>%s</table>" % rows)
    body.append("<pre><code>%s</code></pre>" % esc(prose.EXPORT_RECIPE))
    rows = "".join("<tr><td><code>%s</code></td><td>%s</td></tr>"
                   % (esc(n), esc(t)) for n, t in prose.FONT_TABLE)
    body.append("<table><tr><th>Requested font</th>"
                "<th>Metric-compatible substitute</th></tr>%s</table>" % rows)
    parts.append(section("New functions in the Python version", body))

    body = [para(p) for p in prose.GUIDE["params"]]
    rows = "".join("<tr><td><code>%s</code></td><td><code>%s</code></td>"
                   "<td>%s</td></tr>" % (esc(n), esc(d), esc(t))
                   for n, d, t in prose.PARAM_TABLE)
    body.append("<table><tr><th>Parameter</th><th>Default</th>"
                "<th>Function</th></tr>%s</table>" % rows)
    parts.append(section("Most important parameters", body))

    body = [para(p) for p in prose.GUIDE["recipes"]]
    body.append("<pre><code>%s</code></pre>" % esc(prose.RECIPE_SETUP))
    images = recipe_images()
    # each example is one row: the code on the left, the plot that the code
    # drew on the right
    for recipe in prose.RECIPES:
        body.append("<h3>%s</h3>" % esc(recipe["title"]))
        path = images[recipe["id"]]
        src = (data_uri(path, width=640) if embed
               else "recipes/%s.png" % recipe["id"])
        body.append(
            '<div class="recipe-row"><pre><code>%s</code></pre>'
            '<figure class="recipe"><img alt="%s" src="%s"></figure></div>'
            % (esc(recipe["code"]),
               esc("The plot that the code on the left draws: "
                   + recipe["title"].lower()), src))
    parts.append(section("Complete examples", body))

    body = [para(p) for p in prose.GUIDE["returns"]]
    rows = "".join("<tr><td><code>%s</code></td><td>%s</td></tr>"
                   % (esc(n), esc(t)) for n, t in prose.RETURNS_TABLE)
    body.append("<table><tr><th>Part</th><th>Content</th></tr>%s</table>"
                % rows)
    parts.append(section("Return value", body))
    return "\n".join(parts)


def reproduction_tab(embed: bool) -> str:
    parts = []
    parts.append("<h2>Verification</h2>")
    e = evidence()
    parts.append(para(prose.VERIFICATION_TEXT % e))
    rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
                   % (esc(a), esc(b), esc(c))
                   for a, b, c in prose.verification_table(e))
    parts.append("<table><tr><th>Check</th><th>What it compared</th>"
                 "<th>Result</th></tr>%s</table>" % rows)

    parts.append("<h2>Setup</h2>")
    parts.append(para(prose.SETUP_TEXT))
    parts.append(code_pair(SETUP_R, SETUP_PY))

    parts.append("<h2>Direct comparisons</h2>")
    parts.append(para(prose.EXAMPLES_TEXT))

    # Each feature is a panel that opens and closes. All start closed,
    # because 40 examples one after the other are difficult to read.
    for section in SECTIONS:
        body = []
        for text in prose.SECTION_PROSE[section["id"]]:
            body.append(para(text))
        if section.get("helpers_r"):
            body.append(code_pair(section["helpers_r"], section["helpers_py"]))
        for chunk in section["chunks"]:
            body.append(code_pair(chunk["r"], chunk["py"]))
            if chunk["id"] in prose.NOTES:
                body.append('<p class="note">%s</p>' % esc(prose.NOTES[chunk["id"]]))
            src = (data_uri(os.path.join(VIG, "%s.png" % chunk["id"])) if embed
                   else "vig/%s.png" % chunk["id"])
            first = [ln for ln in chunk["py"].splitlines()
                     if ln.strip() and not ln.strip().startswith("#")][0]
            body.append('<figure><img alt="%s" src="%s"></figure>'
                        % (esc("corrplotpy (left) and R corrplot (right) for "
                               + first.strip()), src))
        n = len(section["chunks"])
        parts.append(
            '<details class="feature" id="%s"><summary>%s'
            '<span class="count">%d example%s</span></summary>%s</details>'
            % (section["id"], esc(section["title"]), n, "" if n == 1 else "s",
               "\n".join(body)))

    parts.append('<h2 id="differences">Differences from R</h2>')
    parts.append("<ul>%s</ul>" % "".join("<li>%s</li>" % d
                                         for d in prose.DIFFERENCES))

    parts.append('<h2 id="references">References</h2>')
    items = "".join("<li>%s</li>" % esc(r["apa"])
                    for r in sorted(REFERENCES, key=lambda r: r["apa"]))
    parts.append('<ul class="reference-list">%s</ul>' % items)

    parts.append("<hr>")
    parts.append(para(prose.FOOTER))
    return "\n".join(parts)


def banner_css() -> str:
    """The contour banner behind the page title.

    ``compare/make_banner.py`` draws the image from a seeded random
    surface. The image is faded toward the deep forest of the header, so
    the title above it stays legible.
    """
    with open(BANNER_PATH, "rb") as fh:
        data = base64.b64encode(fh.read()).decode("ascii")
    return (
        "\n.page-header {"
        "padding: 2.2rem 2rem 1.6rem;"
        "background-image:"
        "linear-gradient(180deg, rgba(12,32,25,0.58), rgba(12,32,25,0.74)),"
        "url(data:image/jpeg;base64,%s);}" % data)


def document(embed: bool, shell: bool | None = None) -> str:
    """The comparison document.

    ``embed`` puts all images inside the file as a data URI. ``shell``
    wraps the content in the doctype, head, and body; the default is the
    opposite of ``embed``, because the embedded copy is made for a host
    page that adds the shell, and ``shell=True`` with ``embed=True`` is a
    self-contained page for a web site.
    """
    if shell is None:
        shell = not embed
    with open(CSS_PATH, encoding="utf-8") as fh:
        cayman = fh.read()
    with open(JS_PATH, encoding="utf-8") as fh:
        builder_js = fh.read()
    with open(BUILDER_DATA, encoding="utf-8") as fh:
        builder_data = fh.read()

    # the date of the recorded comparison, so the page is reproducible
    date = evidence()["recorded"]
    shell_open = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        if shell else "")
    return shell_open + "\n".join([
        "<title>%s</title>" % esc(prose.TITLE),
        "<style>%s%s%s</style>" % (cayman, EXTRA_CSS, banner_css()),
        "</head>\n<body>" if shell else "",
        '<section class="page-header">',
        '<h1 class="title toc-ignore project-name">%s</h1>' % esc(prose.TITLE),
        '<h3 class="subtitle project-tagline">%s</h3>'
        % esc(prose.SUBTITLE.replace("__VERSION__", __version__)),
        '<h4 class="author project-author">%s, %s</h4>'
        % (esc(prose.AUTHOR), date),
        "</section>",
        '<div class="tabs" role="tablist">',
        '<button type="button" role="tab" id="tab-guide" aria-controls="pane-guide" '
        'aria-selected="true">How to use corrplotpy</button>',
        '<button type="button" role="tab" id="tab-repro" aria-controls="pane-repro" '
        'aria-selected="false">Comparing corrplotpy and corrplot</button>',
        "</div>",
        '<div class="tabs-rule"><div></div></div>',
        '<section class="main-content" id="pane-guide" role="tabpanel" '
        'aria-labelledby="tab-guide">',
        guide_tab(embed),
        "</section>",
        '<section class="main-content" id="pane-repro" role="tabpanel" '
        'aria-labelledby="tab-repro" hidden>',
        reproduction_tab(embed),
        "</section>",
        "<script>window.CORRPLOT_DEMO = %s;</script>" % builder_data,
        "<script>%s</script>" % builder_js,
        "<script>%s</script>" % TAB_JS,
    ]) + ("\n</body>\n</html>\n" if shell else "")


TAB_JS = """
(function () {
  var order = ['tab-guide', 'tab-repro'];
  var tabs = { 'tab-guide': 'pane-guide', 'tab-repro': 'pane-repro' };
  function show(id, focus) {
    order.forEach(function (t) {
      var on = t === id;
      var tab = document.getElementById(t);
      tab.setAttribute('aria-selected', on);
      tab.tabIndex = on ? 0 : -1;
      document.getElementById(tabs[t]).hidden = !on;
    });
    if (focus) { document.getElementById(id).focus(); }
    window.scrollTo(0, 0);
  }
  order.forEach(function (t, i) {
    var tab = document.getElementById(t);
    tab.addEventListener('click', function () { show(t); });
    /* arrow keys, Home and End move between the tabs, as the ARIA tab
       pattern asks */
    tab.addEventListener('keydown', function (e) {
      var next = null;
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        next = order[(i + 1) % order.length];
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        next = order[(i - 1 + order.length) % order.length];
      } else if (e.key === 'Home') { next = order[0]; }
      else if (e.key === 'End') { next = order[order.length - 1]; }
      if (next) { e.preventDefault(); show(next, true); }
    });
  });
  show(order[0]);
}());
"""


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--embed", metavar="PATH", default=None,
                    help="also write a copy with the images inside the file, "
                         "without the document shell, for a host page")
    ap.add_argument("--standalone", metavar="PATH", default=None,
                    help="also write a self-contained page with the images "
                         "inside the file and the document shell, for a "
                         "web site")
    cli = ap.parse_args()

    # built before the file is opened: the build runs the test suite, and one
    # test reads README.md
    readme_text = readme()
    readme_path = os.path.join(ROOT, "README.md")
    with open(readme_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(readme_text)
    print("written:", readme_path)

    doc_path = os.path.join(ROOT, "docs", "comparison.html")
    with open(doc_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(document(embed=False))
    print("written:", doc_path)

    if cli.embed:
        with open(cli.embed, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(document(embed=True))
        print("written:", cli.embed)
    if cli.standalone:
        with open(cli.standalone, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(document(embed=True, shell=True))
        print("written:", cli.standalone)


if __name__ == "__main__":
    main()
