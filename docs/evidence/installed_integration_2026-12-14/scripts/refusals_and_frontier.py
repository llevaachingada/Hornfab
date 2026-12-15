"""CPU probe: pose frontier for the 7432 control, and the assembled session build."""
import json
import sys
from pathlib import Path

from hornlab_search.system import installed_session as S

CASE = Path("system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in/case.json")
horn = json.loads(CASE.read_text(encoding="utf-8"))["horn_mesh_path"]

print("== pose frontier (freestanding, derived dy, declared spec dz range -80..+80) ==")
for dz in (0.0, 20.0, 40.0, 60.0, 80.0):
    try:
        s = S.select_assembly(CASE, box="12in", model="full", horn_mesh=horn,
                              pose_request={"dz_mm": dz, "dy_mm": None})
        off = tuple(round(v, 3) for v in s.pose_offset_mm)
        print("dz=%5.1f dy_abs=%8.3f offset=%s clear=%s support=%s"
              % (dz, s.pose["dy_mm"], off, s.pose["achieved_clearance_mm"], s.support))
    except Exception as exc:  # noqa: BLE001
        print("dz=%5.1f REFUSED %s: %s" % (dz, type(exc).__name__, str(exc)[:120]))

print("\n== illegal control: below the cabinet with no forward offset ==")
try:
    S.select_assembly(CASE, box="12in", model="full", horn_mesh=horn,
                      pose_request={"dz_mm": 0.0, "dy_mm": 100.0})
    print("ACCEPTED (unexpected)")
except S.SessionRefusal as exc:
    print("refused", exc.code, "|", exc.message[:140])

print("\n== lateral offset on the half model ==")
try:
    S.select_assembly(CASE, box="12in", model="half", horn_mesh=horn,
                      pose_request={"dz_mm": 60.0, "dy_mm": None, "dx_mm": 25.0})
    print("ACCEPTED (unexpected)")
except S.SessionRefusal as exc:
    print("refused", exc.code, "|", exc.message[:140])

if "--build" in sys.argv:
    from hornlab_search.system import speaker_solve as ss

    outs = {}
    for name, req in (("control", None), ("variant", {"dz_mm": 60.0, "dy_mm": None})):
        sel = S.select_assembly(CASE, box="12in", model="full", horn_mesh=horn, pose_request=req)
        res = S.run_installed_session(sel, out_dir=Path("scratch/installed_session_2026-12-14") / name,
                                      source=CASE, mode="build")
        outs[name] = res
        print("%-8s status=%-22s offset=%s" % (name, res["status"], res["pose_offset_mm"]))
        print("         translation=%s" % ([round(v, 6) for v in res["horn_translation_m"]],))
        print("         nominal=%s frame=%s" % ([round(v, 6) for v in res["horn_translation_nominal_m"]],
                                                [round(v, 6) for v in res["frame_origin_m"]]))
        print("         mesh=%s pts=%s tris=%s" % (str(res["mesh_sha256"])[:16], res["mesh_points"],
                                                   res["mesh_triangles"]))
    a, b = outs["control"], outs["variant"]
    print("\nmesh differs:", a["mesh_sha256"] != b["mesh_sha256"])
    print("pose changed:", a["pose_offset_mm"] != b["pose_offset_mm"])
    print("frame frozen:", a["frame_origin_m"] == b["frame_origin_m"])
    Path("scratch/installed_session_2026-12-14").mkdir(parents=True, exist_ok=True)
    S.save_session({"kind": S.SESSION_SCHEMA, "control": a, "variant": b},
                   "scratch/installed_session_2026-12-14/session.json")
    print("saved scratch/installed_session_2026-12-14/session.json")
