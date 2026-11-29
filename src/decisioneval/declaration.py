"""Load the frozen pre-declaration and its amendments, verifying each file's SHA256.

A loader that reads a declaration whose hash does not match the frozen record raises
`DeclarationMismatch`. Silently analysing data under a changed W or transform is
exactly what pre-declaration exists to prevent.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
# Recorded in docs/decision_log.md at freeze time. Order matters: amendments apply in sequence.
FROZEN = [
    ("configs/pilot/declarations.yaml", "606d3ccdcf6c872234fdb4073f33cf7b975979dce22e6efde4704045aaca3fc4"),
    ("configs/pilot/amendment_01.yaml", "61ef63833ad170ab7d7121c7e6b9e211816831aa0da9bd661170acdee47aed21"),
    ("configs/pilot/amendment_02.yaml", "356b906e4bd68de753372738d4b0647c1bc0d7593131ca516bfa793edc941dda"),
    ("configs/pilot/amendment_03.yaml", "3a0fdab83c8df1e931c7696c888fb4939b9f8b442e977aebec62706487e5f813"),
]


class DeclarationMismatch(RuntimeError):
    pass


def _merge(base: dict, upd: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in upd.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_declaration(root: Path = ROOT, verify: bool = True) -> dict:
    decl: dict = {}
    for rel, expected in FROZEN:
        raw = (root / rel).read_bytes()
        got = hashlib.sha256(raw).hexdigest()
        if verify and got != expected:
            raise DeclarationMismatch(f"{rel}: sha256 {got} != frozen {expected}")
        d = yaml.safe_load(raw)
        d.pop("amends", None)
        decl = _merge(decl, d)
    decl["_hashes"] = {rel: h for rel, h in FROZEN}
    return decl


def wmt_proxies(decl: dict, year: str) -> dict:
    """Return the proxy roles for one WMT year, with any amendment override applied."""
    p = dict(decl["panels"]["wmt"]["proxies"])
    p.update(decl["panels"]["wmt"].get("proxy_overrides", {}).get(year, {}))
    return p
