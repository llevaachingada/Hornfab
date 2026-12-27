"""Judge complete one-surface speakers from speaker.py solves with the repository's own crossover engine (reference_speaker_2026-12-14/scripts: final220.solve_g and row, which call speaker_score). No new score.
judge.py OUTDIR SHAPE [SHAPE ...] [--fx=800,850]     writes OUTDIR/judge.json and prints one line per shape
Horn above 4 kHz: the same body's own throat solve, where the old speakers used the horn alone. Fields are stored as the solver gives them; the throat channel is scaled from the meshed throat (a polygon) to the true circle."""
import sys, json, itertools, types; from pathlib import Path; HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; [sys.path.insert(0, str(p)) for p in (ROOT, ROOT/"docs/evidence/reference_speaker_2026-12-14/scripts", HERE)]; import numpy as np, polar_tools as pt
RHOC = 1.2041*343.; SLOPES = [("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.), ("LR4", "LR4", 1.), ("LR4", "LR4", -1.)]
META = dict(angle_convention="ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical", balloon_layout="theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; NOT equal-area: weight by sin(theta)")
def fields(d):
    """all bands of one shape joined: f, channels throat/cone/port (cone and port silent where not solved)"""
    o = []
    for band in ("low", "mid", "high", "top"):
        p = Path(d)/band
        if not (p/"fields.npz").exists(): continue
        z = np.load(p/"fields.npz"); b = json.loads((p/"body.json").read_text()); r = b["throat_radius_mm"]/1e3; k = np.pi*r*r/float(z["tag_areas_m2"][0]); k = k if .5 < k < 1.9 else k/2; n = len(z["freqs_hz"]); P = np.zeros((n, 3, 2, len(z["angles_deg"])), complex); B = np.zeros((n, 3, len(z["balloon_dirs"])), complex); c = z["pressure"].shape[1]; P[:, :c] = z["pressure"]; B[:, :c] = z["balloon_pressure"]; P[:, 0] *= k; B[:, 0] *= k
        w = 2*np.pi*z["freqs_hz"]; o.append((z["freqs_hz"], P, B, z["impedance"][:, 0, 0]*w/(1j*RHOC), z["tag_areas_m2"], [band]*n, z["angles_deg"], z["balloon_dirs"], k))
    f = np.concatenate([x[0] for x in o]); s = np.argsort(f); return dict(f=f[s], a=o[0][6], dirs=o[0][7], p=np.concatenate([x[1] for x in o])[s], b=np.concatenate([x[2] for x in o])[s], z=np.concatenate([x[3] for x in o])[s], area=o[0][4], band=np.concatenate([x[5] for x in o])[s], scale=[round(x[8], 4) for x in o])
def case(d, F):
    """the two files the repository's engine reads: the speaker up to 4 kHz, and the horn channel of the same body above"""
    d = Path(d); c, h = d/"case", d/"stand"; [x.mkdir(exist_ok=True) for x in (c, h)]; lo = np.isin(F["band"], ["low", "mid"]); np.savez(c/"fields.npz", freqs_hz=F["f"][lo], angles_deg=F["a"], channel_tags=np.array([2, 3, 4]), pressure=F["p"][lo], balloon_dirs=F["dirs"], balloon_pressure=F["b"][lo], impedance=np.zeros((lo.sum(), 3, 3)))
    (c/"case.json").write_text(json.dumps(dict(schema="one_surface_research", status="solved", design_hash="one_body_"+d.name, distance_m=10., frame_origin_m=[0., 0., 0.], tag_areas_m2={"2": float(F["area"][0]), "3": float(F["area"][1])}, solver_meta=META, mesh=dict(sha256=d.name))))
    p = F["p"][~lo, 0]; np.savez(h/"response.npz", freqs_hz=F["f"][~lo], h_angles_deg=F["a"], v_angles_deg=F["a"], p_h=p[:, 0], p_v=p[:, 1], p_balloon=F["b"][~lo, 0], balloon_dirs=F["dirs"], spl_h_db=pt.db(p[:, 0]), spl_v_db=pt.db(p[:, 1]), z_throat=F["z"][~lo], meta=json.dumps(dict(META, distance_m=10.))); (h/"metrics.json").write_text("{}"); return c, h
def diagonal(F, T):
    """-6 dB width in the plane 45 degrees between H and V, read from the balloon"""
    d = F["dirs"]; th = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); ph = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360; o = []; near = lambda q: np.flatnonzero((abs(ph-q) < 3.1) & (th > .1)); on = int(np.argmin(th))
    for t in T: o.append(sum((lambda k: pt.edge(np.r_[0, th[k]], np.r_[pt.db(t[on]), pt.db(t[k])], 1))(near(q)) for q in (45., 225.)))
    return np.array(o)
def loading(f, z, r_mm, lo=.8, hi=1.6, fx=825., ref_mm=18., curve=False, grid=None):
    """driver output against a perfect load on a throat of radius ref_mm (dB, middle of 8 inferred 36 mm drivers, tools/analysis/xo_loading_report.py), mean over lo..hi x crossover: without and with credit above perfect. curve = the 21 values themselves. grid = other frequencies"""
    import tools.analysis.xo_loading_report as X; from hornlab_search.driver import compression as C; area = [0.]; keep = C.throat_area_m2, C.onaxis_pressure_per_accel
    C.throat_area_m2 = lambda r: area[0]; C.onaxis_pressure_per_accel = lambda r: np.ones(len(r.freqs_hz)); g = np.geomspace(lo*fx, hi*fx, 21) if grid is None else grid; Z = np.interp(np.log(g), np.log(f), z.real)+1j*np.interp(np.log(g), np.log(f), z.imag); D = [C.CompressionDriver.from_dict(dict(name="b", **X.BRACKET_FIXED, **dict(zip(X.BRACKET, c)))) for c in itertools.product(*X.BRACKET.values())][::4]
    def w(d, q, a): area[0] = a; return C.drive(d, types.SimpleNamespace(z_throat=q, freqs_hz=g, meta={"distance_m": 2.}, p_h=None, axis_index=0))["acoustic_power_w"]
    try: m = np.median([10*np.log10(w(d, Z, np.pi*(r_mm/1e3)**2)/w(d, np.ones(len(g), complex), np.pi*(ref_mm/1e3)**2)) for d in D], 0)
    finally: C.throat_area_m2, C.onaxis_pressure_per_accel = keep
    return m if curve else (float(np.minimum(m, 0).mean()), float(m.mean()))
ARCHIVE = (lambda g: g[(g >= 660) & (g <= 1320)])(np.geomspace(500, 5600, 71))      # the frequencies behind the stored-horn charts (682-1314 Hz)
def wob(f, w, lo, hi): g = np.geomspace(lo, hi, 60); y = np.interp(np.log(g), np.log(f), w); return float(y.mean()), float(y.std())
def one(a):
    d, fx, sl = a; import final220 as Q; from speaker_loop_score import load
    try: c = load(str(Path(d)/"case"), str(Path(d)/"stand")); p = Q.solve_g(c, float(fx), sl, 10., 3); return dict(Q.row(c, p), d=str(d), fx_target=fx, slopes="/".join(map(str, sl)), setting={k: (v if isinstance(v, (str, tuple)) else float(v)) for k, v in p.items()})
    except Exception as e: return dict(d=str(d), fx_target=fx, slopes=str(sl), error=repr(e)[:300])
def room(d, p):
    """the three parts of the repository's speaker score at one setting (on-axis bumps, in-room bumps, in-room curve off a straight line) and the in-room curve itself"""
    from overall220 import W3; from speaker_loop_score import load; c = load(str(Path(d)/"case"), str(Path(d)/"stand")); C = c.curves(p, np.zeros(1), np.zeros(1)); e = c.eq(C["lw"]); pir = 10*np.log10(.12*10**(C["lw"]/10)+.44*10**(C["er"]/10)+.44*10**(C["sp"]/10))+e; a, b = (C["on"]+e)@c.S, pir@c.S; n = lambda v: float(abs(v.reshape(1, c.nb, 10)-v.reshape(1, c.nb, 10).mean(2, keepdims=True)).mean())
    f = np.r_[c.f, c.hf]; o = np.argsort(f); return dict(spk_on_axis=W3[0]*n(a), spk_room_bumps=W3[1]*n(b), spk_room_line=float(W3[2]*np.sqrt(((b@c.P.T)**2).mean())), room_f=f[o].tolist(), room_db=pir[0][o].round(2).tolist())
def total(F, p):
    """the whole speaker with one filter setting, all stored directions (causal phase, as xo220)"""
    from hornlab_search.meh import dsp as md; O = {"LR2": 2, "LR4": 4, "LR8": 8}; f = F["f"]; i0 = int(np.argmin(abs(F["a"]))); P, B = F["p"].conj(), F["b"].conj(); lo = np.isin(F["band"], ["low", "mid"]); n = int(np.flatnonzero(lo)[np.argmin(abs(f[lo]-p["fref"]))]); h = md.lr(f, p["fh"], O[p["sh"]], "hp")*10**(p["gain"]/20)/abs(P[n, 0, 0, i0]); w = md.lr(f, p["fw"], O[p["sw"]], "lp")*p["pol"]*np.exp(-2j*np.pi*f*p["delay"]*1e-3)/abs(P[n, 1, 0, i0])
    return P[:, 0]*h[:, None, None]+P[:, 1]*w[:, None, None], B[:, 0]*h[:, None]+B[:, 1]*w[:, None]
def read(d, F, r):
    """one shape with its best filter: everything in the shape-test table"""
    p = r["setting"]; T, B = total(F, p); f = F["f"]; W = {k: np.array([pt.width(F["a"], T[i, j]) for i in range(len(f))]) for j, k in enumerate("HV")}; W["D"] = diagonal(F, B); top = float(f[-1]); hw, ww = (np.array([pt.width(F["a"], F["p"][i, s, 0]) for i in range(len(f))]) for s in (0, 1)); r0 = json.loads((Path(d)/"low/body.json").read_text())["throat_radius_mm"]; q = dict(f=f, a=F["a"], p=F["p"]); L = loading(f, F["z"], r0)
    o = dict(shape=Path(d).name, fx=r["fx"], slopes=r["slopes"], L_nom=r["L_nom"], L_mean=r["L_mean"], dip20_nom=r["sym_nom"], dip20_tol=r["sym_tol"], dip_deg=r["sym_deg"], dip_f=r["sym_f"], delay_ms=p["delay"], load_db=L[0], load_open_db=L[1], load_as_in_archive_chart_db=loading(f, F["z"], r0, grid=ARCHIVE)[1], R841=float(np.interp(841, f, F["z"].real)), match_H=pt.match(q, 600, 1200, 0, 40.), top_hz=top, H=W["H"].round(1).tolist(), V=W["V"].round(1).tolist(), D=W["D"].round(1).tolist(), horn_H=hw.round(1).tolist(), woofer_H=ww.round(1).tolist(), f=f.tolist(), setting=p)
    for k, lo in (("H", 1200.), ("V", 1600.), ("D", 1600.)): o[k+"_mean"], o[k+"_wobble"] = wob(f, W[k], lo, top)
    o["H_500_1200"] = wob(f, W["H"], 500, 1200); return dict(o, **room(d, p))
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor; out = Path(sys.argv[1]); names = [x for x in sys.argv[2:] if not x.startswith("--")]; fxs = next(([float(v) for v in x[5:].split(",")] for x in sys.argv if x.startswith("--fx=")), [800., 850.]); G = {}
    for n in names: G[n] = fields(out/n); case(out/n, G[n])
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, [(out/n, fx, s) for n in names for fx in fxs for s in SLOPES]))
    res = []
    for n in names:
        ok = [r for r in R if r["d"] == str(out/n) and "error" not in r and r["sym_tol"] <= 6.1 and abs(r["fx"]/r["fx_target"]-1) < .03]; al = [r for r in R if r["d"] == str(out/n) and "error" not in r]; er = [r["error"] for r in R if r["d"] == str(out/n) and "error" in r]
        if not al: print(n, "FAILED", er[:1]); continue
        r = min(ok or al, key=lambda r: r["L_mean"]); o = read(out/n, G[n], r); o["settings_inside_6_db"] = len(ok); res.append(o); print(f"{n:16s} L {o['L_mean']:.2f} (on axis {o['spk_on_axis']:.2f}, room bumps {o['spk_room_bumps']:.2f}, room line {o['spk_room_line']:.2f}) | H {o['H_mean']:.0f} +-{o['H_wobble']:.1f} V {o['V_mean']:.0f} +-{o['V_wobble']:.1f} D {o['D_mean']:.0f} +-{o['D_wobble']:.1f} | dip20 {o['dip20_nom']:.1f} ({o['dip20_tol']:.1f} worst) | load {o['load_db']:.2f} dB R841 {o['R841']:.2f} | match {o['match_H']:.2f} | fx {o['fx']:.0f} {o['slopes']} | {len(ok)} of {len(fxs)*len(SLOPES)} settings pass", er[:1] or "", flush=True)
    f = out/"judge.json"; old = {x["shape"]: x for x in json.loads(f.read_text())} if f.exists() else {}; old.update({x["shape"]: x for x in res}); f.write_text(json.dumps(list(old.values()), indent=1))
