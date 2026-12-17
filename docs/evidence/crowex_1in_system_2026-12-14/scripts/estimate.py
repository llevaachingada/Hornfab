"""SCREENING ESTIMATE, not an installed solve: a solved woofer field from a donor case + a standalone horn field moved to a pose.
Ignores horn/cabinet scattering changes and woofer shadowing. Validated on solved cases before use."""
import sys, json, copy, glob; from pathlib import Path; from types import SimpleNamespace as NS
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/scripts"))
from hornlab_search.system import alignment_study as A, speaker_score as ss
C = 343.0; CASES = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"; FC = (800., 900., 1000., 1100., 1200.)
ctx_of = {}
def ctx(d):
    d = str(d)
    if d not in ctx_of: ctx_of[d] = ss._prepare_case(d)
    return ctx_of[d]
def cuts(inst): return np.asarray(inst["angles"], float), np.asarray(inst["obs"].horizontal), np.asarray(inst["obs"].vertical)
def standalone(path, s=1.0):
    z = np.load(Path(path)/"response.npz"); f = z["freqs_hz"]/s; k = 2*np.pi*z["freqs_hz"]/C
    d = float(json.loads(str(z["meta"])).get("distance_m", 10.0)) if "distance_m" in str(z["meta"]) else 10.0
    g = np.exp(-1j*k*d)[:, None]; return f, z["h_angles_deg"], z["p_h"]*g, z["v_angles_deg"], z["p_v"]*g      # throat-referred far field
def interp(f, p, fq):
    """Complex interpolation in log f of log-magnitude and unwrapped phase, after removing the on-axis delay trend."""
    i0 = p.shape[1]//2; ph = np.unwrap(np.angle(p[:, i0])); b = np.polyfit(f, ph, 1)[0]; q = p*np.exp(-1j*b*f)[:, None]; l, lq = np.log(f), np.log(fq)
    m = np.log(np.abs(q)+1e-30); a = np.unwrap(np.angle(q), axis=0); o = np.array([np.interp(lq, l, m[:, j])+1j*np.interp(lq, l, a[:, j]) for j in range(p.shape[1])]).T
    return np.exp(o)*np.exp(1j*b*fq)[:, None]
def swapped(donor, horn, y, zt, dy_w=0.):
    """Donor ctx with p_horn replaced by a horn whose throat is at (y, zt) metres in the donor's frame."""
    c = dict(ctx(donor)); inst = dict(c["inst"]); f = np.asarray(inst["freqs"], float); ang, H, V = cuts(inst); o = float(c["case"]["frame_origin_m"][1]); k = 2*np.pi*f/C
    P = np.array(inst["p_horn"], complex)
    for idx, a, p, axis in ((H, horn[1], horn[2], 0), (V, horn[3], horn[4], 1)):
        q = interp(horn[0], p, f); w = np.array([np.argmin(abs(a-x)) for x in ang]); t = np.radians(ang); path = float(c["case"]["distance_m"])-zt*np.cos(t)-(y-o)*np.sin(t)*axis
        P[:, idx] = q[:, w]*np.exp(1j*k[:, None]*path[None])
    inst["p_horn"] = P; c["inst"] = inst; return c
def best(c, fc, floor=-3.0):
    """Best +/-20 deg cancellation floor reachable at fc with seated >= floor and on-axis ripple <= 3 dB. Details of that setting."""
    inst = c["inst"]; f = np.asarray(inst["freqs"], float); i0 = int(inst["i0"]); ax = np.asarray(inst["obs"].horizontal)[i0]
    tau = ss.phase_delay_tau(f, np.asarray(inst["p_horn"])[:, i0], np.asarray(inst["p_woofer"])[:, i0], fc)["tau_ms"]; R = []
    for s in ss.CROSSOVER_TYPES:
        for g in A.HORN_GAINS_DB:
            for d in np.arange(-.4, .401, .05): R.append(A.evaluate(c, fc, s, tau+d, g, details=False))
    fixed = max((A.evaluate(c, fc, s, tau, 0., details=False) for s in ss.CROSSOVER_TYPES), key=lambda r: r["cancellation_floor_db"]["sys18_contract"])
    ok = [r for r in R if r["cancellation_floor_db"]["seated"] >= floor and r["on_axis_ripple_db"] <= 3.0]
    return (max(ok, key=lambda r: r["cancellation_floor_db"]["sys18_contract"]) if ok else None), fixed
val = lambda r, z="sys18_contract": float("nan") if r is None else r["cancellation_floor_db"][z]
def horn_of(case): return standalone(ctx(case)["design_dir"])
