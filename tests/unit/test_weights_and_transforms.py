import numpy as np
import pytest

from decisioneval.objectives.regret.exact import regret_lp, regret_vertices
from decisioneval.objectives.weights.sets import (
    check_W,
    emphasis_hull,
    l1_ball_halfspaces,
    l1_ball_vertices,
    nominal_from_counts,
)
from decisioneval.transforms import ecdf_unit, esa_to_unit, mqm_no_major, mqm_to_unit

W0 = nominal_from_counts([258, 111, 90, 27])   # wmt24 en-de panel domain counts (metadata)


def test_mqm_transform_known_values_and_monotone():
    s = np.array([0.0, -1.0, -5.0, -25.0, -100.0, 0.03])
    assert np.allclose(mqm_to_unit(s), [1.0, 0.96, 0.8, 0.0, 0.0, 1.0])
    assert np.allclose(mqm_no_major(s), [1, 1, 0, 0, 0, 1])
    grid = -np.linspace(0, 40, 200)
    assert (np.diff(mqm_to_unit(grid)) <= 0).all()


def test_esa_and_ecdf_bounded():
    assert np.allclose(esa_to_unit([0, 50, 100, 120]), [0, 0.5, 1, 1])
    x = np.array([3.0, 1.0, 2.0, 2.0, np.nan])
    u = ecdf_unit(x)
    assert np.isnan(u[-1]) and (u[:-1] > 0).all() and (u[:-1] < 1).all()
    assert u[1] < u[2] == u[3] < u[0]


def test_emphasis_hull():
    V = emphasis_hull(W0, 0.5)
    check_W(V)
    assert len(V) == 5
    assert np.allclose(emphasis_hull(W0, 0.0), W0[None])           # rho = 0 gives the singleton nominal
    assert (V.max(axis=0) >= 0.5 + 0.5 * W0 - 1e-12).all()         # each domain can reach half the weight


def test_l1_ball_vertices_satisfy_constraints_and_match_lp():
    r, floor = 0.4, 0.05
    V = l1_ball_vertices(W0, r, floor)
    check_W(V)
    assert (np.abs(V - W0).sum(axis=1) <= r + 1e-9).all() and (V >= floor - 1e-9).all()
    A, b = l1_ball_halfspaces(W0, r, floor)
    rng = np.random.default_rng(0)
    for _ in range(5):
        mu = rng.random((4, 6))
        assert np.allclose(regret_vertices(mu, V), regret_lp(mu, A, b), atol=1e-8)


def test_l1_ball_degenerate_cases():
    assert np.allclose(l1_ball_vertices(W0, 0.0), W0[None])
    with pytest.raises(ValueError):
        l1_ball_vertices(W0, 0.01, floor=0.2)                       # literary is at .056, so a .2 floor is unreachable
