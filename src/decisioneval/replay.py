"""Finite-panel label replay: gold is reachable only through paid audits.

The evaluator holds a complete panel. That panel contains verified utilities Y[i, m] and
proxies F[i, m] in [0, 1], plus a stratum id per item and optional cluster (document) ids.
A policy never receives the evaluator. It receives a `PolicyView` that exposes only:
  * metadata: strata, clusters, system names, costs, budget;
  * the full proxy matrix F (cheap scores are fully observed);
  * `audit(...)`, which charges the budget, logs the draw, and returns the bought labels;
  * the `ledger` of its own purchases.
Every draw is charged, duplicates included. A policy that asks for more than the remaining
budget gets `BudgetExceeded`, and nothing is revealed.

Two audit modes match spec §6.1:
  * `audit(items, m)`: buy specific items, for a pilot or adaptive policy.
  * `audit_cell(g, m, n)`: n uniform draws with replacement from cell (g, m). The draws use
    the evaluator's own RNG, so the final-stage sample is independent of anything the
    policy saw, conditional on the requested n.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType

import numpy as np


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class AuditRecord:
    item: int
    system: int
    y: float
    cost: float
    mode: str          # "item" or "cell"
    stage: str         # free-form label, e.g. "pilot" / "final"


class _Gold:
    """Evaluator-only container. Not exported. The view never holds a reference to it."""

    __slots__ = ("_Y",)

    def __init__(self, Y):
        self._Y = np.array(Y, dtype=float, copy=True)
        self._Y.setflags(write=False)


def _ro(a, dtype=None):
    a = np.array(a, dtype=dtype, copy=True)
    a.setflags(write=False)
    return a


@dataclass
class Panel:
    """Complete evaluator-side panel. Construct it in evaluation code only."""

    Y: np.ndarray                 # (n, K) verified utility in [0, 1]
    F: np.ndarray                 # (n, K) proxy in [0, 1]
    strata: np.ndarray            # (n,) int in 0..G-1
    systems: list[str]
    clusters: np.ndarray | None = None   # (n,) document / prompt-cluster id
    audit_cost: np.ndarray | None = None  # (K,) cost of one verified label per system; default 1
    mask: np.ndarray | None = None        # (n, K) bool: item i exists for system m; None = fully aligned
    strata_names: list[str] | None = None
    meta: dict | None = None              # provenance (panel id, declaration version and hash, transform)

    def __post_init__(self):
        n, K = self.Y.shape
        if self.F.shape != (n, K) or len(self.strata) != n or len(self.systems) != K:
            raise ValueError("inconsistent panel shapes")
        M = np.ones((n, K), bool) if self.mask is None else np.asarray(self.mask, bool)
        if M.shape != (n, K):
            raise ValueError("mask shape")
        for name, A in (("Y", self.Y), ("F", self.F)):
            v = A[M]
            if np.isnan(v).any() or (v < 0).any() or (v > 1).any():
                raise ValueError(f"{name} must be present and in [0,1] wherever mask is set (apply the declared transform)")
        if not M.any(axis=0).all():
            raise ValueError("a system has no items")
        self.mask = M

    @property
    def G(self) -> int:
        return int(self.strata.max()) + 1

    @property
    def aligned(self) -> bool:
        return bool(self.mask.all())

    def true_cell_means(self) -> np.ndarray:
        """Return the finite-panel oracle mu with shape (G, K), averaged over each cell's own items. Evaluator use only."""
        out = np.zeros((self.G, self.Y.shape[1]))
        for g in range(self.G):
            for m in range(self.Y.shape[1]):
                out[g, m] = self.Y[(self.strata == g) & self.mask[:, m], m].mean()
        return out


@dataclass
class PolicyView:
    """Everything a policy may see. It holds no gold and no reference to the evaluator."""

    F: np.ndarray
    strata: np.ndarray
    systems: tuple[str, ...]
    clusters: np.ndarray | None
    audit_cost: np.ndarray
    budget: float
    cell_items: MappingProxyType          # (g, m) -> read-only item index array
    mask: np.ndarray                      # (n, K) which (item, system) pairs exist (metadata, not gold)
    _audit_fn: object = field(repr=False)
    _spent_fn: object = field(repr=False)
    _ledger_fn: object = field(repr=False)

    @property
    def G(self) -> int:
        return int(self.strata.max()) + 1

    @property
    def K(self) -> int:
        return len(self.systems)

    @property
    def spent(self) -> float:
        return self._spent_fn()

    @property
    def remaining(self) -> float:
        return self.budget - self._spent_fn()

    @property
    def ledger(self) -> tuple[AuditRecord, ...]:
        return self._ledger_fn()

    def audit(self, items, m: int, stage: str = "pilot") -> np.ndarray:
        return self._audit_fn(np.atleast_1d(np.asarray(items, dtype=int)), int(m), "item", stage)

    def audit_cell(self, g: int, m: int, n: int, stage: str = "final") -> tuple[np.ndarray, np.ndarray]:
        """Make n uniform draws with replacement from cell (g, m). Returns (items, y)."""
        return self._audit_fn((int(g), int(n)), int(m), "cell", stage)


class Replay:
    """Owns the gold labels and the purchase ledger. Hands out one PolicyView per run."""

    def __init__(self, panel: Panel, budget: float, seed: int, keep_ledger: bool = True):
        """keep_ledger=False skips the per-label records (spend is still enforced). It is for large
        simulation grids only; the draws are identical, and each run's ledger is then just its count."""
        self._keep_ledger = keep_ledger
        self._n_audits = 0
        self._gold = _Gold(panel.Y)
        self._panel_meta = panel
        self._rng = np.random.default_rng(seed)
        self._spent = 0.0
        self._ledger: list[AuditRecord] = []
        cost = np.ones(len(panel.systems)) if panel.audit_cost is None else np.asarray(panel.audit_cost, float)
        cells = {(g, m): _ro(np.flatnonzero((panel.strata == g) & panel.mask[:, m]), int)
                 for g in range(panel.G) for m in range(len(panel.systems))}
        self.view = PolicyView(
            F=_ro(panel.F, float), strata=_ro(panel.strata, int), systems=tuple(panel.systems),
            clusters=None if panel.clusters is None else _ro(panel.clusters),
            audit_cost=_ro(cost, float), budget=float(budget), cell_items=MappingProxyType(cells),
            mask=_ro(panel.mask, bool), _audit_fn=self._audit, _spent_fn=lambda: self._spent, _ledger_fn=lambda: tuple(self._ledger),
        )
        self._cost = cost
        self._cells = cells

    def _audit(self, spec, m, mode, stage):
        if mode == "cell":
            g, n = spec
            pool = self._cells[(g, m)]
            if n < 0 or len(pool) == 0:
                raise ValueError("bad cell request")
            items = None
        else:
            items, n = spec, len(spec)
            if (items < 0).any() or (items >= self._gold._Y.shape[0]).any():
                raise IndexError("item out of range")
            if not self.view.mask[items, m].all():
                raise ValueError("item does not exist for this system")
        charge = n * self._cost[m]
        if self._spent + charge > self.view.budget + 1e-9:
            raise BudgetExceeded(f"requested {charge}, remaining {self.view.budget - self._spent}")
        if mode == "cell":
            items = pool[self._rng.integers(0, len(pool), n)]   # evaluator RNG, uniform with replacement
        y = self._gold._Y[items, m].copy()
        self._spent += charge
        self._n_audits += len(items)
        if self._keep_ledger:
            self._ledger.extend(AuditRecord(int(i), m, float(v), float(self._cost[m]), mode, stage)
                                for i, v in zip(items, y))
        return (items.copy(), y) if mode == "cell" else y

    # Evaluator-only accessors. These are never passed to a policy.
    def oracle_mu(self) -> np.ndarray:
        return self._panel_meta.true_cell_means()
