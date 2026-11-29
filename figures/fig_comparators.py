"""Grid v5: DBAA-D3 vs the spec §8 comparators (run synth-20261128-4d450db7).

(a) relative reduction in mean excess regret vs uniform dev-lambda PPI over the 60 main conditions,
by arm and budget; (b) the same, by number of systems K, for the three strongest arms at 5%.
Run from this folder: uv run python fig_comparators.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figstyle import PALETTE, apply_style, panel_letter, save

RUN = "synth-20261128-4d450db7"
ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{RUN}.csv")
m = d[(d.family == "main") & (d.arm != "proxy_only")]
arms = [("human_uniform", "human-only", PALETTE["neutral"]), ("neyman", "Neyman (D1)", PALETTE["red_1"]),
        ("asi", "ASI / active testing*", PALETTE["red_2"]), ("ao_lucb", "Ao-style LUCB*", PALETTE["violet"]),
        ("zouhar", "Zouhar 1/rank*", PALETTE["teal"]), ("dbaa_d3", "DBAA-D3 (ours)", PALETTE["blue_main"]),
        ("oracle_neyman", "oracle Neyman†", PALETTE["grey_dark"])]


def rel(s, a):
    P = s.pivot_table(index=["K", "G", "n_per_group", "proxy_name"], columns="arm", values="excess_regret_primary")
    return (P.ppi_devlam.mean() - P[a].mean()) / P.ppi_devlam.mean()


apply_style(font_size=7, axes_linewidth=1.0)
fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.0, 2.3), gridspec_kw={"width_ratios": [1.6, 1]})
y = np.arange(len(arms))
for j, (b, hatch) in enumerate(((0.05, None), (0.20, "////"))):
    vals = [100 * rel(m[m.budget == b], a) for a, _, _ in arms]
    ax.barh(y + (j - 0.5) * 0.38, vals, 0.38, color=[c for _, _, c in arms], edgecolor="black", linewidth=0.6,
            hatch=hatch, label=f"budget {int(b * 100)}%")
    for yi, v in zip(y + (j - 0.5) * 0.38, vals):
        ax.text(v + (1 if v >= 0 else -1), yi, f"{v:+.0f}" if abs(v) >= 0.5 else "0", va="center", ha="left" if v >= 0 else "right", fontsize=5.6)
ax.axvline(0, color="black", lw=0.8)
ax.set_xlim(-42, 36)
ax.set_yticks(y, [n for _, n, _ in arms])
ax.invert_yaxis()
ax.set_xlabel("% reduction in excess regret vs uniform dev-λ PPI")
leg = ax.legend(loc="lower right", fontsize=6)
for h in leg.legend_handles:
    h.set_facecolor("white")
panel_letter(ax, -0.36, 1.1, "a", fontsize=9, transform=ax.transAxes)

s = m[m.budget == 0.05]
for a, lab, col in [x for x in arms if x[0] in ("dbaa_d3", "zouhar", "ao_lucb")]:
    bx.plot([5, 10, 20], [100 * rel(s[s.K == K], a) for K in (5, 10, 20)], marker="o", ms=3.5, lw=1.4, color=col, label=lab)
bx.axhline(0, color=PALETTE["grey_dark"], lw=0.8, ls=(0, (4, 3)))
bx.set_xticks([5, 10, 20])
bx.set_xlabel("number of systems K (budget 5%)")
bx.set_ylabel("% reduction vs uniform")
bx.legend(fontsize=6)
panel_letter(bx, -0.3, 1.1, "b", fontsize=9, transform=bx.transAxes)
fig.text(0.01, -0.04, "* adapted to minimax regret over W (docs/comparators.md);  † diagnostic, uses true residual s.d.",
         fontsize=5.6, color=PALETTE["grey_dark"])
fig.tight_layout(pad=0.4)
save(fig, Path(__file__).resolve().parent / "out" / "fig_comparators")
print("ok")
