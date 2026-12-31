"""Starting sizes for a one-surface speaker from a base horn, a woofer, a crossover and a box width. Rules only, no solve: use the result as a starting point and solve it.
sizing.py [--horn CONFIG_or_GRID] [--woofer 12PR300] [--fc 825] [--h 77 --v 53] [--width 500] [--height 950] [--spacing MM] [--wall DEG] [--fit] [--flat] [--json OUT.json]      prints every size with the reason for it
--fit scales horn, guide and box together to the crossover; without it the horn stays as it is. The horn sets the guide: same mouth width, side walls at the horn's half angle. The crossover sets the deepest guide and tells how low the two mouths can hold the angle. Which rules our solves back is in the README beside this folder."""
import sys, json, math, argparse; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; from scipy.special import j1; from scipy.optimize import brentq
C = 343.; DEEPEST = .18                                # m/s as the solver; deepest guide in wavelengths of the crossover: beyond it the woofer got too narrow and the horn's own beam suffered (first sweep, 75 mm at 825 Hz)
def keele_width(deg, f): """mm of mouth that holds `deg` (full angle) down to f, magazine form of Keele's rule"""; return 25400./(deg*f)*1e3
def piston_drop(r_mm, deg, f): """dB a flat round piston in an endless wall has lost at `deg` off axis"""; x = 2*math.pi*f/C*r_mm/1e3*math.sin(math.radians(deg)); return -20*math.log10(abs(2*j1(x)/x))
def guide_depth(gx, ring, wall_deg, rm): """how far back the cone sits when a straight wall at `wall_deg` from the axis runs from the woofer opening to a mouth of half width gx with lip radius rm"""; t = math.radians(wall_deg); return (gx-ring-rm*math.cos(t))/math.tan(t)+rm*(1-math.sin(t))
def fit(I, fc, deg): """horn scale at which its mouth is as wide as Keele asks for"""; return round(keele_width(deg, fc)/(2*float(I[np.arange(len(I)), I[..., 2].argmax(1), 0].max())), 3)
def width_for(I, side=36.): """box width that leaves room for horn mouth, land and edge turn, rounded up to 10 mm"""; return 10.*math.ceil((2*float(I[np.arange(len(I)), I[..., 2].argmax(1), 0].max())+2*(side+7))/10)
def crest(I, z0, y, r_cut):
    """depth behind the front (mm, negative) of the ridge left when the horn's bottom wall is cut so that its lip ends at height y"""
    q = I[-1]; j = int(q[:, 2].argmax()); T = np.gradient(q[:j+1], axis=0); th = np.arctan2(T[:, 1], T[:, 2]); E = q[:j+1, 1]+r_cut*np.cos(th); k = np.flatnonzero((E >= y) & (q[:j+1, 2] > .3*z0)); return 0. if not len(k) else float(q[k[0], 2]-z0+r_cut*(1-np.sin(th[k[0]])))
def layout(I, woofer="12PR300", fc=825., cov=(77., 53.), W=500., S=None, guide=True, wall_deg=None, H=950., D=420., side=36., land=8., rm=30., port_r=30.):
    """parameters for one_body.Body plus a list of (what, value, why)"""
    import one_body as ob; w = ob.WOOFERS[woofer]; R = I[np.arange(len(I)), I[..., 2].argmax(1)]; z0 = float(R[-1, 2]); hx, hy = float(R[:, 0].max()), float(R[-1, 1]); why = []; say = lambda a, b, c: why.append((a, b, c)); mm = lambda v: f"{v:.0f} mm"; ring = w["ring"]; room = W/2-hx
    if room < 12: raise ValueError(f"box too narrow for this horn: horn front {2*hx:.0f} mm, box {W:.0f} mm, it needs {2*hx+24:.0f} or more")
    a = min(side, room-6); say("edge turn", mm(a), f"box {W:.0f} less horn front {2*hx:.0f} leaves {room:.0f} mm each side"); limit = W/2-a-7
    natural = hy+land+9+ring+2; S = natural if S is None else float(S); say("spacing", mm(S), f"horn half height {hy:.0f} + strip {land:.0f} + guide's top wall 9 + woofer opening {ring:.0f} = {natural:.0f}"+("" if S > natural-1 else ". Closer cuts the horn's lower lip"))
    say("horn holds", f"{cov[0]:.0f} deg to {25400e3/(cov[0]*2*hx):.0f} Hz", f"mouth {2*hx:.0f} mm wide (Keele). For {fc:.0f} Hz it would need {keele_width(cov[0], fc):.0f}"); say("bare cone", f"-{piston_drop(w['rc'], cov[0]/2, fc):.1f} dB", f"what a flat {2*w['rc']:.0f} mm piston has lost at {cov[0]/2:.0f} deg and {fc:.0f} Hz. A horn holding its angle has lost 6")
    p = dict(woofer=woofer, W=W, D=D, S=S, a=a, a_low=a, b=150., r_in=max(120.-a, 24.), top=hy+8.4+a, land=land, rm=rm, port_r=port_r); low = w["rc"]
    if guide:
        gx = min(hx, limit); say("guide mouth", f"{2*gx:.0f} mm wide", "as wide as the horn's" if gx > hx-1 else f"horn front is {2*hx:.0f}, the box allows {2*limit:.0f}"); gt = S-hy-land-1. if S > natural-1 else ring+9; cap = DEEPEST*C/fc*1e3; wall = cov[0]/2 if wall_deg is None else wall_deg
        if gx-ring-rm*math.cos(math.radians(wall)) < 3: raise ValueError(f"no room for a guide: woofer opening {2*ring:.0f} mm, guide mouth {2*gx:.0f}. This cone is as wide as the horn, leave the front flat")
        d = guide_depth(gx, ring, wall, rm); t = f"side walls {wall:.0f} deg from the axis, "+("half the horn's angle" if wall_deg is None else "as given")
        if d > cap and wall_deg is None: wall = brentq(lambda q: guide_depth(gx, ring, q, rm)-cap, wall, 85.); d = cap; t = f"{DEEPEST} wavelength at {fc:.0f} Hz is the limit, so the side walls open to {wall:.0f} deg"
        ridge = -crest(I, z0, S-gt-land, 10.) if S < natural-1 else 0.
        if ridge and d < ridge+22: d = ridge+22; t = f"the ridge between horn and woofer lies {ridge:.0f} mm behind the front, the cone goes 22 mm deeper"
        say("cone set back", mm(d), t); p.update(d=d, gx=gx, gt=gt, gb=gx); low = gx
    top_port = -S-low-25-port_r; need = p["top"]-(top_port-port_r-a-30); p["H"] = max(H, math.ceil(need)); p["port_y"] = (top_port+p["top"]-p["H"]+port_r+a+30)/2; say("box", f"{W:.0f} x {p['H']:.0f} x {D:.0f} mm", "as given" if p["H"] == H else f"{H:.0f} mm is too low for horn, woofer and port"); return p, why
HOST = "docs/evidence/spline_handles_2026-12-26/configs/h15_fav13_wide.yaml"
def options():
    q = argparse.ArgumentParser(); [q.add_argument("--"+k, type=float, default=v) for k, v in dict(fc=825., h=77., v=53., width=500., height=950.).items()]; q.add_argument("--horn"); q.add_argument("--woofer", default="12PR300"); q.add_argument("--spacing", type=float); q.add_argument("--wall", type=float); q.add_argument("--flat", action="store_true"); q.add_argument("--fit", action="store_true"); q.add_argument("--json"); return q
def base(a):
    """horn grid, its name, its scale and the box width for one set of options"""
    import one_body as ob; I, name = ob.horn_grid(a.horn or ob.HOST); k = fit(I, a.fc, a.h) if a.fit else 1.; W = a.width
    if a.fit: I, name = ob.horn_grid(a.horn or ob.HOST, k); W = width_for(I); print(f"horn scaled by {k:.2f} so that its mouth holds {a.h:.0f} deg down to {a.fc:.0f} Hz, box {W:.0f} mm wide")
    return I, name, k, W
if __name__ == "__main__":
    import one_body as ob; a = options().parse_args(); I, name, k, W = base(a); p, why = layout(I, a.woofer, a.fc, (a.h, a.v), W, a.spacing, not a.flat, a.wall, a.height); print(f"horn {name}, {a.woofer}, crossover {a.fc:.0f} Hz, {a.h:.0f} x {a.v:.0f} deg\n"); [print(f"{x:14s} {y:22s} {z}") for x, y, z in why]; f = ob.Body(p, I).facts(); print(f"\nwoofer basket to horn wall {f['basket_to_horn_air_side_mm']:.0f} mm, 8 mm skin included. Lowest point between the two mouths {f['lowest_point_between_rims_mm']:.0f} mm")
    if a.json: Path(a.json).write_text(json.dumps(dict(p, horn=str(a.horn or HOST), horn_scale=k, fc=a.fc), indent=1))
