# ARIS research review: 2026-11-29

This review followed the ARIS `research-review` workflow. The reviewer was Codex CLI 0.167 running `gpt-6-astra` at reasoning effort **xhigh**, in a read-only sandbox, on thread `01a22a94-be40-7730-84bc-b7880e4f6202`. The user forbids ultra effort.

- **Brief:** `RESEARCH_REVIEW_REQUEST.md`. The prompt asked the reviewer to read at most five files because of the user's quota.
- **Raw response:** `.aris/traces/research-review/2026-11-29_run03/round1_response.md`.
- **Earlier attempts:** runs 01 and 02 stopped at the provider usage limit and produced no review content.

Only one round has run so far.

## Verdict

**Reject at ACL main and Findings as currently framed. The track stays DIAGNOSTIC_ONLY, the method gate stays NOT_MET, and the DBAA method paper stays withdrawn.** The reviewer would allow one bounded correction cycle for a narrow empirical paper, and would discontinue Paper 7 as a standalone submission if that cycle fails.

## What the reviewer verified as correct

- The replication numbers: 7/9 pairs better at 5%; +8.50% vs Neyman and +8.93% vs uniform, both below the 10% threshold; 9/9 pairs better at 10–20%.
- The empty-cell mechanism in `baselines.py` (`_Acc.mu()` returns λ·F̄ for an unlabelled cell; the rounding is deterministic).
- The uniform-baseline underspend in `uniform/policy.py`.
- That the Ao-style bounds are correctly disclaimed as an allocation heuristic, with no certificate claimed.

## Main criticisms (accepted)

1. **"Allocation matters more than the estimator" was never tested.** Almost every arm shares the PPI estimator. Drop the sentence.
2. **"Focusing beats variance allocation" is too broad.** The 24/24 count compares the best of three arms with the best of two, with the bests picked from test outcomes. The ASI arm is one particular uncertainty heuristic, so beating it says nothing about active testing or active statistical inference in general.
3. **The "proxy-only is a coin flip" claim is unjustified.** Settings share panels across proxies, two weak correlations do not show unpredictability, and target r is not an ex-ante statistic. Non-significant differences are not ties.
4. **W matters less than the brief implied.** Nominal and minimax choices differ on only 3/12 panels. The value of robust selection is R_W(nominal winner) − R_W(minimax choice), not R*.
5. **There is no evidence for a transition at 10% budget.** The 5% results are contaminated by the comparator defects, and only three budgets were run. The budget is also a fraction of item–system entries, not of cells.
6. **Novelty.** Concentrating labels on competitive MT systems is the core of Zouhar et al. (EMNLP 2026). The only distinct contribution would be the deployment-mixture objective, and its added value is unmeasured.
7. **Supervision accounting.** The leave-one-pair-out λ uses 59k–74k dev labels per target pair. "5% labels" is a marginal target budget on top of that supervision, not the total.

## Qualifications to our own audit (accepted)

- Fixing the comparators is **not** guaranteed to make them stronger, so "can only make the NOT_MET firmer" was overstated. The historical result stands, but any corrected ranking has to be measured.
- Matching the comparators' objective to ours (ranking by regret) is correct design, not an unfair advantage for them.
- The en-cs correction from .0395 to .0127 was printed but never saved as an artifact, so it should not be cited.

## Follow-up check run after the review (evaluator side, `scripts/diagnostics/robust_value.py`)

This is the value of robust selection on each panel, R_W(nominal winner) − R* on the [0, 1] scale:

| panel | emphasis hull | L1 ball |
|---|---|---|
| ESA en-hi | .0095 | .0034 |
| ESA en-zh | .0005 | 0 |
| MQM WMT24 en-de | .0121 | .0024 |
| the other 9 panels | 0 | 0 |

On 9 of 12 panels, robust selection picks the same system as the nominal mix. The largest gain is about .012, roughly 0.3 MQM points. That is the same size as the excess regret the allocation arms leave behind at 5% (.007–.04). **On these MT data, uncertainty about the deployment mix rarely changes the decision, and when it does the stakes are small.** This undercuts the premise of the paper, not just the method.

## Results-to-claims matrix (reviewer's, for the proposed corrected cycle)

| corrected outcome | allowed claim |
|---|---|
| Regret-ranking passes all three comparisons *and* robust decisions give meaningful absolute gains | Evidence for deployment-aware allocation on these MT panels; Findings becomes plausible |
| Regret-ranking beats uniform and Neyman but not score-ranking | Adaptive allocation helps, but the robust contribution is unsupported (replicates Zouhar) |
| Only the 10–20% results stay positive | Higher-budget descriptive advantage; no transition claim |
| The corrections only remove the en-cs anomaly | A reproducibility note, not a top-venue paper |
| Effects vanish with equal spending and equal tuning | Withdraw superiority claims; discontinue |
| W changes some choices but gains are negligible | Report decision sensitivity with small measured benefit |
| Proxy-only competitive in some settings | Conditional heterogeneity only |

The follow-up check above already puts the robust-value row at "negligible" for 9/12 panels, before any corrected cycle runs.

## Proposed corrected cycle (round-1 historical design; since declared and run, see Round 2)

- **Arms:**
  - full-budget uniform human-only;
  - full-budget uniform PPI;
  - residual Neyman;
  - W-weighted Neyman (`adapted`);
  - Zouhar score-ranking with the common PPI estimator;
  - minimax-regret ranking (`adapted`);
  - proxy-only.

  Ao-style and ASI move out of the main claim.
- **Fixes:** cover every cell before any ranking (charged to the budget); random tie-breaks; full spending.
- **Tuning:** four prespecified configurations per tunable arm on the synthetic dev panels only.
- **Settings:** both W shapes on all 12 panels, both proxies, budgets of 5/10/20%.
- **Mechanism ablation:** at 5%, run the original code, coverage only, random ties only, and both.
- **Primary test:** regret-ranking vs uniform PPI, W-Neyman and score-ranking. Each comparison needs ≥ 7/9 panels better, a mean relative reduction ≥ 10%, and a positive simultaneous lower bound from a document-cluster bootstrap (500 × 100 replays, Bonferroni).
- **Framing:** it must be described as a prespecified corrected reanalysis of data we have already looked at, not as independent confirmation.
- **Cost:** CPU only. The replays take about 1–2 h; the cluster bootstrap is the expensive part, at an estimated 10+ h.

## Executor assessment

The reviewer's design is sound. But the robust-value check shows the deployment-mixture objective, the only distinct contribution left, changes the MT decision on 3 of 12 panels, by at most .012. Even a clean pass of the corrected cycle would most likely land in the "robust contribution negligible" row. **My recommendation is to discontinue Paper 7 as a standalone submission.** Keep the repository as a technical record, and fold the useful negative findings into another paper's related-work or limitations section if that helps. The decision is the user's.

## Closest prior work flagged by the reviewer

Zouhar et al. EMNLP 2026 (arXiv 2608.03437); Ao et al. arXiv 2601.21471v2; Kossen et al. ICML 2021; Zrnic & Candès ICML 2024; Garivier, Kaufmann & Koolen COLT 2016; Chen et al. AISTATS 2025. These have not yet been checked by `citation-audit`.

## Round 2 (2026-11-30)

- **Reviewer:** same thread, `gpt-6-astra`, effort **high** (the user caps reviewer effort at high), read-only.
- **Brief:** `RESEARCH_REVIEW_ROUND_2.md`.
- **Raw response:** `.aris/traces/research-review/2026-11-29_run03/round2_response.md`.
- **Earlier attempt:** a first resume attempt failed on the usage limit, with the model unpinned (`round2_meta.md`).

**Verdict: discontinue Paper 7 as a standalone ACL/Findings submission. No further experiment is needed to justify stopping.** DIAGNOSTIC_ONLY, the corrected-allocation verdict NOT SUPPORTED and the DBAA gate NOT_MET all stand. A repository technical report is justified after the wording corrections.

**What the reviewer verified:**
- the frozen configurations match the declared dev-selection rule;
- Neyman and W-Neyman share a setting legitimately;
- the coverage, tie-break and full-spend fixes are implemented;
- all 864 labelled rows spent exactly B;
- the main run is clean at the declaration commit;
- the bootstrap has 18,000 rows and reproduces the reported bounds;
- the declared rule was applied correctly;
- regret-ranking is worse than score-ranking in 17 of 24 secondary cells.

**Corrections, all accepted and applied in notes/corrected_cycle.md:**
- "adds nothing measurable" becomes "no advantage shown for the tested, dev-tuned procedure", with no equivalence claimed and the opening-fraction confound noted;
- "corrected confirmation of Zouhar" becomes "corrected reanalysis consistent with Zouhar's principle";
- the random-ties result is stated as the observed partial improvement;
- the robust-value comparison is softened, with the WMT24 en-de exception and "context, not an upper bound";
- the bootstrap bound is no longer called "conservative";
- the unsynchronised resampling of shared source documents is noted as an open qualification;
- the robust final selector does lower regret descriptively; it is the regret-aware *allocation* that is unsupported.

**Not recommended:** a fixed-opening-fraction comparison plus an equivalence analysis. It would sharpen the negative result, but it would not fix novelty. A different domain is a separate project, not a rescue of Paper 7, and must not be chosen by looking at outcomes.
