"""PPI-style residual estimator for a single (group, system) cell of a finite panel.

mu_hat = lam * mean(F over the full pool) + mean(Y_a - lam * F_a over audited draws)

The draws are uniform with replacement from the pool, and lam is fixed in advance
(for example from a pilot). Under those conditions the estimator is unbiased for the
finite-pool mean of Y, even when the proxy F is biased. lam = 0 gives the human-only
estimator; lam = 1 gives the basic residual correction.
"""
from __future__ import annotations

import numpy as np


def ppi_mean(F_pool: np.ndarray, F_audit: np.ndarray, Y_audit: np.ndarray, lam: float) -> float:
    if len(Y_audit) == 0:
        raise ValueError("no audits: use the [0,1] bound instead of a point estimate")
    return float(lam * F_pool.mean() + np.mean(Y_audit - lam * F_audit))


def lam_from_pilot(F_pilot: np.ndarray, Y_pilot: np.ndarray) -> float:
    """Return the variance-minimising lam = Cov(Y,F)/Var(F), clipped to [0,1].

    Estimate it on pilot data only.
    """
    if len(F_pilot) < 2 or np.var(F_pilot) == 0:
        return 0.0
    return float(np.clip(np.cov(Y_pilot, F_pilot)[0, 1] / np.var(F_pilot, ddof=1), 0.0, 1.0))


def lam_within_cell(F: np.ndarray, Y: np.ndarray, cell: np.ndarray) -> tuple[float, float]:
    """Return lam and r for a development panel (amendment 02), pooled within cells.

    F, Y and cell are flat arrays over the dev panel's (item, system) entries. Each entry is
    centred by its own cell mean, so between-system differences do not inflate lam. lam is
    clipped to [0, 1].
    """
    F, Y, cell = (np.asarray(a).ravel() for a in (F, Y, cell))
    _, inv = np.unique(cell, return_inverse=True)
    cnt = np.bincount(inv)
    Fc = F - (np.bincount(inv, F) / cnt)[inv]
    Yc = Y - (np.bincount(inv, Y) / cnt)[inv]
    sff, syy, sfy = (Fc ** 2).sum(), (Yc ** 2).sum(), (Fc * Yc).sum()
    if sff == 0:
        return 0.0, 0.0
    r = sfy / np.sqrt(sff * syy) if syy > 0 else 0.0
    return float(np.clip(sfy / sff, 0.0, 1.0)), float(r)
