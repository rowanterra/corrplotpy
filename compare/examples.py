"""The example set used for the R-versus-Python comparison.

Each entry holds an id, a title, the R call and the Python call. The same
list drives three things: the R renders, the Python renders, and the
side-by-side gallery in the documentation, so the code shown next to a figure
is the code that produced it.
"""

EXAMPLES = [
    dict(
        id="01_circle",
        title="Default circles",
        r="corrplot(M)",
        py="corrplot(M)",
    ),
    dict(
        id="02_square",
        title="Squares",
        r="corrplot(M, method = 'square')",
        py="corrplot(M, method='square')",
    ),
    dict(
        id="03_ellipse",
        title="Ellipses",
        r="corrplot(M, method = 'ellipse')",
        py="corrplot(M, method='ellipse')",
    ),
    dict(
        id="04_number",
        title="Numbers",
        r="corrplot(M, method = 'number')",
        py="corrplot(M, method='number')",
    ),
    dict(
        id="05_shade",
        title="Shading",
        r="corrplot(M, method = 'shade')",
        py="corrplot(M, method='shade')",
    ),
    dict(
        id="06_color",
        title="Solid color",
        r="corrplot(M, method = 'color')",
        py="corrplot(M, method='color')",
    ),
    dict(
        id="07_pie",
        title="Pies",
        r="corrplot(M, method = 'pie')",
        py="corrplot(M, method='pie')",
    ),
    dict(
        id="08_upper_td",
        title="Upper triangle, labels on the diagonal",
        r="corrplot(M, type = 'upper', tl.pos = 'td', method = 'circle', diag = TRUE)",
        py="corrplot(M, type='upper', tl_pos='td', method='circle', diag=True)",
    ),
    dict(
        id="09_lower",
        title="Lower triangle",
        r="corrplot(M, type = 'lower', method = 'ellipse')",
        py="corrplot(M, type='lower', method='ellipse')",
    ),
    dict(
        id="10_hclust_rect",
        title="Clustered order with cluster rectangles",
        r="corrplot(M, order = 'hclust', addrect = 3, method = 'color')",
        py="corrplot(M, order='hclust', addrect=3, method='color')",
    ),
    dict(
        id="11_aoe",
        title="Angular order of eigenvectors",
        r="corrplot(M, order = 'AOE', method = 'square')",
        py="corrplot(M, order='AOE', method='square')",
        note="Eigenvector signs are not fixed by LAPACK, so this order can come out reversed. See the note in the README.",
    ),
    dict(
        id="12_fpc",
        title="First principal component order",
        r="corrplot(M, order = 'FPC', method = 'circle')",
        py="corrplot(M, order='FPC', method='circle')",
        note="Same eigenvector sign caveat as AOE.",
    ),
    dict(
        id="13_coef",
        title="Coefficients on top of color",
        r="corrplot(M, method = 'color', addCoef.col = 'black', number.cex = 0.6, tl.col = 'black')",
        py="corrplot(M, method='color', addCoef_col='black', number_cex=0.6, tl_col='black')",
    ),
    dict(
        id="14_insig_blank",
        title="Insignificant cells left blank",
        r="corrplot(M, p.mat = testRes$p, sig.level = 0.05, insig = 'blank', method = 'circle')",
        py="corrplot(M, p_mat=testRes['p'], sig_level=0.05, insig='blank', method='circle')",
    ),
    dict(
        id="15_insig_pch",
        title="Insignificant cells crossed out",
        r="corrplot(M, p.mat = testRes$p, sig.level = 0.01, insig = 'pch', pch.cex = 1.2)",
        py="corrplot(M, p_mat=testRes['p'], sig_level=0.01, insig='pch', pch_cex=1.2)",
    ),
    dict(
        id="16_label_sig",
        title="Significance stars",
        r="corrplot(M, p.mat = testRes$p, insig = 'label_sig', sig.level = c(0.001, 0.01, 0.05), pch.cex = 0.9, pch.col = 'white', method = 'color')",
        py="corrplot(M, p_mat=testRes['p'], insig='label_sig', sig_level=[0.001, 0.01, 0.05], pch_cex=0.9, pch_col='white', method='color')",
    ),
    dict(
        id="17_mixed",
        title="Mixed methods",
        r="corrplot.mixed(M, lower = 'ellipse', upper = 'number', number.cex = 0.6)",
        py="corrplot_mixed(M, lower='ellipse', upper='number', number_cex=0.6)",
    ),
    dict(
        id="18_ci_rect",
        title="Confidence intervals as bars",
        r="corrplot(M, low = testRes$lowCI, upp = testRes$uppCI, plotCI = 'rect', order = 'original', tl.pos = 'lt')",
        py="corrplot(M, lowCI_mat=testRes['lowCI'], uppCI_mat=testRes['uppCI'], plotCI='rect', order='original', tl_pos='lt')",
    ),
    dict(
        id="19_general_matrix",
        title="A general matrix, sequential palette",
        r="corrplot(G, is.corr = FALSE, method = 'color', col = COL1('YlOrBr', 200), tl.col = 'black')",
        py="corrplot(G, is_corr=False, method='color', col=COL1('YlOrBr', 200), tl_col='black')",
    ),
    dict(
        id="20_na_label",
        title="Missing values",
        r="corrplot(Mna, method = 'circle', na.label = '?', na.label.col = 'grey40')",
        py="corrplot(Mna, method='circle', na_label='?', na_label_col='grey40')",
    ),
    dict(
        id="21_srt_percent",
        title="Rotated labels and percentages",
        r="corrplot(M, method = 'color', tl.srt = 45, tl.col = 'black', addCoef.col = 'grey20', addCoefasPercent = TRUE, number.cex = 0.55)",
        py="corrplot(M, method='color', tl_srt=45, tl_col='black', addCoef_col='grey20', addCoefasPercent=True, number_cex=0.55)",
    ),
    dict(
        id="22_legend_bottom",
        title="Legend below, no diagonal",
        r="corrplot(M, method = 'square', type = 'lower', diag = FALSE, cl.pos = 'b', outline = TRUE)",
        py="corrplot(M, method='square', type='lower', diag=False, cl_pos='b', outline=True)",
    ),
    dict(
        id="23_col2_palette",
        title="A different diverging palette",
        r="corrplot(M, method = 'ellipse', col = COL2('PuOr', 200), tl.col = 'black', cl.ratio = 0.2)",
        py="corrplot(M, method='ellipse', col=COL2('PuOr', 200), tl_col='black', cl_ratio=0.2)",
    ),
    dict(
        id="24_corrrect",
        title="Rectangles by variable name",
        r=("res <- corrplot(M, order = 'hclust', method = 'color', tl.col = 'black')\n"
           "corrRect(res, namesMat = c('cyl', 'disp', 'wt', 'hp'))"),
        py=("res = corrplot(M, order='hclust', method='color', tl_col='black')\n"
            "corrRect(res, namesMat=['cyl', 'disp', 'wt', 'hp'])"),
    ),
]
