"""True-pinch variants with a rectangular mouth (36 mm units inside, real 1-inch mm out). All shaping is in the native meridian laws; no dent is added to a finished wall.
waist: target smallest side half-width, real mm (the pinch strength is solved for it); n superellipse exponent (2 ellipse, 5-8 rectangle); corner mm: mouth radius added at the corner, pushes it away from the axis;
corner_a deg: corner walls open faster, so corners sweep back instead of reaching forward; ridge deg: the side-wall centre opens slower than its neighbours, so the pinch runs into the mouth sides; pow: ridge breadth (4 = real part, lower = broader);
entry mm: straight 2 deg passage before the pinch; rho, end: lip radius and wrap; plane: flat front."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from smooth_pinch import *; import math
from pull_up import half, pull
DEF = dict(waist=6., a0=9, a_h=40, a_d=34, a_v=27, k=4.2, q=3., rx=215, ry=145, n=5., corner=0., corner_a=0., ridge=0., pow=4., entry=6., rho=30., end=200., plane=False)
WR = {"10": 130.5, "12": 157.6}
def spec(v, amp):
    p = dict(DEF, **v); s = copy.deepcopy(G["rows"]["parent_spec"]); c = math.degrees(math.atan2(p["ry"], p["rx"])); L = s["laws"]; L["R"]["superellipse"]["n"] = float(p["n"])
    if p["corner"]: L["R"]["lobes"] = [dict(psi_deg=c, width_deg=9.5, amp=float(p["corner"]))]
    L["a0"]["pinch"]["pow"] = float(p["pow"]); s["entry"]["length_mm"] = float(p["entry"]); s["return"].update(rho_mm=float(p["rho"]), end_deg=float(p["end"]))
    if p["plane"]: s["front_plane"] = "max"
    return s, {"g_dp_"+a: float(b) for a, b in dict(amp=amp, a0=p["a0"], delay_h=0, delay_v=0, recover=45., a_h=p["a_h"], a_d=p["a_d"], a_v=p["a_v"], k=p["k"], q=p["q"], rx=p["rx"], ry=p["ry"], ridge=p["ridge"], corner=p["corner_a"]).items()}
def build(v, amp): s, k = spec(v, amp); g = copy.deepcopy(G); g["rows"]["parent_spec"] = s; return N.D.build(dict(g, knobs=k), BR)
def side_xy(I): r = I[0]; p = int(r[:, 2].argmax()); return (r[:p, 2]-r[0, 2])*F, np.hypot(r[:p, 0], r[:p, 1])*F
def waist(I): z, w = side_xy(I); k = (z > 1) & (z < 75); return float(w[k].min())
def fast_waist(v, amp):                             # side meridian only (the flat-front stretch moves z, not radius)
    from hornlab_search.design.generators import _directional_sculpt_v2 as DS
    s, k = spec(v, amp); s = N.spec_of(s, k); z, r, _ = DS.forward_row(DS.row_params(s["laws"], 0., float(s["r0"])), float(s.get("join_deg", 72.)), s.get("entry"), None, 0.); q = (z > 2) & (z < 110); return float(r[q].min())*F
def solve_amp(v):
    """largest-waist search: pinch strength that gives the target side half-width"""
    t = dict(DEF, **v)["waist"]; lo, hi = 4., 44.; best = None
    for _ in range(13):
        m = (lo+hi)/2
        try: w = fast_waist(v, m)
        except Exception: hi = m; continue
        if best is None or abs(w-t) < abs(best[1]-t): best = (m, w)
        if w > t: lo = m
        else: hi = m
    if best is None: raise RuntimeError("no valid pinch strength")
    return best[0]
def section(I, z): return np.array([np.hypot(*[np.interp(z, r[:(p := int(r[:, 2].argmax()))+1, 2]-I[0, 0, 2], r[:p+1, j]) for j in (0, 1)]) if z <= r[:, 2].max()-I[0, 0, 2] else np.nan for r in I])
def metrics(I, O):
    """real mm. reach: how far along the horn (share of side-wall depth) the cross-section still has an inward side ridge (> 0.7 mm). crease: 1/3 = smooth across the centre line, near 1 = a fold."""
    z, w = side_xy(I/F); m = smooth(z, w); a = np.arctan2(I[:, 60, 1], I[:, 60, 0]); top = float(z[-1]); rr = 0.
    for q in np.linspace(8, top*.97, 40):
        r = section(I, q)
        if np.isfinite(r).sum() > 10 and np.nanmax(r*np.cos(a))-r[0]*np.cos(a[0]) > .7: rr = q/top
    i = int(np.argmin(abs((I[0, :, 2]-I[0, 0, 2])-.55*top))); r = np.hypot(I[:, i, 0], I[:, i, 1]); d1, d2 = r[1]-r[0], r[2]-r[1]; zz = I[..., 2].max(1)-I[0, 0, 2]; ar = min(2*np.trapezoid(section(I, q)**2, a) for q in np.arange(2, 50, 3))/(np.pi*12.7**2)
    return dict(m, reach=round(rr, 2), crease=round(float(d1/d2), 2) if abs(d2) > .02 else 0., size=[round(2*float(O[..., 0].max())), round(2*float(O[..., 1].max())), round(float(np.ptp(O[..., 2])))], lip=[round(float(zz[0])), round(float(zz[18])), round(float(zz[-1]))], area=round(float(ar), 2))
def lower(I, w, S, t=1., u0=.2, cut=0.): P, _ = pull(half(I), S, WR[w], t, u0=u0, cut=cut); return P
