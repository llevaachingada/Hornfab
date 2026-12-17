"""Wide-box woofer-nesting searches (owner 2026-12-16 18:01: the paired boxes pinned; give the optimizer room). Local research only, run via wide21.py.
lean_*: the proven wide horn, ten knobs. g_r_open replaces waist: wall angle at the driver on the sides, deg. Negative = pinch, 2 = driver angle, positive = opens faster than the driver. It fades out along the wall like the v3 pinch.
        g_r_a_d = 45 degree wall angle relative to the mean of side and top (the corner control). Lower edge pulled up round the 10-inch at 220 mm, as in pair_family.
x08_* : Crowe-X X08, nine knobs, lower-lip law fixed per arm as in pair_family.
Version c of wide_family_b.py: same inside shape, knobs and limits; only the wall rule differs (a 3 mm wall that still folds is kept and counted), and the LEAN q lower limit is 1.0 (was 1.4; searches pressed on it).
Version d: one more knob, g_r_delay_v, slows or speeds the top/bottom expansion alone (delay_v.py); 0 = version c."""
import hashlib, math, sys; from functools import lru_cache; from pathlib import Path; import numpy as np
import delay_v as DV, proven_family as pf, pair_family as base; from pull_up import half, pull; from hornlab_search.design.generators import family_registry, record_body as rb, grid
from hornlab_search.design.generators.registry import GeneratorError; from hornlab_search.geometry.record import SurfaceRecord; from hornlab_search.mesh.grid_build import folded_cells
KIND = "nest_wide_21d_v1"
LEAN = {"g_r_w": (220., 460.), "g_r_h": (135., 270.), "g_r_a_h": (22., 56.), "g_r_a_v": (14., 42.), "g_r_a_d": (-24., 12.), "g_r_flare_h": (.50, .93), "g_r_flare_v": (.55, .95), "g_r_q": (1., 4.5), "g_r_open": (-34., 24.), "g_r_throat": (0., 60.), "g_r_delay_v": DV.BOX}
XBOX = {"g_L_mm": (125., 235.), "g_a_h_deg": (30., 50.), "g_a_v_deg": (15., 38.), "g_k_v": (.6, 2.6), "g_sf_amt": (.02, .55), "g_sf_ab": (.5, 1.2), "g_r_lip_mm": (9., 30.), "g_wrap_deg": (90., 178.), "g_r_throat": (0., 45.)}
_P = pf.SEED; _x = base.e1.knobs
STARTS = {"lean_open": (LEAN, [_P["w"], 176., 42., 26.8, pf.FIX["d_off"], _P["flare_h"], _P["flare_v"], _P["q"], 2., 22., 0.]),
          "lean_waist": (LEAN, [_P["w"], 190., 32.3, 25.6, pf.FIX["d_off"], _P["flare_h"], _P["flare_v"], _P["q"], -20., 25., 0.]),
          "x08_e1": (XBOX, [190., 39.6, 25., 1., _x["g_sf_amt"], _x["g_sf_ab"], _x["g_r_lip_mm"], _x["g_wrap_deg"], 4.]),
          "x08_d60": (XBOX, [165., 39.6, 25., 1., _x["g_sf_amt"], _x["g_sf_ab"], _x["g_r_lip_mm"], _x["g_wrap_deg"], 14.])}
DIGEST = hashlib.sha256((Path(__file__).read_bytes()+base.DIGEST.encode()+Path(DV.__file__).read_bytes()).replace(b"\r\n", b"\n")).hexdigest()
def lean(k):
    p = {n[4:]: v for n, v in k.items()}; F = pf.FIX; ph = np.linspace(0, np.pi/2, pf.NPHI); c, s = np.cos(ph), np.sin(ph); E = F["exponent"]; dims = ((2*c/p["w"])**E+(2*s/p["h"])**E)**(-1/E); at = lambda h, d, v: h*c**2+v*s**2+(d-(h+v)/2)*4*c**2*s**2
    # parent diagonal = a_v + d_off; keep that at the start and let a_d move it
    a = at(p["a_h"], p["a_v"]+p["a_d"], p["a_v"]); m = at(p["flare_h"], (p["flare_h"]+p["flare_v"])/2, p["flare_v"]); rr = at(F["rad_h"], (F["rad_h"]+F["rad_v"])/2, F["rad_v"]); A = pf.DRV-p["open"]; S0 = pf.S0; x = min(1., abs(A)/12.)
    def row(i, A, x, n=pf.NS): return pf.meridian(dict(type="R-OSSE", R=dims[i], r0=pf.R0, a=a[i], a0=pf.DRV-A*c[i]**4, k=F["k"], q=p["q"], m=m[i], r=rr[i], b=F["bend"], tmax=F["tmax"]), n, (8*S0*(1-x), 42*S0-(42*S0-24.)*x), x)
    I = np.zeros((pf.NPHI, pf.NS, 3))
    for i in range(pf.NPHI):
        z, r = row(i, 0., 0.)
        if abs(A) > 1e-9:
            zp, rp = row(i, A, x, 4*pf.NS); j = int(zp.argmax()); tip = z.max(); fwd = np.arange(len(z)) <= int(z.argmax()); r = r-np.where(fwd, (r-np.interp(z, zp[:j+1], rp[:j+1]))*(1-pf.S5(z/(.9*tip))), 0.)
        j = int(z.argmax())
        if not (np.isfinite(z).all() and np.isfinite(r).all() and r.min() > 3.): raise GeneratorError("throat closes or wall is not finite")
        if (np.diff(z[:j+1]) <= 0).any(): raise GeneratorError("wall folds back before the lip")
        u = np.clip(z/80., 0, 1); z = np.where(np.arange(len(z)) <= j, z+p["throat"]*(15*u-10*u**3+3*u**5)/8, z+p["throat"]); I[i] = np.c_[r*c[i], r*s[i], z]
    I = DV.apply(I, p["delay_v"]); I[0, :, 1] = 0.; I[-1, :, 0] = 0.; return I
@lru_cache(maxsize=8)
def surface(arm, items):
    k = dict(items)
    try: h = pull(half(lean(k)), 220., 142.5, 1., u0=.40, sm=3.)[0] if arm.startswith("lean") else base.xbody(k, arm)
    except (ValueError, ArithmeticError, IndexError) as e: raise GeneratorError(str(e)[:160]) from e
    if not np.allclose(np.linalg.norm(h[:, 0, :2], axis=1), 12.7) or not np.allclose(h[:, 0, 2], 0): raise GeneratorError("driver ring changed")
    h.setflags(write=False); return h
def is_family_spec(s): return isinstance(s, dict) and (s.get("rows") or {}).get("type") == KIND
def validate_grid_params(b):
    r = b["rows"]
    if r.get("implementation_sha256") != DIGEST or r.get("schema") not in STARTS: raise GeneratorError("wide nest identity mismatch")
    if set(b["knobs"]) != set(STARTS[r["schema"]][0]): raise GeneratorError("wrong wide-nest knobs")
WALLS = (5., 4., 3.)                                        # owner mesh policy 2026-12-16 20:59: thickest of these that does not fold. Interior never changes.
def resolve_grid(b, brief):
    validate_grid_params(b); h = surface(b["rows"]["schema"], tuple(sorted(b["knobs"].items()))); err = None
    for t in [w for w in WALLS if w <= float(b.get("wall_thickness_mm", 5.))]:
        try: o = rb.resolve_grid(rb.spec_from_record(SurfaceRecord(inner=h, arc_length_mm=np.zeros(h.shape[:2]), route="pull_up", meta={}), wall_thickness_mm=t, source_auto_angle_deg=2., row_span="half"), brief)
        except GeneratorError as e: err = e; continue
        nf = int(folded_cells(h, o["outer_points"]))
        if not nf or t == WALLS[-1]: break  # owner 2026-12-16: a fold behind the lip moves the score by about 0.02, so the 3 mm wall is accepted and logged, never refused
        err = GeneratorError(f"{t:g} mm outer wall folds")
    else: raise err
    a = np.vstack([h, o["outer_points"]])
    o["meta"].update(mouth_w_mm=float(2*a[..., 0].max()), mouth_h_mm=float(np.ptp(a[..., 1])), x_span_mm=float(np.ptp(a[..., 2])), implementation_sha256=DIGEST, rows_type=KIND, throat_radius_mm=12.7, knobs=b["knobs"], wall_thickness_mm=t, wall_policy="5-4-3, fold at 3 logged", outer_folded_cells_final=nf, wall_fallback=t != WALLS[0]); return o
def design_params(spec, knobs, brief): b = dict(spec, knobs=dict(knobs), rows=dict(spec["rows"], implementation_sha256=DIGEST)); resolve_grid(b, brief); return {"grid": b}
def validate_search_config(spec, seed, bounds, brief):
    box = STARTS[spec["rows"]["schema"]][0]
    if set(bounds) != set(box) or any(bounds[k].lo < lo or bounds[k].hi > hi for k, (lo, hi) in box.items()): raise GeneratorError("outside wide-nest domain")
    design_params(spec, seed, brief)
def register():
    old = family_registry._added; me = sys.modules[__name__]
    if me not in old(): family_registry._added = lambda: old()+(me,)
