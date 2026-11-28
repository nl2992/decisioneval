# Protocol

This is a draft. Freeze it before the confirmatory runs.

## Setup
- **Strata and systems:** strata g = 1..G, systems m = 1..K.
- **Scores:** Y_igm (verified) and F_igm (proxy), both in [0,1].
- **Target:** mu_gm is the finite-panel mean of Y_igm.
- **Utility:** U_m(w) = Σ_g w_g mu_gm − c_m, with w in a polytope W. Cost c_m is used only if it is measured or documented.

**Weight sets W:**
- **Primary W:** the convex hull of the nominal mix and the domain-emphasis mixes, declared before any outcomes are seen.
- **Secondary W:** an L1 ball around the nominal mix, intersected with the simplex and group floors.

**Regret:**
- R(m) = max_{w∈W} [max_j U_j(w) − U_m(w)]. Exact over the vertices V.
- m* = argmin_m R(m).
- Excess regret is R(m̂) − R(m*), which is always ≥ 0.

## Estimator (two-stage, fixed budget)
- mu_hat_gm = λ_gm · mean_pool(F_gm) + (1/n_gm) Σ_audits (Y − λ F).
- λ is fitted on the pilot only. Final draws are uniform with replacement, independent of the pilot.
- The estimator is unbiased for the finite-panel mean conditional on the pilot.

## Bounds and certificate
- **Simultaneous Hoeffding bound:** b_gm = (1+λ_gm) · sqrt(log(2KG/δ)/(2 n_gm)), intersected with [0,1]. If n_gm = 0, the interval is [0,1].
- **R_lower / R_upper:** maximise the lower or upper pair-gap bounds over V and j, with j = m fixed at exactly 0.
- **Certificate:** excess(m̂) ≤ R_upper(m̂) − min_j R_lower(j). Report `CERTIFIED` if this is ≤ ε, otherwise `UNRESOLVED`.

## Allocation methods
- **D0:** uniform allocation with PPI.
- **D1:** Neyman allocation with per-cell floors.
- **D2:** minimise the worst-vertex pair-gap variance Σ_g v_g² (σ²_gj/n_gj + σ²_gm/n_gm). This is a convex epigraph problem with a cost constraint, followed by integer rounding.
- **D3:** decision-boundary weighting with exploration floors.
- **D4:** one-step value of audit. This is heuristic and comes with no frequentist claim.

## Experiments
- E1–E10 as listed in spec §9.
- **Synthetic grid:** K ∈ {5,10,20}, G ∈ {4,8}, 200–1000 items per group, at least 1,000 replicates per core condition.
- **Negative controls:** a dominant model, singleton W, a perfect proxy, and an uninformative proxy.
- **Budgets:** 1%, 2%, 5%, 10% and 20%. The primary budget (e.g. 5%) is frozen in decision_log.

## Statistics
- Use paired seeds and common random numbers.
- CIs are computed on paired replicate differences, which is conditional replay. Population claims use a prompt-cluster bootstrap.
- Report the macro-average over benchmarks.
- Report absolute improvements whenever the comparator's regret is close to 0.
