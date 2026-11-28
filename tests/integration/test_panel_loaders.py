"""Structural checks for the real-data loaders. These tests assert shapes, bounds and counts only.

They never compute per-system or per-domain gold means: the declaration was frozen blind
to those, and the tests must not reveal them either. They are skipped when the raw data
is absent (CI has no network).
"""
import shutil

import numpy as np
import pytest

from decisioneval.datasets.ppe.loader import RAW as PPE_RAW
from decisioneval.datasets.ppe.loader import load_ppe_panel
from decisioneval.datasets.wmt.loader import BASE as WMT_BASE
from decisioneval.datasets.wmt.loader import load_wmt_panel
from decisioneval.declaration import ROOT, DeclarationMismatch, load_declaration
from decisioneval.replay import Replay

wmt = pytest.mark.skipif(not WMT_BASE.exists(), reason="WMT raw data not downloaded")
ppe = pytest.mark.skipif(not (PPE_RAW / "ppe-result-data" / "data.zip").exists(), reason="PPE raw data not downloaded")

# Expected counts come from docs/data_readiness.md (coverage counts, not outcomes).
WMT_EXPECTED = [("wmt24", "en-de", "mqm", 17, 486, 4), ("wmt24", "en-es", "mqm", 14, 622, 4),
                ("wmt23", "en-de", "mqm", 12, 460, 4)]


def test_declaration_hashes_verified_and_tamper_detected(tmp_path):
    decl = load_declaration()
    assert decl["pilot_per_cell"] == 2 and decl["weights"]["primary"]["rho"] == 0.5
    assert decl["panels"]["wmt"]["proxy_overrides"]["wmt23"]["primary_metric"] == "MetricX-23-QE-src"
    (tmp_path / "configs" / "pilot").mkdir(parents=True)
    for f in ("declarations.yaml", "amendment_01.yaml"):
        shutil.copy(ROOT / "configs" / "pilot" / f, tmp_path / "configs" / "pilot" / f)
    p = tmp_path / "configs" / "pilot" / "declarations.yaml"
    p.write_bytes(p.read_bytes().replace(b"rho: 0.5", b"rho: 0.6"))
    with pytest.raises(DeclarationMismatch):
        load_declaration(tmp_path)


@wmt
@pytest.mark.parametrize("year,lp,gold,K,n,G", WMT_EXPECTED)
def test_wmt_panel_structure(year, lp, gold, K, n, G):
    for role in ("primary_metric", "primary_llm_judge"):
        p = load_wmt_panel(year, lp, gold, proxy_role=role)
        assert p.Y.shape == (n, K) and p.G == G and p.aligned
        assert not any(s.startswith("ref") or s == "synthetic_ref" for s in p.systems)
        assert "canary" not in p.strata_names
        assert np.isfinite(p.Y).all() and (p.Y >= 0).all() and (p.Y <= 1).all()
        assert (p.F > 0).all() and (p.F < 1).all()
        assert p.clusters.max() + 1 < n            # several segments per document
        assert p.meta["declaration"]               # provenance recorded


@wmt
def test_wmt_gold_sensitivity_variants_load():
    for v in (0, 1, 2):
        p = load_wmt_panel("wmt24", "en-de", "mqm", gold_variant=v)
        assert p.Y.shape == (486, 17) and (p.Y >= 0).all() and (p.Y <= 1).all()
    assert set(np.unique(load_wmt_panel("wmt24", "en-de", "mqm", gold_variant=2).Y)) <= {0.0, 1.0}


@ppe
def test_ppe_panel_structure_and_mask():
    p = load_ppe_panel()
    assert p.Y.shape == (81_760, 4) and p.G == 5 and not p.aligned
    assert (p.mask.sum(axis=1) == 1).all()                         # each response belongs to exactly one system
    assert set(np.unique(p.Y[p.mask])) <= {0.0, 1.0}
    assert np.isnan(p.Y[~p.mask]).all() and np.isnan(p.F[~p.mask]).all()
    assert ((p.F[p.mask] > 0) & (p.F[p.mask] < 1)).all()
    assert p.clusters.max() + 1 == 2_555


@ppe
def test_replay_on_masked_panel_rejects_nonexistent_items():
    p = load_ppe_panel()
    rep = Replay(p, budget=50, seed=0)
    v = rep.view
    i_other = int(np.flatnonzero(~p.mask[:, 0])[0])
    with pytest.raises(ValueError):
        v.audit([i_other], 0)
    assert v.spent == 0
    items, y = v.audit_cell(0, 0, 10)
    assert p.mask[items, 0].all() and (p.strata[items] == 0).all()
