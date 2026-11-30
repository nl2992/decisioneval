"""Comparator allocation policies (spec §8). Every policy gets the same PolicyView, W vertices, fixed dev-lambda and budget.

All of them return {"choice", "mu_hat", "n", "spent"}. The choice is the minimax-regret system
under the clipped point estimates. The sequential or importance-weighted arms make no
certificate claim: their fixed-time Hoeffding bounds would not be valid, and Ao et al. use
confidence sequences, which are out of scope here. Labels: "native" means the published rule;
"adapted" means our objective-matched adaptation to minimax regret over W (see docs/comparators.md).

  neyman         D1 (native): stage 1 uniform; stage 2 n_gk ∝ s_gk (shrunk pilot residual s.d.).
  neyman_w       D1 (adapted): stage 2 n_gk ∝ s_gk * max_v v_g.
  oracle_neyman  diagnostic only: one stage, n_gk ∝ true residual s.d., passed in by the evaluator.
  asi            Zrnic & Candès (2024) Alg. 1 / Kossen et al. (2021) (adapted to finite cells): uniform
                 cell budgets. Within a cell, draws are with replacement with
                 q_i = (1-tau) u_i / sum u + tau / N, where u_i = sqrt(F_i (1 - F_i)) (their binary
                 uncertainty rule). The IPW residual estimator is unbiased for any fixed q.
  zouhar         Zouhar et al. (2026) §4.1 weighted sampling (adapted): batched rounds. Round 1 is
                 uniform; later rounds sample systems ∝ 1/rank^k, ranked by estimated minimax regret,
                 with domains uniform within a system.
  ao_lucb        Ao et al. (2026, v2) PP-LUCB + EC.6.1 (adapted): batched rounds. The leader is the
                 minimax choice; the challenger is the j != leader with the largest upper bound on
                 max_v D_j,leader(v). A share (1 - explore) of each batch goes to the leader's and
                 challenger's cells, split over domains ∝ the maximising vertex (floor 1/(4G)); the rest
                 is uniform exploration.

Amendment 04 (configs/pilot/amendment_04.yaml). All flags are opt-in; the defaults reproduce every
earlier run exactly.
  cover=True          the opening round gets max(its share, G*K) labels, so every cell is audited
                      before any ranking or variance estimate. Without it, a round smaller than the
                      number of cells leaves cells empty, and an empty cell's estimate lam * Fbar ranks
                      its system near the bottom (notes/encs_probe.md).
  tie_break="random"  _allocate breaks equal remainders at random (seeded by the policy seed), not by
                      index, so the same cells are not favoured or starved in every replicate.
  first_frac          (zouhar) size of the opening round as a fraction of the budget; None = B // rounds.
  rank_by="nominal"   (zouhar) rank systems by the nominal score w0 . mu_hat (Zouhar's native target)
                      instead of estimated minimax regret over W; `nominal` = w0 must then be given.
"""
from __future__ import annotations

import numpy as np

from decisioneval.certification import contrast_bounds
from decisioneval.objectives.regret.exact import regret_vertices


class _Acc:
    """Running per-cell sums for the pooled PPI estimate (sample-mean form, or IPW form)."""

    def __init__(self, view, lam):
        self.view, self.G, self.K = view, view.G, view.K
        self.lam = np.clip(np.broadcast_to(np.asarray(lam, float), (self.G, self.K)).copy(), 0, 1)
        self.Fbar = np.array([[view.F[view.cell_items[(g, m)], m].mean() for m in range(self.K)] for g in range(self.G)])
        self.n = np.zeros((self.G, self.K), int)
        self.zs = np.zeros((self.G, self.K))
        self.zz = np.zeros((self.G, self.K))
        self.ys = np.zeros((self.G, self.K))

    def draw(self, g, m, k, stage):
        k = int(min(k, self.view.remaining))
        if k <= 0:
            return
        items, y = self.view.audit_cell(g, m, k, stage=stage)
        z = y - self.lam[g, m] * self.view.F[items, m]
        self.n[g, m] += k
        self.zs[g, m] += z.sum()
        self.zz[g, m] += (z ** 2).sum()
        self.ys[g, m] += y.sum()

    def mu(self):
        return self.lam * self.Fbar + np.where(self.n > 0, self.zs / np.maximum(self.n, 1), 0.0)

    def sd(self, shrink=5.0, var_floor=0.01):
        n = np.maximum(self.n, 1)
        v = np.where(self.n > 1, (self.zz - self.zs ** 2 / n) / np.maximum(self.n - 1, 1), np.nan)
        pooled = np.nanmean(v) if np.isfinite(v).any() else 0.25
        v = np.where(np.isfinite(v), (self.n * np.nan_to_num(v) + shrink * pooled) / (self.n + shrink), pooled)
        return np.sqrt(np.maximum(v, var_floor))


def _choice(mu, V):
    return int(np.argmin(regret_vertices(np.clip(mu, 0, 1), V)))


def _rng(tie_break, seed):
    if tie_break not in ("fixed", "random"):
        raise ValueError(tie_break)
    return np.random.default_rng([int(seed), 404]) if tie_break == "random" else None


def _cover(first, B, cells, cover):
    """Opening-round size: with cover, at least one label per cell (when the budget allows)."""
    first = int(first)
    return min(int(B), max(first, cells)) if cover else first


def _allocate(weights, total, floor=0, rng=None):
    """Split `total` integer labels ∝ weights, with a per-cell floor and largest-remainder rounding.

    Equal remainders go to the lowest index (rng None, the original rule) or are broken at random."""
    w = np.maximum(np.asarray(weights, float), 0)
    flat = w.ravel()
    base = np.full(flat.size, floor, int)
    rest = total - base.sum()
    if rest < 0:
        return np.full(w.shape, total // flat.size, int)
    x = rest * flat / flat.sum() if flat.sum() > 0 else np.full(flat.size, rest / flat.size)
    n = np.floor(x).astype(int)
    r = rest - n.sum()
    if r > 0:
        frac = x - n
        order = np.argsort(-frac) if rng is None else np.lexsort((rng.random(flat.size), -frac))
        n[order[:r]] += 1
    return (base + n).reshape(w.shape)


def _uniform_stage(acc, total, stage, rng=None):
    n = _allocate(np.ones((acc.G, acc.K)), int(total), rng=rng)
    for g in range(acc.G):
        for m in range(acc.K):
            acc.draw(g, m, n[g, m], stage)


def _out(acc, V):
    mu = acc.mu()
    return {"choice": _choice(mu, V), "mu_hat": mu, "n": acc.n.copy(), "spent": acc.view.spent}


def neyman(view, V, *, lam, objective_matched=False, stage1_frac=0.5, floor_frac=0.25, seed=0, cover=False,
           tie_break="fixed"):
    acc = _Acc(view, lam)
    rng = _rng(tie_break, seed)
    B = int(view.remaining)
    _uniform_stage(acc, _cover(np.floor(stage1_frac * B), B, acc.G * acc.K, cover), "stage1", rng)
    w = acc.sd()
    if objective_matched:
        w = w * np.atleast_2d(V).max(axis=0)[:, None]
    B2 = int(view.remaining)
    n2 = _allocate(w, B2, floor=int(floor_frac * B2 / w.size), rng=rng)
    for g in range(acc.G):
        for m in range(acc.K):
            acc.draw(g, m, n2[g, m], "final")
    return _out(acc, V)


def oracle_neyman(view, V, *, lam, sigma_true, seed=0):
    """Diagnostic only: sigma_true comes from the evaluator (gold). Never a deployable method."""
    acc = _Acc(view, lam)
    n = _allocate(np.maximum(sigma_true, 1e-3), int(view.remaining), floor=1)
    for g in range(acc.G):
        for m in range(acc.K):
            acc.draw(g, m, n[g, m], "final")
    return _out(acc, V)


def asi(view, V, *, lam, tau=0.5, seed=0):
    rng = np.random.default_rng(seed)
    G, K = view.G, view.K
    lamc = np.clip(np.broadcast_to(np.asarray(lam, float), (G, K)), 0, 1)
    n = _allocate(np.ones((G, K)), int(view.remaining))
    mu = np.zeros((G, K))
    for g in range(G):
        for m in range(K):
            pool = view.cell_items[(g, m)]
            F = view.F[pool, m]
            N = len(pool)
            u = np.sqrt(np.clip(F * (1 - F), 0, None))
            q = (1 - tau) * (u / u.sum() if u.sum() > 0 else np.full(N, 1 / N)) + tau / N
            idx = rng.choice(N, size=int(n[g, m]), replace=True, p=q)
            y = view.audit(pool[idx], m, stage="final")
            mu[g, m] = lamc[g, m] * F.mean() + np.mean((y - lamc[g, m] * F[idx]) / (N * q[idx])) if len(idx) else lamc[g, m] * F.mean()
    return {"choice": _choice(mu, V), "mu_hat": mu, "n": n, "spent": view.spent}


def zouhar(view, V, *, lam, rounds=10, power=1.0, seed=0, cover=False, tie_break="fixed", first_frac=None,
           rank_by="regret", nominal=None):
    acc = _Acc(view, lam)
    rng = _rng(tie_break, seed)
    B = int(view.remaining)
    legacy = not cover and first_frac is None
    first = _cover(B // rounds if first_frac is None else np.floor(first_frac * B), B, acc.G * acc.K, cover)
    per = B // rounds if legacy else (B - first) // max(rounds - 1, 1)
    _uniform_stage(acc, first, "round1", rng)
    if rank_by == "nominal" and nominal is None:
        raise ValueError("rank_by='nominal' needs the nominal mix")
    for r in range(1, rounds):
        total = per if r < rounds - 1 else int(view.remaining)
        mu = np.clip(acc.mu(), 0, 1)
        if rank_by == "regret":
            key = regret_vertices(mu, V)                       # lower is better
        elif rank_by == "nominal":
            key = -(np.asarray(nominal, float) @ mu)           # higher nominal score is better
        else:
            raise ValueError(rank_by)
        if rng is not None:                                    # random rank ties
            order = np.lexsort((rng.random(len(key)), key))
        else:
            order = np.argsort(key, kind="stable")
        rank = np.empty(len(key), int)
        rank[order] = np.arange(1, len(key) + 1)
        wsys = 1.0 / rank ** power
        n = _allocate(np.tile(wsys, (acc.G, 1)), total, rng=rng)
        for g in range(acc.G):
            for m in range(acc.K):
                acc.draw(g, m, n[g, m], f"round{r + 1}")
    return _out(acc, V)


def ao_lucb(view, V, *, lam, rounds=10, explore=0.2, delta=0.05, seed=0):
    acc = _Acc(view, lam)
    V = np.atleast_2d(V)
    G, K = acc.G, acc.K
    B = int(view.remaining)
    per = B // rounds
    _uniform_stage(acc, per, "round1")
    for r in range(1, rounds):
        total = per if r < rounds - 1 else int(view.remaining)
        mu = acc.mu()
        lead = _choice(mu, V)
        ybar = np.where(acc.n > 0, acc.ys / np.maximum(acc.n, 1), 0.0)
        _, hi = contrast_bounds(ybar, acc.n, 1.0, V, delta)      # allocation heuristic only (not a certificate)
        up = hi[:, :, lead].copy()                               # upper bound on D_{j, lead}(v)
        up[:, lead] = -np.inf
        v_star, chal = np.unravel_index(np.argmax(up), up.shape)
        dom = np.maximum(V[v_star], 1.0 / (4 * G))
        w = np.full((G, K), explore / (G * K))
        for k in (lead, chal):
            w[:, k] += (1 - explore) * 0.5 * dom / dom.sum()
        n = _allocate(w, total)
        for g in range(G):
            for m in range(K):
                acc.draw(g, m, n[g, m], f"round{r + 1}")
    return _out(acc, V)


def dbaa_mr(view, V, **kw):
    """Entry point so the grid runner can reach DBAA-MR through `comparators: {fn: dbaa_mr}`."""
    from decisioneval.allocation.robust.dbaa import dbaa_mr as _f
    return _f(view, V, **kw)
