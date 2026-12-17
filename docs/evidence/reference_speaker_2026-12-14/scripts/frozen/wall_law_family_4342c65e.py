"""directional_wall_v1 (research module, registered in-process only): a horn wall defined by measurable quantities, so every search knob is one physical property.

Every azimuth row (psi 0 = side wall, 90 = top/bottom) is a wall-ANGLE law theta(s) along the wall, integrated to (z, r):
  1. driver angle -> dip angle over `pinch_in` mm      (dip is inward at the sides, outward at top/bottom; strength is SOLVED so the passage has exactly the asked waist)
  2. dip angle -> coverage angle, never turning faster than turn_h / turn_v        (`blend` 0: even turn, the gentlest way to turn that far in that length; 1: ATH type)
  3. wall at the coverage angle, then curvature grows softly from 0 to 1/lip radius and the lip rolls round to `wrap` (the flare may start while the throat is still opening)
Where the flare starts and how long it takes are SOLVED per row so that the lip reaches exactly the asked front depth and the asked mouth outline. Nothing is added to or taken from a finished wall, so there is no dent, slot or crease.
All knobs are REAL 1-inch mm / deg; `scale` (18/12.7) builds the exact enlargement the solver route needs.

 waist      half-width of the narrowest side-to-side passage        pinch_in  wall length of the inward turn          turn_h / turn_v  fastest turn of the opening wall, deg per mm, sides / top+bottom (ST260-BLD: 1.6 / 1.0)
 a_h a_d a_v coverage wall angle, sides / 45 deg / top+bottom        ridge     deg the side-wall centre opens less than its neighbours (pinch runs on into the mouth)      pow  narrowness of the pinch round the axis
 v_in       early opening angle of top and bottom                   w h       outer mouth size                        depth            how far forward the top and bottom lips reach
 lead       top and bottom reach this much further than the sides   sweep     corners sit this much behind             n                mouth squareness (2 ellipse, 8 rectangle)
 rho_h/_v   lip roll radius sides / top+bottom                      wrap      lip end angle (180 = pointing back)           blend     how the opening turn blends into the mouth: 0 even turn then a straight wall, 1 as in the ATH R-OSSE wall (fastest at the waist, then a long slow opening; ST260-BLD fits at 0.67)
 pre       extra throat length before the pinch, a plain 2 deg passage; `depth` is counted from its end (ATH note: a longer throat loads the driver more and leaves directivity alone)
 wide      0: the laws above. 2.5-5: flat-walled mode for wide mouths; a_d is then unused (the number is how crisp the edge between side and top walls is)
 blend_v   separate blend for top and bottom (-1: same as the sides); 0 keeps them straight, and then the lip may also be thin"""
from __future__ import annotations
import copy, hashlib, math
from functools import lru_cache
from pathlib import Path
import numpy as np
from hornlab_search.design.generators.registry import GeneratorError
KIND, SCHEMA = "directional_wall_v1", "directional-wall-v1"
P = ("waist", "pinch_in", "turn_h", "turn_v", "a_h", "a_d", "a_v", "ridge", "pow", "v_in", "w", "h", "depth", "lead", "sweep", "n", "rho_h", "rho_v", "wrap", "blend", "pre", "wide", "blend_v"); KNOBS = tuple("g_w_"+p for p in P)
BASE = dict(waist=6., pinch_in=12., turn_h=1.5, turn_v=.5, a_h=40., a_d=35., a_v=27.5, ridge=0., pow=4., v_in=15., w=265., h=225., depth=140., lead=18., sweep=14., n=4.5, rho_h=20., rho_v=20., wrap=200., blend=.5, pre=0., wide=0., blend_v=-1.)
R0, DRV, WALL, NPHI, NS = 12.7, 2., 3., 49, 181
_X = np.linspace(0, 1, 2001); _S5 = lambda t: (lambda q: q**3*(10-15*q+6*q*q))(np.clip(t, 0, 1))
_K = _S5(_X/.3)*_S5((1-_X)/.3); _K /= np.trapezoid(_K, _X); _T = np.r_[0, np.cumsum((_K[1:]+_K[:-1])/2*np.diff(_X))]; turn = lambda t: np.interp(np.clip(t, 0, 1), _X, _T)
_Q = _S5(_X/.18)*(1+((_X-.22)/.20)**2)**-1.5*_S5((1-_X)/.25); _Q /= np.trapezoid(_Q, _X); _TA = np.r_[0, np.cumsum((_Q[1:]+_Q[:-1])/2*np.diff(_X))]      # ATH R-OSSE type: turns most at the waist, then eases for a long way
def opening(t, b): return (1-b)*turn(t)+b*np.interp(np.clip(t, 0, 1), _X, _TA)
_KP = float(_K.max())
_A = np.array([[math.cos(2*k*math.radians(p)) for k in range(5)] for p in (0, 22.5, 45, 67.5, 90)])
def even(v, psi): c = np.linalg.solve(_A, np.asarray(v, float)); return sum(c[k]*np.cos(2*k*psi) for k in range(5))
def integrate(th, ds): c, s = np.cos(np.radians(th)), np.sin(np.radians(th)); f = lambda y: np.r_[0, np.cumsum((y[1:]+y[:-1])/2)]*ds; return f(c), f(s)
DS = .2
def throat(dip, cov, pin, op, bl):
    """angle law of parts 1 and 2 on a DS grid"""
    s = np.arange(0, pin+op+DS/2, DS); return s, DRV+(dip-DRV)*turn(s/pin)+(cov-dip)*opening((s-pin)/op, bl)
def laws(p, psi):
    c2, s2 = np.cos(psi)**2, np.sin(psi)**2; h, d, v = p["a_h"], p["a_d"], p["a_v"]
    a = even([h-p["ridge"], h+.37*(d-h), d, d+.63*(v-d), v], psi); hw, hh = p["w"]/2-WALL, p["h"]/2-WALL; n = p["n"]
    R = (np.abs(np.cos(psi)/hw)**n+np.abs(np.sin(psi)/hh)**n)**(-1/n); D = p["depth"]-p["lead"]*_S5(c2)-p["sweep"]*np.sin(2*psi)**2
    if p["wide"] > 0:                                      # wide mouths: flat top, bottom and side walls (a rounded pyramid) and a front edge set by position across the mouth, not by azimuth
        m = p["wide"]; th, tv = math.tan(math.radians(h)), math.tan(math.radians(v)); a = np.degrees(np.arctan((np.abs(np.cos(psi)/th)**m+np.abs(np.sin(psi)/tv)**m)**(-1/m)))-p["ridge"]*np.abs(np.cos(psi))**(2*p["pow"]); x, y = R*np.cos(psi)/hw, R*np.sin(psi)/hh; D = p["depth"]-p["lead"]*x**2-p["sweep"]*(x*y)**2*1.3
    return dict(a=a, R=R, D=D, w=np.abs(np.cos(psi))**p["pow"], v_in=p["v_in"]*s2, rate=p["turn_h"]*c2+p["turn_v"]*s2, rho=p["rho_h"]*c2+p["rho_v"]*s2)
_U = np.linspace(0, 1, 401); _I = np.r_[0, np.cumsum((_S5(_U)[1:]+_S5(_U)[:-1])/2*np.diff(_U))]
def roll(x, rho, Lb):
    """extra wall angle (deg) x mm after the flare starts: curvature rises softly from 0 to 1/rho over Lb, then stays"""
    x = np.maximum(x, 0.); return np.degrees(np.where(x < Lb, Lb*np.interp(x/max(Lb, 1e-6), _U, _I), x-Lb/2)/rho)
def row(p, dip, cov, op, rho, sf, Lb, end, ds=.5, bl=None):
    """one complete wall: throat turn + flare that starts at wall length sf; returns s, theta, z, r"""
    s = np.arange(0, max(sf, 0)+Lb+rho*math.radians(end+60)+ds, ds); th = DRV+(dip-DRV)*turn(s/p["pinch_in"])+(cov-dip)*opening((s-p["pinch_in"])/op, p["blend"] if bl is None else bl)+roll(s-sf, rho, Lb); z, r = integrate(th, ds); return s, th, z, r+R0+p["pre"]*math.tan(math.radians(DRV))
def hit(th, y, a): k = int(np.argmax(th >= a)); q = (a-th[k-1])/(th[k]-th[k-1]); return y[k-1]+q*(y[k]-y[k-1])
LB0 = 16.                                                # shortest allowed flare (mm of wall): a lip is never a corner
def solve_row(p, dip, cov, op, rho, R, D, bl=None):
    """flare start sf and flare length Lb so that the outermost point is at R and the furthest-forward point at D. All (sf, Lb) pairs that reach R form one curve, deepest at the shortest flare;
    D is limited softly to what that curve can reach, so a depth that does not fit the mouth size and wall angle gives the nearest horn that does, not a refusal."""
    def f(sf, Lb): s, th, z, r = row(p, dip, cov, op, rho, sf, Lb, 181., bl=bl); return hit(th, z, 90.), hit(th, r, 180.)
    def start(Lb, x):                                     # sf that reaches R for this flare length (monotone, secant)
        x0, e0 = x, f(x, Lb)[1]-R; x1 = x0-e0/max(math.sin(math.radians(cov)), .2); d = 0.
        for _ in range(25):
            d, e1 = f(x1, Lb); e1 -= R
            if abs(e1) < .004: break
            x0, e0, x1 = x1, e1, x1-e1*(x1-x0)/(e1-e0) if abs(e1-e0) > 1e-9 else x1-e1
        return x1, d
    L, X, Z, x = [], [], [], p["pinch_in"]+op+60.
    for Lb in (LB0 if p["blend_v"] < 0 else 7., 40., 75., 115., 160., 215., 290., 400.):
        x, d = start(Lb, x); L.append(Lb); X.append(x); Z.append(d)
        if x < p["pinch_in"]: break
    if len(L) < 2: raise GeneratorError("mouth too small for this wall angle and lip")
    x2 = p["pinch_in"]; k = len(L)-1
    if X[k] < x2: q = (X[k-1]-x2)/(X[k-1]-X[k]); lo = Z[k-1]+q*(Z[k]-Z[k-1])
    else: lo = Z[-1]
    hi, w = Z[0], 4.; t = lo+w*math.log1p(math.exp(min((D-lo)/w, 50.))); t = hi-w*math.log1p(math.exp(min((hi-t)/w, 50.))); t = max(t, lo+.2)
    Z_, L_, X_ = np.array(Z)[::-1], np.array(L)[::-1], np.array(X)[::-1]; l0 = float(np.interp(t, Z_, L_)); x0 = float(np.interp(t, Z_, X_)); x0, d0 = start(l0, x0); l1 = l0+2.; x1, d1 = start(l1, x0)
    for _ in range(12):
        if abs(d1-t) < .01: break
        l2 = float(np.clip(l1-(d1-t)*(l1-l0)/(d1-d0), 4., 500.)); l0, d0 = l1, d1; l1 = l2; x1, d1 = start(l1, x1)
    return x1, l1, t
def op_len(dip, cov, rate, bl):
    """wall length of the opening turn so that it never turns faster than `rate` deg per mm"""
    return max(12., abs(cov-dip)*float(((1-bl)*_K+bl*_Q).max())/rate)
def solve_dip(p, cov, r0=R0):
    f = lambda b: (lambda r: r0+r.min())(integrate(throat(-b, cov, p["pinch_in"], op_len(-b, cov, p["turn_h"], p["blend"]), p["blend"])[1], DS)[1]); lo, hi = -DRV, 60.
    if f(hi) > p["waist"]: raise GeneratorError("waist cannot be reached in this pinch length")
    if p["waist"] >= r0-.05: return -DRV
    for _ in range(40): m = (lo+hi)/2; lo, hi = (m, hi) if f(m) > p["waist"] else (lo, m)
    return (lo+hi)/2
@lru_cache(maxsize=64)
def _rows(key):
    p = dict(zip(P, key)); r0 = R0+p["pre"]*math.tan(math.radians(DRV)); psi = np.linspace(0, np.pi/2, NPHI); L = laws(p, psi); b = solve_dip(p, float(L["a"][0]), r0); out, info = [], []
    G = []; bt = p["blend"] if p["blend_v"] < 0 else p["blend_v"]; BL = p["blend"]*np.cos(psi)**2+bt*np.sin(psi)**2; tv = solve_row(p, float(DRV+L["v_in"][-1]), float(L["a"][-1]), op_len(float(DRV+L["v_in"][-1]), float(L["a"][-1]), float(L["rate"][-1]), bt), *(float(L[k][-1]) for k in ("rho", "R", "D")), bl=bt)[2]; L["D"] = L["D"]+tv-p["depth"]      # lead and sweep count from where top and bottom really end
    for i, q in enumerate(psi):
        cov, rho, R, D, rate = (float(L[k][i]) for k in ("a", "rho", "R", "D", "rate")); dip = float(DRV+L["v_in"][i]-(b+DRV)*L["w"][i]); bl = float(BL[i]); op = op_len(dip, cov, rate, bl); sf, Lb, t = solve_row(p, dip, cov, op, rho, R, D, bl=bl)
        s, th, zz, rr = row(p, dip, cov, op, rho, sf, Lb, p["wrap"], DS, bl=bl); k = int(np.argmax(th >= p["wrap"])); G.append(((zz[:k+1], rr[:k+1], s[:k+1]), (sf-p["pinch_in"]-op, Lb, p["pinch_in"]+op, D-t, dip)))
    out, info = [g[0] for g in G], [g[1] for g in G]
    I = np.zeros((NPHI, NS, 3)); info = np.array(info)
    for i, (z, r, s) in enumerate(out):                      # shared stations: same share of the wall length on every row, denser at the throat; the long throat gets its own stations
        n0 = int(round(p["pre"]/2.5)); n1 = 70; u = np.r_[.5*s[-1]*np.linspace(0, 1, n1+1)**1.2, .5*s[-1]+np.linspace(0, 1, NS-n1)[1:]*.5*s[-1]]
        if n0: u = np.interp(np.linspace(0, NS-1, NS-n0), np.arange(NS), u)
        zz, rr = np.interp(u, s, z)+p["pre"], np.interp(u, s, r)
        if n0: zz, rr = np.r_[np.linspace(0, p["pre"], n0+1)[:-1], zz], np.r_[R0+np.linspace(0, p["pre"], n0+1)[:-1]*math.tan(math.radians(DRV)), rr]
        I[i] = np.c_[rr*np.cos(psi[i]), rr*np.sin(psi[i]), zz]
    if np.diff(I[:24, :, 2].max(1)).size and not np.isfinite(I).all(): raise GeneratorError("nonfinite wall")
    I[0, :, 1] = 0.; I[-1, :, 0] = 0.; I.setflags(write=False); info.setflags(write=False); return I, info, b
def inner(p): return _rows(tuple(float(p[k]) for k in P))
def is_family_spec(spec): return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND
def implementation_digest(): return hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
def shape_cost(p):
    """score cost of shapes we do not want, never a refusal (owner 2026-12-16 11:42: a design may not be thrown away for being too wide; it just scores worse). Real mm, deg per mm."""
    I = inner(p)[0]; top = I[..., 2].max(1); lead = float(top[-1]-top[0]); w = 2*float(I[..., 0].max())+2*WALL; st = 0.
    for i in (0, NPHI//4, NPHI//2):
        r = I[i]; n = int(r[:, 2].argmax()); rr, z = np.hypot(r[:n, 0], r[:n, 1]), r[:n, 2]; ds = np.hypot(np.diff(rr), np.diff(z)); th = np.degrees(np.arctan2(np.diff(rr), np.diff(z))); s = np.cumsum(ds)[:-1]; k = s < 80
        if k.any(): st = max(st, float(np.abs(np.diff(th)/ds[:-1])[k].max()))
    c = dict(cost_lead=.5*(max(0., -lead)/8)**2, cost_width=.5*(max(0., w-450)/60)**2, cost_steep=.5*(max(0., st-2.2)/.6)**2); return dict(c, shape_cost=sum(c.values()), lead_mm=lead, steepest=st)
def params_of(block): k = block.get("knobs") or {}; return {p: float(k["g_w_"+p]) for p in P}
def build(block, brief):
    from hornlab_search.design.generators import grid, cd_backbone_family as CB, cd_backbone_rows_family as CR
    if not is_family_spec(block) or block.get("span", "quarter") != "quarter": raise GeneratorError("directional wall needs its own quarter recipe")
    sc = float(block["rows"]["scale"]); p = params_of(block); wall = float(block.get("wall_thickness_mm", 3.)); drv = (brief or {}).get("driver") or {}
    if drv and (abs(float(drv.get("exit_radius_mm", R0*sc))-R0*sc) > 1e-6 or abs(float(drv.get("exit_angle_deg", DRV))-DRV) > 1e-9): raise GeneratorError("driver/wall-law mismatch")
    try:
        I, info, b = inner(p); I = I*sc; O = grid.grid_outer_points(I, wall, check=False); gap = grid.check_self_approach(I, O, wall)
        if not (np.isfinite(I).all() and np.isfinite(O).all()): raise ValueError("nonfinite sheet")
    except (ValueError, ArithmeticError) as e: raise GeneratorError(str(e)) from e
    ext = CB._extents(I, O); bad = CR._envelope(ext, brief, "report")
    return I, O, dict(family="grid", rows_type=SCHEMA, schema=SCHEMA, construction_label=SCHEMA, implementation_sha256=implementation_digest(), source_auto_angle_deg=DRV, wall_thickness_mm=wall, throat_radius_mm=R0*sc, mouth_w_mm=ext[0], mouth_h_mm=ext[1], x_span_mm=ext[2], L_mm=float(I[..., 2].max()), x_min_mm=float(I[..., 2].min()), x_max_mm=float(I[..., 2].max()), envelope_violations=bad, envelope_ok=not bad, min_self_approach_mm=float(gap), pinch_deg=float(b), notes=["wall-angle law, real 1-inch knobs, scale %.5f" % sc])
def validate_grid_params(block):
    r = block.get("rows") or {}
    if r.get("schema") != SCHEMA or r.get("implementation_sha256") != implementation_digest(): raise GeneratorError("directional wall saved recipe implementation/schema mismatch")
    k = block.get("knobs")
    if not isinstance(k, dict) or set(k) != set(KNOBS) or any(isinstance(v, bool) or not isinstance(v, (float, int)) or not np.isfinite(v) for v in k.values()): raise GeneratorError("directional wall needs its exact finite knobs")
def resolve_grid(block, brief): validate_grid_params(block); a, b, m = build(block, brief); return {"inner_points": a, "outer_points": b, "meta": m}
def design_params(spec, knobs, brief):
    b = {k: copy.deepcopy(v) for k, v in spec.items() if k not in ("rows", "knobs")}; b["rows"] = {**copy.deepcopy(spec["rows"]), "schema": SCHEMA, "implementation_sha256": implementation_digest()}; b["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}; resolve_grid(b, brief); return {"grid": b}
def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS): raise GeneratorError("directional wall needs the exact seed and bounds")
    for k, b in bounds.items():
        if not b.lo <= float(seed[k]) <= b.hi: raise GeneratorError(f"seed outside bound: {k}")
    build({**spec, "knobs": seed}, brief)
def register():
    import sys; from hornlab_search.design.generators import family_registry as FR; me = sys.modules[__name__]
    from hornlab_search.objective import size_penalty as SP
    if not getattr(SP, "_wall_law", None):
        base = SP.size_penalty_terms
        def terms(rec, block):                                # the search adds this to the score; sides ahead of top and bottom, over 450 mm wide or a steep turn cost points
            t = base(rec, block); g = (getattr(sys._getframe(1).f_locals.get("design"), "params", None) or {}).get("grid") or {}
            if is_family_spec(g): c = shape_cost(params_of(g)); t = dict(t, **{k: float(v) for k, v in c.items()}, size_penalty=t["size_penalty"]+c["shape_cost"])
            return t
        SP.size_penalty_terms = terms; SP._wall_law = True
    if not getattr(FR, "_wall_law", None): old = FR._added; FR._added = lambda: old()+(me,); FR._wall_law = True
