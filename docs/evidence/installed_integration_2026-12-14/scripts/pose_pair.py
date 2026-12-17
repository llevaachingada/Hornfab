"""Build the control and two genuinely different legal poses through the real installed builder."""
import json
from pathlib import Path

import numpy as np

from hornlab_search.system import installed_session as S

CASE = Path("system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in/case.json")
rec = json.loads(CASE.read_text(encoding="utf-8"))
HORN = rec["horn_mesh_path"]
OUT = Path("scratch/installed_session_2026-12-14")
NOMINAL_DY = 508.184326301248

VARIANTS = {
    "control": None,
    # The derived pose law at dz = 0: the lowest height that keeps the horn clear of the cabinet
    # solid at the required 3 mm.  Seated, and 174 mm lower than the flush control.
    "pose_low_seated": {"dz_mm": 0.0, "dy_mm": None},
    # An explicit cantilever: 60 mm further forward and 120 mm lower than the flush control.
    "pose_cantilever": {"dz_mm": 60.0, "dy_mm": NOMINAL_DY - 120.0},
}

results = {}
for name, req in VARIANTS.items():
    sel = S.select_assembly(CASE, box="12in", model="full", horn_mesh=HORN, pose_request=req)
    res = S.run_installed_session(sel, out_dir=OUT / name, source=CASE, mode="build")
    results[name] = res
    print("%-16s offset_mm=%s" % (name, res["pose_offset_mm"]))
    print("  translation_m   %s" % ([round(v, 6) for v in res["horn_translation_m"]],))
    print("  nominal_m       %s  (frame %s, policy %s)"
          % ([round(v, 6) for v in res["horn_translation_nominal_m"]],
             res["frame_origin_policy"], res["frame_origin_m"]))
    print("  mesh            %s  pts=%s tris=%s"
          % (str(res["mesh_sha256"])[:16], res["mesh_points"], res["mesh_triangles"]))
    print("  clearance       %s" % (sel.clearance,))
    print("  support         %s   frame_checked=%s" % (sel.support, sel.driver_frame_checked))
    print()

c = results["control"]
print("== acceptance checks ==")
for name in VARIANTS:
    r = results[name]
    print("%-16s mesh_differs=%-5s pose_differs=%-5s frame_frozen=%-5s status=%s"
          % (name, r["mesh_sha256"] != c["mesh_sha256"],
             r["pose_offset_mm"] != c["pose_offset_mm"],
             r["frame_origin_m"] == c["frame_origin_m"], r["status"]))

# Prove the pose actually moved the geometry, not just a recorded number.
from hornlab_search.system import speaker_solve as ss
stored = json.loads((Path("system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in/case.json")).read_text(encoding="utf-8"))
stored_sha = stored["mesh"]["sha256"]
print("\nstored campaign case mesh %s" % stored_sha[:16])
for name in ("control", "pose_low_seated", "pose_cantilever"):
    mesh = OUT / name / "case" / "mesh.msh"
    pts, tris, tri_tags = ss.read_mesh(mesh)
    horn_idx = np.unique(tris[tri_tags != 1])
    horn_pts = pts[horn_idx]
    print("%-16s sha_matches_stored=%-5s horn y=[%8.2f,%8.2f] z=[%8.2f,%8.2f]"
          % (name, ss.read_mesh(mesh)[0].shape[0] == stored["mesh"]["points"]
             and json.loads((OUT / name / "case" / "case.json").read_text())["mesh"]["sha256"] == stored_sha,
             horn_pts[:, 1].min() * 1e3, horn_pts[:, 1].max() * 1e3,
             horn_pts[:, 2].min() * 1e3, horn_pts[:, 2].max() * 1e3))

S.save_session({"kind": S.SESSION_SCHEMA, "claim": S.CLAIM, "sessions": results},
               OUT / "session.json")
print("\nsaved", OUT / "session.json")
print("reopened kind:", S.open_session(OUT / "session.json")["kind"])
