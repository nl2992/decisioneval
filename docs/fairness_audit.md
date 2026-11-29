# Fairness audit of the allocation arms (2026-11-29)

The user asked whether the implementation weakens our method or strengthens others, in either direction. This audit compares `allocation/robust/dbaa.py` (DBAA-D3, DBAA-MR), `allocation/baselines.py` (comparators) and `allocation/uniform/policy.py` (uniform PPI, human-only). It also reviews the dev-tuning record in notes/stage1_synthetic.md §6, §8 and §10 and the git history of those files.

**Summary:** none of the asymmetries found weakens DBAA. Five favour DBAA, by handicapping the comparators or the uniform baselines. Three favour the comparators. The pro-DBAA asymmetries are the larger ones. So DBAA's synthetic wins (grids v4 and v6) and its "beats uniform" margins are likely overstated. The real-data verdict (DBAA-MR loses to Zouhar, gate NOT_MET) stands, and if anything is conservative.

## Asymmetries that favour DBAA (handicaps on the other arms)

| # | where | what | effect |
|---|---|---|---|
| A1 | `zouhar`, `ao_lucb` round 1 | Round 1 is `B // rounds`. At 5% that is fewer labels than cells on all 3 MQM panels and 8/9 ESA pairs, so cells stay unlabelled. An empty cell is estimated as λ·F̄ (≈ .2 × the proxy mean), so its system ranks at the bottom and is starved. DBAA-MR's first round (20%) and D3's stage 1 (50%) always cover every cell. | Large where it bites: Zouhar's en-cs excess regret is .0395 as run vs .0127 with coverage (notes/encs_probe.md). It also distorted the comparators' dev tuning; Ao-style's −14% at 5% on dev is probably this. |
| A2 | `_allocate` | Equal remainders are broken by index, so the same cells are empty in every replicate. MR uses `_allocate` too but always covers first, so it is hardly affected. | Makes A1 systematic rather than random. |
| A3 | dev tuning (notes §6, §8, §10) | Settings tried: D3 about 12, MR 11 (including a first-round size `first_frac`), Zouhar 6, Ao 5, ASI 3, Neyman 2. The first-round size, which turned out to matter, was a knob only MR had. | More optimistic tuning for DBAA, recorded at the time as an "optimism caveat" but not corrected. |
| A4 | `ao_lucb` challenger | The challenger is chosen from Hoeffding bounds on plain Y means (`ybar`), not prediction-powered bounds. Ao et al.'s method is *prediction-powered* LUCB. Empty cells get vacuous bounds, which compounds A1. | Weakens the Ao-style comparator relative to its published design. |
| A5 | `uniform_ppi` (uniform PPI and human-only) | The per-cell count is `floor(B / cells)`, so `B mod cells` labels are never spent: 1.2% (WMT24 en-de), 9.9% (WMT24 en-es) and 13.0% (WMT23 en-de) of the 5% budget, and 1.9–2.7% on the ESA pairs checked. Every adaptive arm spends the full budget. | The uniform baselines get fewer labels. This inflates "DBAA/Zouhar beats uniform" margins (pilot 4–26%, H1b, grid v4). |

## Asymmetries that favour the comparators

| # | what |
|---|---|
| B1 | Zouhar ranks systems by estimated *minimax regret*, our objective-matched adaptation, which is stronger than the native score ranking. |
| B2 | The pilot gate compared DBAA-MR with the *best* of seven arms per setting, chosen after the run. That favours the comparator side. |
| B3 | Zouhar was re-tuned (r10 → r20) for fairness before grid v6. |

## Shared and neutral

All arms use the same PPI estimator (`_Acc`, or the identical formula in `dbaa`), the same dev λ, the same W vertices, the same replay seeds and the same budget accounting. No comparator code changed after any result was seen: `baselines.py` was written in `046f054` (before grid v5), and `7fa9f04` only added a `dbaa_mr` entry point.

## Consequences

- **Grid v4** (D3 −10%/−26% vs uniform) and **grid v6** (MR best arm, +4.8% vs Zouhar at 5%) are suspect. Both compared against a handicapped uniform (A5) and, in v6, handicapped Zouhar and Ao-style (A1–A4).
- **The WMT pilot NOT_MET** stands. Zouhar won despite A1–A3.
- **Replication H1** (Zouhar vs Neyman) is affected by A1 only; Neyman is unaffected. **H1b** (Zouhar vs uniform) is affected by A1 and A5 in opposite directions.

## Proposed correction (amendment 04, expanded; not yet declared)

1. Every multi-round arm's first round covers every cell (A1). Tie-breaks are random under the policy seed (A2).
2. Uniform PPI and human-only spend the full budget, handing out the remainder by random largest-remainder rounding (A5).
3. The Ao-style challenger uses prediction-powered contrast bounds (A4).
4. Each comparator gets a first-round-size knob and the same dev-tuning budget as MR: 11 settings, same dev panels, chosen before any held-out run (A3).
5. Rerun grids v5 and v6, the WMT pilot and the replication as new declared runs, and report old and new results side by side.
