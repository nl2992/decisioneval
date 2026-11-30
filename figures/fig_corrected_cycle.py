"""Corrected cycle (cc-20261129-6c2761ff, ccboot-20261129-6c2761ff): ESA x MetricX x hull W x 5%.

(a) per-pair relative reduction in excess regret of regret-ranking vs each primary comparator.
    Declared pass rule: >= 7/9 pairs, mean >= 10%, bootstrap lower bound > 0. Text gives the bound.
(b) mechanism ablation of the original Zouhar r10 regret ranking: original, random ties only,
    cover only, both. Coverage alone removes the en-cs collapse.
Run from this folder: uv run python fig_corrected_cycle.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save

RUN = "cc-20261129-6c2761ff"
T = Path(__file__).resolve().parents[1] / "artifacts" / "tables"
P = pd.read_csv(T / f"{RUN}_primary.csv")
d = pd.read_csv(T / f"{RUN}.csv")

apply_style(font_size=7, axes_linewidth=1.0)
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"width_ratios": [1.15, 1]})

ax = axs[0]
comps = [("ppi_uniform", "vs uniform PPI", PALETTE["neutral"], "s"), ("neyman_w", "vs W-Neyman", PALETTE["teal"], "^"),
         ("score_rank", "vs score-ranking (Zouhar-style)", PALETTE["red_2"], "o")]
pairs = list(P[P.comparison == "ppi_uniform"].sort_values("rel_reduction").pair)
for i, (c, lab, col, mk) in enumerate(comps):
    s = P[P.comparison == c].set_index("pair").loc[pairs]
    lb = s.boot_lb.iloc[0]
    ax.scatter(100 * s.rel_reduction, np.arange(len(pairs)) + (i - 1) * 0.22, s=12, marker=mk, color=col, zorder=3,
               label=f"{lab}: mean {100 * s.rel_reduction.mean():+.0f}%, LB {lb:+.4f}")
ax.axvline(0, color=PALETTE["grey_dark"], lw=0.8)
ax.axvline(10, color=PALETTE["grey_dark"], lw=0.8, ls=(0, (4, 3)))
ax.set_yticks(range(len(pairs)), pairs)
ax.set_xlabel("reduction in excess regret by regret-ranking (%)")
ax.set_xlim(-25, 45)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=5.5, frameon=False, ncol=1)

ax = axs[1]
c = d[(d.family == "esa") & (d.proxy_role == "primary_metric") & (d.W == "hull") & (d.budget == 0.05)]
pv = c.pivot_table(index="panel", columns="arm", values="excess_minimax").loc[pairs]
var = [("mech_original", "original", PALETTE["red_2"], "x"), ("mech_random_only", "random ties only", PALETTE["violet"], "D"),
       ("mech_cover_only", "cover only", PALETTE["teal"], "^"), ("mech_both", "both", PALETTE["blue_main"], "o")]
for i, (a, lab, col, mk) in enumerate(var):
    ax.scatter(pv[a], np.arange(len(pairs)) + (i - 1.5) * 0.18, s=12, marker=mk, color=col, label=lab, zorder=3)
ax.scatter(pv["ppi_uniform"], np.arange(len(pairs)), s=40, marker="|", color=PALETTE["grey_dark"], label="uniform PPI", zorder=2)
ax.set_yticks(range(len(pairs)), pairs)
ax.set_xlabel("excess regret, Zouhar r10 regret ranking")
ax.set_xlim(0, None)
ax.legend(loc="lower right", fontsize=5.5, frameon=False)
for ax, letter in zip(axs, "ab"):
    panel_letter(ax, -0.2, 1.02, letter, fontsize=9, transform=ax.transAxes)
fig.tight_layout(pad=0.4, w_pad=1.5)
save(fig, Path(__file__).resolve().parent / "out" / "fig_corrected_cycle")
print("ok")
