"""Declared primary comparison for grid v4 (configs/stress/synthetic_grid_v4.yaml, primary_comparison).

Usage: uv run python -I scripts/analyse_grid_v4.py [run_id]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
run = sys.argv[1] if len(sys.argv) > 1 else "synth-20261128-b8b70f19"
d = pd.read_csv(ROOT / "artifacts" / "tables" / f"{run}.csv").fillna({"control": "-"})
L = d[d.arm != "proxy_only"]
m = L[L.family == "main"]

print("== validity")
print("contrast coverage min by arm:", L.groupby("arm").contrast_y_contrast_coverage.min().round(3).to_dict())
for e in ("0.01", "0.05", "0.1"):
    print(f"false cert eps {e} max:", L.groupby("arm")[f"contrast_y_false_cert_eps{e}"].max().to_dict())
print("empty-contrast rate max:", L.groupby("arm").empty_interval_rate.max().to_dict())

print("\n== primary: mean excess regret, main conditions")
for b in (0.05, 0.20):
    s = m[m.budget == b]
    t = s.groupby("arm").excess_regret_primary.mean()
    u = t["ppi_devlam"]
    print(f"budget {b}: " + ", ".join(f"{a} {v:.4f} ({(u - v) / u:+.1%} vs uniform)" for a, v in t.items()))
    for a in ("dbaa_d3", "dbaa_d2"):
        x = s[s.arm == a]
        z = x.excess_diff_vs_devlam / x.excess_diff_vs_devlam_se.replace(0, np.nan)
        print(f"   {a}: wins {np.mean(x.excess_diff_vs_devlam < 0):.2f}, sig better (z<-2) {np.mean(z < -2):.2f}, "
              f"sig worse (z>2) {np.mean(z > 2):.2f}; mean diff {x.excess_diff_vs_devlam.mean():+.4f} "
              f"(se of mean over conditions {x.excess_diff_vs_devlam.std(ddof=1) / np.sqrt(len(x)):.4f})")

print("\n== by proxy type, relative reduction of D3 vs uniform")
for b in (0.05, 0.20):
    s = m[m.budget == b].pivot_table(index="proxy_name", columns="arm", values="excess_regret_primary", aggfunc="mean")
    print(b, ((s.ppi_devlam - s.dbaa_d3) / s.ppi_devlam).round(3).to_dict())
print("\n== by K, G")
for b in (0.05, 0.20):
    s = m[m.budget == b].pivot_table(index=["K", "G"], columns="arm", values="excess_regret_primary", aggfunc="mean")
    print(b, ((s.ppi_devlam - s.dbaa_d3) / s.ppi_devlam).round(3).to_dict())

print("\n== secondary")
for col in ("p_eps_optimal_primary", "excess_regret_singleton", "mse", "contrast_y_median_bound", "contrast_y_cert_eps0.01"):
    print(col, m.groupby(["budget", "arm"])[col].mean().round(4).unstack().to_dict("index"))
print("\n== controls")
c = L[L.family == "control"]
print(c.pivot_table(index=["control", "proxy_name", "budget"], columns="arm",
                    values=["excess_regret_primary", "contrast_y_cert_eps0.01"]).round(4).to_string())
