# Pre-declaration: W, gold transforms, proxies (v1.0, frozen)

**Status: frozen 2026-11-28 as v1.0.** The SHA256 of the YAML is in `decision_log.md`. Any change needs a new version and a log entry. The machine-readable version is [configs/pilot/declarations.yaml](../configs/pilot/declarations.yaml), and the code is in `src/decisioneval/objectives/weights/sets.py` and `src/decisioneval/transforms.py`.

To freeze: after review, record the YAML's SHA256 in `decision_log.md`. This must happen **before** any WMT per-system or per-domain human mean is computed.

Every choice below uses only metadata already in hand: domain counts, score ranges and proxy ranges. No WMT outcome (per-system or per-domain human means) has been looked at. PPE per-system accuracies *were* seen during the readiness check, so PPE stays an external-validation panel and that viewing is disclosed.

## 1. Weight set W

| | definition | why |
|---|---|---|
| Nominal mix w0 | Panel domain proportions (WMT). Uniform over the 5 benchmarks (PPE). | Spec: "a declared sensitivity set around observed mixes". The WMT test-set mix is what the evaluator observes, and the PPE benchmark sizes are fixed by construction. |
| **Primary W** | Convex hull of w0 and, for each domain g, the mix (1−ρ)·w0 + ρ·e_g, with **ρ = 0.5** | "Any one domain could become half the traffic." Each vertex is easy to explain, and there are only G+1 vertices. |
| Secondary W | L1 ball of radius **0.4** around w0, intersected with the simplex and **w_g ≥ 0.05** | Covers mixed shifts. The floor stops any domain being dropped entirely. |
| Sensitivity (E7) | ρ ∈ {0, .25, .5, .75}; r ∈ {.2, .4, .6} | ρ = 0 is the singleton-W negative control. |

Worked example, wmt24 en-de (486 segments): w0 = social .531, speech .228, news .185, literary .056. Under primary W each domain can reach weight up to (1+w0_g)/2, so literary reaches .528.

What W does **not** claim: it does not describe real deployment priorities (spec §1). It also does not cover changes in conditional quality within a domain.

## 2. Gold transforms to [0, 1]

| gold | primary | sensitivity | reasoning |
|---|---|---|---|
| MQM (≤ 0; observed range −150 to 0) | Y = 1 − min(−MQM, 25)/25 | clip 10; clip 50; binary "no major error" (penalty < 5) | Under WMT MQM weighting, one major error costs 5 points, so a clip of 25 equals five major errors. This keeps the long tail from dominating the means. |
| ESA (0–100) | Y = ESA/100 | none (no principled threshold) | Already bounded. |
| PPE correctness | binary as given | none | Already bounded. |

Pick these transforms on what they mean, not on the results they give. Sensitivity results are reported whichever way they come out.

## 3. Proxies

- **WMT, reference-free only.** References are a costly human product, so a reference-based metric would amount to a hidden free label.
  - Primary LLM-judge proxy: `gemba_esa-src`.
  - Primary metric proxy: `MetricX-24-Hybrid-QE-src`.
  - Secondary: `CometKiwi-XXL-src`, `XCOMET-QE-src`.
- **PPE.** Primary: `Skywork-Reward-Gemma-2-27B`. Secondary: `ArmoRM-Llama3-8B-v0.1`.
- **How the proxies were chosen.** Every proxy was fixed in advance from public reputation and from its role (LLM judge vs. learned metric vs. reward model). None was chosen by agreement with gold.
- **Transform.** A mid-rank empirical CDF over all (item, system) proxy scores in a panel. Proxies are fully observed, so this transform uses no gold. All mt-metrics-eval scores are stored higher-is-better: MetricX is stored negated, ranging −44.7…0. So no sign flips are needed.

## 4. Panels, units, budget

- **Panels.** WMT primary is wmt24 en-de MQM. Settings 2 and 3 are wmt24 en-es MQM and wmt23 en-de MQM. ESA language pairs serve as a replication. Human references are excluded as systems. The canary segment is dropped.
- **Clustering.** Documents are the clusters for the bootstrap.
- **Audit unit and cost.** One audit unit is one (segment, system) human score at unit cost. There are no system costs (c_m = 0), because measured per-system costs don't exist.
- **Budget.**
  - Fractions: 1%, 2%, 5%, 10% and 20% of the panel's label count. **Primary budget: 5%.**
  - **Pilot: 2 labels per cell**, charged to the budget. The pilot was originally 5 per cell. It was cut on 2026-11-28 because, at the 5% budget on wmt24 en-de, 5 per cell used 340 of the 413 labels.
  - **Common budget range for AUC: 5–20%.** After the pilot, 1% leaves a negative balance on every primary panel and 2% leaves only 0.3–1.1 labels per cell. Those two budgets are reported only for pilot-free methods and are excluded from cross-method comparisons.

  Final labels per cell after a 2-label pilot (counts only):

  | panel | labels | 5% | 10% | 20% |
  |---|---|---|---|---|
  | wmt24 en-de (17 × 486, 68 cells) | 8,262 | 4.1 | 10.1 | 22.3 |
  | wmt24 en-es (14 × 622, 56 cells) | 8,708 | 5.8 | 13.5 | 29.1 |
  | wmt23 en-de (12 × 460, 48 cells) | 5,520 | 3.8 | 9.5 | 21.0 |

  With about 4 labels per cell at 5%, λ estimated from a 2-label pilot will be noisy. lam_from_pilot falls back to λ = 0 when there is no proxy variance, and λ is clipped to [0, 1].
