"""Declared analysis of the WMT pilot (configs/pilot/wmt_pilot.yaml, primary_comparison and gate).

Usage: uv run python -I scripts/analyse_wmt_pilot.py <run_id>
Paired CIs use per-replicate excess regret with shared replay seeds (conditional on each panel).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
run = sys.argv[1]
T = ROOT / "artifacts" / "tables"
d = pd.read_csv(T / f"{run}.csv")
R = np.load(T / f"{run}_reps.npz")
diag = json.loads((T / f"{run}_diag.json").read_text())
deploy = ["ppi_devlam", "dbaa_d3", "zouhar_r10", "zouhar_r20", "ao_lucb", "neyman", "asi"]
panels = ["wmt24_en-de", "wmt24_en-es", "wmt23_en-de"]
roles = ["primary_metric", "primary_llm_judge"]


def reps(s, b, a, w="primary"):
    return R[f"{s}|{b}|{a}|{w}"]


print("== go/no-go diagnostics")
for s, g in diag.items():
    print(f"{s:36s} K={g['K']} G={g['G']} items={g['items']} dev lam={g['dev_lambda']:.2f} r={g['dev_within_cell_r']:.2f} | "
          f"oracle R*={g['oracle_minimax_regret']:.4f}, vertex winners={g['n_distinct_vertex_winners']}, "
          f"nominal winner = minimax: {g['nominal_winner_is_minimax_choice']}, proxy-only excess={g['proxy_only_excess_regret']:.4f}, "
          f"2nd-best gap={g['second_best_regret_gap']:.4f}")

for b in (0.05, 0.10, 0.20):
    print(f"\n== budget {b}: mean excess regret (primary W) by setting")
    t = d[d.budget == b].pivot_table(index="setting", columns="arm", values="excess_regret_primary")
    print(t.round(4).to_string())

print("\n== primary comparison: dbaa_mr vs strongest deployable arm per setting (paired, 95% CI)")
res = []
for b in (0.05, 0.10, 0.20):
    for p in panels:
        for r in roles:
            s = f"{p}|{r}"
            sub = d[(d.setting == s) & (d.budget == b)].set_index("arm")
            best = min(deploy, key=lambda a: sub.loc[a, "excess_regret_primary"])
            mr, cb = reps(s, b, "dbaa_mr"), reps(s, b, best)
            dd = mr - cb
            se = dd.std(ddof=1) / np.sqrt(len(dd))
            base = cb.mean()
            rel = -dd.mean() / base if base > 0 else np.nan
            u = reps(s, b, "ppi_devlam")
            sing = (sub.loc["dbaa_mr", "excess_regret_singleton"], sub.loc["ppi_devlam", "excess_regret_singleton"])
            res.append({"budget": b, "panel": p, "proxy": r, "strongest": best, "mr": mr.mean(), "strongest_mean": base,
                        "diff": dd.mean(), "ci_lo": dd.mean() - 1.96 * se, "ci_hi": dd.mean() + 1.96 * se, "rel_vs_strongest": rel,
                        "rel_vs_uniform": (u.mean() - mr.mean()) / u.mean() if u.mean() > 0 else np.nan,
                        "singleton_mr": sing[0], "singleton_uniform": sing[1]})
res = pd.DataFrame(res)
pd.set_option("display.width", 220)
print(res.round(4).to_string(index=False))

print("\n== declared gate (budget 0.05, primary_metric; llm_judge alongside)")
for r in roles:
    x = res[(res.budget == 0.05) & (res.proxy == r)]
    agg = x.rel_vs_strongest.mean()
    sig = ((x.ci_hi < 0)).sum()
    same_dir = (x["diff"] < 0).sum()
    degr = ((x.singleton_mr - x.singleton_uniform) / x.singleton_uniform.replace(0, np.nan) > 0.10).sum()
    print(f"{r}: mean rel. reduction vs strongest = {agg:+.1%}; CI excludes 0 (MR better) in {sig}/3; "
          f"MR better in direction on {same_dir}/3 panels; singleton degradation >10% on {degr}/3")
