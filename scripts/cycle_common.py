"""Shared helpers for the corrected cycle (configs/pilot/corrected_cycle.yaml).

Evaluator-side: panel loading, lambda fitting, W construction, document-cluster resampling, and running
one arm on one replay. Policies only ever see the PolicyView.
"""
from __future__ import annotations

import functools
from pathlib import Path

import numpy as np
import yaml

from decisioneval.allocation import baselines
from decisioneval.allocation.uniform.policy import uniform_ppi
from decisioneval.datasets.wmt.loader import load_wmt_panel
from decisioneval.declaration import load_declaration
from decisioneval.estimators.ppi.residual import lam_within_cell
from decisioneval.objectives.regret.exact import regret_vertices
from decisioneval.objectives.weights.sets import emphasis_hull, l1_ball_vertices, nominal_from_counts
from decisioneval.replay import Panel, Replay

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "pilot" / "corrected_cycle.yaml"


@functools.lru_cache(maxsize=None)
def cfg():
    return yaml.safe_load(CFG.read_bytes())


def cells(p):
    K = p.Y.shape[1]
    return p.strata[:, None] * K + np.arange(K)[None, :]


@functools.lru_cache(maxsize=None)
def esa_panel(lp, role):
    return load_wmt_panel(cfg()["panels"]["esa"]["year"], lp, "esa", proxy_role=role, decl=load_declaration())


@functools.lru_cache(maxsize=None)
def mqm_panels(key, role):
    pc = cfg()["panels"]["mqm"][key]
    decl = load_declaration()
    return (load_wmt_panel(pc["year"], pc["lp"], "mqm", proxy_role=role, decl=decl),
            load_wmt_panel(pc["dev"]["year"], pc["dev"]["lp"], "mqm", proxy_role=role, decl=decl))


def pooled_lam(panels):
    F, Y, C, off = [], [], [], 0
    for d in panels:
        c = cells(d)
        F.append(d.F.ravel()); Y.append(d.Y.ravel()); C.append(c.ravel() + off)
        off += int(c.max()) + 1
    lam, r = lam_within_cell(np.concatenate(F), np.concatenate(Y), np.concatenate(C))
    return float(lam), float(r), int(sum(len(f) for f in F))


def W_vertices(w0, kind):
    w = cfg()["W"][kind]
    return emphasis_hull(w0, w["rho"]) if w["type"] == "emphasis_hull" else l1_ball_vertices(w0, w["radius"], w["floor"])


def setting(family, key, role, panels_override=None):
    """Return (panel, lam, r, n_dev, w0). ESA: lam leave-one-pair-out. panels_override maps lp -> resampled panel."""
    if family == "esa":
        get = (lambda lp: panels_override[lp]) if panels_override else (lambda lp: esa_panel(lp, role))
        panel = get(key)
        lam, r, n = pooled_lam([get(lp) for lp in cfg()["panels"]["esa"]["lps"] if lp != key])
    else:
        panel, dev = mqm_panels(key, role)
        lam, r, n = pooled_lam([dev])
    return panel, lam, r, n, nominal_from_counts(np.bincount(panel.strata))


def resample_panel(p: Panel, rng) -> Panel:
    """Resample source documents with replacement within each domain, keeping all systems of a document together."""
    idx, cl, c = [], [], 0
    for g in range(p.G):
        docs = np.unique(p.clusters[p.strata == g])
        for d in rng.choice(docs, size=len(docs), replace=True):
            it = np.flatnonzero((p.clusters == d) & (p.strata == g))
            idx.append(it); cl.append(np.full(len(it), c)); c += 1
    idx = np.concatenate(idx)
    return Panel(Y=p.Y[idx], F=p.F[idx], strata=p.strata[idx], systems=p.systems, clusters=np.concatenate(cl),
                 mask=p.mask[idx], strata_names=p.strata_names, meta=p.meta)


def run_arm(spec, view, V, lam, w0, s, fixes):
    spec = dict(spec)
    fn = spec.pop("fn")
    if fn == "uniform_ppi":
        use = spec.pop("use_proxy", True)
        return uniform_ppi(view, V, lam=lam if use else None, use_proxy=use, pilot_per_cell=0, seed=s,
                           spend_all=fixes.get("spend_all", False), **spec)
    if spec.get("rank_by") == "nominal":
        spec["nominal"] = w0
    kw = {k: v for k, v in fixes.items() if k in ("cover", "tie_break")}
    kw.update({k: spec.pop(k) for k in ("cover", "tie_break") if k in spec})
    return getattr(baselines, fn)(view, V, lam=lam, seed=s, **kw, **spec)


def excess(mu_hat, R, V, w0):
    """(minimax-selector excess, nominal-selector excess) under the W with vertex regrets R."""
    mh = np.clip(mu_hat, 0, 1)
    return (R[int(np.argmin(regret_vertices(mh, V)))] - R.min(), R[int(np.argmax(w0 @ mh))] - R.min())


def proxy_choice(panel, w0, V):
    Fm = np.stack([panel.F[panel.strata == g].mean(axis=0) for g in range(len(w0))])
    return int(np.argmin(regret_vertices(Fm, V))), int(np.argmax(w0 @ Fm))


def replay(panel, budget, seed):
    return Replay(panel, budget=budget, seed=seed, keep_ledger=False).view
