"""Repo CMA-ES (hornlab-search search) with a HANDOFF-AWARE horn fitness, registered in this process only (no shared code is edited).
Owner direction 2026-12-16 02:04: horizontal must be free to widen below about 1.2-1.5 kHz so the horn meets the woofer. home_w1_12k7_v1 instead holds one H angle from 900 Hz.

home_handoff_12k7_r1 (research id; never rank it against home_w1_*, J or L_spk):
  = home_w1_12k7_v1 formula with the H constant-angle band starting at 1500 Hz (V unchanged from 1600 Hz)
  + 0.5 * rms(shortfall)/15 deg,  800-1500 Hz, log-frequency mean;  shortfall = max(0, floor(f) - H width);  floor = 75 deg at 1500 Hz rising (log f) to 110 deg at 900 Hz and held below.
Wide is never penalised below 1500 Hz. The floor stays under both measured woofer widths (900 Hz: 173 deg 10-inch, 141 deg 12-inch; they cross the horn near 1.35-1.5 kHz).
home_handoff_12k7_r2 (owner 2026-12-16 02:43; separate id, never rank against r1):
  = home_w1_12k7_v1 formula, H constant-angle band from 1500 Hz, V from 2000 Hz (a mouth short enough to clear the woofer cannot hold 50 deg lower)
  + rms(horn - woofer)/2 dB over 800-1500 Hz and 20..60 deg horizontal, levels re on-axis; woofer = mean of the installed 10- and 12-inch curves (data/handoff/woofer_h_ref.npz)
  + the brief's soft size cost, with the height target set by woofer clearance (brief_handoff2_*: free to 200 mm, 0.17 at 230, 0.67 at 260, 1.67 at 300 mm).
home_handoff_12k7_r3v50 / r3v60 (owner 2026-12-16 02:51: 60 deg vertical option, throat loading matters): r2 with
  V window 45-55 or 55-65 deg; throat load deficit (Re z under 0.5, 900-5600 Hz) counted at 2/3 instead of 1/3; and a resonance guard 0.5 * max(0, max Re z - 1.3), 700-2000 Hz,
  so a narrow neck that merely rings near the crossover cannot buy the loading term.
home_handoff_16k_r4v50 / r4v60 (owner 2026-12-16 08:04: push the top octave, look to 16 kHz): r3 + (hold_H + hold_V)/2, hold = rms over 8-16 kHz (log f, to the top solved) of (width - the plane's own 2-8 kHz mean) / 3 deg.
..._x18: the same score for a 1-inch horn solved as its exact 36 mm enlargement (lengths * 18/12.7, frequencies * 12.7/18); frequencies are mapped back before scoring. Stored sizes and Hz of such runs are the ENLARGED ones.
Usage: handoff_cma.py <any hornlab-search arguments>   |   handoff_cma.py rescore <response.npz dir> ..."""
import sys, types, numpy as np; from dataclasses import replace; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent)); import native_pinch; from hornlab_search import config as C; from hornlab_search.search import home_fitness as HF
ID = "home_handoff_12k7_r1"; BASE = HF.FITNESS_ID_12K7; ONSET = 1500.; _orig, _load = HF.home_w1_fitness, C.load_config
HF.POLICIES[ID] = replace(HF.HOME_POLICY_12K7, h=replace(HF.HOME_POLICY_12K7.h, band_lo_hz=ONSET))
ID2 = "home_handoff_12k7_r2"; HF.POLICIES[ID2] = replace(HF.HOME_POLICY_12K7, h=replace(HF.HOME_POLICY_12K7.h, band_lo_hz=ONSET), v=replace(HF.HOME_POLICY_12K7.v, band_lo_hz=2000.)); R3 = ("home_handoff_12k7_r3v50", "home_handoff_12k7_r3v60"); R4 = tuple(i.replace("12k7_r3", "16k_r4") for i in R3); X18 = tuple(i+"_x18" for i in R3+R4); SX = 12.7/18; IDS = (ID, ID2)+R3+R4+X18
for _i, _lo in zip(R3, (45., 55.)): HF.POLICIES[_i] = replace(HF.POLICIES[ID2], v=replace(HF.POLICIES[ID2].v, angle_lo_deg=_lo, angle_hi_deg=_lo+10))
REF = np.load(Path(__file__).resolve().parents[1]/"data/handoff/woofer_h_ref.npz")
def mismatch(resp, key="ref"):
    """rms dB between the horn and woofer horizontal off-axis levels, 800-1500 Hz, 20-60 deg"""
    from scipy.interpolate import RegularGridInterpolator as RI; f, a = np.asarray(resp.freqs_hz, float), np.asarray(resp.h_angles_deg, float); L = np.asarray(resp.spl_h_db, float); L = L-L[:, [int(np.argmin(abs(a)))]]; L = (L+L[:, ::-1])/2 if np.allclose(a, -a[::-1]) else L
    return float(np.sqrt(np.mean((RI((np.log(f), a), L)(np.stack(np.meshgrid(np.log(REF["freqs_hz"]), REF["angles_deg"], indexing="ij"), -1))-REF[key])**2)))
def floor_deg(f): return np.interp(np.log(f), np.log([900., ONSET]), [110., 75.])
def width(f, a, S):
    o = []
    for s in np.asarray(S, float):
        n = s-s[int(np.argmin(abs(a)))]; t = 0.
        for side in (a >= 0, a <= 0):
            x, v = abs(a[side]), n[side]; k = np.argsort(x); x, v = x[k], v[k]; j = np.flatnonzero(v < -6); t += x[-1] if not len(j) else x[j[0]-1]+(x[j[0]]-x[j[0]-1])*(-6-v[j[0]-1])/(v[j[0]]-v[j[0]-1])
        o.append(t)
    return np.array(o)
def hold(f, a, S):
    w = width(f, a, S); L = np.log(f); m = np.interp(np.log(np.geomspace(2000., 8000., 60)), L, w).mean(); g = np.geomspace(8000., min(16000., f[-1]), 60); return float(np.sqrt(np.mean((np.interp(np.log(g), L, w)-m)**2))), float(w[-1])
def fitness(resp, size_penalty=0., *, fitness_id=HF.FITNESS_ID):
    if fitness_id in R4:
        v, t = fitness(resp, size_penalty, fitness_id=R3[R4.index(fitness_id)]); t["fitness_id"] = fitness_id
        if v >= HF.UNMEASURED_FITNESS: return v, t
        f = np.asarray(resp.freqs_hz, float); (h, ht), (u, ut) = (hold(f, np.asarray(x, float), y) for x, y in ((resp.h_angles_deg, resp.spl_h_db), (resp.v_angles_deg, resp.spl_v_db))); e = (h+u)/6.
        t.update(top_hold_h_deg=h, top_hold_v_deg=u, top_h_deg=ht, top_v_deg=ut, top_hz=float(f[-1]), fit_top=e, fit_raw=t["fit_raw"]+e); return float(min(t["fit_raw"], HF.FITNESS_CAP)), t
    if fitness_id in X18:
        q = types.SimpleNamespace(**{k: getattr(resp, k) for k in ("h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db")}, z_throat=getattr(resp, "z_throat", None), freqs_hz=np.round(np.asarray(resp.freqs_hz, float)/SX, 2)); v, t = fitness(q, size_penalty, fitness_id=fitness_id[:-4]); t["fitness_id"] = fitness_id; return v, t
    v, t = _orig(resp, size_penalty, fitness_id=fitness_id)
    if fitness_id not in IDS or v >= HF.UNMEASURED_FITNESS: return v, t
    f = np.asarray(resp.freqs_hz, float); w = width(f, np.asarray(resp.h_angles_deg, float), resp.spl_h_db); g = np.geomspace(800., ONSET, 60); wg = np.interp(np.log(g), np.log(f), w); sh = np.maximum(0, floor_deg(g)-wg); h = .5*float(np.sqrt(np.mean(sh**2)))/15.
    if fitness_id != ID: m = mismatch(resp); h = m/2.; t.update(handoff_rms_db=m, handoff_rms10_db=mismatch(resp, "w10"), handoff_rms12_db=mismatch(resp, "w12"))
    if fitness_id in R3:
        z = getattr(resp, "z_throat", None); x = HF.LOAD_WEIGHT*(t["fit_load"] or 0.); pk = 0.
        if z is not None: q = np.real(np.asarray(z)); k = (f >= 700) & (f <= 2000); pk = .5*max(0., float(q[k].max())-1.3); t.update(rez_830=float(np.interp(np.log(830.), np.log(f), q)), rez_max=float(q[k].max()))
        t.update(fit_load_extra=x, fit_resonance=pk); h += x+pk
    t.update(HF.hf_hold(resp)); t.update(fit_handoff=h, handoff_h900_deg=float(np.interp(np.log(900.), np.log(f), w)), handoff_h1200_deg=float(np.interp(np.log(1200.), np.log(f), w)), fit_raw=t["fit_raw"]+h); return float(min(t["fit_raw"], HF.FITNESS_CAP)), t
for _i, _j in zip(R4, R3): HF.POLICIES[_i] = HF.POLICIES[_j]
for _i in X18: HF.POLICIES[_i] = HF.POLICIES[_i[:-4]]
HF.home_w1_fitness = fitness
def load_config(path, *a, **k):
    """a config that asks for ID is validated as its base id, then labelled ID again (config snapshot, run.json and spec hash all carry ID)"""
    import yaml, inspect, re; src = Path(path); tx = src.read_text(encoding="utf8"); ident = next((i for i in IDS if f"fitness: {i}\n" in tx), None)
    if ident is None: return _load(path, *a, **k)
    tmp = src.with_name("_base_"+src.name); tmp.write_text(tx.replace(f"fitness: {ident}", f"fitness: {BASE}"), encoding="utf8"); cfg = _load(tmp, *a, **k); cfg.search.fitness = ident; cfg.raw["search"]["fitness"] = ident; return cfg
C.load_config = load_config
def rescore(d, fid=ID, size=0.):
    z = np.load(Path(d)/"response.npz"); r = types.SimpleNamespace(**{k: z[k] for k in z.files}); r.z_throat = next((z[k] for k in ("z_throat", "z_throat_norm", "impedance") if k in z.files), None); return fitness(r, size, fitness_id=fid), _orig(r, fitness_id=BASE)
if __name__ == "__main__":
    if sys.argv[1] == "rescore":
        for d in sys.argv[2:]: (n, t), (o, _) = rescore(d); print(Path(d).name, f"new {n:.2f} old {o:.2f} | H {t['w1_h_mean_deg']:.1f}/{t['w1_h_rms_deg']:.2f} V {t['w1_v_mean_deg']:.1f}/{t['w1_v_rms_deg']:.2f} load {t['fit_load']:.2f} handoff {t['fit_handoff']:.2f} H900 {t['handoff_h900_deg']:.0f} H1200 {t['handoff_h1200_deg']:.0f}")
    else:
        from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))
