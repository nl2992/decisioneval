"""Grid v4: DBAA vs uniform dev-lambda PPI (run synth-20261128-b8b70f19).

(a, b) mean excess regret by proxy type (mean over the 12 conditions per type; paired uncertainty is in c) at 5% and 20% for each arm; (c) per-condition paired
difference DBAA-D3 minus uniform dev-lambda, with +-2 s.e., over the 60 main conditions.
Run from this folder: uv run python fig_dbaa_results.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save

RUN = "synth-20261128-b8b70f19"
ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{RUN}.csv")
m = d[d.family == "main"]
proxies = ["unbiased", "arm_biased", "group_biased", "perfect", "uninformative"]
names = ["unbiased", "arm-\nbiased", "group-\nbiased", "perfect", "uninfor-\nmative"]
arms = [("human_uniform", "human-only, uniform", PALETTE["neutral"]),
        ("ppi_devlam", "PPI dev-λ, uniform", PALETTE["red_2"]),
        ("dbaa_d2", "PPI dev-λ, D2 (all pairs)", PALETTE["green_2"]),
        ("dbaa_d3", "PPI dev-λ, DBAA-D3 (ours)", PALETTE["blue_secondary"])]

apply_style(font_size=7, axes_linewidth=1.0)
fig = plt.figure(figsize=(7.2, 2.3))
axs = [fig.add_axes([0.06, 0.2, 0.25, 0.62]), fig.add_axes([0.37, 0.2, 0.25, 0.62]),
       fig.add_axes([0.71, 0.2, 0.27, 0.62])]
x = np.arange(len(proxies))
w = 0.2
for ax, b, letter in zip(axs[:2], (0.05, 0.20), "ab"):
    s = m[m.budget == b]
    for i, (a, lab, col) in enumerate(arms):
        g = s[s.arm == a].groupby("proxy_name").excess_regret_primary
        mean = g.mean().loc[proxies].to_numpy()
        se = (g.std(ddof=1) / np.sqrt(g.count())).loc[proxies].to_numpy()
        ax.bar(x + (i - 1.5) * w, mean, w, color=col, edgecolor="black", linewidth=0.6, label=lab)
    ax.set_xticks(x, names, fontsize=6)
    ax.set_title(f"budget {int(b * 100)}%", fontsize=7)
    panel_letter(ax, -0.2, 1.14, letter, fontsize=9, transform=ax.transAxes)
axs[0].set_ylabel("mean excess regret (primary W)")
for ax in axs[:2]:
    ax.text(3, ax.get_ylim()[1] * 0.04, "PPI arms = 0", rotation=90, ha="center", va="bottom", fontsize=5.4,
            color=PALETTE["grey_dark"])

ax = axs[2]
for b, col, off in ((0.05, PALETTE["blue_main"], -0.15), (0.20, PALETTE["teal"], 0.15)):
    s = m[(m.budget == b) & (m.arm == "dbaa_d3")].sort_values("excess_diff_vs_devlam")
    k = np.arange(len(s))
    ax.errorbar(k, s.excess_diff_vs_devlam, yerr=2 * s.excess_diff_vs_devlam_se, fmt="o", ms=1.8, lw=0.5,
                color=col, label=f"budget {int(b * 100)}%")
ax.axhline(0, color=PALETTE["grey_dark"], lw=0.8, ls=(0, (4, 3)))
ax.set_xlabel("main condition (sorted)")
ax.set_ylabel("D3 − uniform excess regret")
ax.set_xticks([])
ax.legend(loc="upper left", fontsize=6)
ax.set_title("paired difference, ± 2 s.e.", fontsize=7)
panel_letter(ax, -0.25, 1.14, "c", fontsize=9, transform=ax.transAxes)
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=4, fontsize=6.2, bbox_to_anchor=(0.36, 1.02))
save(fig, Path(__file__).resolve().parent / "out" / "fig_dbaa_results")
print("ok")
