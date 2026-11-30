**I would reject the current paper at ACL main and Findings.** The numerical signal is real, but the proposed interpretation exceeds the evidence. A narrowly scoped empirical paper may survive one corrected experiment cycle; the DBAA method paper should remain withdrawn.

I checked the five permitted files and made targeted checks of the replication configuration, analysis, runner, uniform policy, and associated result tables. I did not run experiments or modify files. The findings below distinguish verified results from executor interpretations.

1. **Is there a publishable paper here?**

   Possibly a short empirical paper about **whether adapting evaluation allocation to deployment uncertainty improves MT system selection**. The current evidence does not yet answer that question convincingly.

   Several things are correct:

   - In `repl-20261129-64e2f133`, the claim table reproduces the reported 5% results: 7/9 ESA pairs favour Zouhar’s adapted allocator, with mean relative reductions of **8.50% against Neyman and 8.93% against uniform PPI**. Both miss the declared 10% threshold.
   - At 10% and 20%, the reported 9/9 directional wins and approximately 29–38% reductions against Neyman are present.
   - The empty-cell mechanism is real: initialization can leave cells unaudited; `_Acc.mu()` assigns them `λF̄`; deterministic rounding and ranking can then perpetuate the disadvantage. These are directly visible in [baselines.py](/C:/Users/nigel/Desktop/ACL-27/decisioneval/src/decisioneval/allocation/baselines.py:56).
   - The code explicitly treats the Ao-style bounds as allocation heuristics and disclaims certification. That distinction is correct.

   The main problems are these:

   **“Allocation matters more than the estimator” has not been tested.** Most allocation comparisons share PPI. Comparing uniform PPI with uniform human-only estimation does not identify the relative importance of allocation and estimation across policies. Drop that sentence unless you run an allocation-by-estimator experiment.

   **“Focusing beats variance allocation” is too broad.** The 24/24 count is reproducible, but it compares the best of three focusing arms with the best of two other arms, selected using test outcomes. It establishes an empirical envelope, not a deployable selection rule. The assertion that selection effects are small is unsupported. Moreover, `asi` allocates uniformly across cells and uses `sqrt(F(1−F))` within cells. That is a particular uncertainty heuristic; a normalized MT score is not automatically a calibrated Bernoulli probability. Beating it does not establish superiority over active testing or active statistical inference generally.

   **“Proxy-only is a coin flip that cannot be predicted” is unjustified.** The 11/24 count is correct at 5%, but the observations reuse panels across proxies. Two weak correlations do not establish unpredictability, and target correlation requires target gold—it is not an ex-ante predictor. Likewise, nonsignificant PPI-versus-human differences are not evidence of ties or equivalence.

   **The practical role of W is substantially weaker than the brief suggests.** In the [diagnostic artifact](/C:/Users/nigel/Desktop/ACL-27/decisioneval/artifacts/tables/repl-20261129-64e2f133_diag.json), nominal and minimax choices differ on only **3/12 panels**: ESA en-hi, ESA en-zh, and MQM WMT24 en-de. Multiple vertex winners do not imply that robust selection changes the deployment decision. Also, oracle minimax regret \(R^*\) measures unavoidable compromise; it does not measure the benefit of choosing robustly. That benefit requires evaluating \(R_W(k_{\text{nominal}})-R_W(k_{\text{minimax}})\).

   **The evidence does not establish a 10% budget transition.** Five percent is contaminated by initialization defects, and only three budgets were tested. Furthermore, the runner defines budget as a fraction of `panel.Y.size`, meaning scored item–system entries—not the number of domain–system cells. The candidate narrative conflates these quantities.

   **The novelty problem remains severe after correcting the bugs.** Concentrating evaluation on competitive MT systems is already the central idea of Zouhar et al. A faulty local adaptation is not a discovery about rank focusing. The potentially distinct contribution is the deployment-mixture objective, and its incremental value remains unmeasured.

   My recommendation is one bounded correction cycle. If objective-matched allocation adds little over ordinary score-ranking allocation, discontinue Paper 7 as a standalone top-venue submission. Preserve the implementation diagnosis as a technical report or reproducibility note.

2. **Which existing results remain usable?**

   The results are not fabricated or numerically meaningless. Their interpretation needs tightening.

   | Existing evidence | Defensible use |
   |---|---|
   | Original H1/H1b failure in `repl-20261129-64e2f133` | Cite as the outcome of the original, subsequently diagnosed implementation. The original verdict remains unchanged. |
   | Higher-budget reductions | Cite as descriptive results of the implemented adaptations. Rerun before recommending corrected algorithms or claiming general superiority. |
   | Proxy-only choices, oracle regret, vertex winners | Retain as evaluator-side descriptions of the fixed panels. Comparisons against the “best labelled arm” must be recomputed after corrections. |
   | Uniform PPI versus human-only | Potentially retain at their **actual spent budgets**, since both use the same rounded allocation. Do not describe nominal budget as spent budget or nonsignificance as equivalence. |
   | DBAA synthetic advantages and comparisons against handicapped arms | Rerun if retained as evidence; otherwise withdraw those claims. |
   | en-cs correction from .0395 to .0127 | The mechanism is verified. I did not independently verify this correction magnitude from a saved probe-result artifact, so I would not treat the note alone as publication evidence. |

   The uniform underspend is confirmed in [policy.py](/C:/Users/nigel/Desktop/ACL-27/decisioneval/src/decisioneval/allocation/uniform/policy.py:49). The replication runner also records allocated `budget` as `labels`, rather than actual `spent`; corrected reporting should distinguish them.

   Two qualifications to the fairness audit matter:

   - **Fixes are not guaranteed to improve every comparator.** Additional coverage redistributes a fixed budget. The assertion that correction “can only” strengthen DBAA’s defeat is not established. The historical defeat stands; corrected rankings require measurement.
   - **Objective matching is appropriate experimental design**, not an unfair advantage to a comparator. Likewise, trying more configurations does not by itself prove held-out bias, although the unequal search and exclusive initialization knob weaken the comparison.

   The existing intervals are conditional replay intervals: [the analysis](/C:/Users/nigel/Desktop/ACL-27/decisioneval/scripts/analyse_replication.py:33) computes uncertainty over repeated audit seeds. They do not establish generalization across prompts or datasets. The 7/9 sign-test result is also not significant: approximately .090 before Holm and .180 afterward. Passing the declared magnitude rule after repair would not automatically resolve that statistical limitation.

3. **Minimal experiment package**

   I would narrow the paper and **exclude Ao-style and ASI from the main superiority claim**. A faithful reconstruction of those methods is unnecessary for testing whether deployment-aware allocation adds value over simple alternatives. If retained as named competitive baselines, their implementation fidelity must first be established.

   **Arms.** Use seven:

   - Full-budget uniform human-only.
   - Full-budget uniform PPI.
   - Residual Neyman PPI.
   - W-weighted Neyman PPI, explicitly labelled `adapted`.
   - Zouhar-style score-ranking allocation with the common PPI estimator, explicitly disclosing that estimator substitution.
   - Minimax-regret-ranking allocation with common PPI, labelled `adapted`.
   - Proxy-only.

   Report the score-ranking arm’s native nominal objective and its regret under W separately. Also report a diagnostic that applies the minimax final selector to its same acquired estimates; this separates allocation changes from final-decision changes. DBAA can remain a secondary historical comparator if desired, but it is unnecessary for this narrower question.

   **Corrections.** Every adaptive arm must cover every domain–system cell before using estimated rankings or variances. Charge these labels to B. Randomize equal allocation remainders and rank ties using the policy seed. Spend the full budget, including uniform remainders. After increasing initialization, repartition the remaining budget so total spending stays exactly B. Keep fixed-budget selection claims; do not introduce certification claims.

   **Tuning.** Use only the existing synthetic development panels. Give each tunable allocator four prespecified configurations: rank allocators use initial fractions `{0.2, 0.5}` × rounds `{10, 20}`; Neyman allocators use initial fractions `{0.2, 0.5}` × floor fractions `{0, 0.25}`. Coverage overrides a smaller initial allocation. Select by equal-weight mean excess regret across the existing development settings and three budgets, with a fixed tie rule. Uniform and proxy-only require no artificial tuning budget.

   Freeze λ estimation and expose the same development information to eligible arms. Report its label cost separately: the current ESA protocol uses **59,285–74,439 development labels per target pair**, according to the diagnostics. This does not demonstrate target-label leakage, but “5% labels” is a marginal target-budget claim conditional on substantial historical supervision, not a complete accounting of supervision.

   **Settings and budgets.** Retain all nine ESA and three MQM panels, both proxies, and budgets `{5%, 10%, 20%}` of item–system entries. Keep the already declared emphasis hull and L1 ball unchanged, and apply both to the same panels so W shape is not confounded with panel family. Primary evaluation remains nine ESA panels, MetricX, emphasis hull, 5%. Other results are secondary. Retain dominant-system panels.

   **Mechanism check.** At 5%, run a small diagnostic on all nine ESA pairs using the original rank-r10 settings: original implementation, coverage correction only, randomized ties only, and both corrections. This is needed to distinguish coverage from deterministic allocation effects. Give these new runs identifiers and retain their actual allocation counts.

   **Primary test and threshold.** Let \(e_{a,p}\) be mean excess regret for arm \(a\) on panel \(p\). Compare regret-ranking against uniform PPI, W-weighted Neyman, and score-ranking allocation with the common minimax final selector. For each comparison require:

   - Positive improvement on at least 7/9 panels.
   - Equal-panel mean relative reduction of at least 10%.
   - A positive simultaneous lower confidence bound on equal-panel mean **absolute** improvement.

   Use 1,000 paired audit replays. For prompt uncertainty, prespecify 500 cluster-bootstrap resamples with 100 paired replays per resample for the primary comparisons. Resample source-prompt/document clusters jointly across systems and shared sources, preserving domain structure; recompute evaluator truth and the leave-one-pair-out λ fits. Use one-sided 98⅓% bootstrap lower bounds for the three comparisons, giving Bonferroni familywise 5% control approximately. Report Monte Carlo uncertainty separately.

   This supports inference about prompt sampling within the evaluated panels, not arbitrary future languages. The 10% threshold is an observed-effect requirement; a lower bound above zero does not prove the true reduction exceeds 10%.

   Finally, **these are already inspected datasets**. Declaring the correction now improves discipline but does not restore untouched confirmation. Describe it as a prespecified corrected reanalysis. New seeds do not constitute independent replication.

4. **Results-to-claims matrix**

   | Corrected outcome | Permissible claim and consequence |
   |---|---|
   | Regret-ranking passes all three comparisons; robust decisions provide meaningful absolute gains | Evidence for deployment-aware allocation on these MT panels. A focused Findings submission becomes plausible; ACL main still needs a stronger distinct insight. |
   | Regret-ranking beats uniform/Neyman but not score-ranking | Adaptive allocation helps here, but the robust allocation contribution is unsupported. This mainly replicates Zouhar’s existing idea. |
   | Only 10–20% results remain positive | Report higher-budget empirical advantages. Do not claim a universal 10% transition or rescue the primary 5% result. |
   | Coverage/tie corrections remove the en-cs anomaly, with little other novelty | A reproducibility diagnosis of this implementation. Insufficient by itself for the proposed top-venue paper. |
   | Effects disappear after equal spending and corrected tuning | Withdraw allocator superiority claims and discontinue the standalone paper. |
   | W changes some choices but improves regret only negligibly | Report decision sensitivity with small measured benefit; remove strong deployment-importance claims. |
   | Proxy-only remains competitive in some settings | Report conditional heterogeneity. No “coin flip,” universal unpredictability, or general recommendation to omit labels. |

5. **Closest prior work and the “already known” objection**

   - **Zouhar et al., *Dynamically Allocating Evaluation Effort for Model Ranking*, EMNLP 2026.** This is the strongest novelty threat: adaptive allocation toward competitive models in human MT evaluation is already its core contribution. Your distinction must be the deployment-mixture objective and its demonstrated consequences. [Paper](https://arxiv.org/abs/2608.03437)

   - **Ao et al., arXiv:2601.21471.** The brief’s title refers to the earlier version; v2 is *Designing Service Systems from Textual Evidence*. It already combines cheap biased proxies, selective human verification, best-arm identification, and prediction-powered confidence sequences. Your Y-only-bound heuristic does not establish a comparison against that full framework. [Version 2](https://arxiv.org/abs/2601.21471v2)

   - **Kossen et al., *Active Testing: Sample-Efficient Model Evaluation*, ICML 2021.** Selective test labeling, acquisition design, and correction for sampling bias are established contributions. A result against this repository’s particular uncertainty heuristic should not become a claim against active testing broadly. [Paper](https://proceedings.mlr.press/v139/kossen21a.html)

   - **Zrnic and Candès, *Active Statistical Inference*, ICML 2024.** Allocating labels according to predictive uncertainty while using model predictions for inference is already developed there. Its objective differs from minimax system selection, which makes explicit objective matching essential. [Paper](https://proceedings.mlr.press/v235/zrnic24a.html)

   - **Garivier, Kaufmann and Koolen, *Maximin Action Identification*, COLT 2016**, and **Chen et al., *Optimal Multi-Objective Best Arm Identification with Fixed Confidence*, AISTATS 2025**. These establish substantial prior art on structured pure exploration. Their objectives are not identical to regret over uncertain deployment weights; that distinction is real, but it needs formal explanation and empirical value—not merely different terminology. [Maximin identification](https://proceedings.mlr.press/v49/garivier16b.html), [multi-objective identification](https://proceedings.mlr.press/v258/chen25b.html)

   My assessment is **DIAGNOSTIC_ONLY**. The original method gate remains **NOT_MET**. The next experiment should test whether deployment-aware selection contributes anything beyond established adaptive ranking; repairing the existing implementation alone would not establish that contribution.