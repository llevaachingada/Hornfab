"""Independent check of the cleanup inventory (orchestrator review before any file moves)."""
import csv
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
inv = root / "docs/evidence/repo_cleanup_2026-12-08/INVENTORY.csv"
rows = list(csv.DictReader(inv.open(encoding="utf-8", newline="")))
tracked = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True).stdout
tracked = {p for p in tracked.decode("utf-8").split("\0") if p}
print("rows", len(rows), "tracked", len(tracked))
print("columns", list(rows[0]))
cls = {}
for r in rows:
    cls[r["class"]] = cls.get(r["class"], 0) + 1
print("classes", cls)

# 1. every tracked file covered by a file row or a directory row
dir_rows = [r["path"].rstrip("/") + "/" for r in rows if r["path"].endswith("/")]
file_rows = {r["path"] for r in rows if not r["path"].endswith("/")}
missing = [p for p in tracked
           if p not in file_rows and not any(p.startswith(d) for d in dir_rows)]
print("tracked files not covered:", len(missing), missing[:5])

# 2. every 'remove' is inside scratch/ or a root scratch_*.json
bad = [r["path"] for r in rows if r["class"] == "remove"
       and not (r["path"].startswith("scratch/") or (r["path"].startswith("scratch_") and "/" not in r["path"]))]
print("remove outside scratch:", len(bad), bad[:5])

# 3. binding plans are current
for p in [f"docs/plan/{i:02d}_" for i in range(10)]:
    hits = [r for r in rows if r["path"].startswith(p)]
    if hits and any(r["class"] != "current" for r in hits):
        print("NOT current:", [(r["path"], r["class"]) for r in hits if r["class"] != "current"][:3])
# 4. configs/briefs/examples never remove
bad2 = [r["path"] for r in rows if r["class"] == "remove"
        and (r["path"].startswith(("examples/", "docs/evidence/", "docs/research/", "docs/knowledge/")))]
print("remove of examples/evidence/research/knowledge:", len(bad2), bad2[:5])
# 5. remove-with-reader rows name a reader
rw = [r for r in rows if "remove-with-reader" in (r["reason"] or "")]
print("remove-with-reader rows:", len(rw), [r["path"] for r in rw][:6])
sys.exit(0)
