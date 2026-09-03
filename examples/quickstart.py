"""Six plots that cover most of what corrplotpy does.

Run from the repository root:

    python examples/quickstart.py

Writes six PNGs into the working directory.
"""

import matplotlib

matplotlib.use("Agg")

from corrplotpy import COL2, cor_mtest, corrplot, corrplot_mixed, corrRect, mtcars

data = mtcars()
M = data.corr()
tests = cor_mtest(data, conf_level=0.95)

# the default plot
corrplot(M).savefig("quickstart_default.png")

# clustered, with rectangles around the three clusters
corrplot(M, order="hclust", addrect=3, method="color",
         tl_col="black").savefig("quickstart_hclust.png")

# coefficients printed on the glyphs
corrplot(M, method="color", addCoef_col="black", number_cex=0.6,
         tl_col="black").savefig("quickstart_coefficients.png")

# insignificant correlations left blank
corrplot(M, p_mat=tests["p"], sig_level=0.05, insig="blank",
         method="circle").savefig("quickstart_significance.png")

# one method per triangle
corrplot_mixed(M, lower="ellipse", upper="number",
               number_cex=0.6).savefig("quickstart_mixed.png")

# a rectangle drawn around a block, addressed by variable name
res = corrplot(M, order="hclust", method="color", col=COL2("PuOr", 200),
               tl_col="black")
corrRect(res, namesMat=["cyl", "disp", "wt", "hp"])
res.savefig("quickstart_rect.png")

print("wrote six PNGs")
