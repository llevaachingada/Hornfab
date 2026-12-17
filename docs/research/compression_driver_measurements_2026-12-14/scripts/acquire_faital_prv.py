"""Download manufacturer engineering documents for FaitalPRO and PRV Audio.

FaitalPRO: product pages + curves PDF (response and impedance), 2D drawing PDF, response/impedance
GIF. PRV Audio: D290Py-B frequency response, impedance, dimensions and spec infographic images.
Reference copies only; copyright remains with the manufacturer.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import netcache as nc  # noqa: E402

FAITAL_PAGES = {
    "hf108": "https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502010170",
    "hf1440": "https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020185",
    "hf146": "https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020174",
    "8pr155": "https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101030145",
    "10pr300": "https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101040110",
    "10pr320": "https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101040140",
    "12pr300": "https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101050110",
    "12pr320": "https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101050135",
}

records = []
for name, url in FAITAL_PAGES.items():
    page = nc.save_page(f"faital_{name}", url)
    if page is None:
        print(name, "PAGE FAIL")
        continue
    html = page.read_text(encoding="utf-8", errors="replace")
    links = []
    for m in re.finditer(r'/products/files/[A-Za-z0-9_./-]+\.(?:pdf|gif|png|jpg)', html, re.I):
        link = m.group(0)
        if link not in links and ("_curves_" in link or "_drawing_" in link or "_response_" in link
                                  or "_impedance_" in link or link.endswith("_2D.gif")):
            links.append(link)
    for link in sorted(set(links)):
        full = "https://faitalpro.com" + link
        fname = link.rsplit("/", 1)[-1]
        rec = nc.fetch_to_cache(full, f"faitalpro_{name}/{fname}")
        rec.update({"group": f"faitalpro_{name}", "source_page": url})
        records.append(rec)
        print(f"faitalpro_{name:8s} {fname:32s} status={rec['status']} bytes={rec['bytes']}")

PRV_BASE = "https://prvaudio.com/wp-content/uploads/2025/09/"
for fname in (
    "PRV-Audio-D290Py-B-Frequency-Response.png",
    "PRV-Audio-D290Py-B-Impedance.png",
    "PRV-Audio-D290Py-B-Dimensions.png",
    "D290Py-B-Dims-Infographic.jpg",
    "D290Py-B-Specs-Infographic.jpg",
):
    rec = nc.fetch_to_cache(PRV_BASE + fname, f"prv_d290pyb/{fname}")
    rec.update({"group": "prv_d290pyb", "source_page": "https://prvaudio.com/products/d290py-b/"})
    records.append(rec)
    print(f"prv_d290pyb     {fname:45s} status={rec['status']} bytes={rec['bytes']}")

out = nc.RESEARCH / "sources" / "acquired_faital_prv.json"
out.write_text(json.dumps(records, indent=2), encoding="utf-8")
print("records", len(records), "ok", sum(1 for r in records if r["status"] == 200))
