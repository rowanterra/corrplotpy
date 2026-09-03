"""The corrplot vignette, restated as an R-versus-Python comparison.

The section order and the example set follow "An Introduction to corrplot
Package" by Taiyun Wei and Viliam Simko, the vignette shipped with corrplot
0.95. The R code in each chunk is the vignette's own; the Python code beside
it is the corrplotpy translation. The prose is written for this document.

Each chunk carries an id (used for the rendered file name), the R code and
the Python code. The words around the code are in ``compare/prose.py``.
"""

from typing import Any

# Data that both languages must read from the same file is generated once in R and
# written to CSV, because the vignette does not set a seed.
SETUP_R = """library(corrplot)
data(mtcars)
M <- cor(mtcars)
testRes <- cor.mtest(mtcars, conf.level = 0.95)"""

SETUP_PY = """from corrplotpy import (corrplot, corrplot_mixed, corrMatOrder,
                        corrRect, corrRect_hclust, colorlegend,
                        cor_mtest, COL1, COL2, mtcars)

M = mtcars().corr()
testRes = cor_mtest(mtcars(), conf_level=0.95)"""


SECTIONS: list[dict[str, Any]] = [
    dict(
        id="introduction",
        title="Symbols and layout",
        chunks=[
            dict(id="i01", r="corrplot(M, method = 'number') # colorful number",
                 py="corrplot(M, method='number')  # colorful number"),
            dict(id="i02", r="corrplot(M, method = 'color', order = 'alphabet')",
                 py="corrplot(M, method='color', order='alphabet')"),
            dict(id="i03", r="corrplot(M) # by default, method = 'circle'",
                 py="corrplot(M)  # by default, method='circle'"),
            dict(id="i04", r="corrplot(M, order = 'AOE') # after 'AOE' reorder",
                 py="corrplot(M, order='AOE')  # after 'AOE' reorder"),
            dict(id="i05", r="corrplot(M, method = 'shade', order = 'AOE', diag = FALSE)",
                 py="corrplot(M, method='shade', order='AOE', diag=False)"),
            dict(id="i06",
                 r="corrplot(M, method = 'square', order = 'FPC', type = 'lower', diag = FALSE)",
                 py="corrplot(M, method='square', order='FPC', type='lower', diag=False)"),
            dict(id="i07",
                 r="corrplot(M, method = 'ellipse', order = 'AOE', type = 'upper')",
                 py="corrplot(M, method='ellipse', order='AOE', type='upper')"),
            dict(id="i08", r="corrplot.mixed(M, order = 'AOE')",
                 py="corrplot_mixed(M, order='AOE')"),
            dict(id="i09",
                 r="corrplot.mixed(M, lower = 'shade', upper = 'pie', order = 'hclust')",
                 py="corrplot_mixed(M, lower='shade', upper='pie', order='hclust')"),
        ],
    ),

    dict(
        id="reorder",
        title="Reorder a correlation matrix",
        chunks=[
            dict(id="r01", r="corrplot(M, order = 'hclust', addrect = 2)",
                 py="corrplot(M, order='hclust', addrect=2)"),
            dict(id="r02",
                 r=("corrplot(M, method = 'square', diag = FALSE, order = 'hclust',\n"
                    "         addrect = 3, rect.col = 'blue', rect.lwd = 3, tl.pos = 'd')"),
                 py=("corrplot(M, method='square', diag=False, order='hclust',\n"
                     "         addrect=3, rect_col='blue', rect_lwd=3, tl_pos='d')")),
        ],
    ),

    dict(
        id="seriation",
        title="Sequences from the seriation package",
        chunks=[
            dict(id="s01",
                 r=("# Fast Optimal Leaf Ordering for Hierarchical Clustering\n"
                    "i <- dist2order(Z, 'OLO')\n"
                    "corrplot(Z[i, i], cl.pos = 'n')"),
                 py=("# Fast Optimal Leaf Ordering for Hierarchical Clustering\n"
                     "i = olo_order(Z)\n"
                     "corrplot(Z.iloc[i, i], cl_pos='n')"),
                 parity=False),
            dict(id="s02",
                 r=("# Spectral seriation\n"
                    "i <- dist2order(Z, 'Spectral')\n"
                    "corrplot(Z[i, i], cl.pos = 'n')"),
                 py=("# Spectral seriation\n"
                     "i = spectral_order(Z)\n"
                     "corrplot(Z.iloc[i, i], cl_pos='n')"),
                 parity=False),
        ],
        helpers_r=("dist2order <- function(corr, method, ...) {\n"
                   "  d_corr <- as.dist(1 - corr)\n"
                   "  s <- seriate(d_corr, method = method, ...)\n"
                   "  get_order(s)\n"
                   "}"),
        helpers_py=("def olo_order(corr):\n"
                    "    \"\"\"Optimal leaf ordering, seriation's default linkage.\"\"\"\n"
                    "    d = squareform(1 - np.asarray(corr), checks=False)\n"
                    "    z = linkage(d, method='complete')\n"
                    "    return leaves_list(optimal_leaf_ordering(z, d))\n"
                    "\n"
                    "\n"
                    "def spectral_order(corr):\n"
                    "    \"\"\"Fiedler vector of the similarity graph Laplacian.\"\"\"\n"
                    "    w = np.asarray(corr, dtype=float).copy()\n"
                    "    np.fill_diagonal(w, 0.0)\n"
                    "    w = w - w.min()\n"
                    "    lap = np.diag(w.sum(axis=1)) - w\n"
                    "    _, vecs = np.linalg.eigh(lap)\n"
                    "    return np.argsort(vecs[:, 1])"),
    ),

    dict(
        id="rectangles",
        title="Rectangles on the matrix",
        chunks=[
            dict(id="c01",
                 r=("# Rank-two ellipse seriation, use index parameter\n"
                    "i <- dist2order(Z, 'R2E')\n"
                    "corrplot(Z[i, i], cl.pos = 'n') |> corrRect(c(1, 9, 15))"),
                 py=("# hierarchical order here, R2E has no Python counterpart\n"
                     "i = olo_order(Z)\n"
                     "corrRect(corrplot(Z.iloc[i, i], cl_pos='n'), index=[1, 9, 15])")),
            dict(id="c02",
                 r=("corrplot(Z, order = 'AOE') |>\n"
                    "  corrRect(name = c('tail', 'airborne', 'venomous', 'predator'))"),
                 py=("corrRect(corrplot(Z, order='AOE'),\n"
                     "         name=['tail', 'airborne', 'venomous', 'predator'])")),
            dict(id="c03",
                 r=("r <- rbind(c('eggs', 'catsize', 'airborne', 'milk'),\n"
                    "           c('catsize', 'eggs', 'milk', 'airborne'))\n"
                    "corrplot(Z, order = 'hclust') |> corrRect(namesMat = r)"),
                 py=("r = [['eggs', 'catsize', 'airborne', 'milk'],\n"
                     "     ['catsize', 'eggs', 'milk', 'airborne']]\n"
                     "corrRect(corrplot(Z, order='hclust'), namesMat=r)")),
        ],
    ),

    dict(
        id="color",
        title="Change color spectra, color-legend and text-legend",
        chunks=[
            dict(id="p01",
                 r=("## diverging colors\n"
                    "plot.new()\n"
                    "par(mar = c(0, 0, 0, 0) + 0.1)\n"
                    "plot.window(xlim = c(-0.2, 1.1), ylim = c(0, 1), xaxs = 'i', yaxs = 'i')\n"
                    "col <- c('RdBu', 'BrBG', 'PiYG', 'PRGn', 'PuOr', 'RdYlBu')\n"
                    "for (i in 1:length(col)) {\n"
                    "  colorlegend(COL2(col[i]), -10:10/10, align = 'l', cex = 0.8, xlim = c(0, 1),\n"
                    "              ylim = c(i/length(col)-0.1, i/length(col)), vertical = FALSE)\n"
                    "  text(-0.01, i/length(col)-0.02, col[i], adj = 0.5, pos = 2, cex = 0.8)\n"
                    "}"),
                 py=("## diverging colors\n"
                     "fig, ax = new_canvas(xlim=(-0.2, 1.1), ylim=(0, 1))\n"
                     "col = ['RdBu', 'BrBG', 'PiYG', 'PRGn', 'PuOr', 'RdYlBu']\n"
                     "for i in range(1, len(col) + 1):\n"
                     "    colorlegend(COL2(col[i-1]), np.arange(-10, 11)/10, align='l',\n"
                     "                cex=0.8, xlim=(0, 1),\n"
                     "                ylim=(i/len(col)-0.1, i/len(col)), vertical=False, ax=ax)\n"
                     "    RCanvas(ax).text(-0.01, i/len(col)-0.02, col[i-1], pos=2, cex=0.8)"),
                 size=(8, 6)),
            dict(id="p02",
                 r=("## sequential colors\n"
                    "plot.new()\n"
                    "par(mar = c(0, 0, 0, 0) + 0.1)\n"
                    "plot.window(xlim = c(-0.2, 1.1), ylim = c(0, 1), xaxs = 'i', yaxs = 'i')\n"
                    "col <- c('Oranges', 'Purples', 'Reds', 'Blues', 'Greens', 'Greys',\n"
                    "         'OrRd', 'YlOrRd', 'YlOrBr', 'YlGn')\n"
                    "for (i in 1:length(col)) {\n"
                    "  colorlegend(COL1(col[i]), 0:10, align = 'l', cex = 0.8, xlim = c(0, 1),\n"
                    "              ylim = c(i/length(col)-0.1, i/length(col)), vertical = FALSE)\n"
                    "  text(-0.01, i/length(col)-0.02, col[i], adj = 0.5, pos = 2)\n"
                    "}"),
                 py=("## sequential colors\n"
                     "fig, ax = new_canvas(xlim=(-0.2, 1.1), ylim=(0, 1))\n"
                     "col = ['Oranges', 'Purples', 'Reds', 'Blues', 'Greens', 'Greys',\n"
                     "       'OrRd', 'YlOrRd', 'YlOrBr', 'YlGn']\n"
                     "for i in range(1, len(col) + 1):\n"
                     "    colorlegend(COL1(col[i-1]), np.arange(0, 11), align='l',\n"
                     "                cex=0.8, xlim=(0, 1),\n"
                     "                ylim=(i/len(col)-0.1, i/len(col)), vertical=False, ax=ax)\n"
                     "    RCanvas(ax).text(-0.01, i/len(col)-0.02, col[i-1], pos=2)"),
                 size=(8, 6)),
            dict(id="p03", r="corrplot(M, order = 'AOE', col = COL2('RdBu', 10))",
                 py="corrplot(M, order='AOE', col=COL2('RdBu', 10))"),
            dict(id="p04",
                 r=("corrplot(M, order = 'AOE', addCoef.col = 'black', tl.pos = 'd',\n"
                    "         cl.pos = 'n', col = COL2('PiYG'))"),
                 py=("corrplot(M, order='AOE', addCoef_col='black', tl_pos='d',\n"
                     "         cl_pos='n', col=COL2('PiYG'))")),
            dict(id="p05",
                 r=("corrplot(M, method = 'square', order = 'AOE', addCoef.col = 'black',\n"
                    "         tl.pos = 'd', cl.pos = 'n', col = COL2('BrBG'))"),
                 py=("corrplot(M, method='square', order='AOE', addCoef_col='black',\n"
                     "         tl_pos='d', cl_pos='n', col=COL2('BrBG'))")),
            dict(id="p06",
                 r=("## bottom color legend, diagonal text legend, rotate text label\n"
                    "corrplot(M, order = 'AOE', cl.pos = 'b', tl.pos = 'd',\n"
                    "         col = COL2('PRGn'), diag = FALSE)"),
                 py=("## bottom color legend, diagonal text legend, rotate text label\n"
                     "corrplot(M, order='AOE', cl_pos='b', tl_pos='d',\n"
                     "         col=COL2('PRGn'), diag=False)")),
            dict(id="p07",
                 r=("## text labels rotated 45 degrees, wider color legend\n"
                    "corrplot(M, type = 'lower', order = 'hclust', tl.col = 'black',\n"
                    "         cl.ratio = 0.2, tl.srt = 45, col = COL2('PuOr', 10))"),
                 py=("## text labels rotated 45 degrees, wider color legend\n"
                     "corrplot(M, type='lower', order='hclust', tl_col='black',\n"
                     "         cl_ratio=0.2, tl_srt=45, col=COL2('PuOr', 10))")),
            dict(id="p08",
                 r=("## remove color legend, text legend and principal diagonal glyph\n"
                    "corrplot(M, order = 'AOE', cl.pos = 'n', tl.pos = 'n',\n"
                    "         col = c('white', 'black'), bg = 'gold2')"),
                 py=("## remove color legend, text legend and principal diagonal glyph\n"
                     "corrplot(M, order='AOE', cl_pos='n', tl_pos='n',\n"
                     "         col=['white', 'black'], bg='gold2')")),
        ],
    ),

    dict(
        id="noncorr",
        title="Visualize non-correlation matrix, NA value and math label",
        chunks=[
            dict(id="n01",
                 r=("## matrix in [20, 26], grid.col\n"
                    "corrplot(N1, is.corr = FALSE, col.lim = c(20, 30), method = 'color',\n"
                    "         tl.pos = 'n', col = COL1('YlGn'), cl.pos = 'b',\n"
                    "         addgrid.col = 'white', addCoef.col = 'grey50')"),
                 py=("## matrix in [20, 26], grid color\n"
                     "corrplot(N1, is_corr=False, col_lim=(20, 30), method='color',\n"
                     "         tl_pos='n', col=COL1('YlGn'), cl_pos='b',\n"
                     "         addgrid_col='white', addCoef_col='grey50')")),
            dict(id="n02",
                 r=("## using sequential colors, transKeepSign = FALSE\n"
                    "corrplot(N2, is.corr = FALSE, transKeepSign = FALSE, method = 'color',\n"
                    "         col.lim = c(-15, 10), tl.pos = 'n', col = COL1('YlGn'),\n"
                    "         cl.pos = 'b', addCoef.col = 'grey50')"),
                 py=("## using sequential colors, transKeepSign = False\n"
                     "corrplot(N2, is_corr=False, transKeepSign=False, method='color',\n"
                     "         col_lim=(-15, 10), tl_pos='n', col=COL1('YlGn'),\n"
                     "         cl_pos='b', addCoef_col='grey50')")),
            dict(id="n03",
                 r=("## using diverging colors, transKeepSign = TRUE (default)\n"
                    "corrplot(N2, is.corr = FALSE, col.lim = c(-15, 10),\n"
                    "         tl.pos = 'n', col = COL2('PiYG'), cl.pos = 'b',\n"
                    "         addCoef.col = 'grey50')"),
                 py=("## using diverging colors, transKeepSign = True (default)\n"
                     "corrplot(N2, is_corr=False, col_lim=(-15, 10),\n"
                     "         tl_pos='n', col=COL2('PiYG'), cl_pos='b',\n"
                     "         addCoef_col='grey50')")),
            dict(id="n04",
                 r=("corrplot(N2, is.corr = FALSE, method = 'color', col.lim = c(-15, 10),\n"
                    "         tl.pos = 'n', col = COL2('PiYG'), cl.pos = 'b',\n"
                    "         addCoef.col = 'grey50')"),
                 py=("corrplot(N2, is_corr=False, method='color', col_lim=(-15, 10),\n"
                     "         tl_pos='n', col=COL2('PiYG'), cl_pos='b',\n"
                     "         addCoef_col='grey50')")),
            dict(id="n05", r="corrplot(M/2)", py="corrplot(M/2)"),
            dict(id="n06", r="corrplot(M/2, col.lim = c(-0.5, 0.5))",
                 py="corrplot(M/2, col_lim=(-0.5, 0.5))"),
            dict(id="n07",
                 r=("M2 <- M\n"
                    "diag(M2) <- NA\n"
                    "colnames(M2) <- rep(c('$alpha+beta', '$alpha[0]', '$alpha[beta]'),\n"
                    "                    c(4, 4, 3))\n"
                    "rownames(M2) <- rep(c('$Sigma[i]^n', '$sigma', '$alpha[0]^100',\n"
                    "                      '$alpha[beta]'), c(2, 4, 2, 3))\n"
                    "corrplot(10*abs(M2), is.corr = FALSE, col.lim = c(0, 10), tl.cex = 1.5)"),
                 py=("M2 = M.copy()\n"
                     "values = M2.values.copy()\n"
                     "np.fill_diagonal(values, np.nan)\n"
                     "M2 = pd.DataFrame(\n"
                     "    10 * np.abs(values),\n"
                     "    index=['$Sigma[i]^n']*2 + ['$sigma']*4 + ['$alpha[0]^100']*2\n"
                     "          + ['$alpha[beta]']*3,\n"
                     "    columns=['$alpha+beta']*4 + ['$alpha[0]']*4 + ['$alpha[beta]']*3)\n"
                     "corrplot(M2, is_corr=False, col_lim=(0, 10), tl_cex=1.5)")),
        ],
    ),

    dict(
        id="pvalue",
        title="Visualize p-value and confidence interval",
        chunks=[
            dict(id="v01",
                 r=("## specialized the insignificant value according to the significant level\n"
                    "corrplot(M, p.mat = testRes$p, sig.level = 0.10, order = 'hclust',\n"
                    "         addrect = 2)"),
                 py=("## mark the insignificant values at the chosen level\n"
                     "corrplot(M, p_mat=testRes['p'], sig_level=0.10, order='hclust',\n"
                     "         addrect=2)")),
            dict(id="v02",
                 r=("## leave blank on non-significant coefficient\n"
                    "## add significant correlation coefficients\n"
                    "corrplot(M, p.mat = testRes$p, method = 'circle', type = 'lower',\n"
                    "         insig = 'blank', addCoef.col = 'black', number.cex = 0.8,\n"
                    "         order = 'AOE', diag = FALSE)"),
                 py=("## leave blank on non-significant coefficient\n"
                     "## add significant correlation coefficients\n"
                     "corrplot(M, p_mat=testRes['p'], method='circle', type='lower',\n"
                     "         insig='blank', addCoef_col='black', number_cex=0.8,\n"
                     "         order='AOE', diag=False)")),
            dict(id="v03",
                 r=("## leave blank on non-significant coefficient\n"
                    "## add all correlation coefficients\n"
                    "corrplot(M, p.mat = testRes$p, method = 'circle', type = 'lower',\n"
                    "         insig = 'blank', order = 'AOE', diag = FALSE)$corrPos -> p1\n"
                    "text(p1$x, p1$y, round(p1$corr, 2))"),
                 py=("## leave blank on non-significant coefficient\n"
                     "## add all correlation coefficients\n"
                     "res = corrplot(M, p_mat=testRes['p'], method='circle', type='lower',\n"
                     "               insig='blank', order='AOE', diag=False)\n"
                     "p1 = res.corrPos\n"
                     "res.canvas.text(p1['x'], p1['y'], p1['corr'].round(2))")),
            dict(id="v04",
                 r=("## add p-values on no significant coefficients\n"
                    "corrplot(M, p.mat = testRes$p, insig = 'p-value')"),
                 py=("## add p-values on no significant coefficients\n"
                     "corrplot(M, p_mat=testRes['p'], insig='p-value')")),
            dict(id="v05",
                 r=("## add all p-values\n"
                    "corrplot(M, p.mat = testRes$p, insig = 'p-value', sig.level = -1)"),
                 py=("## add all p-values\n"
                     "corrplot(M, p_mat=testRes['p'], insig='p-value', sig_level=-1)")),
            dict(id="v06",
                 r=("## add significant level stars\n"
                    "corrplot(M, p.mat = testRes$p, method = 'color', diag = FALSE,\n"
                    "         type = 'upper', sig.level = c(0.001, 0.01, 0.05),\n"
                    "         pch.cex = 0.9, insig = 'label_sig', pch.col = 'grey20',\n"
                    "         order = 'AOE')"),
                 py=("## add significant level stars\n"
                     "corrplot(M, p_mat=testRes['p'], method='color', diag=False,\n"
                     "         type='upper', sig_level=[0.001, 0.01, 0.05],\n"
                     "         pch_cex=0.9, insig='label_sig', pch_col='grey20',\n"
                     "         order='AOE')")),
            dict(id="v07",
                 r=("## add significant level stars and cluster rectangles\n"
                    "corrplot(M, p.mat = testRes$p, tl.pos = 'd', order = 'hclust',\n"
                    "         addrect = 2, insig = 'label_sig',\n"
                    "         sig.level = c(0.001, 0.01, 0.05), pch.cex = 0.9,\n"
                    "         pch.col = 'grey20')"),
                 py=("## add significant level stars and cluster rectangles\n"
                     "corrplot(M, p_mat=testRes['p'], tl_pos='d', order='hclust',\n"
                     "         addrect=2, insig='label_sig',\n"
                     "         sig_level=[0.001, 0.01, 0.05], pch_cex=0.9,\n"
                     "         pch_col='grey20')")),
            dict(id="v08",
                 r=("# Visualize confidence interval\n"
                    "corrplot(M, lowCI = testRes$lowCI, uppCI = testRes$uppCI,\n"
                    "         order = 'hclust', tl.pos = 'd', rect.col = 'navy',\n"
                    "         plotC = 'rect', cl.pos = 'n')"),
                 py=("# Visualize confidence interval\n"
                     "corrplot(M, lowCI_mat=testRes['lowCI'], uppCI_mat=testRes['uppCI'],\n"
                     "         order='hclust', tl_pos='d', rect_col='navy',\n"
                     "         plotCI='rect', cl_pos='n')")),
            dict(id="v09",
                 r=("# Visualize confidence interval and cross the significant coefficients\n"
                    "corrplot(M, p.mat = testRes$p, lowCI = testRes$lowCI,\n"
                    "         uppCI = testRes$uppCI, addrect = 3, rect.col = 'navy',\n"
                    "         plotC = 'rect', cl.pos = 'n')"),
                 py=("# Visualize confidence interval and cross the significant coefficients\n"
                     "corrplot(M, p_mat=testRes['p'], lowCI_mat=testRes['lowCI'],\n"
                     "         uppCI_mat=testRes['uppCI'], addrect=3, rect_col='navy',\n"
                     "         plotCI='rect', cl_pos='n')")),
        ],
    ),
]


def all_chunks():
    """Every chunk, tagged with the section it belongs to."""
    for section in SECTIONS:
        for chunk in section["chunks"]:
            yield section, chunk
