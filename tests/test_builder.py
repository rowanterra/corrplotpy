"""The style builder writes code that the package accepts and that draws
the cells the preview shows.

The generators live in ``compare/builder.js``. This test loads them under
node with the builder's own data file, asks for the Python code of several
control settings, runs that code against mtcars, and compares the drawn
cell table with the matrix the preview would draw for the same settings.
It needs node; without it the test is skipped.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import warnings

import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")

from corrplotpy import mtcars

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDER = os.path.join(ROOT, "compare", "builder.js")
DATA = os.path.join(ROOT, "docs", "builder_data.json")

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not os.path.exists(BUILDER)
    or not os.path.exists(DATA),
    reason="needs node, compare/builder.js and docs/builder_data.json, "
           "which the source distribution does not include")

# Control settings to try, as changes to the builder's defaults.
SETTINGS = [
    {},
    {"method": "color", "type": "lower"},
    {"method": "ellipse", "type": "upper", "order": "AOE"},
    {"order": "hclust", "addrect": 3, "addCoef": True, "coef_col": "auto"},
    {"cor_method": "spearman", "order": "FPC", "palette": "COL2:PuOr"},
    {"cor_method": "kendall", "insig": "blank", "sig_level": 0.05},
    {"method": "square", "diag": False, "tl_srt": 45, "tl_srt_row": 45},
    {"font": "Times New Roman", "format": "svg", "utc": True,
     "transparent": True, "width": 9, "height": 6, "dpi": 120},
    {"title": "Motor Trend cars", "tl_col": "black"},
    {"type": "upper", "order": "hclust", "addrect": 4, "palette": "mpl:cividis"},
    {"type": "mixed", "method": "ellipse", "lower": "number", "addCoef": True,
     "tl_pos": "ld"},
    {"method": "color", "addCoef": True, "coef_col": "auto",
     "insig": "label_sig", "sig_level": 0.05},
    {"reverse": True},
    {"palette": "mpl:viridis", "reverse": True, "method": "square"},
]


def generate(setting: dict, lang: str) -> str:
    # The data file is read by node from its path: the file is larger
    # than a Windows command line allows as an argument.
    script = """
    // with node -e, process.argv[1] is the first argument after the script
    const fs = require("fs");
    global.window = { CORRPLOT_DEMO: JSON.parse(fs.readFileSync(process.argv[1], "utf8")) };
    const b = require(process.argv[2]);
    const st = Object.assign({}, b.defaults, JSON.parse(process.argv[3]));
    process.stdout.write(process.argv[4] === "r" ? b.rCode(st) : b.pythonCode(st));
    """
    out = subprocess.run(["node", "-e", script, DATA, BUILDER,
                          json.dumps(setting), lang],
                         capture_output=True, text=True, check=True,
                         encoding="utf-8")
    return out.stdout


@pytest.mark.parametrize("setting", SETTINGS, ids=[str(s) for s in SETTINGS])
def test_generated_python_runs_and_draws_the_preview(setting, tmp_path):
    code = generate(setting, "python")
    mtcars().to_csv(tmp_path / "my_data.csv", index=False)

    namespace: dict = {}
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec(compile(code, "<builder>", "exec"), namespace)
    finally:
        os.chdir(cwd)
    res = namespace["res"]

    # the file the code says it wrote exists
    written = [p for p in os.listdir(tmp_path) if p.startswith("corrplot")]
    assert written, "the generated code wrote no file"

    # the drawn cells are the preview's matrix, in the preview's order
    with open(DATA, encoding="utf-8") as fh:
        demo = json.load(fh)
    block = demo["methods"][setting.get("cor_method", "pearson")]
    idx = block["orders"][setting.get("order", "original")]
    expected = np.asarray(block["corr"])[np.ix_(idx, idx)]
    got = res.corr.values
    np.testing.assert_allclose(got, expected, atol=1e-9)
    assert [str(c) for c in res.corr.columns] == [demo["names"][i] for i in idx]


def test_generated_r_code_mentions_every_changed_control():
    code = generate({"method": "pie", "type": "upper", "order": "hclust",
                     "addrect": 2, "cl_pos": "n", "utc": True,
                     "insig": "pch"}, "r")
    for piece in ("method = 'pie'", "type = 'upper'", "order = 'hclust'",
                  "addrect = 2", "cl.pos = 'n'", "format(Sys.time()",
                  "cor.mtest", "insig = 'pch'", "dev.off()"):
        assert piece in code, piece


def test_legend_default_follows_corrplot():
    """corrplot puts the legend below a lower plot and to the right
    otherwise; the preview and the generated code both leave it to that
    default."""
    script = """
    const fs = require("fs");
    global.window = { CORRPLOT_DEMO: JSON.parse(fs.readFileSync(process.argv[1], "utf8")) };
    const b = require(process.argv[2]);
    const out = ["full", "upper", "lower"].map(t =>
      b.legendPos(Object.assign({}, b.defaults, { type: t })));
    process.stdout.write(out.join(","));
    """
    out = subprocess.run(["node", "-e", script, DATA, BUILDER],
                         capture_output=True, text=True, check=True,
                         encoding="utf-8").stdout
    assert out == "r,r,b"
    assert "cl_pos" not in generate({"type": "lower"}, "python")
