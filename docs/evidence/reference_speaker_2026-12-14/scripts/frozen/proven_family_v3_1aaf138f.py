"""rosse_lean_v3 (v1 made N01-N10, v2 N11-N14; both in frozen/). v3: the pinch starts at the driver face, with no straight piece, and a longer throat stretches the pinch itself (ATH / AudioHorn style). Since v2 the pinch fades out along the wall, so the ridge is gone at the side edges and the sides stay back; the owner front edge leaves the sides where they are.
rosse_lean (research module, registered in-process only): the proven wide horn 088231143735 (FAV-010 line, ATH R-OSSE walls) with ten knobs, each chosen because 1,873 solved horns of this family show what it does (knob_value.py), or because it adds a control the family lacks.
All knobs are real 1-inch mm / deg; `scale` builds the 36 mm enlargement. At the seed values it is the proven horn itself.
 w        mouth width          -> horizontal near the crossover (widens toward the woofer)
 h        mouth height         -> vertical low limit, woofer spacing
 a_h      side wall angle      -> horizontal, midband and top
 a_v      top/bottom angle     -> vertical, midband and top (moves the 45 deg wall with it)
 flare_h  where the side flare starts (0.70 early .. 0.86 late)  -> midrange narrowing, horizontal
 flare_v  where the top/bottom flare starts                      -> vertical at 2 kHz
 q        flare shape          -> loading, top octave
 waist    narrowest side half-width, 12.7 = no pinch             -> top octave width (the BLD pinch: the R-OSSE start angle varies as cos^4 round the axis; strength solved for this width; fades smoothly to the plain wall at 90 % of the depth)
 throat   extra throat length: stretches the throat curve, spread over the first 80 mm                              -> loading near the crossover
 front    0 = natural front edge (corners reach 43 mm past the top), 1 = owner's front edge: sides stay back as they are (about 31 mm behind the top), corners come back to a smooth line between them
Locked, because they did next to nothing or follow another knob: mouth squareness 4.83, cut-off 0.977, throat rate k 3.26, lip radii."""
from __future__ import annotations
import copy, hashlib, math, sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from hornlab_search.design.generators.registry import GeneratorError
KIND, SCHEMA = "rosse_lean_v3", "rosse-lean-v3"; S0 = 12.7/18
P = ("w", "h", "a_h", "a_v", "flare_h", "flare_v", "q", "waist", "throat", "front"); KNOBS = tuple("g_r_"+p for p in P)
SEED = dict(w=455.9975214405*S0, h=298.4342451776*S0, a_h=37.3252288036, a_v=25.5646161254, flare_h=.7763579893, flare_v=.8099779152, q=2.1733659288, waist=12.7, throat=0., front=0.)
BOX = dict(w=(230., 450.), h=(150., 230.), a_h=(33., 46.), a_v=(20., 34.), flare_h=(.70, .86), flare_v=(.70, .89), q=(1.9, 2.9), waist=(6., 12.7), throat=(0., 45.), front=(0., 1.))
FIX = dict(exponent=4.8257936083, k=3.2562912869, tmax=.9770332426, rad_h=.406654128, rad_v=.3152119435, d_off=24.4019104794-25.5646161254, bend=.0002388511); R0, DRV, WALL, NPHI, NS = 12.7, 2., 3., 49, 97
LEAD = 14.
S5 = lambda t: (lambda q: q**3*(10+q*(6*q-15)))(np.clip(t, 0, 1))
def meridian(cfg, n, collar, mix=0.):
    from hornlab_mesher.profile_formulas import calculate_rosse, profile_points; from scipy.optimize import brentq
    t = cfg["R"]; cfg = dict(cfg); f = lambda R: calculate_rosse(cfg["tmax"], 0, {**cfg, "R": R})[1]-t
    try: cfg["R"] = brentq(f, (t+cfg["r0"])/2, 2*t, xtol=1e-10); z, r = profile_points(cfg, n).T
    except Exception as e: raise GeneratorError(f"wall law has no solution here: {str(e)[:80]}") from e
    z, r = np.asarray(z, float), np.asarray(r, float); c = cfg["r0"]+math.tan(math.radians(DRV))*z; return z, np.where(z <= collar[1], c+((1-mix)*S5((z-collar[0])/(collar[1]-collar[0]))+mix)*(r-c), r)
@lru_cache(maxsize=64)
def _inner(key):
    p = dict(zip(P, key)); ph = np.linspace(0, np.pi/2, NPHI); c, s = np.cos(ph), np.sin(ph); E = FIX["exponent"]; dims = ((2*c/p["w"])**E+(2*s/p["h"])**E)**(-1/E); at = lambda h, d, v: h*c**2+v*s**2+(d-(h+v)/2)*4*c**2*s**2
    r0 = R0; a = at(p["a_h"], p["a_v"]+FIX["d_off"], p["a_v"]); m = at(p["flare_h"], (p["flare_h"]+p["flare_v"])/2, p["flare_v"]); rr = at(FIX["rad_h"], (FIX["rad_h"]+FIX["rad_v"])/2, FIX["rad_v"])
    def line(i, A, n=NS): x = min(1., A/12.); return meridian(dict(type="R-OSSE", R=dims[i], r0=r0, a=a[i], a0=DRV-A*c[i]**4, k=FIX["k"], q=p["q"], m=m[i], r=rr[i], b=FIX["bend"], tmax=FIX["tmax"]), n, (8*S0*(1-x), 42*S0-(42*S0-24.)*x), x)
    plain = line
    def line(i, A, n=NS):                                                                        # pinch faded along the wall: full at the throat, none from 90 % of the depth
        z, r = plain(i, 0., n)
        if A <= 0: return z, r
        zp, rp = plain(i, A, 4*n); j = int(zp.argmax()); tip = z.max(); fwd = np.arange(len(z)) <= int(z.argmax()); d = np.where(fwd, (r-np.interp(z, zp[:j+1], rp[:j+1]))*(1-S5(z/(.9*tip))), 0.); return z, r-d
    A = 0.
    if p["waist"] < R0-.05:
        f = lambda A: float(line(0, A, 400)[1][:300].min()); lo, hi = 0., 60.
        for _ in range(60):                                                                      # largest start angle the law still solves
            try: ok = f(hi) <= p["waist"]
            except GeneratorError: hi *= .93; continue
            break
        if not ok: raise GeneratorError("waist not reachable with this wall")
        for _ in range(34): q = (lo+hi)/2; lo, hi = (q, hi) if f(q) > p["waist"] else (lo, q)
        A = (lo+hi)/2
    I = np.zeros((NPHI, NS, 3)); L = [line(i, A) for i in range(NPHI)]
    tip = np.array([z.max() for z, _ in L]); goal = tip+(tip[-1]-(tip[-1]-min(tip[0], tip[-1]-LEAD))*c**2-tip)*p["front"]
    for i, (z, r) in enumerate(L):
        if not (np.isfinite(z).all() and np.isfinite(r).all() and r.min() > 0): raise GeneratorError("nonfinite wall")
        j = int(z.argmax())
        if (np.diff(z[:j+1]) <= 0).any(): raise GeneratorError("wall folds back before the lip")
        z = z+(goal[i]-tip[i])*S5(z/tip[i])
        if p["throat"]: x = np.clip(z/80., 0, 1); z = np.where(np.arange(len(z)) <= j, z+p["throat"]*(15*x-10*x**3+3*x**5)/8, z+p["throat"])
        I[i] = np.c_[r*c[i], r*s[i], z]
    I[0, :, 1] = 0.; I[-1, :, 0] = 0.; I.setflags(write=False); return I, A
def inner(p): return _inner(tuple(float(p[k]) for k in P))
def is_family_spec(x): return isinstance(x, dict) and isinstance(x.get("rows"), dict) and x["rows"].get("type") == KIND
def implementation_digest(): return hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
def params_of(b): k = b.get("knobs") or {}; return {p: float(k["g_r_"+p]) for p in P}
def shell(I):
    from hornlab_search.design.generators import lame_shell, sculpted_rosse_family as SF, grid
    try: O, _ = lame_shell.offset_quarter_surface(I, WALL); return O, SF._check_surface(I, O)
    except (ValueError, RuntimeError): O = grid.grid_outer_points(I, WALL, check=False); return O, grid.check_self_approach(I, O, WALL)          # sharp side ridge at a strong pinch: the in-plane offset copes
def build(block, brief):
    from hornlab_search.design.generators import lame_shell, cd_backbone_family as CB, cd_backbone_rows_family as CR, sculpted_rosse_family as SF
    sc = float(block["rows"]["scale"]); p = params_of(block)
    try: I, A = inner(p); I = np.array(I)*sc; O, gap = shell(I)
    except (ValueError, ArithmeticError, RuntimeError) as e: raise GeneratorError(str(e)) from e
    ext = CB._extents(I, O); bad = CR._envelope(ext, brief, "report"); return I, O, dict(family="grid", rows_type=SCHEMA, schema=SCHEMA, construction_label=SCHEMA, implementation_sha256=implementation_digest(), quarter=True, row_span="quarter", source_auto_angle_deg=DRV, wall_thickness_mm=WALL, throat_radius_mm=R0*sc, mouth_w_mm=ext[0], mouth_h_mm=ext[1], x_span_mm=ext[2], L_mm=float(I[..., 2].max()), x_min_mm=float(I[..., 2].min()), x_max_mm=float(I[..., 2].max()), envelope_violations=bad, envelope_ok=not bad, sampled_clearance_mm=float(gap) if np.isscalar(gap) else None, pinch_deg=float(A), size_policy="report_only", notes=["proven R-OSSE wide horn, ten knobs, real 1-inch units"])
def validate_grid_params(b):
    r = b.get("rows") or {}; k = b.get("knobs")
    if r.get("schema") != SCHEMA or r.get("implementation_sha256") != implementation_digest(): raise GeneratorError("rosse_lean_v1 saved recipe implementation/schema mismatch")
    if not isinstance(k, dict) or set(k) != set(KNOBS): raise GeneratorError("rosse_lean_v1 needs its exact knobs")
def resolve_grid(b, brief): validate_grid_params(b); a, o, m = build(b, brief); return {"inner_points": a, "outer_points": o, "meta": m}
def design_params(spec, knobs, brief):
    b = {k: copy.deepcopy(v) for k, v in spec.items() if k not in ("rows", "knobs")}; b["rows"] = {**copy.deepcopy(spec["rows"]), "schema": SCHEMA, "implementation_sha256": implementation_digest()}; b["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}; resolve_grid(b, brief); return {"grid": b}
def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS): raise GeneratorError("rosse_lean_v1 needs the exact seed and bounds")
    build({**spec, "knobs": seed}, brief)
def register():
    from hornlab_search.design.generators import family_registry as FR; me = sys.modules[__name__]
    if not getattr(FR, "_rosse_lean", None): old = FR._added; FR._added = lambda: old()+(me,); FR._rosse_lean = True
