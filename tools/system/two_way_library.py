"""Horn + woofer library: one full-range GPU solve per horn, cabinet and cone size.

The algorithms now live in :mod:`hornlab_search.system.speaker_solve` (Rev 6.2 work order S1);
this tool keeps the original CLI and module-level ``LIBRARY``/``EPW``/``favorites`` handles so
existing campaign scripts and the stored full-model path behave exactly as before.

The horn, the cabinet and the cone are one closed-surface exterior model, solved on the same fused
CUDA path as the horn searches. Three surfaces are driven one at a time: horn throat (tag 2), woofer
cone (tag 3) and port mouth (tag 4). The solve stores each one's complex far field and the 3 x 3
impedance matrix, so any woofer motor with that cone size and any box volume or tuning can be
computed afterwards without another solve.

What it does not contain: the air inside the box, cone breakup, the surround, or a compression driver.

    python tools/system/two_way_library.py build  --horn FAV-001 --box 12in
    python tools/system/two_way_library.py solve  --horn FAV-001 --box 12in
    python tools/system/two_way_library.py compare-bl --bl-case <assembled Boundary Lab case>

Output: ``system_runs/two_way_library/cases/<horn>__<box>/{mesh.msh, mesh_meta.json, fields.npz, case.json}``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hornlab_search.system import speaker_solve as _speaker_solve
from hornlab_search.system.speaker_solve import (  # noqa: F401 - re-exported public API
    BOXES, C_AIR, CONE, DISTANCE_M, EPW, F_MAX_HZ, GAP_M, PORT, SCHEMA, THROAT,
    check_closed, favorites, frequencies, installed_frequencies, merge, mirror_quarter, mirror_y,
    read_mesh, signed_volume, write_mesh,
)

#: Kept as a module global: campaign staging scripts assign ``two_way_library.LIBRARY``.
LIBRARY = _speaker_solve.LIBRARY


# The one-line wrappers forward the tool's mutable globals (LIBRARY, EPW, and the
# ``favorites`` monkeypatch used by staging scripts) to the implementation module.  All mesh,
# merge and solve algorithms are imported; none are defined here.

def horn_mesh(fav):
    return _speaker_solve.horn_mesh(fav, library=LIBRARY, epw=EPW, f_max_hz=F_MAX_HZ)


def cabinet_mesh(box):
    return _speaker_solve.cabinet_mesh(box, library=LIBRARY, epw=EPW, f_max_hz=F_MAX_HZ)


def build(horn_id: str, box: str):
    return _speaker_solve.build(horn_id, box, library=LIBRARY, epw=EPW, f_max_hz=F_MAX_HZ,
                                favorites_fn=favorites)


def solve_mesh(mesh_path: Path, info: dict, freqs, origin_m, distance_m: float,
               angle_count: int = 73, balloon: int = 2048):
    return _speaker_solve.solve_mesh(mesh_path, info, freqs, origin_m, distance_m,
                                     angle_count=angle_count, balloon=balloon)


def solve(horn_id: str, box: str) -> None:
    return _speaker_solve.solve(horn_id, box, library=LIBRARY, epw=EPW, favorites_fn=favorites)


def compare_bl(bl_case: Path) -> dict:
    return _speaker_solve.compare_bl(bl_case, library=LIBRARY)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("build", "solve", "compare-bl"))
    ap.add_argument("--horn")
    ap.add_argument("--box", choices=sorted(BOXES))
    ap.add_argument("--bl-case", type=Path)
    a = ap.parse_args()
    if a.action == "compare-bl":
        print(json.dumps(compare_bl(a.bl_case), indent=1))
    elif a.action == "build":
        print((build(a.horn, a.box) / "case.json").read_text(encoding="utf-8"))
    else:
        solve(a.horn, a.box)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
