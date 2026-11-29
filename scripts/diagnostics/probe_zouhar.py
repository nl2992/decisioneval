"""Exploratory, evaluator-side: trace Zouhar 1/rank on one ESA pair and compare a coverage counterfactual.

Variant `cover`: round 1 gets max(B // rounds, G*K) labels, so every cell has at least one label before
ranking starts; later rounds share the rest. This is a diagnosis, not a declared arm.
Usage: uv run python -I scripts/diagnostics/probe_zouhar.py [reps]
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

from decisioneval.allocation import baselines as bl
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.replay import Replay

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rr", ROOT / "scripts" / "run_replication.py")
rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)
reps = int(sys.argv[1]) if len(sys.argv) > 1 else 200


def zouhar_trace(view, V, lam, rounds=10, cover=False):
    acc = bl._Acc(view, lam)
    B = int(view.remaining)
    first = max(B // rounds, acc.G * acc.K) if cover else B // rounds
    per = (B - first) // (rounds - 1)
    bl._uniform_stage(acc, first, "round1")
    ranks = []
    for r in range(1, rounds):
        total = per if r < rounds - 1 else int(view.remaining)
        Rhat = regret_vertices(np.clip(acc.mu(), 0, 1), V)
        rank = np.argsort(np.argsort(Rhat, kind="stable"), kind="stable") + 1
        ranks.append(rank)
        n = bl._allocate(np.tile(1.0 / rank, (acc.G, 1)), total)
        for g in range(acc.G):
            for m in range(acc.K):
                acc.draw(g, m, n[g, m], f"round{r + 1}")
    return acc, np.array(ranks)


for lp in rr._cfg()["settings"]["blocks"]["esa"]["lps"]:
    panel, lam, *_, w0, V = rr.setting("esa", lp, "primary_metric")
    Rtrue = regret_vertices(panel.true_cell_means(), V)
    best = int(np.argmin(Rtrue))
    B = int(np.floor(0.05 * panel.Y.size))
    res = {}
    for cover in (False, True):
        ex, rk1, nbest, empty_end = [], [], [], []
        for s in range(reps):
            view = Replay(panel, budget=B, seed=7_000_000 + s, keep_ledger=False).view
            acc, ranks = zouhar_trace(view, V, lam, cover=cover)
            ex.append(Rtrue[bl._choice(acc.mu(), V)] - Rtrue.min())
            rk1.append(ranks[0][best]); nbest.append(acc.n[:, best].sum()); empty_end.append((acc.n[:, best] == 0).sum())
        res[cover] = (np.mean(ex), np.mean(rk1), np.mean(nbest), np.mean(empty_end))
    a, c = res[False], res[True]
    print(f"{lp:6s} K={panel.Y.shape[1]:2d} best={best:2d} | as declared: excess {a[0]:.4f}, best's rank after r1 {a[1]:.1f}, "
          f"labels on best {a[2]:.0f}/{B}, empty best cells at end {a[3]:.1f} | cover: excess {c[0]:.4f}, rank {c[1]:.1f}, "
          f"labels {c[2]:.0f}, empty {c[3]:.1f}")
