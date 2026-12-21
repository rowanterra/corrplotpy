"""Behavior that differs between operating systems, backends, and file systems.

CI runs these tests on Windows, macOS, and Linux.
"""

from __future__ import annotations

import os
import warnings

import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.backend_bases import FigureCanvasBase
from matplotlib.backends import backend_agg, backend_pdf, backend_ps, backend_svg, backend_template
from matplotlib.figure import Figure

from corrplotpy import _rbase, corrplot, corrplot_mixed, mtcars

M = mtcars().corr()


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


def limits(ax) -> np.ndarray:
    return np.array([ax.get_xlim(), ax.get_ylim()])


# ----------------------------------------------------------------------
# backends
# ----------------------------------------------------------------------
@pytest.mark.parametrize("backend", ["pdf", "svg", "ps", "template"])
def test_file_only_backends_draw_the_agg_layout(backend, tmp_path):
    """Only the Agg canvases have get_renderer(). The label margins on the
    other backends are measured on a temporary Agg canvas."""
    expected = limits(corrplot(M).ax)
    before = matplotlib.get_backend()
    plt.switch_backend(backend)
    try:
        res = corrplot(M)
        canvas = res.fig.canvas
        assert not hasattr(canvas, "get_renderer")
        np.testing.assert_allclose(limits(res.ax), expected)
        out = res.save(str(tmp_path / "corr.png"))
        assert os.path.getsize(out) > 0
        assert res.fig.canvas is canvas
        # the extension of another format is replaced on every backend
        out = res.save(str(tmp_path / "replaced.png"), format="pdf")
        assert os.path.basename(out) == "replaced.pdf"
    finally:
        plt.switch_backend(before)


@pytest.mark.parametrize("canvas_class", [
    FigureCanvasBase, backend_agg.FigureCanvasAgg, backend_pdf.FigureCanvasPdf,
    backend_ps.FigureCanvasPS, backend_svg.FigureCanvasSVG,
    backend_template.FigureCanvasTemplate], ids=lambda c: c.__name__)
def test_figure_made_without_pyplot_draws(canvas_class):
    """A web server makes a Figure directly, without pyplot."""
    fig = Figure(figsize=(7, 7))
    canvas = canvas_class(fig)
    res = corrplot(M, ax=fig.add_axes((0, 0, 1, 1)))
    assert fig.canvas is canvas
    np.testing.assert_allclose(limits(res.ax), limits(corrplot(M).ax))


# ----------------------------------------------------------------------
# subfigures
# ----------------------------------------------------------------------
def test_corrplot_draws_in_a_subfigure(tmp_path):
    fig = plt.figure(figsize=(14, 7))
    grid = fig.add_gridspec(1, 2)
    left, right = fig.add_subfigure(grid[0]), fig.add_subfigure(grid[1])
    res = corrplot(M, ax=left.add_axes((0, 0, 1, 1)))
    corrplot_mixed(M, ax=right.add_axes((0, 0, 1, 0.9)), title="mixed",
                   mar=(0, 0, 1, 0))
    # each half is 7 by 7 inches, the default size of a figure
    np.testing.assert_allclose(limits(res.ax), limits(corrplot(M).ax))
    assert res.fig is fig
    assert os.path.getsize(res.save(str(tmp_path / "two.png"))) > 0


# ----------------------------------------------------------------------
# fonts
# ----------------------------------------------------------------------
@pytest.mark.parametrize("font_family", [None, "Helvetica"])
def test_small_text_draws_at_low_resolution(font_family, tmp_path):
    """matplotlib 3.11 cannot load small glyphs of the macOS Helvetica."""
    with warnings.catch_warnings():
        # Helvetica is not installed on every system
        warnings.simplefilter("ignore", UserWarning)
        res = corrplot(M, tl_cex=0.6, cl_cex=0.5, addCoef_col="black",
                       number_cex=0.5, font_family=font_family)
    for dpi in range(40, 121, 8):
        assert os.path.getsize(res.save(tmp_path / "small.png", dpi=dpi)) > 0


def test_arial_replaces_a_helvetica_that_cannot_be_drawn(monkeypatch):
    monkeypatch.setattr(_rbase, "installed_families",
                        lambda: {"Helvetica", "Arial", "DejaVu Sans"})
    monkeypatch.setattr(_rbase, "_draws_small_text", lambda *args: True)
    assert _rbase.resolve_font()[0] == "Helvetica"
    monkeypatch.setattr(_rbase, "_draws_small_text", lambda *args: False)
    assert _rbase.resolve_font()[0] == "Arial"
    with pytest.warns(UserWarning, match="'Arial' is used instead"):
        assert _rbase.resolve_font("Helvetica")[0] == "Arial"


# ----------------------------------------------------------------------
# file names
# ----------------------------------------------------------------------
def test_save_accepts_a_path_object_with_spaces_and_non_ascii_letters(tmp_path):
    folder = tmp_path / "my plots é 日本"
    folder.mkdir()
    out = corrplot(M).save(folder / "corrélation 1.png")
    assert out == str(folder / "corrélation 1.png")
    assert os.listdir(folder) == ["corrélation 1.png"]


@pytest.mark.parametrize("name, format, expected", [
    ("corr.png", None, "corr.png"),
    ("corr", None, "corr.png"),
    ("corr", "svg", "corr.svg"),
    ("corr.png", "svg", "corr.svg"),
    # the text after the last dot is not a file format
    ("alpha_0.05", "png", "alpha_0.05.png"),
    ("plot.v2", "pdf", "plot.v2.pdf"),
    # Linux distinguishes these names, Windows and macOS by default do not
    ("corr.PNG", None, "corr.PNG"),
    ("corr.PNG", "png", "corr.PNG"),
    ("corr", "PDF", "corr.pdf"),
])
def test_save_writes_the_name_that_was_given(name, format, expected, tmp_path):
    out = corrplot(M).save(str(tmp_path / name), format=format, dpi=50)
    assert os.path.basename(out) == expected
    assert os.listdir(tmp_path) == [expected]


def test_utc_name_keeps_a_dot_in_the_name(tmp_path):
    out = corrplot(M).save(str(tmp_path / "alpha_0.05"), format="png",
                           utc_name=True, dpi=50)
    assert os.path.basename(out).startswith("alpha_0.05_20")
    assert out.endswith("Z.png")
