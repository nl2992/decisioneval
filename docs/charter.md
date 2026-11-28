# Charter

## Decision regimes
Keep these two regimes separate.
- **Commit now (primary):** choose one system before the weights w are known. The oracle is the true minimax-regret system. This is not necessarily the system with the highest mean, or the one with the highest worst-case utility (maximin).
- **Choose later (secondary, ablation):** a policy m(w) that picks a system after w is revealed. It is compared with the oracle for each specific w.

## Scope limits
- We do not identify real deployment priorities. W is either elicited and documented, or declared as a sensitivity set around observed mixes.
- We claim nothing about distribution shift beyond changes in the mixture of strata, assuming each stratum's own distribution stays the same.
- Missing groups, changed conditional distributions and uncertain human labels are tested separately as stress tests.

## Primary metric
Mean excess robust regret at a common audit budget, declared in advance.

## Secondary metrics
- worst-case regret
- P(ε-optimal)
- cost to reach a certificate
- coverage
- false-certificate rate
- AUC of the regret–budget curve
- runtime

## Main novelty risk
Combining PPI with robust selection is not new in itself. The contribution has to be showing that auditing the decision boundary, which depends on the uncertain objective, beats a direct robust extension of Ao et al. and generic robust best-arm identification.
