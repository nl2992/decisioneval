# DecisionEval

**Beyond a Single Leaderboard: Decision-Aware LLM Evaluation under Uncertain Deployment Objectives.** Target: ACL 2027 main or Findings.

**Status: Stage 0 scaffold. There are no empirical results yet.**

The question: given K systems, cheap proxy scores, a small budget of verified labels, and a declared set W of plausible weights over task strata, which labels should we buy so that the system we commit to has minimal worst-case regret over W? We want to answer this more efficiently than fixed-objective evaluation or generic robust best-arm identification can.

The proposed method is Decision-Boundary Audit Allocation (DBAA). It spends labels where correcting the judge could change the robust choice.

| doc | contents |
|---|---|
| [docs/spec.md](docs/spec.md) | full build specification (source of truth) |
| [PLAN.md](PLAN.md) | phases, gates and status |
| [AGENTS.md](AGENTS.md) | engineering contract |
| [docs/charter.md](docs/charter.md) | objective and decision regimes |
| [docs/novelty_matrix.md](docs/novelty_matrix.md) | closest papers |
| [docs/protocol.md](docs/protocol.md) | maths, estimators, experiments |
| [docs/data_readiness.md](docs/data_readiness.md) | actual dataset counts (fill before launch) |
| [docs/decision_log.md](docs/decision_log.md) | dated decisions and frozen thresholds |
| [docs/results.md](docs/results.md) | results by run ID |

## Setup

```bash
uv sync
uv run pytest
uv run python -I scripts/fetch_papers.py
```

The `decisioneval` CLI (`fetch`, `validate-panel`, `freeze-split`, `simulate`, `replay`, `certify`, `report`, `reproduce`) is a **planned interface**. It is not implemented yet.
