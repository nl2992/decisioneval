# Comparators (spec §8)

Every arm gets the same panel, candidates, W vertices, proxy F, fixed dev-panel λ (amendment 02) and audit budget, all in unit-cost labels. Each comparator's hyperparameters were tuned on the **same development panels** used to tune DBAA (seeds 3–6, notes §6/§8), then frozen in the grid config before the run.

"Native" means the published rule applied as written. "Adapted" means it was changed to target minimax regret over W. Every change is listed below.

| arm | source | status | what we changed | certificate |
|---|---|---|---|---|
| `ppi_devlam` | Angelopoulos et al. 2023 PPI / PPI++ (λ fixed) | native | λ fitted on a dev panel instead of the target (spec §6.1) | contrast_y (valid) |
| `human_uniform` | — | native | — | contrast_y (valid) |
| `neyman` | spec D1, stratified Neyman PPI | native | two-stage: the pilot share is pooled into the estimate; shrunk pilot s.d. | none claimed |
| `neyman_w` | D1, objective-matched | adapted | n ∝ s.d. × max_v v_g (worst-case domain weight) | none claimed |
| `asi` | Zrnic & Candès 2024 Alg. 1; Kossen et al. 2021 | adapted | item-level probabilities **within** each (domain, system) cell; with-replacement draws; uncertainty u = √(F(1−F)), their binary-classification rule; cell budgets uniform | none claimed (IPW range unbounded in general) |
| `zouhar` | Zouhar et al. 2026 §4.1 (weighted sampling, 1/rank^k) | adapted | rank by estimated **minimax regret over W** instead of mean score; batched rounds; domains uniform within a system | none claimed (sequential) |
| `ao_lucb` | Ao et al. 2026 v2 Alg. 2 PP-LUCB + EC.6.1 context weights | adapted | fixed budget instead of fixed confidence; batched rounds; leader = minimax choice; challenger = argmax upper bound on max_v D_{j,leader}(v); domains ∝ the maximising vertex (their EC.6.1 uses one fixed λ mix); all labels are audits (no audit coin, since F is known on the whole panel); Hoeffding contrast bounds used **only** to pick the challenger | none claimed (they use confidence sequences, not implemented) |
| `oracle_neyman` | diagnostic | not deployable | n ∝ true residual s.d. from the evaluator | — |

## Not yet included
- **Chen et al. 2026 (noisy-judge efficient calibration):** this is a proxy-correction estimator, not an allocation rule. It belongs with the estimator ablations.
- **Balkir et al. 2026:** a continuous-score adaptive ranker, to be added if its released code runs on our cell structure.
- **Generic Pareto / multi-objective BAI** (Koné et al., Chen et al. 2025): fixed-confidence identification of a Pareto set, which is a different output. It needs a separate objective-matched adaptation.
- **Ao's joint shared-reference allocation (Alg. 1):** this needs a finite family of candidate laws. Our panels have output-specific audits, so it does not apply directly.

Released code: none of the comparators above was run from external code. All are reimplemented from the papers (`allocation/baselines.py`), so each is an approximation of the published method and is labelled as such.
