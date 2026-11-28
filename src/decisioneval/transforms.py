"""Declared bounded transforms to [0, 1] (spec §4, §5). This is a DRAFT; see docs/declarations.md.

Gold:
  MQM (WMT): an error penalty <= 0, where 0 is perfect. The primary transform clips the
             penalty at `clip` = 25 and rescales, so 1 = no errors and 0 = penalty >= 25.
  ESA (WMT): 0..100, divided by 100.
  PPE correctness: already binary.
Proxies: a mid-rank empirical CDF over every (item, system) score in the panel. The CDF is
  monotone and bounded, and it uses proxy values only, never gold. Every mt-metrics-eval
  score is already stored as higher-is-better (MetricX is negated), so no sign flips are needed.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata


def mqm_to_unit(score, clip: float = 25.0) -> np.ndarray:
    pen = np.clip(-np.asarray(score, dtype=float), 0.0, clip)
    return 1.0 - pen / clip


def mqm_no_major(score, threshold: float = 5.0) -> np.ndarray:
    """Binary sensitivity variant: 1 when the total penalty is below one major error (5)."""
    return (-np.asarray(score, dtype=float) < threshold).astype(float)


def esa_to_unit(score) -> np.ndarray:
    return np.clip(np.asarray(score, dtype=float) / 100.0, 0.0, 1.0)


def ecdf_unit(x) -> np.ndarray:
    """Mid-rank empirical CDF over all finite entries, giving values in (0, 1). NaN stays NaN."""
    x = np.asarray(x, dtype=float)
    out = np.full(x.shape, np.nan)
    ok = np.isfinite(x)
    out[ok] = (rankdata(x[ok], method="average") - 0.5) / ok.sum()
    return out


GOLD = {"mqm": mqm_to_unit, "mqm_no_major": mqm_no_major, "esa": esa_to_unit, "binary": lambda s: np.asarray(s, float)}
