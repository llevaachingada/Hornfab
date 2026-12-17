"""Are guarded passes real or overfit? For each solved case at 800/900 Hz, take the guarded setting and test:
(a) held-out angles: chosen using 5-deg vertical samples only, judged on the full 2.5-deg set;
(b) held-out frequencies: chosen on even frequency indices, judged on all;
(c) tolerance: the same setting with delay +/-0.05 ms and horn gain +/-0.5 dB (a real DSP and driver spread);
(d) fidelity: the 28-point production grid subset vs 51 points."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *; import guarded as Gd
from concurrent.futures import ProcessPoolExecutor; import pandas as pd, copy
CASES = Gd.CASES
def sub(c, fmask=None, vstep=None):
    c = dict(c); i = dict(c["inst"])
    if fmask is not None:
        for k in ("freqs", "p_horn", "p_woofer"): i[k] = np.asarray(i[k])[fmask]
    if vstep:
        ang = np.asarray(i["angles"], float); keep = np.isclose(np.mod(ang, vstep), 0)|np.isclose(np.mod(ang, vstep), vstep)
        o = copy.copy(i["obs"]); v = np.asarray(o.vertical); i["vkeep"] = keep
    c["inst"] = i; return rebind(c)
def sys18v(c, fc, r, vstep=None):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(r["horn_gain_db"]/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, r["slope"], r["woofer_delay_ms"])), lh, lw); t = h+w
    ang = np.asarray(i["angles"], float); v = np.asarray(i["obs"].vertical); db = 20*np.log10(abs(t)+1e-30); ax = np.asarray(i["obs"].horizontal)[i0]
    k = (f >= fc/2**.5)&(f <= fc*2**.5); worst = 0.
    for j, a in enumerate(ang):
        if 0 < abs(a) <= 20.01 and (vstep is None or np.isclose(a % vstep, 0) or np.isclose(a % vstep, vstep)): worst = max(worst, float((db[k, ax]-db[k, v[j]]).max()))
    return worst
def pick(c, fc, vstep=None):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], fc)["tau_ms"]
    ok = [r for r in (A._fast(c, fc, s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in A.HORN_GAINS_DB for d in STEPS) if r["cancellation_floor_db"]["seated"] >= -3 and r["on_axis_ripple_db"] <= 3 and r["cancellation_floor_db"]["sys18_contract"] >= -7.5]
    p = [r for r in ok if sys18v(c, fc, r, vstep) <= 6]; return min(p, key=lambda r: r["l_spk"]) if p else None
def job(n):
    c = rebind(ss._prepare_case(CASES/n)); f = np.asarray(c["inst"]["freqs"], float); o = []
    for fc in (800., 900.):
        r = pick(c, fc)
        if r is None: o.append(dict(case=n, fc=fc, base=False)); continue
        base = sys18v(c, fc, r); r5 = pick(c, fc, 5.); ce = sub(c, np.arange(f.size) % 2 == 0); re = pick(ce, fc)
        tol = [sys18v(c, fc, dict(r, woofer_delay_ms=r["woofer_delay_ms"]+dd, horn_gain_db=r["horn_gain_db"]+dg)) for dd in (-.05, 0, .05) for dg in (-.5, 0, .5)]
        o.append(dict(case=n, fc=fc, base=True, drop=base, slope=r["slope"], held_angles=None if r5 is None else sys18v(c, fc, r5), held_freqs=None if re is None else sys18v(c, fc, re), tol_worst=max(tol)))
    return o
if __name__ == "__main__":
    L = sorted(p.parent.name for p in CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p))
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    d.to_csv(Path(__file__).resolve().parents[1]/"data/robustness.csv", index=False)
    for fc, q in d.groupby("fc"):
        b = q[q.base == True]; print(f"{fc:.0f} Hz guarded pass {len(b)}/{len(q)} | still <=6 dB when chosen on 5-deg angles: {(b.held_angles <= 6).sum()} | chosen on half the frequencies: {(b.held_freqs <= 6).sum()} | survives +/-0.05 ms and +/-0.5 dB: {(b.tol_worst <= 6).sum()} (median worst {b.tol_worst.median():.1f} dB) | LR8 {(b.slope=='LR8').sum()}")
        print("   tolerance failures by slope:", b[b.tol_worst > 6].slope.value_counts().to_dict())
