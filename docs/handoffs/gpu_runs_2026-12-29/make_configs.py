"""Step 1, no GPU: turn horns.npz + plan.json into normal project configs in runs/gpu_batch_2026-12-29/configs/.

    .venv\\Scripts\\python.exe -B docs\\handoffs\\gpu_runs_2026-12-29\\make_configs.py [--check]

--check also runs the size policy, the shape check, the solver mesh and, for complete speakers, the gaps to box and cone. Nothing is solved."""
import json, sys; from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT)); OUT = ROOT / "runs/gpu_batch_2026-12-29/configs"
import numpy as np, yaml
def plan(): return json.loads((HERE / "plan.json").read_text(encoding="utf8"))
def wall(name): return np.load(HERE / "horns.npz")[name].astype(float)
def dense_grid(): f = 12699.21 * 2 ** (-np.arange(0, 51) / 12); return {"freqs_hz": sorted({round(float(x), 2) for x in f if x > 700} | {250., 400., 560., 900.})}
def build(name, h, dense=False):
    """Write the config of one horn and return its path. Wrapped horns: same block as wrap051. fa_ horns: same block as ff_w29."""
    OUT.mkdir(parents=True, exist_ok=True); P = np.round(wall(name), 6); tag = name + ("_dense" if dense else "")
    if h["kind"] == "wrapped":
        from hornlab_search.design.generators import record_body as rb; from hornlab_search.geometry.record import SurfaceRecord
        C = ROOT / "docs/evidence/crowex_1in_loading_2026-12-14/configs"; P[0, :, 0] = P[-1, :, 0] = 0.; (OUT / "wr_brief.yaml").write_text((C / "brief_r12p7_a2.yaml").read_text(encoding="utf8"), encoding="utf8")
        sp = rb.spec_from_record(SurfaceRecord(inner=P, arc_length_mm=np.zeros(P.shape[:2]), route="wall map", meta={"edit": name}), wall_thickness_mm=3., source_auto_angle_deg=2.0, row_span="half")
        y = yaml.safe_load((C / "X08_kv1_ah39p6_av25_L190.yaml").read_text(encoding="utf8")); y.update(brief_file="wr_brief.yaml", generator=dict(sp, seed_policy="explicit"), seed_params={}, bounds={}); y["mesh"]["quadrants"] = "14"
    else:
        from hornlab_search.config import load_config; from hornlab_search.design.generators import family_registry
        old = ROOT / "docs/evidence/spline_handles_2026-12-26/configs/h15_fav13.yaml"; y = yaml.safe_load(old.read_text(encoding="utf8")); rows = y["generator"]["rows"]; R = next(f for f in family_registry.mesh_build_families() if f.is_family_spec(y["generator"]))
        sp = R.spec_from_points(P, host_id=f"gpu_runs_2026-12-29/{name}", wall_thickness_mm=y["generator"]["wall_thickness_mm"], source_auto_angle_deg=rows["source_auto_angle_deg"], outer_offset="grid", knots=rows["knots"]); half = {k: (y["bounds"][k]["hi"] - y["bounds"][k]["lo"]) / 2 for k in R.KNOBS}
        y.update(generator=sp, seed_params={k: 0. for k in R.KNOBS}, bounds={k: {"lo": -v, "hi": v} for k, v in half.items()})
    y.update(name=tag, description="docs/handoffs/gpu_runs_2026-12-29: " + h["why"])
    if dense: y["solve"]["screen_grid"] = dense_grid(); y["mesh"]["epw"] = max(6.0, float(y["mesh"]["epw"]))
    p = OUT / f"{tag}.yaml"; p.write_text(json.dumps(y), encoding="utf8"); return p
def gaps(P, S, pose):
    """mm to the box, mm in front of the cone (limits 11.5 and 31.5). Same formula as December's speaker_loop.position, without its 5 mm steps."""
    sys.path.insert(0, str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts")); from pull_fit import dense; from hornlab_search.design.generators import grid
    b = dict(w=300, h=470, d=320, y=94., r=130.5); Q = np.vstack([dense(P), dense(grid.grid_outer_points(P, 3., half=True))]); Q = Q + [0, b["y"] + S, pose - Q[:, 2].max()]; d = np.maximum(np.c_[abs(Q[:, 0]) - b["w"] / 2, abs(Q[:, 1]) - b["h"] / 2, np.maximum(Q[:, 2], -b["d"] - Q[:, 2])], 0); rr = np.hypot(Q[:, 0], Q[:, 1] - b["y"])
    return float(np.sqrt((d ** 2).sum(1)).min()), float(Q[rr <= b["r"], 2].min())
def check_one(n):
    import contextlib, io; h = plan()["horns"][n]; P = OUT / (n + ("_dense" if h.get("dense") else "") + ".yaml")
    try:
        from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; from hornlab_search.search.campaign_size_policy import require_new_campaign; import hornlab_search.mesh.build as mb; from tools.horn_sections import check as shape
        with contextlib.redirect_stdout(io.StringIO()):
            cfg = load_config(P); require_new_campaign(cfg, exception=None); d = DesignSpace.from_config(cfg).seed; r = mb.build_mesh(d, mb.MeshSpec(epw=6., f_max_hz=12699.21, quadrants=str(cfg.raw["mesh"]["quadrants"]), max_triangles=300000), cfg, OUT.parent / "mesh_check" / n, mode="screen"); w = shape(wall(n))["warnings"]
        ok = not w and r.n_triangles / 2 <= cfg.raw["mesh"]["dof_cap_screen"]; return n, ok, f"size policy ok, {r.n_triangles} triangles, about {r.n_triangles // 2} unknowns (cap {cfg.raw['mesh']['dof_cap_screen']}), shape: {w or 'no warning'}"
    except Exception as e: return n, False, "FAILED " + repr(e)[:300]
def main(check):
    from concurrent.futures import ProcessPoolExecutor
    pl, bad = plan(), []
    for n, h in pl["horns"].items(): build(n, h); h.get("dense") and build(n, h, True)
    print(len(pl["horns"]), "horns written to", OUT.relative_to(ROOT))
    if check:
        with ProcessPoolExecutor(4) as ex:
            for n, ok, t in ex.map(check_one, pl["horns"]): print(f"{n}: {t}", flush=True); bad += [] if ok else [n]
    for n, s in pl["speakers"].items():
        g, c = gaps(wall(s["horn"]), s["S"], s["pose"]); ok = g >= 11.5 and c >= 31.5; print(f"{n}: {g:.1f} mm to the box, {c:.1f} mm in front of the cone", "ok" if ok else "NOT LEGAL"); bad += [] if ok else [n]
    print("ALL OK" if not bad else f"PROBLEMS: {bad}"); return 1 if bad else 0
if __name__ == "__main__": sys.exit(main("--check" in sys.argv))
