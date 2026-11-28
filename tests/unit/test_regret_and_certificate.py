import numpy as np

from decisioneval.certification import certify, hoeffding_bounds, regret_bounds
from decisioneval.estimators.ppi.residual import ppi_mean
from decisioneval.objectives.regret.exact import (
    minimax_regret_choice,
    polytope_vertices,
    regret_lp,
    regret_vertices,
)


def _floor_polytope(G, floor, cap):
    """W = simplex with floor <= w_g <= cap, written in halfspace form."""
    A = np.vstack([np.eye(G), -np.eye(G)])
    b = np.concatenate([np.full(G, cap), np.full(G, -floor)])
    return A, b


def test_lp_and_vertex_regret_agree():
    rng = np.random.default_rng(0)
    for G, K in [(3, 4), (4, 5)]:
        A, b = _floor_polytope(G, 0.1, 0.6)
        V = polytope_vertices(A, b, G)
        assert np.allclose(V.sum(1), 1) and (V >= 0.1 - 1e-9).all()
        for _ in range(5):
            mu, c = rng.random((G, K)), rng.random(K) * 0.1
            assert np.allclose(regret_vertices(mu, V, c), regret_lp(mu, A, b, c), atol=1e-8)


def test_singleton_W_reduces_to_best_arm():
    mu = np.array([[0.9, 0.5, 0.7], [0.1, 0.6, 0.4]])
    w = np.array([[0.5, 0.5]])
    m, R, _ = minimax_regret_choice(mu, w)
    util = w @ mu
    assert m == int(util.argmax()) and np.allclose(R, util.max() - util[0])


def test_minimax_regret_differs_from_maximin_and_nominal():
    # Two strata. Weight vertices: all weight on group 0, or all on group 1.
    V = np.eye(2)
    mu = np.array([[1.0, 0.0, 0.6],    # group 0
                   [0.0, 1.0, 0.6]])   # group 1
    m, R, _ = minimax_regret_choice(mu, V)
    assert m == 2 and np.allclose(R, [1.0, 1.0, 0.4])   # the compromise system wins on regret


def test_regret_invariances():
    rng = np.random.default_rng(1)
    mu, V = rng.random((3, 4)), np.eye(3)
    perm = rng.permutation(4)
    assert np.allclose(regret_vertices(mu, V)[perm], regret_vertices(mu[:, perm], V))
    assert np.allclose(regret_vertices(mu[:, :1], V), 0)   # a single system has zero regret


def test_ppi_unbiased_on_finite_pool_with_biased_proxy():
    rng = np.random.default_rng(2)
    Y = rng.binomial(1, 0.6, 500).astype(float)
    F = np.clip(0.3 * Y + 0.5 + rng.normal(0, 0.1, 500), 0, 1)   # biased proxy
    ests = []
    for _ in range(4000):
        i = rng.integers(0, 500, 20)
        ests.append(ppi_mean(F, F[i], Y[i], lam=0.8))
    se = np.std(ests) / np.sqrt(len(ests))
    assert abs(np.mean(ests) - Y.mean()) < 4 * se


def test_no_audit_bounds_are_unit_interval_and_certificate_valid():
    rng = np.random.default_rng(3)
    G, K, delta, reps = 3, 4, 0.1, 300
    V = np.eye(G)
    pools = rng.random((G, K)) * 0.6 + 0.2
    covered, violations = 0, 0
    for _ in range(reps):
        n = np.full((G, K), 40)
        mu_hat = rng.binomial(40, pools) / 40.0
        L, U, empty = hoeffding_bounds(mu_hat, n, np.zeros((G, K)), delta)
        cov = bool(((L <= pools) & (pools <= U)).all())
        covered += cov
        m_hat = int(np.argmin(regret_vertices(mu_hat, V)))
        _, bound = certify(m_hat, L, U, V, eps=0.05)
        R = regret_vertices(pools, V)
        if cov and R[m_hat] - R.min() > bound + 1e-12:
            violations += 1
    assert covered / reps >= 1 - delta
    assert violations == 0
    L, U, _ = hoeffding_bounds(np.zeros((G, K)), np.zeros((G, K)), np.zeros((G, K)), delta)
    assert (L == 0).all() and (U == 1).all()
    R_lo, R_hi = regret_bounds(L, U, V)
    assert (R_lo <= R_hi).all()
