"""PPE correctness Best-of-K to an evaluator-side `Panel` with a system mask (external validation).

Each question was answered by exactly one of the 4 systems, so the panel is not aligned.
The construction is:
  * Items: individual responses, i.e. (question, sample) with 32 samples per question.
  * mask[i, m] is set only for the system that produced response i.
  * Strata: benchmark. Clusters: question id.
  * Gold: binary correctness (`scores`).
  * Proxy: one declared reward model's score_k for that response, as a mid-rank ECDF within
    each benchmark (the declared `ecdf_midrank_per_benchmark`).
The loader reshapes data only. It computes no gold summaries.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from decisioneval.declaration import load_declaration
from decisioneval.replay import Panel
from decisioneval.transforms import ecdf_unit

RAW = Path(__file__).resolve().parents[4] / "data" / "raw" / "ppe"
DIRS = {"mmlu_pro": "PPE-MMLU-Pro-Best-of-K", "math": "PPE-MATH-Best-of-K", "gpqa": "PPE-GPQA-Best-of-K",
        "ifeval": "PPE-IFEval-Best-of-K", "mbpp_plus": "PPE-MBPP-Plus-Best-of-K"}
K_SAMPLES = 32


def load_ppe_panel(*, proxy_role: str = "primary", secondary_index: int = 0, decl: dict | None = None,
                   raw: Path = RAW) -> Panel:
    decl = decl or load_declaration()
    cfg = decl["panels"]["ppe"]
    proxy = cfg["proxies"][proxy_role]
    if isinstance(proxy, list):
        proxy = proxy[secondary_index]
    z = zipfile.ZipFile(raw / "ppe-result-data" / "data.zip")
    benches = cfg["benchmarks"]
    blocks = []
    for g, b in enumerate(benches):
        df = pd.read_parquet(next((raw / DIRS[b] / "data").glob("*.parquet")),
                             columns=["question_id", "model_name", "scores"])
        rm = {(r["question_id"], r["model_name"]): [r[f"score_{k}"] for k in range(1, K_SAMPLES + 1)]
              for r in json.loads(z.read(f"data/{b}_best_of_k/{proxy}.json"))}
        y = np.array(df.scores.tolist(), dtype=float)                     # (questions, 32)
        f = np.array([rm[(q, m)] for q, m in zip(df.question_id, df.model_name)], dtype=float)
        if y.shape != f.shape or not np.isfinite(f).all():
            raise ValueError(f"{b}: proxy {proxy} misaligned or missing")
        blocks.append(pd.DataFrame({
            "stratum": g, "qid": np.repeat(df.question_id.to_numpy(), K_SAMPLES),
            "system": np.repeat(df.model_name.to_numpy(), K_SAMPLES),
            "y": y.ravel(), "f": ecdf_unit(f.ravel()),
        }))
    long = pd.concat(blocks, ignore_index=True)
    systems = sorted(long.system.unique())
    col = np.searchsorted(systems, long.system.to_numpy())
    n, K = len(long), len(systems)
    Y = np.full((n, K), np.nan)
    F = np.full((n, K), np.nan)
    mask = np.zeros((n, K), bool)
    rows = np.arange(n)
    Y[rows, col], F[rows, col], mask[rows, col] = long.y.to_numpy(), long.f.to_numpy(), True
    _, clusters = np.unique(long.qid.to_numpy(), return_inverse=True)
    return Panel(Y=Y, F=F, strata=long.stratum.to_numpy(), systems=systems, clusters=clusters, mask=mask,
                 strata_names=list(benches),
                 meta={"panel": "ppe_correctness", "proxy": proxy, "gold_transform": "binary",
                       "aligned": False, "declaration": decl["_hashes"]})
