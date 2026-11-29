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
- 2026-11-28: **Amendment 02** (`configs/pilot/amendment_02.yaml`, SHA256 `356b906e4bd68de753372738d4b0647c1bc0d7593131ca516bfa793edc941dda`), approved by the user after run `synth-20261128-ecc523b0`. The primary PPI baseline now takes λ from a disjoint development panel (spec §6.1): no pilot, and the whole budget goes to final draws. λ is a single within-cell pooled scalar per panel and proxy, clipped to [0, 1]. Pilot-λ D0 stays as a secondary arm.
  - Dev panels:
    - wmt24 ja-zh MQM, for wmt24 en-de and en-es;
    - wmt23 zh-en MQM, for wmt23 en-de;
    - leave-one-pair-out across the 9 wmt24 ESA pairs.
  - ja-zh and zh-en are now **dev-only and will never be evaluated**. Only λ, the within-cell r and n are reported from them.
  - PPE keeps the pilot λ.
  - No WMT gold had been viewed when this was written.
- 2026-11-28: Synthetic grid v2 declared in `configs/stress/synthetic_grid_v2.yaml` (SHA256 `3e9aef5fefaab5666948ddf70471d261a229d8faeac4324cf53daeaae7602aa1`) before the full run. It is identical to v1 plus the arm `ppi_devlam`, whose λ comes from a fresh draw of the same condition (seed 500000 + condition index). A 20-replicate smoke run on 3 conditions was used only to check the code and was discarded.
- 2026-11-28: Grid v2 ran as `synth-20261128-3e9aef5f` (206 s, clean commit `018d58a`). Dev-λ PPI has MSE ≈ .87× human-only for informative proxies and 1.00× for an uninformative one, with valid coverage. **Dev-λ PPI is now the primary PPI baseline.** The certificate still never fires at ε = .01.
- 2026-11-28: Adopted the workspace writing and figure conventions (`../STYLE.md`): academic-humanizer for prose and figures4papers house style via `figures/figstyle.py`. Added Figure 1 (overview schematic, `figures/fig1_overview.py`) and the grid-v2 MSE figure.
- 2026-11-28: **Amendment 03** (`configs/pilot/amendment_03.yaml`, SHA256 `3a0fdab83c8df1e931c7696c888fb4939b9f8b442e977aebec62706487e5f813`), requested by the user ("Sharpen the bound"). The primary certificate is now `contrast_y`: simultaneous Hoeffding on every pair × W-vertex gap, computed from plain final-draw Y means with range 1, using a union over K(K−1)/2·|V| contrasts. The v1.0 rectangle certificate and a contrast bound on PPI residuals are kept as secondary arms. ε = .01 is unchanged; ε ∈ {.02, .05, .10} is reported as a sensitivity analysis only.
  - Empirical-Bernstein is documented as not adopted: at n ≤ ~100 per cell its variance-UCB penalty exceeds the trivial bound.
  - No WMT gold had been viewed.
- 2026-11-28: Grid v3 declared in `configs/stress/synthetic_grid_v3.yaml` (SHA256 `99b5d9f4999b81314712b9ae4f4e9c0fa4a5e69a0f21529d1164936230ddcffc`) before the full run. It is v2 plus all three certificates, the ε sensitivity values, and 4 dominance-sweep controls (gap ∈ {0.5, 1, 2, 4}). A 20-replicate smoke run on 2 conditions was used only to check the code and was discarded.
- 2026-11-28: Grid v3 ran as `synth-20261128-99b5d9f4` (213 s, clean commit `39457f7`).
  - The contrast certificate is valid: coverage ≥ .993, 0 false certificates at every ε.
  - Its median excess bound is 0.56× the rectangle's.
  - At 20%, clear winners now certify at ε = .01 (.92 at gap 2, 1.00 at gap 4, vs 0 and .03 for rectangles).
  - Near ties stay UNRESOLVED; analytically, that would need ~10⁵ labels per cell.
  - **The certificate will be presented as clear-winner detection.**
- 2026-11-28: **DBAA (D3) built** in `allocation/robust/dbaa.py`: two-stage design, near-active regret-contrast targeting, convex minimax allocation via its dual, and a stage-split valid certificate. D2 is the ablation.
  - Hyperparameters were tuned on development panels only (notes §6) and frozen in `configs/stress/synthetic_grid_v4.yaml` (SHA256 `b8b70f19e2d1fec7686ec6533d815a4d3dd0b4501dea15a5afd717903e4d9a1d`), declared before the full run.
  - Primary synthetic comparison: mean excess regret (primary W) at 5%, D3 vs uniform dev-λ PPI, over the 60 main conditions.
  - The sweep tried 9 settings, so the dev numbers are optimistic. The grid uses unseen seeds.
- 2026-11-28: Grid v4 ran as `synth-20261128-b8b70f19` (1,492 s, clean commit `9bac0e2`).
  - **DBAA-D3 vs uniform dev-λ PPI:** −10.3% excess regret at 5% (paired −.0028 ± .0004) and −26.1% at 20%. It is significantly worse in 0 of 60 conditions per budget.
  - D2 ablation ≈ 0.
  - Costs: higher MSE, and a weaker stage-split certificate.
  - Synthetic only; not a gate result.
- 2026-11-28: Comparators implemented (`allocation/baselines.py`, `docs/comparators.md`): Neyman, ASI/active testing, Zouhar 1/rank, Ao-style LUCB (all adapted), and an oracle-Neyman diagnostic.
  - Each comparator was tuned on the same dev panels as DBAA; notes §8.
  - **Dev warning:** the regret-ranked Zouhar adaptation beats DBAA-D3 on dev.
  - Grid v5 declared in `configs/stress/synthetic_grid_v5.yaml` (SHA256 `4d450db7045884fc576265c97b530dc74a27009bf0b092f7ea33db0f9943b636`) before the run.
- 2026-11-28: Grid v5 ran as `synth-20261128-4d450db7` (1,224 s, clean commit `e889a2c`).
  - **At 5%:** the regret-ranked Zouhar adaptation (−18.5% excess regret vs uniform) beats DBAA-D3 (−10.3%). The difference is +.0022 ± .0005 in Zouhar's favour.
  - **At 20%:** D3 ties with Zouhar and Ao-style.
  - Neyman, ASI and oracle Neyman ≈ uniform.
  - **Status: NOT_MET** for "DBAA beats the strongest comparator" (synthetic). Next direction awaits the user.
