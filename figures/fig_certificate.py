"""Certificate sharpness: excess-regret bound and certification rate vs dominance gap.

Data: artifacts/tables/synth-20261128-99b5d9f4.csv (run synth-20261128-99b5d9f4), dominance-sweep
controls (K=10, G=4, n=500/group, unbiased proxy, primary W). The plot uses the dev-lambda PPI arm.
Run from this folder: uv run python fig_certificate.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save

RUN = "synth-20261128-99b5d9f4"
ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{RUN}.csv")
d = d[d.control.fillna("").str.startswith("dominance_") & (d.arm == "ppi_devlam")].sort_values("dominant_gap")
certs = [("rectangle", "per-cell rectangles (v1.0)", PALETTE["red_2"], "s"),
         ("contrast_ppi", "pair × vertex, PPI residuals", PALETTE["green_3"], "^"),
         ("contrast_y", "pair × vertex, Y means (primary)", PALETTE["blue_main"], "o")]
styles = {0.05: (0, (4, 2)), 0.20: "-"}

apply_style(font_size=7, axes_linewidth=1.0)
fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.0))
for b, ls in styles.items():
    s = d[d.budget == b]
    gap = s.dominant_gap.to_numpy()
    for k, lab, col, mk in certs:
        axes[0].plot(gap, s[f"{k}_median_bound"], ls=ls, color=col, marker=mk, ms=3.2, lw=1.3,
                     label=lab if b == 0.20 else None)
        axes[1].plot(gap, s[f"{k}_cert_eps0.01"], ls=ls, color=col, marker=mk, ms=3.2, lw=1.3)
axes[0].axhline(0.01, color=PALETTE["grey_dark"], lw=0.8, ls=":")
axes[0].text(0.47, 0.025, "ε = .01", fontsize=6, color=PALETTE["grey_dark"], ha="left", va="bottom")
axes[0].set_ylabel("median excess bound")
axes[0].set_ylim(-0.02, None)
axes[1].set_ylabel("P(certified at ε = .01)")
axes[1].set_ylim(-0.03, 1.03)
for ax, letter in zip(axes, "ab"):
    ax.set_xlabel("dominance gap of the best system (logit)")
    ax.set_xscale("log", base=2)
    ax.set_xticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"])
    panel_letter(ax, -0.2, 1.12, letter, fontsize=9, transform=ax.transAxes)
h, l = axes[0].get_legend_handles_labels()
h += [plt.Line2D([], [], color="black", ls=styles[0.05], lw=1.1), plt.Line2D([], [], color="black", lw=1.1)]
l += ["budget 5%", "budget 20%"]
fig.tight_layout(pad=0.4, rect=(0, 0, 1, 0.84))
fig.legend(h, l, loc="upper center", ncol=3, fontsize=6.2, bbox_to_anchor=(0.5, 1.0))
save(fig, Path(__file__).resolve().parent / "out" / "fig_certificate")
print("ok")
