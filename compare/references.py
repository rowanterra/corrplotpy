"""The reference list for the comparison document, in APA 7 form.

Each entry contains the sentence in the document that cites it, the full
reference, how it was verified, and what the verification found. The audit
workbook in ``docs/citation_audit.xlsx`` is built from this list by
``compare/make_citation_audit.py``.

Verification sources, in order of preference:

* the primary object itself (an R package DESCRIPTION, an R help page, a
  source file in this repository);
* the publisher's record for the article;
* an indexing service that shows volume, issue and page range.

Each entry names the source that was read. An entry that could not be
verified carries the status "UNVERIFIED".
"""

REFERENCES = [
    dict(
        key="wei2024",
        marker="Wei & Simko, 2024b",
        apa="Wei, T., & Simko, V. (2024b). R package 'corrplot': Visualization "
            "of a correlation matrix (Version 0.95) [Computer software]. "
            "https://github.com/taiyun/corrplot",
        kind="Software",
        open_access="Yes",
        location="corrplot 0.95 DESCRIPTION (Version: 0.95, Date: 2024-10-14); "
                 "citation(\"corrplot\") in R 4.3.3",
        quote="Wei T, Simko V (2024). _R package 'corrplot': Visualization of "
              "a Correlation Matrix_. (Version 0.95), "
              "<https://github.com/taiyun/corrplot>.",
        verified="Verified",
        notes="Taken from the package itself, which is the citation the "
              "authors publish.",
        sentence="corrplotpy is a port of corrplot by Taiyun Wei and Viliam "
                 "Simko (Wei & Simko, 2024b).",
    ),
    dict(
        key="wei2024vignette",
        marker="Wei & Simko, 2024a",
        apa="Wei, T., & Simko, V. (2024a). An introduction to corrplot package "
            "[Package vignette]. In R package 'corrplot' (Version 0.95). "
            "https://cran.r-project.org/web/packages/corrplot/vignettes/"
            "corrplot-intro.html",
        kind="Software documentation",
        open_access="Yes",
        location="corrplot_0.95.tar.gz, vignettes/corrplot-intro.Rmd",
        quote="title: 'An Introduction to corrplot Package' / author: 'Taiyun "
              "Wei, Viliam Simko'",
        verified="Verified",
        notes="The section sequence and the R code of this document come from "
              "this vignette.",
        sentence="The examples in the second tab come from the corrplot "
                 "vignette (Wei & Simko, 2024a).",
    ),
    dict(
        key="murdoch1996",
        marker="Murdoch & Chow, 1996",
        apa="Murdoch, D. J., & Chow, E. D. (1996). A graphical display of "
            "large correlation matrices. The American Statistician, 50(2), "
            "178-180. https://doi.org/10.1080/00031305.1996.10474371",
        kind="Journal article",
        open_access="No",
        location="Taylor & Francis record: The American Statistician, Vol. 50, "
                 "No. 2; corrplot vignette reference list",
        quote="D.J. Murdoch, E.D. Chow (1996). A graphical display of large "
              "correlation matrices. The American Statistician, 50, 178--180.",
        verified="Verified",
        notes="Volume, issue and pages from the publisher record. The corrplot "
              "vignette gives the same volume and pages.",
        sentence="The ellipse symbol comes from Murdoch and Chow (1996).",
    ),
    dict(
        key="friendly2002",
        marker="Friendly, 2002",
        apa="Friendly, M. (2002). Corrgrams: Exploratory displays for "
            "correlation matrices. The American Statistician, 56(4), 316-324. "
            "https://doi.org/10.1198/000313002533",
        kind="Journal article",
        open_access="No",
        location="Taylor & Francis record: The American Statistician, Vol. 56, "
                 "No. 4; RePEc record v56 y2002 p316-324; corrplot vignette "
                 "reference list",
        quote="Michael Friendly (2002). Corrgrams: Exploratory displays for "
              "correlation matrices. The American Statistician, 56, 316--324.",
        verified="Verified",
        notes="The author keeps a copy of the accepted manuscript at "
              "datavis.ca.",
        sentence="The pie symbol and the shade symbol come from Friendly "
                 "(2002).",
    ),
    dict(
        key="best1975",
        marker="Best & Roberts, 1975",
        apa="Best, D. J., & Roberts, D. E. (1975). Algorithm AS 89: The upper "
            "tail probabilities of Spearman's rho. Journal of the Royal "
            "Statistical Society. Series C (Applied Statistics), 24(3), "
            "377-379. https://doi.org/10.2307/2347111",
        kind="Journal article",
        open_access="No",
        location="R 4.3.3 help page for cor.test (stats package, cor.test.Rd, "
                 "references section); Oxford Academic record 24(3), 377",
        quote="D. J. Best & D. E. Roberts (1975). Algorithm AS 89: The Upper "
              "Tail Probabilities of Spearman's rho. Applied Statistics, 24, "
              "377--379. doi:10.2307/2347111",
        verified="Verified",
        notes="R cites this algorithm for the Edgeworth series approximation "
              "of the Spearman p-value at 10 <= n <= 1290, not for an exact "
              "value; corrplotpy uses the same series.",
        sentence="Spearman uses exact enumeration through n = 9, the "
                 "Edgeworth series of Best and Roberts (1975) for 10 <= n "
                 "<= 1290, and the t approximation above that.",
    ),
    dict(
        key="kendall1938",
        marker="Kendall, 1938",
        apa="Kendall, M. G. (1938). A new measure of rank correlation. "
            "Biometrika, 30(1-2), 81-93. "
            "https://doi.org/10.1093/biomet/30.1-2.81",
        kind="Journal article",
        open_access="No",
        location="Oxford Academic record: Biometrika, Vol. 30, Issue 1-2, "
                 "page 81",
        quote="NEW MEASURE OF RANK CORRELATION | Biometrika | Volume 30, "
              "Issue 1-2, page 81",
        verified="Verified",
        notes="The exact distribution in corrplotpy counts inversions, which "
              "is the distribution of this statistic.",
        sentence="Kendall uses the exact distribution of the statistic of "
                 "Kendall (1938).",
    ),
    dict(
        key="hollander1973",
        marker="Hollander & Wolfe, 1973",
        apa="Hollander, M., & Wolfe, D. A. (1973). Nonparametric statistical "
            "methods. John Wiley & Sons.",
        kind="Book",
        open_access="No",
        location="R 4.3.3 help page for cor.test (stats package, cor.test.Rd, "
                 "references section)",
        quote="Myles Hollander & Douglas A. Wolfe (1973), Nonparametric "
              "Statistical Methods. New York: John Wiley & Sons. Pages "
              "185--194 (Kendall and Spearman tests).",
        verified="Verified",
        notes="R gives this book for the Kendall test and the Spearman test.",
        sentence="R gives Hollander and Wolfe (1973) for the two rank tests.",
    ),
    dict(
        key="murtagh2014",
        marker="Murtagh & Legendre, 2014",
        apa="Murtagh, F., & Legendre, P. (2014). Ward's hierarchical "
            "agglomerative clustering method: Which algorithms implement "
            "Ward's criterion? Journal of Classification, 31(3), 274-295. "
            "https://doi.org/10.1007/s00357-014-9161-z",
        kind="Journal article",
        open_access="Yes (author copy)",
        location="Springer record: Journal of Classification, Vol. 31, No. 3, "
                 "274-295; author copy at numericalecology.com",
        quote="Ward's Hierarchical Agglomerative Clustering Method: Which "
              "Algorithms Implement Ward's Criterion? Journal of "
              "Classification: Vol 31, No 3",
        verified="Verified",
        notes="This paper is the source of the ward.D and ward.D2 difference "
              "that corrplotpy corrects for.",
        sentence="R has two Ward linkages, and they are not the same "
                 "(Murtagh & Legendre, 2014).",
    ),
    dict(
        key="barjoseph2001",
        marker="Bar-Joseph et al., 2001",
        apa="Bar-Joseph, Z., Gifford, D. K., & Jaakkola, T. S. (2001). Fast "
            "optimal leaf ordering for hierarchical clustering. "
            "Bioinformatics, 17(Suppl. 1), S22-S29. "
            "https://doi.org/10.1093/bioinformatics/17.suppl_1.S22",
        kind="Journal article",
        open_access="Yes",
        location="Oxford Academic record: Bioinformatics, Vol. 17, Suppl. 1, "
                 "S22; author copy at groups.csail.mit.edu",
        quote="Fast optimal leaf ordering for hierarchical clustering | "
              "Bioinformatics | Volume 17, Issue suppl_1, S22",
        verified="Verified",
        notes="SciPy and the seriation package both implement this algorithm.",
        sentence="The optimal leaf ordering algorithm is from Bar-Joseph, "
                 "Gifford and Jaakkola (2001).",
    ),
    dict(
        key="hahsler2008",
        marker="Hahsler et al., 2008",
        apa="Hahsler, M., Hornik, K., & Buchta, C. (2008). Getting things in "
            "order: An introduction to the R package seriation. Journal of "
            "Statistical Software, 25(3), 1-34. "
            "https://doi.org/10.18637/jss.v025.i03",
        kind="Journal article",
        open_access="Yes",
        location="citation(\"seriation\") in R 4.3.3 with seriation 1.5.8; "
                 "corrplot vignette reference list",
        quote="Hahsler M, Hornik K, Buchta C (2008). \"Getting things in "
              "order: An introduction to the R package seriation.\" Journal "
              "of Statistical Software, 25(3), 1-34. "
              "doi:10.18637/jss.v025.i03",
        verified="Verified",
        notes="The package documentation cites this source.",
        sentence="The R vignette uses the seriation package (Hahsler et al., "
                 "2008).",
    ),
    dict(
        key="rcore2024",
        marker="R Core Team, 2024",
        apa="R Core Team. (2024). R: A language and environment for "
            "statistical computing (Version 4.3.3) [Computer software]. R "
            "Foundation for Statistical Computing. https://www.R-project.org/",
        kind="Software",
        open_access="Yes",
        location="citation() in R 4.3.3; R.version.string gives "
                 "\"R version 4.3.3 (2024-02-29)\"",
        quote="R Core Team (2024). _R: A Language and Environment for "
              "Statistical Computing_. R Foundation for Statistical "
              "Computing, Vienna, Austria.",
        verified="Verified",
        notes="This is the R that drew the right-hand figure of each pair "
              "in this document; corrplotpy drew the left-hand figure.",
        sentence="The comparisons ran in R (R Core Team, 2024).",
    ),
    dict(
        key="anderson1999",
        marker="Anderson et al., 1999",
        apa="Anderson, E., Bai, Z., Bischof, C., Blackford, S., Demmel, J., "
            "Dongarra, J., Du Croz, J., Greenbaum, A., Hammarling, S., "
            "McKenney, A., & Sorensen, D. (1999). LAPACK users' guide "
            "(3rd ed.). Society for Industrial and Applied Mathematics. "
            "https://netlib.org/lapack/lug/lapack_lug.html",
        kind="Book",
        open_access="Yes",
        location="R 4.3.3 help page for eigen (base package, eigen.Rd, "
                 "references section)",
        quote="Anderson. E. and ten others (1999) LAPACK Users' Guide. Third "
              "Edition. SIAM. Available on-line at "
              "https://netlib.org/lapack/lug/lapack_lug.html",
        verified="Verified",
        notes="R gives \"E. Anderson and ten others\". The eleven names in "
              "the reference here are the authors on the title page of the "
              "guide at the URL that R gives.",
        sentence="LAPACK does not set the sign of an eigenvector "
                 "(Anderson et al., 1999).",
    ),
    dict(
        key="harrower2003",
        marker="Harrower & Brewer, 2003",
        apa="Harrower, M., & Brewer, C. A. (2003). ColorBrewer.org: An online "
            "tool for selecting colour schemes for maps. The Cartographic "
            "Journal, 40(1), 27-37. "
            "https://doi.org/10.1179/000870403235002042",
        kind="Journal article",
        open_access="No",
        location="Penn State research record: Cartographic Journal, Vol. 40, "
                 "Issue 1, pages 27-37",
        quote="Authors: Mark Harrower and Cynthia Ann Brewer; Journal: "
              "Cartographic Journal; Volume 40; Issue 1; Pages 27-37; DOI: "
              "10.1179/000870403235002042",
        verified="Verified",
        notes="The anchor colors of COL1 and COL2 in corrplot are the "
              "ColorBrewer schemes. This was confirmed by comparison of the "
              "color codes with the published schemes.",
        sentence="The palette anchor colors are the ColorBrewer schemes "
                 "(Harrower & Brewer, 2003).",
    ),
    dict(
        key="nunez2018",
        marker="Nu\u00f1ez et al., 2018",
        apa="Nu\u00f1ez, J. R., Anderton, C. R., & Renslow, R. S. (2018). "
            "Optimizing colormaps with consideration for color vision "
            "deficiency to enable accurate interpretation of scientific "
            "data. PLOS ONE, 13(7), Article e0199239. "
            "https://doi.org/10.1371/journal.pone.0199239",
        kind="Journal article",
        open_access="Yes",
        location="PubMed Central, PMC6070163, abstract",
        quote="Here, we present an example CVD-optimized colormap created "
              "with this module that is optimized for viewing by those "
              "without a CVD as well as those with red-green colorblindness.",
        verified="Verified",
        notes="The paper introduces the cividis colormap, which matplotlib "
              "ships. The style builder offers viridis, cividis, plasma, "
              "and magma as palettes, and corrplot(col='cividis') takes a "
              "colormap by name.",
        sentence="Every ColorBrewer palette that corrplot ships has the "
                 "colorblind-safe flag in ColorBrewer, and cividis was "
                 "designed for color vision deficiency (Nu\u00f1ez et al., "
                 "2018).",
    ),
    dict(
        key="hunter2007",
        marker="Hunter, 2007",
        apa="Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. "
            "Computing in Science & Engineering, 9(3), 90-95. "
            "https://doi.org/10.1109/MCSE.2007.55",
        kind="Journal article",
        open_access="No",
        location="IEEE and ACM records: Computing in Science and Engineering, "
                 "Vol. 9, No. 3; the citation page of the matplotlib project",
        quote="Matplotlib: A 2D Graphics Environment: Computing in Science "
              "and Engineering: Vol 9, No 3",
        verified="Verified",
        notes="corrplotpy makes each figure with matplotlib.",
        sentence="corrplotpy makes each figure with matplotlib (Hunter, "
                 "2007).",
    ),
    dict(
        key="virtanen2020",
        marker="Virtanen et al., 2020",
        apa="Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., "
            "Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., "
            "Weckesser, W., Bright, J., van der Walt, S. J., Brett, M., "
            "Wilson, J., Millman, K. J., Mayorov, N., Nelson, A. R. J., "
            "Jones, E., Kern, R., Larson, E., ... SciPy 1.0 Contributors. "
            "(2020). SciPy 1.0: Fundamental algorithms for scientific "
            "computing in Python. Nature Methods, 17(3), 261-272. "
            "https://doi.org/10.1038/s41592-019-0686-2",
        kind="Journal article",
        open_access="Yes",
        location="Nature Methods record: Vol. 17, Issue 3, pages 261-272",
        quote="SciPy 1.0: fundamental algorithms for scientific computing in "
              "Python (Nature Methods, (2020), 17, 3, (261-272), "
              "10.1038/s41592-019-0686-2)",
        verified="Verified",
        notes="corrplotpy uses SciPy for the linkages, the eigen "
              "decomposition and the distributions.",
        sentence="corrplotpy uses SciPy for the linkages and the eigen "
                 "decomposition (Virtanen et al., 2020).",
    ),
    dict(
        key="harris2020",
        marker="Harris et al., 2020",
        apa="Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., "
            "Virtanen, P., Cournapeau, D., Wieser, E., Taylor, J., Berg, S., "
            "Smith, N. J., Kern, R., Picus, M., Hoyer, S., van Kerkwijk, "
            "M. H., Brett, M., Haldane, A., del Rio, J. F., Wiebe, M., "
            "Peterson, P., ... Oliphant, T. E. (2020). Array programming with "
            "NumPy. Nature, 585(7825), 357-362. "
            "https://doi.org/10.1038/s41586-020-2649-2",
        kind="Journal article",
        open_access="Yes",
        location="Nature record: Vol. 585, Issue 7825, pages 357-362; the "
                 "citation page of the NumPy project",
        quote="Array programming with NumPy | Nature | v585 y2020 i7825 "
              "10.1038/s41586-020-2649-2",
        verified="Verified",
        notes="corrplotpy uses NumPy for each matrix operation.",
        sentence="corrplotpy uses NumPy for the matrix operations (Harris et "
                 "al., 2020).",
    ),
    dict(
        key="mckinney2010",
        marker="McKinney, 2010",
        apa="McKinney, W. (2010). Data structures for statistical computing "
            "in Python. In S. van der Walt & J. Millman (Eds.), Proceedings "
            "of the 9th Python in Science Conference (pp. 56-61). "
            "https://doi.org/10.25080/Majora-92bf1922-00a",
        kind="Conference paper",
        open_access="Yes",
        location="SciPy proceedings record: Majora-92bf1922-00a, pages 56-61",
        quote="McKinney, W. (2010) Data Structures for Statistical Computing "
              "in Python. Proceedings of the 9th Python in Science "
              "Conference, Austin, 28 June-3 July 2010, 56-61.",
        verified="Verified",
        notes="corrplotpy takes a DataFrame and gives the cell table as a "
              "DataFrame.",
        sentence="corrplotpy takes a pandas DataFrame (McKinney, 2010).",
    ),
    dict(
        key="henderson1981",
        marker="Henderson & Velleman, 1981",
        apa="Henderson, H. V., & Velleman, P. F. (1981). Building multiple "
            "regression models interactively. Biometrics, 37, 391-411.",
        kind="Journal article",
        open_access="No",
        location="R 4.3.3 help page for mtcars (datasets package, mtcars.Rd, "
                 "source section)",
        quote="Henderson and Velleman (1981), Building multiple regression "
              "models interactively. Biometrics, 37, 391--411.",
        verified="Verified",
        notes="R gives the volume and the pages, and this reference gives no "
              "more than that. The issue number and the DOI are not in the R "
              "help page and are not in this reference.",
        sentence="The example data is mtcars (Henderson & Velleman, 1981).",
    ),
    dict(
        key="forsyth1990",
        marker="Forsyth, 1990",
        apa="Forsyth, R. (1990). Zoo [Data set]. UCI Machine Learning "
            "Repository. https://doi.org/10.24432/C5R59V",
        kind="Data set",
        open_access="Yes",
        location="R 4.3.3 help page for Zoo (seriation 1.5.8, Zoo.Rd); the "
                 "UCI Machine Learning Repository record for the Zoo data "
                 "set, https://archive.ics.uci.edu/dataset/111/zoo",
        quote="A database containing characteristics of different animals. "
              "The database was created and donated by Richard S. Forsyth "
              "and is available from the UCI Machine Learning Repository.",
        verified="Verified",
        notes="The seriation help page names Forsyth as the creator and the "
              "UCI repository as the source. The UCI record gives the year "
              "of donation, 1990, and the DOI.",
        sentence="The animal data is the Zoo data set (Forsyth, 1990), which "
                 "the seriation package contains.",
    ),
    dict(
        key="qiu2021",
        marker="Qiu, 2021",
        apa="Qiu, Y. (2021). prettydoc: Creating pretty documents from R "
            "Markdown (Version 0.4.1) [Computer software]. "
            "https://CRAN.R-project.org/package=prettydoc",
        kind="Software",
        open_access="Yes",
        location="prettydoc_0.4.1.tar.gz DESCRIPTION (Version: 0.4.1, Date: "
                 "2021-01-10, Authors@R)",
        quote="Package: prettydoc / Version: 0.4.1 / Date: 2021-01-10 / "
              "person(\"Yixuan\", \"Qiu\", ... c(\"aut\", \"cre\")) / "
              "person(\"Jason\", \"Long\", ... comment = \"the Cayman, "
              "Tactile and Architect themes\")",
        verified="Verified",
        notes="This document uses the layout of the cayman stylesheet from "
              "this package, with different colors, Helvetica in the place "
              "of Open Sans, and a contour image in the page header. The "
              "DESCRIPTION states License: Apache License (>= 2.0) and "
              "credits Jason Long for the theme; the Cayman GitHub Pages "
              "theme is CC0 1.0. THIRD_PARTY_NOTICES.md holds the notices.",
        sentence="The page format is the cayman theme from prettydoc (Qiu, "
                 "2021), with different colors and fonts.",
    ),
    dict(
        key="cokelaer2021",
        marker="Cokelaer, 2021",
        apa="Cokelaer, T. (2021). biokit: Set of tools related to "
            "bioinformatics (Version 0.5.0) [Computer software]. "
            "https://github.com/biokit/biokit",
        kind="Software",
        open_access="Yes",
        location="biokit/viz/corrplot.py in the repository at the 2021-09-09 "
                 "commit; PyPI release 0.5.0 uploaded 2021-09-09",
        quote="An implementation of correlation plotting tools (corrplot)",
        verified="Verified",
        notes="The module is 445 lines; its plot "
              "method accepts ellipse, square, rectangle, color, text, "
              "circle, number and pie, and orders by a SciPy linkage.",
        sentence="Two Python implementations have the corrplot name; the "
                 "Corrplot class of biokit (Cokelaer, 2021) draws eight "
                 "symbols and orders by a SciPy linkage, and the corrplot "
                 "function of Louridas (2013) draws ellipses and blanks "
                 "cells by a p-value threshold.",
    ),
    dict(
        key="louridas2013",
        marker="Louridas, 2013",
        apa="Louridas, P. (2013). corrplot: Create a correlation plot, as "
            "in the corrplot R package [Computer software]. "
            "https://github.com/louridas/corrplot",
        kind="Software",
        open_access="Yes",
        location="corrplot.py in the repository; last commit 2013-03-23 by "
                 "Panos Louridas",
        quote="Create a correlation plot, as in the corrplot R package",
        verified="Verified",
        notes="One function of 97 lines, "
              "corrplot(data, pvalues, labels), draws ellipses and blanks "
              "cells by a p-value threshold.",
        sentence="Two Python implementations have the corrplot name; the "
                 "Corrplot class of biokit (Cokelaer, 2021) draws eight "
                 "symbols and orders by a SciPy linkage, and the corrplot "
                 "function of Louridas (2013) draws ellipses and blanks "
                 "cells by a p-value threshold.",
    ),
    dict(
        key="anthropic2026a",
        marker="Anthropic, 2026a",
        apa="Anthropic. (2026a). Claude Fable 5.1 [Large language model]. "
            "https://www.anthropic.com/claude-fable-and-mythos-5-1",
        kind="Software",
        open_access="Yes",
        location="Anthropic announcement 'Introducing Claude Fable 5.1 and "
                 "Claude Mythos 5.1', dated 2026-09-01",
        quote="We're introducing Claude Fable 5.1 and Claude Mythos 5.1.",
        verified="Verified",
        notes="The sessions were configured as claude-opus-5 and later "
              "claude-fable-5-1, which is what the sentence states. The "
              "model that serves an individual request is not recorded by "
              "the interface, and the sentence makes no claim about it. "
              "APA 7 orders two works of one author and year by title, so "
              "Fable 5.1 is 2026a.",
        sentence="Claude (Anthropic, 2026a, 2026b), in sessions configured "
                 "as Opus 5 and Fable 5.1, was used to audit and assist with "
                 "the preparation of this package.",
    ),
    dict(
        key="anthropic2026b",
        marker="Anthropic, 2026b",
        apa="Anthropic. (2026b). Claude Opus 5 [Large language model]. "
            "https://www.anthropic.com/news/claude-opus-5",
        kind="Software",
        open_access="Yes",
        location="Anthropic announcement 'Introducing Claude Opus 5', dated "
                 "2026-07-24; the Claude Opus 5 System Card, dated "
                 "2026-07-24",
        quote="Claude Opus 5 is available today.",
        verified="Verified",
        notes="See the note on Anthropic, 2026a.",
        sentence="Claude (Anthropic, 2026a, 2026b), in sessions configured "
                 "as Opus 5 and Fable 5.1, was used to audit and assist with "
                 "the preparation of this package.",
    ),
]

BY_KEY = {r["key"]: r for r in REFERENCES}


def cite(key: str) -> str:
    """The in-text marker for one reference."""
    return BY_KEY[key]["marker"]
