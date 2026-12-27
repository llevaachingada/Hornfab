"""Starting sizes for a one-surface speaker from a base horn, a woofer, a crossover and a box width. Rules only, no solve: use the result as a starting point and solve it.
sizing.py [--horn CONFIG_or_GRID] [--woofer 12PR300] [--fc 825] [--h 77 --v 53] [--width 500] [--spacing auto|MM] [--guide auto|none]      prints the numbers and the reason for each
Every rule is textbook geometry or a plain consequence of the horn's own shape; which of them the solver confirmed is in the README beside this folder."""
import sys, json, math, argparse; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; from scipy.special import j1; from scipy.optimize import brentq
C = 343.                                               # m/s, as the solver
def line_width(deg, f): """width (mm) an evenly driven straight aperture needs to be 6 dB down at +-deg/2: 0.603 wavelength / sin(deg/2). Keele's 25 400 / (deg x Hz) metres is the same rule for ordinary angles."""; return .6034*C/f/math.sin(math.radians(deg/2))*1e3
def keele_width(deg, f): return 25400./(deg*f)*1e3
def piston_drop(r_mm, deg, f): """dB a flat round piston in a big flat wall has lost at `deg` off axis"""; x = 2*math.pi*f/C*r_mm/1e3*math.sin(math.radians(deg)); return -20*math.log10(abs(2*j1(x)/x))
def guide_depth(gx, ring, wall_deg, rm): """how far back the cone must sit for a straight wall of `wall_deg` (from the axis) to run from the ring to a mouth half width gx with a lip of radius rm"""; t = math.radians(wall_deg); return (gx-ring-rm*math.cos(t))/math.tan(t)+rm*(1-math.sin(t))
def crest(I, z0, y, r_cut):
    """depth behind the front (mm, negative) of the ridge left when the horn's bottom wall is cut so that its lip ends at height y below the horn axis"""
    q = I[-1]; j = int(q[:, 2].argmax()); T = np.gradient(q[:j+1], axis=0); th = np.arctan2(T[:, 1], T[:, 2]); E = q[:j+1, 1]+r_cut*np.cos(th); k = np.flatnonzero((E >= y) & (q[:j+1, 2] > .3*z0)); return 0. if not len(k) else float(q[k[0], 2]-z0+r_cut*(1-np.sin(th[k[0]])))
def layout(I, woofer="12PR300", fc=825., cov=(77., 53.), W=500., S=None, guide=True, wall_deg=None, side=36., land=8., rm=30., top_gap=8.4, D=420., H=None):
    """parameters for one_body.Body plus a list of (what, value, why)"""
    import one_body as ob; w = ob.WOOFERS[woofer]; j = I[..., 2].argmax(1); R = I[np.arange(len(I)), j]; z0 = float(R[-1, 2]); hx, hy = float(R[:, 0].max()), float(R[-1, 1]); why = []; say = lambda a, b, c: why.append((a, b, c))
    room = W/2-hx; a = min(side, room-6); say("side turn", f"{a:.0f} mm", f"box half width {W/2:.0f} less horn rim {hx:.0f} leaves {room:.0f} mm")
    if a < 6: raise ValueError(f"box too narrow for this horn: rim {2*hx:.0f} mm, box {W:.0f} mm")
    ring = w["ring"]; wall_top = 9.; natural = hy+land+wall_top+ring+2.; S = natural if S is None else float(S); say("spacing", f"{S:.0f} mm", f"horn rim {hy:.0f} + strip {land:.0f} + guide's top wall {wall_top:.0f} + cone opening {ring:.0f} is {natural:.0f}; closer than that cuts the horn's bottom lip")
    p = dict(woofer=woofer, W=W, D=D, S=S, a=a, a_low=a, b=150., r_in=max(120.-a, 24.), top=hy+top_gap+a, land=land, rm=rm)
    need = keele_width(cov[0], fc)/2; gx = min(need, W/2-a-7); say("guide mouth", f"{2*gx:.0f} mm wide", f"holding {cov[0]:.0f} deg down to {fc:.0f} Hz needs {2*need:.0f} mm (Keele)"+("" if gx >= need-1 else f"; the box only allows {2*gx:.0f}, which holds it to about {25400./(cov[0]*2*gx/1e3):.0f} Hz"))
    say("bare cone", f"-{piston_drop(w['rc'], cov[0]/2, fc):.1f} dB", f"what a flat {2*w['rc']:.0f} mm piston has lost at {cov[0]/2:.0f} deg and {fc:.0f} Hz; the horn is 6 dB down there by definition")
    if not guide: p.update(d=0.); return p, why
    gt = S-hy-land-1. if S >= natural-.5 else ring+wall_top; wall = cov[0]/2 if wall_deg is None else wall_deg; d = guide_depth(gx, ring, wall, rm); say("guide wall", f"{wall:.0f} deg from the axis", "half the horn's horizontal angle" if wall_deg is None else "given")
    ridge = crest(I, z0, S-gt-land, 10.) if S < natural-.5 else 0.; low = -ridge+22. if ridge else 0.
    if d < low: d = low; say("cone set back", f"{d:.0f} mm", f"the ridge between horn and woofer sits {-ridge:.0f} mm behind the front, the cone must be deeper")
    else: say("cone set back", f"{d:.0f} mm", "follows from mouth, cone opening and wall angle")
    gx = max(gx, ring+14.); p.update(d=d, gx=gx, gt=gt, gb=max(gx, ring+14.)); H = H or p["top"]+S+max(p["gb"]+60+120, 465.); p.update(H=round(H), port_y=round(p["top"]-H+195.)); say("box", f"{W:.0f} x {p['H']:.0f} x {D:.0f} mm", "height leaves room for the port below the guide"); return p, why
if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument("--horn"); q.add_argument("--woofer", default="12PR300"); q.add_argument("--fc", type=float, default=825.); q.add_argument("--h", type=float, default=77.); q.add_argument("--v", type=float, default=53.); q.add_argument("--width", type=float, default=500.); q.add_argument("--spacing", default="auto"); q.add_argument("--guide", default="auto"); q.add_argument("--wall", type=float); q.add_argument("--json"); a = q.parse_args()
    import one_body as ob; I, name = ob.horn_grid(a.horn or ob.HOST); p, why = layout(I, a.woofer, a.fc, (a.h, a.v), a.width, None if a.spacing == "auto" else float(a.spacing), a.guide != "none", a.wall); print(f"horn {name}, {a.woofer}, crossover {a.fc:.0f} Hz, {a.h:.0f} x {a.v:.0f} deg, box {a.width:.0f} mm\n"); [print(f"{x:16s} {y:22s} {z}") for x, y, z in why]; b = ob.Body(p, I); print("\nfacts", json.dumps(b.facts()))
    if a.json: Path(a.json).write_text(json.dumps(p, indent=1))
