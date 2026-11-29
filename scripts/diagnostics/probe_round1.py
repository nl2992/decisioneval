"""Exploratory, evaluator-side diagnosis of the en-cs failure (notes/encs_probe.md). Not a policy; tunes nothing.

For each setting of repl-20261129-64e2f133 at 5%: how many cells round 1 of Zouhar/Ao leaves empty, which
systems they belong to, and where the oracle minimax choice sits.
Usage: uv run python -I scripts/diagnostics/probe_round1.py
"""
import importlib.util
from pathlib import Path

import numpy as np

from decisioneval.allocation.baselines import _allocate
from decisioneval.objectives.regret.exact import regret_vertices

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rr", ROOT / "scripts" / "run_replication.py")
rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)

for lp in rr._cfg()["settings"]["blocks"]["esa"]["lps"]:
    panel, lam, *_ , w0, V = rr.setting("esa", lp, "primary_metric")
    G, K = len(w0), panel.Y.shape[1]
    B = int(np.floor(0.05 * panel.Y.size))
    n1 = _allocate(np.ones((G, K)), B // 10)
    R = regret_vertices(panel.true_cell_means(), V)
    best = int(np.argmin(R))
    empty_sys = sorted(set(np.where(n1 == 0)[1].tolist()))
    print(f"{lp:6s} K={K} G={G} cells={G*K} round1={B//10} empty={int((n1==0).sum())} "
          f"systems with an empty cell={empty_sys} oracle choice={best} (empty cells: {int((n1[:, best]==0).sum())})")
