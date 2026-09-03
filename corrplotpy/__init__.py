"""corrplotpy: R's corrplot in Python.

A port of corrplot 0.95 (Taiyun Wei and Viliam Simko) onto matplotlib. Each
of the nine public R functions has a Python counterpart with the R argument
names, a dot in an R name replaced by an underscore, and documented
Python-only options added.

    R                              Python
    ---------------------------    ----------------------------------
    corrplot(M, method='circle')   corrplot(M, method='circle')
    corrplot.mixed(M)              corrplot_mixed(M)
    cor.mtest(df)                  cor_mtest(df)
    corrMatOrder(M, order='AOE')   corrMatOrder(M, order='AOE')
    corrRect(res, index=c(1, 3))   corrRect(res, index=[1, 3])
    corrRect.hclust(M, k=3)        corrRect_hclust(M, k=3)
    colorlegend(colbar, labels)    colorlegend(colbar, labels)
    COL1('YlOrBr', 200)            COL1('YlOrBr', 200)
    COL2('RdBu', 200)              COL2('RdBu', 200)

Examples
--------
>>> from corrplotpy import corrplot, mtcars
>>> res = corrplot(mtcars().corr(), method="ellipse", order="AOE")
>>> res.save("mtcars.png")  # doctest: +SKIP
"""

from .colors import COL1, COL2, color_ramp_palette
from .core import corrplot
from .datasets import mtcars
from .legend import colorlegend
from .mixed import corrplot_mixed
from .mtest import cor_mtest, cor_test
from .order import corrMatOrder
from .plotmath import plotmath_to_mathtext
from .rect import corrRect, corrRect_hclust
from .result import CorrplotResult

__version__ = "1.0.2"
__corrplot_version__ = "0.95"

__all__ = [
    "corrplot",
    "corrplot_mixed",
    "cor_mtest",
    "cor_test",
    "corrMatOrder",
    "corrRect",
    "corrRect_hclust",
    "colorlegend",
    "COL1",
    "COL2",
    "color_ramp_palette",
    "plotmath_to_mathtext",
    "mtcars",
    "CorrplotResult",
    "__version__",
    "__corrplot_version__",
]
