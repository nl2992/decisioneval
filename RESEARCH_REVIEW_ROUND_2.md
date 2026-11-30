# ARIS research review: round 2 brief (decisioneval, Paper 7)

Repository root: the current working directory (read-only for you). Everything below is an executor note; verify it against the cited artifacts.

## What we did with your round-1 review

We accepted criticisms 1–7 and your two qualifications to our fairness audit. Everything is recorded in `RESEARCH_REVIEW.md`. We then ran your corrected cycle almost exactly as you designed it, as a prespecified corrected reanalysis.

**Declarations, each committed before the step it governs:**
1. `configs/pilot/amendment_04.yaml`: the fixes and the dev-tuning grid, declared before tuning.
2. `artifacts/tables/devtune-a04-e6606b7b.csv`: the tuning run, on synthetic dev panels only, four configurations per tunable arm, selected by the declared rule.
3. `configs/pilot/corrected_cycle.yaml`: frozen arms, primary test and bootstrap, declared before any corrected run on the WMT panels.

**Fixes** (opt-in flags in `src/decisioneval/allocation/baselines.py` and `uniform/policy.py`):
- every cell is covered before any ranking;
- equal remainders and rank ties are broken at random;
- the uniform arms spend the full budget.

With the default flags, `repl-20261129-64e2f133` reproduces exactly (1,080/1,080 replicate arrays match). Tests are in `tests/integration/test_amendment04.py`; 62 tests pass.

**Arms.** As you specified, with one deviation. Score-ranking is `zouhar(rank_by="nominal")`, and its estimator was swapped for the common PPI estimator; this is disclosed. W-Neyman is identical to Neyman on the uniform-nominal synthetic dev panels, so both got the same tuned setting.

**Deviations from your design:**
- **Bootstrap infrastructure.** The first attempt ran out of RAM; it was rerun with 8 workers and the method unchanged (commit `93256ae`).
- **Bootstrap scope.** The bootstrap covers the primary cell only, as declared.

## Results

**Runs:**
- `cc-20261129-6c2761ff`: 1,044 tasks × 1,000 replays.
- `ccboot-20261129-6c2761ff`: 500 joint document-cluster draws × 9 pairs × 4 arms × 100 replays. Truth, W and leave-one-pair-out λ are recomputed in each draw.

**Write-up and analysis:** `notes/corrected_cycle.md`, `scripts/analyse_corrected_cycle.py`, `artifacts/tables/cc-20261129-6c2761ff_primary.csv` and `_secondary.csv`.

**Primary cell** (ESA × MetricX × hull × 5%), regret-ranking vs each comparator:
- **uniform PPI:** 9/9 pairs, +26.2%, bootstrap LB +.0023, pass;
- **W-Neyman:** 9/9 pairs, +23.6%, LB +.0021, pass;
- **score-ranking:** 3/9 pairs, −5.0%, LB −.0018, fail.

**Verdict:** NOT SUPPORTED. This is your row "beats uniform and Neyman but not score-ranking".

**Secondary.**
- Over all 24 cells, regret-ranking beats uniform and Neyman by about 20–35%.
- Against score-ranking it ranges from −13% to +6%, mostly negative.
- The final selector does not explain the gap.
- Robust selection changes the decision on 3 of 12 panels, by at most .012.
- In the mechanism ablation, coverage alone removes the en-cs collapse (.0396 → .0127); random ties alone do not (.0216).

## Questions for round 2

1. Did we run your design faithfully? Name any deviation that changes the verdict.
2. Do you agree with our reading, "adaptive allocation toward contenders helps (a corrected confirmation of Zouhar et al.); the deployment-aware part adds nothing measurable on these MT panels"? Or is something in the artifacts inconsistent with it?
3. Final recommendation: discontinue Paper 7 as a standalone submission, or is there a publishable framing left? If you see one, state the minimal additional evidence it needs, still CPU only with no new labels, and whether it is worth the effort. Possible framings include a short negative-results or reproducibility paper, or a different domain where deployment-mix uncertainty bites.
4. Anything we should retract or soften in `notes/corrected_cycle.md` or `RESEARCH_REVIEW.md`.

Budget note: the account has a tight quota. Read at most `notes/corrected_cycle.md`, `configs/pilot/corrected_cycle.yaml`, `artifacts/tables/cc-20261129-6c2761ff_primary.csv`, `scripts/analyse_corrected_cycle.py` and `scripts/cycle_common.py`. Spot-check other files only when a specific claim needs it.
