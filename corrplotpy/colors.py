"""Color palettes and color assignment.

Port of ``R/colors.R`` from corrplot 0.95, plus the pieces of R's
``grDevices`` that the palettes depend on (``colorRamp``,
``colorRampPalette`` and the integer scaling used by ``rgb()``).

The palette functions reproduce R's arithmetic step for step, including
the round trip through ``[0, 1]`` and the truncating integer cast in
R's ``rgb()``, so ``COL2('RdBu', 200)`` returns the same 200 hex strings in
both languages.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

__all__ = [
    "COL1",
    "COL2",
    "color_ramp_palette",
    "assign_color",
    "DIVERGING_PALETTES",
    "SEQUENTIAL_PALETTES",
]


# Anchor colors, copied verbatim from R/colors.R.
DIVERGING_PALETTES: dict[str, list[str]] = {
    "RdBu": ["#67001F", "#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#FFFFFF",
             "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC", "#053061"],
    "BrBG": ["#543005", "#8C510A", "#BF812D", "#DFC27D", "#F6E8C3", "#FFFFFF",
             "#C7EAE5", "#80CDC1", "#35978F", "#01665E", "#003C30"],
    "PiYG": ["#8E0152", "#C51B7D", "#DE77AE", "#F1B6DA", "#FDE0EF", "#FFFFFF",
             "#E6F5D0", "#B8E186", "#7FBC41", "#4D9221", "#276419"],
    "PRGn": ["#40004B", "#762A83", "#9970AB", "#C2A5CF", "#E7D4E8", "#FFFFFF",
             "#D9F0D3", "#A6DBA0", "#5AAE61", "#1B7837", "#00441B"],
    "PuOr": ["#7F3B08", "#B35806", "#E08214", "#FDB863", "#FEE0B6", "#FFFFFF",
             "#D8DAEB", "#B2ABD2", "#8073AC", "#542788", "#2D004B"],
    "RdYlBu": ["#A50026", "#D73027", "#F46D43", "#FDAE61", "#FEE090", "#FFFFFF",
               "#E0F3F8", "#ABD9E9", "#74ADD1", "#4575B4", "#313695"],
}

SEQUENTIAL_PALETTES: dict[str, list[str]] = {
    "Oranges": ["#FFF5EB", "#FEE6CE", "#FDD0A2", "#FDAE6B", "#FD8D3C",
                "#F16913", "#D94801", "#A63603", "#7F2704"],
    "Purples": ["#FCFBFD", "#EFEDF5", "#DADAEB", "#BCBDDC", "#9E9AC8",
                "#807DBA", "#6A51A3", "#54278F", "#3F007D"],
    "Reds": ["#FFF5F0", "#FEE0D2", "#FCBBA1", "#FC9272", "#FB6A4A",
             "#EF3B2C", "#CB181D", "#A50F15", "#67000D"],
    "Blues": ["#F7FBFF", "#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6",
              "#4292C6", "#2171B5", "#08519C", "#08306B"],
    "Greens": ["#F7FCF5", "#E5F5E0", "#C7E9C0", "#A1D99B", "#74C476",
               "#41AB5D", "#238B45", "#006D2C", "#00441B"],
    "Greys": ["#FFFFFF", "#F0F0F0", "#D9D9D9", "#BDBDBD", "#969696",
              "#737373", "#525252", "#252525", "#000000"],
    "OrRd": ["#FFF7EC", "#FEE8C8", "#FDD49E", "#FDBB84", "#FC8D59",
             "#EF6548", "#D7301F", "#B30000", "#7F0000"],
    "YlOrRd": ["#FFFFCC", "#FFEDA0", "#FED976", "#FEB24C", "#FD8D3C",
               "#FC4E2A", "#E31A1C", "#BD0026", "#800026"],
    "YlOrBr": ["#FFFFE5", "#FFF7BC", "#FEE391", "#FEC44F", "#FE9929",
               "#EC7014", "#CC4C02", "#993404", "#662506"],
    "YlGn": ["#FFFFE5", "#F7FCB9", "#D9F0A3", "#ADDD8E", "#78C679",
             "#41AB5D", "#238443", "#006837", "#004529"],
}


def _seq_len_out(n: int) -> np.ndarray:
    """R's ``seq.int(0, 1, length.out = n)``.

    R computes ``from + i * by`` and then overwrites the last element with
    ``to``. numpy's linspace uses a different final step, so the sequence is
    built by hand to keep the floating point identical.
    """
    if isinstance(n, bool) or not float(n).is_integer() or n < 1:
        raise ValueError("n must be a whole number >= 1; got %r" % (n,))
    n = int(n)
    if n == 1:
        return np.array([0.0])
    by = 1.0 / (n - 1)
    out = np.arange(n, dtype=float) * by
    out[-1] = 1.0
    return out


def _hex_to_rgb255(hex_color: str) -> tuple[int, int, int]:
    """Parse ``'#RRGGBB'`` into three integers."""
    s = hex_color.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _approx_linear(x: np.ndarray, y: np.ndarray, xout: np.ndarray) -> np.ndarray:
    """R's ``stats::approxfun(x, y)`` for the linear, in-range case.

    Knot hits return the knot value exactly, matching R's ``approx1``.
    """
    xout = np.asarray(xout, dtype=float)
    out = np.empty_like(xout)
    n = len(x)
    for k, v in enumerate(xout):
        # index of the interval containing v
        j = int(np.searchsorted(x, v, side="right")) - 1
        if j >= n - 1:
            j = n - 2
        if j < 0:
            j = 0
        if v == x[j]:
            out[k] = y[j]
        elif v == x[j + 1]:
            out[k] = y[j + 1]
        else:
            out[k] = y[j] + (y[j + 1] - y[j]) * ((v - x[j]) / (x[j + 1] - x[j]))
    return out


def _scale_color(v: np.ndarray) -> np.ndarray:
    """R's ``rgb(..., maxColorValue = 255)``.

    That path goes through ``rgb256``, which casts to unsigned int and so
    truncates rather than rounds. Truncation is what produces R's slightly
    darker channel values at interpolated points (71.99999999999999 becomes
    71, not 72), so it is reproduced exactly here.
    """
    return np.trunc(v).astype(int)


def color_ramp_palette(colors: Sequence[str], n: int) -> list[str]:
    """R's ``colorRampPalette(colors)(n)`` in sRGB with linear interpolation.

    Parameters
    ----------
    colors
        Anchor colors as ``'#RRGGBB'`` strings.
    n
        Number of colors to return.

    Returns
    -------
    list of str
        ``n`` uppercase ``'#RRGGBB'`` strings.
    """
    if isinstance(colors, str) or len(colors) == 0:
        raise ValueError("colors must be a sequence of at least one "
                         "'#RRGGBB' string; got %r" % (colors,))
    anchors = np.array([_hex_to_rgb255(c) for c in colors], dtype=float) / 255.0
    if anchors.shape[0] == 1:
        anchors = np.vstack([anchors, anchors])
    knots = _seq_len_out(anchors.shape[0])
    xout = _seq_len_out(n)

    channels = []
    for ch in range(3):
        vals = _approx_linear(knots, anchors[:, ch], xout)
        vals = np.clip(vals, 0.0, 1.0) * 255.0
        channels.append(_scale_color(vals))

    return ["#{:02X}{:02X}{:02X}".format(r, g, b)
            for r, g, b in zip(*channels)]


def COL2(diverging: str = "RdBu", n: int = 200) -> list[str]:
    """Diverging palette, the default color scale for correlation matrices.

    Parameters
    ----------
    diverging
        One of ``'RdBu'``, ``'BrBG'``, ``'PiYG'``, ``'PRGn'``, ``'PuOr'``,
        ``'RdYlBu'``.
    n
        Number of colors.

    Returns
    -------
    list of str
    """
    if diverging not in DIVERGING_PALETTES:
        raise ValueError(
            "'diverging' should be one of %s" % ", ".join(DIVERGING_PALETTES))
    return color_ramp_palette(DIVERGING_PALETTES[diverging], n)


def COL1(sequential: str = "Oranges", n: int = 200) -> list[str]:
    """Sequential palette, used when a matrix does not straddle zero.

    Parameters
    ----------
    sequential
        One of ``'Oranges'``, ``'Purples'``, ``'Reds'``, ``'Blues'``,
        ``'Greens'``, ``'Greys'``, ``'OrRd'``, ``'YlOrRd'``, ``'YlOrBr'``,
        ``'YlGn'``.
    n
        Number of colors.

    Returns
    -------
    list of str
    """
    if sequential not in SEQUENTIAL_PALETTES:
        raise ValueError(
            "'sequential' should be one of %s" % ", ".join(SEQUENTIAL_PALETTES))
    return color_ramp_palette(SEQUENTIAL_PALETTES[sequential], n)


def assign_color(dat, color: Sequence[str], is_special_corr: bool):
    """Map values to palette entries the way ``corrplot``'s internal
    ``assign.color`` does.

    Values are shifted to ``[0, 1]`` when ``is_special_corr`` is true (that is,
    when the data are on a signed scale), clamped, then indexed with
    ``floor(v * len(color))``.

    Parameters
    ----------
    dat
        Array of values.
    color
        Palette.
    is_special_corr
        True for signed scales, in which case ``(v + 1) / 2`` is used.

    Returns
    -------
    numpy.ndarray of str
    """
    dat = np.asarray(dat, dtype=float)
    newcorr = (dat + 1.0) / 2.0 if is_special_corr else dat.copy()
    newcorr = np.where(newcorr <= 0, 0.0, newcorr)
    newcorr = np.where(newcorr >= 1, 1.0 - 1e-16, newcorr)
    idx = np.floor(newcorr * len(color)).astype(int)
    idx = np.clip(idx, 0, len(color) - 1)
    return np.array(color, dtype=object)[idx]
