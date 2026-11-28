"""Download the raw sources for DecisionEval and record SHA256 and size in data/manifests/sources.json.

Usage: uv run python -I scripts/fetch_data.py [ppe|wmt|all]

- PPE (lmarena-ai on HF): the human-preference set plus the five correctness Best-of-K sets.
- WMT: the mt-metrics-eval-v2 archive. Since April 2026 the toolkit points to data.statmt.org;
  the old GCS bucket returns 403. Only the wmt23 and wmt24 test sets are extracted, using
  tarfile's "data" filter so absolute paths, links and path traversal are rejected.
Downloaded files are untrusted data. Nothing in them is executed.
"""
import hashlib
import json
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MAN = ROOT / "data" / "manifests" / "sources.json"
PPE = ["PPE-Human-Preference-V1", "PPE-MMLU-Pro-Best-of-K", "PPE-MATH-Best-of-K", "PPE-GPQA-Best-of-K",
       "PPE-IFEval-Best-of-K", "PPE-MBPP-Plus-Best-of-K"]
WMT_URL = "https://data.statmt.org/wmt26/mt-metrics-eval-v2.tgz"
WMT_KEEP = ("mt-metrics-eval-v2/wmt23/", "mt-metrics-eval-v2/wmt24/")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(entries: dict):
    man = json.loads(MAN.read_text()) if MAN.exists() else {}
    man.update(entries)
    MAN.parent.mkdir(parents=True, exist_ok=True)
    MAN.write_text(json.dumps(man, indent=2, sort_keys=True))


def fetch_ppe():
    out = {}
    for name in PPE:
        d = RAW / "ppe" / name
        snapshot_download(f"lmarena-ai/{name}", repo_type="dataset", local_dir=d)
        for f in sorted(d.rglob("*.parquet")):
            out[f"ppe/{name}/{f.name}"] = {"source": f"hf://datasets/lmarena-ai/{name}", "sha256": sha256(f),
                                           "bytes": f.stat().st_size, "fetched": time.strftime("%Y-%m-%d")}
            print(name, f.name, f.stat().st_size // 1024, "KB")
    record(out)


def fetch_wmt():
    d = RAW / "wmt"
    d.mkdir(parents=True, exist_ok=True)
    tgz = d / "mt-metrics-eval-v2.tgz"
    if not tgz.exists():
        tmp = tgz.with_suffix(".part")
        with urllib.request.urlopen(WMT_URL, timeout=120) as r, tmp.open("wb") as f:
            n = 0
            while chunk := r.read(1 << 22):
                f.write(chunk)
                n += len(chunk)
                if n % (256 << 20) < (1 << 22):
                    print(f"  {n >> 20} MB", flush=True)
        tmp.rename(tgz)
    record({"wmt/mt-metrics-eval-v2.tgz": {"source": WMT_URL, "sha256": sha256(tgz), "bytes": tgz.stat().st_size,
                                           "fetched": time.strftime("%Y-%m-%d"), "licence": "toolkit Apache-2.0; "
                                           "data terms per WMT (check per test set)"}})
    with tarfile.open(tgz) as tf:
        members = [m for m in tf.getmembers() if m.name.startswith(WMT_KEEP)]
        tf.extractall(d, members=members, filter="data")
    print("extracted", len(members), "members")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("ppe", "all"):
        fetch_ppe()
    if which in ("wmt", "all"):
        fetch_wmt()
