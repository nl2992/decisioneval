# Novelty matrix

Fill in each row after reading the paper. Columns: exact setting · estimator · assumptions · objective · proof · datasets · code · reproduction status.

| paper | setting / estimator | objective | code | overlap / disqualifier | reproduced |
|---|---|---|---|---|---|
| Ao et al., Designing Service Systems from Textual Evidence (2601.21471 v2) | Biased LLM proxy, adaptive auditing, IPW residuals, fixed-confidence BAI; **EC.6**: context mixtures, per-context CIs, alternative targets | Fixed scalar objective, plus constraints and quantiles | | **Closest competitor.** Do not claim selective audits, calibrated judges, joint allocation or context weighting as novel. Read EC.6 first. | ⬜ |
| Zouhar et al., Dynamic evaluation effort (EMNLP Findings 2026) | Correlated-arm allocation, inverse-rank | Ranking | github.com/zouharvi/evaluation-bandit | Modern NLP allocation baseline | ⬜ |
| Chen et al., Noisy LLM-as-a-Judge inference (ICML 2026) | Measurement-error estimators vs PPI estimators | Means and win rates | | Correction baseline | ⬜ |
| Xu et al., Judge-Aware Ranking (ICML 2026) | BTL model with judge discrimination | Ranks without gold | | Pairwise track | ⬜ |
| Balkir et al., Confident Rankings with Fewer Items (EMNLP 2026) | Adaptive ranking on continuous scores | Ranking with stopping | | Run if the setting matches | ⬜ |
| Kossen et al., Active Testing (ICML 2021) | Importance-corrected active evaluation | Risk estimate | | Required comparator | ⬜ |
| Zrnic & Candès, Active Statistical Inference (ICML 2024) | Uncertainty-driven labelling | Inference | | Required comparator | ⬜ |
| Angelopoulos et al., PPI (Science 2023) / PPI++ | Residual correction, tuned λ | Means | | Required baseline | ⬜ |
| Chen et al., Optimal Multi-Objective BAI (AISTATS 2025) | Multi-objective BAI | | | Overlap with the W-robust decision boundary? | ⬜ |
| Kone et al., Pareto Set ID (AISTATS 2024; ICML 2025) | Pareto front under a budget and constraints | | | Pareto screening comparator | ⬜ |
| DR Selection of the Best (Management Science 2018.3213) | Ambiguous input distributions | Maximin utility | | Distinguish from minimax regret; use as a comparator | ⬜ |
| Yang et al., FairJudge (ICML 2026) | Learned debiasing | | | Stronger proxy (ablation) | ⬜ |

**Do not claim that the literature lacks this combination** until a systematic forward and backward citation search is complete.
