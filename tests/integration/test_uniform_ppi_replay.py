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
