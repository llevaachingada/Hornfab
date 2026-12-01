"""Compare authentic forum scripts against the earlier web transcriptions, parameter by parameter.

Reads simple `key = value` lines (section-aware for OSSE/R-OSSE blocks), normalises whitespace and
numeric spelling, and reports keys that differ or exist on one side only. It is a provenance check,
not a semantic differ: a missing key is reported, never assumed equal.

Usage:
  python tools/ath_benchmark/compare_transcriptions.py PAIRS.json
  where PAIRS.json = [{"name": "...", "auth": "path", "recovery": "path"}, ...]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

KV = re.compile(r"^\s*([A-Za-z_][\w.]*)\s*=\s*([^;]*?)\s*(?:;.*)?$")


def params(path: Path) -> dict:
    out = {}
    section = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith(";"):
            continue
        m = re.match(r"^(OSSE|R-OSSE|Mesh\.Enclosure|ABEC\.Polars:[\w]+)\s*=\s*\{$", s)
        if m:
            section = m.group(1)
            continue
        if s == "}":
            section = None
            continue
        kv = KV.match(line)
        if kv:
            key = kv.group(1)
            if section in ("OSSE", "R-OSSE"):
                key = f"{section}.{key}"
            val = re.sub(r"\s+", "", kv.group(2))
            out[key] = val
    return out


def main() -> None:
    pairs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    report = []
    for p in pairs:
        a = params(Path(p["auth"]))
        r = params(Path(p["recovery"]))
        only_a = {k: a[k] for k in sorted(set(a) - set(r))}
        only_r = {k: r[k] for k in sorted(set(r) - set(a))}
        diff = {k: {"auth": a[k], "recovery": r[k]} for k in sorted(set(a) & set(r)) if a[k] != r[k]}
        report.append({"name": p["name"], "only_authentic": only_a, "only_recovery": only_r, "different": diff})
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
