# Corrected cycle (amendment 04): results

- **Runs:** main `cc-20261129-6c2761ff` (1,044 tasks × 1,000 replays, 488 s, clean commit `289eb70`); bootstrap `ccboot-20261129-6c2761ff` (500 joint document-cluster draws × 9 pairs × 4 arms × 100 replays, 1,171 s).
- **Config:** `configs/pilot/corrected_cycle.yaml` (SHA256 `6c2761ff…`).
- **Amendment:** `configs/pilot/amendment_04.yaml` (`e6606b7b…`).
- **Dev tuning:** `artifacts/tables/devtune-a04-e6606b7b.csv`.
- **Analysis:** `scripts/analyse_corrected_cycle.py`, as declared. **Figure:** `figures/out/fig_corrected_cycle.pdf`.

This is a prespecified *corrected reanalysis* of panels already inspected, not independent confirmation (ARIS round 1).

## Primary test (ESA × MetricX × hull W × 5%)

| regret-ranking vs | pairs better | mean relative reduction | mean absolute improvement | bootstrap 98.33% lower bound | declared rule |
|---|---|---|---|---|---|
| uniform PPI (full spend) | 9/9 | +26.2% | +.0044 | +.0023 | **pass** |
| W-weighted Neyman | 9/9 | +23.6% | +.0039 | +.0021 | **pass** |
| score-ranking (Zouhar-style, nominal score) | 3/9 | −5.0% | −.0005 | −.0018 | **fail** |

**Verdict: NOT SUPPORTED.** Two of the three comparisons pass; the one that matters for novelty fails. This is the claims-matrix row *"regret-ranking beats uniform and Neyman but not score-ranking"*:
- adaptive allocation toward contenders helps on these panels;
- the tested, dev-tuned regret-ranking procedure showed no advantage over Zouhar-style ranking by nominal score. This is a failure to establish an advantage, not a demonstrated equivalence: no equivalence margin was tested. The two tuned arms also differ in their opening fraction (.5 vs .2), so this compares tuned procedures rather than isolating the ranking criterion;
- the result mainly replicates Zouhar et al.

The secondary results agree. Across all 24 secondary cells (2 families × 2 proxies × 2 W shapes × 3 budgets), regret-ranking beats uniform PPI, Neyman and W-Neyman by roughly 20–35%. Against score-ranking the mean relative difference runs from −13% to +6% and is mostly negative. It is worst under the L1 W at 20% (−8% to −13%).

## Where the robust part could have mattered

The common minimax final selector keeps the choice of selector out of the primary comparison. With an arm's own estimates held fixed, the minimax selector does lower excess regret relative to the nominal selector; robust *selection* helps descriptively even though regret-aware *allocation* does not. On ESA × MetricX × hull at 5%, score-ranking's estimates give an excess regret of .0111 with the minimax selector and .0122 with the nominal selector; regret-ranking's give .0116 and .0138.

The value of robust selection per panel, R_W(nominal winner) − R*:
- emphasis hull: .0095 (ESA en-hi), .0005 (ESA en-zh), .0121 (MQM WMT24 en-de), and 0 on the other 9 panels;
- L1 ball: .0034, 0 and .0024 on those three panels, and 0 elsewhere.

These values are of a similar order to, or smaller than, the excess regret the best arm leaves at 5% (.006–.021); on WMT24 en-de the robust value (.0121) slightly exceeds it (.0119). The oracle robust value is context, not an upper bound on what an allocation rule could gain under estimation uncertainty. On these MT panels the deployment mix rarely changes the decision, so an allocator built around it has little room to differ from one built around the nominal score.

## Mechanism ablation (original Zouhar r10 regret ranking, 5%)

| variant | en-cs | mean of the other 8 pairs |
|---|---|---|
| original (as in `repl-20261129-64e2f133`) | .0396 | .0123 |
| random ties only | .0216 | .0138 |
| cover only | .0127 | .0115 |
| both | .0127 | .0116 |

Covering every cell in the opening round removes the en-cs collapse (.0396 → .0127). Random tie-breaking alone gives only a partial improvement (.0396 → .0216). This confirms the probe (notes/encs_probe.md) with a saved, declared artifact.

## Accounting and scope

- **Spending:** every labelled arm spent exactly its allocated budget (0 of 864 rows differ). The uniform underspend is fixed.
- **Proxy-only:** see `cc-20261129-6c2761ff_secondary.csv` (`proxy_only_le_best_labelled`). It is reported as conditional heterogeneity only.
- **Supervision:** "5%" is the marginal target budget. The leave-one-pair-out λ uses 59,285–74,439 ESA dev labels per pair; the MQM panels use 7,826–17,655.
- **Bootstrap scope:** prompt (document) sampling within these 9 panels, not future language pairs. The 10% threshold is a requirement on the observed effect, not an interval claim.

## Status

**DIAGNOSTIC_ONLY. The deployment-aware allocation claim is NOT SUPPORTED, and the DBAA method gate stays NOT_MET.** Allocating labels to contenders beats uniform and noise-based allocation by about a quarter on 12 real MT panels. This is a corrected reanalysis consistent with Zouhar et al.'s allocation principle, not a new contribution and not an independent confirmation. Combined with the small value of robust selection on these panels, this is the reviewer's "mainly replicates Zouhar" outcome.

## Corrections after ARIS round 2

- **Bootstrap bound.** The bound in `corrected_cycle.yaml` is described as "conservative". That word is withdrawn: Monte Carlo noise from the 100 replays is included in the bound, but that does not guarantee it is conservative. The config is hash-frozen, so the correction is recorded here.
- **Shared source documents.** The bootstrap resamples each language pair with its own RNG. If pairs share source documents, that dependence is not captured. Whether they overlap has not been checked. This qualifies the intervals; it cannot change the verdict, because the score-ranking comparison already fails both point-estimate rules.
