"""Stage 1 synthetic coverage grid. It runs configs/stress/synthetic_grid.yaml in parallel.

Usage: uv run python -I scripts/run_synthetic_grid.py [--config PATH] [--replicates N] [--workers W] [--limit C]

Outputs (the run ID is synth-<date>-<config hash>):
  artifacts/runs/<run_id>/manifest.json   config hash, git commit, seeds, timing (gitignored)
  artifacts/tables/<run_id>.csv           one row per condition x budget (committed)
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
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
from decisioneval.estimators.ppi.residual import lam_within_cell
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull
from decisioneval.replay import Replay
from decisioneval.simulation import synthetic_panel

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "stress" / "synthetic_grid.yaml"


def conditions(cfg):
    out = []
    m = cfg["main"]
    for K, G, n, pname in itertools.product(m["K"], m["G"], m["n_per_group"], m["proxy"]):
        out.append({"family": "main", "K": K, "G": G, "n_per_group": n, "proxy_name": pname, "control": None})
    c = cfg["controls"]
    for ctl in ("near_tied", "dominant"):
        for pname in c["control_proxies"]:
            out.append({"family": "control", "K": 10, "G": 4, "n_per_group": 500, "proxy_name": pname, "control": ctl})
    for gap in c.get("dominance_sweep", {}).get("dominant_gap", []):
        out.append({"family": "control", "K": 10, "G": 4, "n_per_group": 500, "proxy_name": "unbiased",
                    "control": f"dominance_{gap}", "dominant_gap": gap})
    return out


def make_panel(cond, cfg, seed):
    rng = np.random.default_rng(seed + 7)
    spec = dict(cfg["main"]["proxy"][cond["proxy_name"]])
    kw = {"proxy": spec.pop("proxy"), "proxy_noise": spec.pop("proxy_noise", 0.5)}
    if spec.get("arm_bias") == "normal_sd_0.5":
        kw["arm_bias"] = rng.normal(0, 0.5, cond["K"])
    if spec.get("group_bias") == "normal_sd_0.5":
        kw["group_bias"] = rng.normal(0, 0.5, cond["G"])
    if cond["control"] and cond["control"].startswith("dominance_"):
        kw["dominant_gap"] = cond["dominant_gap"]
    elif cond["control"]:
        kw.update(cfg["controls"][cond["control"]])
    return synthetic_panel(K=cond["K"], G=cond["G"], n_per_group=cond["n_per_group"], seed=seed, **kw)


def run_condition(args):
    idx, cond, cfg, reps = args
    t0 = time.time()
    panel = make_panel(cond, cfg, seed=1000 + idx)
    mu = panel.true_cell_means()
    G = cond["G"]
    Vs = {"primary": emphasis_hull(np.ones(G) / G, cfg["W"]["primary"]["rho"]), "singleton": np.ones((1, G)) / G}
    R = {w: regret_vertices(mu, V) for w, V in Vs.items()}
    F_mean = np.stack([panel.F[panel.strata == g].mean(axis=0) for g in range(G)])
    labelled = [a for a in cfg["arms"] if a != "proxy_only"]
    arm_kw = {"ppi_uniform": {"use_proxy": True}, "human_uniform": {"use_proxy": False}}
    dev = {}
    if "ppi_devlam" in labelled:      # amendment 02: lam from a fresh, disjoint dev panel
        dp = make_panel(cond, cfg, seed=500000 + idx)
        cell = dp.strata[:, None] * dp.Y.shape[1] + np.arange(dp.Y.shape[1])[None, :]
        dev["lam"], dev["r"] = lam_within_cell(dp.F, dp.Y, cell)
        arm_kw["ppi_devlam"] = {"use_proxy": True, "lam": dev["lam"]}
        for arm, rule in (("dbaa_d3", "decision"), ("dbaa_d2", "all_pairs")):
            arm_kw[arm] = {"lam": dev["lam"], "rule": rule, **cfg.get("dbaa", {})}
        for arm, spec in cfg.get("comparators", {}).items():
            arm_kw[arm] = {"lam": dev["lam"], **{k: v for k, v in spec.items() if k != "fn"}}
            if arm == "oracle_neyman":     # evaluator-side diagnostic: true residual s.d. per cell
                Z = panel.Y - dev["lam"] * panel.F
                arm_kw[arm]["sigma_true"] = np.stack([Z[panel.strata == g].std(axis=0) for g in range(G)])
    certs = cfg.get("certificates", ["rectangle"])
    eps_all = [cfg["epsilon"]] + cfg.get("epsilon_sensitivity", [])
    U_true = Vs["primary"] @ mu
    D_true = U_true[:, :, None] - U_true[:, None, :]
    rows = []
    for b in cfg["budgets"]:
        budget = b * panel.Y.size
        acc = {arm: {"cov": 0, "cert": 0, "false_cert": 0, "empty": 0, "err": [], "excess": {w: [] for w in Vs},
                     "cb": {k: [] for k in certs}, "ccov": {k: 0 for k in certs}} for arm in labelled}
        for s in range(reps):
            for arm in labelled:
                view = Replay(panel, budget=budget, seed=10**6 * idx + s, keep_ledger=False).view
                if arm in cfg.get("comparators", {}):
                    fn = getattr(baselines, cfg["comparators"][arm]["fn"])
                    out = fn(view, Vs["primary"], seed=s, **arm_kw[arm])
                    out["cert"], out["empty"] = {}, np.array([False])
                elif arm.startswith("dbaa"):
                    out = dbaa(view, Vs["primary"], delta=cfg["delta"], eps=cfg["epsilon"], seed=s, **arm_kw[arm])
                    out["cert"] = {"contrast_y": (out["status"], out["excess_bound"], out["Dlo"], out["Dhi"])}
                    out["empty"] = np.array([out["empty_contrast"]])
                else:
                    out = uniform_ppi(view, Vs["primary"], pilot_per_cell=cfg["pilot_per_cell"], delta=cfg["delta"],
                                      eps=cfg["epsilon"], seed=s, certificate=certs[0], **arm_kw[arm])
                a = acc[arm]
                a["cov"] += bool(((out["L"] <= mu) & (mu <= out["U"])).all()) if "L" in out else 0
                a["empty"] += bool(out["empty"].any())
                a["err"].append(out["mu_hat"] - mu)
                mh = np.clip(out["mu_hat"], 0, 1)
                for w, V in Vs.items():
                    ch = int(np.argmin(regret_vertices(mh, V)))
                    a["excess"][w].append(R[w][ch] - R[w].min())
                for k in certs:
                    if k not in out["cert"]:
                        continue
                    a["cb"][k].append(out["cert"][k][1])
                    if k.startswith("contrast"):
                        lo, hi = out["cert"][k][2:]
                        a["ccov"][k] += bool(((lo <= D_true + 1e-12) & (D_true <= hi + 1e-12)).all())
                cert = out.get("status") == "CERTIFIED"
                a["cert"] += cert
                a["false_cert"] += cert and (R["primary"][out["choice"]] - R["primary"].min() > cfg["epsilon"])
        for arm, a in acc.items():
            ex = np.array(a["excess"]["primary"])
            extra = {}
            if "certificates" in cfg:
                for k in certs:
                    if not a["cb"][k]:
                        continue
                    cb = np.array(a["cb"][k])
                    extra[f"{k}_median_bound"] = float(np.median(cb))
                    if k.startswith("contrast"):
                        extra[f"{k}_contrast_coverage"] = a["ccov"][k] / reps
                    for e in eps_all:
                        extra[f"{k}_cert_eps{e:g}"] = float(np.mean(cb <= e))
                        extra[f"{k}_false_cert_eps{e:g}"] = float(np.mean((cb <= e) & (ex > e)))
            if "ppi_devlam" in acc and arm != "ppi_devlam":        # paired by replay seed
                dd = ex - np.array(acc["ppi_devlam"]["excess"]["primary"])
                extra["excess_diff_vs_devlam"] = float(dd.mean())
                extra["excess_diff_vs_devlam_se"] = float(dd.std(ddof=1) / np.sqrt(reps))
            E = np.array(a["err"])
            se = E.std(axis=0, ddof=1) / np.sqrt(reps)
            z = np.abs(E.mean(axis=0)) / np.where(se > 0, se, np.inf)
            rows.append({**{k: v for k, v in cond.items()}, "budget": b, "arm": arm, "replicates": reps,
                         "labels": int(budget),
                         "simultaneous_coverage": a["cov"] / reps if not arm.startswith("dbaa") else None, "certification_rate": a["cert"] / reps,
                         "false_certificate_rate": a["false_cert"] / reps, "empty_interval_rate": a["empty"] / reps,
                         "excess_regret_primary": float(np.mean(a["excess"]["primary"])),
                         "excess_regret_singleton": float(np.mean(a["excess"]["singleton"])),
                         "p_eps_optimal_primary": float(np.mean(np.array(a["excess"]["primary"]) <= cfg["epsilon"])),
                         "mse": float((E ** 2).mean()), "max_abs_bias_z": float(z.max()),
                         "mean_bias_z2": float((z[np.isfinite(z)] ** 2).mean()),   # ~1 if unbiased in every cell
                         "max_abs_bias_z_null95": float(np.sqrt(2 * np.log(2 * z.size / 0.05))),  # rough null bound
                         "oracle_regret_primary": float(R["primary"].min()),
                         "dev_lam": dev.get("lam") if arm == "ppi_devlam" else None,
                         "dev_r": dev.get("r") if arm == "ppi_devlam" else None, **extra})
        ch_p = int(np.argmin(regret_vertices(F_mean, Vs["primary"])))
        ch_s = int(np.argmin(regret_vertices(F_mean, Vs["singleton"])))
        rows.append({**cond, "budget": b, "arm": "proxy_only", "replicates": 1, "labels": 0,
                     "excess_regret_primary": float(R["primary"][ch_p] - R["primary"].min()),
                     "excess_regret_singleton": float(R["singleton"][ch_s] - R["singleton"].min()),
                     "oracle_regret_primary": float(R["primary"].min())})
    for r in rows:
        r["seconds"] = round(time.time() - t0, 1)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(CFG))
    ap.add_argument("--replicates", type=int)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--limit", type=int, help="run only the first C conditions (smoke)")
    a = ap.parse_args()
    cfg_path = Path(a.config).resolve()
    raw = cfg_path.read_bytes()
    cfg = yaml.safe_load(raw)
    reps = a.replicates or cfg["replicates"]
    h = hashlib.sha256(raw).hexdigest()
    conds = conditions(cfg)[: a.limit]
    run_id = f"synth-{time.strftime('%Y%m%d')}-{h[:8]}" + ("" if reps == cfg["replicates"] and not a.limit else f"-smoke{reps}")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=ROOT).stdout.strip())
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        results = list(ex.map(run_condition, [(i, c, cfg, reps) for i, c in enumerate(conds)]))
    df = pd.DataFrame([r for rows in results for r in rows])
    out_dir = ROOT / "artifacts" / "runs" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / "artifacts" / "tables").mkdir(parents=True, exist_ok=True)
    df.to_csv(ROOT / "artifacts" / "tables" / f"{run_id}.csv", index=False)
    (out_dir / "manifest.json").write_text(json.dumps({
        "run_id": run_id, "config": str(cfg_path.relative_to(ROOT)), "config_sha256": h, "git_commit": commit,
        "git_dirty": dirty, "replicates": reps, "conditions": len(conds), "workers": a.workers,
        "seeds": "panel seed = 1000 + condition index; replay seed = 1e6 * idx + rep; policy seed = rep; dev panel seed = 500000 + idx",
        "seconds": round(time.time() - t0, 1)}, indent=1))
    print(run_id, f"{len(conds)} conditions, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
