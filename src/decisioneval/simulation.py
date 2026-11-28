"""Synthetic panels with known truth, used for estimator and coverage checks (spec §9).

Y is Bernoulli with a shared item difficulty. The proxy F is a noisy, optionally biased,
squashed copy of the latent quality. The bias can depend on the stratum and on the system.
"""
from __future__ import annotations

import numpy as np

from decisioneval.replay import Panel


def synthetic_panel(K=5, G=4, n_per_group=300, *, proxy_noise=0.5, arm_bias=None, group_bias=None,
                    seed=0, cost=None) -> Panel:
    rng = np.random.default_rng(seed)
    n = G * n_per_group
    strata = np.repeat(np.arange(G), n_per_group)
    ability = rng.normal(0, 0.7, (G, K))                 # system x stratum skill, so winners can differ by stratum
    difficulty = rng.normal(0, 1.0, n)
    logit = ability[strata] - difficulty[:, None]
    Y = (rng.random((n, K)) < 1 / (1 + np.exp(-logit))).astype(float)
    bias = np.zeros((n, K))
    if arm_bias is not None:
        bias += np.asarray(arm_bias)[None, :]
    if group_bias is not None:
        bias += np.asarray(group_bias)[strata][:, None]
    F = 1 / (1 + np.exp(-(logit + bias + rng.normal(0, proxy_noise, (n, K)))))
    clusters = np.arange(n) // 3                          # 3 items per pseudo-document
    return Panel(Y=Y, F=F, strata=strata, systems=[f"sys{m}" for m in range(K)], clusters=clusters,
                 audit_cost=cost)
