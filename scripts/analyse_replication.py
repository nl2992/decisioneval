"""Declared analysis of the replication run (configs/pilot/replication.yaml, `claims`).

Usage: uv run python -I scripts/analyse_replication.py <run_id>
Writes artifacts/tables/<run_id>_claims.csv (one row per claim x block x proxy x pair) and prints the verdicts.
Paired CIs use per-replicate excess regret with shared replay seeds (conditional on each panel).
"""
import json
import sys
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
run = sys.argv[1]
T = ROOT / "artifacts" / "tables"
d = pd.read_csv(T / f"{run}.csv")
R = np.load(T / f"{run}_reps.npz")
diag = json.loads((T / f"{run}_diag.json").read_text())
labelled = ["ppi_devlam", "human_uniform", "dbaa_mr", "dbaa_d3", "zouhar_r10", "zouhar_r20", "ao_lucb", "neyman", "asi"]
pd.set_option("display.width", 220)


def reps(s, b, a, w="primary"):
    return R[f"{s}|{b}|{a}|{w}"]


def sign_p(k, n):            # one-sided P(X >= k), X ~ Bin(n, 1/2)
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n


def paired(s, b, treat, comp):
    t, c = reps(s, b, treat), reps(s, b, comp)
    dd = t - c
    se = dd.std(ddof=1) / np.sqrt(len(dd))
    return {"treat_mean": t.mean(), "comp_mean": c.mean(), "diff": dd.mean(), "ci_lo": dd.mean() - 1.96 * se,
            "ci_hi": dd.mean() + 1.96 * se, "rel_reduction": -dd.mean() / c.mean() if c.mean() > 0 else np.nan}


print("== diagnostics")
dg = pd.DataFrame(diag).T
print(dg[["K", "G", "n_vertices", "dev_lambda", "target_lambda_oracle", "dev_within_cell_r", "oracle_minimax_regret",
          "n_distinct_vertex_winners", "nominal_winner_is_minimax_choice", "proxy_only_excess_regret",
          "second_best_regret_gap"]].to_string())

rows = []
for claim, treat, comp in [("H1", "zouhar_r10", "neyman"), ("H1b", "zouhar_r10", "ppi_devlam"),
                           ("H4", "dbaa_mr", "zouhar_r10"), ("H3", "ppi_devlam", "human_uniform")]:
    for s in d.setting.unique():
        blk, key, role = s.split("|")
        for b in sorted(d.budget.unique()):
            rows.append({"claim": claim, "block": blk, "panel": key, "proxy": role, "budget": b, "treat": treat,
                         "comp": comp, **paired(s, b, treat, comp)})
C = pd.DataFrame(rows)
C.to_csv(T / f"{run}_claims.csv", index=False)

print("\n== confirmatory H1 / H1b (block esa, primary_metric, budget .05)")
ps = {}
for claim in ("H1", "H1b"):
    x = C[(C.claim == claim) & (C.block == "esa") & (C.proxy == "primary_metric") & (C.budget == 0.05)]
    k, n = int((x["diff"] < 0).sum()), len(x)
    ps[claim] = sign_p(k, n)
    sup = k >= 7 and x.rel_reduction.mean() >= 0.10
    print(x[["panel", "treat_mean", "comp_mean", "diff", "ci_lo", "ci_hi", "rel_reduction"]].round(4).to_string(index=False))
    print(f"{claim}: better on {k}/{n} pairs; CI excludes 0 (better) on {(x.ci_hi < 0).sum()}; "
          f"mean rel. reduction {x.rel_reduction.mean():+.1%}; sign-test p = {ps[claim]:.4f}; "
          f"declared rule -> {'SUPPORTED' if sup else 'NOT_SUPPORTED'}\n")
order = sorted(ps, key=ps.get)
holm = {c: min(1.0, max(ps[o] * (len(ps) - i) for i, o in enumerate(order[: order.index(c) + 1]))) for c in ps}
print("Holm-adjusted sign-test p:", {c: round(v, 4) for c, v in holm.items()})

print("\n== alongside: H1 / H1b / H4 summary by block x proxy x budget (pairs better / n, mean rel. reduction)")
g = C[C.claim.isin(["H1", "H1b", "H4"])].groupby(["claim", "block", "proxy", "budget"])
print(g.apply(lambda x: pd.Series({"better": f"{(x['diff'] < 0).sum()}/{len(x)}", "sig_better": int((x.ci_hi < 0).sum()),
                                   "sig_worse": int((x.ci_lo > 0).sum()), "mean_rel": round(x.rel_reduction.mean(), 3)}),
              include_groups=False).to_string())

print("\n== class view at .05: best focusing arm vs best variance arm per setting (mean excess regret)")
foc, var = ["zouhar_r10", "dbaa_mr", "ao_lucb"], ["neyman", "asi"]
p5 = d[d.budget == 0.05].pivot_table(index="setting", columns="arm", values="excess_regret_primary")
cv = pd.DataFrame({"best_focus": p5[foc].min(axis=1), "best_var": p5[var].min(axis=1), "uniform": p5["ppi_devlam"]})
print(cv.round(4).to_string()); print(f"focusing < variance in {(cv.best_focus < cv.best_var).sum()}/{len(cv)} settings")

print("\n== H2 proxy-only (budget .05, all settings)")
h2 = pd.DataFrame({"proxy_only": p5["proxy_only"], "best_labelled": p5[labelled].min(axis=1), "human_uniform": p5["human_uniform"]})
h2["po_minus_best"] = h2.proxy_only - h2.best_labelled
h2["oracle_R"] = [diag[s]["oracle_minimax_regret"] for s in h2.index]
h2["dev_r"] = [diag[s]["dev_within_cell_r"] for s in h2.index]
h2["target_r"] = [diag[s]["target_within_cell_r"] for s in h2.index]
print(h2.round(4).to_string())
print(f"proxy-only <= best labelled arm in {(h2.po_minus_best <= 0).sum()}/{len(h2)}; <= human-only in "
      f"{(h2.proxy_only <= h2.human_uniform).sum()}/{len(h2)}")
for c in ("oracle_R", "dev_r", "target_r"):
    print(f"Spearman(po_minus_best, {c}) = {h2.po_minus_best.corr(h2[c], method='spearman'):+.2f}")

print("\n== H3 lambda transfer (budget .05)")
x = C[(C.claim == "H3") & (C.budget == 0.05)].copy()
x["setting"] = x.block + "|" + x.panel + "|" + x.proxy
x["lam_gap"] = [abs(diag[s]["dev_lambda"] - diag[s]["target_lambda_oracle"]) for s in x.setting]
x["dev_lam"] = [diag[s]["dev_lambda"] for s in x.setting]
x["target_lam"] = [diag[s]["target_lambda_oracle"] for s in x.setting]
print(x[["setting", "dev_lam", "target_lam", "lam_gap", "diff", "ci_lo", "ci_hi"]].round(4).to_string(index=False))
print(f"PPI worse than human-only (CI excludes 0) in {(x.ci_lo > 0).sum()}/{len(x)}; better in {(x.ci_hi < 0).sum()}/{len(x)}; "
      f"Spearman(diff, |lam gap|) = {x['diff'].corr(x.lam_gap, method='spearman'):+.2f}")
