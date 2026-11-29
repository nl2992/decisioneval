"""Replication (run repl-20261129-64e2f133): ESA pairs (primary W) and MQM panels under the L1-ball W.

(a) H1: relative reduction in excess regret, Zouhar 1/rank vs Neyman, per ESA pair (MetricX proxy),
    at each budget. The declared rule needs >= 7/9 pairs better and a mean >= 10% at 5%.
(b) excess regret at 5% for the best focusing arm vs the best variance arm, all 24 settings.
(c) proxy-only vs the best labelled arm at 5%, all 24 settings.
Run from this folder: uv run python fig_replication.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save

RUN = "repl-20261129-64e2f133"
ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "artifacts" / "tables"
d = pd.read_csv(T / f"{RUN}.csv")
C = pd.read_csv(T / f"{RUN}_claims.csv")
labelled = ["ppi_devlam", "human_uniform", "dbaa_mr", "dbaa_d3", "zouhar_r10", "zouhar_r20", "ao_lucb", "neyman", "asi"]

apply_style(font_size=7, axes_linewidth=1.0)
fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.4), gridspec_kw={"width_ratios": [1.5, 1, 1]})

ax = axs[0]
x = C[(C.claim == "H1") & (C.block == "esa") & (C.proxy == "primary_metric")]
pairs = list(x[x.budget == 0.05].sort_values("rel_reduction").panel)
cols = {0.05: PALETTE["blue_main"], 0.10: PALETTE["teal"], 0.20: PALETTE["violet"]}
for i, (b, col) in enumerate(cols.items()):
    s = x[x.budget == b].set_index("panel").loc[pairs]
    ax.scatter(100 * s.rel_reduction, np.arange(len(pairs)) + (i - 1) * 0.22, s=10, color=col, label=f"{int(100 * b)}% budget",
               zorder=3)
ax.axvline(0, color=PALETTE["grey_dark"], lw=0.8)
ax.axvline(10, color=PALETTE["grey_dark"], lw=0.8, ls=(0, (4, 3)))
ax.set_yticks(range(len(pairs)), pairs)
ax.set_xlabel("reduction vs Neyman (%)")
ax.set_xlim(-100, 60)
ax.legend(loc="upper left", fontsize=6, frameon=False)
ax.set_title("H1 on ESA pairs (MetricX proxy)", fontsize=7)

p5 = d[d.budget == 0.05].pivot_table(index="setting", columns="arm", values="excess_regret_primary")
blk = p5.index.str.split("|").str[0]
mk = {"esa": ("o", PALETTE["blue_main"], "ESA, hull W"), "mqm_l1": ("s", PALETTE["red_2"], "MQM, L1 W")}
for ax, (xa, ya, xl, yl, ttl) in zip(axs[1:], [
        (p5[["neyman", "asi"]].min(axis=1), p5[["zouhar_r10", "dbaa_mr", "ao_lucb"]].min(axis=1),
         "best variance arm", "best focusing arm", "focusing vs variance, 5%"),
        (p5[labelled].min(axis=1), p5["proxy_only"], "best labelled arm", "proxy-only (no labels)", "proxy-only, 5%")]):
    for b, (m, col, lab) in mk.items():
        sel = blk == b
        ax.scatter(xa[sel], ya[sel], marker=m, s=12, color=col, label=lab, zorder=3)
    hi = max(xa.max(), ya.max()) * 1.05
    ax.plot([0, hi], [0, hi], color=PALETTE["grey_dark"], lw=0.8, ls=(0, (4, 3)))
    ax.set_xlim(0, hi); ax.set_ylim(0, hi)
    ax.set_xlabel(xl); ax.set_ylabel(yl)
    ax.set_title(ttl, fontsize=7)
axs[1].legend(loc="upper left", fontsize=6, frameon=False)
for ax, letter in zip(axs, "abc"):
    panel_letter(ax, -0.28 if letter == "a" else -0.36, 1.12, letter, fontsize=9, transform=ax.transAxes)
fig.tight_layout(pad=0.4, w_pad=1.2)
save(fig, Path(__file__).resolve().parent / "out" / "fig_replication")
print("MR < uniform PPI at 5% in", int((p5.dbaa_mr < p5.ppi_devlam).sum()), "/", len(p5))
print("ok")
