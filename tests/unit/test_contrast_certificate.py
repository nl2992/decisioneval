"""Amendment 03 contrast certificate: validity, structure and tightness."""
import numpy as np

from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.certification import certify_contrast, contrast_bounds, hoeffding_bounds, regret_bounds
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull
from decisioneval.replay import Replay
from decisioneval.simulation import synthetic_panel


def _truth_D(mu, V):
    U = V @ mu
    return U[:, :, None] - U[:, None, :]


def test_antisymmetry_zero_diagonal_and_vacuous_without_audits():
    rng = np.random.default_rng(0)
    est, n, V = rng.random((3, 4)), np.full((3, 4), 50), np.eye(3)
    lo, hi = contrast_bounds(est, n, 1.0, V, 0.05)
    assert np.allclose(lo, -hi.transpose(0, 2, 1)) and (lo[:, range(4), range(4)] == 0).all()
    n[1, 2] = 0
    lo, hi = contrast_bounds(est, n, 1.0, V, 0.05)
    assert lo[1, 2, 0] == -1 and hi[1, 2, 0] == 1          # vertex 1 weights the unaudited cell
    assert np.isfinite(lo[0, 2, 0]) and lo[0, 2, 0] > -1    # vertex 0 does not


def test_tighter_than_rectangles():
    G, K, n = 4, 6, 100
    est, nn = np.full((G, K), 0.5), np.full((G, K), n)
    V = emphasis_hull(np.ones(G) / G, 0.5)
    lo, hi = contrast_bounds(est, nn, 1.0, V, 0.05)
    L, U, _ = hoeffding_bounds(est, nn, np.zeros((G, K)), 0.05)
    rect_width = np.einsum("vg,gjm->vjm", V, U[:, :, None] - L[:, None, :])
    off = ~np.eye(K, dtype=bool)
    ratio = (hi - est.mean())[:, off].max() / rect_width[:, off].max()
    assert ratio < 0.5


def test_simultaneous_contrast_coverage_and_no_false_certificates():
    panel = synthetic_panel(K=5, G=4, n_per_group=200, seed=3, arm_bias=[0.5, 0, 0, -0.5, 0])
    mu = panel.true_cell_means()
    V = emphasis_hull(np.ones(4) / 4, 0.5)
    D, R = _truth_D(mu, V), regret_vertices(mu, V)
    cov, false_cert = 0, 0
    for s in range(300):
        out = uniform_ppi(Replay(panel, budget=800, seed=s, keep_ledger=False).view, V, lam=0.8, seed=s,
                          certificate="contrast_y", eps=0.05)
        _, _, lo, hi = out["cert"]["contrast_y"]
        cov += bool(((lo <= D + 1e-12) & (D <= hi + 1e-12)).all())
        false_cert += out["status"] == "CERTIFIED" and R[out["choice"]] - R.min() > 0.05
    assert cov / 300 >= 0.95 and false_cert == 0


def test_clear_winner_certifies_with_zero_bound():
    panel = synthetic_panel(K=4, G=3, n_per_group=400, seed=1, dominant_gap=4.0)
    V = np.eye(3)
    out = uniform_ppi(Replay(panel, budget=0.5 * panel.Y.size, seed=0).view, V, use_proxy=False,
                      certificate="contrast_y", eps=0.0)
    assert out["choice"] == 0 and out["status"] == "CERTIFIED" and out["excess_bound"] <= 0
    assert out["cert"]["rectangle"][1] >= out["excess_bound"]


def test_contrast_excess_bound_tighter_than_rectangles_at_moderate_gap():
    panel = synthetic_panel(K=4, G=3, n_per_group=400, seed=1, dominant_gap=1.0)
    V = np.eye(3)
    b = {"rectangle": [], "contrast_y": []}
    for s in range(40):
        out = uniform_ppi(Replay(panel, budget=0.2 * panel.Y.size, seed=s, keep_ledger=False).view, V,
                          use_proxy=False, eps=0.0, seed=s)
        for k in b:
            b[k].append(out["cert"][k][1])
    assert np.median(b["contrast_y"]) < 0.8 * np.median(b["rectangle"])


def test_bounds_shrink_to_truth():
    rng = np.random.default_rng(4)
    mu, V = rng.random((3, 3)), np.eye(3)
    lo, hi = contrast_bounds(mu, np.full((3, 3), 10**9), 1.0, V, 0.05)
    assert np.allclose(lo, _truth_D(mu, V), atol=1e-3) and np.allclose(hi, _truth_D(mu, V), atol=1e-3)
    st, b = certify_contrast(int(regret_vertices(mu, V).argmin()), lo, hi, 0.01)
    assert st == "CERTIFIED"
