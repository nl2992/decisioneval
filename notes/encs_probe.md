# Probe: why the rank-focusing comparators failed on ESA en-cs

This is an exploratory, evaluator-side diagnosis of `repl-20261129-64e2f133` (notes/replication.md); it tunes nothing. Scripts: `scripts/diagnostics/probe_round1.py`, `scripts/diagnostics/probe_zouhar.py` (200 replays, own seeds, MetricX proxy, 5% budget).

## Finding: an implementation flaw in our adapted comparators, not a property of rank-focusing

Our Zouhar and Ao-style adaptations (`allocation/baselines.py`) open with a uniform round of `B // rounds` labels, and the flaw has three parts.

1. **Round 1 leaves cells empty.** At 5% with 10 rounds, round 1 has fewer labels than there are (domain, system) cells on 8 of 9 ESA pairs and on all 3 MQM pilot panels. On en-cs it has 42 labels for 60 cells.
2. **The same cells are empty in every replicate.** `_allocate` breaks equal remainders by sort order, so the empty cells are fixed rather than random.
3. **An empty cell is estimated as λ·F̄.** With λ ≈ .22 that is about a fifth of the proxy mean, far below any real utility. A system with an empty cell therefore ranks near the bottom, gets a small 1/rank share, and its empty cells tend to stay empty, again through deterministic rounding.

On en-cs the oracle minimax choice (system 14) is the only winner among the 9 pairs with **two** empty cells after round 1.

| en-cs, Zouhar r10, 5% | as declared | round 1 covers every cell once |
|---|---|---|
| excess regret | .0395 | .0127 |
| oracle choice's mean rank after round 1 (of 15) | 12.7 | 4.3 |
| labels spent on the oracle choice (of 428) | 2 | 77 |
| its cells still empty at the end | 2.0 | 0.0 |

For reference, the run's uniform PPI scores .0214 and Neyman .0237. Covering every cell turns Zouhar's worst pair into a pair where it beats both.

On the other pairs, coverage moves Zouhar's excess regret by −.004 (en-hi) to +.001 (en-zh). Most are within ±.001, so en-cs is the only pair where the flaw is decisive.

DBAA-MR is not affected: its first round is 20% of the budget, which covers every cell. Uniform PPI, Neyman and DBAA-D3 are not affected either.

## What this changes

- **The "en-cs failure mode" in notes/replication.md is withdrawn.** Hard rank-focusing did not fail because one system dominates. Our adaptation starved the winner of labels.
- **The declared H1/H1b verdicts stand as recorded (NOT_SUPPORTED at 5%).** They were run as declared, but with a handicapped comparator. With coverage, en-cs alone would move from −68% to roughly +46% against Neyman, which would likely clear the 10% mean. That counterfactual was found by looking at test outcomes, so it is not a result. It can become one only through a declared corrected rerun.
- **The comparisons with DBAA-MR were biased in MR's favour.** In the pilot (`wmt-pilot-20261129-d50eaaae`), Zouhar and Ao-style also had empty round-1 cells at 5% on all 3 panels, and Zouhar still beat MR. A corrected comparator can only make that NOT_MET more certain. Grids v5 and v6 (K up to 20, G up to 8) are probably affected too.
- **The empty-cell estimate λ·F̄ is a weak default for any arm** that can leave a cell unaudited. Comparators should either guarantee coverage or estimate an empty cell from the proxy mean on the label scale.

## Proposed correction (not yet declared or run)

Amendment 04 would make two changes to the adapted comparators:
- round 1 = max(B // rounds, G·K), so every cell gets a label before any ranking;
- random tie-breaking in `_allocate`, seeded by the policy seed.

After the amendment: rerun the WMT pilot and the replication as new declared runs, reporting the old and new numbers side by side. Synthetic grids v5 and v6 should be rerun as well, because the comparators' dev settings were chosen with the flaw in place.
