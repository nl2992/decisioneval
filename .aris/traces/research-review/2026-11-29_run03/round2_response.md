**The corrected cycle supports discontinuing Paper 7 as a standalone submission.** I found no verified implementation or arithmetic error that reverses the `NOT SUPPORTED` verdict. The main remaining problems concern how strongly the negative result is stated.

1. **Was the cycle run faithfully?**

   Substantially, yes. The evidence supports the following:

   - The development table selects exactly the frozen configurations: regret-ranking uses `first_frac=0.5, rounds=20`; score-ranking uses `0.2, 20`; both Neyman arms use `stage1_frac=0.2, floor_frac=0.25`. These minimize the declared equal-weight development objective.
   - Neyman and W-Neyman have identical development results. Under the declared symmetric W, the domain multiplier is constant, so sharing the selected setting is justified.
   - The corrected allocation code implements coverage, randomized allocation/rank ties, and redistribution of the remaining budget. Uniform allocation spends its remainder.
   - The main artifact has 1,044 rows; all 864 main labelled rows report actual mean spending equal to the allocated budget.
   - The main manifest records a clean run at declaration commit `289eb70`. Commit `93256ae` changes only worker count and cache capacity, leaving the bootstrap method unchanged.
   - The bootstrap artifact contains 18,000 rows, matching 500 draws × 9 pairs × 4 arms. Reaggregating it reproduces the reported lower bounds.

   Restricting the bootstrap to the primary cell follows my proposed design; it is not a substantive deviation.

   **One qualification remains unresolved:** [the bootstrap runner](/C:/Users/nigel/Desktop/ACL-27/decisioneval/scripts/run_cluster_bootstrap.py:30) samples each language pair with a different RNG. It recomputes leave-one-pair-out λ jointly, but it does **not** synchronize resampling of source documents shared across language pairs. If evaluated source documents overlap, this misses that source of dependence. I could not verify overlap because the sandbox denied execution of the read-only Python check. This is therefore an unresolved qualification to the intervals, not a demonstrated error in their numerical values. It cannot rescue the primary claim: the score-ranking comparison already fails both point-estimate requirements.

   I did not independently rerun the 62 tests or the 1,080-array compatibility check.

2. **Does the interpretation hold?**

   The central empirical reading holds. From the [primary artifact](/C:/Users/nigel/Desktop/ACL-27/decisioneval/artifacts/tables/cc-20261129-6c2761ff_primary.csv), for `cc-20261129-6c2761ff`, with bounds from `ccboot-20261129-6c2761ff`:

   | Comparator | Pairs favouring regret-ranking | Mean relative improvement | Mean absolute improvement | Bootstrap lower bound |
   |---|---:|---:|---:|---:|
   | Uniform PPI | 9/9 | 26.22% | .004390 | .002289 |
   | W-Neyman | 9/9 | 23.59% | .003920 | .002129 |
   | Score-ranking | 3/9 | −4.98% | −.000501 | −.001839 |

   The analysis applies the declared rule correctly. The secondary table also supports the narrative: improvements over uniform and Neyman are consistently positive, while regret-ranking versus score-ranking is negative in **17/24 aggregate cells**, ranging from −13.4% to +5.8%.

   I would state the conclusion as:

   > On these MT panels, the corrected rank-based allocation methods improve on uniform and residual-variance allocation. The prespecified, development-tuned regret-ranking method shows no advantage over nominal-score ranking under the declared deployment weight sets.

   Two distinctions matter:

   **This does not establish equivalence or absence of a useful effect.** “Adds nothing measurable” sounds stronger than the test supports. You tested for an advantage and failed to establish one. You did not test an equivalence margin. Also, the two selected methods use different opening fractions, so this compares development-tuned procedures; it does not isolate the causal effect of changing the ranking criterion alone. That is faithful to the design, but limits the interpretation.

   **Robust final selection and regret-aware allocation have different outcomes.** Holding the acquired estimates fixed, the minimax selector lowers average excess regret from .01217 to .01108 for score-ranking and from .01378 to .01158 for regret-ranking in the primary cell. Those are descriptive improvements. Thus “the deployment-aware part adds nothing” is too broad; the unsupported contribution is specifically the tested allocation adaptation. The common final selector correctly prevents selector choice from explaining the primary comparison.

3. **Final recommendation**

   **Discontinue the standalone ACL/Findings submission.** This was the bounded correction cycle I recommended. It produced a clear answer: the added allocation contribution fails its declared comparison against the closest simple alternative, while the surviving positive result largely reproduces the established contender-allocation idea.

   A repository technical report is justified now, after wording corrections. It can document the corrected comparison, the initialization failure, and the limited measured value of robust selection on these panels. I do not see enough distinct evidence for an ACL/Findings negative-results paper.

   If you nevertheless pursue a short research paper, the minimum substantive additions would be a comparison holding opening fraction and rounds fixed, and a prespecified equivalence analysis with defensible cluster uncertainty. These would establish a more precise negative claim, but would not by themselves solve the novelty problem. **Given the budget, I do not recommend that expenditure.**

   A different domain could support a new project if deployment mixtures have a concrete operational justification. Selecting a domain or W because its inspected outcomes make robustness look useful would not provide the missing confirmation. I would treat that as a separate research question, not another rescue cycle for Paper 7.

4. **What should be softened or corrected?**

   In [notes/corrected_cycle.md](/C:/Users/nigel/Desktop/ACL-27/decisioneval/notes/corrected_cycle.md):

   - Replace **“adds nothing measurable”** with **“showed no advantage for the tested, development-tuned regret-ranking procedure.”**
   - Replace **“corrected confirmation of Zouhar”** with **“a corrected reanalysis consistent with Zouhar’s allocation principle.”** The opening paragraph correctly disclaims independent confirmation; the conclusion should use equally careful language.
   - Replace **“random tie-breaking … only spreads the starvation”** with the observed result: randomization reduced en-cs regret from .03960 to .02160, while coverage reduced it to .01267. The saved regret table establishes partial improvement, not the claimed distribution of starvation across replicates.
   - Replace **“these values are no larger than”** with **“these values are of a similar order or smaller.”** The universal statement is literally false for WMT24 en-de: robust value is .01213 and best labelled excess is .01190. More fundamentally, oracle robust value is not an upper bound on the benefit of an allocation rule under uncertain estimates; it provides context, not a proof of limited benefit.

   In [corrected_cycle.yaml](/C:/Users/nigel/Desktop/ACL-27/decisioneval/configs/pilot/corrected_cycle.yaml), remove the unqualified claim that Monte Carlo noise makes the percentile bound **“conservative.”** Extra simulation noise is included, but conservativeness is not guaranteed.

   In [RESEARCH_REVIEW.md](/C:/Users/nigel/Desktop/ACL-27/decisioneval/RESEARCH_REVIEW.md), label “not declared, not run” and the estimated runtime as historical round-one material, and append the completed outcome. Avoid turning “small on this normalized scale” into established practical negligibility without an application-specific threshold.

   **Retain `DIAGNOSTIC_ONLY`, the corrected allocation verdict `NOT SUPPORTED`, and the historical DBAA gate `NOT_MET`. No additional experiment is needed to justify stopping.**