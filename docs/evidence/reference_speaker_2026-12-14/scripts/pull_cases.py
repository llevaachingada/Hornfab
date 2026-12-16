"""Build (and with --solve, solve) pulled horns on the speaker boxes: half model, 51 points, existing installed session. Each variant is an explicit half-span record design in its own carrier run dir."""
from pull_up import *; import yaml
from hornlab_search.system import speaker_solve as ss, installed_session as S; from hornlab_search.config import load_config; from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord
from tools.analysis import oneinch_installed_pair as pair; from tools.shape_check import DesignSpace
CASES = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"; BOX = {"10": "10in_28L", "12": "12in"}
LIST = [("AH_X", "10", 0, 0, 60), ("AH_X", "10", 50, 0, 60), ("ATH_twinray", "10", 0, 0, 50), ("ATH_twinray", "10", 100, 0, 50), ("X08", "10", 50, 80, 70), ("X08", "10", 100, 0, 70), ("X09_a40", "10", 50, 0, 70), ("small_a6b3", "10", 50, 0, 90), ("JBL_biradial", "10", 50, 0, 100),
        ("X08", "12", 0, 0, 70), ("X08", "12", 50, 80, 70), ("AH_X", "12", 50, 0, 60), ("small_a6b3", "12", 50, 0, 100)]
tag = lambda c: f"{c[0]}_w{c[1]}_t{c[2]}_c{c[3]}_p{c[4]}"
def carrier(c):
    n, w, t, cut, p = c; H0 = np.load(OUT/f"parent_{n}.npz")["inner"][::2]; q = WOOF[w]; H, _ = pull(H0, q["S"], q["R"], t/100, cut=cut/100); run, h = PARENTS[n]; pc = load_config(ROOT/"runs"/run/"config.yaml"); d = ROOT/"runs"/("pull_"+tag(c)); d.mkdir(parents=True, exist_ok=True)
    br = yaml.safe_load((ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs/brief_r12p7_a2.yaml").read_text(encoding="utf8")); br["driver"] = dict((pc.brief or {}).get("driver") or {}) or dict(br["driver"]); r0 = float(np.hypot(*H[len(H)//2, 0, :2])); br["driver"] = dict(br["driver"], exit_radius_mm=r0 if abs(r0-float(br["driver"].get("exit_radius_mm") or r0)) > .02 else float(br["driver"].get("exit_radius_mm") or r0)); br["driver"].setdefault("exit_angle_deg", 2.0)
    (d/"brief.yaml").write_text(yaml.safe_dump(br, sort_keys=False)); rec = SurfaceRecord(inner=H, arc_length_mm=np.zeros(H.shape[:2]), route="pull_up", meta={"edit": tag(c)}); ang = float(br["driver"]["exit_angle_deg"] or 2.0); s = rb.spec_from_record(rec, wall_thickness_mm=3., source_auto_angle_deg=ang, row_span="half")
    y = yaml.safe_load((ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/configs/X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); y.update(name="pull_"+tag(c), brief_file="brief.yaml", description="Pulled-up lower mouth edge; "+tag(c), generator=dict(s, seed_policy="explicit"), seed_params={}, bounds={}); y["mesh"]["quadrants"] = "14"; (d/"config.yaml").write_text(yaml.safe_dump(y, sort_keys=False))
    cfg = load_config(d/"config.yaml"); des = DesignSpace.from_config(cfg).seed; h2 = des.hash(); dd = d/"designs"/h2; dd.mkdir(parents=True, exist_ok=True)
    if not (dd/"design.json").exists(): (dd/"design.json").write_text(json.dumps(dict(design_hash=h2, params=des.params, family=des.family)))
    return d, h2, des, cfg
def go(c, solve):
    d, h, des, cfg = carrier(c); mf = d/"horn_full.json"
    if not mf.exists(): m = ss._horn_full_from_design(des, cfg, d, 8., ss.F_MAX_HZ); mf.write_text(json.dumps(str(m)))
    mesh = Path(json.loads(mf.read_text())); ax = pair._mesh_axis(mesh); w = c[1]; yc = ss.BOXES[BOX[w]]["driver_y_m"]*1e3; pose = dict(dx_mm=0., dy_mm=yc+WOOF[w]["S"], dz_mm=float(c[4])-ax["local_max_z_mm"], layout="freestanding")
    sel = S.select_assembly((d, h), box=BOX[w], model="half", pose_request=pose, horn_mesh=mesh); res = S.run_installed_session(sel, out_dir=CASES/f"pull_{tag(c)}", source=(d, h), mode="auto" if solve else "build", grid="full", horn_epw=8., authorized_by="owner-chat-2026-12-16T0057" if solve else None)
    r1 = pair._load_r1_checks(); sf = r1._horn_surface; r1._horn_surface = lambda record, case_dir=None: sf(dict(record, horn_mesh_path=str(mesh)), None)
    r = pair._case_report(r1, res, BOX[w]); g = lambda k: r[k].get("min_distance_mm") or r[k].get("surface_min_z_mm"); print(tag(c), res.get("status"), "dofs", r["dofs"], "box", g("horn_cabinet_10mm"), "cone", g("cone_sweep_30mm"), "frame", g("frame_30mm"), "pose", r["pose_clearance_status"], "exit", (r["driver_exit"] or {}).get("radius_mm"), "s", r["seconds"], flush=True)
if __name__ == "__main__":
    solve = "--solve" in sys.argv; sub = [a for a in sys.argv[1:] if a[0] != "-"]
    for c in LIST:
        if sub and not any(s in tag(c) for s in sub): continue
        try: go(c, solve)
        except BaseException as e: print(tag(c), "FAILED", type(e).__name__, str(e)[:400], flush=True)
