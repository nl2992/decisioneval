"""Declared analysis for grid v6 (DBAA-MR vs strongest comparators). Usage: uv run python -I scripts/analyse_grid_v6.py [run_id]

The condition is the unit for aggregate claims (60 independent synthetic panels); replicate
seeds within a condition only measure algorithm variability.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
run = sys.argv[1] if len(sys.argv) > 1 else "synth-20261128-3cc888b3"
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{run}.csv").fillna({"control": "-"})
m = d[(d.family == "main") & (d.arm != "proxy_only")]
arms = ["ppi_devlam", "dbaa_mr", "dbaa_d3", "zouhar", "ao_lucb", "human_uniform"]
deploy = ["ppi_devlam", "dbaa_d3", "zouhar", "ao_lucb"]

v4 = ROOT / "artifacts" / "tables" / "synth-20261128-4d450db7.csv"
if v4.exists():
    o = pd.read_csv(v4).fillna({"control": "-"})
    k = ["family", "K", "G", "n_per_group", "proxy_name", "control", "budget", "arm"]
    j = o.merge(d, on=k, suffixes=("_4", "_5"))
    j = j[j.arm != "zouhar"]                             # zouhar was re-tuned (rounds 20)
    print("v5 reproduction (shared arms except zouhar): rows", len(j), "max |d excess|", float(np.abs(j.excess_regret_primary_4 - j.excess_regret_primary_5).max()))

for b in (0.05, 0.20):
    s = m[m.budget == b]
    P = s.pivot_table(index=["K", "G", "n_per_group", "proxy_name"], columns="arm", values="excess_regret_primary")
    print(f"\n== budget {b}: mean excess regret over {len(P)} main conditions (relative to uniform dev-lambda)")
    u = P.ppi_devlam.mean()
    for a in arms:
        print(f"  {a:14s} {P[a].mean():.4f}  ({(u - P[a].mean()) / u:+.1%})")
    best = min(deploy, key=lambda a: P[a].mean())
    print(f"  strongest deployable comparator: {best}")
    for c in deploy:
        dd = P.dbaa_mr - P[c]
        se = dd.std(ddof=1) / np.sqrt(len(dd))
        print(f"  MR - {c:10s}: mean {dd.mean():+.4f} ± {se:.4f} (cond s.e.), rel {-dd.mean() / P[c].mean():+.1%}, "
              f"MR better in {np.mean(dd < -1e-9):.2f}, worse in {np.mean(dd > 1e-9):.2f}")
    print("  by K (rel. to uniform):", {a: {K: round(float((P.ppi_devlam.xs(K, level='K').mean() - P[a].xs(K, level='K').mean()) / P.ppi_devlam.xs(K, level='K').mean()), 3) for K in (5, 10, 20)} for a in ("dbaa_mr", "dbaa_d3", "zouhar", "ao_lucb")})
    print("  by proxy (rel.):", {a: (((P.ppi_devlam - P[a]).groupby(level="proxy_name").mean() / P.ppi_devlam.groupby(level="proxy_name").mean()).round(3).to_dict()) for a in ("dbaa_mr", "dbaa_d3", "zouhar", "ao_lucb")})
print("\n== secondary (main, mean over conditions)")
for col in ("p_eps_optimal_primary", "excess_regret_singleton", "mse"):
    print(col, m.groupby(["budget", "arm"])[col].mean().round(4).unstack().to_dict("index"))
print("\n== controls: excess regret")
c = d[(d.family == "control") & (d.arm != "proxy_only")]
print(c.pivot_table(index=["control", "proxy_name", "budget"], columns="arm", values="excess_regret_primary").round(4).to_string())
