"""Replication runner for the empirical-finding pivot (configs/pilot/replication.yaml). Usage:
    uv run python -I scripts/run_replication.py [--replicates N] [--workers W] [--blocks esa mqm_l1]

Same replay, arms and seeds scheme as scripts/run_wmt_pilot.py. Differences:
  * block `esa`: lam is fitted leave-one-pair-out over the other ESA pairs (amendment 02);
  * block `mqm_l1`: every policy and the evaluator use the secondary W (L1 ball r = .4, floor .05).
Gold is used only on the evaluator side (true cell means, oracle regret, dev lam, target lam diagnostic).
Outputs (run ID repl-<date>-<config hash8>) go to artifacts/tables like the pilot runner.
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
from decisioneval.objectives.weights.sets import emphasis_hull, l1_ball_vertices, nominal_from_counts
from decisioneval.replay import Replay

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "pilot" / "replication.yaml"


def _cfg():
    return yaml.safe_load(CFG.read_bytes())


def _cells(p):
    K = p.Y.shape[1]
    return p.strata[:, None] * K + np.arange(K)[None, :]


@functools.lru_cache(maxsize=None)
def _esa_panel(lp, role):
    c = _cfg()["settings"]["blocks"]["esa"]
    return load_wmt_panel(c["year"], lp, "esa", proxy_role=role, decl=load_declaration())


def _W(w0, kind):
    w = _cfg()["W"][kind]
    if w["type"] == "emphasis_hull":
        return emphasis_hull(w0, w["rho"])
    return l1_ball_vertices(w0, w["radius"], w["floor"])


@functools.lru_cache(maxsize=None)
def setting(block, key, role):
    """Return (panel, dev lam, dev r, dev n, w0, V). Dev data never overlaps the target pair."""
    cfg = _cfg()
    b = cfg["settings"]["blocks"][block]
    decl = load_declaration()
    if block == "esa":
        panel = _esa_panel(key, role)
        F, Y, C, off = [], [], [], 0
        for lp in b["lps"]:
            if lp == key:
                continue
            d = _esa_panel(lp, role)
            F.append(d.F.ravel()); Y.append(d.Y.ravel()); C.append(_cells(d).ravel() + off)
            off += int(_cells(d).max()) + 1
        lam, r = lam_within_cell(np.concatenate(F), np.concatenate(Y), np.concatenate(C))
        n_dev = int(sum(len(f) for f in F))
    else:
        pc = b["panels"][key]
        panel = load_wmt_panel(pc["year"], pc["lp"], b["gold"], proxy_role=role, decl=decl)
        dev = load_wmt_panel(pc["dev"]["year"], pc["dev"]["lp"], b["gold"], proxy_role=role, decl=decl)
        lam, r = lam_within_cell(dev.F, dev.Y, _cells(dev))
        n_dev = int(dev.Y.size)
    w0 = nominal_from_counts(np.bincount(panel.strata))
    return panel, float(lam), float(r), n_dev, w0, _W(w0, b["W"])


def run_task(args):
    block, key, role, b, arm, reps, cfg, seed_base = args
    panel, lam, _, _, w0, V = setting(block, key, role)
    mu = panel.true_cell_means()                       # evaluator side
    Vs = {"primary": V, "singleton": w0[None, :]}      # "primary" = the block's declared W
    R = {w: regret_vertices(mu, VV) for w, VV in Vs.items()}
    spec = dict(cfg["arms"][arm])
    fn = spec.pop("fn")
    budget = int(np.floor(b * panel.Y.size))
    ex = {w: np.zeros(reps) for w in Vs}
    t0 = time.time()
    if fn == "proxy_only":
        Fm = np.stack([panel.F[panel.strata == g].mean(axis=0) for g in range(len(w0))])
        for w, VV in Vs.items():
            ex[w][:] = R[w][int(np.argmin(regret_vertices(Fm, VV)))] - R[w].min()
    else:
        for s in range(reps):
            view = Replay(panel, budget=budget, seed=seed_base + s, keep_ledger=False).view
            if fn == "uniform_ppi":
                use = spec.get("use_proxy", True)
                out = uniform_ppi(view, V, delta=cfg["delta"], eps=cfg["epsilon"], seed=s, certificate="contrast_y",
                                  use_proxy=use, lam=lam if use else None, pilot_per_cell=0)
            elif fn == "dbaa":
                out = dbaa(view, V, lam=lam, delta=cfg["delta"], eps=cfg["epsilon"], seed=s, **spec)
            else:
                out = getattr(baselines, fn)(view, V, lam=lam, seed=s, **spec)
            mh = np.clip(out["mu_hat"], 0, 1)
            for w, VV in Vs.items():
                ex[w][s] = R[w][int(np.argmin(regret_vertices(mh, VV)))] - R[w].min()
    return {"block": block, "setting": f"{block}|{key}|{role}", "panel": key, "proxy_role": role, "budget": b, "arm": arm,
            "labels": budget, "replicates": reps, "excess_regret_primary": float(ex["primary"].mean()),
            "excess_regret_primary_se": float(ex["primary"].std(ddof=1) / np.sqrt(reps)) if reps > 1 else 0.0,
            "excess_regret_singleton": float(ex["singleton"].mean()),
            "p_eps_optimal_primary": float(np.mean(ex["primary"] <= cfg["epsilon"])),
            "seconds": round(time.time() - t0, 1), "_reps": ex}


def diagnostics(block, key, role):
    panel, lam, r, n_dev, w0, V = setting(block, key, role)
    mu = panel.true_cell_means()
    R = regret_vertices(mu, V)
    Fm = np.stack([panel.F[panel.strata == g].mean(axis=0) for g in range(len(w0))])
    lam_t, r_t = lam_within_cell(panel.F, panel.Y, _cells(panel))     # evaluator-only diagnosis of H3
    return {"block": block, "K": int(mu.shape[1]), "G": int(mu.shape[0]), "items": int(panel.Y.shape[0]),
            "n_vertices": int(len(V)), "dev_lambda": lam, "dev_within_cell_r": r, "dev_n": n_dev,
            "target_lambda_oracle": float(lam_t), "target_within_cell_r": float(r_t),
            "oracle_minimax_regret": float(R.min()),
            "n_distinct_vertex_winners": int(len(set((V @ mu).argmax(axis=1).tolist()))),
            "nominal_winner_is_minimax_choice": bool(int((w0 @ mu).argmax()) == int(R.argmin())),
            "proxy_only_excess_regret": float(R[int(np.argmin(regret_vertices(Fm, V)))] - R.min()),
            "second_best_regret_gap": float(np.sort(R)[1] - R.min())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", type=int)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--blocks", nargs="*")
    a = ap.parse_args()
    raw = CFG.read_bytes()
    cfg = yaml.safe_load(raw)
    h = hashlib.sha256(raw).hexdigest()
    reps = a.replicates or cfg["replicates"]
    blocks = cfg["settings"]["blocks"]
    use = a.blocks or list(blocks)
    settings = []
    for bk in use:
        keys = blocks[bk]["lps"] if bk == "esa" else list(blocks[bk]["panels"])
        settings += [(bk, k, r) for k in keys for r in cfg["settings"]["proxy_roles"]]
    full = reps == cfg["replicates"] and set(use) == set(blocks)
    run_id = f"repl-{time.strftime('%Y%m%d')}-{h[:8]}" + ("" if full else f"-smoke{reps}")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=ROOT).stdout.strip())
    tasks = [(bk, k, r, b, arm, reps, cfg, 10**7 * (si + 1) + 10**5 * bi)        # same seeds for every arm
             for si, (bk, k, r) in enumerate(settings) for bi, b in enumerate(cfg["budgets"]) for arm in cfg["arms"]]
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(run_task, tasks, chunksize=1))
    diag = {f"{bk}|{k}|{r}": diagnostics(bk, k, r) for bk, k, r in settings}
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
