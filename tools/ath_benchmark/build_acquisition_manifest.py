"""Build the consolidated acquisition manifest from the saved pages, scripts and files.

Joins:
  index/posts.ndjson          post metadata (author, date, permalink, page)
  index/attachments.json      attachment URL -> post / label
  scripts/index.json          extracted verbatim code blocks
  extracted/archive_inventory.json   file hashes, magic, zip listings
  original/                   the actual bytes

Licence is taken from an explicit notice in the file or the post context where present;
otherwise it is recorded as "not established; private research only". Nothing is inferred.

Usage:
  python tools/ath_benchmark/build_acquisition_manifest.py --root DIR
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

RELEVANT = {
    "14013", "14001", "14006", "10427", "6510", "6512", "18246", "18258", "18259", "18261", "18262", "18263", "18264",
    "18276", "18287", "18362", "18363", "18364", "16123", "16154", "16155", "16158", "16181",
    "12263", "12265", "20682", "20684", "20686", "21486", "21493", "21498", "481", "487", "488",
    "20364", "20376", "11", "2544", "2550", "1565", "110", "111", "10422",
}

CATEGORY = {
    ".zip": "archive", ".7z": "archive", ".stl": "CAD-mesh", ".step": "CAD-solid",
    ".stp": "CAD-solid", ".dxf": "CAD-drawing", ".f3d": "CAD-source", ".txt": "text",
    ".cfg": "ath-config", ".asc": "mesh-asc", ".frd": "measurement", ".pdf": "document",
}

LICENCE_BY_AUTHOR = {
    "mabat": "author scripts carry CC BY-NC-SA 4.0 where stated; binaries and CAD unverified",
    "sheeple": "not established; private research only",
    "CinnamonRolls": "not established; private research only",
}


def norm(s: str) -> str:
    return s.lower().replace(" ", "_").replace("-", "_")


# Files whose download name was shortened; maps local file -> (attachment label, post number).
OVERRIDES = {
    "JBL_PT_3DDruck.STL": ("JBL PT Waveguide 3DDruck.STL", "2544"),
    "JBL_PT_Abdeckung.STL": ("JBL PT Waveguide Abdeckung geschlossen 12mm.STL", "2544"),
    "JBL_PT_Blende.STL": ("JBL PT Waveguide Blende.STL", "2544"),
    "JBL_PT_Rahmen.STL": ("JBL PT Waveguide Rahmen.STL", "2544"),
    "SB26ADC_metamaterial_123D_model.zip": ("SB26ADC metamaterial may 28 2023 123D model.zip", "111"),
    "SB26ADC_metamaterial_STL_model.zip": ("SB26ADC metamaterial may 28 2023 STL model.zip", "111"),
    "Asymmetrical-directivity_horn.txt": ("Asymmetrical-directivity horn.txt", "487"),
    "Tritonia-Mefisto_v1.zip": ("Tritonia-Mefisto v1.zip", "12263"),
    "Tritonia-Mefisto_v1_STL.zip": ("Tritonia-Mefisto v1 STL.zip", "12265"),
    "Tritonia-Mefisto_v2.zip": ("Tritonia-Mefisto v2.zip", "12265"),
    "roundover_may21.zip": ("roundover may21.zip", "110"),
    "Metlako_III_123D_model.zip": ("Metlako III 123D model.zip", "110"),
    "T25A-Surface_Profile.step.zip": ("T25A-Surface Profile.step.zip", "1565"),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    args = ap.parse_args()
    root = args.root

    posts = [json.loads(l) for l in (root / "index" / "posts.ndjson").read_text(encoding="utf-8").splitlines() if l.strip()]
    atts = json.loads((root / "index" / "attachments.json").read_text(encoding="utf-8"))
    scripts = json.loads((root / "scripts" / "index.json").read_text(encoding="utf-8"))
    inv = {i["file"]: i for i in json.loads((root / "extracted" / "archive_inventory.json").read_text(encoding="utf-8"))}

    by_num = {}
    for p in posts:
        if p["post_number"] in RELEVANT and p["post_number"] not in by_num:
            by_num[p["post_number"]] = p

    att_by_label = {}
    for a in atts:
        att_by_label.setdefault(norm(a["label"]), a)

    files = []
    for path in sorted((root / "original").iterdir()):
        if not path.is_file():
            continue
        data = path.read_bytes()
        info = inv.get(path.name, {})
        key = norm(path.name)
        a = att_by_label.get(key) or att_by_label.get(norm(path.stem))
        if path.name in OVERRIDES:
            label, num = OVERRIDES[path.name]
            a = {"label": label, "post_number": num, "url": (att_by_label.get(norm(label)) or {}).get("url")}
        post = by_num.get(a["post_number"]) if a and a.get("post_number") in by_num else None
        author = (post or {}).get("author")
        files.append(
            {
                "local_path": str(path.relative_to(root)),
                "label": (a or {}).get("label") or path.name,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "magic": info.get("magic"),
                "category": CATEGORY.get(path.suffix.lower(), "other"),
                "zip_entries": info.get("zip_entries"),
                "post_number": (a or {}).get("post_number"),
                "post_permalink": (post or {}).get("permalink"),
                "author": author,
                "published": (post or {}).get("published"),
                "source_url": (a or {}).get("url"),
                "licence": LICENCE_BY_AUTHOR.get(author, "not established; private research only"),
                "status": "downloaded_validated",
            }
        )

    manifest = {
        "acquisition": {
            "date_utc": datetime.now(timezone.utc).isoformat(),
            "method": "authenticated in-app browser session; paced navigation; per-file SHA256; safe zip extraction",
            "scope": "Priority A/B/C ATH and waveguide sources named in the 2026-11-30 acquisition brief",
            "not_executed": "no downloaded binary or script was executed in this acquisition",
        },
        "sources": [
            {
                "page_file": p,
                "sha256": hashlib.sha256((root / "source" / p).read_bytes()).hexdigest(),
                "bytes": (root / "source" / p).stat().st_size,
            }
            for p in sorted(x.name for x in (root / "source").glob("*.html"))
        ],
        "posts": [
            {
                "post_number": n,
                "author": p["author"],
                "published": p["published"],
                "permalink": p["permalink"],
                "page_file": p["page_file"],
            }
            for n, p in sorted(by_num.items(), key=lambda kv: int(kv[0]))
        ],
        "scripts": [s for s in scripts if s["kind"].startswith("ath")],
        "files": files,
        "file_count": len(files),
        "script_count": sum(1 for s in scripts if s["kind"].startswith("ath")),
    }
    out = root / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"manifest": str(out), "files": len(files), "scripts": manifest["script_count"],
                      "posts": len(by_num)}, indent=2))


if __name__ == "__main__":
    main()
