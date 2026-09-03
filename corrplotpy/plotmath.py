"""Translate R plotmath expressions into matplotlib mathtext.

corrplot treats a variable name beginning with ``$``, ``:`` or ``=`` as a
plotmath expression, so labels like ``'$alpha[0]^100'`` and ``'$Sigma[i]^n'``
appear in real use. R's plotmath is a language of its own, evaluated by the
graphics engine; matplotlib has mathtext, a TeX subset. The two overlap enough
that the constructs corrplot labels actually use translate cleanly:

* greek names, upper and lower case
* ``x[i]`` subscripts and ``x^n`` superscripts, nested
* juxtaposition with ``*`` and spacing with ``~``
* the common binary operators written as ``%...%``
* ``sqrt``, ``frac``, ``plain``, ``italic``, ``bold``, ``bolditalic``
* quoted literals

Anything outside that set is passed through, so an unusual expression degrades
into readable text rather than an error.
"""

from __future__ import annotations

import re

__all__ = ["plotmath_to_mathtext", "is_plotmath", "PLOTMATH_PREFIXES"]

PLOTMATH_PREFIXES = ":=$"

_GREEK = [
    "alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta",
    "iota", "kappa", "lambda", "mu", "nu", "xi", "omicron", "pi", "rho",
    "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega",
    "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Upsilon",
    "Phi", "Psi", "Omega",
]

# R plotmath operators written between percent signs.
_OPERATORS = {
    "%+-%": r"\pm", "%*%": r"\times", "%/%": r"\div", "%~~%": r"\approx",
    "%==%": r"\equiv", "%=~%": r"\cong", "%prop%": r"\propto",
    "%->%": r"\rightarrow", "%<-%": r"\leftarrow", "%<->%": r"\leftrightarrow",
    "%in%": r"\in", "%notin%": r"\notin", "%subset%": r"\subset",
    "%union%": r"\cup", "%intersection%": r"\cap",
}

# Names that stand for a symbol rather than a variable.
_SYMBOLS = {
    "infinity": r"\infty", "partialdiff": r"\partial", "degree": r"^{\circ}",
    "prime": "'", "second": "''", "cdots": r"\cdots", "ldots": r"\ldots",
    "aleph": r"\aleph", "nabla": r"\nabla", "surd": r"\surd",
}

# Font-changing wrappers, mapped to their mathtext equivalents.
_FONTS = {
    "plain": r"\mathrm", "italic": r"\mathit", "bold": r"\mathbf",
    "bolditalic": r"\mathbf", "underline": r"\mathrm",
}


def is_plotmath(label: str) -> bool:
    """Whether a label is marked as a plotmath expression."""
    return len(label) > 1 and label[0] in PLOTMATH_PREFIXES


def _match_paren(s: str, start: int) -> int:
    """Index of the parenthesis closing the one at ``start``."""
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return len(s) - 1


def _split_args(s: str) -> list:
    """Split ``a, b`` on commas that are not inside parentheses or brackets."""
    out, depth, current = [], 0, ""
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(current)
            current = ""
        else:
            current += ch
    out.append(current)
    return out


def _functions(s: str) -> str:
    """Rewrite ``sqrt(x)``, ``frac(a, b)`` and the font wrappers."""
    pattern = re.compile(r"\b(sqrt|frac|plain|italic|bold|bolditalic|underline)\(")
    while True:
        m = pattern.search(s)
        if m is None:
            return s
        open_idx = m.end() - 1
        close_idx = _match_paren(s, open_idx)
        inner = s[open_idx + 1:close_idx]
        name = m.group(1)
        if name == "sqrt":
            repl = r"\sqrt{%s}" % _functions(inner)
        elif name == "frac":
            args = _split_args(inner)
            if len(args) == 2:
                repl = r"\frac{%s}{%s}" % (_functions(args[0]),
                                           _functions(args[1]))
            else:
                repl = _functions(inner)
        else:
            repl = "%s{%s}" % (_FONTS[name], _functions(inner))
        s = s[:m.start()] + repl + s[close_idx + 1:]


def _group(s: str, i: int) -> tuple:
    """Read one operand starting at ``i``: a name, number, or braced group."""
    if i >= len(s):
        return "", i
    if s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            if s[j] == "{":
                depth += 1
            elif s[j] == "}":
                depth -= 1
                if depth == 0:
                    return s[i:j + 1], j + 1
            j += 1
        return s[i:], len(s)
    m = re.match(r"[-+]?\\?[A-Za-z0-9.]+", s[i:])
    if m:
        return m.group(0), i + m.end()
    return s[i], i + 1


def _scripts(s: str) -> str:
    """Convert ``x[i]`` to ``x_{i}`` and ``x^n`` to ``x^{n}``, nested."""
    out, i = "", 0
    while i < len(s):
        ch = s[i]
        if ch == "[":
            depth, j = 0, i
            while j < len(s):
                if s[j] == "[":
                    depth += 1
                elif s[j] == "]":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            out += "_{%s}" % _scripts(s[i + 1:j])
            i = j + 1
        elif ch == "^":
            operand, i = _group(s, i + 1)
            if operand.startswith("{"):
                out += "^%s" % _scripts(operand[1:-1]).join("{}")
            else:
                out += "^{%s}" % _scripts(operand)
        else:
            out += ch
            i += 1
    return out


def plotmath_to_mathtext(expr: str) -> str:
    """Translate one plotmath expression into a mathtext string.

    Parameters
    ----------
    expr
        The expression, with or without its leading ``$``, ``:`` or ``=``.

    Returns
    -------
    str
        A mathtext string wrapped in ``$``.

    Examples
    --------
    >>> plotmath_to_mathtext('$alpha[0]^100')
    '$\\\\alpha _{0}^{100}$'
    >>> plotmath_to_mathtext('Sigma[i]^n')
    '$\\\\Sigma _{i}^{n}$'
    """
    s = expr[1:] if is_plotmath(expr) else expr

    # quoted literals become upright text
    s = re.sub(r"'([^']*)'", lambda m: r"\mathrm{%s}" % m.group(1), s)
    s = re.sub(r'"([^"]*)"', lambda m: r"\mathrm{%s}" % m.group(1), s)

    for op, tex in _OPERATORS.items():
        s = s.replace(op, " %s " % tex)

    s = _functions(s)

    # symbol and greek names, longest first so 'omicron' beats 'omi'
    for name in sorted(_SYMBOLS, key=len, reverse=True):
        s = re.sub(r"\b%s\b" % name, _SYMBOLS[name].replace("\\", "\\\\"), s)
    for name in sorted(_GREEK, key=len, reverse=True):
        s = re.sub(r"(?<![A-Za-z\\])%s\b" % name, "\\\\%s " % name, s)

    s = _scripts(s)

    s = s.replace("~", r"\ ")   # plotmath spacing
    s = re.sub(r"(?<!\\)\*", "", s)  # juxtaposition
    s = s.replace("%", r"\%")
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        source = expr[1:] if is_plotmath(expr) else expr
        return plain_text(expr) if source.strip() else ""
    out = "$%s$" % s
    return out if _parses(out) else plain_text(expr)


def plain_text(expr: str) -> str:
    """The label as ordinary text, with the characters matplotlib would
    otherwise read as mathtext escaped. Used when a plotmath expression
    does not translate, so the label still draws instead of failing."""
    s = expr[1:] if is_plotmath(expr) else expr
    return s.replace("$", r"\$")


def _parses(mathtext: str) -> bool:
    """True when matplotlib's mathtext parser accepts the string."""
    try:
        from matplotlib.mathtext import MathTextParser
        MathTextParser("path").parse(mathtext)
        return True
    except Exception:
        return False
