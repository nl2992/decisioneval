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
