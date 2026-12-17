"""Any-horn-type acceptance (owner item 5, 2026-12-12): the installed engine must not be v2p-only.

CPU only, mesh-only.  For each named horn TYPE (the config's ``generator.type``, which is what
"horn type" means; ``design.family`` is only the coarse FREEFORM/OSSE enum) this loads one stored
design and runs :func:`build_installed(half=True)` into a scratch directory.  It asserts the half
mesh is in the x>=0 fundamental domain, the merged surface is closed except on x=0, and reports the
unknowns.  No solver is imported and no ``fields.npz`` is written.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\any_horn_type_check.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]          # .../hornlab-search
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from hornlab_search.config import load_config  # noqa: E402
from hornlab_search.system import speaker_solve as ss  # noqa: E402
from hornlab_search.system.horn_full_domain import discover_asset  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "any_horn_type_check.json"

#: (horn type, run, design hash) - chosen as the most recent stored design of that type.
TARGETS = [
    ("fav008_roll_v2", "20261203T023110Z-screen-a1df06", None),
    ("osse_rollback", "20261028T150022Z-screen-c19113", None),
]


def _newest_design(run_name: str) -> str:
    run = ROOT / "runs" / run_name
    for base in (run / "designs", run / "verify" / "designs"):
        if base.is_dir():
            found = sorted(base.glob("*/design.json"))
            if found:
                return found[-1].parent.name
    raise FileNotFoundError(f"no saved design under {run}")


def check(horn_type: str, run_name: str, design_hash: str | None) -> dict:
    design_hash = design_hash or _newest_design(run_name)
    asset = discover_asset(ROOT / "runs", run_name, design_hash)
    cfg = load_config(asset.config_path)
    generator = (getattr(cfg, "generator", None) or {})
    declared = str(generator.get("type") or "") if isinstance(generator, dict) else ""
    if declared and declared != horn_type:
        raise ValueError(f"{run_name} declares generator.type {declared!r}, expected {horn_type!r}")
    with tempfile.TemporaryDirectory(prefix=f"anyhorn_{horn_type}_") as tmp:
        built = ss.build_installed(asset.design, cfg, "12in", Path(tmp), half=True,
                                   label=f"{horn_type} {design_hash}")
        info = built.info
        points, tris, tags = ss.read_mesh(built.mesh_path)
        free = ss.check_half_surface(points, tris, "merged half")
        on_plane = free.get("free_edge_max_abs_x")
        result = {
            "horn_type": horn_type,
            "declared_generator_type": declared,
            "family": str(asset.design.family),
            "run": run_name,
            "design_hash": design_hash,
            "quadrants": built.quadrants,
            "symmetry_plane": built.symmetry_plane,
            "points": int(info["points"]),
            "triangles": int(info["triangles"]),
            "unknowns_half": int(info["points"]),
            "half_mesh_sha256": str(info["sha256"]),
            "tags": {str(k): int(v) for k, v in info["tags"].items()},
            "min_x": float(points[:, 0].min()),
            "free_edges": int(free.get("free_edges", -1)),
            "free_edge_max_abs_x": on_plane,
            "non_manifold_edges": int(free.get("non_manifold_edges", -1)),
            "closed_except_on_plane": bool(float(on_plane) <= 1e-9),
            "fields_written": bool((Path(tmp) / "fields.npz").is_file()),
        }
    if not result["closed_except_on_plane"]:
        raise AssertionError(f"{horn_type}: merged half has free edges off x=0")
    if result["free_edges"] <= 0:
        raise AssertionError(f"{horn_type}: merged half has no symmetry-plane boundary")
    return result


def main() -> int:
    rows = [check(*t) for t in TARGETS]
    OUT.write_text(json.dumps({"rows": rows}, indent=1, sort_keys=True), encoding="utf-8")
    for r in rows:
        print(f"{r['horn_type']:18s} family {r['family']:16s} {r['points']:5d} pts / "
              f"{r['unknowns_half']:5d} unknowns  quadrants {r['quadrants']} "
              f"({r['symmetry_plane']})  free edges {r['free_edges']} all on x=0 "
              f"({r['free_edge_max_abs_x']})")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
