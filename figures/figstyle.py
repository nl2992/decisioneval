"""Shared figure style for the ACL-27 papers.

Modelled on the house style of figures4papers (Chen Liu, CC BY-NC 4.0,
https://github.com/ChenLiu-1996/figures4papers): the palette, the rcParams and the
look of its schematic figures (assets/*_schematic.png, *_teaser.png). No code is
copied from it. Each repo vendors this file as `figures/figstyle.py`; edit it here,
then copy it into the repos.

Conventions (see ACL-27/STYLE.md):
  * Data plots: Arial, top/right spines off, frameless legends, explicit limits,
    300 dpi PNG plus a vector PDF.
  * Schematics: every component has a pastel fill and a darker edge of the same
    hue, used for the same thing in every panel. Flow uses light block arrows.
    Dashed boxes mark groups or side signals. Panels carry bold lowercase letters.
    The method of interest is blue, alternatives/failures red, positives green,
    and grey is context.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrow, FancyBboxPatch  # noqa: E402

PALETTE = {
    "blue_main": "#0F4D92", "blue_secondary": "#3775BA",
    "green_1": "#DDF3DE", "green_2": "#AADCA9", "green_3": "#8BCF8B",
    "red_1": "#F6CFCB", "red_2": "#E9A6A1", "red_strong": "#B64342",
    "neutral": "#CFCECE", "grey_dark": "#4D4D4D", "ink": "#272727",
    "teal": "#42949E", "violet": "#9A4D8E", "highlight": "#FFD700",
}

# Schematic component tints: (fill, edge, title colour).
TINTS = {
    "green":  ("#DCE8CF", "#5E7A3A", "#3E5A1E"),
    "blue":   ("#CFE3F6", "#2F5F94", "#0F4D92"),
    "yellow": ("#FBEDC5", "#8C7322", "#7A5E10"),
    "violet": ("#E6DAEC", "#6E4C7E", "#5B2C6F"),
    "red":    ("#F6D6D3", "#A44743", "#B64342"),
    "grey":   ("#ECECEC", "#6F6F6F", "#272727"),
    "teal":   ("#D3EBEC", "#2F7B83", "#24666D"),
}

FONT = "sans-serif"     # resolved through rcParams["font.sans-serif"] below
MONO = "monospace"


def apply_style(font_size: int = 11, axes_linewidth: float = 1.4) -> None:
    """Apply the publication preset. ACL columns are narrow, hence the smaller default size."""
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.monospace": ["Consolas", "Courier New", "DejaVu Sans Mono"], "font.size": font_size, "mathtext.fontset": "dejavusans",
        "axes.spines.right": False, "axes.spines.top": False, "axes.linewidth": axes_linewidth,
        "xtick.major.width": axes_linewidth, "ytick.major.width": axes_linewidth,
        "legend.frameon": False, "svg.fonttype": "none", "pdf.fonttype": 42,
        "savefig.dpi": 300, "figure.dpi": 100,
    })


def save(fig, out: str | Path, formats=("pdf", "png"), pad: float = 0.04) -> list[Path]:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = []
    for ext in formats:
        p = out.with_suffix("." + ext)
        fig.savefig(p, bbox_inches="tight", pad_inches=pad, facecolor="white")
        paths.append(p)
    plt.close(fig)
    return paths


# ---------- schematic primitives (data coordinates on an axis with set_axis_off) ----------

def canvas(w: float, h: float, figsize=None):
    """Return (fig, ax): a blank schematic canvas with data units from 0..w and 0..h."""
    fig = plt.figure(figsize=figsize or (w, h))
    ax = fig.add_axes([0, 0, 1, 1])           # fill the figure so 1 data unit has a fixed physical size
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_aspect("equal")
    ax.set_axis_off()
    return fig, ax


def box(ax, x, y, w, h, text="", tint="grey", *, title=None, fontsize=10, round_=0.12, lw=1.3,
        dashed=False, fill=True, mono=False, weight="normal", align="center", zorder=2, text_color=None):
    """Draw a rounded box at (x, y), its lower-left corner. An optional `title` sits above it in the tint colour."""
    f, e, t = TINTS[tint]
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={round_}",
                       fc=f if fill else "none", ec=e, lw=lw, ls=(0, (4, 3)) if dashed else "-", zorder=zorder)
    ax.add_patch(p)
    if text:
        ha = {"center": "center", "left": "left"}[align]
        tx = x + w / 2 if align == "center" else x + 0.12
        ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=fontsize, zorder=zorder + 1,
                family=MONO if mono else FONT, weight=weight, color=text_color or PALETTE["ink"], linespacing=1.25)
    if title:
        ax.text(x + w / 2, y + h + 0.1, title, ha="center", va="bottom", fontsize=fontsize + 0.5,
                weight="bold", color=t, zorder=zorder + 1)
    return p


def block_arrow(ax, x0, y0, x1, y1, tint="grey", width=0.16, head=0.34, head_len=0.22, zorder=1):
    """Draw a light block arrow (the schematic flow arrow) from (x0, y0) to (x1, y1)."""
    f, e, _ = TINTS[tint]
    a = FancyArrow(x0, y0, x1 - x0, y1 - y0, width=width, head_width=head, head_length=head_len,
                   length_includes_head=True, fc=f, ec=e, lw=1.0, zorder=zorder)
    ax.add_patch(a)
    return a


def line_arrow(ax, x0, y0, x1, y1, color=None, dashed=False, lw=1.3, style="-|>", rad=0.0, zorder=3):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=zorder,
                arrowprops=dict(arrowstyle=style, lw=lw, color=color or PALETTE["ink"],
                                ls=(0, (4, 3)) if dashed else "-", connectionstyle=f"arc3,rad={rad}",
                                shrinkA=0, shrinkB=0))


def banner(ax, x, y, w, h, text, tint="grey", fontsize=11, dashed=False, bold_words=()):
    """Draw a headline strip, as in a teaser's problem -> status quo -> ours row."""
    box(ax, x, y, w, h, tint=tint, round_=0.1, dashed=dashed)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize,
            color=TINTS[tint][2] if tint == "blue" else PALETTE["ink"], weight="bold" if tint == "blue" else "normal")


def panel_letter(ax_or_fig, x, y, letter, fontsize=16, transform=None):
    target = ax_or_fig
    kw = {"transform": transform} if transform is not None else {}
    target.text(x, y, letter, fontsize=fontsize, weight="bold", va="top", ha="left", **kw)


def bar_stack(ax, x, y, w, h, fracs, tints, lw=1.0):
    """Draw a thin vertical vector made of stacked tinted segments (like an embedding bar)."""
    y0 = y
    for fr, t in zip(fracs, tints):
        f, e, _ = TINTS[t]
        ax.add_patch(FancyBboxPatch((x, y0), w, h * fr, boxstyle="square,pad=0", fc=f, ec=e, lw=lw, zorder=2))
        y0 += h * fr
