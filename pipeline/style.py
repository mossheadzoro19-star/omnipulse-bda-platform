"""Shared chart style (single-hue emphasis, orange only for 'problem' marks, grey for context)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY, INK, MUTED, GRID = "#257de0", "#f47230", "#c9ced6", "#191919", "#666666", "#e6e8ec"
BLUE_RAMP = ["#eaf2fc", "#bcd6f6", "#8bb9ee", "#5a9be6", "#257de0", "#1a5fae", "#10427c"]


def apply():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
        "text.color": INK, "axes.titlecolor": INK, "axes.titlesize": 13, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "font.size": 10, "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
    })


def money(x, _=None):
    return f"R${x / 1e6:.1f}M" if abs(x) >= 1e6 else f"R${x / 1e3:.0f}k"
