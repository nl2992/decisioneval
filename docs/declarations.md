# Pre-declaration: W, gold transforms, proxies (DRAFT)

**Status: DRAFT, not frozen.** The machine-readable version is [configs/pilot/declarations.yaml](../configs/pilot/declarations.yaml), and the code is in `src/decisioneval/objectives/weights/sets.py` and `src/decisioneval/transforms.py`.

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
  - Fractions: 1%, 2%, 5%, 10% and 20% of the panel's label count.
  - **Primary budget: 5%.**
  - Pilot: 5 labels per cell, charged to the budget.
- **Tolerances.** δ = .05, ε = .01, tie tolerance = .005.
- **Feasibility check (still to do before freezing).** At 5% on wmt24 en-de (17 × 486 ≈ 8,262 labels, so about 413 labels), a 5-label pilot across 68 cells uses 340 labels. That leaves almost nothing for the final stage. Two options:
  - (a) lower the pilot to 2 per cell, or
  - (b) make 10% the primary budget for the 17-system panel.

  This depends only on counts, so it can be settled without looking at gold.
