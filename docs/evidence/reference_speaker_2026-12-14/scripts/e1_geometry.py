"""R4 / E1 explicit geometry for Engineering (CPU, no meshing, no shared-code edits).
Parent: 7432736f593c (osse_rollback, runs/optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo), its own config.yaml and brief (36 mm / 2 deg exit).
Arrays come from the production generator `grid.rows_grid_points` (the mesher's own route):
  Q    : the parent's quarter record (span quarter, n_phi 25, n_s 40) - the stored solve's geometry.
  N    : neutral half span (span half, n_phi 49, phi -90..+90 about +x, plane yz, quadrants '14'), D = 0.
  E1_D : the same half span with the lower-lip wrap reduced per azimuth:
         wrap(phi) = wrap0 - D * max(0, -sin phi)^3   (phi < 0 is the LOWER half; C2 at phi = 0; upper half untouched)
         realised by substituting grid._rows_osse_rollback_marches IN THIS PROCESS ONLY, one meridian per call with its own wrap_deg;
         every other knob, sample count and resampling step is the generator's own.
Frame (generator local, mm): z axial, throat plane z = 0, +z toward the listener; x lateral (+x = H axis, phi = 0); y vertical (+y up, phi = +90).
Install pose: the installed builder applies its translation (7432 nominal (0, 508.184, -211.127), R1 pose offset (0, -103, +80)).
Outer surface: grid.grid_outer_points(inner, wall_thickness_mm = 3.0), the mesher's own offset."""
import hashlib, json, math, os, sys, numpy as np; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); OUT = Path(__file__).resolve().parents[1]/os.environ.get("E1_OUT", "geometry_e1"); OUT.mkdir(exist_ok=True)
from hornlab_search.config import load_config; from hornlab_search.design.generators import grid
import os
RUN = ROOT/os.environ.get("E1_RUN", "runs/optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo"); H = os.environ.get("E1_HASH", "7432736f593c")
cfg = load_config(RUN/"config.yaml"); brief = cfg.brief; P = json.loads((RUN/"designs"/H/"design.json").read_text())["params"]["grid"]
knobs = P["knobs"]; spec0 = {k: v for k, v in P.items() if k != "knobs"}
ORIG = grid._rows_osse_rollback_marches
def build(span, n_phi, D=0.0, dav=0.0, beak_v=0.0):
    """D: lower wrap reduction (deg). dav: lower-half V coverage change (deg, a_v + dav*w). beak_v: lower-half axial V lip offset (mm, + forward)."""
    spec = dict(spec0, span=span, n_phi=n_phi)
    def patched(ok, phis, r0, a0):
        out = []
        for phi in phis:
            w = max(0.0, -math.sin(float(phi))) ** 3                    # lower-half weight, C2 at phi = 0
            ok2 = dict(ok, wrap_deg=ok["wrap_deg"] - D * w, a_v_deg=ok["a_v_deg"] + dav * w)
            if beak_v and w > 0: ok2["_shape"] = dict(ok.get("_shape") or {}, beak_v_mm=beak_v * w / max(math.sin(float(phi)) ** 2, 1e-12), beak_start=0.7)
            out += ORIG(ok2, [phi], r0, a0)
        return out
    grid._rows_osse_rollback_marches = patched if (D or dav or beak_v) else ORIG
    try: inner, meta = grid.rows_grid_points(spec, knobs, brief)
    finally: grid._rows_osse_rollback_marches = ORIG
    inner = np.asarray(inner, float); return inner, np.asarray(grid.grid_outer_points(inner, 3.0, half=(span == "half")), float)
def digest(a): return hashlib.sha256(np.ascontiguousarray(a, dtype="<f8").tobytes()).hexdigest()
def seg_self_intersections(c):
    n = 0
    for i in range(len(c)-1):
        for j in range(i+2, len(c)-1):
            p, r, q, s = c[i], c[i+1]-c[i], c[j], c[j+1]-c[j]; den = r[0]*s[1]-r[1]*s[0]
            if abs(den) < 1e-12: continue
            t = ((q-p)[0]*s[1]-(q-p)[1]*s[0])/den; u = ((q-p)[0]*r[1]-(q-p)[1]*r[0])/den
            if 0 < t < 1 and 0 < u < 1: n += 1
    return n
if __name__ == "__main__":
    Q, Qo = build("quarter", 25); N, No = build("half", 49)
    rep = {"parent": H, "run": str(RUN.relative_to(ROOT)), "knobs": knobs, "wrap0_deg": knobs["g_wrap_deg"], "shapes": {"Q": Q.shape, "N": N.shape}}
    iu = np.arange(24, 49); il = np.arange(0, 25)[::-1]                       # N rows 24..48 = phi 0..90; rows 24..0 = phi 0..-90
    rep["oracle_upper_eq_quarter_mm"] = float(np.max(np.abs(N[iu] - Q)))
    mirror = Q * np.array([1, -1, 1]); rep["oracle_lower_eq_mirror_mm"] = float(np.max(np.abs(N[il] - mirror)))
    res = {"N": (N, No)}
    for D in (40.0, 80.0, 120.0):
        E, Eo = build("half", 49, D); res[f"E1_D{int(D)}"] = (E, Eo)
        rep[f"E1_D{int(D)}_upper_eq_neutral_mm"] = float(np.max(np.abs(E[iu] - N[iu])))
    E0, _ = build("half", 49, 1e-12); rep["E1_D0_eq_neutral_mm"] = float(np.max(np.abs(E0 - N)))
    for name, kw in (("F_dav-5", dict(dav=-5.0)), ("F_dav+5", dict(dav=5.0)), ("T_beakv-15", dict(beak_v=-15.0)), ("T_beakv+15", dict(beak_v=15.0))):
        try:
            E, Eo = build("half", 49, **kw); res[name] = (E, Eo); rep[f"{name}_upper_eq_neutral_mm"] = float(np.max(np.abs(E[iu] - N[iu])))
        except Exception as e: rep[name] = f"REFUSED by generator: {e}"
    for k, (A, Ao) in res.items():
        y = A[..., 1]; z = A[..., 2]; lo = A[0]                                  # row 0 = phi -90 (lower V meridian)
        rc = np.c_[lo[:, 2], np.hypot(lo[:, 0], lo[:, 1])]
        rep[k] = {"digest_inner": digest(A), "digest_outer": digest(Ao), "inner_y_min": float(y.min()), "outer_y_min": float(Ao[..., 1].min()),
                  "outer_y_max": float(Ao[..., 1].max()), "outer_x_max": float(Ao[..., 0].max()), "z_max_inner": float(z.max()), "z_min_outer": float(Ao[..., 2].min()),
                  "lower_lip_apex_z": float(lo[np.argmin(lo[:, 1]), 2]), "lower_meridian_self_intersections": seg_self_intersections(rc),
                  "min_wall_mm": float(np.min(np.linalg.norm(Ao - A, axis=-1)))}
        np.savez_compressed(OUT/f"{H[:4]}_{k}.npz", inner=A, outer=Ao, phi_deg=np.linspace(-90, 90, 49), frame="z axial (throat z=0, +z forward), x lateral (+x phi 0), y up (+y phi +90); mm",
                            construction="see scripts/e1_geometry.py docstring", wall_thickness_mm=3.0)
    rep["wrap_by_phi_D80"] = {f"{p:.2f}": round(knobs["g_wrap_deg"] - 80 * max(0, -math.sin(math.radians(p)))**3, 3) for p in np.linspace(-90, 0, 9)}
    json.dump(rep, open(OUT/"geometry_report.json", "w"), indent=1, default=str); print(json.dumps(rep, indent=1, default=str)[:4000])
