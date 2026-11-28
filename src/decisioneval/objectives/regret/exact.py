"""Exact minimax-regret oracle over a weight polytope W.

U_m(w) = sum_g w_g mu[g, m] - c[m]
R(m)   = max_{w in W} max_j [U_j(w) - U_m(w)]

Each pairwise gap is linear in w, so its maximum over the compact polytope W is
attained at a vertex. R can therefore be computed exactly over the vertex set V.
An LP for each (j, m) pair is used as a cross-check (scipy HiGHS).
"""
from __future__ import annotations

import itertools

import numpy as np
from scipy.optimize import linprog


def regret_vertices(mu: np.ndarray, V: np.ndarray, c: np.ndarray | None = None) -> np.ndarray:
    """mu has shape (G, K) and V has shape (nV, G) and holds the vertices of W. Returns R of shape (K,)."""
    c = np.zeros(mu.shape[1]) if c is None else np.asarray(c, float)
    U = V @ mu - c[None, :]                       # (nV, K)
    return (U.max(axis=1, keepdims=True) - U).max(axis=0)


def regret_lp(mu: np.ndarray, A_ub: np.ndarray, b_ub: np.ndarray, c: np.ndarray | None = None) -> np.ndarray:
    """Compute R with one LP per (j, m) pair over W = {w >= 0, sum w = 1, A_ub w <= b_ub}."""
    G, K = mu.shape
    c = np.zeros(K) if c is None else np.asarray(c, float)
    R = np.zeros(K)
    for m in range(K):
        for j in range(K):
            if j == m:
                continue
            res = linprog(-(mu[:, j] - mu[:, m]), A_ub=A_ub, b_ub=b_ub, A_eq=np.ones((1, G)), b_eq=[1.0],
                          bounds=[(0, None)] * G, method="highs")
            if res.status != 0:
                raise RuntimeError(f"LP failed: {res.message}")
            R[m] = max(R[m], -res.fun - (c[j] - c[m]))
    return R


def polytope_vertices(A_ub: np.ndarray, b_ub: np.ndarray, G: int, tol: float = 1e-9) -> np.ndarray:
    """Enumerate the vertices of {w >= 0, 1'w = 1, A_ub w <= b_ub} by brute force. Use only for small G."""
    A = np.vstack([A_ub, -np.eye(G)]) if len(A_ub) else -np.eye(G)
    b = np.concatenate([b_ub, np.zeros(G)]) if len(A_ub) else np.zeros(G)
    verts = []
    for idx in itertools.combinations(range(len(A)), G - 1):
        M = np.vstack([A[list(idx)], np.ones(G)])
        if abs(np.linalg.det(M)) < 1e-12:
            continue
        w = np.linalg.solve(M, np.concatenate([b[list(idx)], [1.0]]))
        if np.all(A @ w <= b + tol):
            verts.append(w)
    V = np.unique(np.round(np.array(verts), 10), axis=0)
    return V


def minimax_regret_choice(mu: np.ndarray, V: np.ndarray, c: np.ndarray | None = None, tie_tol: float = 0.0):
    """Return (m_star, R, tied_set). tied_set lists every m with R[m] <= min R + tie_tol."""
    R = regret_vertices(mu, V, c)
    tied = np.flatnonzero(R <= R.min() + tie_tol)
    return int(np.argmin(R)), R, tied
