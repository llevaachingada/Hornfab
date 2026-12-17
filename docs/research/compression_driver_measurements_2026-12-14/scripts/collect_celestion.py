"""Copy the Celestion curve images retrieved via the webfetch tool into the research cache."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import netcache as nc  # noqa: E402

TEMP = Path(r"C:\Users\hunte\AppData\Local\Temp\opencode-smartfetch")
FILES = {
    "CDX1-1720_PWT_curve-1.jpg": ("celestion_cdx1_1720", "https://celestion.com/wp-content/uploads/2022/03/CDX1-1720_PWT_curve-1.jpg"),
    "CDX1-1720_curve-1.jpg": ("celestion_cdx1_1720", "https://celestion.com/wp-content/uploads/2022/03/CDX1-1720_curve-1.jpg"),
    "CDX1-1425_PWT_curve-1.jpg": ("celestion_cdx1_1425", "https://celestion.com/wp-content/uploads/2022/03/CDX1-1425_PWT_curve-1.jpg"),
    "CDX1-1425_curve-1.jpg": ("celestion_cdx1_1425", "https://celestion.com/wp-content/uploads/2022/03/CDX1-1425_curve-1.jpg"),
}
records = []
for fname, (group, url) in FILES.items():
    src = TEMP / fname
    if not src.exists():
        print("MISSING", src)
        continue
    data = src.read_bytes()
    dest = nc.CACHE / group / fname
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    rec = {
        "url": url, "path": str(dest.relative_to(nc.RESEARCH)).replace("\\", "/"),
        "status": 200, "bytes": len(data), "sha256": nc.sha256_hex(data),
        "retrieved_utc": nc.now_utc(), "group": group,
        "note": "retrieved via webfetch tool (direct urllib gets 403 from celestion.com)",
    }
    records.append(rec)
    print(group, fname, len(data), rec["sha256"][:16])
out = nc.RESEARCH / "sources" / "acquired_celestion.json"
out.write_text(json.dumps(records, indent=2), encoding="utf-8")
print("records", len(records))
