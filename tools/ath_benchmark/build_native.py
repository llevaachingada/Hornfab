"""Build the pinned mesher's mesh from an Ath-syntax script (read-only w.r.t. the package).

The importer dispatches on suffix, so the script bytes are handed to it through a temporary
`.cfg`; the installed package is never modified. Output is a HornFab mesh (metres) plus a JSON
summary of the mesher's own MeshInfo.

Usage:
  python tools/ath_benchmark/build_native.py SCRIPT.ath --out MESH.msh [--summary S.json]
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import hornlab_mesher as hm


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("script", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--summary", type=Path, default=None)
    ap.add_argument(
        "--allow-large-mesh",
        action="store_true",
        help="pass allow_large_mesh=True to build_from_config (CPU geometry work only)",
    )
    args = ap.parse_args()

    raw = args.script.read_bytes()
    with tempfile.NamedTemporaryFile("wb", suffix=".cfg", delete=False) as fh:
        fh.write(raw)
        tmp = Path(fh.name)
    try:
        cfg = hm.load_config(tmp)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.unlink(missing_ok=True)
        built = hm.build_from_config(
            cfg, args.out, allow_large_mesh=bool(args.allow_large_mesh)
        )
    finally:
        tmp.unlink(missing_ok=True)

    summary = {
        "script": str(args.script),
        "script_sha256": __import__("hashlib").sha256(raw).hexdigest(),
        "mesh": str(args.out),
        "quadrants": getattr(built, "quadrants", None),
        "n_triangles": getattr(built, "n_triangles", None),
        "n_vertices": getattr(built, "n_vertices", None),
        "tag_areas_m2": getattr(built, "tag_areas_m2", None),
        "bbox_m": list(getattr(built, "bbox_m", ()) or ()),
    }
    text = json.dumps(summary, indent=2, default=str)
    (args.summary or args.out.with_suffix(".built.json")).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
