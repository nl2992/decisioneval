"""Corrected cycle, document-cluster bootstrap for the primary test (configs/pilot/corrected_cycle.yaml).

Usage: uv run python -I scripts/run_cluster_bootstrap.py [--resamples N] [--replays M] [--workers W]
Each draw b resamples documents (within domain, all systems together) in all 9 ESA pairs jointly, then
recomputes truth, the nominal mix, W and the leave-one-pair-out lambda, and runs the 4 primary arms for
M paired replays per pair. Output: artifacts/tables/ccboot-<date>-<config hash8>.csv, one row per (b, pair, arm).
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import os
import sys
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I drops the script dir; cycle_common is ours
import cycle_common as cc  # noqa: E402
from decisioneval.objectives.regret.exact import regret_vertices

ROLE = "primary_metric"


@functools.lru_cache(maxsize=1)                # one joint draw per worker at a time (memory)
def draw(b):
    lps = cc.cfg()["panels"]["esa"]["lps"]
    return {lp: cc.resample_panel(cc.esa_panel(lp, ROLE), np.random.default_rng([b, i, 2027])) for i, lp in enumerate(lps)}


def task(args):
    b, lp, reps = args
    cfg = cc.cfg()
    panel, lam, _, _, w0 = cc.setting("esa", lp, ROLE, panels_override=draw(b))
    V = cc.W_vertices(w0, "hull")
    R = regret_vertices(panel.true_cell_means(), V)
    budget = int(np.floor(0.05 * panel.Y.size))
    arms = cfg["cluster_bootstrap"]["arms"]
    ex = {a: [] for a in arms}
    for s in range(reps):
        for a in arms:
            out = cc.run_arm(cfg["arms"][a], cc.replay(panel, budget, 10**7 * (b + 1) + 10**4 * cfg["panels"]["esa"]["lps"].index(lp) + s),
                             V, lam, w0, s, cfg["fixes"])
            ex[a].append(cc.excess(out["mu_hat"], R, V, w0)[0])
    return [{"b": b, "pair": lp, "arm": a, "excess": float(np.mean(v)), "lam": lam} for a, v in ex.items()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resamples", type=int)
    ap.add_argument("--replays", type=int)
    ap.add_argument("--workers", type=int, default=8)   # 23 workers ran out of RAM on 16 GB
    a = ap.parse_args()
    cfg = cc.cfg()
    bc = cfg["cluster_bootstrap"]
    B, M = a.resamples or bc["resamples"], a.replays or bc["replays_per_resample"]
    h = hashlib.sha256(cc.CFG.read_bytes()).hexdigest()
    full = B == bc["resamples"] and M == bc["replays_per_resample"]
    run_id = f"ccboot-{time.strftime('%Y%m%d')}-{h[:8]}" + ("" if full else f"-smoke{B}x{M}")
    tasks = [(b, lp, M) for b in range(B) for lp in cfg["panels"]["esa"]["lps"]]   # b-major keeps draw() cache hits
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        rows = [r for chunk in ex.map(task, tasks, chunksize=9) for r in chunk]
    pd.DataFrame(rows).to_csv(cc.ROOT / "artifacts" / "tables" / f"{run_id}.csv", index=False)
    print(run_id, f"{len(tasks)} tasks, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
