# ARIS research review: round 1 brief (decisioneval, Paper 7, ACL 2027)

Repository root: the current working directory (read-only for you). Everything below is an executor note: verify it against the cited files before relying on it.

## 1. Where the project stands

**Original goal** (`docs/spec.md`): a new audit-allocation method, DBAA. With K candidate MT systems, cheap proxy scores (MetricX-QE, a GEMBA LLM judge), a small budget of paid human labels, and a declared set W of plausible domain weightings, DBAA chooses which (domain, system) cells to label so that the selected system has low worst-case regret over W. The estimator is PPI with λ fitted on a disjoint dev panel. The selection rule is minimax regret, exact at W's vertices.

**Method claim: withdrawn.**
- **WMT pilot** (`wmt-pilot-20261129-d50eaaae`; notes/wmt_pilot.md; config `configs/pilot/wmt_pilot.yaml`, declared in commit 215453f before the run). The gate was NOT_MET: at the primary 5% budget, the regret-ranked Zouhar 1/rank adaptation beats DBAA-MR on all 3 MQM panels.
- **The user chose to pivot** to an empirical or diagnostic paper.

**Replication** (`repl-20261129-64e2f133`; notes/replication.md; config `configs/pilot/replication.yaml`, declared in 6873711 before the run):
- **Block A:** 9 WMT24 ESA pairs × 2 proxies, emphasis-hull W.
- **Block B:** 3 MQM panels under the secondary L1-ball W.
- **Confirmatory H1** (Zouhar beats Neyman at 5%) and **H1b** (Zouhar beats uniform PPI): each better on 7/9 pairs, but with mean relative reductions of +8.5% and +8.9% against a 10% threshold. NOT_SUPPORTED.
- **At 10% and 20%:** 9/9 pairs, +29–38%. Block B: 3/3 at every budget.
- **Best focusing arm vs best variance arm:** the focusing arm is better in 24/24 settings (descriptive).
- **Proxy-only** (no labels) matches or beats the best labelled arm in 11/24 settings. Nothing measured in advance predicts when.

**Two problems found afterwards, in our own code. Please weigh them heavily.**
1. **en-cs probe** (notes/encs_probe.md, `scripts/diagnostics/`). The Zouhar and Ao-style comparators open with `B // rounds` labels, which is fewer than the number of cells. The same cells stay empty in every replicate because ties are broken by index, and an empty cell is estimated as λ·F̄. This starves the en-cs winner: Zouhar's en-cs regret is .0395 as run and .0127 when every cell is covered. This alone may explain why H1 missed its threshold.
2. **Fairness audit** (docs/fairness_audit.md). Five asymmetries favour DBAA:
   - the comparators' round 1 leaves cells empty (problem 1);
   - fixed tie-breaks;
   - more dev tuning for DBAA (11–12 settings vs 2–6), including a first-round-size knob only DBAA had;
   - the Ao-style challenger uses Y-only Hoeffding bounds rather than prediction-powered bounds;
   - the uniform baselines leave `B mod cells` labels unspent, up to 13% of the budget.

   Three asymmetries favour the comparators. The synthetic DBAA wins (grids v4 and v6, notes/stage1_synthetic.md) are therefore suspect. The proposed fix (an expanded amendment 04 plus reruns) is **not** done; the user has paused it and asked for this review.

## 2. Candidate empirical paper (our current best guess; attack it)

"For selecting an MT system under an uncertain deployment mix (minimax regret over a declared W), the way a small human-label budget is allocated matters more than the estimator. Allocating toward systems still in contention beats noise-based (Neyman, active-testing) and uniform allocation once the budget is about 10% of cells. At about 5% the advantage is unreliable, and naive rank-focusing implementations can starve the true winner. Using the proxy alone is a coin flip that no ex-ante statistic predicts. On real WMT panels W often changes the winner (2–4 distinct vertex winners), but the regret at stake is small (≈ .01 on [0, 1])."

## 3. Files to inspect

- **Spec and gates:** `docs/spec.md` (§2 novelty risk, §8 comparators, §10 gates).
- **Code:** `src/decisioneval/allocation/baselines.py`, `src/decisioneval/allocation/robust/dbaa.py`, `src/decisioneval/allocation/uniform/policy.py`, `src/decisioneval/replay.py`.
- **Runners and analysis:** `scripts/run_wmt_pilot.py`, `scripts/run_replication.py`, `scripts/analyse_replication.py`.
- **Raw results:** `artifacts/tables/wmt-pilot-20261129-d50eaaae*.{csv,json}` and `artifacts/tables/repl-20261129-64e2f133*.{csv,json}` (`_claims.csv` holds the per-pair paired differences).
- **Notes and records:** `notes/wmt_pilot.md`, `notes/replication.md`, `notes/encs_probe.md`, `docs/fairness_audit.md`, `docs/decision_log.md`, `docs/comparators.md`.

## 4. Questions

1. Is there an ACL-main or Findings paper here at all? Be blunt. If not, what is the smallest *different* paper this evidence supports, or should Paper 7 be discontinued?
2. Given the fairness audit, which existing results can a paper still cite, and which must be rerun before anything is claimed?
3. If we proceed, design the minimal experiment package, CPU only, with no new human labels allowed. Make it specific enough to declare before running: arms, fixes, tuning protocol, settings, budgets, the confirmatory test and its threshold.
4. Give a results-to-claims matrix for the plausible outcomes of that package.
5. What are the closest prior works that would make a reviewer say "already known"? Examples: Zouhar et al. 2026 on adaptive MT evaluation, Ao et al. 2026 on PP-LUCB, active testing (Kossen et al.), active statistical inference (Zrnic and Candès), and robust or multi-objective best-arm identification.
