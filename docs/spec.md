# Paper 7 — DecisionEval

**Repository setup and research execution specification** | 28 November 2026

Working title: **Beyond a Single Leaderboard: Decision-Aware LLM Evaluation under Uncertain Deployment Objectives**

Target: ACL 2027 main / Findings. Repository: `decisioneval`. Status: proposal, no empirical claims. CPU-first; use cached multi-system human or executable outcomes and cheap proxy judgments. This is a build specification, not implemented code. Treat thresholds as provisional internal gates.

## 1. Research objective and scope

Standard evaluator comparisons emphasize preference accuracy, correlation or identifying the single best system on a fixed mixture. A deployment decision can depend on uncertain future task composition or explicit failure costs. A system that is best under one plausible mixture need not be best under another. How should a limited audit budget be allocated when the decision objective is not fully known at evaluation time?

Primary question: Given K candidate NLP systems, cached inexpensive evaluator scores, group or criterion metadata, a small verified-label budget and a declared set W of plausible utility weights, can we estimate a model recommendation or set of recommendations that minimizes worst-case selection regret over W more efficiently than fixed-objective evaluation and generic robust best-arm methods?

Use two distinct decision regimes; do not conflate them:
- **Commit now (primary):** select one global system before the deployment weight w is known. Oracle is the true minimax-regret system, not necessarily highest average score or highest worst-case utility.
- **Choose later (secondary):** output a policy m(w) mapping a subsequently revealed weight vector to a system. Compare its worst-case regret to the weight-specific oracle. This may be a different paper if expanded; keep as ablation here.

Do not claim to identify real deployment priorities from benchmark metadata. W is either elicited and documented or a declared sensitivity set around observed mixes. No causal or deployment-shift claim beyond mixture changes with invariant within-group distributions. Missing groups, changing conditional outcome distributions and uncertain human judgments are separate stress tests.

## 2. Closest literature and mandatory novelty exclusions

| Paper | Existing method / result | What to reproduce or distinguish |
|---|---|---|
| [Ao et al., Designing Service Systems from Textual Evidence, v2 Nov 5 2026](https://arxiv.org/abs/2601.21471), [v1](https://arxiv.org/abs/2601.21471v1) | Biased LLM proxy, adaptive auditing and IPW residuals; shared labels, post-proxy auditing, delayed feedback and fixed-confidence BAI. The expanded paper's EC.6 also covers fixed context mixtures, context-specific confidence intervals and alternate decision targets including constraints and quantiles. | Closest statistical competitor. Reproduce scalar fixed-objective variant, context-specific intervals and straightforward robust-target extension. Do not claim selective audits, calibrated judges, joint audit allocation or context weighting as novel. Read EC.6 before finalizing theory. |
| [Zouhar et al., Dynamically Allocating Evaluation Effort for Model Ranking, EMNLP Findings 2026](https://aclanthology.org/2026.findings-emnlp.360/), [code](https://github.com/zouharvi/evaluation-bandit) | Correlated-arm allocation, adaptive ranking, efficient focus on top systems. Limitations p. 9 PDF (printed 7541): finite cached pool and possible annotation drift. | Reproduce inverse-rank and released adaptive policies, then run on robust-objective extension with matched labels. |
| [Chen et al., Efficient Inference for Noisy LLM-as-a-Judge Evaluation, ICML 2026](https://proceedings.mlr.press/v306/chen26cq.html) | Semiparametric comparison of measurement-error and prediction-powered estimators for mean scores and win rates. | Efficient correction baseline; calibration must be compared on same audit labels. |
| [Xu et al., Judge-Aware Ranking, ICML 2026](https://proceedings.mlr.press/v306/xu26ay.html) | Judge-specific discrimination parameters in Bradley–Terry–Luce, estimates ranks without gold. | Separate pairwise track; aggregate judge scores with judge reliability when compatible. |
| [Balkir et al., Confident Rankings with Fewer Items, EMNLP 2026](https://aclanthology.org/2026.emnlp-main.2068/) | Adaptive ranking with continuous scores and stopping criteria. | Reproduce if code and score setting match. |
| [Kossen et al., Active Testing, ICML 2021](https://proceedings.mlr.press/v139/kossen21a.html) | Importance-corrected adaptive model evaluation. | Essential active label selection comparator. |
| [Zrnic & Candès, Active Statistical Inference, ICML 2024](https://proceedings.mlr.press/v235/zrnic24a.html) | Adaptive inference using uncertainty-driven labeling. | Essential sampling/propensity comparator. |
| [Angelopoulos et al., Prediction-Powered Inference, Science 2023](https://arxiv.org/abs/2301.09633), [PPI++](https://arxiv.org/abs/2311.01453) | Residual-based bias correction and tuned prediction augmentation. | Mandatory uniform and stratified PPI/PPI++ baselines. |
| [Chen et al., Optimal Multi-Objective Best Arm Identification, AISTATS 2025](https://proceedings.mlr.press/v258/chen25b.html) | Formal multiobjective best-arm identification. | Determine overlap with W-based robust decision boundary; adapt objective/setting fairly. |
| [Kone et al., Bandit Pareto Set Identification, AISTATS 2024](https://proceedings.mlr.press/v238/kone24a.html), [Constrained Pareto Set Identification, ICML 2025](https://proceedings.mlr.press/v267/kone25a.html) | Multiobjective identification with budget and constraints. | Compare Pareto-front screening and uncertainty-aware allocation. |
| [Distributionally Robust Selection of the Best, Management Science](https://doi.org/10.1287/mnsc.2018.3213) | Best alternative under ambiguous input distributions. | Established robust selection; distinguish minimax regret from maximin utility, and use the latter as comparator. |
| [Yang et al., FairJudge, ICML 2026](https://proceedings.mlr.press/v306/yang26n.html) | Learned debiasing and consistent judging across modes. | Stronger proxy ablation; algorithm need not train a new judge. |

**Main novelty risk:** combining PPI and robust selection is not by itself a novel method. The specific contribution to explore is auditing the *uncertain objective-dependent decision boundary* rather than estimating every score precisely or identifying one nominal winner. Need evidence that accounting for judge residuals, competing system gaps, and plausible deployment weights jointly improves finite-budget decision quality. If a direct robust Ao extension or generic robust BAI matches the proposed algorithm, narrow to a reproducible empirical evaluation finding or discontinue. Do not claim the literature lacks this combination until systematic forward/backward citation search is complete. Record each closest paper's exact setting, estimator, assumptions, objective, proof, datasets, code access and reproduction status in `docs/novelty_matrix.md`.

## 3. Repository structure and bootstrap

```text
decisioneval/
  AGENTS.md
  README.md
  pyproject.toml
  uv.lock
  Makefile
  configs/{smoke,pilot,confirm,stress}/
  docs/{charter,novelty_matrix,protocol,decision_log,results}.md
  docs/references.bib
  data/{manifests,raw,processed,private_gold}/
  src/decisioneval/
    schemas.py
    datasets/{wmt,ppe,healthbench,synthetic}/
    proxies/{cached,llm,reward_model}/
    replay.py                  # gold access by paid audit only
    objectives/{weights,utility,regret}/
    estimators/{human,ppi,ppi_plus,ipw,pairwise}/
    allocation/{uniform,neyman,active,bandits,robust}/
    certification.py
    simulation.py
    runner.py
    statistics.py
    cli.py
  scripts/{fetch_data,validate_panel,freeze_split,run_pilot,run_confirm,report}.py
  tests/{unit,property,integration,leakage}/
  artifacts/{runs,tables,figures}/
  paper/{main.tex,references.bib,sections,figures}/
```

```bash
mkdir decisioneval && cd decisioneval
git init
uv init --package --python 3.11
uv add numpy scipy pandas pyarrow pydantic pyyaml typer scikit-learn statsmodels cvxpy matplotlib
uv add --dev pytest hypothesis ruff
uv sync
```

Solver choices must be recorded; use scipy/HiGHS for LP, a compatible CVXPY solver for convex allocation, and test numerical tolerances. Optional GPU judge inference is a separate environment. No new training initially. Commands later are planned interfaces, not currently working code. No repo was created remotely.

## 4. Data inventory, acquisition, and readiness checks

| Source | Proposed role | Important restrictions / readiness |
|---|---|---|
| [WMT metrics data & toolkit](https://github.com/google-research/mt-metrics-eval), [WMT24 task](https://www2.statmt.org/wmt24/metrics-task.html) | Primary CPU-first aligned panel of system outputs, human MQM/DA scores, automatic metrics; languages/domains as strata. | Inspect actual available segment scores and missingness by system/group. Metric proxies are not necessarily LLM judges; report separately and obtain LLM judgments on a targeted subset. |
| [PPE human preference](https://huggingface.co/datasets/lmarena-ai/PPE-Human-Preference-V1), [PPE repo](https://github.com/lmarena/PPE) | 16,038 preference pairs across 20 models; multilingual and task-category metadata. PPE also describes 81,760 correctness-labeled responses on 2,555 prompts from four models. | Evaluation-only terms; use sparse pairwise track for preference data, not a complete score panel. Correctness split is preferred for common-item system comparison; confirm released artifact fields and model identities. |
| [HealthBench](https://openai.com/index/healthbench/) | Physician-written rubrics and physician meta-evaluation labels; naturally heterogeneous criteria. | Use only actual physician-evaluated outcomes as gold; original rubric-based model grades are proxies, not human labels. Check overlap across systems/criteria and access terms. Not clinical validation. |
| [JudgeBench](https://arxiv.org/abs/2410.12784), [code](https://github.com/ScalerLab/JudgeBench) | Objective correctness preference-pair diagnostics. | Judge accuracy benchmark, not automatically a multi-system model selection panel. Use supplementary diagnostics unless valid system identity and comparisons exist. |
| [RankJudge](https://huggingface.co/datasets/Layer6/RankJudge) | 652 paired conversations and cached 21-judge verdicts. | Useful proxy reliability stress tests; injected weaknesses and judge identities do not constitute end-system selection. |
| [IBM 900K judgments repository](https://github.com/IBM/Anchor-Selection) | Cached pairwise judgments and anchor sensitivity. | Confirm human/gold overlap before using; cannot treat judge consensus as gold. |
| Synthetic panel | Controlled truth, known group/arm bias, correlated outputs, cost heterogeneity. | Essential estimator and coverage validation, never the sole NLP evidence. |

Prioritize WMT + PPE correctness for feasibility. Verify license, download, SHA256, size, model IDs, number of fully aligned items, group counts, missingness, available human/verifiable labels, score scaling and audit cost semantics. `docs/data_readiness.md` must contain actual counts before launching. Require ≥5 systems for at least one main panel and ≥4 disjoint meaningful strata with reasonable coverage (or explain deviations); if only four PPE systems are available, use as external validation. Aim for ≥3 independent evaluation settings across two NLP task families, not 3 splits of the same data. No intersection-only extrapolation: target the common eligible panel, report exclusions. Avoid arbitrary thresholding continuous human scores; use a predeclared bounded transformation and sensitivity checks. For pairwise preferences preserve ties and use a common opponent/reference distribution, never raw win rates over different opponents. Separate from primary cardinal-score method.

## 5. Mathematical setup

Let g=1,...,G denote disjoint task strata and m=1,...,K candidate systems. On each eligible group-item i, verified utility Y_igm and cheap proxy F_igm lie in [0,1] after declared scaling. Let mu_gm be the finite-panel mean of Y_igm. Define U_m(w)=sum_g w_g mu_gm − c_m, with w in a declared simplex polytope W and optional known normalized cost c_m. Use cost only if independently measured or a documented scenario. Primary W: convex hull of nominal mix and a small set of plausible domain-emphasis mixes, predeclared without viewing test outcomes. Secondary W: L1 ball around nominal weights intersected with simplex and group floors. Never create W to favor the proposed method after inspecting gold.

Regret of committing to m:

```
R(m;mu,W) = max_{w in W} [max_j U_j(w) − U_m(w)]
m* = argmin_m R(m;mu,W)
Excess robust regret = R(m_hat) − R(m*) >= 0
```

For polytope vertices V, R(m)=max_{v in V,j} [sum_g v_g(mu_gj−mu_gm)−(c_j−c_m)]. This is exact because each pairwise gap is linear and a maximum over a compact polytope occurs at an extreme point. LP per pair if enumerating vertices is expensive. This is a useful elementary lemma, not a novelty claim. Report actual robust regret, excess regret (avoidable selection loss) and irreducible oracle regret separately. For singleton W, reduces to fixed-objective BAI. For one system regret is zero. Distinguish maximin utility and minimax regret.

## 6. Estimation and finite-sample validity

### 6.1 Start with a fixed-budget, two-stage design

For each cell (g,m), proxy means are fully observed on the finite target panel. Audit uniformly with replacement within each cell in the final stage. Use disjoint discovery/development panels to choose method hyperparameters; a small randomly selected pilot on the target panel may determine allocation and residual coefficient lambda, but final samples must be independently drawn from the full target panel, conditional on pilot (duplicates counted as draws and charged conservatively, or implement a separate without-replacement estimator). Pilot costs counted. No outcome leakage via convenience indexing. The evaluator may see complete F and metadata, never unbought Y.

For fixed pilot-estimated lambda_gm in [0,1]:

```
mu_hat_gm = lambda_gm * mean_pool(F_gm)
          + (1/n_gm) * sum_audits (Y_igm − lambda_gm F_igm)
```

Unbiased for finite target mean conditional on pilot, even when the proxy is biased. lambda=0 gives human-only and lambda=1 gives basic residual correction. Tune lambda on pilot only; clip estimates for decision if desired, but keep raw estimates for coverage analysis. For paired/shared-reference label track estimate gaps directly with correct unit/cost; do not give one method free labels. Paired gap residual range can be [-2,2], compared to individual residual [-lambda,1].

A simple valid simultaneous bound for fixed n_gm>0, based on Hoeffding and a union bound over KG cells, is

```
b_gm = (1 + lambda_gm) * sqrt(log(2*K*G/delta)/(2*n_gm))
[L_gm,U_gm] = [mu_hat_gm − b_gm, mu_hat_gm + b_gm] intersect [0,1]
```

Because conditional final draws are uniform and independent, this holds conditional on the pilot. If zero samples, use [0,1]. If intervals are intersected and empty due to out-of-range estimates, flag noncoverage rather than silently fixing it. The bounds may be conservative: also evaluate an appropriate empirical-Bernstein method with verified conditions. No adaptive stopping using ordinary fixed-time intervals. For fully sequential auditing, implement IPW with logged predictable probabilities and positive support and use confidence sequences as in Ao et al.; keep this as an extension only after fixed-budget validity works.

### 6.2 Regret certification

On simultaneous coverage, for each m and j≠m bound pairwise differences with L/U, and define R_lower(m) and R_upper(m) by maximizing respectively lower/upper pair-gap bounds over W and j, including j=m as exact zero. Then

```
excess_regret(m_hat) <= R_upper(m_hat) − min_j R_lower(j)
```

This holds even for data-dependent selection on the same simultaneous event. Return `CERTIFIED` only when this upper bound ≤ epsilon; otherwise `UNRESOLVED` plus estimate and interval. With loose bounds do not claim certification. Unit-test exact LP and brute-force vertices, sign, ties, singleton W, no audit, and oracle ordering. This simple rectangle argument is a validity reference, not a new theorem.

## 7. Proposed methods: Decision-Boundary Audit Allocation (DBAA)

The key idea is to buy verified labels where correcting the judge can change an important model choice over the objective set. Estimation of means alone is not the endpoint.

D0: uniformly audit each group/system, PPI correction.
D1: stratified Neyman allocation using pilot residual standard deviations, with positive per-cell floors.
D2: optimize worst plausible weighted pair-gap variance. With independent cell sampling, pair gap variance at vertex v is sum_g v_g^2 (sigma_gj^2/n_gj + sigma_gm^2/n_gm). With shared paired labels use empirical paired residual variance and the corresponding cost. Solve convex epigraph over n≥floor and total cost ≤B, then integer-round preserving budget. Estimate sigma on pilot only with shrinkage/floor; compare all-pairs vs plausible competitors. Worst-gap variance is a surrogate, not regret itself.
D3: decision-boundary-aware allocation: identify active/near-active robust regret constraints using pilot estimates or confidence bounds; weight pair/vertex gaps by estimated decision relevance and margin, with all-cell exploration floors. Allocate labels to minimize a weighted maximum uncertainty or expected change in robust recommendation. Declare exact surrogate, prove convexity if claimed, compare direct robust Ao-style interval allocation and D2. Never permanently eliminate a candidate solely from noisy pilot point estimates.
D4: adaptive one-step value of audit via posterior or bootstrap scenarios; compute expected reduction in robust regret or certificate width, compare computational overhead. Heuristic posterior must not be sold as frequentist guarantee. If sequential, use valid propensity correction and stopping rules.

Potential mathematical contribution: derive decision-specific optimal continuous allocation under a defined local active-constraint regime (KKT/dual form), characterize when equal or global Neyman allocation wastes labels, or provide a finite-budget excess-regret bound sharper than simultaneous per-cell rectangles by exploiting gap/vertex structure. Prove only if genuinely new after checking multiobjective BAI and Ao EC.6; elementary PPI and minimax lemmas alone are insufficient. Start with transparent D2/D3, not a complicated solver that hides weak signal.

## 8. Required competing methods

| Comparator | Purpose |
|---|---|
| Full gold oracle | Evaluation ceiling, never deployable |
| Proxy-only mean/robust choice | Bias baseline |
| Random / uniform audit + human mean | Baseline with no proxy |
| Uniform PPI/PPI++ | Strong bias-corrected baseline |
| Stratified Neyman PPI | Strong variance allocation baseline |
| Active Testing / Active Statistical Inference | Adaptive label allocation |
| Zouhar et al. inverse-rank and dynamic ranking | Modern NLP allocation |
| Balkir et al. continuous-score adaptive ranker | Modern ranker where compatible |
| Ao et al. v2 fixed-objective/context-specific method and robust extension | Mandatory closest method |
| Chen et al. efficient calibration | Strong proxy correction |
| Generic robust selection / Pareto or multiobjective BAI | Tests whether proposed objective-specific rule adds anything |
| Oracle residual variance allocation | Diagnostic only, must not be treated as deployable |

For each baseline report native objective and objective-matched adaptation separately. All receive same candidates, W, cheap scores, evidence and annotation budget; include pilot labels, proxy costs, shared-reference vs output-specific audit units. No penalizing a method for solving a different question without giving it a fair adaptation. Use released code when available, record commit and reproduction tests; label approximations explicitly. Do not assert beat SOTA based on a weak adapted baseline. If methods need pairwise comparisons or different cost protocols, run separate experiments with common units.

## 9. Experiment matrix and failure atlas

Synthetic: K in {5,10,20}; G in {4,8}; sample size 200–1000/group; biased and unbiased F; arm-dependent, group-dependent and correlated judge errors; near-tied systems; rare strata; correlated paired system outcomes; varying W radius, proxy quality and audit costs. Design negative controls: one uniformly dominant model, singleton W, perfect proxy, uninformative proxy. Generate bounded scores (Bernoulli or beta); shared item difficulty; ensure realized finite oracle computed by evaluator. For simulation coverage, sample ≥1,000 independent replay replicates per core condition; MC SE for 95% coverage ~0.0069 (sqrt(.95*.05/1000)). No gold used in allocation.

Real panels: frozen prompt/document-level discovery/dev/test splits; no paraphrase/translation duplicates across splits. Use retrospective label replay with known gold hidden from policy. Multiple randomized audit seeds on same test panel estimate conditional algorithm variability, not independent datasets. For inferential generalization to prompt populations, separate prompt-cluster bootstrap or independently sampled held-out panels. Use only complete eligible cells or explicit missing-data protocol. Do not equate cached human preference with objective correctness.

| ID | Question | Required analysis |
|---|---|---|
| E1 | How often does the nominal best model change with w? | True decision regions, robust vs nominal regret, group mix sensitivity |
| E2 | Do judge errors concentrate near important decision boundaries? | Paired proxy/gold group gaps, judge rank accuracy vs selection regret |
| E3 | Can bias correction improve robust decisions? | Uniform human vs PPI/PPI++, judge-aware correction |
| E4 | Does objective-specific allocation help? | D2/D3 vs uniform, Neyman, Ao robust adaptation, generic robust BAI |
| E5 | Does it help at different budgets? | Budget fractions 1%, 2%, 5%, 10%, 20% where floors feasible; report AUC over common budget range |
| E6 | Is certification valid? | Coverage, false certification probability, inconclusive rate; synthetic exact oracle |
| E7 | Are gains stable across objectives? | Predeclared W widths, singleton, separate held-out objectives |
| E8 | Robustness to worse judges and rare groups? | Bias injection only as stress test; real proxy comparisons |
| E9 | Do shared labels change allocation? | Matched-cost paired reference experiment if available |
| E10 | Does the method generalize? | Held-out benchmark families, distinct evaluator proxies and model families |

Primary metric: mean excess robust regret at a **predeclared** common audit budget (e.g. 5%, or smallest budget feasible for all methods). Secondary: worst-case regret, probability of epsilon-optimal selection, cost to certificate, empirical coverage, false certificate rate, AUC of regret-budget curve, audit distribution, proxy cost, runtime. Report absolute and relative improvements; when comparator regret near zero, relative reduction is unstable and report absolute only. Baseline success may mean several equivalent models; tie tolerance declared. Paired seeds/common random numbers; confidence intervals on paired replicate differences for conditional replay, and prompt-cluster bootstrap for population claims where feasible. Macro-average by benchmark, show individual results and multiplicity adjustment for secondary tests. Do not pool replicate seeds as independent real-world datasets.

## 10. Pilot, completion goals and gates

| Stage | Deliverables |
|---|---|
| 0 (days 1–2) | Read close papers including Ao EC.6; validate WMT/PPE data manifests; implement finite-panel replay and exact regret oracle; verify no label leakage. |
| 1 (days 3–4) | CPU synthetic coverage checks; first real panel; measure actual winner reversals under prespecified W and gap between proxy and gold. |
| 2 (days 5–9) | Uniform, PPI++, Neyman, adaptive NLP/BAI baselines; implement robust Ao comparator; fix budget/cost contract. |
| 3 (days 10–16) | D2 and D3; optimize using dev only; theoretical note with assumptions, proofs or counterexamples; compare all-pair and active-gap ablations. |
| 4 (days 17–24) | Frozen confirmatory runs across ≥3 settings / ≥2 NLP task families, robust and nominal objectives, multiple judges, cost frontiers, coverage and negative controls. |
| 5 (days 25–32) | Final manuscript and reproducibility release; independent review; honest missingness and limitations. |

Go/no-go pilot: require meaningful rank/decision reversals under independently declared, plausible mixture uncertainty, plus nonzero avoidable regret at finite audit budgets. If all candidate rankings are invariant or proxy perfectly predicts decisions, pivot to a dataset where the deployment ambiguity is real, documented before confirmatory evaluation. Main gate: at a fixed primary budget, aim for ≥15% relative reduction in excess robust regret against strongest objective-matched comparator, paired CI excludes zero on preregistered aggregate; no systematic material degradation on singleton W; replicate direction on ≥2 independent settings. Report absolute differences; specify tolerance during pilot and freeze. Target calibrated false-certification probability ≤delta=.05 under stated assumptions, evaluate with binomial CI (no claim guaranteed from empirical estimate alone). If robustness gain arises only by making W extreme, only against uniform baseline or only in synthetic experiments, NOT_MET. If method loses to straightforward PPI or robust Ao, publish a diagnostic only if scientifically distinct and replicated.

Compute: stage 1 almost entirely CPU. Cache proxies. Initial real sample: 5 systems × 500 aligned items × 2 judges = 5,000 proxy calls if no cached values; do not begin expensive fresh judgments until panel signal exists. Measure tokens and cost first; cap by config. No labels purchased or human recruited without separate approval. CPU replay can scale via arrays and vectorized group means; use deterministic parallel seeds and avoid repeated LP for vertices already computed.

## 11. Command contract, tests and final deliverables

Implement `uv run decisioneval fetch --dataset wmt`, `validate-panel`, `freeze-split`, `simulate --config configs/smoke.yaml`, `replay --config configs/pilot.yaml --max-audits ...`, `certify --run-id ...`, `report --run-id ...`, `reproduce --run-id ...`. Dry-run shows costs, labels, eligible groups, solver, seeds and planned output. CI mock/synthetic only; no network. Gold stored in evaluator module; policy interface receives metadata/proxies, requested audit results and ledger only. Tests: finite-pool unbiasedness, randomized allocation conditional on pilot, Hoeffding assumptions, propensity positivity/logging if adaptive, budget rounding, duplicate charges, ties, same-prompt correlations, LP/vertex agreement, no-audit bounds, invariance to model reordering, hidden gold, hash checks, and output schema. Maintain immutable run manifests, exact model and dataset versions, configs, method/baseline status and all unsuccessful runs. Report table with source availability, panel statistics, proxy bias, rank reversal, regret vs cost, comparison, coverage, ablations, solver time. Final status `READY`, `DIAGNOSTIC_ONLY`, `NOT_MET`, or `BLOCKED` with exact evidence and commands. Do not manufacture significance, superiority or acceptance odds.
