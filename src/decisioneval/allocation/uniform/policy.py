"""D0 baseline: a small pilot sets lam for each cell, then the rest of the budget is spread
uniformly over the cells and the PPI estimate is computed from the final draws only (spec §6.1, §7).

The function receives a `PolicyView` and nothing else, so it cannot touch gold that it did not buy.
"""
from __future__ import annotations

import numpy as np

from decisioneval.certification import certify, certify_contrast, contrast_bounds, hoeffding_bounds
from decisioneval.estimators.ppi.residual import lam_from_pilot, ppi_mean
from decisioneval.objectives.regret.exact import regret_vertices


def uniform_ppi(view, V: np.ndarray, *, pilot_per_cell: int = 5, delta: float = 0.05, eps: float = 0.01,
                use_proxy: bool = True, seed: int = 0, lam=None,
                certificate: str = "rectangle", spend_all: bool = False) -> dict:
    """Run the D0 baseline. spend_all (amendment 04) spends the B mod cells remainder too.

    use_proxy=False forces lam = 0, giving the human-only baseline. Pilot labels are charged
    to the budget, but only the final draws enter the estimate. This keeps the final sample
    independent of lam, conditional on the pilot.

    lam (a scalar or a G x K array, fixed in advance, e.g. from a dev panel; amendment 02)
    skips the pilot, so the whole budget goes to final draws.

    certificate is one of:
      "rectangle"     v1.0 per-cell Hoeffding rectangles on the PPI estimates
      "contrast_y"    amendment 03 primary: pair x vertex Hoeffding on plain Y means (range 1)
      "contrast_ppi"  ablation: pair x vertex Hoeffding on PPI residuals (range 1 + lam)
    Every option is computed and returned under "cert". `status` and `excess_bound` follow the chosen one.
    """
    rng = np.random.default_rng(seed)
    G, K = view.G, view.K
    fixed = lam is not None
    if fixed:
        if not use_proxy:
            raise ValueError("lam given with use_proxy=False")
        lam = np.clip(np.broadcast_to(np.asarray(lam, float), (G, K)).copy(), 0.0, 1.0)
    else:
        lam = np.zeros((G, K))
    if use_proxy and not fixed and pilot_per_cell > 0:
        for g in range(G):
            for m in range(K):
                pool = view.cell_items[(g, m)]
                items = rng.choice(pool, size=min(pilot_per_cell, len(pool)), replace=False)
                y = view.audit(items, m, stage="pilot")
                lam[g, m] = lam_from_pilot(view.F[items, m], y)
    # Split the remaining budget into equal per-cell counts (cost-aware), rounding down.
    per_cell_cost = view.audit_cost[None, :].repeat(G, 0)
    n = np.floor(view.remaining / per_cell_cost.sum() * np.ones((G, K))).astype(int)
    if spend_all:        # amendment 04: hand out the B mod cells remainder at random (unit cost only)
        if np.any(view.audit_cost != 1):
            raise NotImplementedError("spend_all assumes unit audit cost")
        extra = int(view.remaining) - int(n.sum())
        if extra > 0:
            n.ravel()[np.random.default_rng([int(seed), 405]).choice(G * K, size=extra, replace=False)] += 1
    mu_hat = np.zeros((G, K))
    ybar = np.zeros((G, K))
    for g in range(G):
        for m in range(K):
            pool = view.cell_items[(g, m)]
            if n[g, m] == 0:
                continue
            items, y = view.audit_cell(g, m, int(n[g, m]), stage="final")
            mu_hat[g, m] = ppi_mean(view.F[pool, m], view.F[items, m], y, lam[g, m])
            ybar[g, m] = float(np.mean(y))
    L, U, empty = hoeffding_bounds(mu_hat, n, lam, delta)
    choice = int(np.argmin(regret_vertices(np.clip(mu_hat, 0, 1), V)))
    cert = {"rectangle": certify(choice, L, U, V, eps)}
    for name, est, r in (("contrast_y", ybar, 1.0), ("contrast_ppi", mu_hat, 1.0 + lam)):
        Dlo, Dhi = contrast_bounds(est, n, r, V, delta)
        cert[name] = certify_contrast(choice, Dlo, Dhi, eps) + (Dlo, Dhi)
    status, bound = cert[certificate][:2]
    return {"choice": choice, "mu_hat": mu_hat, "ybar": ybar, "n": n, "lam": lam, "L": L, "U": U, "empty": empty,
            "status": status, "excess_bound": bound, "cert": cert, "spent": view.spent}
