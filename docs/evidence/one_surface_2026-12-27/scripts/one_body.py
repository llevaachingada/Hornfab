"""One closed speaker body: horn wall, blend, woofer guide and cabinet as named faces of ONE skin (research geometry, CPU only, no solve here).

Any base horn goes in: a HornFab config, or a saved point grid. The woofer gets its own guide wall, built the same way as the horn's, and the horn is cut back where the two meet.
Grown from docs/evidence/reference_speaker_2026-12-14/scripts/recess.py (horn sunk into a box, 10 mm gap); here the gap is gone and the skins are joined.
How: horn wall and woofer guide are point grids whose last column is a "rim", where the wall has turned to run straight outwards. The front between the rims is a height map z = F(x, y) that meets both rims without a kink.
All faces become OCC B-splines trimmed along the SAME curves, sewn, then meshed by gmsh. Half body, x >= 0.
Frame: mm, x right, y up, z forward; y = 0 on the horn axis, z = 0 on the front plane (the height of the horn's own top rim).
Faces: throat, horn, front, guide, ring, cone, port, edge (the turn from front to side), shell, back. Solver tags: 2 throat, 3 cone, 4 port, 1 everything else.
one_body.py SHAPE OUTDIR [size_mm]     builds and checks one shape of SHAPES; sizing.py fills the numbers in from crossover, coverage and box size"""
import sys, json, math; from pathlib import Path; ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
import numpy as np; from scipy.interpolate import make_interp_spline, NdBSpline; from scipy.spatial import cKDTree
from hornlab_search.system import speaker_solve as ss
HOST = ROOT/"docs/evidence/spline_handles_2026-12-26/configs/h15_fav13_wide.yaml"; TAG = dict(throat=ss.THROAT, cone=ss.CONE, port=ss.PORT); S5 = lambda t: (lambda q: q**3*(10-15*q+6*q*q))(np.clip(t, 0., 1.))
#: mm. rc = piston radius (Sd circle), ring = radius of the opening the cone and surround need, frame / depth = outer radius and depth of the basket.
#: FaitalPRO sizes from the maker's pages (docs/research/compression_driver_measurements_2026-12-14/MECHANICAL_INPUTS.md): ring = half the baffle cutout, frame = half the outside diameter. The 15 inch is a placeholder, replace it with the real driver.
WOOFERS = {"12PR300": dict(rc=ss.BOXES["12in"]["driver_diameter_m"]*500, ring=141.5, frame=157.6, depth=140.6), "10PR320": dict(rc=ss.BOXES["10in"]["driver_diameter_m"]*500, ring=115., frame=130.5, depth=110.), "15_typical": dict(rc=165., ring=176., frame=195., depth=170.)}
#: S horn axis to woofer axis | a, b how far in from the side the front starts to turn, how far back the turn runs (a_low = a below the horn) | r_in corner radius seen from the front
#: d how far the cone sits behind the front plane (0 = flush, no guide) | gx, gt, gb guide mouth: half width, reach above and below the woofer axis | gn squareness of that mouth (2 = ellipse) | rm lip radius of the guide
#: fold = 1: the horn keeps its whole lip and the woofer slides up BEHIND it; the guide follows the lip and its top rows run back under it (2026-12-29). r_nose = lip radius on the woofer's side of that nose
#: land strip left between two rims | r_cut lip radius where the horn is cut back | L how far a dip in a rim is carried into the front
BASE = dict(woofer="12PR300", W=500., H=950., D=420., top=185., S=300., port_y=-570., port_r=30., a=0., b=0., a_low=0., r_in=0., d=0., gx=0., gt=0., gb=0., gn=2.6, rm=30., land=8., r_cut=10., L=70., fold=0, r_nose=7.)
_B = dict(a=36., b=150., a_low=36., r_in=84.)
SHAPES = {"1_sharp": dict(), "2_round": dict(a=36., b=36., a_low=36., r_in=24.), "3_blend": dict(_B, a_low=76.), "4_close": dict(_B, S=250., d=65., gx=185., gt=149., gb=185., gn=2.2, rm=45.),
          "5_guide": dict(_B, d=57., gx=200., gt=150.5, gb=200.), "6_guide_close": dict(_B, S=250., d=67., gx=200., gt=149., gb=200.), "7_guide_sides": dict(_B, d=57., gx=200., gt=150.5, gb=155.)}      
def spl(P, t=None):
    """interpolating cubic through a grid (n, m, 3) or a curve (n, 3): control net, and (knots, multiplicities, full knot vector) per direction. t = parameter of the rows (default even steps)"""
    out = []; C = np.asarray(P, float)
    for ax in range(C.ndim-1): b = make_interp_spline(np.linspace(0, 1, P.shape[ax]) if ax or t is None else t, np.moveaxis(C, ax, 0), k=3); C = np.moveaxis(b.c, 0, ax); k, m = np.unique(b.t.round(12), return_counts=True); out.append((k, m, b.t))
    return C, out
def even(P, n):
    """the same curve with n points at equal distances"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = np.r_[True, np.diff(s) > 1e-9]; return make_interp_spline(s[k], P[k], k=3)(np.linspace(0, s[-1], n))
# ------------------------------------------------------------------------------------------------ the two walls
def horn_grid(src=HOST, scale=1.):
    """half-span inner grid (rows -90..+90 deg round the axis) of a base horn: a config, or a saved .npy grid (n_phi, n_s, 3) of a quarter (0..90) or a half (-90..90). scale = the whole horn larger or smaller, same wall angles, with the first 40 % of the wall eased back to the driver's own exit"""
    src = src if Path(src).exists() else ROOT/str(src)
    if str(src).endswith(".npy"): I = np.load(src).astype(float); name = Path(src).stem
    else:
        from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; from hornlab_search.geometry.record import record_for_design
        cfg = load_config(src); d = DesignSpace.from_config(cfg).seed; I = np.asarray(record_for_design(d, cfg, n_phi=121, n_s=97).inner, float); name = d.hash()
    if I[..., 1].min() > -1: I = np.concatenate([I[::-1]*[1, -1, 1], I[1:]])
    if scale != 1: L = np.concatenate([np.zeros((len(I), 1)), np.linalg.norm(np.diff(I, axis=1), axis=2).cumsum(1)], 1); rim = L[np.arange(len(I)), I[..., 2].argmax(1)][:, None]; I = scale*(I-[0, 0, I[0, 0, 2]])+[0, 0, I[0, 0, 2]]; I[..., :2] *= (1+(1/scale-1)*(1-S5(L/(.4*rim))))[..., None]; name += f"_x{scale:.3g}"
    I[0, :, 0] = I[-1, :, 0] = 0.; return I, name
def polar(R, yc=0.): return np.arctan2(R[:, 1]-yc, R[:, 0]), np.hypot(R[:, 0], R[:, 1]-yc), R[:, 2]
def mouth(p, psi):
    """radius of the opening round the woofer axis at angle psi: the cone itself when there is no guide"""
    if not p["d"]: return np.full(np.shape(psi), WOOFERS[p["woofer"]]["rc"])
    c, s = np.abs(np.cos(psi)), np.sin(psi); r = ((c/p["gx"])**p["gn"]+(np.abs(s)/np.where(s >= 0, p["gt"], p["gb"]))**p["gn"])**(-1/p["gn"])
    if p.get("cap"): r = -5*np.logaddexp(-r/5, -np.interp(psi, *p["cap"])/5)                     # stays `land` below the horn's lip
    return r
def below_lip(p, R):
    """how far the woofer's opening may reach in every direction before it comes closer than `land` to the horn's rim R"""
    q = even(R[:, :2], 1500); t = cKDTree(np.vstack([q, q*[-1, 1]])); a, m, _ = polar(R); o = np.argsort(a); ps = np.linspace(-np.pi/2, np.pi/2, 721); r = np.arange(20., 430., .5); X, Y = r*np.cos(ps)[:, None], r*np.sin(ps)[:, None]-p["S"]; d = t.query(np.stack([X, Y], -1))[0]*np.where(np.hypot(X, Y) > np.interp(np.arctan2(Y, X), a[o], m[o]), 1, -1); hit = d < p["land"]; j = hit.argmax(1); return [ps.tolist(), np.where(hit.any(1), r[j], 999.).tolist()]
def horn_wall(I, p, n=121):
    """rows of the horn from throat to rim, z = 0 at its own top rim. Rows that would come closer than `land` to the woofer's opening are cut back and finished with a lip of radius r_cut. The wall below the cut is untouched; the deeper the cut, the rounder the corner where cut and natural rim meet."""
    t = np.arange(I.shape[1], dtype=float); R = []
    for q in I: s = make_interp_spline(t, q, k=3); j = int(q[:, 2].argmax()); g = np.linspace(max(j-1, 0), min(j+1, len(t)-1), 801); R.append((s, g[s(g)[:, 2].argmax()]))
    E = np.array([s(e) for s, e in R]); z0 = E[-1, 2]; ph = np.linspace(-np.pi/2, np.pi/2, 361); a, m, _ = polar(E); Rn = np.interp(ph, a, m); r = np.arange(0., 340., 1.); X, Y = r*np.cos(ph)[:, None], r*np.sin(ph)[:, None]; ps = np.linspace(-np.pi/2, np.pi/2, 1441); full = lambda q: cKDTree(np.vstack([q, q*[-1, 1]]))
    fine = np.linspace(-np.pi/2, np.pi/2, 2881); rn = np.interp(fine, a, m); g = mouth(p, ps); d1 = full(np.c_[rn*np.cos(fine), rn*np.sin(fine)]).query(np.stack([X, Y], -1))[0]*np.where(r < Rn[:, None], 1, -1)                            # distance inside the horn's own rim
    d2 = full(np.c_[g*np.cos(ps), g*np.sin(ps)-p["S"]]).query(np.stack([X, Y], -1))[0]*np.where(np.hypot(X, Y+p["S"]) > mouth(p, np.arctan2(Y+p["S"], X)), 1, -1)-p["land"]; over = -99. if p["fold"] else float(np.where(d2 < 0, d1, -99).max()); k = 2.5+11*float(S5(over/30))        # distance outside the woofer's opening
    d = -k*np.logaddexp(-d1/k, -d2/k); j = (d < 0).argmax(1); q = np.arange(len(ph)); Rt = r[j-1]+d[q, j-1]/(d[q, j-1]-d[q, j]) if over > 0 else Rn
    out = np.zeros((len(I), n, 3)); cut = np.zeros(len(I), bool); rc = p["r_cut"]
    if over > 0: rt = np.interp(fine, ph, Rt); line = np.c_[rt*np.cos(fine), rt*np.sin(fine)]; near = full(line); line = np.vstack([line, line*[-1, 1]]); C, K = spl(I); W = NdBSpline((K[0][2], K[1][2]), C, 3)
    for i, (s, e) in enumerate(R):
        if over > 0:                                                              # the lip turns square to the new rim line, whatever way the row runs
            u = np.linspace(.4*e, e, 700); q = np.c_[np.full(700, i/(len(I)-1)), u/(len(t)-1)]; P = s(u); N = np.cross(W(q, nu=(1, 0)), W(q, nu=(0, 1))); N *= np.sign(N[:, 2:]); D, j = near.query(P[:, :2]); v = (line[j]-P[:, :2])/np.maximum(D, 1e-6)[:, None]; side = (N[:, :2]*v).sum(1); inside = np.hypot(P[:, 0], P[:, 1]) < np.interp(np.arctan2(P[:, 1], P[:, 0]), ph, Rt); f = np.where(inside, D, -D)-rc*np.abs(side)/np.hypot(side, N[:, 2]); k = np.flatnonzero(f <= 0)
            if len(k) and 0 < k[0] < 690: m = k[0]; w = u[m-1]+f[m-1]/(f[m-1]-f[m])*(u[m]-u[m-1]); h = float(np.arctan2(N[m-1, 2], -side[m-1])); A = np.linspace(h, np.pi/2, 24)[1:]; c = s(w); P = np.vstack([s(np.linspace(0, w, 1200)), np.c_[c[:2]+np.outer(rc*(np.cos(h)-np.cos(A)), v[m-1]), c[2]+rc*(np.sin(A)-np.sin(h))]]); cut[i] = True; out[i] = even(P, n); continue
        out[i] = even(s(np.linspace(0, e, 1500)), n)
    out[0, :, 0] = out[-1, :, 0] = 0.; out[..., 2] -= z0; return out, cut, float(z0)
def settle(rims, L, x, y):
    """height at (x, y) from the heights along one or more rims: a distance-weighted mean (1/d^4 along the curve) of every rim point and of the flat plane, which counts like a rim at distance L. Equals the rim on the rim, leaves it with no slope, fades to 0."""
    x, y = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(y, float)); num, den = np.zeros(x.size), np.full(x.size, np.pi/2/L**3); q = np.c_[x.ravel(), y.ravel()]
    for R in rims:
        l = np.linalg.norm(np.diff(R, axis=0), axis=1).sum(); P = even(R, int(l/.3)); P = np.vstack([P, P*[-1, 1, 1]]); w = l*2/len(P)
        for i in range(0, len(q), 1500): d = ((q[i:i+1500, None, 0]-P[None, :, 0])**2+(q[i:i+1500, None, 1]-P[None, :, 1])**2+.02)**-2; num[i:i+1500] += w*(d@P[:, 2]); den[i:i+1500] += w*d.sum(1)
    return (num/den).reshape(x.shape)
def window(p, x, y): return S5((np.hypot(x, y-p["port_y"])-p["port_r"]-4)/50)             # the port sits on a flat spot
def guide_wall(p, R, n=61, rows=181):
    """rows of the woofer guide from the ring round the cone to its rim: straight wall, then a lip that ends running straight outwards. Wall angle follows from depth and mouth."""
    w = WOOFERS[p["woofer"]]; ps = np.linspace(-np.pi/2, np.pi/2, rows); rho = mouth(p, ps); x, y = rho*np.cos(ps), rho*np.sin(ps)-p["S"]; x[0] = x[-1] = 0.; zm = settle([R], p["L"], x, y)*window(p, x, y); out = np.zeros((rows, n, 3)); ang = np.zeros(rows)
    for i in range(rows):
        l, h = rho[i]-w["ring"], zm[i]+p["d"]; rm = p["rm"]*np.tanh(max(min(.85*l, .85*h), 0.)/p["rm"])
        if p["fold"]: rm = min(np.hypot(rm, p["r_nose"]), .42*h)
        if h < 5 or (l < 5 and not p["fold"]): raise ValueError(f"woofer guide has no room at {np.degrees(ps[i]):.0f} deg: {l:.0f} mm sideways, {h:.0f} mm deep")
        lo, hi = -1.35 if p["fold"] else 0., np.pi/2-1e-6
        for _ in range(60): m = (lo+hi)/2; lo, hi = (m, hi) if (h-rm*(1-np.sin(m)))*np.tan(m)+rm*np.cos(m) < l else (lo, m)
        a = np.linspace(lo, np.pi/2, 40); u = np.r_[np.linspace(0, l-rm*np.cos(lo), 60)[:-1], l-rm*np.cos(a)]; v = np.r_[np.linspace(0, h-rm*(1-np.sin(lo)), 60)[:-1], h-rm*(1-np.sin(a))]; q = w["ring"]+u; out[i] = even(np.c_[q*np.cos(ps[i]), q*np.sin(ps[i])-p["S"], v-p["d"]], n); ang[i] = np.degrees(lo)
    out[0, :, 0] = out[-1, :, 0] = 0.; return out, ang
# ------------------------------------------------------------------------------------------------ the front between them
class Front:
    """height map z = F(x, y): equals each rim's height along that rim, leaves both with no slope, and settles to the flat front plane with distance"""
    def __init__(s, p, rims, step=4.):
        s.p, s.rims = p, rims; s.x0, s.x1, s.y0, s.y1 = -24., p["W"]/2+24., p["top"]-p["H"]-24., p["top"]+24.; X, Y = np.meshgrid(np.linspace(s.x0, s.x1, int((s.x1-s.x0)/step)+1), np.linspace(s.y0, s.y1, int((s.y1-s.y0)/step)+1), indexing="ij"); s.P = np.dstack([X, Y, s.raw(X, Y)]); C, K = spl(s.P); s.f = NdBSpline((K[0][2], K[1][2]), C[..., 2], 3)
    def raw(s, x, y): return settle(s.rims, s.p["L"], x, y)*window(s.p, x, y)
    def __call__(s, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return s.f(np.c_[((x-s.x0)/(s.x1-s.x0)).ravel(), ((y-s.y0)/(s.y1-s.y0)).ravel()]).reshape(x.shape)
def outline(p, step=8.):
    """front view, one half: inner line (where the front starts to turn) and outer line (the box side), as three runs top / side / bottom that meet on the corner diagonals, with one shared parameter per run"""
    w, T, B, a, l, r = p["W"]/2, p["top"], p["top"]-p["H"], p["a"], p["a_low"], p["r_in"]; ct, cb = a+r, l+r; n = lambda L: max(int(L/step), 6); q = lambda c, lo, hi: np.radians(np.linspace(lo, hi, n(c*.8)+1))
    def corner(cy, c, sy, A, flat):                       # A = angle from the side direction; inner arc of radius r, outer straight line (flat = top or bottom line, else the side)
        cx = w-c; i = np.c_[cx+r*np.cos(A), cy+sy*r*np.sin(A)]; return i, (np.c_[cx+c*np.tan(np.pi/2-A), np.full(len(A), cy+sy*c)] if flat else np.c_[np.full(len(A), w), cy+sy*c*np.tan(A)])
    x = np.linspace(0, w-ct, n(w-ct)+1); i, o = corner(T-ct, ct, 1, q(ct, 90, 45)[1:], True); top = np.vstack([np.c_[x, np.full(len(x), T-a)], i]), np.vstack([np.c_[x, np.full(len(x), T)], o])
    y = np.linspace(T-ct, B+cb, n(T-B-ct-cb)+1); i1, o1 = corner(T-ct, ct, 1, q(ct, 45, 0)[:-1], False); i3, o3 = corner(B+cb, cb, -1, q(cb, 0, 45)[1:], False); side = np.vstack([i1, np.c_[w-a-(l-a)*S5((-60.-y)/220.), y], i3]), np.vstack([o1, np.c_[np.full(len(y), w), y], o3])
    x = np.linspace(w-cb, 0, n(w-cb)+1); i, o = corner(B+cb, cb, -1, q(cb, 45, 90)[:-1], True); bot = np.vstack([i, np.c_[x, np.full(len(x), B+l)]]), np.vstack([o, np.c_[x, np.full(len(x), B)]]); res = []
    for i, o in (top, side, bot): d = np.r_[1., np.hypot(*np.diff(i, axis=0).T)+np.hypot(*np.diff(o, axis=0).T)]; k = d > 1e-6; t = np.cumsum(np.where(k, d, 0))[k]; res.append((i[k], o[k], (t-t[0])/(t[-1]-t[0])))
    return res
def cone(p):
    """r, z (mm) of the driver surface, read from the library 12-inch cabinet as recess.py does, scaled to this piston radius"""
    P, T, G = ss.read_mesh(ss.cabinet_mesh("12in")); b = ss.BOXES["12in"]; q = P[np.unique(T[G == 3])]; r = np.hypot(q[:, 0], q[:, 1]-b["driver_y_m"]); g = np.r_[0., np.linspace(.008, r.max()-.004, 14)]; k = WOOFERS[p["woofer"]]["rc"]/(b["driver_diameter_m"]*500)
    return np.r_[g*1e3*k, WOOFERS[p["woofer"]]["rc"]], np.r_[[float(np.median(q[np.argsort(abs(r-x))[:6], 2])) for x in g], 0.]*1e3*k
def clash(p, I):
    """refuse sizes that cannot be built, in plain words"""
    w = p["W"]/2-p["a"]; rc = WOOFERS[p["woofer"]]["rc"]; hx = float(I[..., 0].max(1)[I[..., 2].max(1) > .3*I[..., 2].max()].max()); low = -p["S"]-(p["gb"] if p["d"] else rc); bad = []
    if (p["gx"] if p["d"] else rc) > w-3: bad.append(f"woofer opening is {2*(p['gx'] if p['d'] else rc):.0f} mm wide, the flat front only {2*w:.0f}")
    if low < p["port_y"]+p["port_r"]+5: bad.append(f"woofer opening ends at y {low:.0f}, the port starts at {p['port_y']+p['port_r']:.0f}")
    if p["port_y"]-p["port_r"] < p["top"]-p["H"]+p["a_low"]+5: bad.append(f"port ends at y {p['port_y']-p['port_r']:.0f}, the flat front at {p['top']-p['H']+p['a_low']:.0f}")
    if I[-1, :, 1].max() > p["top"]-p["a"]-3 and I[-1][I[-1, :, 2].argmax(), 1] > p["top"]-p["a"]-3: bad.append(f"horn is {I[-1, :, 1].max():.0f} mm high above its axis, the flat front only {p['top']-p['a']:.0f}")
    if bad: raise ValueError("; ".join(bad))
class Body:
    """all curves and grids of one shape, before any CAD"""
    def __init__(s, p, I):
        s.p = p = dict(BASE, **p); clash(p, I); s.horn, s.cut, s.z0 = horn_wall(I, p); p.update({"cap": below_lip(p, s.horn[:, -1])} if p["fold"] else {}); s.guide, s.wall_deg = guide_wall(p, s.horn[:, -1]) if p["d"] else (None, None); ps = np.linspace(-np.pi/2, np.pi/2, 181); rc = WOOFERS[p["woofer"]]["rc"]
        s.wrim = s.guide[:, -1] if p["d"] else np.c_[rc*np.cos(ps), rc*np.sin(ps)-p["S"], np.zeros(181)]; s.front = Front(p, [s.horn[:, -1], s.wrim]); s.runs = outline(p)
        for R in [s.horn[:, -1]]+([s.guide[:, -1]] if p["d"] else []): R[:, 2] = s.front(R[:, 0], R[:, 1])                    # rims exactly on the front's surface (a few hundredths of a mm)
        i = np.vstack([r[0] for r in s.runs]); s.gap_out = min(cKDTree(i).query(R[:, :2])[0].min() for R in (s.horn[:, -1], s.wrim)); s.gap_rims = cKDTree(s.wrim[:, :2]).query(s.horn[:, -1, :2])[0].min()
    def facts(s):
        p, w = s.p, WOOFERS[s.p["woofer"]]; skin = 8.; back = -p["d"]-skin-np.linspace(0, w["depth"], 60); r = np.where(back > -p["d"]-skin-15, w["frame"], np.interp(-p["d"]-skin-back, [15, w["depth"]], [w["ring"], .55*w["ring"]])); h = s.horn[..., :].reshape(-1, 3); c = [np.min(np.hypot(h[k, 0], h[k, 1]+p["S"]))-a for z, a in zip(back, r) for k in [np.abs(h[:, 2]-z) < 3] if k.any()]
        nose = None
        if p["fold"]: g = s.guide[:, :, :].reshape(-1, 3); g = g[g[:, 2] < s.guide[:, -1, 2].min()-12]; nose = round(float(cKDTree(np.vstack([h, h*[-1, 1, 1]])).query(g)[0].min()), 1)
        return dict(printed_wall_behind_the_nose_mm=nose, opening_behind_the_lip_mm=round(float(max(0., -p["S"]+w["ring"]-s.horn[0, -1, 1])), 1), spacing_mm=p["S"], cone_set_back_mm=p["d"], horn_rows_cut=int(s.cut.sum()), lowest_point_between_rims_mm=round(float(s.horn[0, -1, 2]), 1), strip_between_rims_mm=round(float(s.gap_rims), 1), strip_to_edge_mm=round(float(s.gap_out), 1), basket_to_horn_air_side_mm=round(float(min(c)), 1),
                    guide_wall_deg=None if s.guide is None else dict(side=round(float(np.interp(0, np.linspace(-90, 90, 181), s.wall_deg)), 1), top=round(float(s.wall_deg[-1]), 1), bottom=round(float(s.wall_deg[0]), 1)))
# ------------------------------------------------------------------------------------------------ CAD and mesh
def faces(b):
    """add every face to the open gmsh OCC model: {face name: [surface tags]} and the untrimmed front sheet. Neighbours are built from the same boundary points, so sewing only merges equal edges."""
    import gmsh; G = gmsh.model.occ; p, H, F = b.p, b.horn, b.front; w, T, B, D = p["W"]/2, p["top"], p["top"]-p["H"], p["D"]; yw, yp, rp, zc, rc, ring = -p["S"], p["port_y"], p["port_r"], -p["d"], WOOFERS[p["woofer"]]["rc"], WOOFERS[p["woofer"]]["ring"]; out = {}; pt = lambda *q: G.addPoint(*[float(v) for v in q])
    def surf(P, t=None, u=(0, 1), v=(0, 1)): C, K = spl(P, t); n, m = C.shape[:2]; g = [pt(*C[i, j]) for j in range(m) for i in range(n)]; return G.addBSplineSurface(g, n, degreeU=3, degreeV=3, knotsU=u[0]+K[0][0]*(u[1]-u[0]), knotsV=v[0]+K[1][0]*(v[1]-v[0]), multiplicitiesU=K[0][1], multiplicitiesV=K[1][1])
    def curve(P, t=None): C, K = spl(np.asarray(P, float), t); return G.addBSpline([pt(*q) for q in C], degree=3, knots=K[0][0], multiplicities=K[0][1])
    line = lambda a, c: G.addLine(pt(*a), pt(*c)); loop = lambda c: G.addPlaneSurface([G.addCurveLoop(c)]); arc = lambda y, r, z: G.addCircle(0, y, z, r, angle1=-math.pi/2, angle2=math.pi/2); up = lambda q: np.c_[q, F(q[:, 0], q[:, 1])]
    flat = lambda P, t=None: curve(np.c_[np.asarray(P, float)[:, :2], np.zeros(len(P))], t); seam = lambda a, c: line((0, a, 0), (0, c, 0))
    inner = [up(i) for i, _, _ in b.runs]; q = H[:, 0]; out["throat"] = [loop([curve(q), line(q[-1], q[0])])]; out["horn"] = [surf(H)]
    sheet = surf(F.P, u=(F.x0, F.x1), v=(F.y0, F.y1)); W = b.wrim; ya, yb = H[0, -1, 1], H[-1, -1, 1]                 # the sheet's own coordinates ARE x and y in mm, so the front view is the trimming outline, exactly
    c = [flat(I, t) for I, (_, _, t) in zip(inner, b.runs)]+[seam(B+p["a_low"], yp-rp), arc(yp, rp, 0.), seam(yp+rp, W[0, 1]), flat(b.guide[:, -1]) if p["d"] else arc(yw, rc, 0.), seam(W[-1, 1], ya), flat(H[:, -1]), seam(yb, T-p["a"])]; out["front"] = [G.addTrimmedSurface(sheet, [G.addWire(c)], wire3D=False)]
    if p["d"]: out["guide"] = [surf(b.guide)]; out["ring"] = [loop([arc(yw, ring, zc), line((0, yw+ring, zc), (0, yw+rc, zc)), arc(yw, rc, zc), line((0, yw-rc, zc), (0, yw-ring, zc))])]
    r, z = cone(p); prof = [pt(0, yw+a, zc+c) for a, c in zip(r[::-1], z[::-1])]; out["cone"] = [e[1] for e in G.revolve([(1, G.addLine(a, c)) for a, c in zip(prof, prof[1:])], 0, yw, 0, 0, 0, 1, -math.pi) if e[0] == 2]; out["port"] = [loop([arc(yp, rp, 0.), line((0, yp+rp, 0), (0, yp-rp, 0))])]
    out["edge"], out["shell"], th = [], [], np.linspace(0, np.pi/2, 13)                                # edge = quarter ellipse a x b from the front's outline to the box side, then flat box sides and back
    for (i, o, t), E in zip(b.runs, inner):
        if p["b"]: P = np.stack([np.c_[i+(o-i)*np.sin(a), E[:, 2]-p["b"]*(1-np.cos(a))] for a in th], 1); out["edge"].append(surf(P, t)); E = P[:, -1]
        A, C = (E[0, 0], E[0, 1], -D), (E[-1, 0], E[-1, 1], -D); out["shell"].append(loop([curve(E, t), line(E[-1], C), line(C, A), line(A, E[0])]))
    k = [(0, T, -D), (w, T, -D), (w, B, -D), (0, B, -D)]; out["back"] = [loop([line(a, c) for a, c in zip(k, k[1:]+k[:1])])]; return {k: v for k, v in out.items() if v}, sheet
def build(b, size=14., rear=2., tol=(.1, .2, .3, .5), step=None, reach=None):
    """triangle mesh of the half body: points (m), triangles, face name per triangle. size = mm at the horn and front, rear = coarsening towards the back; reach = coarsen beyond this distance (mm) from the horn axis too, for the top octaves where the woofer is silent; narrow strips get finer by themselves"""
    import gmsh; gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); R = [b.horn[:, -1], b.wrim, np.vstack([np.c_[i, np.zeros(len(i))] for i, _, _ in b.runs])]; gap = [np.min([cKDTree(o[:, :2]).query(q[:, :2])[0] for j, o in enumerate(R) if j != i], axis=0) for i, q in enumerate(R)]; tree, gap = cKDTree(np.vstack(R)[:, :2]), np.concatenate(gap); z0 = b.z0
    try:
        Z, sheet = faces(b); G = gmsh.model.occ; names = [k for k, v in Z.items() for _ in v]; tags = [t for v in Z.values() for t in v]; G.remove([(2, sheet)], recursive=True); key = lambda t: np.r_[G.getCenterOfMass(2, t), abs(G.getMass(2, t))**.5]; A = np.array([key(t) for t in tags]); 
        for joint in tol:                                                                              # smallest tolerance that closes every seam except those on the symmetry plane
            G.healShapes(G.getEntities(2), tolerance=joint, fixDegenerated=False, fixSmallEdges=False, fixSmallFaces=False, sewFaces=True, makeSolids=False); G.synchronize()
            if all(len(gmsh.model.getAdjacencies(1, e)[0]) != 1 or abs(G.getCenterOfMass(1, e)[0]) < 1e-3 for _, e in gmsh.model.getEntities(1)): break
        new = [t for _, t in gmsh.model.getEntities(2)]; m = np.linalg.norm(np.array([key(t) for t in new])[:, None]-A[None], axis=2); assert len(new) == len(tags) and sorted(m.argmin(1)) == list(range(len(tags))) and m.min(1).max() < 1., "sewing changed the faces"; b.joint_mm = joint; zone = {t: names[k] for t, k in zip(new, m.argmin(1))}
        if step: gmsh.write(str(step))
        gx = np.arange(0, b.p["W"]/2+9, 3.); gy = np.arange(b.p["top"]-b.p["H"]-6, b.p["top"]+9, 3.); e, i = tree.query(np.stack(np.meshgrid(gx, gy, indexing="ij"), -1)); strip = (np.maximum(1.25*gap[i], 5.)+.5*e).tolist(); y0 = float(gy[0]); nx, ny = len(gx)-1, len(gy)-1; low, far = min(max(6., size/2.4), size), size*(rear-1)
        def lc(dim, tag, x, y, z, l):
            s = size; h = (x*x+y*y)**.5
            if h > 190 or z < -z0-2 or abs(x) > 230: q = min(max((-z-60.)/200., 0.), 1.); s += far*q*q*q*(10-15*q+6*q*q)
            if reach and h > reach: s = min(max(s, size+.1*(h-reach)), size*rear)
            s = min(s, low+.12*max((h*h+(z+z0)**2)**.5-18., 0))
            return min(s, strip[min(max(int(x/3+.5), 0), nx)][min(max(int((y-y0)/3+.5), 0), ny)]) if z > -60 else s
        gmsh.model.mesh.setSizeCallback(lc); [gmsh.option.setNumber("Mesh."+k, v) for k, v in dict(MeshSizeExtendFromBoundary=0, MeshSizeFromPoints=0, MeshSizeFromCurvature=0, MeshSizeMin=2., MeshSizeMax=size*rear, Algorithm=6).items()]; gmsh.model.mesh.generate(2)
        nt, X, _ = gmsh.model.mesh.getNodes(); ix = np.zeros(int(nt.max())+1, int); ix[nt.astype(int)] = np.arange(len(nt)); X = X.reshape(-1, 3); T, g = [], []
        for t, k in zone.items(): e = gmsh.model.mesh.getElementsByType(2, t)[1].astype(int); T.append(ix[e].reshape(-1, 3)); g += [k]*(len(e)//3)
    finally: gmsh.finalize()
    T = np.vstack(T); u, inv = np.unique(T, return_inverse=True); X = X[u]/1e3; X[abs(X[:, 0]) < 1e-7, 0] = 0.; return X, orient(X, inv.reshape(-1, 3)), np.array([str(k) for k in g])
def orient(X, T):
    """turn every triangle outwards (neighbours must run their shared edge in opposite directions), as recess.cabinet does"""
    from collections import defaultdict, deque; T = T.copy(); adj = defaultdict(list); seen = np.zeros(len(T), bool)
    for i, t in enumerate(T): [adj[tuple(sorted((t[a], t[(a+1) % 3])))].append(i) for a in range(3)]
    for s in range(len(T)):
        if seen[s]: continue
        q = deque([s]); seen[s] = True
        while q:
            t = T[q.popleft()]
            for a in range(3):
                e = (t[a], t[(a+1) % 3])
                for j in adj[tuple(sorted(e))]:
                    if not seen[j]: r = T[j]; T[j] = r[::-1] if any((r[b], r[(b+1) % 3]) == e for b in range(3)) else r; seen[j] = True; q.append(j)
    P2, T2, _ = ss.mirror_axis(X, T, np.zeros(len(T), int), 0); return T if ss.signed_volume(P2, T2) > 0 else T[:, ::-1]
# ------------------------------------------------------------------------------------------------ checks
def crossings(X, T):
    """number of triangle pairs that cut through each other (pairs that share a corner are skipped)"""
    C = X[T]; c = C.mean(1); r = np.linalg.norm(C-c[:, None], axis=2).max(1); tr = cKDTree(c); A = np.concatenate([np.c_[np.full(len(v), i), v] for i, v in enumerate(tr.query_ball_point(c, r+r.max())) if len(v)]); A = A[A[:, 0] < A[:, 1]]; A = A[np.linalg.norm(c[A[:, 0]]-c[A[:, 1]], axis=1) < r[A[:, 0]]+r[A[:, 1]]]; A = A[~(T[A[:, 0]][:, :, None] == T[A[:, 1]][:, None]).any((1, 2))]; bad = np.zeros(len(A), bool)
    for u, v in ((0, 1), (1, 0)):
        t = C[A[:, v]]; e1, e2 = t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]
        for k in range(3): o = C[A[:, u], k]; d = C[A[:, u], (k+1) % 3]-o; h = np.cross(d, e2); a = (e1*h).sum(1); f = 1/np.where(abs(a) < 1e-18, np.inf, a); s = o-t[:, 0]; uu = f*(s*h).sum(1); q = np.cross(s, e1); vv = f*(d*q).sum(1); w = f*(e2*q).sum(1); bad |= (uu > 0) & (vv > 0) & (uu+vv < 1) & (w > 0) & (w < 1) & (a != 0)
    return int(bad.sum())
def wall_error(X, T, g, b, I):
    """largest distance (mm) between the mesh nodes on the horn wall and the base horn's own surface, away from the re-made lip"""
    t = np.linspace(0, 1, I.shape[1]); u = np.linspace(0, 1, len(I)); D = make_interp_spline(t, make_interp_spline(u, I, k=3)(np.linspace(0, 1, 4*len(I))), k=3, axis=1)(np.linspace(0, 1, 6*len(t))); du, dv = np.gradient(D, axis=0), np.gradient(D, axis=1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-12)[..., None]
    q = X[np.unique(T[g == "horn"])]*1e3+[0, 0, b.z0]; e, k = cKDTree(D.reshape(-1, 3)).query(q); n = np.abs(((q-D.reshape(-1, 3)[k])*N.reshape(-1, 3)[k]).sum(1)); rim = cKDTree(b.horn[b.cut, -1]+[0, 0, b.z0]).query(q)[0] if b.cut.any() else np.full(len(q), 1e3); return float(n[rim > 1.7*b.p["r_cut"]].max())
def kinks(b):
    """how far each wall is from running into the front without a corner: largest and typical angle between wall and front along each rim, degrees"""
    out = {}
    for k, H in (("horn_to_front", b.horn), ("guide_to_front", b.guide)):
        if H is None: continue
        R = H[:, -1]; C = [make_interp_spline(np.arange(9.), H[i, -9:], k=3)(8., 1) for i in range(len(H))]; t = make_interp_spline(np.arange(float(len(R))), R, k=3)(np.arange(float(len(R))), 1); n = np.cross(C, t); n *= np.sign(n[:, 2:])/np.linalg.norm(n, axis=1)[:, None]; e = .5; x, y = R[:, 0], R[:, 1]; f = np.c_[-(b.front(x+e, y)-b.front(x-e, y))/2/e, -(b.front(x, y+e)-b.front(x, y-e))/2/e, np.ones(len(R))]; f /= np.linalg.norm(f, axis=1)[:, None]; g = np.degrees(np.arccos(np.clip((n*f).sum(1), -1, 1))); out[k] = [round(float(g.max()), 1), round(float(np.median(g)), 1)]
    return out
def save(d, X, T, g, meta):
    """solver mesh (mesh.msh + mesh_meta.json) and the facts beside it"""
    d = Path(d); d.mkdir(parents=True, exist_ok=True); G = np.array([TAG.get(k, 1) for k in g]); ss.write_mesh(d/"mesh.msh", X, T, G); info = dict(tags={str(t): int((G == t).sum()) for t in np.unique(G)}, half=True, quadrants=ss.HALF_QUADRANTS, symmetry_plane=ss.HALF_SYMMETRY_PLANE); ss._write_mesh_meta(d/"mesh.msh", info); np.savez_compressed(d/"faces.npz", X=X, T=T, g=g); (d/"body.json").write_text(json.dumps(meta, indent=1))
def check(X, T, g, b, I):
    a = ss.check_half_surface(X, T, "one body"); q = ss.triangle_quality(X, T); L = np.linalg.norm(X[T]-X[np.roll(T, 1, 1)], axis=2)*1e3; f = np.isin(g, ["horn", "front", "guide"]); return dict(nodes=len(X), triangles=len(T), closed=True, crossing_pairs=crossings(X, T), worst_triangle_quality=round(float(q.min()), 3), one_percent_quality=round(float(np.quantile(q, .01)), 3), horn_wall_error_mm=round(wall_error(X, T, g, b, I), 3),
        largest_side_front_mm=round(float(L[f].max()), 1), largest_side_mm=round(float(L.max()), 1), half_volume_l=round(a["signed_volume_m3"]*1e3, 1), joint_mm=b.joint_mm, corner_at_rim_deg_max_median=kinks(b))
if __name__ == "__main__":
    import time; k, out = sys.argv[1], Path(sys.argv[2]); size = float(sys.argv[3]) if len(sys.argv) > 3 else 14.; t = time.time(); I, name = horn_grid(); b = Body(SHAPES[k], I); print(k, "horn", name, json.dumps(b.facts()), flush=True); X, T, g = build(b, size, step=out/"body.step" if "--step" in sys.argv else None); c = check(X, T, g, b, I); save(out, X, T, g, dict(shape=k, horn=name, size_mm=size, p=b.p, facts=b.facts(), check=c)); print(k, json.dumps(c), round(time.time()-t), "s")
