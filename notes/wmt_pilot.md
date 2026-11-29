# WMT pilot: first real-panel comparison

**Run ID:** `wmt-pilot-20261129-d50eaaae`
**Config:** `configs/pilot/wmt_pilot.yaml`, SHA256 `d50eaaae…`, declared and committed in `215453f` before any target-panel run
**Runtime:** 591 s; 1,000 replays per setting × budget; seeds shared across arms
**Analysis:** `scripts/analyse_wmt_pilot.py`, as declared
**Figure:** `figures/out/fig_wmt_pilot.pdf`
**Tables:** `artifacts/tables/wmt-pilot-20261129-d50eaaae{.csv,_reps.npz,_diag.json}`

**Design:**
- Settings: 3 MQM panels × 2 proxy roles (MetricX-QE metric; GEMBA LLM judge).
- W: emphasis hull, ρ = .5, around the panel's domain mix. Gold: MQM clipped at 25 and rescaled.
- λ comes from the dev pairs (ja-zh, zh-en).
- Every method uses its frozen synthetic-dev setting; nothing was tuned on WMT.
- All numbers are conditional on the finite panel. The 3 panels are the independent units.

## Go/no-go diagnostics (spec §11)

| setting | K | dev λ / r | oracle R* | distinct vertex winners | nominal winner = minimax choice | proxy-only excess |
|---|---|---|---|---|---|---|
| WMT24 en-de, metric | 17 | .22 / .27 | .0090 | **4** | **no** | .0070 |
| WMT24 en-de, LLM judge | 17 | .24 / .25 | .0090 | **4** | **no** | .0144 |
| WMT24 en-es, metric | 14 | .22 / .27 | .0003 | 2 | yes | .0101 |
| WMT24 en-es, LLM judge | 14 | .24 / .25 | .0003 | 2 | yes | .0099 |
| WMT23 en-de, metric | 12 | .40 / .55 | .0239 | 2 | yes | .0358 |
| WMT23 en-de, LLM judge | 12 | .36 / .46 | .0239 | 2 | yes | **0** |

- **The decision ambiguity is real but small.**
  - On the primary panel (en-de 2024), each of the 4 domain-emphasis vertices picks a different winner, and the nominal-mix winner is not the minimax-regret choice.
  - The stakes are small on the [0, 1] scale: R* ≈ .009, and the second-best system is .007 behind. One unit is 25 clipped MQM points, so .01 ≈ 0.25 MQM points.
- **The proxies are weak within cells** (dev r ≈ .25–.55), so dev λ ≈ .2–.4.
  - On en-es the transferred λ *hurts*: dev-λ PPI is worse than human-only at every budget (.0113 vs .0076 at 5%).
  - λ fitted on ja-zh does not transfer to en-es.
- **Proxy-only is a serious comparator.** It buys no labels, yet in 2 of 6 settings it beats every labelled arm at 5%: en-de metric (.0070) and WMT23 LLM judge (0, perfect).

## Primary comparison (declared): DBAA-MR vs the strongest deployable arm, 5% budget

| panel / proxy | strongest | MR | strongest | MR − strongest [95% CI] | rel. | MR vs uniform PPI |
|---|---|---|---|---|---|---|
| en-de 2024 / metric | Zouhar r10 | .0120 | .0102 | +.0019 [+.0011, +.0026] | −18% | +13% |
| en-de 2024 / judge | Zouhar r20 | .0127 | .0110 | +.0016 [+.0008, +.0024] | −15% | +4% |
| en-es 2024 / metric | Zouhar r20 | .0086 | .0057 | +.0029 [+.0021, +.0038] | −51% | +24% |
| en-es 2024 / judge | Zouhar r20 | .0080 | .0052 | +.0028 [+.0019, +.0037] | −53% | +22% |
| en-de 2023 / metric | Zouhar r10 | .0217 | .0201 | +.0016 [−.0007, +.0038] | −8% | +22% |
| en-de 2023 / judge | Zouhar r10 | .0218 | .0205 | +.0014 [−.0008, +.0036] | −7% | +26% |

**Declared gate, at 5% with the primary-metric proxy:**
- Mean relative change vs strongest: **−25.8%**, so MR is *worse*.
- MR is better in direction on **0 of 3** panels.
- Singleton-W degradation: none. MR beats uniform on the nominal objective everywhere.

**Status: NOT_MET.**

**At larger budgets:**
- On WMT23 en-de, MR is significantly the best: −.0020 [−.0034, −.0006] at 10%; −.0021 [−.0032, −.0010] at 20%.
- On the 2024 panels, Zouhar stays ahead or ties.

## Reading

1. **The ranking of methods matches synthetic v5 more than v6.** The regret-ranked 1/rank rule (Zouhar, adapted) is the strongest method on real panels at the primary budget. DBAA-MR's synthetic advantage did not transfer.
   - Likely reasons: on these panels the proxy is weak, R* is tiny, and there are only ~6 labels per cell at 5%.
   - Under those conditions, MR's contrast-level, domain-specific targeting has too little signal to estimate near-active contrasts.
   - Coarse system-level refocusing is more robust.
2. **Focusing beats uniform on real data too.** Every focusing arm (MR, Zouhar, and D3 in most settings) beats uniform dev-λ PPI by 4–26% at 5%. Variance-oriented allocation (Neyman, ASI) does not help; ASI is the worst labelled arm on en-es.
3. **The absolute stakes are small, and proxy-only sometimes wins.** A paper claim about "avoidable regret" must report absolute regret in MQM points and the proxy-only baseline next to every result.
4. **λ transfer across language pairs is fragile** (en-es). Amendment 02's dev-λ is not uniformly safe; a per-panel check or λ = 0 fallback needs to be declared.

**Per spec §7/§11:** the method claim is NOT_MET on the declared real-panel gate. The scientifically distinct, replicated finding is (2)–(3): objective-matched focusing beats variance allocation, and proxy-only is competitive at these stakes. A diagnostic or empirical paper is possible; a "new allocation method" paper is not supported.

Not yet run: the ESA replication pairs and the secondary W (L1 ball) sensitivity.
