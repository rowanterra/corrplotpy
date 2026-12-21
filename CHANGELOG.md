# Changelog

## 1.0.5 (2026-12-21)

### Fixed

- `corrplot()` draws on the matplotlib backends that write files only (`pdf`,
  `svg`, `ps`, `pgf`, `template`, and `cairo`) and on a `Figure` made without
  pyplot. Each stopped with "object has no attribute 'get_renderer'". Text is
  measured on a temporary Agg canvas, so the layout is the layout of the Agg
  backend.
- `corrplot()` draws on an axes in a matplotlib subfigure, and `res.fig` is
  then the whole figure, so `save()` works.
- `save('alpha_0.05', format='png')` writes `alpha_0.05.png`. The text after
  the last dot was removed, and the file was `alpha_0.png`, so plots saved for
  several values could replace one another.
- Small text on macOS draws in Arial when matplotlib cannot draw it in
  Helvetica. matplotlib 3.11 stops with "failed to load glyph"
  (matplotlib issue 32650), so `save()` at a low resolution failed.
- `save('corr.PNG')` writes and returns `corr.PNG`. The extension was changed
  to lower case, which is another file name on Linux.
- The README stated that 252 of 253 tests passed. The missing test read the
  README while `compare/make_docs.py` was writing the file. The document is
  now built before the file is opened, and a failed test stops the build.
- The README describes the alphabetical order as the code computes it: case
  is ignored, and breaks ties only.
- The comparison scripts write UTF-8 files with LF line endings and pass R
  paths with forward slashes, for use on Windows.

### Added

- CI runs the tests on ARM64 Linux, ARM64 Windows, and Intel macOS, installs
  the built wheel on Linux, macOS, and Windows, and draws a plot in a desktop
  window on those three systems. The publish workflow runs the tests on Linux,
  macOS, and Windows before an upload. The README lists the tested systems.
- `tests/test_platforms.py`, with tests for backends, subfigures, and file
  names.
- `.zenodo.json`, contribution and security notes, a code of conduct, issue
  forms, and weekly dependency updates.
- `save()` accepts a `pathlib.Path` in its type annotation.

## 1.0.4 (2026-09-03)

### Changed

- Releases are archived on Zenodo. The concept DOI 10.5281/zenodo.22287087
  resolves to the newest release and is in `CITATION.cff`, the README badge,
  and the citation. No code changed. Version 1.0.3 was a tag created without
  a version bump, so no 1.0.3 package exists on PyPI and the number is
  skipped.
- `compare/bump_version.py X.Y.Z` writes the new version into the files that
  states one, and a test fails when `CITATION.cff`, the changelog, the
  README, or the paper names a different version than the package.

## 1.0.2 (2026-09-03)

### Changed

- The README's images and links are absolute URLs, so the project page on
  PyPI shows the figures and the links resolve; the comparison document is
  linked at its GitHub Pages address. The install section names
  `pip install corrplotpy` first.

## 1.0.1 (2026-09-03)

### Fixed

- `addrect=k` outlines exactly `k` clusters when merge heights tie:
  `cutree_order` cuts the tree after `n - k` merges, as R's `cutree(tree,
  k)` does, instead of asking SciPy for at most `k` clusters. A one-variable
  matrix with `order='hclust'` no longer fails. Tie cases are recorded from
  R 4.3.3 in the tests.
- `p_mat` must contain finite p-values between 0 and 1 in the cells that are shown,
  and `lowCI_mat` must not exceed `uppCI_mat`; the check runs before any
  drawing and names the argument.
- `color_ramp_palette` requires a whole number of colors and at least one
  anchor; `resolve_font` rejects an empty sequence; `corrRect` requires one
  selector and a well-formed `namesMat`; `colorlegend` checks the palette,
  the limits, `ratio_colbar`, and the label count.

- `cor_test` validates its arguments and follows R's `cor.test` at the
  edges: Kendall returns R's z statistic with the continuity correction and
  the tie warning, Spearman returns t = inf at a perfect rank order, a
  Pearson correlation of -1 returns -inf, and the exact Kendall distribution
  works for any sample size.
- `corrplot` validates all arguments before drawing and names the argument in the
  message: matrix shape and finiteness, `col_lim`, `tl_pos`, `cl_pos`,
  `sig_level`, `p_mat` and the CI matrices, `figsize`, `mar`, `pointsize`,
  the numeric and boolean options, and `number_font`.
- A matrix whose extreme values are on the diagonal draws with `diag=False`;
  scalar and tuple colors are one color; a constant matrix requires
  `col_lim`; empty legend labels and a NaN matrix no longer fail.
- AOE and FPC reject an asymmetric matrix; `hclust` reads the lower
  triangle as R does and reports missing values in plain words;
  `corrMatOrder` accepts lists and 1 by 1 matrices; `corrRect(index=)`
  checks its cut points; `corrRect_hclust` checks `k`.
- `save(utc_name=True)` reserves the file name by exclusive creation, adds a
  counter on a collision, removes the reserved name when the write fails,
  and restores the figure size after a `size=` write.
- A plotmath expression that matplotlib cannot parse falls back to text; a
  bare `$` in a name is escaped; `x^-1` translates correctly.
- `title=` draws in the top margin where R's `title()` puts it and warns
  when the default margin leaves no room.
- The style builder's automatic legend position matches the generated code,
  and the generated R code writes the UTC file name.

### Added

- `CorrplotResult.close()`, a title field in the style builder, and
  `cl_pos='auto'` in the builder.
- The builder's type `mixed` draws one symbol in the upper triangle and
  another in the lower triangle and writes `corrplot_mixed()` or
  `corrplot.mixed()`. The correlation method, the type, and the order share
  one row, and the two symbol pickers share the next. `corrplot_mixed`
  takes `addrect` and outlines each cluster once with the rectangle over
  both triangles; R draws no cluster rectangles in a mixed plot.
- `insig='label_sig'` moves the marks above a printed number, and
  `pch_col='auto'` prints each mark in black or white by contrast; the
  builder's star levels are 0.001, 0.01, and the chosen level, in the
  preview and in the code.
- `addrect` with `type='upper'` or `type='lower'` draws the outline of the
  shown cells of each cluster, a stepped triangle, where R draws nothing;
  `cluster_outline()` returns the vertices, and `corrRect_hclust` takes
  `type` and `diag`. The style builder draws the same outlines.
- `col` accepts a matplotlib colormap by name or as an object, sampled at
  200 colors; the builder offers all sixteen corrplot palettes and viridis,
  cividis, plasma, and magma in two rows of ten, and notes that the
  ColorBrewer palettes in `COL1` and `COL2` all have ColorBrewer's colorblind-safe
  flag. A reverse switch turns the palette around and writes `[::-1]`,
  the `_r` colormap name, `rev()`, or `direction = -1`. The symbol picker
  starts with the color symbol.
- `compare/compare_tests.py`, which compares `cor_test()` with R's
  `cor.test()` over 594 cases and records the R environment; the
  comparison scripts now record the R version, platform, locale, and
  BLAS/LAPACK libraries, and the README, comparison document, and paper read
  their numbers from those files.
- Tests for the builder code, all sixteen palettes at n = 7 and n = 200,
  validation boundaries, save behavior, and the strict JSON of the evidence
  files: 252 tests.
- Complete examples in the guide show the code on the left and the plot
  the code drew on the right, and long calls in the side-by-side code panes
  wrap instead of running off the edge. The anatomy figure numbers the
  parts from the cell outward.

### Changed

- Python 3.10 to 3.14 are supported and tested; 3.9 reached the end of its
  life in October 2025 and is no longer in the range. The dependency floors
  are unchanged.
- The contour image in the page header is drawn by `compare/make_banner.py`
  from a seeded random surface. `THIRD_PARTY_NOTICES.md` records the
  Apache License 2.0 of the prettydoc stylesheet that the comparison
  document uses and the CC0 1.0 Cayman theme the stylesheet derives from.
- mypy checks the bodies of unannotated functions (`check_untyped_defs`)
  and passes with the current pandas, matplotlib, and Pillow type hints; ruff
  and mypy cover the examples as well; the publish workflow runs the same
  lint, type, and generated-file checks as the push workflow, and the
  citation workbook is in that check, compared cell by cell with a rebuild
  (`make_citation_audit.py --check`), because the bytes of an xlsx file
  depend on the openpyxl and zlib versions that wrote it. The builder test
  passes node the path of the data file instead of the file's content, which
  is longer than a Windows command line allows. The actions are pinned to
  their current releases, which run on Node 24.

- Documentation claims are bounded to the recorded environment and the
  tested examples; the argument count is 90 named and 5 dots; the two
  Python implementations of corrplot are cited; the AI disclosure names the
  configured models. `docs/checks.md` lists the commands CI runs, and a
  test keeps that list equal to the workflow files.
- Packaging uses the SPDX license field and setuptools 77; the classifier is
  Production/Stable, as the 1.0.0 notes say the API is; ruff and mypy are pinned with an explicit rule set; CI covers Python
  3.10 to 3.14 on three systems, builds the package, compares the generated
  files with their sources, pins each action to a commit, and gates
  publishing on the tests and on version agreement.

## 1.0.0

The version number of corrplotpy is now its own. Version 0.95.x said
"corrplot 0.95", and the package now contains functions that corrplot 0.95
does not have, so the number no longer fits. The target version of the R
package is in `corrplotpy.__corrplot_version__`, which stays at 0.95.
Semantic Versioning assigns 1.0.0 to a public API that is stable, and the API
of corrplotpy is the API of corrplot.

- New `save()` method on the result. It accepts the format, the resolution,
  the dimensions in inches, a transparent background, and a UTC time in the
  file name. PNG, SVG and PDF all work.
- The style builder selects the coefficient. Pearson, Spearman and Kendall
  each produce a different matrix, so the builder contains all three and writes
  `df.corr(method=...)` and `cor_mtest(df, method=...)` into the code.
- New `addCoef_col='auto'`. The option prints each number in black or white,
  whichever has the higher WCAG 2.1 contrast ratio with the color under it, so
  a number on a dark cell stays readable. R takes one color for all numbers.
- New `tl_srt_row` parameter. R turns the column names with `tl.srt` and
  keeps the row names horizontal. `tl_srt_row` turns the row names by an
  angle of their own. The default of 0 degrees reproduces the R result.
- New `font_family` parameter, with a substitution for a font that the
  computer does not have: Arial becomes Liberation Sans, Calibri becomes
  Carlito, and Times New Roman becomes Liberation Serif.
- The style builder in the guide now selects the method, palette, and number
  color from a row of small drawings instead of a list of words. It also sets
  label place, both label angles, font, file format, resolution, and
  dimensions.
- The style builder puts one group of names on the diagonal for an upper plot
  or a lower plot, as R does with `tl.pos` of `"td"` and `"ld"`.
- The controls of the style builder are now in five groups that open and
  close, each on its own background.
- The document takes a new title, a contour map in the page
  header, and a color palette of forest green and dusty plum on a warm
  off-white. The text is set in Helvetica, the font that R measures text with.
- The long notes in the style builder are now an (i) that shows the text when
  the pointer rests on it.
- Python comes first in all pairs: code panes, figure pairs, README tables,
  and the setup block. The version number is in the page
  subtitle, the README title and the labels of the figure pairs.
- The anatomy figure numbers eleven parts of one plot and names the parameter
  of each part in a key.
- The guide is now the first tab. It opens with a statement of need and a
  figure that names each part of a corrplot with the parameter that changes
  it. The comparison is the second tab.
- The 40 examples are in seven panels, one for each group of features. All
  seven start closed.
- The verification is a table with one row for each check.
- The Zoo data of two examples now has a citation (Forsyth, 1990).

## 0.95.3

- The comparison document has two tabs. The first tab is the reproduction of
  the vignette. The second tab is a guide to corrplotpy with a style builder:
  the controls set the parameters, the preview shows the plot, and the page
  writes the Python code or the R code.
- The document and the README give references in APA 7 form. The workbook
  docs/citation_audit.xlsx has one row for each reference with the source
  that was read and a quote from it.

## 0.95.2

- The marks for the cells that fail the significance test now have the
  dimensions of R. R draws each mark 24 px wide at cex 3 on a 12 point device
  at 100 dpi, and corrplotpy made them 38 px. The size is constant in both
  packages: it does not change with the value of the cell.
- New comparison document in the page format of the corrplot vignette, with
  the text in Simplified Technical English.

## 0.95.1

Closes the gaps the first release documented.

- Kendall and Spearman p-values are now R's exact ones: the inversion-count
  recursion below n = 50 for Kendall, enumeration up to n = 9 and the AS 89
  Edgeworth series above it for Spearman, with R's tie-corrected asymptotics
  when the data have ties. Compared with R over a grid of sample sizes,
  methods and alternatives; the current grid and result are in
  `docs/tests_parity.json` (see 1.0.1).
- Text is measured and drawn in a Helvetica-metric font, which is what R's
  device uses, so label margins match instead of running about 11 percent
  wide. `font_family` overrides the stack.
- The coordinate range is expanded to fill the plot region the way
  `plot.window(asp = 1)` does, rather than shrinking the axes box, so the
  plot sits where R puts it.
- R plotmath expressions in labels are translated into matplotlib mathtext,
  covering greek names, sub- and superscripts, `sqrt`, `frac`, the font
  wrappers and the common operators.
- Numeric labels are formatted as R formats them, so a legend reads -1, 0, 1
  rather than -1.0, 0.0, 1.0.
- New comparison document following the corrplot vignette section by section,
  with 35 figure pairs and a numeric check on each.

## 0.95.0

First release. Ports R corrplot 0.95 in full:

- `corrplot` with all seven methods, three types, five orderings, p-value
  handling, confidence-interval display, missing-value labels, and the color
  legend
- `corrplot_mixed`, `cor_mtest`, `corrMatOrder`, `corrRect`,
  `corrRect_hclust`, `colorlegend`, `COL1`, `COL2`
- version numbering follows the R release this port follows; the trailing
  number is the port's own patch level
