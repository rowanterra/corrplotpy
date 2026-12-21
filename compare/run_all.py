"""Render every example in R and in Python, then stitch the pairs together.

Both sides draw on a 7 by 7 inch canvas at 100 dpi with a 12 point base font,
so the two PNGs are directly comparable pixel for pixel.

Usage
-----
    python compare/run_all.py [--outdir docs/img]

Requires R with corrplot 0.95 installed and on PATH.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from examples import EXAMPLES

R_PREAMBLE = """
suppressMessages(library(corrplot))
data(mtcars)
M <- cor(mtcars)
testRes <- cor.mtest(mtcars, conf.level = 0.95)
set.seed(7)
G <- matrix(round(runif(36, 0, 30), 1), 6, 6)
colnames(G) <- rownames(G) <- paste0('s', 1:6)
Mna <- M
Mna[2, 5] <- Mna[5, 2] <- NA
Mna[3, 8] <- Mna[8, 3] <- NA
"""

PY_PREAMBLE = """
import matplotlib
matplotlib.use('Agg')
import numpy as np
from corrplotpy import (corrplot, corrplot_mixed, cor_mtest, corrMatOrder,
                        corrRect, corrRect_hclust, colorlegend, COL1, COL2,
                        mtcars)
M = mtcars().corr()
testRes = cor_mtest(mtcars(), conf_level=0.95)
G = np.array(G_VALUES).reshape(6, 6)
import pandas as pd
G = pd.DataFrame(G, index=['s%d' % i for i in range(1, 7)],
                 columns=['s%d' % i for i in range(1, 7)])
Mna = M.copy()
Mna.iloc[1, 4] = Mna.iloc[4, 1] = np.nan
Mna.iloc[2, 7] = Mna.iloc[7, 2] = np.nan
"""


def write_r_script(path: str, outdir: str, gvals_path: str) -> None:
    """Emit one R script that renders every example."""
    lines = [R_PREAMBLE,
             "write.csv(as.vector(t(G)), '%s', row.names = FALSE)" % gvals_path]
    for ex in EXAMPLES:
        lines.append(
            "png('%s/%s_r.png', width = 7, height = 7, units = 'in', "
            "res = 100, pointsize = 12)" % (outdir, ex["id"]))
        lines.append("par(xpd = TRUE)")
        lines.append(ex["r"])
        lines.append("dev.off()")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def run_python(outdir: str, gvals) -> None:
    """Render every example with corrplotpy."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    env: dict = {"G_VALUES": gvals}
    exec(compile(PY_PREAMBLE, "<preamble>", "exec"), env)

    for ex in EXAMPLES:
        code = ex["py"]
        if not code.lstrip().startswith(("res", "corrRect")):
            code = "res = " + code if "\n" not in code else code
        local_env = dict(env)
        exec(compile(code, "<example %s>" % ex["id"], "exec"), local_env)
        res = local_env.get("res")
        fig = res.fig if res is not None else plt.gcf()
        fig.savefig("%s/%s_py.png" % (outdir, ex["id"]), dpi=100)
        plt.close(fig)


def compose(outdir: str) -> None:
    """Stitch each pair into one labelled image."""
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()  # type: ignore[assignment]

    for ex in EXAMPLES:
        # Python on the left and R on the right, as in every other pair
        left = Image.open("%s/%s_py.png" % (outdir, ex["id"])).convert("RGB")
        right = Image.open("%s/%s_r.png" % (outdir, ex["id"])).convert("RGB")
        h = max(left.height, right.height)
        band = 38
        canvas = Image.new("RGB", (left.width + right.width + 6, h + band),
                           "white")
        canvas.paste(left, (0, band))
        canvas.paste(right, (left.width + 6, band))
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 8), "Python corrplotpy", fill=(30, 30, 30), font=font)
        draw.text((left.width + 18, 8), "R corrplot 0.95",
                  fill=(30, 30, 30), font=font)
        draw.line([(left.width + 3, band), (left.width + 3, h + band)],
                  fill=(190, 190, 190), width=2)
        canvas.save("%s/%s.png" % (outdir, ex["id"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="docs/img")
    args = ap.parse_args()
    # R reads a backslash in a string as an escape, so the paths that go into
    # the R script have forward slashes on Windows as well
    outdir = os.path.abspath(args.outdir).replace(os.sep, "/")
    os.makedirs(outdir, exist_ok=True)

    rscript = os.path.join(outdir, "_examples.R")
    gvals_path = outdir + "/_g.csv"
    write_r_script(rscript, outdir, gvals_path)
    subprocess.run(["Rscript", rscript], check=True)

    with open(gvals_path, encoding="utf-8") as fh:
        rows = [line.strip() for line in fh.readlines()[1:] if line.strip()]
    gvals = [float(v) for v in rows]

    run_python(outdir, gvals)
    compose(outdir)
    print(json.dumps({"examples": len(EXAMPLES), "outdir": outdir}))


if __name__ == "__main__":
    main()
