"""Draw the contour banner behind the title of the comparison document.

The banner is a contour map of a smooth random surface, drawn with numpy
and matplotlib from a fixed seed, so the same image is produced on every
run and no third-party data is involved. The surface is a sum of a few
hundred Gaussian bumps with a fixed spectrum, which contours like terrain.

Usage
-----
    python compare/make_banner.py [--out compare/banner.jpg]
"""

from __future__ import annotations

import argparse
import os

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20260903
WIDTH, HEIGHT = 1800, 540           # pixels
BACKGROUND = "#12332a"              # the deep forest of the page header
LINE = "#8e7f95"                    # the dusty plum of the theme accent
LEVELS = 40


def surface(seed: int = SEED, nx: int = 900, ny: int = 270) -> np.ndarray:
    """A smooth surface on an nx by ny grid: Gaussian bumps of three scales."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 1, nx)
    y = np.linspace(0, HEIGHT / WIDTH, ny)
    X, Y = np.meshgrid(x, y)
    z = np.zeros_like(X)
    # broad ridges, valleys, and fine texture
    for count, width, height in ((12, 0.14, 1.0), (60, 0.05, 0.35),
                                 (600, 0.012, 0.12)):
        cx = rng.uniform(-0.1, 1.1, count)
        cy = rng.uniform(-0.1, HEIGHT / WIDTH + 0.1, count)
        sign = rng.choice([-1.0, 1.0], count)
        for i in range(count):
            z += sign[i] * height * np.exp(-((X - cx[i]) ** 2 + (Y - cy[i]) ** 2)
                                           / (2 * width ** 2))
    # the surface is shifted to be positive, so every contour is a solid
    # line; matplotlib dashes the contours of negative levels
    return z - z.min()


def draw(out: str) -> str:
    z = surface()
    fig = plt.figure(figsize=(WIDTH / 100, HEIGHT / 100), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_facecolor(BACKGROUND)
    fig.patch.set_facecolor(BACKGROUND)
    levels = np.linspace(z.min(), z.max(), LEVELS)
    ax.contour(z, levels=levels, colors=LINE, linewidths=0.7)
    ax.set_axis_off()
    ax.set_xlim(0, z.shape[1] - 1)
    ax.set_ylim(0, z.shape[0] - 1)
    fig.savefig(out, dpi=100, pil_kwargs={"quality": 82, "optimize": True})
    plt.close(fig)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "banner.jpg"))
    args = ap.parse_args()
    print("written:", draw(args.out))


if __name__ == "__main__":
    main()
