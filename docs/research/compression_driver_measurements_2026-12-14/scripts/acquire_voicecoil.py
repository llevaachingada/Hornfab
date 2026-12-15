"""Download Voice Coil / audioXpress Test Bench figures for independent laboratory evidence.

Source: audioxpress.com articles (Vance Dickason, Voice Coil Test Bench). Images are retrieved as
reference copies for chart extraction; copyright remains with KCK Media Corp.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import netcache as nc  # noqa: E402

JOBS = [
    ("audioxpress_bms5530nd", "audioxpress_5530nd",
     "https://audioxpress.com/article/test-bench-the-bms-1-5530nd-high-efficiency-compression-driver"),
    ("audioxpress_bcdh450", "audioxpress_dh450",
     "https://audioxpress.com/article/test-bench-b-c-speakers-1-dh450-8-compression-driver"),
]

records = []
for group, slug, article_url in JOBS:
    page = nc.PAGES / f"{slug}.html"
    html = page.read_text(encoding="utf-8", errors="replace")
    # CDN links embed the original asset URL percent-encoded; keep the w_1200 variant because the
    # original asset path can 404 while the CDN copy is the published figure.
    cdn = sorted(set(re.findall(
        r'https://cdn\.xingosoftware\.com/audioxpress/images/fetch/dpr_1,w_1200/'
        r'(https%3A%2F%2Faudioxpress\.com%2Fassets%2Fupload%2Fimages%2F1%2F[^"\'\s<>()]+)', html)))
    cdn = ["https://cdn.xingosoftware.com/audioxpress/images/fetch/dpr_1,w_1200/" + e for e in cdn]
    seen = {}
    for enc in cdn:
        orig = urllib.parse.unquote(enc.rsplit("w_1200/", 1)[-1])
        name = orig.rsplit("/", 1)[-1]
        if name in seen:
            continue
        seen[name] = (enc, orig)
    for name, (enc_url, orig_url) in sorted(seen.items()):
        if not re.search(r"(Figure|Photo)\d", name, re.I):
            continue
        rec = nc.fetch_to_cache(enc_url, f"{group}/{name}")
        rec.update({"group": group, "article_url": article_url, "original_asset_url": orig_url})
        records.append(rec)
        print(f"{group:28s} {name:60s} status={rec['status']} bytes={rec['bytes']}")

out = nc.RESEARCH / "sources" / "acquired_voicecoil.json"
out.write_text(json.dumps(records, indent=2), encoding="utf-8")
print("records", len(records), "ok", sum(1 for r in records if r["status"] == 200))
