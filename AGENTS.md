# AGENTS.md — engineering contract (decisioneval)

The full specification is in [docs/spec.md](docs/spec.md).

## Prohibitions
- **Gold labels only through a paid audit.** Gold lives only in the evaluator (`replay.py`, `data/private_gold/`). A policy sees metadata, proxy scores, the results of audits it has bought, and its own ledger. It never sees unbought Y. `tests/leakage/` enforces this.
- **Pilot labels are charged to the budget.** No method gets free labels. Duplicate draws are charged.
- **Choose W before seeing test outcomes.** Never shape W to favour a method after looking at gold.
- **No fixed-time intervals with adaptive stopping.** Sequential auditing needs IPW with logged, predictable propensities and confidence sequences.
- **`CERTIFIED` only when the excess-regret upper bound is ≤ ε**, using valid simultaneous bounds. Otherwise report `UNRESOLVED`.
- **No new labels purchased and no humans recruited** without separate approval from the user.
- **Respect dataset terms.** For example, PPE is evaluation-only. Record licence, SHA256 and size in `data/manifests/`.
- **Never claim a result without a run ID.** Do not manufacture significance or superiority.

## Engineering rules
- Keep repeated audit seeds on one panel separate from independent datasets. Seeds measure algorithm variability. Population claims need a prompt-cluster bootstrap.
- Every baseline gets the same candidates, W, proxies and budget. Report its native objective and an objective-matched adaptation separately. Label every approximation `adapted`.
- Record the solver (scipy/HiGHS for LPs, plus the CVXPY solver name) and the tolerances used.
- CI runs synthetic and mock tests only, with no network access.
- Every run ends with a final status of `READY`, `DIAGNOSTIC_ONLY`, `NOT_MET` or `BLOCKED`.
- Read third-party data with `python -I`. Never run code from `external/` clones.

## Writing and figures (all ACL-27 papers)
Follow [../STYLE.md](../STYLE.md):
- **Prose:** goes through the academic-humanizer pass (audit, rewrite, change log; numbers, cites and run IDs untouched).
- **Figures:** use the figures4papers house style through the vendored `figures/figstyle.py`. Process and component figures follow its *Miscellaneous* schematics: tinted components, block arrows, dashed side signals, lettered panels.
