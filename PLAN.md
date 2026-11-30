# PLAN — DecisionEval

The full spec is in [docs/spec.md](docs/spec.md). Status: ✅ done · 🟡 in progress · ⬜ not started.

## Stage 0 (days 1–2)
- 🟡 Read the closest papers, including **Ao et al. v2 EC.6**, which is the main novelty risk. PDFs are listed in `papers/manifest.csv`.
- ✅ WMT and PPE fetched (`scripts/fetch_data.py`, SHA256 in `data/manifests/sources.json`) and validated (`scripts/validate_panel.py`); counts in [docs/data_readiness.md](docs/data_readiness.md). WMT is the primary panel. PPE correctness is external validation only (4 systems, no common items). Per-WMT-test-set licence terms still to confirm.
- 🟡 Exact regret oracle:
  - `objectives/regret`: vertex enumeration plus a per-pair LP cross-check.
  - `estimators/ppi`: the λ-residual estimator.
  - `certification`: Hoeffding rectangle bounds and the excess-regret certificate.
  - Unit tests cover all three.
- ✅ Finite-panel replay (`replay.py`): gold only via paid audits, every draw charged and logged, evaluator-RNG uniform final draws. Synthetic panels (`simulation.py`), D0 uniform PPI baseline (`allocation/uniform/policy.py`). Leakage tests (`tests/leakage/`) and an end-to-end unbiasedness/coverage check (`tests/integration/`). 
- ✅ Declaration v1.0 frozen plus amendment 01 (hash-checked by `declaration.py`). Panel loaders `datasets/wmt/loader.py` (aligned: wmt24 en-de 17×486, en-es 14×622, wmt23 en-de 12×460, nine ESA pairs) and `datasets/ppe/loader.py` (masked: 81,760 responses × 4 systems). Replay supports masked panels.

## Stage 1 (days 3–4)
- ✅ Synthetic coverage grid (`synth-20261128-ecc523b0`): coverage ≥ .991 everywhere and PPI unbiased, but the certificate never fires at ε = .01, and D0 PPI with a pilot-fitted λ does not beat human-only at 5%. See notes/stage1_synthetic.md.
- ✅ Amendment 02 + grid v2 (`synth-20261128-3e9aef5f`): with λ fitted on a dev panel, PPI MSE is about .87× human-only for informative proxies and never worse than human-only. It is now the primary PPI baseline. Certificate addressed by amendment 03.
- ✅ Amendment 03 + grid v3 (`synth-20261128-99b5d9f4`): the pair × vertex contrast certificate gives 0.56× the rectangle bound and certifies clear winners at ε = .01 (.92–1.00 at 20%). Near ties cannot certify at feasible n (analytic). See notes §5.
- ✅ DBAA-D3 adaptive policy (`allocation/robust/dbaa.py`), dev-tuned and then run in grid v4 (`synth-20261128-b8b70f19`): −10.3% excess regret vs uniform dev-λ PPI at 5% and −26.1% at 20%, never significantly worse. D2 ≈ 0. Costs: MSE and certificate power. Next: the Neyman, Ao-style and active-testing comparators, then real WMT panels.
- ✅ Comparators (`allocation/baselines.py`, docs/comparators.md) and grid v5 (`synth-20261128-4d450db7`): the regret-ranked Zouhar adaptation beats DBAA-D3 at 5% (−18.5% vs −10.3% vs uniform); they tie at 20%. Variance allocation (Neyman, ASI, even oracle) ≈ uniform. **NOT_MET** for the DBAA method claim; next direction is the user's decision (notes §9).
- ✅ DBAA-MR redesign (multi-round refocusing) and grid v6 (`synth-20261128-3cc888b3`): best arm at both budgets. It is 4.8% better than the strongest comparator at 5% (≈ 2.7 s.e.) and 28% better at 20%. The gate analogue is met only at 20%. Next: real WMT panels.
- ❌ WMT pilot (`wmt-pilot-20261129-d50eaaae`): **gate NOT_MET**. The regret-ranked Zouhar rule beats DBAA-MR at 5% on all 3 real panels. Focusing beats uniform (4–26%); proxy-only is competitive; λ transfer is fragile. Next: the user's decision (diagnostic paper vs pivot). See notes/wmt_pilot.md.
- 🟡 Pivot to an empirical finding (DIAGNOSTIC_ONLY). Replication `repl-20261129-64e2f133`: focusing beats variance and uniform allocation at 10–20% on 9/9 ESA pairs and under the L1 W, but the declared 5% rule is NOT_SUPPORTED (7/9 pairs, +8.5%; en-cs failure mode). See notes/replication.md.
- ❌ ARIS review round 1 (RESEARCH_REVIEW.md): reject as framed. Corrected cycle `cc-20261129-6c2761ff`: regret-ranking beats uniform and W-Neyman (9/9, ~25%) but **not** Zouhar-style score-ranking (3/9, −5%). The deployment-aware claim is NOT SUPPORTED; robust selection changes 3/12 decisions by ≤ .012. See notes/corrected_cycle.md.
- ✅ Figure 1 overview schematic and the grid MSE figure (`figures/`, STYLE.md conventions).
- ⬜ First real panel. Measure winner reversals under the pre-declared W, and the proxy–gold gap.
- **Pilot gate:** we need meaningful decision reversals under plausible W, plus nonzero avoidable regret at finite budget. If we don't get them, pivot the dataset before the confirmatory runs.

## Stage 2 (days 5–9)
- ⬜ Baselines: uniform human, PPI/PPI++, stratified Neyman, Active Testing, Active Statistical Inference, Zouhar inverse-rank/dynamic, the Ao robust extension, and generic robust/Pareto best-arm identification.
- ⬜ Fix the budget and cost contract, including shared-reference vs output-specific audit units.

## Stage 3 (days 10–16)
- ⬜ D2: worst-vertex pair-gap variance, convex.
- ⬜ D3: decision-boundary-aware allocation. Tune on dev only.
- ⬜ Theory note: assumptions, proofs or counterexamples, written only after checking multi-objective best-arm identification and Ao EC.6.

## Stage 4 (days 17–24)
- ⬜ Frozen confirmatory runs on at least 3 settings across at least 2 NLP task families, covering robust and nominal objectives, multiple judges, cost frontiers, coverage and negative controls.

## Stage 5 (days 25–32)
- ⬜ Manuscript and reproducibility release.

## Main gate (provisional; freeze in decision_log during the pilot)
- At the primary budget, at least a 15% relative reduction in excess robust regret against the strongest objective-matched comparator. The paired CI must exclude 0.
- No material degradation on singleton W.
- The same direction on at least 2 independent settings.
- Calibrated false-certification rate ≤ δ = .05.
- `NOT_MET` if the gain appears only with extreme W, only against the uniform baseline, or only in synthetic data.
