"""Build data/ACQUISITION_LEDGER.csv from the acquired-asset manifests.

Every row is one HTTP acquisition attempt with its URL, outcome, SHA-256 of the stored bytes,
category and a redistribution note. Licensing was not confirmed for any source, so every copy is
recorded as a private reference copy; nothing here may be republished as an asset.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import netcache as nc  # noqa: E402

CATEGORY = {
    "audioxpress": "independent_lab_measurement",
    "faitalpro": "manufacturer_datasheet",
    "prv_d290pyb": "manufacturer_datasheet",
    "bms_": "manufacturer_datasheet",
    "eightsound": "manufacturer_datasheet",
    "rcf_cd350": "manufacturer_datasheet",
    "celestion": "manufacturer_datasheet",
    "audiohorn": "independent_comparative_measurement",
    "ath_gen2": "independent_comparative_measurement",
}

LICENSE = "unverified; private reference copy only, do not redistribute"


def category(group: str) -> str:
    for key, value in CATEGORY.items():
        if group.startswith(key) or key in group:
            return value
    return "other"


def main() -> int:
    rows = []
    for manifest in sorted(nc.RESEARCH.glob("sources/acquired_*.json")):
        for rec in json.loads(manifest.read_text(encoding="utf-8")):
            url = rec.get("url", "")
            if not url:
                continue
            status = rec.get("status")
            rows.append({
                "group": rec.get("group", ""),
                "category": category(rec.get("group", "")),
                "url": url,
                "local_path": rec.get("path", ""),
                "http_status": "" if status is None else status,
                "bytes": rec.get("bytes", ""),
                "sha256": rec.get("sha256", ""),
                "content_type": rec.get("content_type", ""),
                "retrieved_utc": rec.get("retrieved_utc", ""),
                "source_page": rec.get("article_url") or rec.get("source_page") or "",
                "note": rec.get("note", "") or rec.get("error", ""),
                "redistribution": LICENSE,
                "manifest": manifest.name,
            })
    rows.sort(key=lambda r: (r["group"], r["url"]))
    out = nc.RESEARCH / "data" / "ACQUISITION_LEDGER.csv"
    cols = ["group", "category", "url", "local_path", "http_status", "bytes", "sha256",
            "content_type", "retrieved_utc", "source_page", "note", "redistribution", "manifest"]
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    ok = sum(1 for r in rows if str(r["http_status"]) == "200")
    print(f"wrote {out.name}: {len(rows)} attempts, {ok} stored, {len(rows) - ok} failed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
