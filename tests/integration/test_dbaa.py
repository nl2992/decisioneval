"""DBAA (two-stage decision-boundary allocation): budget, floors, validity, solver accuracy."""
import cvxpy as cp
import numpy as np

from decisioneval.allocation.robust.dbaa import dbaa, minimax_allocation
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull
from decisioneval.replay import Replay
from decisioneval.simulation import synthetic_panel


def test_minimax_allocation_matches_convex_solver():
    rng = np.random.default_rng(0)
    A = rng.random((12, 6)) * (rng.random((12, 6)) < 0.5)
    A[:, 0] += 0.01
    floor = np.full(6, 2.0)
    x = minimax_allocation(A, 100.0, floor, iters=2000)
    n = cp.Variable(6)
    prob = cp.Problem(cp.Minimize(cp.max(A @ cp.inv_pos(n))), [cp.sum(n) == 100, n >= floor])
    prob.solve()
    ours = (A @ (1 / x)).max()
    assert abs(x.sum() - 100) < 1e-6 and (x >= floor - 1e-9).all()
    assert ours <= prob.value * 1.03


def test_budget_spent_exactly_floors_respected_and_ledger_stages():
    panel = synthetic_panel(K=6, G=4, n_per_group=200, seed=2, arm_bias=[.5, 0, 0, -.5, 0, .2])
    V = emphasis_hull(np.ones(4) / 4, 0.5)
    rep = Replay(panel, budget=480, seed=1)
    out = dbaa(rep.view, V, lam=0.8, seed=0)
    assert out["spent"] == 480 == out["n"].sum()
    assert (out["n2"] >= int(0.25 * (480 - out["n1"].sum()) / 24)).all()
    stages = {r.stage for r in rep.view.ledger}
    assert stages == {"stage1", "final"}


def test_contrast_coverage_and_no_false_certificates():
    panel = synthetic_panel(K=5, G=4, n_per_group=300, seed=3, arm_bias=[0.5, 0, 0, -0.5, 0])
    mu = panel.true_cell_means()
    V = emphasis_hull(np.ones(4) / 4, 0.5)
    U = V @ mu
    D = U[:, :, None] - U[:, None, :]
    R = regret_vertices(mu, V)
    cov = fc = 0
    for rule in ("decision", "all_pairs"):
        for s in range(150):
            out = dbaa(Replay(panel, budget=1200, seed=s, keep_ledger=False).view, V, lam=0.8, rule=rule,
                       eps=0.05, seed=s)
            cov += bool(((out["Dlo"] <= D + 1e-12) & (D <= out["Dhi"] + 1e-12)).all())
            fc += out["status"] == "CERTIFIED" and R[out["choice"]] - R.min() > 0.05
    assert cov / 300 >= 0.95 and fc == 0


def test_dominant_system_settles_and_is_chosen():
    panel = synthetic_panel(K=4, G=3, n_per_group=400, seed=1, dominant_gap=4.0)
    out = dbaa(Replay(panel, budget=0.5 * panel.Y.size, seed=0).view, np.eye(3), lam=0.8, eps=0.0)
    assert out["choice"] == 0 and out["status"] == "CERTIFIED"


def test_dbaa_mr_budget_rounds_and_focus():
    from decisioneval.allocation.robust.dbaa import dbaa_mr
    panel = synthetic_panel(K=8, G=4, n_per_group=300, seed=3, dominant_gap=0.0)
    V = emphasis_hull(np.ones(4) / 4, 0.5)
    rep = Replay(panel, budget=0.2 * panel.Y.size, seed=0)
    out = dbaa_mr(rep.view, V, lam=0.8, rounds=10, explore=0.1)
    assert out["spent"] == 0.2 * panel.Y.size == out["n"].sum()
    assert {r.stage for r in rep.view.ledger} == {f"round{i}" for i in range(1, 11)}
    assert out["n"].min() >= 1                                       # exploration keeps every cell alive
    per_sys = np.sort(out["n"].sum(0))
    assert per_sys[-1] > 2 * per_sys[0]                               # budget is refocused on contenders


def test_dbaa_mr_settled_decision_spreads_uniformly():
    from decisioneval.allocation.robust.dbaa import d3_matrix
    mu = np.array([[0.9, 0.1, 0.1], [0.9, 0.1, 0.1]])
    A = d3_matrix(mu, np.full((2, 3), 0.05), np.full((2, 3), 500), np.eye(2), z_screen=1.0, tau=0.02)
    assert A.shape[0] == 0
