"""Synthetic panels with known truth, used for estimator and coverage checks (spec §9).

Y is Bernoulli with a shared item difficulty and a system x stratum ability, so the winner can
differ by stratum. The proxy has several modes:
  "logit":         sigmoid(true logit + bias + noise). Informative; biased when bias is set.
  "perfect":       F = Y.
  "uninformative": F ~ U(0, 1), independent of Y.
The bias options are arm_bias (per system) and group_bias (per stratum). Two negative controls:
  ability_scale small gives near-tied systems; dominant_gap > 0 makes system 0 better
  everywhere by that many logits.
"""
from __future__ import annotations

import numpy as np

from decisioneval.replay import Panel


def synthetic_panel(K=5, G=4, n_per_group=300, *, proxy="logit", proxy_noise=0.5, arm_bias=None, group_bias=None,
                    ability_scale=0.7, dominant_gap=0.0, seed=0, cost=None) -> Panel:
    rng = np.random.default_rng(seed)
    n = G * n_per_group
    strata = np.repeat(np.arange(G), n_per_group)
    ability = rng.normal(0, ability_scale, (G, K))
    ability[:, 0] += dominant_gap
    difficulty = rng.normal(0, 1.0, n)
    logit = ability[strata] - difficulty[:, None]
    Y = (rng.random((n, K)) < 1 / (1 + np.exp(-logit))).astype(float)
    if proxy == "perfect":
        F = Y.copy()
    elif proxy == "uninformative":
        F = rng.random((n, K))
    elif proxy == "logit":
        bias = np.zeros((n, K))
        if arm_bias is not None:
            bias += np.asarray(arm_bias)[None, :]
        if group_bias is not None:
            bias += np.asarray(group_bias)[strata][:, None]
        F = 1 / (1 + np.exp(-(logit + bias + rng.normal(0, proxy_noise, (n, K)))))
    else:
        raise ValueError(proxy)
    clusters = np.arange(n) // 3                          # 3 items per pseudo-document
    return Panel(Y=Y, F=F, strata=strata, systems=[f"sys{m}" for m in range(K)], clusters=clusters,
                 audit_cost=cost)
