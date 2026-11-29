# Replication of the empirical finding (run `repl-20261129-64e2f133`)

Config `configs/pilot/replication.yaml` (SHA256 `64e2f133…`), declared in commit `6873711` before the run. Runner `scripts/run_replication.py`, analysis `scripts/analyse_replication.py`, figure `figures/out/fig_replication.pdf`. 720 tasks, 2,054 s, 1,000 replays per setting with seeds shared across arms.

**Status: DIAGNOSTIC_ONLY.** Both confirmatory claims miss the declared rule at the 5% budget. Both hold with large margins at 10% and 20%, and under the secondary W.

## What was tested

- **Block A:** the 9 WMT24 ESA pairs × 2 proxies (MetricX-QE, GEMBA), primary W (emphasis hull, ρ = .5). λ is fitted leave-one-pair-out on the other 8 pairs.
- **Block B:** the 3 MQM pilot panels × 2 proxies under the secondary W (L1 ball, r = .4, floor .05).
- Every arm keeps its synthetic-dev setting. Nothing was tuned on these panels.

## Confirmatory claims (block A, MetricX, 5%)

| claim | pairs better | CI excludes 0 (better / worse) | mean relative reduction | sign test p (Holm) | declared rule |
|---|---|---|---|---|---|
| H1: Zouhar 1/rank beats Neyman | 7/9 | 6 / 1 | +8.5% | .090 (.180) | NOT_SUPPORTED |
| H1b: Zouhar 1/rank beats uniform PPI | 7/9 | 7 / 1 | +8.9% | .090 (.180) | NOT_SUPPORTED |

The direction count passes. The 10% magnitude threshold does not, and one pair drives the miss: on en-cs Zouhar is 68% *worse* than Neyman (.040 vs .024). Without en-cs the mean would be about +18%, but that exclusion is post hoc and is not used for any claim.

Outside the confirmatory cell, which is reported only alongside:
- **Higher budgets:** at 10% and 20%, Zouhar beats Neyman on 9/9 pairs with both proxies (mean +29% to +38%). It beats uniform PPI on 9/9 too.
- **Block B (L1 W):** Zouhar beats Neyman and uniform on 3/3 panels at every budget with both proxies (+24% to +35%), all with CIs excluding 0.
- **The GEMBA proxy** gives the same 5% picture as MetricX: 7/9 pairs, +9.1% vs Neyman.

## Descriptive findings

**Focusing vs variance allocation (class view, declared descriptive).** At 5%, the best of the three focusing arms (Zouhar r10, DBAA-MR, Ao-style) has lower excess regret than the best of the two variance arms (Neyman, ASI) in **24/24 settings** (fig. b). Taking the minimum over three arms against the minimum over two favours the focusing class a little; the per-arm gaps are much larger than that selection effect.

**The en-cs collapse (withdrawn as a finding; see notes/encs_probe.md).** On en-cs, Zouhar (.040) and Ao-style (.042) do far worse than uniform (.021). The probe traced this to our comparator adaptation. Round 1 leaves fixed cells unlabelled, and an empty cell is estimated as λ·F̄. Together these starve the en-cs winner, which gets 2 of 428 labels. When round 1 covers every cell, Zouhar's excess regret on en-cs falls to .013. It is an implementation flaw, not a property of rank-focusing.

**H4, DBAA-MR vs Zouhar (method check, not a gate).** The comparison is mixed. On ESA at 5%, MR is better than Zouhar on 6/9 pairs (mean +15.8%, mostly from en-cs, where the comparator flaw applies). Against the strongest other arm per setting it averages +4.4% on ESA, and it is worse on all 6 block-B settings (−27%). Across all 24 settings MR beats uniform PPI (24/24), but this does not revive the method claim.

**H2, proxy-only.** Proxy-only is as good as or better than the best labelled arm in 11/24 settings, and as good as human-only in 13/24. When it is wrong, it can be very wrong: .066 on en-es ESA, more than 4× the best labelled arm. Neither dev r nor target r predicts when it works (Spearman −.14 and +.06). The correlation with oracle R* is −.59: proxy-only does relatively better when the minimax regret itself is larger. So the pilot's "proxy-only is competitive" becomes "proxy-only is a coin flip you cannot call in advance".

**H3, λ transfer.** Pilot fragility mostly does *not* replicate. Uniform PPI with the transferred λ is worse than human-only in 2/24 settings (both MQM en-es, the pilot's known case, where the target λ is .08–.09 against a dev λ of .22–.24), better in 7/24 and tied in the rest. Leave-one-pair-out λ on ESA never hurts. Spearman of the harm against |dev λ − target λ| is only +.17: harm needs both a large gap and a target λ near zero.

**Go/no-go caveat.** In 3 of the 9 ESA pairs (en-cs, en-es, en-is) a single system wins at every vertex (R* = 0). W does not change the decision there, so those pairs test "find the dominant system" rather than robust selection. The declared analysis keeps them.

## What this supports

A defensible empirical statement, with its scope:

> For minimax-regret selection over a declared weight set, allocating audit labels toward the systems still in contention beats allocating by estimated noise (Neyman/ASI) or uniformly. This holds on 12 real MT panels, two proxies, two shapes of W, and budgets of 10–20%, where the reductions are about 25–38%. At the declared primary budget of 5%, the declared rule was not met (7/9 pairs, about 9%). The one large failure, en-cs, turned out to be a flaw in our comparator implementation (notes/encs_probe.md). Whether the 5% claim holds with corrected comparators needs a declared rerun.

The pre-declared 5% rule was not met, so the paper cannot claim it at 5%. Spec §10 allows a diagnostic paper if the finding is distinct and replicated. The budget-dependent result and the dominant-system failure mode are the honest content. Whether that is enough for a paper is the user's call.

## Not done

- No population inference: the conditional replay CIs treat each panel as fixed, and the prompt-cluster bootstrap has not been run.
- No second task family. The PPE panel (external validation) is not yet run under this protocol.
