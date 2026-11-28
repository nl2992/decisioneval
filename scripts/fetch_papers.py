"""Download PDFs listed in papers/manifest.csv into papers/pdf/.

Usage: python -I scripts/fetch_papers.py [repo_root]
Skips files already present, verifies the %PDF magic bytes, and writes
papers/fetch_report.csv with the status of every entry.
"""
import csv
import sys
import time
import urllib.request
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
manifest = root / "papers" / "manifest.csv"
out_dir = root / "papers" / "pdf"
out_dir.mkdir(parents=True, exist_ok=True)

rows = list(csv.DictReader(manifest.open(encoding="utf-8")))
report = []
for r in rows:
    key, url = r["key"], (r.get("pdf_url") or "").strip()
    dest = out_dir / f"{key}.pdf"
    if not url:
        report.append((key, "no_url", "")); continue
    if dest.exists() and dest.read_bytes()[:4] == b"%PDF":
        report.append((key, "cached", url)); continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research-paper-fetcher)"})
        data = urllib.request.urlopen(req, timeout=60).read()
        if data[:4] != b"%PDF":
            report.append((key, "not_pdf", url)); continue
        dest.write_bytes(data)
        report.append((key, f"ok {len(data)//1024}KB", url))
    except Exception as e:  # noqa: BLE001
        report.append((key, f"error {type(e).__name__}: {e}"[:120], url))
    time.sleep(1)  # be polite to arXiv / anthology

with (root / "papers" / "fetch_report.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["key", "status", "url"]); w.writerows(report)
for k, s, _ in report:
    print(f"{k:35s} {s}")
