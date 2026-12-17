"""HF-hold search (owner 2026-12-16 18:43: fix the high-frequency narrowing). The lean horn law with the throat rate and corner shape free, started from P3.
P3 (2376a1d5e4c5) holds H 83 +-3 deg to 7.5 kHz and 75 at 12.6; P1 and everything built on it drops to 56-65. Same formula; P3 has a slower throat rate k (2.65, was locked at 3.26),
a wider 45 degree wall (31.9 against 24.4), a squarer-to-oval mouth exponent 3.3 and no added throat. Each 25-30 mm of added throat costs about 6 deg at 12.6 kHz, so throat starts at 0.
Lower edge as in p3_saddle (pull radius 146.5, onset .55). Research only, run via hf21.py. 5 mm wall, then 4, then 3: the thickest that does not fold.
Version c of hf_family_b.py: same inside shape, knobs and limits; only the wall rule differs (a 3 mm wall that still folds is kept and counted).
Version d: one more knob, g_r_delay_v, slows or speeds the top/bottom expansion alone (delay_v.py); 0 = version c."""
import hashlib, sys; from functools import lru_cache; from pathlib import Path; import numpy as np
import delay_v as DV, proven_family as pf, wide_family_d as WF; from pull_up import half, pull; from hornlab_search.design.generators import family_registry, record_body as rb
from hornlab_search.design.generators.registry import GeneratorError; from hornlab_search.geometry.record import SurfaceRecord; from hornlab_search.mesh.grid_build import folded_cells
KIND = "nest_hf_21d_v1"; S0 = 12.7/18
P3 = dict(w=389.8238448163*S0, h=259.2214616184*S0, a_h=35.3818413062, a_v=23.266660046, a_d=31.8614436497-23.266660046, flare_h=.7514686698, flare_v=.7514686698, k=2.645066672, q=2.0770851625, n=3.3132453001, open=2., throat=0., delay_v=0.)
FIX = dict(rad=.3962339636, tmax=.9453533071, bend=.0002388511)
BOX = {"g_r_w": (220., 450.), "g_r_h": (140., 260.), "g_r_a_h": (24., 54.), "g_r_a_v": (12., 36.), "g_r_a_d": (-8., 20.), "g_r_flare_h": (.50, .93), "g_r_flare_v": (.50, .95), "g_r_k": (1., 5.), "g_r_q": (1., 4.5), "g_r_n": (2.4, 8.), "g_r_open": (-30., 24.), "g_r_throat": (0., 40.), "g_r_delay_v": DV.BOX}
STARTS = {"p3_60": (BOX, [P3[k[4:]] for k in BOX]), "p3_50": (BOX, [P3[k[4:]] for k in BOX])}
DIGEST = hashlib.sha256((Path(__file__).read_bytes()+WF.DIGEST.encode()+Path(DV.__file__).read_bytes()).replace(b"\r\n", b"\n")).hexdigest()
def quarter(k):
    p = {n[4:]: v for n, v in k.items()}; ph = np.linspace(0, np.pi/2, pf.NPHI); c, s = np.cos(ph), np.sin(ph); E = p["n"]; dims = ((2*c/p["w"])**E+(2*s/p["h"])**E)**(-1/E); at = lambda h, d, v: h*c**2+v*s**2+(d-(h+v)/2)*4*c**2*s**2
    a = at(p["a_h"], p["a_v"]+p["a_d"], p["a_v"]); m = at(p["flare_h"], (p["flare_h"]+p["flare_v"])/2, p["flare_v"]); A = pf.DRV-p["open"]; x = min(1., abs(A)/12.); I = np.zeros((pf.NPHI, pf.NS, 3))
    def row(i, A, x, n=pf.NS): return pf.meridian(dict(type="R-OSSE", R=dims[i], r0=pf.R0, a=a[i], a0=pf.DRV-A*c[i]**4, k=p["k"], q=p["q"], m=m[i], r=FIX["rad"], b=FIX["bend"], tmax=FIX["tmax"]), n, (8*S0*(1-x), 42*S0-(42*S0-24.)*x), x)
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
    try: h = pull(half(quarter(dict(items))), 220., 146.5, 1., u0=.55)[0]
    except (ValueError, ArithmeticError, IndexError) as e: raise GeneratorError(str(e)[:160]) from e
    if not np.allclose(np.linalg.norm(h[:, 0, :2], axis=1), 12.7) or not np.allclose(h[:, 0, 2], 0): raise GeneratorError("driver ring changed")
    h.setflags(write=False); return h
def is_family_spec(s): return isinstance(s, dict) and (s.get("rows") or {}).get("type") == KIND
def validate_grid_params(b):
    if b["rows"].get("implementation_sha256") != DIGEST or b["rows"].get("schema") not in STARTS or set(b["knobs"]) != set(BOX): raise GeneratorError("HF nest identity or knobs mismatch")
def resolve_grid(b, brief):
    validate_grid_params(b); h = surface(b["rows"]["schema"], tuple(sorted(b["knobs"].items()))); err = None
    for t in [w for w in WF.WALLS if w <= float(b.get("wall_thickness_mm", 5.))]:
        try: o = rb.resolve_grid(rb.spec_from_record(SurfaceRecord(inner=h, arc_length_mm=np.zeros(h.shape[:2]), route="pull_up", meta={}), wall_thickness_mm=t, source_auto_angle_deg=2., row_span="half"), brief)
        except GeneratorError as e: err = e; continue
        nf = int(folded_cells(h, o["outer_points"]))
        if not nf or t == WF.WALLS[-1]: break  # owner 2026-12-16: a fold behind the lip moves the score by about 0.02, so the 3 mm wall is accepted and logged, never refused
        err = GeneratorError(f"{t:g} mm outer wall folds")
    else: raise err
    a = np.vstack([h, o["outer_points"]]); o["meta"].update(mouth_w_mm=float(2*a[..., 0].max()), mouth_h_mm=float(np.ptp(a[..., 1])), x_span_mm=float(np.ptp(a[..., 2])), implementation_sha256=DIGEST, rows_type=KIND, throat_radius_mm=12.7, knobs=b["knobs"], wall_thickness_mm=t, wall_policy="5-4-3, fold at 3 logged", outer_folded_cells_final=nf, wall_fallback=t != WF.WALLS[0]); return o
def design_params(spec, knobs, brief): b = dict(spec, knobs=dict(knobs), rows=dict(spec["rows"], implementation_sha256=DIGEST)); resolve_grid(b, brief); return {"grid": b}
def validate_search_config(spec, seed, bounds, brief):
    if set(bounds) != set(BOX) or any(bounds[k].lo < lo or bounds[k].hi > hi for k, (lo, hi) in BOX.items()): raise GeneratorError("outside HF nest domain")
    design_params(spec, seed, brief)
def register():
    old = family_registry._added; me = sys.modules[__name__]
    if me not in old(): family_registry._added = lambda: old()+(me,)
