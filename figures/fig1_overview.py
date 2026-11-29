"""Figure 1: DecisionEval overview (schematic). Run from this folder: uv run python fig1_overview.py

(a) the problem, as three banners; (b) the audit-to-decision pipeline; (c) the weight set W on
the simplex. Everything here is illustrative geometry, not results.
"""
from pathlib import Path

import numpy as np
from matplotlib.patches import Polygon

from figstyle import PALETTE, TINTS, apply_style, banner, block_arrow, box, canvas, line_arrow, panel_letter, save

OUT = Path(__file__).resolve().parent / "out" / "fig1_overview"
apply_style(font_size=7)
fig, ax = canvas(18, 8.6, figsize=(7.2, 3.44))   # 0.4 in per unit; ACL text width is 6.3 in

# ---------------- (a) banners ----------------
panel_letter(ax, 0.0, 8.55, "a", fontsize=10)
banner(ax, 0.5, 7.5, 5.4, 0.85, "A leaderboard ranks systems under one\nfixed weighting of domains.", "grey", fontsize=6.8)
banner(ax, 6.15, 7.5, 5.4, 0.85, "LLM judges are cheap, but their bias\ndiffers by system, so rankings can flip.", "red", fontsize=6.8)
banner(ax, 11.8, 7.5, 6.15, 0.85, "We buy a few human labels, choose by worst-case\nregret over a set W of weightings, and certify.",
       "blue", fontsize=6.8)

# ---------------- (b) pipeline ----------------
panel_letter(ax, 0.0, 7.05, "b", fontsize=10)
gx, gy, cw, ch = 0.95, 2.25, 0.36, 0.36
doms = ["green", "blue", "yellow", "violet"]
for g, t in enumerate(doms):
    for k in range(5):
        box(ax, gx + k * cw, gy + g * ch * 1.3, cw * 0.84, ch, tint=t, round_=0.04, lw=0.7)
    ax.text(gx - 0.08, gy + g * ch * 1.3 + ch / 2, ["news", "speech", "social", "literary"][g], ha="right",
            va="center", fontsize=5.8, color=TINTS[t][2])
mid = gx + 2.5 * cw - 0.03
ax.text(mid, gy + 4 * ch * 1.3 + 0.12, "Evaluation panel", ha="center", weight="bold", fontsize=7.5)
ax.text(mid, gy - 0.2, "K systems × G domains", ha="center", va="top", fontsize=6.3)

box(ax, 3.55, 4.6, 2.55, 1.15, "scores every item\nfree, but biased", "yellow", title="Proxy  F", fontsize=6.6)
box(ax, 3.55, 1.75, 2.55, 1.4, "labels bought per cell\nwithin budget B,\ncharged and logged", "green",
    title="Human audit  Y", fontsize=6.6)
block_arrow(ax, 2.85, 3.95, 3.5, 4.95, "yellow")
block_arrow(ax, 2.85, 3.05, 3.5, 2.5, "green")

box(ax, 6.95, 2.8, 2.9, 1.75, "", "blue", title="PPI estimate", fontsize=6.6)
ax.text(8.4, 3.95, r"$\hat\mu_{gm}=\lambda\bar F_{gm}+\overline{(Y-\lambda F)}_{gm}$", ha="center", va="center", fontsize=6.8)
ax.text(8.4, 3.25, "unbiased even when\nF is biased", ha="center", va="center", fontsize=6.4)
box(ax, 6.95, 5.75, 2.9, 0.85, "λ fitted once on a disjoint\ndev language pair", "teal", dashed=True, fontsize=6.4)
line_arrow(ax, 9.85, 6.17, 10.3, 6.17, color=TINTS["teal"][1], dashed=True, style="-")
line_arrow(ax, 10.3, 6.17, 10.3, 4.3, color=TINTS["teal"][1], dashed=True, style="-")
line_arrow(ax, 10.3, 4.3, 9.88, 4.3, color=TINTS["teal"][1], dashed=True)
block_arrow(ax, 6.15, 5.0, 6.9, 4.25, "yellow")
block_arrow(ax, 6.15, 2.5, 6.9, 3.1, "green")

bx = 10.75                      # interval glyph for the simultaneous bounds
for i, (lo, hi) in enumerate([(0.2, 0.75), (0.35, 0.95), (0.05, 0.5), (0.45, 0.85)]):
    yy = 3.05 + i * 0.32
    ax.plot([bx + lo, bx + hi], [yy, yy], color=TINTS["blue"][1], lw=1.4, solid_capstyle="butt")
    ax.plot([bx + (lo + hi) / 2], [yy], "o", ms=2.2, color=PALETTE["blue_main"])
ax.text(bx + 0.5, 2.85, "simultaneous\nbounds [L, U]", ha="center", va="top", fontsize=6.2)
block_arrow(ax, 9.9, 3.65, 10.65, 3.65, "blue")

block_arrow(ax, 11.85, 3.65, 12.4, 3.65, "violet")
box(ax, 12.45, 2.75, 2.2, 1.8, "worst case over\nw in W of the gap\nto the best system", "violet",
    title="Minimax regret", fontsize=6.4)
box(ax, 15.1, 3.95, 2.8, 0.8, "CERTIFIED\nexcess regret ≤ ε", "green", fontsize=6.6, weight="bold")
box(ax, 15.1, 2.55, 2.8, 0.8, "UNRESOLVED\nreport choice + bound", "grey", fontsize=6.6, weight="bold")
line_arrow(ax, 14.65, 3.9, 15.05, 4.3)
line_arrow(ax, 14.65, 3.4, 15.05, 2.95)

# the adaptive loop is the proposed method; the D0 baseline spreads audits uniformly instead
line_arrow(ax, 13.5, 2.72, 4.85, 1.7, color=PALETTE["red_strong"], dashed=True, rad=-0.25)
ax.text(9.2, 0.45, "adaptive policy: send the next audits to the cells whose bounds keep the decision open\n"
        "(the uniform D0 baseline spreads them evenly)", ha="center", va="center", fontsize=6.2,
        color=PALETTE["red_strong"], style="italic")

# ---------------- (c) W on the simplex ----------------
panel_letter(ax, 12.0, 7.05, "c", fontsize=10)
ins = ax.inset_axes([12.4, 4.95, 2.4, 2.15], transform=ax.transData)
ins.set_axis_off()
ins.set_aspect("equal")
V = np.array([[0, 0], [1, 0], [0.5, np.sqrt(3) / 2]])
ins.add_patch(Polygon(V, closed=True, fc="#F7F7F7", ec=TINTS["grey"][1], lw=0.8))
w0 = np.array([0.5, 0.3, 0.2]) @ V
H = np.array([0.5 * w0 + 0.5 * v for v in V])        # emphasis hull, rho = 0.5
ins.add_patch(Polygon(H, closed=True, fc=TINTS["blue"][0], ec=TINTS["blue"][1], lw=1.0))
ins.plot(*H.T, "o", ms=2.2, color=PALETTE["blue_main"])
ins.plot(*w0, "*", ms=5.5, color=PALETTE["red_strong"], zorder=5)
for v, nm, up in zip(V, ["news", "speech", "social"], [False, False, True]):
    ins.text(v[0], v[1] + (0.04 if up else -0.05), nm, ha="center", va="bottom" if up else "top", fontsize=5.8)
ins.set_xlim(-0.12, 1.12)
ins.set_ylim(-0.17, 1.0)
ax.text(15.1, 6.55, "Weight set W", ha="left", va="center", fontsize=7.5, weight="bold", color=TINTS["blue"][2])
ax.text(15.1, 5.65, "hull around the nominal\ndomain mix $w_0$ (star);\nregret is exact at its\nvertices (dots)",
        ha="left", va="center", fontsize=6.2, linespacing=1.3)

save(fig, OUT)
print(OUT)
