"""WMT pilot runner (configs/pilot/wmt_pilot.yaml). Usage:
    uv run python -I scripts/run_wmt_pilot.py [--replicates N] [--workers W] [--limit-settings S]

Reads WMT through the hash-checked loaders. Gold is used only by the evaluator side of this script
(true cell means, oracle regret, dev-panel lambda). Policies see a PolicyView.
Outputs (run ID wmt-pilot-<date>-<config hash8>):
  artifacts/tables/<run_id>.csv            one row per setting x budget x arm (committed)
  artifacts/tables/<run_id>_reps.npz       per-replicate excess regret (primary, singleton) for paired CIs
  artifacts/tables/<run_id>_diag.json      go/no-go diagnostics and dev-lambda per setting
  artifacts/runs/<run_id>/manifest.json    hashes, commit, seeds, timing (gitignored)
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from decisioneval.allocation import baselines
from decisioneval.allocation.robust.dbaa import dbaa
from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.datasets.wmt.loader import load_wmt_panel
from decisioneval.declaration import load_declaration
from decisioneval.estimators.ppi.residual import lam_within_cell
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull, nominal_from_counts
from decisioneval.replay import Replay

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "pilot" / "wmt_pilot.yaml"


@functools.lru_cache(maxsize=None)
def setting(panel_key: str, role: str):
    cfg = yaml.safe_load(CFG.read_bytes())
    decl = load_declaration()
    pc = cfg["settings"]["panels"][panel_key]
    panel = load_wmt_panel(pc["year"], pc["lp"], pc["gold"], proxy_role=role, decl=decl)
    dev = load_wmt_panel(pc["dev"]["year"], pc["dev"]["lp"], pc["gold"], proxy_role=role, decl=decl)
    K = dev.Y.shape[1]
    lam, r = lam_within_cell(dev.F, dev.Y, dev.strata[:, None] * K + np.arange(K)[None, :])
    w0 = nominal_from_counts(np.bincount(panel.strata))
    V = emphasis_hull(w0, cfg["W"]["primary"]["rho"])
    return panel, float(lam), float(r), int(dev.Y.size), w0, V


def run_task(args):
    panel_key, role, b, arm, reps, cfg, seed_base = args
    panel, lam, _, _, w0, V = setting(panel_key, role)
    mu = panel.true_cell_means()                       # evaluator side
    Vs = {"primary": V, "singleton": w0[None, :]}
    R = {w: regret_vertices(mu, VV) for w, VV in Vs.items()}
    spec = dict(cfg["arms"][arm])
    fn = spec.pop("fn")
    budget = int(np.floor(b * panel.Y.size))
    ex = {w: np.zeros(reps) for w in Vs}
    choices = np.zeros(panel.Y.shape[1], int)
    sq, cert = [], 0
    t0 = time.time()
    if fn == "proxy_only":
        Fm = np.stack([panel.F[panel.strata == g].mean(axis=0) for g in range(len(w0))])
        for w, VV in Vs.items():
            ex[w][:] = R[w][int(np.argmin(regret_vertices(Fm, VV)))] - R[w].min()
        choices[int(np.argmin(regret_vertices(Fm, V)))] = reps
    else:
        for s in range(reps):
            view = Replay(panel, budget=budget, seed=seed_base + s, keep_ledger=False).view
            if fn == "uniform_ppi":
                use = spec.get("use_proxy", True)
                out = uniform_ppi(view, V, delta=cfg["delta"], eps=cfg["epsilon"], seed=s, certificate="contrast_y",
                                  use_proxy=use, lam=lam if use else None, pilot_per_cell=0)
                cert += out["status"] == "CERTIFIED"
            elif fn == "dbaa":
                out = dbaa(view, V, lam=lam, delta=cfg["delta"], eps=cfg["epsilon"], seed=s, **spec)
                cert += out["status"] == "CERTIFIED"
            else:
                out = getattr(baselines, fn)(view, V, lam=lam, seed=s, **spec)
            mh = np.clip(out["mu_hat"], 0, 1)
            for w, VV in Vs.items():
                ex[w][s] = R[w][int(np.argmin(regret_vertices(mh, VV)))] - R[w].min()
            choices[out["choice"]] += 1
            sq.append(float(((out["mu_hat"] - mu) ** 2).mean()))
    return {"setting": f"{panel_key}|{role}", "panel": panel_key, "proxy_role": role, "budget": b, "arm": arm,
            "labels": budget, "replicates": reps, "excess_regret_primary": float(ex["primary"].mean()),
            "excess_regret_primary_se": float(ex["primary"].std(ddof=1) / np.sqrt(reps)) if reps > 1 else 0.0,
            "excess_regret_singleton": float(ex["singleton"].mean()),
            "p_eps_optimal_primary": float(np.mean(ex["primary"] <= cfg["epsilon"])),
            "mse": float(np.mean(sq)) if sq else None, "cert_rate_eps": cert / reps if fn in ("uniform_ppi", "dbaa") else None,
            "modal_choice_share": float(choices.max() / reps), "seconds": round(time.time() - t0, 1),
            "_reps": {w: ex[w] for w in Vs}}


def diagnostics(panel_key, role):
    panel, lam, r, n_dev, w0, V = setting(panel_key, role)
    mu = panel.true_cell_means()
    U = V @ mu
    R = regret_vertices(mu, V)
    Fm = np.stack([panel.F[panel.strata == g].mean(axis=0) for g in range(len(w0))])
    Rp = regret_vertices(mu, V)
    return {"K": int(mu.shape[1]), "G": int(mu.shape[0]), "items": int(panel.Y.shape[0]),
            "cell_sizes": np.bincount(panel.strata).tolist(), "strata": panel.strata_names, "proxy": panel.meta["proxy"],
            "dev_lambda": lam, "dev_within_cell_r": r, "dev_n": n_dev, "nominal_w": w0.round(4).tolist(),
            "oracle_minimax_regret": float(R.min()),
            "n_distinct_vertex_winners": int(len(set(U.argmax(axis=1).tolist()))),
            "nominal_winner_is_minimax_choice": bool(int((w0 @ mu).argmax()) == int(R.argmin())),
            "proxy_only_excess_regret": float(Rp[int(np.argmin(regret_vertices(Fm, V)))] - R.min()),
            "second_best_regret_gap": float(np.sort(R)[1] - R.min())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", type=int)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--limit-settings", type=int)
    a = ap.parse_args()
    raw = CFG.read_bytes()
    cfg = yaml.safe_load(raw)
    h = hashlib.sha256(raw).hexdigest()
    reps = a.replicates or cfg["replicates"]
    settings = [(p, r) for p in cfg["settings"]["panels"] for r in cfg["settings"]["proxy_roles"]][: a.limit_settings]
    run_id = f"wmt-pilot-{time.strftime('%Y%m%d')}-{h[:8]}" + ("" if reps == cfg["replicates"] and not a.limit_settings else f"-smoke{reps}")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=ROOT).stdout.strip())
    tasks = []
    for si, (p, r) in enumerate(settings):
        for bi, b in enumerate(cfg["budgets"]):
            for arm in cfg["arms"]:
                tasks.append((p, r, b, arm, reps, cfg, 10**7 * (si + 1) + 10**5 * bi))   # same seeds for every arm
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(run_task, tasks, chunksize=1))
    diag = {f"{p}|{r}": diagnostics(p, r) for p, r in settings}
    reps_npz = {}
    for row in rows:
        for w, arr in row.pop("_reps").items():
            reps_npz[f"{row['setting']}|{row['budget']}|{row['arm']}|{w}"] = arr
    tdir = ROOT / "artifacts" / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(tdir / f"{run_id}.csv", index=False)
    np.savez_compressed(tdir / f"{run_id}_reps.npz", **reps_npz)
    (tdir / f"{run_id}_diag.json").write_text(json.dumps(diag, indent=1))
    rdir = ROOT / "artifacts" / "runs" / run_id
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "manifest.json").write_text(json.dumps({
        "run_id": run_id, "config": str(CFG.relative_to(ROOT)), "config_sha256": h, "declaration": load_declaration()["_hashes"],
        "git_commit": commit, "git_dirty": dirty, "replicates": reps, "settings": settings, "workers": a.workers,
        "seeds": "replay seed = 1e7*(setting+1) + 1e5*budget_index + rep, shared across arms; policy seed = rep",
        "seconds": round(time.time() - t0, 1)}, indent=1))
    print(run_id, f"{len(tasks)} tasks, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
