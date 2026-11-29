"""Simultaneous Hoeffding rectangles and the excess-regret certificate (spec §6.1–6.2).

This is a validity reference, not a new theorem. On the event that every cell interval
covers mu, for any data-dependent choice m_hat:
    excess_regret(m_hat) <= R_upper(m_hat) - min_j R_lower(j)
"""
from __future__ import annotations

import numpy as np


def hoeffding_bounds(mu_hat: np.ndarray, n: np.ndarray, lam: np.ndarray, delta: float):
    """Compute simultaneous (1 - delta) intervals for every cell, with a union bound over the K*G cells.

    mu_hat, n and lam all have shape (G, K). Each residual Y - lam F lies in [-lam, 1], a
    range of width 1 + lam. Cells with n == 0 get the interval [0, 1].
    Returns (L, U, empty). empty flags any cell whose clipped interval is empty, which signals
    non-coverage. Such cells are flagged rather than silently repaired.
    """
    G, K = mu_hat.shape
    with np.errstate(divide="ignore", invalid="ignore"):
        b = (1 + lam) * np.sqrt(np.log(2 * K * G / delta) / (2 * n))
    lo, hi = mu_hat - b, mu_hat + b
    empty = (n > 0) & ((hi < 0) | (lo > 1))
    L = np.where(n > 0, np.clip(lo, 0, 1), 0.0)
    U = np.where(n > 0, np.clip(hi, 0, 1), 1.0)
    return L, U, empty


def regret_bounds(L: np.ndarray, U: np.ndarray, V: np.ndarray, c: np.ndarray | None = None):
    """Compute R_lower and R_upper, each of shape (K,), from cell bounds of shape (G, K) and W vertices of shape (nV, G).

    The gap is exactly 0 when j = m. For j != m, the gap U_j - U_m is bounded below by
    v·(L_j - U_m) and above by v·(U_j - L_m), each minus (c_j - c_m).
    """
    G, K = L.shape
    c = np.zeros(K) if c is None else np.asarray(c, float)
    dc = c[:, None] - c[None, :]                                      # dc[j, m] = c_j - c_m
    lo = np.einsum("vg,gjm->vjm", V, L[:, :, None] - U[:, None, :]) - dc[None]
    hi = np.einsum("vg,gjm->vjm", V, U[:, :, None] - L[:, None, :]) - dc[None]
    idx = np.arange(K)
    lo[:, idx, idx] = 0.0
    hi[:, idx, idx] = 0.0
    return lo.max(axis=(0, 1)), hi.max(axis=(0, 1))


def certify(m_hat: int, L, U, V, eps: float, c=None):
    """Return (status, excess_upper_bound). status is "CERTIFIED" only when the bound is <= eps."""
    R_lo, R_hi = regret_bounds(L, U, V, c)
    bound = float(R_hi[m_hat] - R_lo.min())
    return ("CERTIFIED" if bound <= eps else "UNRESOLVED"), bound


# ---------------------------------------------------------------------------------------------
# Amendment 03: contrast (pair x vertex) certificate. It bounds each gap the certificate uses,
#   D_jm(v) = sum_g v_g (mu_gj - mu_gm) - (c_j - c_m),
# directly, rather than through per-cell rectangles. Its estimate is a weighted sum of
# independent bounded draws. Hoeffding over K(K-1)/2 pairs x |V| vertices, two-sided:
#   |D_hat - D| <= sqrt(log(2N/delta)/2 * sum_g v_g^2 (r_gj^2/n_gj + r_gm^2/n_gm)),
# where r is the per-draw range: 1 for plain Y means, 1 + lam for PPI residuals. lam must be
# fixed before the final draws.
# The true regret R(m) = max_v max_j D_jm(v) is exact at the vertices, so on the simultaneous
# event R_lo <= R <= R_hi for every m, and the excess-regret bound for any data-dependent
# m_hat follows as before.
# ---------------------------------------------------------------------------------------------

def contrast_bounds(est: np.ndarray, n: np.ndarray, rng_width, V: np.ndarray, delta: float, c=None):
    """Return simultaneous (Dlo, Dhi), each of shape (nV, K, K): bounds on D[v, j, m] = U_j(v) - U_m(v).

    est has shape (G, K): unbiased cell estimates from final draws. n has shape (G, K).
    rng_width is a scalar or (G, K) array of per-draw ranges. A cell with n == 0 makes every
    contrast that puts weight on it vacuous (clipped to [-1, 1]).
    """
    G, K = est.shape
    V = np.atleast_2d(np.asarray(V, float))
    c = np.zeros(K) if c is None else np.asarray(c, float)
    r2 = np.broadcast_to(np.asarray(rng_width, float), (G, K)) ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(n > 0, r2 / np.where(n > 0, n, 1), np.inf)        # per-cell variance proxy
    U = V @ np.where(n > 0, est, 0.0)                                  # (nV, K)
    dc = c[:, None] - c[None, :]
    D = U[:, :, None] - U[:, None, :] - dc[None]
    with np.errstate(invalid="ignore"):
        S = (V ** 2) @ np.where(np.isinf(s), 0.0, s)                   # (nV, K)
        bad = (V > 0).astype(float) @ np.isinf(s).astype(float) > 0    # weight on an unaudited cell
    N = max(1, K * (K - 1) // 2) * V.shape[0]
    hw = np.sqrt(np.log(2 * N / delta) / 2 * (S[:, :, None] + S[:, None, :]))
    hw = np.where(bad[:, :, None] | bad[:, None, :], np.inf, hw)
    lo = np.maximum(D - hw, -1 - dc[None])
    hi = np.minimum(D + hw, 1 - dc[None])
    idx = np.arange(K)
    lo[:, idx, idx] = 0.0
    hi[:, idx, idx] = 0.0
    return lo, hi


def certify_contrast(m_hat: int, Dlo: np.ndarray, Dhi: np.ndarray, eps: float):
    """Return (status, excess_upper_bound) from simultaneous contrast bounds."""
    R_lo, R_hi = Dlo.max(axis=(0, 1)), Dhi.max(axis=(0, 1))
    bound = float(R_hi[m_hat] - R_lo.min())
    return ("CERTIFIED" if bound <= eps else "UNRESOLVED"), bound
