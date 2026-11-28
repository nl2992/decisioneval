"""WMT mt-metrics-eval to an evaluator-side `Panel`, following the frozen declaration.

The steps are:
  * Systems: every system with any human score, excluding human references (ref*, synthetic_ref).
  * Items: segments scored for every included system, with the `canary` domain dropped.
  * Strata: domain. Clusters: document id.
  * Gold: the declared transform (e.g. MQM clipped at 25), applied to human seg scores.
  * Proxy: one declared reference-free metric, mid-rank ECDF pooled over the panel's
    (segment, system) cells.
The loader computes no per-system or per-domain gold summaries. It only reshapes the data.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from decisioneval.declaration import load_declaration, wmt_proxies
from decisioneval.replay import Panel
from decisioneval.transforms import ecdf_unit, esa_to_unit, mqm_no_major, mqm_to_unit

BASE = Path(__file__).resolve().parents[4] / "data" / "raw" / "wmt" / "mt-metrics-eval-v2"


def gold_fn(spec: dict):
    name = spec["name"]
    if name == "mqm_clip":
        return lambda s: mqm_to_unit(s, clip=float(spec["clip"]))
    if name == "mqm_no_major":
        return lambda s: mqm_no_major(s, threshold=float(spec["threshold"]))
    if name == "esa_div100":
        return esa_to_unit
    raise KeyError(name)


def read_seg_scores(path: Path, n_seg: int) -> dict[str, np.ndarray]:
    """Read an mt-metrics-eval seg file: per system, n_seg consecutive '<system>\\t<score|None>' lines."""
    out: dict[str, list] = {}
    for ln in path.open(encoding="utf-8"):
        sysname, val = ln.rstrip("\n").split("\t")
        out.setdefault(sysname, []).append(np.nan if val in ("None", "") else float(val))
    bad = {s: len(v) for s, v in out.items() if len(v) != n_seg}
    if bad:
        raise ValueError(f"{path.name}: systems with != {n_seg} lines: {bad}")
    return {s: np.array(v) for s, v in out.items()}


def _is_reference(name: str) -> bool:
    return name.startswith("ref") or name == "synthetic_ref"


def load_wmt_panel(year: str, lp: str, gold: str, *, proxy_role: str = "primary_metric",
                   gold_variant: str | int = "primary", decl: dict | None = None, base: Path = BASE) -> Panel:
    decl = decl or load_declaration()
    cfg = decl["panels"]["wmt"]
    d = base / year
    docs = [ln.rstrip("\n").split("\t") for ln in (d / "documents" / f"{lp}.docs").open(encoding="utf-8")]
    domain = np.array([x[0] for x in docs])
    doc_id = np.array([x[1] if len(x) > 1 else "" for x in docs])
    n_seg = len(docs)

    human = read_seg_scores(d / "human-scores" / f"{lp}.{gold}.seg.score", n_seg)
    systems = sorted(s for s, v in human.items() if not _is_reference(s) and np.isfinite(v).any())
    H = np.column_stack([human[s] for s in systems])
    keep = np.isfinite(H).all(axis=1) & ~np.isin(domain, cfg["exclude_domains"])
    items = np.flatnonzero(keep)

    proxy_name = wmt_proxies(decl, year)[proxy_role]
    if isinstance(proxy_name, list):
        raise ValueError("proxy_role must name a single proxy (e.g. 'primary_metric'); index secondary explicitly")
    metric = read_seg_scores(d / "metric-scores" / lp / f"{proxy_name}.seg.score", n_seg)
    missing = [s for s in systems if s not in metric]
    if missing:
        raise ValueError(f"proxy {proxy_name} lacks systems {missing}")
    P = np.column_stack([metric[s] for s in systems])[items]
    if not np.isfinite(P).all():
        raise ValueError(f"proxy {proxy_name} has missing values on the panel")

    tf = cfg["gold_transform"][gold]
    spec = tf["primary"] if gold_variant == "primary" else tf["sensitivity"][int(gold_variant)]
    Y = gold_fn(spec)(H[items])
    F = ecdf_unit(P)
    dom_names = [str(x) for x in sorted(set(domain[items]))]
    strata = np.searchsorted(dom_names, domain[items])
    _, clusters = np.unique(doc_id[items], return_inverse=True)
    return Panel(Y=Y, F=F, strata=strata, systems=systems, clusters=clusters, strata_names=dom_names,
                 meta={"panel": f"{year}/{lp}/{gold}", "gold_transform": spec, "proxy": proxy_name,
                       "segment_index": items, "declaration": decl["_hashes"]})
