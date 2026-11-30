"""Amendment 04 flags: coverage, random tie-breaks, full spending, nominal ranking. Defaults are unchanged."""
import numpy as np
import pytest

from decisioneval.allocation import baselines as B
from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.objectives.weights.sets import emphasis_hull
from decisioneval.replay import Replay
from decisioneval.simulation import synthetic_panel

V4 = emphasis_hull(np.ones(4) / 4, 0.5)
P = synthetic_panel(K=15, G=4, n_per_group=200, seed=3)      # 60 cells


def run(f, budget=430, seed=1, **kw):
    rep = Replay(P, budget=budget, seed=seed)
    return f(rep.view, V4, lam=0.3, seed=seed, **kw), rep


def test_legacy_round1_leaves_fixed_cells_empty():
    n = B._allocate(np.ones((4, 15)), 430 // 10)                  # the legacy opening round
    assert (n == 0).sum() == 17 and np.array_equal(n, B._allocate(np.ones((4, 15)), 43))
    out, _ = run(B.zouhar, seed=1)
    assert (out["n"] == 0).any()


@pytest.mark.parametrize("f,kw", [(B.zouhar, {"rounds": 10}), (B.zouhar, {"rounds": 20, "first_frac": 0.2}),
                                  (B.zouhar, {"rank_by": "nominal", "nominal": np.ones(4) / 4}),
                                  (B.neyman, {"stage1_frac": 0.05, "floor_frac": 0.0}),
                                  (B.neyman, {"objective_matched": True, "stage1_frac": 0.2})])
def test_cover_audits_every_cell_and_spends_exactly(f, kw):
    out, rep = run(f, cover=True, tie_break="random", **kw)
    assert (out["n"] > 0).all()
    assert out["spent"] == 430 == len(rep.view.ledger)


def test_random_ties_vary_with_seed_and_are_reproducible():
    w = np.ones((4, 15))
    n1 = B._allocate(w, 30, rng=B._rng("random", 1))
    n1b = B._allocate(w, 30, rng=B._rng("random", 1))
    n2 = B._allocate(w, 30, rng=B._rng("random", 2))
    assert n1.sum() == 30 and np.array_equal(n1, n1b) and not np.array_equal(n1, n2)
    assert np.array_equal(B._allocate(w, 30), B._allocate(w, 30, rng=None))


def test_uniform_spend_all():
    rep = Replay(P, budget=430, seed=1)
    out = uniform_ppi(rep.view, V4, lam=0.3, pilot_per_cell=0, seed=1, spend_all=True)
    assert out["spent"] == 430 and out["n"].min() == 7 and out["n"].max() == 8
    rep = Replay(P, budget=430, seed=1)
    assert uniform_ppi(rep.view, V4, lam=0.3, pilot_per_cell=0, seed=1)["spent"] == 420   # legacy underspend


def test_nominal_rank_needs_nominal():
    with pytest.raises(ValueError):
        run(B.zouhar, rank_by="nominal")
