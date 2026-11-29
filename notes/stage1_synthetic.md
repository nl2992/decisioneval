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
