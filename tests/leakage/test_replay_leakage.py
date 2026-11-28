"""Leakage tests: a policy may reach gold only through paid audits.

These guard against accidental access: a field, a shared array, or an import of an evaluator
accessor in policy code. Deliberate Python introspection (closures, gc) cannot be blocked
in-process; the guarantee for that case is that policy code is reviewed and limited to the
allowed imports, which test_policy_code_imports_no_evaluator_internals checks.
"""
import dataclasses
import re
from pathlib import Path

import numpy as np
import pytest

from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.replay import BudgetExceeded, Replay
from decisioneval.simulation import synthetic_panel

SRC = Path(__file__).resolve().parents[2] / "src" / "decisioneval"


def _replay(budget=200, seed=0, **kw):
    panel = synthetic_panel(K=4, G=3, n_per_group=50, seed=seed, **kw)
    return panel, Replay(panel, budget=budget, seed=seed)


def _public_values(view):
    for f in dataclasses.fields(view):
        if not f.name.startswith("_"):
            yield f.name, getattr(view, f.name)
    for name in ("G", "K", "spent", "remaining", "ledger"):
        yield name, getattr(view, name)


def test_view_exposes_no_gold():
    panel, rep = _replay()
    Y = panel.Y
    for name, v in _public_values(rep.view):
        arrs = list(v.values()) if hasattr(v, "values") and not isinstance(v, np.ndarray) else [v]
        for a in arrs:
            if isinstance(a, np.ndarray) and a.shape == Y.shape:
                assert not np.array_equal(a, Y), f"view.{name} equals gold"
    assert not hasattr(rep.view, "Y") and not hasattr(rep.view, "oracle_mu")
    assert rep.view.ledger == () and rep.view.spent == 0


def test_view_arrays_are_copies_and_read_only():
    panel, rep = _replay()
    assert not np.shares_memory(rep.view.F, panel.F)
    with pytest.raises(ValueError):
        rep.view.F[0, 0] = 0.5
    panel.Y[:] = 0.0                         # mutating the caller's panel must not change the replay's gold
    y = rep.view.audit([0, 1, 2], 0)
    assert y.shape == (3,)
    assert rep._gold._Y.sum() > 0


def test_every_draw_is_charged_and_logged_including_duplicates():
    panel, rep = _replay(budget=10)
    y = rep.view.audit([5, 5, 5], 1, stage="pilot")
    assert np.array_equal(y, panel.Y[[5, 5, 5], 1])
    assert rep.view.spent == 3 and len(rep.view.ledger) == 3
    items, y2 = rep.view.audit_cell(0, 2, 7)
    assert rep.view.spent == 10 and len(rep.view.ledger) == 10
    assert set(items) <= set(np.flatnonzero(panel.strata == 0))
    assert np.array_equal(y2, panel.Y[items, 2])


def test_over_budget_request_reveals_nothing():
    _, rep = _replay(budget=4)
    with pytest.raises(BudgetExceeded):
        rep.view.audit([0, 1, 2, 3, 4], 0)
    assert rep.view.spent == 0 and rep.view.ledger == ()


def test_costs_are_per_system():
    panel = synthetic_panel(K=3, G=2, n_per_group=20, cost=[1.0, 2.0, 0.5])
    rep = Replay(panel, budget=10, seed=0)
    rep.view.audit([0, 1], 1)
    assert rep.view.spent == 4.0


def test_final_draws_use_evaluator_rng_and_are_reproducible():
    _, a = _replay(seed=3)
    _, b = _replay(seed=3)
    assert np.array_equal(a.view.audit_cell(1, 0, 20)[0], b.view.audit_cell(1, 0, 20)[0])


def test_policy_respects_budget_and_only_sees_bought_labels():
    _, rep = _replay(budget=300)
    out = uniform_ppi(rep.view, np.eye(3), pilot_per_cell=5)
    assert out["spent"] <= 300 + 1e-9
    assert len(rep.view.ledger) == int(out["spent"])
    stages = {r.stage for r in rep.view.ledger}
    assert stages == {"pilot", "final"}


def test_policy_code_imports_no_evaluator_internals():
    banned = re.compile(r"_gold|oracle_mu|true_cell_means|\bReplay\b|\bPanel\b|\.Y\b")
    for sub in ("allocation", "estimators", "objectives", "proxies"):
        for f in (SRC / sub).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            assert not banned.search(text), f"{f.relative_to(SRC)} touches evaluator internals"
