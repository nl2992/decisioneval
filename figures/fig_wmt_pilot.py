"""WMT pilot (run wmt-pilot-20261129-d50eaaae): excess regret on real MQM panels, primary_metric proxy.

(a-c) mean excess regret (primary W) vs budget per panel for the main arms, with 95% replicate
CIs (conditional on the panel); the dashed line is proxy-only, which buys no labels.
Run from this folder: uv run python fig_wmt_pilot.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save

RUN = "wmt-pilot-20261129-d50eaaae"
ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{RUN}.csv")
arms = [("human_uniform", "human-only, uniform", PALETTE["neutral"], "s"),
        ("ppi_devlam", "PPI dev-λ, uniform", PALETTE["red_2"], "v"),
        ("ao_lucb", "Ao-style LUCB*", PALETTE["violet"], "D"),
        ("zouhar_r10", "Zouhar 1/rank*", PALETTE["teal"], "^"),
        ("dbaa_mr", "DBAA-MR (ours)", PALETTE["blue_main"], "o")]
panels = [("wmt24_en-de", "WMT24 en-de (primary)"), ("wmt24_en-es", "WMT24 en-es"), ("wmt23_en-de", "WMT23 en-de")]

apply_style(font_size=7, axes_linewidth=1.0)
fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.2))
for ax, (p, title), letter in zip(axs, panels, "abc"):
    s = d[(d.panel == p) & (d.proxy_role == "primary_metric")]
    for a, lab, col, mk in arms:
        x = s[s.arm == a].sort_values("budget")
        ax.errorbar(100 * x.budget, x.excess_regret_primary, yerr=1.96 * x.excess_regret_primary_se, color=col,
                    marker=mk, ms=3.2, lw=1.3, capsize=1.5, label=lab)
    po = s[s.arm == "proxy_only"].excess_regret_primary.iloc[0]
    ax.axhline(po, color=PALETTE["grey_dark"], ls=(0, (4, 3)), lw=0.9, label="proxy-only (no labels)")
    ax.set_xticks([5, 10, 20])
    ax.set_xlabel("audit budget (% of all labels)")
    ax.set_title(title, fontsize=7)
    ax.set_ylim(0, None)
    panel_letter(ax, -0.3, 1.16, letter, fontsize=9, transform=ax.transAxes)
axs[0].set_ylabel("mean excess regret (primary W)")
h, l = axs[0].get_legend_handles_labels()
fig.tight_layout(pad=0.4, rect=(0, 0, 1, 0.84))
fig.legend(h, l, loc="upper center", ncol=6, fontsize=6, bbox_to_anchor=(0.5, 1.0))
save(fig, Path(__file__).resolve().parent / "out" / "fig_wmt_pilot")
print("ok")
