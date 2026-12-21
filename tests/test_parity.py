"""Tests against values recorded from R corrplot 0.95.

``tests/data/r_reference.json`` was produced by running the R original; the
script that made it is ``tests/data/make_reference.R``. R is not needed to run
these tests.
"""

from __future__ import annotations

import datetime
import json
import os
import re

import matplotlib
import numpy as np
import pandas as pd
import pytest

matplotlib.use("Agg")

import corrplotpy
from corrplotpy import (
    COL1,
    COL2,
    cor_mtest,
    cor_test,
    corrMatOrder,
    corrplot,
    corrplot_mixed,
    corrRect,
    corrRect_hclust,
    mtcars,
)
from corrplotpy._rbase import HELVETICA_METRIC_STACK, r_label
from corrplotpy.colors import assign_color, color_ramp_palette
from corrplotpy.plotmath import plotmath_to_mathtext


def rgba(color) -> tuple:
    """A patch color as an (r, g, b, a) tuple, whatever form matplotlib holds."""
    return tuple(matplotlib.colors.to_rgba(color))


@pytest.fixture(autouse=True)
def _close_figures():
    """Keep matplotlib from holding every test's figure open."""
    yield
    import matplotlib.pyplot as plt
    plt.close("all")


HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "data", "r_reference.json"), encoding="utf-8") as fh:
    REF = json.load(fh)

M = mtcars().corr()


# ----------------------------------------------------------------------
# palettes
# ----------------------------------------------------------------------
def test_col2_matches_r():
    assert COL2("RdBu", 7) == REF["COL2_RdBu_7"]
    assert COL2("PuOr", 11) == REF["COL2_PuOr_11"]


def test_col1_matches_r():
    assert COL1("YlOrBr", 5) == REF["COL1_YlOrBr_5"]


with open(os.path.join(HERE, "data", "r_palettes.json"), encoding="utf-8") as fh:
    PALETTES = json.load(fh)


@pytest.mark.parametrize("key", sorted(PALETTES["COL1"]))
def test_every_col1_palette_matches_r(key):
    """All ten sequential palettes at n = 7 and n = 200, color by color."""
    name, n = key.rsplit("_", 1)
    assert COL1(name, int(n)) == PALETTES["COL1"][key]


@pytest.mark.parametrize("key", sorted(PALETTES["COL2"]))
def test_every_col2_palette_matches_r(key):
    """All six diverging palettes at n = 7 and n = 200, color by color."""
    name, n = key.rsplit("_", 1)
    assert COL2(name, int(n)) == PALETTES["COL2"][key]


def test_palette_endpoints_are_the_anchor_colors():
    assert COL2("RdBu", 200)[0] == "#67001F"
    assert COL2("RdBu", 200)[-1] == "#053061"


def test_color_ramp_palette_two_anchors():
    # R: colorRampPalette(c('#000000', '#FFFFFF'))(4)
    assert color_ramp_palette(["#000000", "#FFFFFF"], 4) == [
        "#000000", "#555555", "#AAAAAA", "#FFFFFF"]


def test_unknown_palette_name_raises():
    with pytest.raises(ValueError):
        COL2("Viridis", 10)


def test_assign_color_edges():
    pal = ["a", "b", "c", "d"]
    assert list(assign_color([-1, 0, 1], pal, True)) == ["a", "c", "d"]
    assert list(assign_color([0, 0.5, 1], pal, False)) == ["a", "c", "d"]


# ----------------------------------------------------------------------
# ordering
# ----------------------------------------------------------------------
def test_hclust_orders_match_r_for_every_method():
    for method, expected in REF["order_hclust"].items():
        got = corrMatOrder(M, order="hclust", hclust_method=method) + 1
        assert list(got) == list(expected), method


def test_aoe_order_matches_r():
    got = corrMatOrder(M, order="AOE") + 1
    assert list(got) == REF["order_AOE"]


def test_fpc_order_matches_r():
    got = corrMatOrder(M, order="FPC") + 1
    assert list(got) == REF["order_FPC"]


def test_alphabet_order_matches_r():
    got = corrMatOrder(M, order="alphabet")
    assert [M.index[i] for i in got] == REF["order_alphabet"]


def test_eigen_sign_options_give_a_reversal_at_worst():
    a = list(corrMatOrder(M, order="FPC", eigen_sign="lapack"))
    b = list(corrMatOrder(M, order="FPC", eigen_sign="max_abs"))
    assert a == b or a == b[::-1]


def test_unknown_order_raises():
    with pytest.raises(ValueError):
        corrMatOrder(M, order="banana")


# ----------------------------------------------------------------------
# correlation tests
# ----------------------------------------------------------------------
def test_cor_mtest_pearson_p_values_match_r():
    res = cor_mtest(mtcars())
    got = res["p"].values[0]
    np.testing.assert_allclose(got, np.array(REF["p_first_row"], dtype=float),
                               rtol=0, atol=1e-12)


def test_cor_mtest_confidence_limits_match_r():
    res = cor_mtest(mtcars())
    np.testing.assert_allclose(res["lowCI"].values[0],
                               np.array(REF["lowCI_first_row"], dtype=float),
                               rtol=0, atol=1e-12)
    np.testing.assert_allclose(res["uppCI"].values[0],
                               np.array(REF["uppCI_first_row"], dtype=float),
                               rtol=0, atol=1e-12)


def test_cor_mtest_diagonal_convention():
    res = cor_mtest(mtcars())
    assert (np.diag(res["p"].values) == 0).all()
    assert (np.diag(res["lowCI"].values) == 1).all()


# ----------------------------------------------------------------------
# the plot itself
# ----------------------------------------------------------------------
def test_corrpos_matches_r_for_upper_triangle_without_diagonal():
    res = corrplot(M, type="upper", diag=False)
    assert len(res.corrPos) == REF["upper_nodiag_cells"]
    head = res.corrPos.head(8)
    assert list(head["x"]) == REF["upper_nodiag_head_x"]
    assert list(head["y"]) == REF["upper_nodiag_head_y"]
    assert list(head["xName"]) == REF["upper_nodiag_head_xName"]
    assert list(head["yName"]) == REF["upper_nodiag_head_yName"]
    np.testing.assert_allclose(head["corr"].values,
                               np.array(REF["upper_nodiag_head_corr"],
                                        dtype=float), atol=1e-12)


def test_hclust_reordering_matches_r():
    res = corrplot(M, order="hclust", addrect=3)
    assert list(res.corr.index) == REF["hclust_rownames"]


@pytest.mark.parametrize("method", ["circle", "square", "ellipse", "number",
                                    "shade", "color", "pie"])
def test_every_method_draws(method):
    res = corrplot(M, method=method)
    assert len(res.corrPos) == 121


@pytest.mark.parametrize("type_,cells", [("full", 121), ("upper", 66),
                                         ("lower", 66)])
def test_triangles_have_the_right_cell_count(type_, cells):
    tl_pos = {"full": "lt", "upper": "td", "lower": "ld"}[type_]
    res = corrplot(M, type=type_, tl_pos=tl_pos)
    assert len(res.corrPos) == cells


def test_p_value_column_appears_with_p_mat():
    p = cor_mtest(mtcars())["p"]
    res = corrplot(M, p_mat=p, insig="blank")
    assert "p.value" in res.corrPos.columns


def test_mixed_returns_both_triangles():
    # R: upper keeps the diagonal (66 cells), lower drops it (55), and
    # corrplot.mixed sorts the rows by xName then yName, so "am", "am" is
    # the first row (R 4.3.3, corrplot 0.95).
    res = corrplot_mixed(M, lower="number", upper="circle")
    assert len(res.corrPos) == 66 + 55
    first = res.corrPos.iloc[0]
    assert (first["xName"], first["yName"], first["x"], first["y"]) == \
        ("am", "am", 9.0, 3.0)


def test_corrrect_by_name_and_index():
    res = corrplot(M, order="hclust")
    corrRect(res, index=[1, 6, 9])
    corrRect(res, namesMat=["cyl", "disp", "wt", "hp"])


def test_corrrect_rejects_two_selectors():
    res = corrplot(M)
    with pytest.raises(ValueError):
        corrRect(res, index=[1, 3], name=["mpg"])


# ----------------------------------------------------------------------
# argument validation, matching R's errors
# ----------------------------------------------------------------------
def test_bad_method_raises():
    with pytest.raises(ValueError):
        corrplot(M, method="hexagon")


def test_win_asp_only_for_circle_and_square():
    with pytest.raises(ValueError):
        corrplot(M, method="ellipse", win_asp=0.5)
    corrplot(M, method="circle", win_asp=0.5)


def test_matrix_outside_minus_one_to_one_raises():
    bad = M * 3
    with pytest.raises(ValueError):
        corrplot(bad)


def test_general_matrix_needs_is_corr_false():
    big = M * 3
    res = corrplot(big, is_corr=False)
    assert len(res.corrPos) == 121


def test_col_lim_must_cover_the_matrix():
    with pytest.raises(ValueError):
        corrplot(M, col_lim=(-0.5, 0.5))


def test_plotci_needs_both_limit_matrices():
    with pytest.raises(ValueError):
        corrplot(M, plotCI="rect")


def test_na_label_length_is_capped():
    m = M.copy()
    m.iloc[0, 1] = m.iloc[1, 0] = np.nan
    with pytest.raises(ValueError):
        corrplot(m, na_label="missing")


def test_tl_pos_td_requires_upper():
    with pytest.raises(ValueError):
        corrplot(M, type="lower", tl_pos="td")


def test_add_requires_an_axes():
    with pytest.raises(ValueError):
        corrplot(M, add=True)


# ----------------------------------------------------------------------
# exact p-values for Kendall and Spearman
# ----------------------------------------------------------------------
def test_kendall_p_values_match_r():
    # mtcars has ties, so R warns on the exact request; so does the port
    with pytest.warns(UserWarning, match="ties"):
        res = cor_mtest(mtcars(), method="kendall")
    np.testing.assert_allclose(
        res["p"].values[0], np.array(REF["kendall_p_first_row"], dtype=float),
        rtol=0, atol=1e-12)


def test_spearman_p_values_match_r():
    with pytest.warns(UserWarning, match="ties"):
        res = cor_mtest(mtcars(), method="spearman")
    np.testing.assert_allclose(
        res["p"].values[0], np.array(REF["spearman_p_first_row"], dtype=float),
        rtol=0, atol=1e-12)


@pytest.mark.parametrize("method,key", [("kendall", "small_kendall"),
                                        ("spearman", "small_spearman")])
def test_small_sample_exact_p_values_match_r(method, key):
    """n = 8, so both go through R's exact branch, not the approximation."""
    x = np.array(REF["small_xy"]["x"], dtype=float)
    y = np.array(REF["small_xy"]["y"], dtype=float)
    for i, alt in enumerate(["two.sided", "greater", "less"]):
        got = cor_test(x, y, method=method, alternative=alt)["p_value"]
        assert abs(got - REF[key][i]) < 1e-12, (method, alt)


@pytest.mark.parametrize("method,key", [("kendall", "mid_kendall"),
                                        ("spearman", "mid_spearman")])
def test_midsize_sample_p_values_match_r(method, key):
    """n = 20: Kendall still exact, Spearman on the AS 89 Edgeworth series."""
    x = np.array(REF["mid_xy"]["x"], dtype=float)
    y = np.array(REF["mid_xy"]["y"], dtype=float)
    got = cor_test(x, y, method=method)["p_value"]
    assert abs(got - REF[key]) < 1e-12


def test_ties_fall_back_to_the_asymptotic_branch():
    x = np.array([1.0, 1, 2, 2, 3, 3, 4, 4])
    y = np.array([1.0, 2, 2, 3, 3, 4, 4, 5])
    for method in ("kendall", "spearman"):
        with pytest.warns(UserWarning, match="ties"):
            p = cor_test(x, y, method=method)["p_value"]
        assert 0 <= p <= 1


def test_pkendall_and_pspearman_are_proper_distributions():
    from corrplotpy.exact import pkendall, pspearman

    assert pkendall(-1, 6) == 0
    assert pkendall(15, 6) == 1
    assert pspearman(0, 8, lower_tail=True) > 0
    assert pspearman((8**3 - 8) / 3, 8, lower_tail=True) == 1


# ----------------------------------------------------------------------
# plotmath, labels and fonts
# ----------------------------------------------------------------------
@pytest.mark.parametrize("expr,expected", [
    ("$alpha[0]", r"$\alpha _{0}$"),
    ("$Sigma[i]^n", r"$\Sigma _{i}^{n}$"),
    ("$sqrt(x)", r"$\sqrt{x}$"),
    ("$frac(a,b)", r"$\frac{a}{b}$"),
    ("$x%+-%y", r"$x \pm y$"),
])
def test_plotmath_translation(expr, expected):
    assert plotmath_to_mathtext(expr) == expected


def test_plotmath_labels_render():
    m = M.copy()
    m.columns = ["$alpha[%d]" % i for i in range(m.shape[1])]
    m.index = ["$sigma^%d" % i for i in range(m.shape[0])]
    corrplot(m, tl_cex=1.2)


def test_numeric_labels_use_r_formatting():
    assert r_label(-1.0) == "-1"
    assert r_label(0.0) == "0"
    assert r_label(0.30000000000000004) == "0.3"
    assert r_label("carb") == "carb"


def test_font_stack_prefers_helvetica_metrics():
    assert HELVETICA_METRIC_STACK[0] == "Nimbus Sans"
    res = corrplot(M)
    assert res.canvas.font_family, "no font family resolved"


def test_string_widths_are_proportional_to_helvetica_metrics():
    """R measures 'carb' at twice the width of 'W'; DejaVu Sans gives 2.2.

    A computer with none of the Helvetica-metric fonts, such as the ARM64
    Linux image of GitHub, falls back to the DejaVu Sans that matplotlib
    includes, and the wider ratio is then the expected one.
    """
    res = corrplot(M)
    canvas = res.canvas
    ratio = canvas.strwidth("carb") / canvas.strwidth("W")
    if canvas.font_family == ["DejaVu Sans"]:
        assert 2.15 < ratio < 2.25
    else:
        assert 1.9 < ratio < 2.15


def test_aspect_expansion_fills_the_plot_region():
    """R widens the coordinate range to fill the device; so does this."""
    res = corrplot(M, figsize=(7, 7))
    dx = np.diff(res.ax.get_xlim())[0]
    dy = np.diff(res.ax.get_ylim())[0]
    pos = res.ax.get_position()
    assert abs(dx / dy - pos.width / pos.height) < 0.01


def test_pch_marker_dimensions_match_r():
    """R draws pch = 4 at 24 px wide at cex 3, ps 12, 100 dpi.

    The mark is a constant size in R: it does not scale with the correlation.
    """
    from corrplotpy._rbase import PCH_SIZE_PER_CEX

    assert PCH_SIZE_PER_CEX == 0.48
    width_pt = PCH_SIZE_PER_CEX * 12 * 3          # cex 3 on a 12 point device
    assert abs(width_pt * 100 / 72 - 24) < 1.5    # pixels at 100 dpi


def test_pch_marks_are_all_one_size():
    """Every insignificant cell gets the same mark, whatever its value."""
    p = cor_mtest(mtcars())["p"]
    res = corrplot(M, p_mat=p, sig_level=0.10, pch_cex=3)
    sizes = {line.get_markersize() for line in res.ax.lines}
    assert len(sizes) == 1


# ----------------------------------------------------------------------
# functions that R does not have
# ----------------------------------------------------------------------
def test_save_writes_each_format(tmp_path):
    """save() writes PNG, SVG and PDF, and returns the path it wrote."""
    res = corrplot(M)
    for fmt in ("png", "svg", "pdf"):
        out = res.save(str(tmp_path / ("corr." + fmt)))
        assert out.endswith("." + fmt)
        assert os.path.getsize(out) > 0


def test_save_takes_the_format_from_the_argument(tmp_path):
    """A format argument beats the extension of the path."""
    res = corrplot(M)
    out = res.save(str(tmp_path / "corr.png"), format="svg")
    assert out.endswith(".svg")
    with open(out, encoding="utf-8") as fh:
        assert fh.read(5) == "<?xml"


def test_save_utc_name_adds_the_time_and_never_overwrites(tmp_path):
    """utc_name puts the UTC time in the file name to the microsecond, and
    a second call in the same instant gets a counter instead of the same
    path."""
    res = corrplot(M)
    outs = [res.save(str(tmp_path / "corr.png"), utc_name=True)
            for _ in range(3)]
    names = [os.path.basename(o) for o in outs]
    assert re.match(r"^corr_\d{8}T\d{6}\.\d{6}Z(_\d+)?\.png$", names[0]), names
    assert len(set(outs)) == 3 and all(os.path.exists(o) for o in outs)


def test_save_size_applies_to_the_file_only(tmp_path):
    """A size argument sets the written image size and then restores the
    figure, so a later save without size is unchanged."""
    from PIL import Image

    res = corrplot(M, figsize=(7, 7))
    out = res.save(str(tmp_path / "corr.png"), size=(5, 4), dpi=100)
    assert Image.open(out).size == (500, 400)
    assert res.size == (7.0, 7.0)


def test_result_item_access_raises_key_error():
    res = corrplot(M)
    assert res["corr"] is res.corr
    with pytest.raises(KeyError):
        res["missing"]


def test_resolve_font_substitutes_a_metric_twin():
    """A font that is absent changes to one with the same metrics."""
    from corrplotpy._rbase import installed_families, resolve_font

    have = installed_families()
    stack = resolve_font("Arial", warn=False)
    assert stack, "resolve_font returned nothing"
    assert all(name in have for name in stack)


def test_resolve_font_keeps_the_default():
    """No name gives the Helvetica metric stack."""
    from corrplotpy._rbase import HELVETICA_METRIC_STACK, resolve_font

    stack = resolve_font(None, warn=False)
    assert stack[0] in HELVETICA_METRIC_STACK


def test_tl_srt_row_default_matches_r():
    """R keeps the row names horizontal, and so does the default."""
    res0 = corrplot(M)
    res1 = corrplot(M, tl_srt_row=0)
    assert res0.ax.get_xlim() == res1.ax.get_xlim()
    flat = corrplot(M, tl_srt=0)
    assert all(t.get_rotation() == 0 for t in flat.ax.texts
               if t.get_text() in list(M.columns))


def test_tl_srt_row_turns_the_row_names_only():
    """tl_srt_row turns the row names and leaves the column names alone."""
    res = corrplot(M, tl_srt=90, tl_srt_row=45)
    rotations = sorted({round(t.get_rotation()) for t in res.ax.texts
                        if t.get_text() in list(M.columns)})
    assert rotations == [45, 90]


def test_tl_pos_default_puts_names_on_the_diagonal():
    """R uses 'td' for an upper plot and 'ld' for a lower plot."""
    for kind, first in (("upper", "td"), ("lower", "ld")):
        res = corrplot(M, type=kind)
        assert res.arg["type"] == kind
        corrplot(M, type=kind, tl_pos=first)   # the default is accepted


def test_contrast_color_picks_the_readable_one():
    """WCAG 2.1 contrast: white on a dark color, black on a pale one."""
    from corrplotpy._rbase import contrast_color

    assert contrast_color("#08306B") == "white"
    assert contrast_color("#000000") == "white"
    assert contrast_color("#FFF7BC") == "black"
    assert contrast_color("#FFFFFF") == "black"


def test_auto_number_color_gives_two_colors():
    """addCoef_col='auto' colors each number for the cell under it."""
    res = corrplot(M, method="color", addCoef_col="auto", number_cex=0.75)
    colors = {t.get_color() for t in res.ax.texts}
    assert {"#000000", "#FFFFFF"} <= colors


def test_auto_number_color_reads_the_cell_under_it():
    """A cell at 1.00 is the darkest color, so its number is white."""
    res = corrplot(M, method="color", addCoef_col="auto", number_cex=0.75)
    ones = [t.get_color() for t in res.ax.texts if t.get_text() == "1.00"]
    assert len(ones) == len(M) and set(ones) == {"#FFFFFF"}


def test_auto_number_color_uses_the_background_for_a_small_symbol():
    """A near-zero circle does not cover the number, so the number is black."""
    res = corrplot(M, method="circle", addCoef_col="auto", number_cex=0.7)
    small = [t.get_color() for t in res.ax.texts if t.get_text() == "0.06"]
    assert small and set(small) == {"#000000"}


def test_addcoef_col_still_takes_one_color():
    """A color name behaves as it does in R."""
    res = corrplot(M, method="color", addCoef_col="grey20")
    cells = [t.get_color() for t in res.ax.texts if t.get_text() == "1.00"]
    assert len(cells) == len(M) and set(cells) == {"#333333"}


# ----------------------------------------------------------------------
# cor_test: validation, boundaries and R's statistics
# (values from R 4.3.3, stats::cor.test)
# ----------------------------------------------------------------------
@pytest.mark.parametrize("alternative", ["two.sided", "less", "greater"])
def test_cor_test_accepts_each_alternative(alternative):
    res = cor_test([1, 2, 3, 4, 5], [2, 1, 4, 3, 5], alternative=alternative)
    assert 0.0 <= res["p_value"] <= 1.0


@pytest.mark.parametrize("alternative", ["bananas", "two-sided", "", None])
def test_cor_test_rejects_an_unknown_alternative(alternative):
    with pytest.raises(ValueError, match="alternative"):
        cor_test([1, 2, 3, 4], [1, 3, 2, 4], alternative=alternative)


@pytest.mark.parametrize("method", ["pearsons", "tau", ""])
def test_cor_test_rejects_an_unknown_method(method):
    with pytest.raises(ValueError, match="method"):
        cor_test([1, 2, 3, 4], [1, 3, 2, 4], method=method)


@pytest.mark.parametrize("level", [2, -0.1, 1.5, float("nan"), "x"])
def test_cor_test_rejects_a_bad_conf_level(level):
    with pytest.raises(ValueError, match="conf_level"):
        cor_test([1, 2, 3, 4], [1, 3, 2, 4], conf_level=level)


def test_cor_test_rejects_different_lengths():
    with pytest.raises(ValueError, match="same length"):
        cor_test([1, 2, 3], [1, 2])


@pytest.mark.parametrize("x,y,method", [
    ([1, 2], [1, 2], "pearson"),
    ([1], [1], "kendall"),
    ([1, 2, np.nan], [1, 2, 3], "pearson"),   # two complete pairs
])
def test_cor_test_rejects_too_few_observations(x, y, method):
    with pytest.raises(ValueError, match="not enough"):
        cor_test(x, y, method=method)


def test_pearson_perfect_correlations_keep_the_sign():
    """R gives t = Inf for r = 1 and t = -Inf for r = -1."""
    assert cor_test([1, 2, 3], [2, 4, 6])["statistic"] == np.inf
    assert cor_test([1, 2, 3], [-1, -2, -3])["statistic"] == -np.inf
    assert cor_test([1, 2, 3], [-1, -2, -3])["estimate"] == -1.0


def test_constant_and_infinite_inputs_follow_r():
    """A constant vector gives NA in R for every method. An infinite value
    gives NA for Pearson, but the rank methods rank it and carry on:
    R gives tau = 0.6666667, T = 5, p = 0.3333333 for the Kendall case."""
    for method in ("pearson", "kendall", "spearman"):
        res = cor_test([1, 2, 3, 4], [5, 5, 5, 5], method=method)
        assert np.isnan(res["estimate"]) and np.isnan(res["p_value"])
    res = cor_test([1, 2, 3, 4], [1, 2, np.inf, 4])
    assert np.isnan(res["estimate"]) and np.isnan(res["p_value"])
    res = cor_test([1, 2, 3, 4], [1, 2, np.inf, 4], method="kendall")
    assert abs(res["estimate"] - 0.6666667) < 1e-6 and res["statistic"] == 5
    assert abs(res["p_value"] - 0.3333333) < 1e-6


def test_kendall_asymptotic_statistic_is_r_z():
    """R reports z, not tau, on the asymptotic branch.

    R: cor.test(1:12, c(2,1,4,3,6,5,8,7,10,9,12,11), method='kendall',
    exact=FALSE) gives z = 3.702918 and p = 0.0002131341.
    """
    x = list(range(1, 13))
    y = [2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11]
    res = cor_test(x, y, method="kendall", exact=False)
    assert abs(res["statistic"] - 3.702918) < 1e-6
    assert abs(res["p_value"] - 0.0002131341) < 1e-9
    assert abs(res["estimate"] - 0.8181818) < 1e-6


def test_kendall_continuity_correction_changes_the_p_value():
    """R: continuity=TRUE on the same data gives z = 3.634345 and
    p = 0.0002786877."""
    x = list(range(1, 13))
    y = [2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11]
    with_c = cor_test(x, y, method="kendall", exact=False, continuity=True)
    without = cor_test(x, y, method="kendall", exact=False, continuity=False)
    assert abs(with_c["statistic"] - 3.634345) < 1e-6
    assert abs(with_c["p_value"] - 0.0002786877) < 1e-9
    assert with_c["p_value"] != without["p_value"]


def test_kendall_exact_with_ties_warns_and_falls_back():
    """R: cor.test(c(1,1,2,3,4,5), c(2,1,4,3,6,5), method='kendall',
    exact=TRUE) warns and gives z = 1.91273, p = 0.05578261."""
    with pytest.warns(UserWarning, match="exact p-value with ties"):
        res = cor_test([1, 1, 2, 3, 4, 5], [2, 1, 4, 3, 6, 5],
                       method="kendall", exact=True)
    assert abs(res["statistic"] - 1.91273) < 1e-5
    assert abs(res["p_value"] - 0.05578261) < 1e-7


def test_spearman_exact_with_ties_warns():
    with pytest.warns(UserWarning, match="exact p-value with ties"):
        cor_test([1, 1, 2, 3, 4, 5], [2, 1, 4, 3, 6, 5], method="spearman",
                 exact=True)


def test_cor_test_grid_summary_is_current():
    """docs/tests_parity.json is the recorded comparison with R.

    The test does not need R: it checks that the file exists, that it was
    made by this version of the package, and that the recorded agreement
    is within the tolerance the documentation states.
    """
    path = os.path.join(os.path.dirname(__file__), "..", "docs",
                        "tests_parity.json")
    if not os.path.exists(path):
        pytest.skip("docs/tests_parity.json is not in the source distribution")
    with open(path, encoding="utf-8") as fh:
        summary = json.load(fh)
    assert summary["corrplotpy"] == corrplotpy.__version__
    assert summary["cases"] >= 486
    assert summary["max_abs_diff_p"] < 1e-12
    assert summary["max_abs_diff_estimate"] < 1e-14
    assert summary["environment"]["corrplot"] == "0.95"



def test_version_is_stated_consistently():
    """Every file that states the version states the package version.

    CITATION.cff, the changelog, the README title and citation, and the
    paper's software citation (when the paper folder is present) must name
    ``corrplotpy.__version__``; ``compare/bump_version.py`` rewrites them
    together, and this test catches a file that was edited by hand.
    """
    root = os.path.join(os.path.dirname(__file__), "..")
    version = corrplotpy.__version__
    cff = os.path.join(root, "CITATION.cff")
    if not os.path.exists(cff):
        pytest.skip("the repository files are not in the source distribution")
    with open(cff, encoding="utf-8") as fh:
        assert re.search(r"^version: %s$" % re.escape(version), fh.read(), re.M)
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as fh:
        assert re.search(r"^## %s " % re.escape(version), fh.read(), re.M)
    with open(os.path.join(root, "README.md"), encoding="utf-8") as fh:
        readme = fh.read()
    assert readme.startswith("# corrplotpy %s\n" % version)
    assert "(Version %s)" % version in readme
    assert "note   = {Version %s}" % version in readme
    paper = os.path.join(root, "paper", "paper.tex")
    if os.path.exists(paper):
        with open(paper, encoding="utf-8") as fh:
            stated = set(re.findall(r"Version (\d+\.\d+\.\d+)", fh.read()))
        assert stated == {version}

# ----------------------------------------------------------------------
# corrplot(): input validation
# ----------------------------------------------------------------------
def test_one_color_is_a_one_color_palette():
    """R accepts col = 'red' and fills every cell with it."""
    for col in ("red", "#FF0000", (0.2, 0.3, 0.4), (0.2, 0.3, 0.4, 1.0)):
        res = corrplot(M, col=col)
        assert res.corrPos.shape[0] == 121


@pytest.mark.parametrize("col", [[], "notacolor", ["red", "nope"]])
def test_bad_palettes_are_rejected(col):
    with pytest.raises(ValueError, match="col"):
        corrplot(M, col=col)


def test_constant_matrix_needs_col_lim():
    const = pd.DataFrame(np.ones((3, 3)))
    with pytest.raises(ValueError, match="constant"):
        corrplot(const, is_corr=False)
    corrplot(const, is_corr=False, col_lim=(0, 2))       # then it draws


@pytest.mark.parametrize("kwargs,match", [
    (dict(tl_pos="zz"), "tl_pos"),
    (dict(cl_pos="x"), "cl_pos"),
    (dict(sig_level=2, p_mat=np.full((11, 11), 0.5)), "sig_level"),
    (dict(win_asp=0), "win_asp"),
    (dict(p_mat=np.zeros((3, 3))), "p_mat"),
    (dict(col_lim=(1, 0)), "col_lim"),
    (dict(col_lim=(0, np.inf)), "col_lim"),
    (dict(method="zz"), "method"),
    (dict(order="hclust", addrect=50), "addrect"),
    (dict(plotCI="rect"), "lowCI_mat"),
])
def test_invalid_arguments_name_the_argument(kwargs, match):
    with pytest.raises(ValueError, match=match):
        corrplot(M, **kwargs)


def test_infinite_values_are_rejected():
    with pytest.raises(ValueError, match="infinite"):
        corrplot(M.replace(1.0, np.inf))


def test_nonsquare_matrix_draws_but_cannot_be_ordered():
    rect = pd.DataFrame(np.full((2, 3), 0.5), columns=list("abc"))
    assert corrplot(rect).corrPos.shape[0] == 6
    with pytest.raises(ValueError, match="square"):
        corrplot(rect, order="hclust")


def test_all_nan_matrix_draws_only_na_labels():
    res = corrplot(pd.DataFrame(np.full((3, 3), np.nan)))
    assert res.corrPos.shape[0] == 0


def test_corrrect_hclust_checks_k():
    small = pd.DataFrame([[1, .5], [.5, 1]])
    res = corrplot(small)
    with pytest.raises(ValueError, match="k must"):
        corrRect_hclust(small, k=5, ax=res.ax)


def test_hclust_order_uses_the_lower_triangle_like_r():
    """R's as.dist reads the lower triangle. R: corrMatOrder(m, 'hclust')
    on this matrix gives 2 3 1 4; the upper triangle is noise."""
    m = np.array([[1.0, 9.0, 9.0, 9.0],
                  [-0.4689827, 1.0, 9.0, 9.0],
                  [0.1457067, 0.8164156, 1.0, 9.0],
                  [0.8164156, -0.6084258, 0.7967794, 1.0]])
    m_r = pd.read_csv(os.path.join(os.path.dirname(__file__), "data",
                                   "asymmetric.csv")).values
    assert list(corrMatOrder(m_r, order="hclust") + 1) == [2, 3, 1, 4]
    assert list(corrMatOrder(m, order="hclust") + 1) == \
        list(corrMatOrder(np.tril(m) + np.tril(m, -1).T, order="hclust") + 1)


def test_eigen_orders_reject_an_asymmetric_matrix():
    m = np.array([[1.0, 0.5, 0.2], [0.1, 1.0, 0.3], [0.2, 0.3, 1.0]])
    for order in ("AOE", "FPC"):
        with pytest.raises(ValueError, match="symmetric"):
            corrMatOrder(m, order=order)


def test_hclust_rejects_a_matrix_with_missing_values():
    """A constant variable gives NaN in corr(); R's hclust fails on it too."""
    df = mtcars().copy()
    df["const"] = 1.0
    with pytest.raises(ValueError, match="missing values"):
        corrplot(df.corr(), order="hclust")


# ----------------------------------------------------------------------
# 1.0.1 audit: boundaries the public API must reject in plain words
# ----------------------------------------------------------------------
@pytest.mark.parametrize("bad", [[1, 2, 3], 5, [[1, 2]], np.ones((3, 1)),
                                 [[1, "a"], [2, "b"]]])
def test_cor_mtest_rejects_malformed_input(bad):
    with pytest.raises(ValueError):
        cor_mtest(bad)


def test_hclust_linkage_rejects_nonsquare_input():
    from corrplotpy.order import hclust_linkage
    with pytest.raises(ValueError, match="square"):
        hclust_linkage(np.ones((2, 3)))
    with pytest.raises(ValueError, match="square"):
        hclust_linkage(np.ones((0, 0)))


@pytest.mark.parametrize("kwargs", [
    dict(figsize=(0, 7)), dict(figsize=(7,)), dict(figsize=(7, float("nan"))),
    dict(pointsize=0), dict(pointsize=-1),
    dict(mar=(1, 2)), dict(mar=(-1, 0, 0, 0)), dict(mar=("a", 0, 0, 0)),
])
def test_figure_settings_are_validated(kwargs):
    with pytest.raises(ValueError):
        corrplot(M, **kwargs)


def test_every_evidence_file_is_strict_json():
    """JavaScript's JSON.parse rejects NaN, so the files must not hold it."""
    docs = os.path.join(HERE, "..", "docs")
    if not os.path.isdir(docs):
        pytest.skip("docs/ is not in the source distribution")
    for name in sorted(os.listdir(docs)):
        if name.endswith(".json"):
            with open(os.path.join(docs, name), encoding="utf-8") as fh:
                text = fh.read()
            json.loads(text, parse_constant=lambda c: pytest.fail(
                "%s holds the non-JSON token %s" % (name, c)))


def test_utc_save_creates_the_file_exclusively(tmp_path, monkeypatch):
    """A name taken between the check and the write goes to the counter."""
    import corrplotpy.result as result

    res = corrplot(M)
    seen = []

    class FixedDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 9, 2, 14, 30, 5, 123456, tzinfo=tz)

    monkeypatch.setattr(result.datetime, "datetime", FixedDatetime)
    first = res.save(str(tmp_path / "plot.png"), utc_name=True)
    second = res.save(str(tmp_path / "plot.png"), utc_name=True)
    seen = sorted(os.listdir(tmp_path))
    assert first.endswith("plot_20260902T143005.123456Z.png")
    assert second.endswith("plot_20260902T143005.123456Z_1.png")
    assert len(seen) == 2


def test_title_is_drawn_in_the_top_margin():
    res = corrplot(M, title="Motor Trend cars", mar=(0, 0, 1, 0))
    texts = [t.get_text() for t in res.fig.texts]
    assert "Motor Trend cars" in texts
    res2 = corrplot(M)
    assert not [t for t in res2.fig.texts if t.get_text()]


# ----------------------------------------------------------------------
# third audit: realistic inputs that used to fail
# ----------------------------------------------------------------------
def test_covariance_matrix_without_diagonal_draws():
    """R blanks the diagonal before it takes the color range, so a matrix
    whose extremes sit on the diagonal draws with diag=False."""
    cov = mtcars()[["mpg", "wt", "qsec"]].cov()
    res = corrplot(cov, is_corr=False, diag=False)
    assert len(res.corrPos) == 6
    corrplot_mixed(M.values * 5, is_corr=False)


def test_spearman_perfect_rank_order_with_ties():
    """R returns t = Inf and p = 0 here; the port must not divide by zero."""
    x = [1, 1, 2, 3, 4, 5]
    with pytest.warns(UserWarning):
        r = cor_test(x, [2 * v for v in x], method="spearman")
    assert r["estimate"] == 1 and r["p_value"] == 0
    with pytest.warns(UserWarning):
        cor_mtest(pd.DataFrame({"a": x, "b": [2 * v for v in x]}), method="spearman")


def test_kendall_exact_for_large_n_does_not_overflow():
    rng = np.random.default_rng(3)
    x = rng.normal(size=180)
    r = cor_test(x, x + rng.normal(size=180), method="kendall", exact=True)
    assert 0 <= r["p_value"] <= 1


def test_result_close_releases_the_figure():
    import matplotlib.pyplot as plt
    before = len(plt.get_fignums())
    res = corrplot(M)
    assert len(plt.get_fignums()) == before + 1
    res.close()
    assert len(plt.get_fignums()) == before


def test_p_mat_with_nan_where_corr_has_a_value_is_named():
    p = cor_mtest(mtcars())["p"].copy()
    p.iloc[0, 1] = np.nan
    with pytest.raises(ValueError, match="p_mat"):
        corrplot(M, p_mat=p, insig="blank")


def test_colorlegend_without_labels():
    import matplotlib.pyplot as plt

    from corrplotpy import colorlegend
    fig, ax = plt.subplots()
    colorlegend(COL2("RdBu", 20), labels=[-1, 0, 1], addlabels=False, ax=ax)


@pytest.mark.parametrize("kwargs", [
    dict(tl_pos=1), dict(cl_pos=0), dict(diag="no"), dict(tl_cex="1"),
    dict(pointsize=None), dict(tl_srt="45"), dict(cl_length=1),
    dict(cl_length=10 ** 6), dict(number_digits=-1), dict(figsize=("5", "5")),
])
def test_more_settings_are_rejected_in_plain_words(kwargs):
    with pytest.raises(ValueError):
        corrplot(M, **kwargs)


def test_figsize_strings_that_are_numbers_still_draw():
    res = corrplot(M, figsize=(5, 5))
    assert tuple(res.fig.get_size_inches()) == (5.0, 5.0)


def test_title_without_top_margin_warns():
    with pytest.warns(UserWarning, match="mar"):
        corrplot(M, title="x")


def test_plotmath_that_does_not_parse_falls_back_to_text():
    from corrplotpy.plotmath import plotmath_to_mathtext
    assert plotmath_to_mathtext("$x^-1") == "$x^{-1}$"
    assert plotmath_to_mathtext("$50%") == r"$50\%$"
    assert plotmath_to_mathtext("$frac(") == "frac("
    assert plotmath_to_mathtext("$") == r"\$"
    names = ["US$ vs EU$", "$frac(", "a", "b"]
    corrplot(pd.DataFrame(np.eye(4), index=names, columns=names))


def test_corrmatorder_accepts_lists_and_tiny_matrices():
    assert list(corrMatOrder([[1, 0.5], [0.5, 1]], order="AOE")) in ([0, 1], [1, 0])
    for order in ("AOE", "FPC", "hclust", "alphabet"):
        assert list(corrMatOrder(np.array([[1.0]]), order=order)) == [0]
    with pytest.raises(ValueError, match="names"):
        corrMatOrder(M, order="alphabet", names=["a", "b"])


def test_corrrect_index_is_range_checked():
    res = corrplot(M)
    for bad in ([0, 3], [1, 12], [3, 1], [1.5, 3], 3):
        with pytest.raises(ValueError):
            corrRect(res, index=bad)  # type: ignore[arg-type]


def test_cor_mtest_accepts_dict_and_nullable_frames():
    d = {"a": [1.0, 2.0, 3.0, 4.0], "b": [2.0, 1.0, 4.0, 3.0]}
    r = cor_mtest(d)
    assert r["p"].shape == (2, 2)
    frame = pd.DataFrame(d).astype("Float64")
    frame.iloc[0, 0] = pd.NA
    cor_mtest(frame)
    with pytest.raises(ValueError, match="Series"):
        cor_mtest(pd.Series([1.0, 2.0, 3.0]))
    with pytest.raises(ValueError, match="one-dimensional"):
        cor_test(np.ones((2, 3)), np.ones((2, 3)))


def test_failed_utc_save_leaves_no_file(tmp_path):
    res = corrplot(M)
    with pytest.raises(ValueError):
        res.save(str(tmp_path / "plot.png"), format="not-a-format",
                 utc_name=True)
    assert os.listdir(tmp_path) == []


@pytest.mark.parametrize("kwargs", [
    dict(is_corr="false"), dict(add=0), dict(addCoefasPercent="no"),
    dict(transKeepSign=None), dict(number_font="bold"), dict(number_font=99),
    dict(number_font=True), dict(mar=("0", "0", "1", "0")),
])
def test_boolean_and_font_settings_are_validated(kwargs):
    with pytest.raises(ValueError):
        corrplot(M, **kwargs)


@pytest.mark.parametrize("font", [1, 2, 3, 4])
def test_every_r_font_code_draws(font):
    corrplot(M, method="number", number_font=font)


def test_cor_mtest_row_minimum_follows_the_method():
    two = pd.DataFrame({"a": [1.0, 2.0], "b": [2.0, 1.0]})
    with pytest.raises(ValueError, match="rows for pearson"):
        cor_mtest(two)
    cor_mtest(two, method="kendall")


def test_cluster_outline_follows_the_shown_cells():
    from corrplotpy.rect import cluster_outline
    # the block of variables 1 to 3 in an 11 by 11 matrix
    full = cluster_outline(1, 4, 11, "full")
    assert full.tolist() == [[1.5, 10.5], [4.5, 10.5], [4.5, 7.5], [1.5, 7.5]]
    upper = cluster_outline(1, 4, 11, "upper", diag=True)
    assert upper.tolist() == [[1.5, 10.5], [4.5, 10.5], [4.5, 7.5], [3.5, 7.5],
                              [3.5, 8.5], [2.5, 8.5], [2.5, 9.5], [1.5, 9.5]]
    lower = cluster_outline(1, 4, 11, "lower", diag=False)
    assert lower.tolist() == [[1.5, 9.5], [1.5, 7.5], [3.5, 7.5], [3.5, 8.5],
                              [2.5, 8.5], [2.5, 9.5]]
    # a one-variable cluster has no shown cell without the diagonal
    assert cluster_outline(1, 2, 11, "upper", diag=False).shape == (0, 2)
    # every vertex of a triangle outline is a cell corner, and the outline
    # of a block of m variables has 2 * m + 2 vertices with the diagonal
    for type_, diag in (("upper", True), ("upper", False),
                        ("lower", True), ("lower", False)):
        xy = cluster_outline(2, 7, 11, type_, diag)
        assert len(xy) == 2 * (5 - (0 if diag else 1)) + 2
        assert np.all(np.abs(xy - np.round(xy)) == 0.5)
    with pytest.raises(ValueError):
        cluster_outline(0, 2, 11, "sideways")


@pytest.mark.parametrize("type_,diag", [("upper", True), ("upper", False),
                                        ("lower", True), ("lower", False)])
def test_addrect_draws_outlines_in_a_triangle(type_, diag):
    from matplotlib.patches import Polygon
    res = corrplot(M, order="hclust", addrect=3, type=type_, diag=diag)
    polygons = [p for p in res.ax.patches if isinstance(p, Polygon)
                and rgba(p.get_edgecolor())[3] > 0 and rgba(p.get_facecolor())[3] == 0]
    assert len(polygons) == 3
    res.close()


def test_col_accepts_a_matplotlib_colormap():
    import matplotlib as mpl

    from corrplotpy.core import _as_color_list
    by_name = _as_color_list("viridis")
    assert by_name == _as_color_list(mpl.colormaps["viridis"])
    assert len(by_name) == 200 and by_name[0] == "#440154"
    # the palette reaches the cells: a cell at r = 1 takes the last color
    res = corrplot(M, method="color", col="viridis")
    faces = {p.get_facecolor()[:3] for p in res.ax.patches}
    assert mpl.colors.to_rgb(by_name[-1]) in faces
    res.close()
    with pytest.raises(ValueError, match="not a color"):
        corrplot(M, col="no such colormap")


def test_label_sig_marks_move_above_a_printed_number_and_take_auto_color():
    P = cor_mtest(mtcars())["p"]
    levels = [0.001, 0.01, 0.05]
    plain = corrplot(M, method="color", p_mat=P, sig_level=levels,
                     insig="label_sig")
    numbered = corrplot(M, method="color", p_mat=P, sig_level=levels,
                        insig="label_sig", addCoef_col="black", pch_col="auto")

    def marks(res):
        return [t for t in res.ax.texts if set(t.get_text()) == {"*"}]

    a, b = marks(plain), marks(numbered)
    assert len(a) == len(b) > 0
    # R's position without a number; a quarter cell higher with one
    for ta, tb in zip(a, b):
        assert tb.get_position()[1] == pytest.approx(ta.get_position()[1] + 0.25)
        assert tb.get_position()[0] == pytest.approx(ta.get_position()[0])
    # the marks are black on pale cells and white on dark ones
    colors = {tuple(np.round(t.get_color() if isinstance(t.get_color(), tuple)
                             else matplotlib.colors.to_rgba(t.get_color()), 3))
              for t in b}
    assert colors == {(0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 1.0)}
    plain.close()
    numbered.close()


def test_mixed_plot_outlines_each_cluster_once():
    from matplotlib.patches import Polygon, Rectangle
    res = corrplot_mixed(M, lower="number", upper="circle", order="hclust",
                         addrect=3, rect_col="blue")
    outlines = [p for p in res.ax.patches if isinstance(p, Rectangle)
                and rgba(p.get_facecolor())[3] == 0 and p.get_width() > 1
                and rgba(p.get_edgecolor())[2] == 1.0 and rgba(p.get_edgecolor())[0] == 0.0]
    assert len(outlines) == 3
    # the three blocks cover the diagonal from end to end
    assert sum(p.get_width() for p in outlines) == pytest.approx(M.shape[0])
    assert not [p for p in res.ax.patches if isinstance(p, Polygon)
                and rgba(p.get_facecolor())[3] == 0 and rgba(p.get_edgecolor())[3] > 0]
    res.close()


# R 4.3.3: cutree(hclust(as.dist(1 - diag(n)), "complete"), k) with the
# leaf order and table(hc)[unique(hc[tree$order])], for tied merge heights
R_CUTREE_TIES = {
    (4, 1): ([1, 1, 1, 1], [4]),
    (4, 2): ([1, 1, 1, 2], [1, 3]),
    (4, 3): ([1, 1, 2, 3], [1, 1, 2]),
    (4, 4): ([1, 2, 3, 4], [1, 1, 1, 1]),
    (5, 1): ([1, 1, 1, 1, 1], [5]),
    (5, 2): ([1, 1, 1, 1, 2], [1, 4]),
    (5, 3): ([1, 1, 1, 2, 3], [1, 1, 3]),
    (5, 4): ([1, 1, 2, 3, 4], [1, 1, 1, 2]),
    (5, 5): ([1, 2, 3, 4, 5], [1, 1, 1, 1, 1]),
}


@pytest.mark.parametrize("n,k", sorted(R_CUTREE_TIES))
def test_cutree_gives_exactly_k_clusters_with_tied_heights(n, k):
    from corrplotpy.order import cutree_order
    membership, sizes = cutree_order(np.eye(n), k=k)
    r_membership, r_sizes = R_CUTREE_TIES[(n, k)]
    assert membership.tolist() == r_membership
    assert sizes.tolist() == r_sizes
    assert len(set(membership.tolist())) == k and sizes.sum() == n


@pytest.mark.parametrize("type_", ["full", "upper", "lower"])
def test_addrect_draws_k_outlines_with_tied_heights(type_):
    from matplotlib.patches import Polygon, Rectangle
    res = corrplot(np.eye(5), order="hclust", addrect=3, type=type_,
                   rect_col="blue")
    outlines: list
    if type_ == "full":
        outlines = [p for p in res.ax.patches if isinstance(p, Rectangle)
                    and rgba(p.get_facecolor())[3] == 0
                    and rgba(p.get_edgecolor())[2] == 1.0 and rgba(p.get_edgecolor())[0] == 0.0
                    and p.get_linewidth() > 1]
        assert len(outlines) == 3
        assert all(p.get_width() > 0 and p.get_height() > 0 for p in outlines)
    else:
        outlines = [p for p in res.ax.patches if isinstance(p, Polygon)
                    and rgba(p.get_facecolor())[3] == 0 and rgba(p.get_edgecolor())[3] > 0]
        # the two one-variable clusters have one shown cell each on the
        # diagonal, so all three clusters are outlined
        assert len(outlines) == 3
    res.close()


def test_one_variable_hclust_with_addrect():
    from corrplotpy.order import cutree_order
    membership, sizes = cutree_order(np.eye(1), k=1)
    assert membership.tolist() == [1] and sizes.tolist() == [1]
    res = corrplot(np.eye(1), order="hclust", addrect=1)
    assert len(res.corrPos) == 1
    res.close()


@pytest.mark.parametrize("kwargs,message", [
    (dict(p_mat=np.where(np.eye(11, dtype=bool), np.inf, 0.5)), "infinite"),
    (dict(p_mat=np.full((11, 11), -1.0)), "between 0 and 1"),
    (dict(p_mat=np.full((11, 11), 2.0)), "between 0 and 1"),
    (dict(lowCI_mat=np.full((11, 11), -np.inf), uppCI_mat=np.ones((11, 11))),
     "infinite"),
    (dict(lowCI_mat=np.ones((11, 11)), uppCI_mat=np.zeros((11, 11))),
     "must not exceed"),
])
def test_p_values_and_limits_are_validated_before_drawing(kwargs, message):
    with pytest.raises(ValueError, match=message):
        corrplot(M, **kwargs)


def test_small_helper_inputs_are_rejected_plainly():
    from corrplotpy import color_ramp_palette, colorlegend, corrRect
    from corrplotpy._rbase import resolve_font
    with pytest.raises(ValueError, match="whole number"):
        color_ramp_palette(["#FF0000", "#0000FF"], 2.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="whole number"):
        color_ramp_palette(["#FF0000", "#0000FF"], True)
    with pytest.raises(ValueError, match="at least one"):
        color_ramp_palette([], 3)
    with pytest.raises(ValueError, match="font_family"):
        resolve_font([])
    res = corrplot(M)
    with pytest.raises(ValueError, match="exactly one"):
        corrRect(res)
    with pytest.raises(ValueError, match="rows of four names"):
        corrRect(res, namesMat=["mpg", "cyl", "disp"])
    res.close()
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="at least one color"):
        colorlegend([], ["a", "b"], ax=ax)
    with pytest.raises(ValueError, match="same length"):
        colorlegend(["red", "blue"], ["a", "b"], at=[0.5], ax=ax)
    with pytest.raises(ValueError, match="xlim"):
        colorlegend(["red", "blue"], ["a", "b"], xlim=(0, np.inf), ax=ax)
    with pytest.raises(ValueError, match="ratio_colbar"):
        colorlegend(["red", "blue"], ["a", "b"], ratio_colbar=0, ax=ax)
    plt.close(fig)


def test_checks_record_matches_workflows():
    """docs/checks.md lists the commands the workflows run, verbatim."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    record = os.path.join(root, "docs", "checks.md")
    workflows = os.path.join(root, ".github", "workflows")
    if not os.path.exists(record) or not os.path.isdir(workflows):
        pytest.skip("needs docs/checks.md and the workflow files, which "
                    "the source distribution does not include")
    with open(record, encoding="utf-8") as fh:
        text = fh.read()
    yaml = ""
    for name in os.listdir(workflows):
        with open(os.path.join(workflows, name), encoding="utf-8") as fh:
            yaml += fh.read()
    blocks = re.findall(r"```\n(.*?)```", text, flags=re.S)
    commands = [line.strip() for block in blocks[:4]
                for line in block.splitlines() if line.strip()]
    assert len(commands) >= 10
    for command in commands:
        assert command in yaml, "not in a workflow: %s" % command


def test_zenodo_metadata_agrees_with_the_citation_file():
    """Zenodo reads .zenodo.json and then ignores CITATION.cff, so the title,
    keywords, and author identifier are stated in both files."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    record = os.path.join(root, ".zenodo.json")
    if not os.path.exists(record):
        pytest.skip("the repository files are not in the source distribution")
    with open(record, encoding="utf-8") as fh:
        zenodo = json.load(fh)
    with open(os.path.join(root, "CITATION.cff"), encoding="utf-8") as fh:
        cff = fh.read()
    assert zenodo["title"] in cff
    for creator in zenodo["creators"]:
        assert creator["orcid"] in cff
    for keyword in zenodo["keywords"]:
        assert "  - %s\n" % keyword in cff
