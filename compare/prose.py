"""The text of the comparison document.

Plain technical English: short sentences, one topic for each paragraph,
active voice, and the names of the subject field (corrplot, matrix,
eigenvector, palette, and the parameter names) used as they are.

``compare/vignette.py`` contains the code for each example. This module
contains the words around it, so that a language pass does not touch the code.
"""

TITLE = ("corrplotpy: Visualization of a Correlation Matrix in Python "
         "with a Style Builder")
SUBTITLE = "Introducing corrplotpy __VERSION__ and comparing it with R corrplot 0.95"
AUTHOR = "Rowan R. Terra"

INTRO = [
    "corrplot (Wei & Simko, 2024b) is an R package for displaying a "
    "correlation matrix. corrplot has approximately 50 parameters, seven "
    "symbols, four reordering algorithms, and a significance test in each "
    "cell. "
    "matplotlib and seaborn draw a heatmap of a matrix, but neither library "
    "draws the symbols, computes the orderings, or marks the cells that "
    "fail a test. Two Python implementations have the corrplot name. The "
    "Corrplot class of biokit (Cokelaer, 2021) draws eight symbols and "
    "orders by a SciPy linkage, and the corrplot function of Louridas "
    "(2013) draws ellipses and blanks cells by a p-value threshold. Neither "
    "implementation follows the R argument list or reports agreement with "
    "R output.",

    "Switching an analysis pipeline from R to Python therefore requires writing the "
    "plot again, and the new plot does not have the same formatting. "
    "corrplotpy has a Python function for each function in corrplot 0.95, "
    "with the same argument names and defaults, and output that agrees with "
    "R within the tolerances that the second tab reports. The one change in "
    "syntax is that a dot in an R argument name is replaced with an "
    "underscore in the Python implementation.",
]

ANATOMY = [
    "corrplot() produces one cell for each pair of variables. The symbol in "
    "the cell and the color of the symbol encode the correlation of that "
    "pair. "
    "The figure above numbers each part of one plot, and the key "
    "names the parameter that changes it. This plot uses the hierarchical sequence with "
    "two cluster rectangles, prints the correlation in each cell, and leaves "
    "a cell blank when its p-value is above 0.05.",

    "The method parameter selects one of seven symbols: circle, square, "
    "ellipse, number, shade, color, and pie. The circle and the square "
    "encode the absolute value of the correlation as an area, the ellipse "
    "as a shape, and the number as text. The color fills the cell. The "
    "shade adds white lines to the negative cells, and the pie fills "
    "clockwise for a positive value.",
]

EXAMPLES_TEXT = (
    "These comparisons come from the vignette of the R package. Each panel below "
    "is one group of features. Open a panel to see the Python code, the R "
    "code, and both figures. corrplotpy draws the left figure, and R "
    "corrplot 0.95 draws the right figure."
)

VERIFICATION_TEXT = (
    "Both languages render each figure at the same size, 7 by 7 inches at "
    "100 dpi with a 12 point font, with %(r_version)s and corrplot "
    "%(corrplot)s on %(recorded)s. The comparison script placed the two "
    "plots side by side, added the labels and the divider, and reduced the "
    "combined PNG to a 192-color palette for the page; neither plot was "
    "retouched or rescaled. The table lists each comparison and the agreement or "
    "discrepancy found. The numbers in the table come from files that "
    "the comparison scripts wrote; docs/r_environment.json records the "
    "platform, locale, and BLAS/LAPACK libraries."
)

def verification_table(e: dict) -> list:
    """The verification table, from the recorded comparisons in ``e``."""
    return [
        ("Cell tables", "The names, coordinates, correlations, and p-values "
         "of each drawn cell, for the %(vig_compared)d of the "
         "%(vig_figures)d vignette figures that return one" % e,
         "%(vig_matching)d of %(vig_compared)d agree; largest difference "
         "%(vig_max)s" % e),
        ("Second set of examples", "%(ex_compared)d more calls that the "
         "vignette does not contain" % e,
         "%(ex_matching)d of %(ex_compared)d agree; largest difference "
         "%(ex_max)s" % e),
        ("Correlation tests", "cor_test() compared with R's cor.test() over "
         "%(grid_cases)d cases: sample sizes %(grid_sizes)s, three methods, "
         "three alternatives, exact and asymptotic, with and without ties, "
         "with and without the continuity correction" % e,
         "%(grid_agree)d of %(grid_cases)d agree within %(grid_tol)s; "
         "largest p-value difference %(grid_max_p)s" % e),
        ("Arguments", "The named arguments of the nine R functions, read "
         "with formals(), compared with the Python signatures",
         "%(arguments)d of %(arguments)d present with the same default; "
         "the %(dots)d dots arguments become keywords" % e),
        ("Test suite", "The package compared with stored R output, with no R "
         "installation", "%(tests_passed)d of %(tests)d pass" % e),
        ("Figures without a cell table", "The scripts do not compare the "
         "other %(vig_not_compared)d of the %(vig_figures)d vignette "
         "figures. Six end in a legend, rectangles, or text drawn on an "
         "existing plot and return no table, and the ordering of the other "
         "two comes from the seriation package" % e,
         "%(vig_not_compared)d of %(vig_figures)d, compared by eye only" % e),
    ]


SETUP_TEXT = (
    "Install the package with pip install corrplotpy. Each example below "
    "starts from the code in this block, which imports the function, reads "
    "the mtcars data (Henderson & Velleman, 1981), and calculates the "
    "correlation matrix. The R block "
    "does the same with library() and cor()."
)

SECTION_PROSE = {
    "introduction": [
        "These examples change the symbol and the layout. method selects "
        "the symbol, type selects the full matrix or one triangle, and diag "
        "shows or hides the diagonal.",

        "The pie fills clockwise for a positive value and counterclockwise "
        "for a negative value. The function corrplot_mixed() draws a "
        "different symbol in each half of the matrix.",
    ],

    "reorder": [
        "The order parameter puts the variables in a new sequence, and "
        "corrplot has four: AOE from the angles of the first two "
        "eigenvectors, FPC from the first principal component, hclust from "
        "the leaves of a dendrogram of the distance 1 minus corr, and "
        "alphabet from the names of the variables.",

        "When the order is hclust, the addrect parameter draws rectangles "
        "around the clusters. The hclust_method parameter selects the "
        "linkage. R accepts nine linkage names, of which ward and ward.D "
        "select the same method, and corrplotpy reproduces R's leaf sequence "
        "for all nine linkage names on the test matrices.",

        "The AOE sequence and the FPC sequence depend on the signs of the "
        "eigenvectors, and LAPACK leaves those signs arbitrary. The same "
        "matrix can therefore order in the opposite direction on a computer "
        "with a different LAPACK. corrplotpy takes the signs from LAPACK, as "
        "R does. The parameter eigen_sign = 'max_abs' normalizes the signs "
        "instead, which removes that reversal; a matrix with repeated "
        "eigenvalues can still order differently.",
    ],

    "seriation": [
        "corrplot accepts the matrix in the sequence that the user supplies. The "
        "R vignette uses the seriation package (Hahsler et al., 2008) to "
        "calculate a sequence. The data for these two examples is the Zoo "
        "data set (Forsyth, 1990), which the seriation package contains. "
        "Python reads the data from a CSV file that R wrote.",

        "SciPy has the optimal leaf ordering algorithm. The spectral "
        "algorithm is the Fiedler vector of the Laplacian matrix, which "
        "takes a few lines of code in each language. The other algorithms in "
        "the seriation package have no equivalent in Python.",

        "This documentation compares the cell tables of all the examples, but "
        "not of "
        "these two figures. Their sequence comes from other "
        "software, not from corrplot. The two languages use the same "
        "objective and the same linkage. The sequences agree, but two "
        "adjacent variables can change position when more than one sequence "
        "is optimal.",
    ],

    "rectangles": [
        "The function corrRect() draws rectangles on a plot. The rectangles "
        "are specified as index numbers, as variable names, or as two "
        "corners. corrRect() reads the object that corrplot() returns. The "
        "Python code passes that object as an argument; the R code passes "
        "the object through a pipe.",
    ],

    "color": [
        "COL2() has six diverging palettes. COL1() has ten sequential "
        "palettes. Each function returns n colors. The two charts below show "
        "all the palettes; the function colorlegend() draws them. For all "
        "16 palettes at n = 7 and n = 200, the Python hexadecimal codes agree "
        "with the codes recorded from R, color by color, which the test "
        "suite checks.",

        "The cl_pos parameter moves the color legend. The tl_pos parameter "
        "and the tl_srt parameter move and turn the text labels. The value "
        "'n' removes the legend or the labels.",
    ],

    "noncorr": [
        "The parameter is_corr = False shows a matrix that is not a "
        "correlation matrix. The col_lim parameter sets the interval of the "
        "colors. A matrix with positive values and negative values keeps the "
        "sign of each value. The parameter transKeepSign = False stops this "
        "behavior. When is_corr is True, col_lim changes only the legend.",

        "For a cell that has no number, corrplot draws a label instead of a "
        "symbol. The default label is a question mark, and a label has at "
        "most two characters. A "
        "variable name that starts with a dollar sign is a plotmath "
        "expression in R. corrplotpy translates the expression into "
        "matplotlib mathtext.",
    ],

    "pvalue": [
        "The function cor_mtest() tests each pair of columns and returns "
        "the p-values and the confidence limits. The p_mat parameter passes "
        "the p-values to corrplot. The insig parameter selects what corrplot "
        "does with a cell whose p-value is above the level.",

        "cor_test() follows R's cor.test(). Pearson uses the t statistic and "
        "the Fisher z interval. Kendall uses R's exact distribution below "
        "n = 50 without ties, and R's tie-corrected z statistic otherwise. "
        "Spearman uses exact enumeration through n = 9, the Edgeworth series "
        "of Best and Roberts (1975) for 10 <= n <= 1290, and the t "
        "approximation above "
        "that. Over the recorded grid of cases, the p-values agree with R to "
        "the tolerance in the verification table.",

        "The plotCI parameter shows the confidence interval in each cell. R "
        "finds an argument name from a prefix, but Python does not. The "
        "Python code thus uses the full names plotCI, lowCI_mat, and "
        "uppCI_mat.",
    ],
}

NOTES = {
    "c01": "The two sequences are different, because the two algorithms are "
           "different. This pair compares the rectangles.",
    "v03": "Both languages read the cell table that corrplot() returned "
           "and write the correlations into the cells; the figure is "
           "compared by eye.",
}

DIFFERENCES = [
    "The AOE sequence and the FPC sequence can come out reversed. Both use "
    "the signs of the first two eigenvectors, and LAPACK leaves those signs "
    "arbitrary, so the result depends on the LAPACK build. The parameter "
    "eigen_sign = 'max_abs' normalizes the signs, which removes the "
    "reversal; a matrix with repeated eigenvalues can still order "
    "differently.",

    "corrplotpy translates plotmath, but it does not do all of plotmath. The "
    "translation includes Greek names, subscripts, superscripts, sqrt, frac, "
    "the font functions, and the usual operators. Other expressions stay as "
    "text.",

    "Python has no equivalent of the R dots argument. corrplotpy has a "
    "keyword argument for each parameter. Python also does not complete an "
    "argument name or an argument value from a prefix, where R's match.arg "
    "accepts 'ell' for 'ellipse', so plotC becomes plotCI, lowCI becomes "
    "lowCI_mat, and method = 'ellipse' is spelled out.",

    "corrMatOrder() always returns positions that start at 0. For "
    "order = 'alphabet', R returns names. The alphabetical order follows "
    "Python's string comparison; R's follows the locale.",

    "Text layout depends on the installed fonts. corrplotpy prefers a font "
    "with the metrics of Helvetica, which is what the R device measures "
    "with, and takes the first installed font from Nimbus Sans, Helvetica, "
    "Arial, Liberation Sans, and FreeSans. Without one of those, corrplotpy "
    "falls back to an installed sans-serif font, usually DejaVu Sans, which "
    "is wider, so the space around the labels changes. The comparisons in "
    "this document were rendered with Liberation Sans on both sides.",

    "corrplotpy draws each R pch symbol with the nearest matplotlib marker "
    "and centers text for an adj value other than 0, 0.5, and 1. Both are "
    "close approximations of the R output.",
]

FOOTER = (
    "corrplotpy is a port of corrplot by Taiyun Wei and Viliam Simko "
    "(Wei & Simko, 2024b), and the examples in the second tab come from the "
    "corrplot vignette (Wei & Simko, 2024a). The license is MIT, the same "
    "license as the R package. corrplotpy is not an official part of the R "
    "package. corrplotpy is built on NumPy (Harris et al., 2020), SciPy "
    "(Virtanen et al., 2020), pandas (McKinney, 2010), and matplotlib "
    "(Hunter, 2007), and the comparisons ran in R (R Core Team, 2024). The "
    "ellipse is from Murdoch and Chow (1996), and the pie "
    "and the shade are from Friendly (2002). The palettes are the "
    "ColorBrewer schemes (Harrower & Brewer, 2003). The Kendall statistic "
    "follows Kendall (1938) and the Spearman series Best and Roberts "
    "(1975). Tie corrections follow Hollander and Wolfe (1973), linkages "
    "follow the account of Murtagh and Legendre (2014), and eigenvector "
    "signs follow LAPACK (Anderson et al., 1999). The seriation examples "
    "use the optimal leaf ordering of Bar-Joseph et al. (2001). The example "
    "data is "
    "mtcars (Henderson & Velleman, 1981) from R, and the Zoo data "
    "(Forsyth, 1990) comes from the seriation package. The page format is "
    "the cayman theme from prettydoc (Qiu, 2021), with different colors and "
    "fonts, and the contour image in the page header is drawn with "
    "matplotlib from a seeded random surface. Claude (Anthropic, 2026a, "
    "2026b), in sessions "
    "configured as Opus 5 and Fable 5.1, was used to audit and assist with "
    "the preparation of this package."
)


# ----------------------------------------------------------------------
# "How to use" tab
# ----------------------------------------------------------------------
GUIDE = {
    "lead": [
        "corrplotpy is a Python port of the R package corrplot 0.95 (Wei & "
        "Simko, 2024b) on matplotlib (Hunter, 2007), with the same "
        "functions, argument names, and defaults. "
        "The style builder below writes the Python code or the R code for a "
        "plot, and the sections after the builder cover installation, a "
        "first plot, reasons for the port, and the anatomy of a corrplot. "
        "The second tab shows the same examples in Python and in R.",
    ],

    "install": [
        "corrplotpy requires Python 3.10 or later, and it has four "
        "dependencies: numpy 1.24 or later, scipy 1.10 or later, pandas 2.0 "
        "or later, and matplotlib 3.7 or later. The tests run on Python 3.10 "
        "to 3.14 with the current releases of the dependencies and with "
        "those floors. The command below installs corrplotpy and the "
        "dependencies.",
    ],

    "first": [
        "corrplot() accepts a correlation matrix. A pandas DataFrame keeps the "
        "names of the variables, and corrplot() puts these names on the plot. "
        "The function returns an object, and save() writes the figure to a "
        "file.",
    ],

    "builder": [
        "The controls set the parameters of corrplot(), the preview shows "
        "the result for the mtcars data (Henderson & Velleman, 1981), and "
        "the code under the preview draws that plot. Change the name of the "
        "CSV file, and the code is ready for other data. The type 'mixed' "
        "draws one symbol in the upper triangle and another in the lower "
        "triangle, with corrplot_mixed().",
    ],

    "builder_after": [
        "corrplotpy computed the correlation matrix, p-values, reorderings, "
        "cluster sizes, and palettes that the preview uses. Circle radius, "
        "square side, and pie angle are the values that the package uses. "
        "Pearson, Spearman, and Kendall each produce a different matrix "
        "with different orderings and clusters, so the preview data "
        "includes all three matrices. A test runs the generated code "
        "through the package and checks that the code draws the matrix the "
        "preview shows.",
    ],

    "added": [
        "Nine functions are new in corrplotpy. The style builder generates "
        "the code, and the choice of coefficient in the builder is "
        "described with the builder above. The save() method writes the "
        "figure to a file and accepts a format, a resolution, dimensions, a "
        "transparent background, and a UTC time in the file name. With "
        "utc_name=True the file name is the UTC time to the microsecond; "
        "save() creates the file exclusively and moves to a counter when "
        "the name exists, so the call does not write over an earlier file.",

        "The font_family parameter selects the font. When the requested "
        "font is not installed, corrplotpy substitutes a metric-compatible "
        "font where one exists, Liberation Sans for Arial, Carlito for "
        "Calibri, and Liberation Serif for Times New Roman. The label space "
        "then stays close to the original, although the exact text extent "
        "still depends on the installed font. Without a metric match, "
        "the fallback is the installed sans-serif font, and the layout can "
        "differ from R's. The pointsize parameter sets the base font size, "
        "and tl_cex, number_cex, and cl_cex each scale one group of text.",

        "R rotates the column names with tl.srt and keeps the row names "
        "horizontal. corrplotpy adds tl_srt_row, so the row names can take "
        "a separate angle. The default of 0 degrees reproduces the R "
        "layout.",

        "addCoef_col='auto' selects black or white for each printed number. "
        "The renderer takes the color under the number (the symbol color "
        "when the symbol is wider than the text, the cell background "
        "otherwise), computes the WCAG 2.1 contrast ratio with black and "
        "with white, and selects the higher. A number on a dark "
        "cell is then white, and a number on a pale cell is black. R accepts "
        "one color for all numbers.",

        "With type='upper' or type='lower', R draws no cluster rectangles. "
        "corrplotpy draws the outline of the shown cells of each cluster, a "
        "stepped triangle, when addrect is set with either type. The "
        "function cluster_outline() returns the vertices of one outline. "
        "In corrplot_mixed(), where both triangles are shown, addrect "
        "outlines each cluster once with the rectangle over the whole "
        "block.",

        "The col parameter accepts a matplotlib colormap by name or as an "
        "object, so col='cividis' selects the colormap designed for color "
        "vision deficiency (Nu\u00f1ez et al., 2018), and the style "
        "builder offers viridis, cividis, plasma, and magma. "
        "The colormap is sampled at 200 colors, the length of the default "
        "palette. The ColorBrewer palettes in COL1() and COL2() all have the "
        "colorblind-safe flag in ColorBrewer (Harrower & Brewer, 2003).",

        "With insig='label_sig', R draws the significance marks at the cell "
        "center in one color, over any printed number. corrplotpy moves the "
        "marks up when a number is printed in the cell, and pch_col='auto' "
        "prints each mark in black or white by the same contrast rule as "
        "addCoef_col='auto'.",
    ],

    "params": [
        "corrplot() has approximately 50 parameters. The table lists the "
        "parameters that change the plot the most. A parameter name "
        "is the R name with its dots replaced by underscores.",
    ],

    "recipes": [
        "Each example below is complete code, and the plot beside the code is "
        "what that code drew when this page was built. All of the examples "
        "start from the setup block, in which df is a DataFrame with one "
        "variable in each column and tests is the p-value table for df.",
    ],

    "returns": [
        "corrplot() returns an object with the parts in the table. With "
        "the cell table, code can add text or symbols to the plot after "
        "corrplot() draws the plot.",
    ],
}

PARAM_TABLE = [
    ("method", "'circle'", "The symbol in each cell: 'circle', 'square', "
     "'ellipse', 'number', 'shade', 'color', or 'pie'."),
    ("type", "'full'", "The part of the matrix: 'full', 'upper', or 'lower'."),
    ("order", "'original'", "The sequence of the variables: 'original', "
     "'AOE', 'FPC', 'hclust', or 'alphabet'."),
    ("diag", "True", "Show the diagonal, or hide it with False."),
    ("addrect", "None", "The number of clusters to outline. It needs "
     "order='hclust'."),
    ("col", "None", "The colors, from COL2() for a diverging palette or "
     "COL1() for a sequential palette, or the name of a matplotlib "
     "colormap such as 'viridis'."),
    ("is_corr", "True", "Set is_corr to False for a matrix that is not a "
     "correlation matrix, and set col_lim to the range of the values."),
    ("tl_col, tl_srt, tl_cex", "'red', 90, 1",
     "The color, angle, and size of the text labels. tl_srt turns the "
     "column names."),
    ("tl_pos, tl_srt_row", "None, 0",
     "Where the text labels go, and the angle of the row names. tl_pos of "
     "None selects 'lt' for a full plot, 'td' for an upper plot, and 'ld' for "
     "a lower plot, which puts one group of names on the diagonal. "
     "tl_srt_row is not in R."),
    ("cl_pos, cl_ratio", "None, 0.15",
     "The position and the width of the color legend. 'r' is at the right, "
     "'b' is below, and 'n' removes it."),
    ("addCoef_col, number_cex", "None, 1",
     "The color and the size of the printed correlations. "
     "'auto' is not in R; 'auto' selects black or white for a number, "
     "whichever reads better on the color under it."),
    ("col_lim", "None",
     "The range that the palette covers. The color scale is fixed from -1 "
     "to +1; the scale is not a min-max scale and not a z-score. For a "
     "matrix that is not a correlation matrix, set is_corr=False and set "
     "col_lim."),
    ("p_mat, sig_level, insig", "None, 0.05, 'pch'",
     "The p-values, the level, and what to do with the cells above the "
     "level: 'pch', 'p-value', 'blank', 'n', or 'label_sig'."),
    ("plotCI, lowCI_mat, uppCI_mat", "'n', None, None",
     "Show the confidence interval in each cell as 'rect', 'circle', or "
     "'square'."),
    ("na_label, na_label_col", "'?', 'black'",
     "The label for a cell that has no number, and its color."),
    ("mar, figsize, pointsize", "(0, 0, 0, 0), (7, 7), 12",
     "The margins in lines of text, the figure dimensions in inches, and the "
     "font size."),
]

RECIPE_SETUP = (
    "import pandas as pd\n"
    "from corrplotpy import corrplot, corrplot_mixed, cor_mtest, mtcars\n"
    "\n"
    "df = mtcars()                # or pd.read_csv('my_data.csv')\n"
    "tests = cor_mtest(df, conf_level=0.95)"
)

RECIPES = [
    dict(
        id="clusters",
        title="Cluster the variables and put a rectangle around each cluster",
        code="res = corrplot(df.corr(), order='hclust', addrect=3,\n"
             "               method='color', tl_col='black')\n"
             "res.save('clusters.png', dpi=200)"),
    dict(
        id="significant",
        title="Hide the correlations that fail the significance test",
        code="res = corrplot(df.corr(), p_mat=tests['p'], sig_level=0.05,\n"
             "               insig='blank', addCoef_col='black',\n"
             "               number_cex=0.7, tl_col='black')\n"
             "res.save('significant.png', dpi=200)"),
    dict(
        id="stars",
        title="Put stars on the significant correlations",
        code="res = corrplot(df.corr(), p_mat=tests['p'], method='color',\n"
             "               insig='label_sig', sig_level=[0.001, 0.01, 0.05],\n"
             "               pch_col='white', pch_cex=0.9, tl_col='black')\n"
             "res.save('stars.png', dpi=200)"),
    dict(
        id="mixed",
        title="A different symbol in each half",
        code="res = corrplot_mixed(df.corr(), lower='ellipse', upper='number',\n"
             "                     number_cex=0.7)\n"
             "res.save('mixed.png', dpi=200)"),
    dict(
        id="general",
        title="A matrix that is not a correlation matrix",
        code="from corrplotpy import COL1\n"
             "\n"
             "# the share of cars in each gear count, by cylinder count\n"
             "share = pd.crosstab(df['cyl'], df['gear'], normalize='index') * 100\n"
             "res = corrplot(share.round(0), is_corr=False, col_lim=(0, 100),\n"
             "               method='color', col=COL1('YlGn', 200),\n"
             "               addCoef_col='grey50', tl_col='black')\n"
             "res.save('share.png', dpi=200)"),
    dict(
        id="text",
        title="Add text to the plot after corrplot draws it",
        code="res = corrplot(df.corr(), type='lower', diag=False)\n"
             "cells = res.corrPos                 # one row for each cell\n"
             "res.canvas.text(cells['x'], cells['y'],\n"
             "                cells['corr'].round(2))\n"
             "res.save('with_numbers.png', dpi=200)"),
    dict(
        id="style",
        title="Use the same style for many datasets",
        code="STYLE = dict(method='ellipse', order='hclust', addrect=3,\n"
             "             tl_col='black', cl_ratio=0.2)\n"
             "cars = df.drop(columns='am')       # am is constant in each subset\n"
             "datasets = {'all': cars, 'manual': cars[df['am'] == 1],\n"
             "            'automatic': cars[df['am'] == 0]}\n"
             "\n"
             "for name, frame in datasets.items():\n"
             "    corrplot(frame.corr(), **STYLE).save(name + '.png', dpi=200)"),
]

EXPORT_TABLE = [
    ("format", "'png'", "The file format: 'png', 'svg', 'pdf', or another "
     "format of matplotlib. The extension of the path also sets it, and a "
     "dot elsewhere in the name, as in alpha_0.05, stays in the name."),
    ("dpi", "200", "The dots for each inch. It changes the pixel count of a "
     "PNG. A vector format does not use it."),
    ("size", "None", "The dimensions of the written image in inches as "
     "(width, height); the figure returns to its own size afterwards."),
    ("transparent", "False", "True writes the file with no background, in any "
     "format that stores transparency; False keeps the figure's background."),
    ("utc_name", "False", "True adds the UTC time to the file name, to the "
     "microsecond, in the form corr_20260902T143005.123456Z.png, and adds a "
     "counter if that name is taken."),
]

FONT_TABLE = [
    ("Helvetica", "Nimbus Sans, Arial, Liberation Sans, FreeSans"),
    ("Arial", "Liberation Sans, Arimo, Helvetica, Nimbus Sans"),
    ("Calibri", "Carlito, Liberation Sans"),
    ("Times New Roman", "Liberation Serif, Tinos, Nimbus Roman, FreeSerif"),
    ("Courier New", "Liberation Mono, Cousine, Nimbus Mono PS, FreeMono"),
]

RETURNS_TABLE = [
    ("res.corr", "The matrix in the sequence of the plot, as a DataFrame."),
    ("res.corrPos", "One row for each cell: xName, yName, x, y, corr, and "
     "p.value when the plot has p-values."),
    ("res.arg", "The arguments that corrRect() needs."),
    ("res.fig, res.ax", "The matplotlib figure and axes."),
    ("res.canvas", "The drawing surface, for text and symbols on top of the "
     "plot."),
]

EXPORT_RECIPE = ("res = corrplot(df.corr(), method='ellipse', "
                 "font_family='Times New Roman')\n"
                 "\n"
                 "res.save('figure.png', dpi=300)              # a raster file\n"
                 "res.save('figure.pdf')                       # a vector file\n"
                 "res.save('figure.svg', transparent=True)     # no background\n"
                 "res.save('figure.png', size=(10, 8), utc_name=True)\n"
                 "# figure_20260902T143005.123456Z.png")
