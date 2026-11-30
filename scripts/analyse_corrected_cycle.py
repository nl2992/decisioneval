"""Declared analysis of the corrected cycle (configs/pilot/corrected_cycle.yaml, `primary_test`).

Usage: uv run python -I scripts/analyse_corrected_cycle.py <cc run_id> <ccboot run_id>
Writes artifacts/tables/<cc run_id>_primary.csv and _secondary.csv and prints the verdict.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "artifacts" / "tables"
run, boot = sys.argv[1], sys.argv[2]
d = pd.read_csv(T / f"{run}.csv")
R = np.load(T / f"{run}_reps.npz")
diag = json.loads((T / f"{run}_diag.json").read_text())
bt = pd.read_csv(T / f"{boot}.csv")
pd.set_option("display.width", 230)
COMPS = ["ppi_uniform", "neyman_w", "score_rank"]
LAB = ["human_uniform", "ppi_uniform", "neyman", "neyman_w", "score_rank", "regret_rank"]


def reps(fam, p, role, w, b, arm):
    return R[f"{fam}|{p}|{role}|{w}|{b}|{arm}"]


print("== budget accounting: allocated vs mean spent (labelled arms)")
lab = d[d.arm.isin(LAB)]
print(f"rows with spent != allocated: {int((lab.labels_spent_mean != lab.labels_allocated).sum())} of {len(lab)}")

print("\n== PRIMARY TEST: ESA x MetricX x hull x 5%")
cell = d[(d.family == "esa") & (d.proxy_role == "primary_metric") & (d.W == "hull") & (d.budget == 0.05)]
pairs = list(dict.fromkeys(cell.panel))
prim, verdicts = [], {}
B = bt.pivot_table(index=["b", "pair"], columns="arm", values="excess")
for c in COMPS:
    rows = []
    for p in pairs:
        rr, cp = reps("esa", p, "primary_metric", "hull", 0.05, "regret_rank"), reps("esa", p, "primary_metric", "hull", 0.05, c)
        dd = cp - rr
        se = dd.std(ddof=1) / np.sqrt(len(dd))
        rows.append({"comparison": c, "pair": p, "e_rr": rr.mean(), "e_comp": cp.mean(), "improvement": dd.mean(),
                     "ci_lo": dd.mean() - 1.96 * se, "ci_hi": dd.mean() + 1.96 * se,
                     "rel_reduction": dd.mean() / cp.mean() if cp.mean() > 0 else np.nan})
    x = pd.DataFrame(rows)
    stat = (B[c] - B["regret_rank"]).groupby(level="b").mean()
    lb = float(np.quantile(stat, 1 / 60))
    k, rel = int((x.improvement > 0).sum()), float(x.rel_reduction.mean())
    ok = k >= 7 and rel >= 0.10 and lb > 0
    verdicts[c] = ok
    print(x.drop(columns="comparison").round(4).to_string(index=False))
    print(f"vs {c}: better on {k}/9; mean relative reduction {rel:+.1%}; mean abs improvement {x.improvement.mean():+.4f}; "
          f"bootstrap ({len(stat)} draws) mean {stat.mean():+.4f}, one-sided 98.33% LB {lb:+.4f} -> {'PASS' if ok else 'FAIL'}\n")
    prim.append(x.assign(boot_lb=lb, boot_mean=stat.mean(), passes=ok))
pd.concat(prim).to_csv(T / f"{run}_primary.csv", index=False)
print("PRIMARY VERDICT:", "SUPPORTED" if all(verdicts.values()) else
      f"NOT SUPPORTED (passes: {[c for c, v in verdicts.items() if v] or 'none'})")

print("\n== mechanism ablation (ESA x MetricX x hull x 5%): mean excess regret, original zouhar r10 regret ranking")
m = cell[cell.arm.str.startswith("mech_") | cell.arm.isin(["regret_rank", "ppi_uniform", "neyman_w"])]
print(m.pivot_table(index="panel", columns="arm", values="excess_minimax").round(4).to_string())

print("\n== secondary: regret_rank vs each comparator by family x proxy x W x budget (better/n, mean rel. reduction)")
sec = []
for (fam, role, w, b), g in d.groupby(["family", "proxy_role", "W", "budget"]):
    pv = g.pivot_table(index="panel", columns="arm", values="excess_minimax")
    for c in COMPS + ["neyman", "human_uniform"]:
        rel = ((pv[c] - pv.regret_rank) / pv[c]).replace([np.inf, -np.inf], np.nan)
        sec.append({"family": fam, "proxy": role, "W": w, "budget": b, "comparison": c,
                    "better": f"{int((pv.regret_rank < pv[c]).sum())}/{len(pv)}", "mean_rel": round(rel.mean(), 3),
                    "proxy_only_le_best_labelled": f"{int((pv.proxy_only <= pv[LAB].min(axis=1)).sum())}/{len(pv)}"})
S = pd.DataFrame(sec)
S.to_csv(T / f"{run}_secondary.csv", index=False)
print(S.pivot_table(index=["family", "proxy", "W", "budget"], columns="comparison", values="mean_rel", aggfunc="first").round(3).to_string())

print("\n== score_rank vs regret_rank: is the gain from allocation or from the final selector? (ESA, MetricX, hull)")
for b in (0.05, 0.10, 0.20):
    g = d[(d.family == "esa") & (d.proxy_role == "primary_metric") & (d.W == "hull") & (d.budget == b)].set_index(["panel", "arm"])
    sr = g.xs("score_rank", level="arm"); rr = g.xs("regret_rank", level="arm")
    print(f"{b:.2f}: score_rank minimax-selector {sr.excess_minimax.mean():.4f}, nominal-selector {sr.excess_nominal_selector.mean():.4f}; "
          f"regret_rank minimax-selector {rr.excess_minimax.mean():.4f}, nominal-selector {rr.excess_nominal_selector.mean():.4f}")

print("\n== value of robust selection per panel (evaluator side) vs the best arm's excess at 5%")
for s, g in diag.items():
    fam, p, role = s.split("|")
    if role != "primary_metric":
        continue
    best = d[(d.family == fam) & (d.panel == p) & (d.proxy_role == role) & (d.W == "hull") & (d.budget == 0.05) & d.arm.isin(LAB)].excess_minimax.min()
    print(f"{p:12s} hull value {g['hull_robust_value']:.4f} (nominal==minimax {g['hull_nominal_is_minimax']}), "
          f"L1 value {g['l1_robust_value']:.4f}; best labelled excess at 5% {best:.4f}; dev labels {g['dev_labels']}")
