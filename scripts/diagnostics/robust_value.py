"""Evaluator-side: value of robust selection on each fixed panel (ARIS round 1 request).

value = R_W(nominal winner) - R_W(minimax choice), on the [0,1] utility scale, for both declared W shapes.
Usage: uv run python -I scripts/diagnostics/robust_value.py
"""
import importlib.util
from pathlib import Path

import numpy as np

from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull, l1_ball_vertices

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rr", ROOT / "scripts" / "run_replication.py")
rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)
cfg = rr._cfg()
rows = [("esa", lp) for lp in cfg["settings"]["blocks"]["esa"]["lps"]] + [("mqm_l1", k) for k in cfg["settings"]["blocks"]["mqm_l1"]["panels"]]
print(f"{'panel':22s} {'hull: R(nom)-R*':>16s} {'L1: R(nom)-R*':>14s}  nominal==minimax (hull, L1)")
for blk, key in rows:
    panel, *_, w0, _ = rr.setting(blk, key, "primary_metric")
    mu = panel.true_cell_means()
    nom = int(np.argmax(w0 @ mu))
    out = []
    for V in (emphasis_hull(w0, .5), l1_ball_vertices(w0, .4, .05)):
        R = regret_vertices(mu, V)
        out.append((R[nom] - R.min(), nom == int(np.argmin(R))))
    print(f"{blk + '|' + key:22s} {out[0][0]:16.4f} {out[1][0]:14.4f}  {out[0][1]}, {out[1][1]}")
