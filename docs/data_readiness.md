# Data readiness

Requirements: at least 5 systems on one main panel, at least 4 disjoint strata, and at least 3 independent settings across at least 2 NLP task families.

The counts below were computed by `scripts/validate_panel.py` on 2026-11-28. Raw output is in `artifacts/tables/data_readiness.json`. SHA256 and byte sizes are in `data/manifests/sources.json`.

## Summary

| source | terms | systems | items | strata | gold | cached proxies | aligned across systems? | status |
|---|---|---|---|---|---|---|---|---|
| PPE correctness (5 Best-of-K sets) | evaluation use (PPE); check per source benchmark | **4** | 2,555 questions × 32 samples = 81,760 responses | 5 benchmarks; inside them MMLU-Pro 14 categories, MATH 7 types, GPQA 3 domains | verifiable correctness, no missing values | 14 reward models (score_1..32, full coverage) + 6 pairwise LLM judges | **No.** Each question was answered by exactly one system. | external validation only (K = 4 < 5) |
| PPE human preference V1 | evaluation use | 20 | 16,038 pairs | language, code/hard/math/IF flags | pairwise human preference (5,822 ties, of which 3,041 both-bad) | 14 RMs + 15 LLM judges | sparse pairwise, 1,241–1,817 pairs per system, one pair per prompt | separate pairwise track |
| WMT mt-metrics-eval v2 (wmt23 + wmt24 extracted) | toolkit Apache-2.0; data per WMT terms (to confirm per test set) | 11–17 MT systems per language pair | 460–1,955 common segments | 3–5 domains | MQM (≤0, penalties) or ESA (0–100) | 31–68 segment-level metrics per pair, incl. QE metrics and `gemba_esa-src` (an LLM judge) | **Yes.** All human-scored systems share the same segment subset. | **primary panel candidate** |
| HealthBench, JudgeBench, RankJudge, IBM Anchor-Selection | | | | | | | | not fetched (diagnostics only) |
| Synthetic | n/a | any | any | any | exact | simulated | yes | to build |

## PPE correctness: detail

Mean gold accuracy over 128 questions per system (MBPP-Plus is unbalanced):

| system | MMLU-Pro | MATH | GPQA | IFEval | MBPP-Plus (n) |
|---|---|---|---|---|---|
| Llama-3-8B-Instruct | .459 | .209 | .360 | .525 | .594 (158) |
| claude-3-haiku | .480 | .328 | .417 | .472 | .525 (248) |
| gemma-2-9b-it | .465 | .362 | .387 | .539 | .575 (38) |
| gpt-4o-mini | .498 | .475 | .461 | .555 | .614 (63) |

What this means for the design:
- **There is no common-item panel.** Every system is scored on its own 128 questions. The spec's finite-panel target mu_gm ("common eligible panel") therefore holds only per system's own pool. Paired same-item gap estimators (spec E9) are impossible here. Gaps between systems also carry question-sampling noise, which audits cannot remove.
- **The ranking below first place changes by stratum, but the winner does not.** IFEval ranks claude-3-haiku last, while Llama-3-8B is last on MATH. gpt-4o-mini leads in every benchmark, though, which makes it a dominant system, close to a negative control. The pilot gate (meaningful decision reversals under W) is therefore unlikely to be met on PPE alone.
- **Proxy scaling must be declared.** Reward-model scores are unbounded logits. A bounded transform needs to be fixed before use, e.g. a within-question rank or a sigmoid with a temperature set on the pilot.

## WMT: detail

Source: `https://data.statmt.org/wmt26/mt-metrics-eval-v2.tgz`, 911,710,790 bytes, SHA256 `6708eec9…7e10` (full hash in the manifest). The old GCS URL in the spec's toolkit README now returns 403. The toolkit moved the data to statmt.org in April 2026. Only wmt23 and wmt24 were extracted, with tar path filtering on.

Common-item panels. A panel here is the set of segments scored for **every** system that has any human score. Human references (refA/refB) appear in the score files and are excluded from the system counts below:

| panel | MT systems | common segments | domains on panel (segments) | seg-level metrics | ≥5 sys / ≥4 strata |
|---|---|---|---|---|---|
| wmt24 en-de MQM | 17 | 486 (+1 canary) | social 258, speech 111, news 90, literary 27 | 57 | yes (literary thin) |
| wmt24 en-es MQM | 14 | 622 (+1) | social 281, news 124, literary 110, speech 107 | 35 | yes |
| wmt24 ja-zh MQM | 14 | 559 (+1) | news 255, literary 168, speech 136 | 35 | 3 strata only |
| wmt23 en-de MQM | 12 | 460 | social 206, news 104, user_review 92, speech 58 | 68 | yes |
| wmt23 zh-en MQM | 15 | 1,177 | user_review 677, news 377, manuals 123 | 68 | 3 strata only |
| wmt23 he-en MQM | 12 | 820 | news 619, user_review 201 | 68 | no |
| wmt24 cs-uk ESA | ≤11 | 1,955 | education 1,026, voice 360, personal 233, official 175, news 160 | 31 | yes |
| wmt24 en-{cs,es,hi,is,ja,ru,uk,zh} ESA | 10–15 (scored incl. refs: 11–16) | 572–635 | social / news / speech / literary | 31–35 | yes |
| wmt23 DA+SQM pairs (6) | 13–18 (incl. refs) | 509–1,120 | 4–5 domains | 34–68 | yes |

What this means for the design:
- **WMT meets the spec's main-panel requirement** (≥5 systems, ≥4 strata, fully aligned). It also provides several independent settings across language pairs and years. MQM and ESA count as two annotation protocols, but both belong to one NLP task family (MT). A second family still has to come from somewhere else; PPE correctness is the candidate.
- **Proxies are cached.** QE metrics (CometKiwi, MetricX-QE, XCOMET-QE) play the role of reference-free cheap judges. `gemba_esa-src` is a cached LLM-judge proxy, so the "metric ≠ LLM judge" distinction can be reported without new calls. Reference-based metrics count as proxies only if the reference is treated as free.
- **Gold needs a declared bounded transform.** MQM ranges over [−150, 0] with a long tail; ESA is 0–100. Candidates: clip MQM at −25 and rescale to [0,1], or use a threshold on errors. Freeze the choice before use and run sensitivity checks.
- **Segment-level dependence.** Segments in WMT24 are paragraph-level, and several come from one document. A prompt-cluster bootstrap should resample documents.
