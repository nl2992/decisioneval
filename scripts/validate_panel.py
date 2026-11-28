"""Compute data-readiness counts for each candidate panel and write them to artifacts/tables/data_readiness.json.

Usage: uv run python -I scripts/validate_panel.py [ppe|wmt|all]

This reads data only; it executes nothing from the downloads. The counts feed docs/data_readiness.md.
"""
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "artifacts" / "tables" / "data_readiness.json"
BOK = {"mmlu_pro": ("PPE-MMLU-Pro-Best-of-K", "category"), "math": ("PPE-MATH-Best-of-K", "type"),
       "gpqa": ("PPE-GPQA-Best-of-K", "High-level domain"), "ifeval": ("PPE-IFEval-Best-of-K", None),
       "mbpp_plus": ("PPE-MBPP-Plus-Best-of-K", None)}


def ppe():
    res = {}
    z = zipfile.ZipFile(RAW / "ppe" / "ppe-result-data" / "data.zip")
    files = defaultdict(list)
    for n in z.namelist():
        p = n.split("/")
        if len(p) == 3 and p[2] and not p[2].startswith("."):
            files[p[1]].append(p[2])
    for key, (name, strat) in BOK.items():
        df = pd.read_parquet(next((RAW / "ppe" / name / "data").glob("*.parquet")))
        S = np.array(df.scores.tolist(), dtype=float)          # (questions, 32) gold correctness
        per_model = df.groupby("model_name").agg(n_q=("question_id", "nunique"), acc=("mean_score", "mean"))
        qm = df.groupby("question_id").model_name.nunique()
        # Proxy coverage: which reward-model files hold score_1..32 for every question.
        rm = [f for f in files[f"{key}_best_of_k"] if f.endswith(".json")]
        judges = [f for f in files[f"{key}_best_of_k"] if f.endswith(".jsonl")]
        full = []
        for f in rm:
            d = json.loads(z.read(f"data/{key}_best_of_k/{f}"))
            ok = len(d) == len(df) and all(all(f"score_{k}" in r for k in range(1, 33)) for r in d)
            full.append((f[:-5], ok))
        res[f"ppe_{key}"] = {
            "rows": len(df), "questions": int(df.question_id.nunique()), "systems": int(df.model_name.nunique()),
            "questions_answered_by_all_systems": int((qm == df.model_name.nunique()).sum()),
            "max_systems_per_question": int(qm.max()),
            "per_system": {m: {"questions": int(r.n_q), "gold_acc": round(float(r.acc), 3)}
                           for m, r in per_model.iterrows()},
            "samples_per_question": int(S.shape[1]), "gold_items": int(S.size), "gold_missing": int(np.isnan(S).sum()),
            "strata_field": strat,
            "strata": (df[strat].value_counts().to_dict() if strat else None),
            "rm_proxies_full_coverage": [n for n, ok in full if ok],
            "rm_proxies_partial": [n for n, ok in full if not ok],
            "pairwise_judges": [j[:-6] for j in judges],
        }
    hp = pd.read_parquet(next((RAW / "ppe" / "PPE-Human-Preference-V1" / "data").glob("*.parquet")))
    models = pd.concat([hp.model_a, hp.model_b])
    res["ppe_human_preference"] = {
        "pairs": len(hp), "systems": int(models.nunique()), "prompts": int(hp.question_id.nunique()),
        "winner": hp.winner.value_counts().to_dict(),
        "pairs_per_system_min_max": [int(models.value_counts().min()), int(models.value_counts().max())],
        "languages_top": hp.language.value_counts().head(6).to_dict(),
        "flags": {c: int(hp[c].sum()) for c in ["is_code", "hard_prompt", "math_prompt", "if_prompt"]},
        "rm_proxies": len([f for f in files["human_preference_v1"] if f.endswith(".json")]),
        "judges": len([f for f in files["human_preference_v1"] if f.endswith(".jsonl")]),
    }
    return res


def _read_scores(path: Path):
    """Read an mt-metrics-eval score file, one '<system>\\t<score>' line per segment (None marks missing)."""
    rows = [ln.rstrip("\n").split("\t") for ln in path.open(encoding="utf-8")]
    return pd.DataFrame(rows, columns=["system", "score"]).assign(
        score=lambda d: pd.to_numeric(d.score.replace("None", np.nan), errors="coerce"))


def wmt():
    res = {}
    base = RAW / "wmt" / "mt-metrics-eval-v2"
    for year in ("wmt23", "wmt24"):
        hs_dir = base / year / "human-scores"
        if not hs_dir.exists():
            continue
        for f in sorted(hs_dir.glob("*.seg.score")):
            lp, kind = f.name.split(".")[0], f.name.split(".")[1]
            df = _read_scores(f)
            n_sys = df.system.nunique()
            seg = df.groupby("system").cumcount()
            wide = df.assign(seg=seg).pivot(index="seg", columns="system", values="score")
            cov = wide.notna().mean().sort_values(ascending=False)
            # Common-item panel: segments scored for every one of the k best-covered systems.
            panel = {}
            for k in (5, 8, 10, 15, n_sys):
                if k <= n_sys:
                    panel[k] = int(wide[cov.index[:k]].notna().all(axis=1).sum())
            scored = cov.index[cov > 0]                       # drop systems with no human scores at all
            panel["all_scored"] = int(wide[scored].notna().all(axis=1).sum())
            all_rows = wide[scored].notna().all(axis=1)
            doc_file = base / year / "documents" / f"{lp}.docs"
            domains = (pd.Series([ln.split("\t")[0] for ln in doc_file.open(encoding="utf-8")])
                       .loc[all_rows[all_rows].index].value_counts().to_dict() if doc_file.exists() else None)
            metric_dir = base / year / "metric-scores" / lp
            n_metrics = len(list(metric_dir.glob("*.seg.score"))) if metric_dir.exists() else 0
            res[f"{year}/{lp}/{kind}"] = {
                "systems": int(n_sys), "segments": int(len(wide)),
                "frac_scored": round(float(wide.notna().to_numpy().mean()), 3),
                "systems_with_human_scores": int(len(scored)),
                "system_coverage_min_max": [round(float(cov.min()), 3), round(float(cov.max()), 3)],
                "segments_scored_for_top_k_systems": panel,
                "domains_on_all_system_panel": domains, "seg_metric_files": n_metrics,
                "score_range": [float(np.nanmin(df.score)), float(np.nanmax(df.score))] if df.score.notna().any() else None,
            }
    return res


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    if which in ("ppe", "all"):
        out["ppe"] = ppe()
    if which in ("wmt", "all"):
        out["wmt"] = wmt()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:12000])
