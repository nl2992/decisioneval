"""Builders for the weight polytope W (spec §5). This is a DRAFT; see docs/declarations.md.

Primary W: the convex hull of the nominal mix and one domain-emphasis mix per stratum,
            w_g = (1 - rho) * nominal + rho * e_g.
Secondary W: an L1 ball of radius r around the nominal mix, intersected with the simplex
            and a per-stratum floor. It is written in halfspace form so the LP oracle can
            cross-check the vertex enumeration.
Both builders take metadata only (stratum counts or proportions), never outcomes.
"""
from __future__ import annotations

import itertools

import numpy as np

from decisioneval.objectives.regret.exact import polytope_vertices


def nominal_from_counts(counts) -> np.ndarray:
    c = np.asarray(counts, dtype=float)
    return c / c.sum()


def emphasis_hull(nominal, rho: float) -> np.ndarray:
    """Return a vertex list of shape (G + 1, G). With rho = 0 it reduces to the singleton {nominal}."""
    w0 = np.asarray(nominal, float)
    G = len(w0)
    V = np.vstack([w0, (1 - rho) * w0[None, :] + rho * np.eye(G)])
    return np.unique(np.round(V, 12), axis=0)


def l1_ball_halfspaces(nominal, r: float, floor: float = 0.0):
    """Return (A_ub, b_ub) for {|w - w0|_1 <= r, w_g >= floor}. The simplex constraints are added by the oracle."""
    w0 = np.asarray(nominal, float)
    G = len(w0)
    signs = np.array(list(itertools.product([-1.0, 1.0], repeat=G)))   # s.(w - w0) <= r for every sign vector s
    A = np.vstack([signs, -np.eye(G)])
    b = np.concatenate([r + signs @ w0, np.full(G, -floor)])
    return A, b


def l1_ball_vertices(nominal, r: float, floor: float = 0.0) -> np.ndarray:
    A, b = l1_ball_halfspaces(nominal, r, floor)
    V = polytope_vertices(A, b, len(nominal))
    if len(V) == 0:
        raise ValueError("empty W: floor infeasible with radius")
    return V


def check_W(V: np.ndarray, tol: float = 1e-9) -> None:
    if not (np.all(V >= -tol) and np.allclose(V.sum(axis=1), 1.0)):
        raise ValueError("W vertices must lie in the simplex")
