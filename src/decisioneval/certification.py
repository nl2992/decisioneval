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
