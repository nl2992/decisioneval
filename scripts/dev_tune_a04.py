"""Amendment 04 dev tuning (configs/pilot/amendment_04.yaml, `dev_tuning`). Synthetic dev panels only.

Usage: uv run python -I scripts/dev_tune_a04.py
Writes artifacts/tables/devtune-a04-<amendment hash8>.csv (one row per arm x config x condition x budget)
and prints the selected configuration per arm under the declared rule.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from decisioneval.allocation import baselines
from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.estimators.ppi.residual import lam_within_cell
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull
from decisioneval.replay import Replay

ROOT = Path(__file__).resolve().parents[1]
AMD = ROOT / "configs" / "pilot" / "amendment_04.yaml"
spec = importlib.util.spec_from_file_location("rsg", ROOT / "scripts" / "run_synthetic_grid.py")
rsg = importlib.util.module_from_spec(spec); spec.loader.exec_module(rsg)
GRID_CFG = yaml.safe_load((ROOT / "configs" / "stress" / "synthetic_grid_v6.yaml").read_bytes())   # proxy specs only


def task(args):
    ci, (K, G, n), seed, b, arm, cfg_i, kw, reps = args
    cond = {"K": K, "G": G, "n_per_group": n, "proxy_name": "arm_biased", "control": None}
    panel = rsg.make_panel(cond, GRID_CFG, seed=seed)
    dev = rsg.make_panel(cond, GRID_CFG, seed=seed + 7777)
    lam, _ = lam_within_cell(dev.F, dev.Y, dev.strata[:, None] * K + np.arange(K)[None, :])
    w0 = np.ones(G) / G
    V = emphasis_hull(w0, 0.5)
    mu = panel.true_cell_means()
    R = regret_vertices(mu, V)
    budget = int(np.floor(b * panel.Y.size))
    ex = []
    for s in range(reps):
        view = Replay(panel, budget=budget, seed=10**6 * (ci + 1) + 10**4 * int(100 * b) + s, keep_ledger=False).view
        if arm == "ppi_uniform":
            out = uniform_ppi(view, V, lam=lam, pilot_per_cell=0, seed=s, spend_all=True)
        else:
            k = dict(kw)
            fn = getattr(baselines, k.pop("fn"))
            if k.get("rank_by") == "nominal":
                k["nominal"] = w0
            out = fn(view, V, lam=lam, seed=s, cover=True, tie_break="random", **k)
        ex.append(R[int(np.argmin(regret_vertices(np.clip(out["mu_hat"], 0, 1), V)))] - R.min())
    return {"arm": arm, "config": cfg_i, "params": str({k: v for k, v in kw.items() if k != "fn"}), "K": K, "G": G,
            "n_per_group": n, "budget": b, "excess_regret": float(np.mean(ex)), "se": float(np.std(ex, ddof=1) / np.sqrt(reps))}


def main():
    raw = AMD.read_bytes()
    a = yaml.safe_load(raw)
    dt, arms = a["dev_tuning"], a["arms"]
    tasks = []
    for ci, (cond, seed) in enumerate(zip(dt["conditions"], dt["panel_seeds"])):
        for b in dt["budgets"]:
            tasks.append((ci, tuple(cond), seed, b, "ppi_uniform", 0, {}, dt["replicates"]))
            for arm, grid in dt["grids"].items():
                base = {k: v for k, v in arms[arm].items()}
                for i, g in enumerate(grid):
                    tasks.append((ci, tuple(cond), seed, b, arm, i, {**base, **g}, dt["replicates"]))
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        rows = list(ex.map(task, tasks, chunksize=1))
    d = pd.DataFrame(rows)
    out = ROOT / "artifacts" / "tables" / f"devtune-a04-{hashlib.sha256(raw).hexdigest()[:8]}.csv"
    d.to_csv(out, index=False)
    m = d.groupby(["arm", "config", "params"]).excess_regret.mean().reset_index()
    ref = m[m.arm == "ppi_uniform"].excess_regret.iloc[0]
    m["vs_uniform"] = (m.excess_regret - ref) / ref
    print(m.round(5).to_string(index=False))
    print("\nselected (lowest mean; ties -> earlier config):")
    for arm in dt["grids"]:
        s = m[m.arm == arm].sort_values(["excess_regret", "config"]).iloc[0]
        print(f"  {arm}: config {s.config} {s.params}  mean excess {s.excess_regret:.5f}")
    print(out.name)


if __name__ == "__main__":
    main()
