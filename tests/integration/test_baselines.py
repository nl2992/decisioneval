"""Comparator policies: budget accounting, estimator validity and allocation behaviour."""
import numpy as np
import pytest

from decisioneval.allocation import baselines as B
from decisioneval.objectives.weights.sets import emphasis_hull
from decisioneval.replay import Replay
from decisioneval.simulation import synthetic_panel

V4 = emphasis_hull(np.ones(4) / 4, 0.5)


@pytest.mark.parametrize("f,kw", [(B.neyman, {}), (B.neyman, {"objective_matched": True}), (B.asi, {}),
                                  (B.zouhar, {}), (B.ao_lucb, {}),
                                  (B.oracle_neyman, {"sigma_true": np.ones((4, 6))})])
def test_budget_spent_exactly(f, kw):
    p = synthetic_panel(K=6, G=4, n_per_group=200, seed=2)
    rep = Replay(p, budget=500, seed=1)
    out = f(rep.view, V4, lam=0.8, **kw)
    assert out["spent"] == 500 == len(rep.view.ledger) and 0 <= out["choice"] < 6


def test_asi_ipw_is_unbiased():
    p = synthetic_panel(K=3, G=2, n_per_group=150, seed=4, arm_bias=[0.6, 0, -0.6])
    mu = p.true_cell_means()
    E = np.array([B.asi(Replay(p, budget=240, seed=s, keep_ledger=False).view, np.eye(2), lam=0.8, tau=0.3,
                        seed=s)["mu_hat"] - mu for s in range(400)])
    se = E.std(0) / np.sqrt(len(E))
    assert (np.abs(E.mean(0)) < 4 * se + 1e-3).all()


def test_neyman_favours_noisy_cells():
    p = synthetic_panel(K=4, G=2, n_per_group=400, seed=1, proxy="perfect")     # residual 0 at lam = 1 ...
    p.F[:, 3] = np.random.default_rng(0).random(p.F.shape[0])                    # ... except system 3
    out = B.neyman(Replay(p, budget=800, seed=0).view, np.eye(2), lam=1.0, stage1_frac=0.3)
    assert out["n"][:, 3].min() > out["n"][:, :3].max()


def test_ao_lucb_concentrates_on_leader_and_challenger():
    p = synthetic_panel(K=8, G=4, n_per_group=300, seed=3)
    out = B.ao_lucb(Replay(p, budget=0.2 * p.Y.size, seed=0).view, V4, lam=0.8)
    top2 = np.sort(out["n"].sum(0))[-2:].sum()
    assert top2 > 0.4 * out["n"].sum()
