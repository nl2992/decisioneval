# Decision log

Each entry is dated. Record a threshold **before** the run it governs.

- 2026-11-28: Repo scaffolded from docs/spec.md. Nothing is frozen yet. The primary budget, ε, the W definitions and the 15% gate are provisional.
- 2026-11-28: Data readiness run (`scripts/validate_panel.py`).
  - **Gold already viewed:** per-system gold means were computed for PPE correctness during the readiness check (see data_readiness.md). PPE is therefore unsuitable as a blind test panel for choosing W. Any W used on PPE must be declared from benchmark metadata only, and this viewing must be disclosed.
  - **WMT gold not viewed:** for WMT, only coverage, domain counts and the overall score range were computed. No per-system or per-domain human means were looked at. W for WMT must be declared before computing any.
  - **Primary-panel choice:** WMT (wmt24 en-de / en-es MQM, wmt23 en-de MQM, plus ESA pairs). PPE correctness becomes external validation, for two reasons: K = 4 < 5, and each system answered a disjoint set of questions, so no common-item panel exists.
- 2026-11-28: **DRAFT** pre-declaration of W, gold transforms and proxies (`docs/declarations.md`, `configs/pilot/declarations.yaml`). Built from metadata only. Not frozen; awaiting review. One open feasibility issue: at the 5% primary budget, the pilot uses 340 of the 413 labels on wmt24 en-de.
- 2026-11-28: **FROZEN** declaration v1.0: `configs/pilot/declarations.yaml` SHA256 `606d3ccdcf6c872234fdb4073f33cf7b975979dce22e6efde4704045aaca3fc4`. The pilot was cut to 2 per cell (user choice) and the common budget range is 5–20%. No WMT per-system or per-domain human means had been computed at freeze time.
  - Verify with: `git show HEAD:configs/pilot/declarations.yaml | sha256sum`. `.gitattributes` pins LF line endings for `configs/` so the working-copy hash matches too.
- 2026-11-28: **Amendment 01** (`configs/pilot/amendment_01.yaml`, SHA256 `61ef63833ad170ab7d7121c7e6b9e211816831aa0da9bd661170acdee47aed21`). wmt23 en-de has none of three declared proxies: `gemba_esa-src`, `MetricX-24-Hybrid-QE-src` and `XCOMET-QE-src`. Each role was filled by its WMT23 counterpart, picked by file name and role alone, with no gold viewed:
  - LLM judge: `GEMBA-MQM-src`
  - metric: `MetricX-23-QE-src`
  - secondary: `CometKiwi-XXL-src` and `XCOMET-QE-Ensemble-src`

  wmt24 panels are unchanged. `decisioneval.declaration.load_declaration()` checks both hashes and raises on mismatch.
- 2026-11-28: Synthetic coverage grid declared in `configs/stress/synthetic_grid.yaml` (SHA256 `ecc523b033d61f531a1d0372c65371281d763eaf0d7633432badb2dd5dbede85`) before the full run. Design: 60 main conditions + 4 controls (corrected from "120"; see notes/stage1_synthetic.md), each at 2 budgets, 1,000 replicates, one fixed panel per condition. It uses the declared pilot of 2 per cell, δ = .05 and ε = .01.
