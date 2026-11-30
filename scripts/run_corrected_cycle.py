"""Corrected cycle, main replays and mechanism ablation (configs/pilot/corrected_cycle.yaml).

Usage: uv run python -I scripts/run_corrected_cycle.py [--replicates N] [--workers W] [--families esa mqm]
Outputs (run ID cc-<date>-<config hash8>) in artifacts/tables:
  <run_id>.csv         one row per panel x proxy x W x budget x arm (and mechanism variant)
  <run_id>_reps.npz    per-replicate excess regret (minimax selector) for paired analysis
  <run_id>_diag.json   per panel x proxy: lambda, r, dev-label count, robust value per W, sizes
Replay seeds are shared across arms within a (panel, proxy, W, budget); the policy seed is the replicate index.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I drops the script dir; cycle_common is ours
import cycle_common as cc  # noqa: E402
from decisioneval.declaration import load_declaration
from decisioneval.objectives.regret.exact import regret_vertices


def run_task(args):
    fam, key, role, wk, b, arm, spec, fixes, reps, seed_base = args
    panel, lam, _, _, w0 = cc.setting(fam, key, role)
    V = cc.W_vertices(w0, wk)
    mu = panel.true_cell_means()
    R = regret_vertices(mu, V)
    Rs = regret_vertices(mu, w0[None, :])
    budget = int(np.floor(b * panel.Y.size))
    mm, nom, sing, spent = np.zeros(reps), np.zeros(reps), np.zeros(reps), np.zeros(reps)
    t0 = time.time()
    if spec["fn"] == "proxy_only":
        c_mm, c_nom = cc.proxy_choice(panel, w0, V)
        mm[:] = R[c_mm] - R.min(); nom[:] = R[c_nom] - R.min(); sing[:] = Rs[c_nom] - Rs.min()
    else:
        for s in range(reps):
            view = cc.replay(panel, budget, seed_base + s)
            out = cc.run_arm(spec, view, V, lam, w0, s, fixes)
            mm[s], nom[s] = cc.excess(out["mu_hat"], R, V, w0)
            sing[s] = Rs[int(np.argmax(w0 @ np.clip(out["mu_hat"], 0, 1)))] - Rs.min()
            spent[s] = out["spent"]
    se = lambda x: float(x.std(ddof=1) / np.sqrt(reps)) if reps > 1 else 0.0
    return {"family": fam, "panel": key, "proxy_role": role, "W": wk, "budget": b, "arm": arm,
            "labels_allocated": budget, "labels_spent_mean": float(spent.mean()), "replicates": reps,
            "excess_minimax": float(mm.mean()), "excess_minimax_se": se(mm), "excess_nominal_selector": float(nom.mean()),
            "excess_singleton_W": float(sing.mean()), "p_eps_optimal": float(np.mean(mm <= 0.01)),
            "seconds": round(time.time() - t0, 1), "_reps": mm}


def diagnostics(fam, key, role):
    panel, lam, r, n_dev, w0 = cc.setting(fam, key, role)
    mu = panel.true_cell_means()
    out = {"K": int(mu.shape[1]), "G": int(mu.shape[0]), "items": int(panel.Y.shape[0]), "dev_lambda": lam,
           "dev_within_cell_r": r, "dev_labels": n_dev}
    nom = int(np.argmax(w0 @ mu))
    for wk in cc.cfg()["W"]:
        V = cc.W_vertices(w0, wk)
        R = regret_vertices(mu, V)
        out[f"{wk}_n_vertices"] = int(len(V))
        out[f"{wk}_oracle_minimax_regret"] = float(R.min())
        out[f"{wk}_robust_value"] = float(R[nom] - R.min())
        out[f"{wk}_nominal_is_minimax"] = bool(nom == int(np.argmin(R)))
        out[f"{wk}_distinct_vertex_winners"] = int(len(set((V @ mu).argmax(axis=1).tolist())))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", type=int)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--families", nargs="*")
    a = ap.parse_args()
    raw = cc.CFG.read_bytes()
    cfg = cc.cfg()
    h = hashlib.sha256(raw).hexdigest()
    reps = a.replicates or cfg["replicates"]
    fams = a.families or ["esa", "mqm"]
    settings = [(f, k, r) for f in fams for k in (cfg["panels"]["esa"]["lps"] if f == "esa" else cfg["panels"]["mqm"])
                for r in cfg["proxy_roles"]]
    full = reps == cfg["replicates"] and set(fams) == {"esa", "mqm"}
    run_id = f"cc-{time.strftime('%Y%m%d')}-{h[:8]}" + ("" if full else f"-smoke{reps}")
    fixes = cfg["fixes"]
    tasks = []
    for si, (f, k, r) in enumerate(settings):
        for wi, wk in enumerate(cfg["W"]):
            for bi, b in enumerate(cfg["budgets"]):
                base = 10**8 * (si + 1) + 10**7 * wi + 10**5 * bi        # shared across arms
                for arm, spec in cfg["arms"].items():
                    tasks.append((f, k, r, wk, b, arm, spec, fixes, reps, base))
                if f == "esa" and r == "primary_metric" and wk == "hull" and b == 0.05:
                    m = cfg["mechanism_ablation"]
                    for v, fx in m["variants"].items():
                        tasks.append((f, k, r, wk, b, f"mech_{v}", {**m["arm"], **fx}, {}, reps, base))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=cc.ROOT).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=cc.ROOT).stdout.strip())
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(run_task, tasks, chunksize=1))
    diag = {f"{f}|{k}|{r}": diagnostics(f, k, r) for f, k, r in settings}
    npz = {}
    for row in rows:
        npz["|".join(str(row[c]) for c in ("family", "panel", "proxy_role", "W", "budget", "arm"))] = row.pop("_reps")
    T = cc.ROOT / "artifacts" / "tables"
    pd.DataFrame(rows).to_csv(T / f"{run_id}.csv", index=False)
    np.savez_compressed(T / f"{run_id}_reps.npz", **npz)
    (T / f"{run_id}_diag.json").write_text(json.dumps(diag, indent=1))
    rd = cc.ROOT / "artifacts" / "runs" / run_id
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "manifest.json").write_text(json.dumps({
        "run_id": run_id, "config_sha256": h, "declaration": load_declaration()["_hashes"], "git_commit": commit,
        "git_dirty": dirty, "replicates": reps, "workers": a.workers, "tasks": len(tasks),
        "seeds": "replay seed = 1e8*(setting+1) + 1e7*W_index + 1e5*budget_index + rep, shared across arms; policy seed = rep",
        "seconds": round(time.time() - t0, 1)}, indent=1))
    print(run_id, f"{len(tasks)} tasks, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
