# Stage 1: synthetic coverage grid

**Run ID:** `synth-20261128-ecc523b0`
**Config:** `configs/stress/synthetic_grid.yaml`, SHA256 `ecc523b0…`, declared before the run
**Commit:** `a514858` (clean)
**Table:** `artifacts/tables/synth-20261128-ecc523b0.csv`

**Design:**
- 60 main conditions: K ∈ {5, 10, 20} × G ∈ {4, 8} × n/group ∈ {200, 1000} × 5 proxy types.
- 4 negative controls: near-tied and dominant systems, each with an unbiased and an arm-biased proxy.
- Budgets of 5% and 20%. 1,000 audit replicates on one fixed panel per condition.
- Pilot of 2 per cell, δ = .05, ε = .01, primary W = emphasis hull with ρ = .5 (uniform nominal).
- Arms:
  - D0 uniform PPI
  - uniform human-only (λ = 0, no pilot)
  - proxy-only (no labels)

All of this is synthetic, so it says nothing yet about NLP panels.

## 1. Validity checks: passed

| check | result | target |
|---|---|---|
| Simultaneous coverage (all KG cells) | min .991, mean .998–.999 in every condition and arm | ≥ .95 |
| False certificates | 0 | ≤ δ |
| Empty (out-of-range) intervals | 0 | — |
| Unbiasedness: mean z² over cells | 1.01–1.05 on average; worst single condition 2.05 | ≈ 1 |
| Max \|z\| above the rough 95% null bound | 1 of 128 labelled-arm rows (PPI, 5%, uninformative proxy) | ~5% expected by chance |

The finite-panel PPI estimator stays unbiased under arm-biased and group-biased proxies, as theory says it should. The Hoeffding rectangles over-cover heavily.

## 2. Findings that change the plan

1. **The certificate never fires.** Certification rate is **0** in every condition, at both 5% and 20%. With about 4–50 labels per cell, the rectangle half-width (1+λ)·sqrt(log(2KG/δ)/2n) exceeds ε = .01 by orders of magnitude. The certificate as declared is valid but unusable at these budgets. E6 (cost-to-certificate) therefore needs one or more of:
   - a tighter bound, such as empirical-Bernstein or gap/vertex-specific bounds (spec §6.1, §7 "sharper than per-cell rectangles");
   - a larger ε, reported as a sensitivity analysis and never replacing the frozen ε;
   - accepting `UNRESOLVED` as the honest output.
2. **D0 PPI is not a strong baseline at low budgets.** At 5%, PPI's MSE relative to human-only is:
   - 1.09–1.10× (median) for unbiased and biased proxies;
   - 1.24× for an uninformative proxy;
   - 0.61× only for a perfect proxy.

   At 20%, informative proxies give 0.98–0.99×. The reason is that per-item correlation between proxy and gold is only r ≈ 0.37 (r² ≈ 0.14). That caps the variance reduction at about 14%, while the pilot uses 2 of roughly 4–10 labels per cell and the λ estimated from 2 labels is noisy. Excess regret follows the same pattern: PPI ≈ human-only. Real segment-level metric–human correlations are of a similar size, so this is probably not a synthetic artefact.
   - **Implication:** spec §6.1 allows λ to be fitted on disjoint discovery/development panels. Doing that (e.g. on another language pair) removes the pilot cost and the λ noise, and is the fair, strong version of the PPI/PPI++ baseline. **Proposed, not yet adopted.** Adopting it needs a declaration amendment.
3. **Proxy-only wins whenever proxy bias doesn't change system gaps.**
   - Under unbiased or group-biased proxies, proxy-only regret is 0–.0035, beating every labelled arm (.03–.04 at 5%).
   - Group bias shifts every system equally, so pairwise gaps and decisions don't move. It is decision-irrelevant by construction and works as a de facto negative control.
   - Arm bias is the condition that matters: proxy-only regret is .047, and .37 under a dominant system. There, labels are essential.
   - Real-panel experiments must report proxy-only as a first-class comparator.
4. **Negative controls behave.** With a dominant system, labelled-arm regret is ≈ 0 (P(ε-optimal) ≈ 1). Near-tied systems give P(ε-optimal) = .51–.70 with an unbiased proxy and .16–.28 with an arm-biased one, where the oracle regret is .006.

Mean P(ε-optimal) under primary W over the main grid is .53 at 5% and .73–.74 at 20%, identical between PPI and human-only.

## 3. Correction
The decision-log entry for this grid said "120 main conditions + 4 controls". The declared config actually has 60 main conditions (3 × 2 × 2 × 5) plus 4 controls, each run at 2 budgets. The run matches the config, and the log line has been corrected.

## 4. Grid v2: λ from a development panel (amendment 02)

**Run ID:** `synth-20261128-3e9aef5f`
**Config:** `configs/stress/synthetic_grid_v2.yaml`, SHA256 `3e9aef5f…`, declared and committed in `018d58a` before the run
**Table:** `artifacts/tables/synth-20261128-3e9aef5f.csv`
**Figure:** `figures/out/fig_synth_mse.pdf`

This is the v1 grid plus a new arm, `ppi_devlam`. It has no pilot, so the whole budget goes to final draws. Its λ is the within-cell pooled estimate from a fresh draw of the same condition, used as a stand-in for a disjoint language pair. The arms shared with v1 reproduce v1 exactly (max |ΔMSE| = 0).

| check | ppi_devlam | pilot PPI | human-only |
|---|---|---|---|
| min simultaneous coverage | .994 | .995 | .991 |
| false certificates / empty intervals | 0 / 0 | 0 / 0 | 0 / 0 |
| mean z² over cells (excluding the perfect proxy, where error ≡ 0) | 1.03 | 1.04 | 1.03 |
| conditions where max \|z\| exceeds the 95% null bound | 0 | 2 | 0 |

**MSE relative to human-only**, median over the 12 main conditions per proxy (range in brackets):

| proxy | dev-λ, 5% | pilot-λ, 5% | dev-λ, 20% | pilot-λ, 20% |
|---|---|---|---|---|
| unbiased | .87 (.85–.89) | 1.04 | .87 | .98 |
| arm-biased | .87 (.85–.89) | 1.06 | .87 | .97 |
| group-biased | .87 (.85–.89) | 1.10 | .87 | .99 |
| uninformative | 1.00 | 1.24 | 1.00 | 1.11 |
| perfect | 0 | .61 | 0 | .55 |

- Dev λ is .81–.85 for the noisy proxies, with within-cell r ≈ .35–.38. The gain of about 13% matches the r² ceiling (1 − .14).
- With an uninformative proxy, dev λ ≈ 0–.04, so it falls back to human-only and pays nothing. The pilot version paid 11–24%.

**Decision quality:**
- Over the main grid, mean P(ε-optimal) is:
  - at 5%: dev-λ .64, pilot .53, human .53;
  - at 20%: dev-λ .79, pilot .74, human .72.
- Mean excess regret is:
  - at 5%: dev-λ .027, pilot .036, human .036;
  - at 20%: dev-λ .011, pilot .014, human .015.
- Most of that average gain comes from the perfect-proxy conditions. With the realistic noisy proxies the regret gain is small: for example, unbiased at 5% gives dev-λ .0066 vs human .0068.
- So a dev-fitted λ fixes the estimator. It does not by itself change which system gets chosen.

**Still open:** the certificate fires 0 times in every arm. A 13% variance cut does not move rectangle half-widths anywhere near ε = .01, so the certificate issue (finding 1) is unchanged and needs a sharper bound.

**Takeaway:** the amended PPI baseline now behaves as a fair, strong baseline. It is never worse than human-only, and it is 13% better in MSE when the proxy carries signal. That makes it the right comparator for the adaptive method.

## 5. Grid v3: sharper certificate (amendment 03)

**Run ID:** `synth-20261128-99b5d9f4`
**Config:** `configs/stress/synthetic_grid_v3.yaml`, SHA256 `99b5d9f4…`, committed in `39457f7` before the run
**Figure:** `figures/out/fig_certificate.pdf`

The grid is v2 plus three certificates computed on the same audits and 4 dominance-sweep controls. The arms shared with v2 reproduce v2 exactly (512 rows, max |ΔMSE| = 0).

**The new bound (`contrast_y`, now primary)**
- It bounds each pair × vertex gap D_jm(v) = Σ_g v_g(μ_gj − μ_gm) directly, with one Hoeffding inequality on the weighted sum.
- The union runs over K(K−1)/2·|V| contrasts.
- It uses plain final-draw Y means (range 1).

**Why it is tighter:**
- Weights add in quadrature: sqrt(Σ v_g²) instead of Σ v_g.
- The two systems combine as √2, not 2.
- Range 1 replaces 1 + λ. Hoeffding ignores variance, so the PPI residual range only widens the bound.

**Validity (all arms, all 68 conditions × 2 budgets):**
- Contrast coverage is at least .993 (`contrast_y`) and .995 (`contrast_ppi`); cell coverage is at least .991.
- There are **0 false certificates at every ε ∈ {.01, .02, .05, .10}** for all three certificates.

**Sharpness:**
- Median excess bound, `contrast_y` relative to rectangles, over main conditions: **0.56×** (range .25–.95).
- Main-grid medians:

  | budget | human-only, rectangle | human-only, contrast_y | dev-λ PPI, rectangle | dev-λ PPI, contrast_y |
  |---|---|---|---|---|
  | 5% | .83 | .57 | .97 | .57 |
  | 20% | .55 | .32 | .68 | .32 |

- `contrast_ppi`, the same contrast bound on PPI residuals, sits in between.

**When it certifies** (dominance sweep, K = 10, G = 4, dev-λ arm), P(certified at ε = .01):

| gap (logit) | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|
| rectangle, 20% | 0 | 0 | 0 | .03 |
| contrast_y, 20% | 0 | 0 | **.92** | **1.00** |
| contrast_y, 5% | 0 | 0 | 0 | .01 |

- At gaps 0.5 and 1 the "dominant" system is not dominant in every domain (oracle regret ≈ .05). Nothing certifies there, which is correct.
- In the declared `dominant` control (gap 2, a different seed), `contrast_y` certifies .057 (unbiased proxy) and .029 (arm-biased) at 20%. The rectangle certifies 0 in both.

**What the certificate can and cannot do (analytic):**
- It fires through the **zero-bound route**: m̂ beats every rival at every W vertex by more than the half-width, so R_hi(m̂) = 0 and the bound is ≤ 0 for any ε.
- Near ties, the excess bound is roughly 2·hw = 2c/√n. For K = 10, G = 4 and the ρ = .5 hull, c ≈ 2.0. Getting 2·hw ≤ ε needs about **1,600 labels per cell at ε = .10, 6,400 at .05 and 160,000 at .01**.
- WMT cells hold about 120 items. So near ties will be `UNRESOLVED` at any budget. That is the honest output, and the paper should present the certificate as clear-winner detection, not as near-tie resolution.

**Not adopted: empirical-Bernstein.** Its variance-UCB penalty exceeds the trivial bound at n ≤ ~100 (amendment 03).

**Possible future sharpening, not declared:**
- A without-replacement (Serfling) bound would shrink to 0 at census on finite panels, but needs without-replacement draws.
- Bounds tied to the adaptive allocation itself.

## 6. DBAA development (dev panels only, not results)

These are hyperparameter choices for `allocation/robust/dbaa.py`, made on **development panels**: seeds 3–6, with dev-λ panels at seed + 7777. The conditions were K/G/n ∈ {(5, 4, 1000), (10, 4, 1000), (10, 8, 200), (20, 4, 200)} with an arm-biased proxy, 150 replicates each. They are disjoint from all grid seeds (1000 + index). The table shows mean excess regret relative to uniform dev-λ PPI (negative = DBAA better).

| setting (others at default) | 5% | 20% |
|---|---|---|
| first version: plausibility from stage-1 Hoeffding, 1/D² on all plausible pairs | worse on 2 of 3 quick checks | worse/mixed |
| near-active regret contrasts, default (stage1 .3, z 2, floor .25, τ .02) | −6.4% | −12.1% |
| stage1_frac .2 / .5 | +4.5% / −8.9% | −9.9% / −18.5% |
| floor_frac .1 / .5 | −5.1% / −4.3% | −10.0% / −8.5% |
| z_screen 1 / 3 | −6.1% / −0.2% | −19.8% / −7.0% |
| τ .05 / .005 | −7.1% / −7.0% | −13.7% / −9.0% |
| **frozen: stage1 .5, z 1** | **−13.4%** (wins 81% of dev conditions) | **−26.8%** (wins 100%) |
| D2 ablation (all pairs, unweighted), defaults | ≈ 0 to +5% | ≈ −3% to +14% |

Lessons:
- The first design screened plausibility with stage-1 Hoeffding bounds. At stage-1 sizes these exclude nobody, so labels went to near-ties between non-contenders.
- What matters for minimax regret is the few near-active contrasts that set each contender's R(m), weighted by how close the contenders are. D2 shows that variance targeting alone does not help.
- The two-stage certificate intersects stage-1 and stage-2 bounds at δ/2 each. It is valid but less powerful than uniform's single bound on all draws (unit test: a dominant system certifies at 50% but not 30% of the budget).

## 7. Grid v4: DBAA vs uniform dev-λ PPI

**Run ID:** `synth-20261128-b8b70f19`
**Config:** `configs/stress/synthetic_grid_v4.yaml`, SHA256 `b8b70f19…`, committed in `9bac0e2` before the run
**Runtime:** 1,492 s; 1,000 replicates per condition
**Analysis:** `scripts/analyse_grid_v4.py`, as declared
**Figure:** `figures/out/fig_dbaa_results.pdf`

The grid seeds were never used in development.

**Validity (all arms):**
- Contrast coverage ≥ .995.
- 0 false certificates at ε ∈ {.01, .05, .10}.
- 0 empty contrast intervals.

**Primary comparison** (declared): mean excess regret over the 60 main conditions, D3 vs uniform dev-λ PPI. Paired diff is the mean over conditions ± s.e. over conditions.

| budget | uniform dev-λ | **DBAA-D3** | D2 ablation | human-only | D3 relative reduction | paired diff |
|---|---|---|---|---|---|---|
| **5%** | .0269 | **.0242** | .0275 | .0360 | **−10.3%** | −.0028 ± .0004 |
| 20% | .0114 | **.0084** | .0115 | .0150 | **−26.1%** | −.0030 ± .0004 |

- **Per condition:** D3 is better in 72% (5%) and 75% (20%) of conditions. It is significantly better (paired z < −2) in 42% and 62%, and **significantly worse in none**. The rest are ties, mostly where both arms already pick the oracle choice.
- **By proxy type,** reduction at 5% / 20%:
  - unbiased: 11% / 35%
  - arm-biased: 13% / 25%
  - group-biased: 11% / 20%
  - uninformative: 7% / 25%
  - perfect: both 0
- **By size,** the gain grows with K. At 5% it is 7% at K = 5 and 17% at K = 20 (G = 4). At 20% it is 18–32%.
- **D2 is ≈ 0** (−2%, −1%). Allocating for variance without decision targeting does nothing, so the gain comes from the decision-boundary weighting.
- **Secondary:**
  - P(ε-optimal): .67 vs .64 at 5%; .83 vs .79 at 20%.
  - Singleton-W regret is also lower (.0133 vs .0149 at 5%), so there is no degradation on the nominal objective.
- **Controls:**
  - Dominant: all arms have regret ≈ 0.
  - Near-tied: D3 ≈ uniform (within ±.001).
  - Dominance sweep 0.5–1: D3 is lower (.026 vs .029 and .022 vs .033 at 5%).

**Costs, honestly stated:**
1. **MSE is higher** (.0118 vs .0099 at 5%). DBAA spends labels on decision-relevant cells, not on estimating every cell. The pooled two-stage estimate is not claimed unbiased.
2. **Certification is weaker.**
   - The stage-split bound (δ/2 + δ/2, with stage 2 holding half the labels) gives a median excess bound of .71 vs .58 at 5%.
   - In the gap-2 dominance control, D3 certifies .18 vs .92 for uniform.
   - Recommended reporting: choose with DBAA, and say that certification needs either the uniform design or a sequential confidence-sequence certificate (spec §6.1 extension).

**Verdict for Stage 1 (synthetic only):**
- At the declared primary budget of 5%, D3 cuts excess regret by **10.3%** relative to the strongest comparator built so far, with no condition significantly worse.
- That is below the 15% aim stated for the real-panel gate. At 20% it is 26%.
- This is **not** a gate result: the gate needs real panels, independent settings, and the Ao-style, Neyman and active-testing comparators, none of which have been run yet.

## 8. Comparator development (dev panels only, not results)

These used the same dev panels, replicate count and protocol as DBAA (§6). The table shows the relative reduction in mean excess regret vs uniform dev-λ PPI (positive = better than uniform). The settings marked "frozen" have the best average over both budgets.

| comparator | settings tried: 5% / 20% | frozen |
|---|---|---|
| neyman | stage1 .3: −2.9% / −7.0%; **stage1 .5: −2.7% / +5.0%** | stage1 .5 |
| neyman_w | identical to neyman: the W hull around a uniform nominal gives every domain the same worst-case weight | dropped |
| asi | **τ .2: −1.0% / +9.3%**; τ .5: −3.9% / +9.6%; τ .8: −2.1% / +6.1% | τ .2 |
| zouhar (1/rank^k, ranked by minimax regret) | **k 1: +20.7% / +30.8%**; k 2: +2.6% / +17.9%; k .5: +15.2% / +25.9% | k 1 |
| ao_lucb (10 rounds unless stated) | e .1: −13.9% / +11.9%; e .2: −13.0% / +25.5%; **e .4: −14.3% / +29.4%**; e .2 r5: −22.5% / +17.0%; e .2 r20: +4.0% / +16.8% | e .4, r10 |

**Warning, recorded before the grid run.** On dev panels the regret-ranked Zouhar adaptation beats DBAA-D3 (+20.7% vs +13.4% at 5%; +30.8% vs +26.8% at 20%). The held-out grid v5 decides.

## 9. Grid v5: DBAA vs the spec §8 comparators

**Run ID:** `synth-20261128-4d450db7`
**Config:** `configs/stress/synthetic_grid_v5.yaml`, SHA256 `4d450db7…`, declared in `046f054`; runner fix `e889a2c` committed before the run
**Runtime:** 1,224 s; 1,000 replicates per condition
**Analysis:** `scripts/analyse_grid_v5.py`
**Figure:** `figures/out/fig_comparators.pdf`

The arms shared with v4 reproduce it exactly (544 rows, Δ = 0). The condition (60 independent synthetic panels) is the unit for the ± s.e. figures below.

Mean excess regret over the 60 main conditions, with change vs uniform dev-λ PPI:

| arm | 5% | 20% |
|---|---|---|
| uniform dev-λ PPI | .0269 | .0114 |
| Neyman (D1) | .0271 (−0.4%) | .0114 (−0.3%) |
| ASI / active testing* | .0273 (−1.4%) | .0115 (−0.7%) |
| oracle Neyman† | .0272 (−0.9%) | .0115 (−0.8%) |
| Ao-style LUCB* | .0259 (+3.8%) | **.0080 (+29.7%)** |
| **Zouhar 1/rank*** | **.0220 (+18.5%)** | .0081 (+28.9%) |
| DBAA-D3 (ours) | .0242 (+10.3%) | .0084 (+26.1%) |
| human-only | .0360 (−33.5%) | .0150 (−31.8%) |

\* = adapted to minimax regret over W; † = diagnostic.

**Head-to-head, D3 minus comparator** (mean over conditions ± s.e.):

| comparator | 5% | 20% |
|---|---|---|
| Zouhar | **+.0022 ± .0005** (D3 10% worse; D3 better in 17% of conditions, worse in 63%) | +.0003 ± .0002 (tie) |
| Ao-style | −.0018 ± .0011 (≈ tie) | +.0004 ± .0002 (Ao slightly better) |
| Neyman / ASI / uniform | D3 better by 10–12%, each > 6 s.e. | D3 better by 26–27%, each > 6 s.e. |

**What this says:**
1. **Variance-oriented allocation does nothing for the decision.** This holds for Neyman, ASI, and even oracle Neyman with the true residual s.d. Spending labels to estimate every cell well does not lower regret.
2. **Every gain comes from objective-matched focusing** on contenders under minimax regret over W. The simplest such rule wins at the primary 5% budget: Zouhar's 1/rank weights, applied to robust-regret ranks. Its gain grows with K: +6%, +17% and +28% at K = 5, 10 and 20.
3. **DBAA-D3 is not the best method.**
   - It loses significantly to the regret-ranked Zouhar adaptation at 5%.
   - It ties with Zouhar and Ao-style at 20%.
   - Its extra machinery (the convex surrogate and the near-active screen) buys nothing over 1/rank focusing.
   - The likely cause is that D3 commits 50% of the budget to uniform stage 1, whereas Zouhar re-ranks every 10%. It is also the most estimation-hungry design. The low budget favours early and repeated refocusing.
4. **Costs of focusing:** Zouhar and Ao have 2–3× the MSE of uniform. Like D3, they are decision tools, not estimation tools.

**Status vs the spec gate:** **NOT_MET** for "DBAA beats the strongest objective-matched comparator" (spec §11), on synthetic panels. Per spec §7–§11, the remaining options are:
- (a) narrow the paper to a reproducible empirical finding: "objective-matched focusing on robust-regret contenders is what matters; variance allocation does not". That finding needs real panels.
- (b) redesign DBAA (for example, multi-round refocusing) **on dev panels only** and re-declare.
- (c) discontinue the method claim.

This choice belongs to the user.

## 10. DBAA-MR redesign (dev panels only, not results)

**Diagnosis from v5:** two-stage D3 commits half the budget up front, while the winning 1/rank rule refocuses every 10%.

**Redesign (`dbaa_mr`):**
- Keep D3's near-active, domain-specific contrast targeting.
- Re-run it before every round, solving for the cumulative target.
- Spend each batch on deficits, with an exploration share.
- No certificate is claimed. The two-stage D3 remains the certified variant.

The table shows the reduction in excess regret vs uniform on the same dev panels and protocol (positive = better):

| arm / setting | 5% | 20% |
|---|---|---|
| zouhar r10 (v5 frozen) | +20.7% | +30.8% |
| **zouhar r20** (re-tuned for fairness, frozen) | **+25.1%** | **+34.2%** |
| zouhar r40 / r20 k2 | +21.2% / +21.4% | +13.4% / +0.4% |
| ao e.4 r10 | −14.3% | +29.4% |
| MR r5 / r10 / r20 / r40 (e .1) | +16.2% / +24.3% / +29.0% / +24.4% | +41.3% / +45.5% / +48.1% / +39.0% |
| MR r10 e .3 / z 2 / τ .05 | +22.2% / +13.7% / +22.9% | +46.1% / +37.1% / +43.0% |
| MR r20 e .05 / e .2 | +30.7% / +23.5% | +47.9% / +48.8% |
| **MR r20 e .1, first 20%** (frozen) | **+28.5%** | **+51.6%** |

- On dev, the frozen MR beats the re-tuned Zouhar by about 5% (5% budget) and about 29% (20% budget) in relative excess regret.
- **Optimism caveat:** MR was tried in 11 settings, Zouhar in 6 and Ao in 5. Held-out grid v6 decides.

## 11. Grid v6: DBAA-MR on held-out seeds

**Run ID:** `synth-20261128-3cc888b3`
**Config:** `configs/stress/synthetic_grid_v6.yaml`, SHA256 `3cc888b3…`, declared in `7fa9f04`
**Runtime:** 3,700 s; 1,000 replicates per condition
**Analysis:** `scripts/analyse_grid_v6.py`
**Figure:** `figures/out/fig_dbaa_mr.pdf`

The shared arms reproduce v5 exactly (680 rows, Δ = 0).

Mean excess regret over the 60 main conditions, with change vs uniform dev-λ PPI:

| arm | 5% | 20% |
|---|---|---|
| uniform dev-λ PPI | .0269 | .0114 |
| **DBAA-MR (20 rounds)** | **.0209 (+22.4%)** | **.0058 (+49.1%)** |
| Zouhar r20* (re-tuned) | .0225 (+16.5%) | .0082 (+28.0%) |
| Zouhar r10* (v5, same seeds) | .0220 (+18.5%) | .0081 (+28.9%) |
| Ao-style LUCB* | .0259 (+3.8%) | .0080 (+29.7%) |
| DBAA-D3, two-stage (certified) | .0242 (+10.3%) | .0084 (+26.1%) |
| human-only | .0360 | .0150 |

Re-tuning Zouhar to 20 rounds helped on dev but not on the held-out seeds. MR is therefore compared to the **better** Zouhar setting. The paired difference is over conditions on identical seeds, mean ± s.e.:

| MR minus… | 5% | 20% |
|---|---|---|
| best Zouhar (r10) | **−.0011 ± .0004** (+4.8%; MR better in 55%, worse in 25%) | **−.0023 ± .0004** (+28.4%; better 67%, worse 7%) |
| Zouhar r20 | −.0016 ± .0005 (+7.0%) | −.0024 ± .0004 (+29.3%) |
| Ao-style | −.0050 ± .0013 (+19.3%) | −.0022 ± .0004 (+27.6%; the strongest comparator at 20%) |
| two-stage D3 | −.0033 ± .0006 (+13.5%) | −.0026 ± .0005 (+31.1%) |

**Breakdown:**
- **By K (5%):** MR is 9%, 18% and 36% better than uniform at K = 5, 10 and 20. Zouhar is 5%, 15% and 26%.
- **By proxy (5%):** MR is 18–24% better across all proxy types.
- **Secondary:**
  - P(ε-optimal): .70 at 5% (best arm); .87 at 20% (best arm).
  - Singleton-W regret: no degradation (.0126 vs uniform .0149).
- **Controls:**
  - Dominant: ≈ 0 everywhere.
  - Near-tied: MR is the lowest or tied.
  - Dominance gap 1: MR .0090 vs Zouhar .0141 at 5%.
- **Costs:**
  - MSE is about 2× uniform (.0194 vs .0099 at 5%), as for every focusing method. Zouhar's is .038.
  - No certificate is claimed for MR.

**Verdict (synthetic only):**
- DBAA-MR beats every comparator at both budgets.
- At the declared primary 5% budget, its margin over the strongest comparator is **4.8%** (≈ 2.7 s.e.). That is below the 15% aim.
- At 20% the margin is **28%**.
- **Status: synthetic analogue of the gate NOT_MET at 5%, met at 20%.**
- The real-panel gate still needs WMT and independent settings.
- The honest framing is: decision-boundary targeting that is refocused often beats rank-based and LUCB-style focusing, and the advantage grows with budget and with K. At very low budgets the gain over a simple 1/rank rule is modest.
