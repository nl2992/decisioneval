"""Decision-Boundary Audit Allocation (DBAA), two-stage fixed-budget design (spec §6.1, §7: D2/D3).

Stage 1 spends a fraction `stage1_frac` of the budget uniformly over cells. From those draws it gets:
  * residual variances s2[g, k] of Z = Y - lam F, shrunk toward the pooled value and floored;
  * contrast estimates D1[v, j, m] = U_j(v) - U_m(v) and simultaneous bounds at delta/2;
  * stage-1 regret estimates R1(m) = max_v max_j D1_jm(v) (0 if m beats everyone) and their s.e.
    (that of the arg-max contrast);
  * a plausible set P = {m : R1(m) - z se(m) <= min_k R1(k) + z se(k)}. This is an allocation
    screen only. It uses variance-based s.e., not the Hoeffding bounds, which at stage-1 sizes
    exclude nobody, and it never affects validity.
Stage 2 spends the rest to minimise a convex surrogate:
  D3 ("decision"):  max over near-active contrasts c = (v, j, m), m in P, D1_c >= R1(m) - z sd_c, of
                    Var(D_c) / max(gap_m, tau)^2, where gap_m = |R1(m) - R1(m*)| for m != m* = argmin R1
                    and gap_m* = the smallest gap among the other plausible systems. Budget goes to the
                    contrasts that set each contender's regret, weighted by how close the contest is.
  D2 ("all_pairs"): max over all pairs and vertices of Var(D_jm(v)), unweighted (ablation).
with Var(D_jm(v)) = sum_g v_g^2 (s2[g, j]/n[g, j] + s2[g, m]/n[g, m]) and a per-cell floor
n >= floor_frac * (uniform stage-2 share), so no system is ever dropped on stage-1 noise alone.
It is solved through its dual. For a fixed mixture p over contrasts, the optimal n is closed-form
(n_i = max(floor, eta * sqrt(q_i)), q_i = sum_c p_c a_ci). Exponentiated-gradient steps on p
approach the saddle point, and the n iterates are averaged before integer rounding.

Validity: conditional on stage 1, the stage-2 counts are fixed and the draws are independent and
uniform. So the stage-2 contrast bound at delta/2 is valid, and so is the stage-1 bound at delta/2.
Their intersection is valid at delta. The decision uses the pooled PPI estimate over both stages.
Because n2 depends on stage-1 data, that pooled estimate is not claimed unbiased; bias is reported.

The function receives only a PolicyView. lam must be fixed in advance (e.g. from a dev panel).
"""
from __future__ import annotations

import numpy as np

from decisioneval.certification import contrast_bounds, certify_contrast
from decisioneval.objectives.regret.exact import regret_vertices


def _contrast_index(K, nV, pairs):
    """Return (v, j, m) arrays for every vertex and every listed pair."""
    pairs = np.asarray(pairs, int).reshape(-1, 2)
    v = np.repeat(np.arange(nV), len(pairs))
    jm = np.tile(pairs, (nV, 1))
    return v, jm[:, 0], jm[:, 1]


def minimax_allocation(A: np.ndarray, budget: float, floor: np.ndarray, iters: int = 300, step: float = 2.0):
    """Approximately minimise max_c sum_i A[c, i] / n_i  subject to  sum_i n_i = budget, n >= floor (continuous).

    A has shape (C, I) and is non-negative. Returns the averaged continuous n of shape (I,).
    """
    C, I = A.shape
    if C == 0 or budget <= floor.sum():
        return np.maximum(floor, budget / I if C == 0 else floor)
    p = np.full(C, 1.0 / C)
    n_avg = np.zeros(I)
    for t in range(iters):
        q = np.sqrt(np.maximum(p @ A, 1e-300))
        lo, hi = 0.0, budget / max(q.max(), 1e-300) * 2 + 1.0     # bisection on eta: sum max(floor, eta q) = budget
        for _ in range(60):
            eta = 0.5 * (lo + hi)
            if np.maximum(floor, eta * q).sum() > budget:
                hi = eta
            else:
                lo = eta
        n = np.maximum(floor, lo * q)
        n *= budget / n.sum()
        n_avg += (n - n_avg) / (t + 1)
        val = A @ (1.0 / n)
        p *= np.exp(step * val / max(val.max(), 1e-300))
        p /= p.sum()
    return n_avg


def _round_budget(x: np.ndarray, total: int, floor_int: np.ndarray) -> np.ndarray:
    """Round x down to integers >= floor_int, then hand out the remainder by largest fractional part."""
    n = np.maximum(np.floor(x).astype(int), floor_int)
    while n.sum() > total:                                   # floors can overshoot; trim the largest cells
        n[np.argmax(n - floor_int)] -= 1
    rem = total - n.sum()
    if rem > 0:
        order = np.argsort(-(x - np.floor(x)))
        n[order[:rem]] += 1
    return n


def dbaa(view, V: np.ndarray, *, lam, rule: str = "decision", stage1_frac: float = 0.3, floor_frac: float = 0.25,
         tau: float = 0.02, z_screen: float = 2.0, var_floor: float = 0.01, shrink: float = 5.0, delta: float = 0.05, eps: float = 0.01,
         seed: int = 0) -> dict:
    if rule not in ("decision", "all_pairs"):
        raise ValueError(rule)
    G, K = view.G, view.K
    V = np.atleast_2d(np.asarray(V, float))
    lam = np.clip(np.broadcast_to(np.asarray(lam, float), (G, K)).copy(), 0.0, 1.0)
    if np.any(view.audit_cost != 1):
        raise NotImplementedError("DBAA currently assumes unit audit cost")
    cells = [(g, m) for g in range(G) for m in range(K)]
    Fbar = np.array([[view.F[view.cell_items[(g, m)], m].mean() for m in range(K)] for g in range(G)])

    # ---- stage 1: uniform ----
    n1 = np.full((G, K), int(np.floor(stage1_frac * view.remaining / (G * K))))
    Zs = {}
    for g, m in cells:
        if n1[g, m] > 0:
            items, y = view.audit_cell(g, m, int(n1[g, m]), stage="stage1")
            Zs[(g, m)] = [(items, y)]
    z1 = np.zeros((G, K))
    y1 = np.zeros((G, K))
    s2 = np.full((G, K), np.nan)
    for (g, m), parts in Zs.items():
        items, y = parts[0]
        z = y - lam[g, m] * view.F[items, m]
        z1[g, m], y1[g, m] = z.mean(), y.mean()
        s2[g, m] = z.var(ddof=1) if len(z) > 1 else np.nan
    pooled = np.nanmean(s2) if np.isfinite(s2).any() else 0.25
    s2 = np.where(np.isfinite(s2), (n1 * np.nan_to_num(s2) + shrink * pooled) / (n1 + shrink), pooled)
    s2 = np.maximum(s2, var_floor)
    mu1 = lam * Fbar + z1
    lo1, hi1 = contrast_bounds(y1, n1, 1.0, V, delta / 2)
    plausible = np.arange(K)

    # ---- stage 2: allocation ----
    B2 = int(view.remaining)
    floor_int = np.full(G * K, int(np.floor(floor_frac * B2 / (G * K))))
    nV = V.shape[0]
    allv, allj, allm = _contrast_index(K, nV, [(j, m) for j in range(K) for m in range(K) if j != m])
    U1 = V @ mu1
    D1 = U1[allv, allj] - U1[allv, allm]                       # D_jm(v): j beats m by this at v
    sd = np.sqrt((V[allv] ** 2 * (s2[:, allj].T / np.maximum(n1[:, allj].T, 1)
                                  + s2[:, allm].T / np.maximum(n1[:, allm].T, 1))).sum(1))
    if rule == "all_pairs":                                     # D2: every pair at every vertex, unweighted
        keep = allj < allm
        wts = np.ones(keep.sum())
    else:                                                       # D3: near-active contrasts of plausible systems
        R1 = np.zeros(K)
        seR = np.zeros(K)
        for m in range(K):
            sel = allm == m
            k = np.argmax(D1[sel])
            if D1[sel][k] > 0:
                R1[m], seR[m] = D1[sel][k], sd[sel][k]
        plaus = R1 - z_screen * seR <= (R1 + z_screen * seR).min()
        plausible = np.flatnonzero(plaus)
        best = int(np.argmin(R1))
        gap = np.abs(R1 - R1[best])
        others = gap[plaus & (np.arange(K) != best)]
        gap[best] = others.min() if others.size else np.inf
        near = (D1 >= R1[allm] - z_screen * sd) & plaus[allm]
        keep = near & np.isfinite(gap[allm])
        wts = 1.0 / np.maximum(gap[allm[keep]], tau) ** 2
    vi, ji, mi = allv[keep], allj[keep], allm[keep]
    if len(vi) == 0:                                            # decision settled at stage 1: spread uniformly
        n2 = _round_budget(np.full(G * K, B2 / (G * K)), B2, floor_int).reshape(G, K)
        A = np.zeros((0, G * K))
    else:
        A = np.zeros((len(vi), G, K))
        r = np.arange(len(vi))
        A[r, :, ji] += (V[vi] ** 2) * s2[:, ji].T              # contrast c loads cells (g, j_c) and (g, m_c)
        A[r, :, mi] += (V[vi] ** 2) * s2[:, mi].T
        A = (A * np.reshape(wts, (-1, 1, 1))).reshape(len(vi), G * K)
        x = minimax_allocation(A, B2, floor_int.astype(float))
        n2 = _round_budget(x, B2, floor_int).reshape(G, K)

    # ---- stage 2 draws, pooled estimate, certificate ----
    y2 = np.zeros((G, K))
    zsum = z1 * n1
    for g, m in cells:
        if n2[g, m] > 0:
            items, y = view.audit_cell(g, m, int(n2[g, m]), stage="final")
            y2[g, m] = y.mean()
            zsum[g, m] += (y - lam[g, m] * view.F[items, m]).sum()
    n_tot = n1 + n2
    mu_hat = lam * Fbar + np.where(n_tot > 0, zsum / np.maximum(n_tot, 1), 0.0)
    choice = int(np.argmin(regret_vertices(np.clip(mu_hat, 0, 1), V)))
    lo2, hi2 = contrast_bounds(y2, n2, 1.0, V, delta / 2)
    Dlo, Dhi = np.maximum(lo1, lo2), np.minimum(hi1, hi2)
    status, bound = certify_contrast(choice, Dlo, Dhi, eps)
    return {"choice": choice, "mu_hat": mu_hat, "n1": n1, "n2": n2, "n": n_tot, "lam": lam, "plausible": plausible,
            "status": status, "excess_bound": bound, "Dlo": Dlo, "Dhi": Dhi, "empty_contrast": bool((Dlo > Dhi + 1e-12).any()),
            "spent": view.spent, "n_contrasts": int(A.shape[0]),
            "diag": {"mu1": mu1, "R1": R1 if rule == "decision" else None, "seR": seR if rule == "decision" else None}}


# ---------------------------------------------------------------------------------------------
# DBAA-MR: multi-round refocusing (redesign after grid v5; developed on dev panels only).
# Round 1 is uniform. Before each later round it re-estimates (pooled PPI over all draws so far),
# re-screens contenders and recomputes the D3 near-active contrast set and weights. It then solves
# the D3 minimax problem for the CUMULATIVE allocation at the end of the round and spends the
# round's batch on the cells furthest below that target (largest-deficit tracking, as in Ao et al.
# Alg. 1), with a uniform exploration share. No certificate is claimed: the per-round adaptivity
# makes fixed-n bounds invalid (the two-stage `dbaa` is the certified variant).
# ---------------------------------------------------------------------------------------------

def d3_matrix(mu: np.ndarray, s2: np.ndarray, n: np.ndarray, V: np.ndarray, z_screen: float, tau: float):
    """Return A (C x G*K) for the D3 surrogate at the current state, or an empty array if the decision is settled."""
    G, K = mu.shape
    allv, allj, allm = _contrast_index(K, V.shape[0], [(j, m) for j in range(K) for m in range(K) if j != m])
    U = V @ mu
    D = U[allv, allj] - U[allv, allm]
    nn = np.maximum(n, 1)
    sd = np.sqrt((V[allv] ** 2 * (s2[:, allj].T / nn[:, allj].T + s2[:, allm].T / nn[:, allm].T)).sum(1))
    R = np.zeros(K)
    seR = np.zeros(K)
    for m in range(K):
        sel = allm == m
        k = np.argmax(D[sel])
        if D[sel][k] > 0:
            R[m], seR[m] = D[sel][k], sd[sel][k]
    plaus = R - z_screen * seR <= (R + z_screen * seR).min()
    best = int(np.argmin(R))
    gap = np.abs(R - R[best])
    others = gap[plaus & (np.arange(K) != best)]
    gap[best] = others.min() if others.size else np.inf
    keep = (D >= R[allm] - z_screen * sd) & plaus[allm] & np.isfinite(gap[allm])
    vi, ji, mi = allv[keep], allj[keep], allm[keep]
    if len(vi) == 0:
        return np.zeros((0, G * K))
    wts = 1.0 / np.maximum(gap[mi], tau) ** 2
    A = np.zeros((len(vi), G, K))
    r = np.arange(len(vi))
    A[r, :, ji] += (V[vi] ** 2) * s2[:, ji].T
    A[r, :, mi] += (V[vi] ** 2) * s2[:, mi].T
    return (A * wts[:, None, None]).reshape(len(vi), G * K)


def dbaa_mr(view, V: np.ndarray, *, lam, rounds: int = 10, first_frac: float | None = None, explore: float = 0.1,
            z_screen: float = 1.0, tau: float = 0.02, iters: int = 80, seed: int = 0, **_) -> dict:
    from decisioneval.allocation.baselines import _Acc, _allocate, _uniform_stage, _out
    V = np.atleast_2d(np.asarray(V, float))
    acc = _Acc(view, lam)
    G, K = acc.G, acc.K
    B = int(view.remaining)
    first = int(B * (first_frac if first_frac is not None else 1.0 / rounds))
    _uniform_stage(acc, first, "round1")
    rest = B - first
    per = rest // max(rounds - 1, 1)
    for r in range(1, rounds):
        batch = per if r < rounds - 1 else int(view.remaining)
        if batch <= 0:
            continue
        T = acc.n.sum() + batch
        A = d3_matrix(acc.mu(), acc.sd() ** 2, acc.n, V, z_screen, tau)
        if A.shape[0] == 0:
            target = np.full(G * K, T / (G * K))
        else:
            target = minimax_allocation(A, float(T), np.zeros(G * K), iters=iters)
        deficit = np.maximum(target.reshape(G, K) - acc.n, 0)
        n_focus = int(round((1 - explore) * batch))
        w = deficit if deficit.sum() > 0 else np.ones((G, K))
        n = _allocate(w, n_focus) + _allocate(np.ones((G, K)), batch - n_focus)
        for g in range(G):
            for m in range(K):
                acc.draw(g, m, n[g, m], f"round{r + 1}")
    return _out(acc, V)
