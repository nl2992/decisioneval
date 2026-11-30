# Results index

Results are indexed by immutable run ID.

| run ID | what | config (SHA256) | commit | write-up |
|---|---|---|---|---|
| `synth-20261128-ecc523b0` | Stage 1 synthetic coverage grid: 64 conditions × 2 budgets × 1,000 replicates; D0 PPI vs human-only vs proxy-only | `configs/stress/synthetic_grid.yaml` (`ecc523b0…`) | `a514858` | [notes/stage1_synthetic.md](../notes/stage1_synthetic.md) |
| `synth-20261128-3e9aef5f` | Stage 1 grid v2: same as above plus the dev-panel-λ PPI arm (amendment 02) | `configs/stress/synthetic_grid_v2.yaml` (`3e9aef5f…`) | `018d58a` | [notes/stage1_synthetic.md §4](../notes/stage1_synthetic.md), `figures/out/fig_synth_mse.pdf` |
| `synth-20261128-99b5d9f4` | Stage 1 grid v3: rectangle vs pair × vertex contrast certificates, ε sensitivity, dominance sweep (amendment 03) | `configs/stress/synthetic_grid_v3.yaml` (`99b5d9f4…`) | `39457f7` | [notes/stage1_synthetic.md §5](../notes/stage1_synthetic.md), `figures/out/fig_certificate.pdf` |
| `synth-20261128-b8b70f19` | Stage 1 grid v4: DBAA-D3 and D2 vs uniform dev-λ PPI and human-only | `configs/stress/synthetic_grid_v4.yaml` (`b8b70f19…`) | `9bac0e2` | [notes/stage1_synthetic.md §6–7](../notes/stage1_synthetic.md), `figures/out/fig_dbaa_results.pdf`, `figures/out/fig2_dbaa.pdf` |
| `synth-20261128-4d450db7` | Stage 1 grid v5: DBAA-D3 vs Neyman, ASI, Zouhar*, Ao-style LUCB*, oracle Neyman | `configs/stress/synthetic_grid_v5.yaml` (`4d450db7…`) | `e889a2c` | [notes/stage1_synthetic.md §8–9](../notes/stage1_synthetic.md), `figures/out/fig_comparators.pdf`, [docs/comparators.md](comparators.md) |
| `synth-20261128-3cc888b3` | Stage 1 grid v6: DBAA-MR (multi-round) vs Zouhar r20*, Ao-style*, two-stage D3, uniform | `configs/stress/synthetic_grid_v6.yaml` (`3cc888b3…`) | `7fa9f04` | [notes/stage1_synthetic.md §10–11](../notes/stage1_synthetic.md), `figures/out/fig_dbaa_mr.pdf` |
| `wmt-pilot-20261129-d50eaaae` | **WMT pilot** (real MQM panels): 3 panels × 2 proxies × 3 budgets, all arms | `configs/pilot/wmt_pilot.yaml` (`d50eaaae…`) | `215453f` | [notes/wmt_pilot.md](../notes/wmt_pilot.md), `figures/out/fig_wmt_pilot.pdf` |
| `repl-20261129-64e2f133` | **Empirical-finding replication**: 9 ESA pairs (hull W) + 3 MQM panels (L1 W) × 2 proxies × 3 budgets | `configs/pilot/replication.yaml` (`64e2f133…`) | `6873711` | [notes/replication.md](../notes/replication.md), `figures/out/fig_replication.pdf` |
| `cc-20261129-6c2761ff` + `ccboot-20261129-6c2761ff` | **Corrected cycle** (amendment 04): 12 panels × 2 proxies × 2 W × 3 budgets × 7 arms, mechanism ablation, document-cluster bootstrap | `configs/pilot/corrected_cycle.yaml` (`6c2761ff…`) | `289eb70` | [notes/corrected_cycle.md](../notes/corrected_cycle.md), `figures/out/fig_corrected_cycle.pdf` |
