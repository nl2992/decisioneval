"""Synthetic grid v2: PPI error relative to human-only, by proxy type and budget.

Data: artifacts/tables/synth-20261128-3e9aef5f.csv (run synth-20261128-3e9aef5f).
Run from this folder: uv run python fig_synth_mse.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save
import matplotlib.pyplot as plt

RUN = "synth-20261128-3e9aef5f"
ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{RUN}.csv").fillna({"control": "-"})
d = d[(d.family == "main") & (d.arm != "proxy_only")]
key = ["K", "G", "n_per_group", "proxy_name", "budget"]
p = d.pivot_table(index=key, columns="arm", values="mse").reset_index()
for a in ("ppi_devlam", "ppi_uniform"):
    p[a] = p[a] / p["human_uniform"]

proxies = ["unbiased", "arm_biased", "group_biased", "uninformative"]
names = ["unbiased", "arm-biased", "group-biased", "uninformative"]
arms = [("ppi_uniform", "PPI, λ from 2-label pilot", PALETTE["red_2"]),
        ("ppi_devlam", "PPI, λ from dev panel", PALETTE["blue_secondary"])]

apply_style(font_size=7, axes_linewidth=1.0)
fig, axes = plt.subplots(1, 2, figsize=(6.3, 1.9), sharey=True)
x = np.arange(len(proxies))
w = 0.36
for ax, b, letter in zip(axes, (0.05, 0.20), "ab"):
    q = p[p.budget == b].groupby("proxy_name")[[a for a, _, _ in arms]]
    med, lo, hi = q.median(), q.min(), q.max()
    for j, (a, lab, col) in enumerate(arms):
        m = med.loc[proxies, a].to_numpy()
        err = np.vstack([m - lo.loc[proxies, a].to_numpy(), hi.loc[proxies, a].to_numpy() - m])
        bars = ax.bar(x + (j - 0.5) * w, m, w, color=col, edgecolor="black", linewidth=0.7, label=lab,
                      yerr=err, error_kw=dict(lw=0.7, capsize=1.5))
        top = hi.loc[proxies, a].to_numpy()
        for xi, v, t in zip(x + (j - 0.5) * w, m, top):
            ax.text(xi, t + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=5.6)
    ax.axhline(1.0, color=PALETTE["grey_dark"], ls=(0, (4, 3)), lw=0.9)
    ax.set_xticks(x, names)
    ax.set_ylim(0, 1.5)
    ax.set_xlim(-0.65, 3.65)
    ax.set_yticks([0, 0.5, 1.0], ["0", "0.5", "1 (human)"])
    ax.set_title(f"budget {int(b * 100)}% of all labels", fontsize=7)
    panel_letter(ax, -0.12, 1.12, letter, fontsize=9, transform=ax.transAxes)
axes[0].set_ylabel("MSE relative to human-only")
fig.tight_layout(pad=0.4, rect=(0, 0, 1, 0.88))
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, fontsize=6.5, bbox_to_anchor=(0.5, 1.0))
save(fig, Path(__file__).resolve().parent / "out" / "fig_synth_mse")
print("ok")
