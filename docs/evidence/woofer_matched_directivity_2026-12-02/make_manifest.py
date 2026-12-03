"""Build MANIFEST.json for this evidence bundle: every artifact hashed, plus the input pins.

Run last, after all edits:
  .venv/Scripts/python.exe -B docs/evidence/woofer_matched_directivity_2026-12-02/make_manifest.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
GEN = "20261202T041828Z-9eea76d0b9"
BL_SHA = "15f9a89245a9adfec8c2f0006c164953ce381e58"


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def main() -> int:
    files = []
    for p in sorted(HERE.iterdir()):
        if not p.is_file() or p.name == "MANIFEST.json":
            continue
        data = p.read_bytes()
        files.append({"name": p.name, "bytes": len(data),
                      "sha256": hashlib.sha256(data).hexdigest()})
    curves = Path("runs/explorer") / f"snapshot-{GEN}.curves.npz"
    manifest = {
        "schema": "woofer-matched-directivity-manifest-v1",
        "generated_utc": subprocess.run(
            ["git", "log", "-1", "--format=%cI"], capture_output=True, text=True
        ).stdout.strip(),
        "head": git("rev-parse", "HEAD"),
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "inputs": {
            "explorer_generation": GEN,
            "curves_sha256": (hashlib.sha256(curves.read_bytes()).hexdigest()
                              if curves.is_file() else None),
            "boundary_lab_pinned_sha": BL_SHA,
            "boundary_lab_probe": "BL_CAPABILITY_OK",
        },
        "artifacts": files,
        "total_bytes": sum(f["bytes"] for f in files),
    }
    out = HERE / "MANIFEST.json"
    out.write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {out}: {len(files)} artifacts, {manifest['total_bytes']} bytes, "
          f"head {manifest['head'][:8]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
