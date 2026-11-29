"""End-to-end check on a synthetic panel with known truth: replay, then D0, then the certificate."""
import numpy as np

from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.replay import Replay
from decisioneval.simulation import synthetic_panel


def test_final_stage_ppi_is_unbiased_and_certificate_never_wrong():
    panel = synthetic_panel(K=4, G=3, n_per_group=200, seed=11, arm_bias=[0.8, 0, 0, -0.5], proxy_noise=0.4)
    mu = panel.true_cell_means()
    V = np.eye(3)
    R_true = regret_vertices(mu, V)
    errs, cov, wrong_cert = [], 0, 0
    reps = 200
    for s in range(reps):
        rep = Replay(panel, budget=600, seed=1000 + s)
        out = uniform_ppi(rep.view, V, pilot_per_cell=5, delta=0.1, eps=0.2, seed=s)
        errs.append(out["mu_hat"] - mu)
        covered = bool(((out["L"] <= mu) & (mu <= out["U"])).all())
        cov += covered
        excess = R_true[out["choice"]] - R_true.min()
        if out["status"] == "CERTIFIED" and excess > 0.2:
            wrong_cert += 1
    errs = np.array(errs)
    se = errs.std(axis=0) / np.sqrt(reps)
    assert (np.abs(errs.mean(axis=0)) < 4 * se + 1e-3).all()     # unbiased in every cell, despite biased proxies
    assert cov / reps >= 0.9                                       # simultaneous coverage at 1 - delta
    assert wrong_cert == 0


def test_proxy_reduces_error_when_proxy_is_informative():
    panel = synthetic_panel(K=4, G=3, n_per_group=200, seed=5, proxy_noise=0.2)
    mu = panel.true_cell_means()
    mse = {}
    for use in (True, False):
        e = []
        for s in range(100):
            out = uniform_ppi(Replay(panel, budget=600, seed=s).view, np.eye(3), use_proxy=use, seed=s)
            e.append(((out["mu_hat"] - mu) ** 2).mean())
        mse[use] = np.mean(e)
    assert mse[True] < mse[False]


def test_ledgerless_replay_gives_identical_results():
    panel = synthetic_panel(K=5, G=4, n_per_group=100, seed=2, arm_bias=[0.5, 0, 0, 0, -0.5])
    a = uniform_ppi(Replay(panel, budget=400, seed=9).view, np.eye(4), pilot_per_cell=2, seed=4)
    rep = Replay(panel, budget=400, seed=9, keep_ledger=False)
    b = uniform_ppi(rep.view, np.eye(4), pilot_per_cell=2, seed=4)
    for k in ("mu_hat", "n", "lam", "L", "U"):
        assert np.array_equal(a[k], b[k])
    assert a["spent"] == b["spent"] == rep._n_audits and rep.view.ledger == ()


def test_proxy_modes_and_controls():
    from decisioneval.simulation import synthetic_panel as sp
    p = sp(K=3, G=2, n_per_group=50, proxy="perfect")
    assert np.array_equal(p.F, p.Y)
    p = sp(K=3, G=2, n_per_group=2000, proxy="uninformative", seed=1)
    assert abs(np.corrcoef(p.F.ravel(), p.Y.ravel())[0, 1]) < 0.05
    p = sp(K=4, G=4, n_per_group=4000, dominant_gap=3.0, seed=1)
    mu = p.true_cell_means()
    assert (mu.argmax(axis=1) == 0).all()


def test_fixed_dev_lambda_skips_pilot_and_stays_unbiased():
    from decisioneval.estimators.ppi.residual import lam_within_cell
    dev = synthetic_panel(K=4, G=3, n_per_group=300, seed=99, arm_bias=[0.3, 0, -0.3, 0])
    cell = dev.strata[:, None] * dev.Y.shape[1] + np.arange(dev.Y.shape[1])[None, :]
    lam, r = lam_within_cell(dev.F, dev.Y, cell)
    assert 0 < lam <= 1 and 0 < r < 1
    panel = synthetic_panel(K=4, G=3, n_per_group=200, seed=11, arm_bias=[0.8, 0, 0, -0.5])
    mu = panel.true_cell_means()
    errs = []
    for s in range(200):
        rep = Replay(panel, budget=600, seed=s, keep_ledger=False)
        out = uniform_ppi(rep.view, np.eye(3), lam=lam, seed=s)
        assert out["spent"] == 600 and (out["n"] == 50).all() and (out["lam"] == lam).all()
        errs.append(out["mu_hat"] - mu)
    errs = np.array(errs)
    assert (np.abs(errs.mean(axis=0)) < 4 * errs.std(axis=0) / np.sqrt(200) + 1e-3).all()


def test_lam_within_cell_ignores_between_cell_shifts():
    from decisioneval.estimators.ppi.residual import lam_within_cell
    rng = np.random.default_rng(0)
    F = rng.normal(size=4000)
    cell = np.repeat(np.arange(4), 1000)
    Y = 0.5 * F + 3.0 * cell + rng.normal(scale=0.1, size=4000)   # big between-cell shift
    lam, r = lam_within_cell(F, Y, cell)
    assert abs(lam - 0.5) < 0.02 and r > 0.95
    assert lam_within_cell(np.zeros(10), np.ones(10), np.zeros(10)) == (0.0, 0.0)
