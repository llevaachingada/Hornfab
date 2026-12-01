"""Inventory and safe extraction of acquired archives into the private reference library.

For every file in --src: SHA256, size, magic, and (for ZIP) the entry list with a traversal /
absolute-path check. Extraction (--extract) writes under --dst/<stem>/ only when every entry is
relative and free of '..'; the original archive is kept. 7z is inventoried but not extracted
(no 7z library is installed and no extractor is written here).

Usage:
  python tools/ath_benchmark/inventory_archives.py --src DIR --dst DIR [--extract]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path


def magic(data: bytes) -> str:
    if data[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        return "zip"
    if data[:6] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    head = data[:400].lstrip()
    if head.startswith(b"ISO-10303-21"):
        return "step"
    if head.startswith(b"STLB") or data[80:84] != b"" and len(data) > 84 and (
        len(data) - 84
    ) % 50 == 0:
        return "stl-binary"
    low = data[:200].lower().lstrip()
    if low.startswith(b"solid"):
        return "stl-ascii"
    if b"\x00" not in data[:200]:
        return "text"
    return "unknown"


def safe(entries: list[zipfile.ZipInfo]) -> tuple[bool, list[str]]:
    bad = []
    for e in entries:
        name = e.filename
        if name.startswith("/") or name.startswith("\\") or ".." in Path(name).parts:
            bad.append(name)
        if ":" in name.split("/")[0]:
            bad.append(name)
    return (not bad), bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--dst", type=Path, required=True)
    ap.add_argument("--extract", action="store_true")
    args = ap.parse_args()
    args.dst.mkdir(parents=True, exist_ok=True)

    items = []
    for path in sorted(p for p in args.src.iterdir() if p.is_file()):
        data = path.read_bytes()
        rec = {
            "file": path.name,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "magic": magic(data),
            "inventoried_utc": datetime.now(timezone.utc).isoformat(),
        }
        if rec["magic"] == "zip":
            try:
                with zipfile.ZipFile(path) as zf:
                    entries = zf.infolist()
                    ok, bad = safe(entries)
                    rec["zip_entries"] = len(entries)
                    rec["zip_unsafe"] = bad
                    rec["zip_listing"] = [
                        {"name": e.filename, "bytes": e.file_size} for e in entries[:80]
                    ]
                    if args.extract and ok:
                        target = args.dst / path.stem
                        target.mkdir(exist_ok=True)
                        for e in entries:
                            if e.is_dir():
                                continue
                            out = target / e.filename
                            out.parent.mkdir(parents=True, exist_ok=True)
                            out.write_bytes(zf.read(e))
                        rec["extracted_to"] = str(target)
                    elif not ok:
                        rec["extract_refused"] = "unsafe member path"
            except Exception as exc:
                rec["zip_error"] = f"{type(exc).__name__}: {exc}"
        items.append(rec)

    out = args.dst / "archive_inventory.json"
    out.write_text(json.dumps(items, indent=2), encoding="utf-8")
    print(json.dumps({"files": len(items), "manifest": str(out),
                      "kinds": {k: sum(1 for i in items if i["magic"] == k) for k in {i["magic"] for i in items}}}, indent=2))


if __name__ == "__main__":
    main()
