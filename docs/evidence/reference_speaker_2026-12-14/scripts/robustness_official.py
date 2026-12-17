"""Same as robustness.py but every judgement uses the official SYS-18 detector (alignment_study.sys18, +/-20 deg) via guarded.drop."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *; import guarded as Gd, robustness as Rb
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
def pick(c, fc):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], fc)["tau_ms"]
    ok = [r for r in (A._fast(c, fc, s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in A.HORN_GAINS_DB for d in STEPS) if r["cancellation_floor_db"]["seated"] >= -3 and r["on_axis_ripple_db"] <= 3 and r["cancellation_floor_db"]["sys18_contract"] >= -7.5]
    p = [(Gd.drop(c, fc, r), r) for r in ok]; p = [r for d, r in p if d <= 6]; return min(p, key=lambda r: r["l_spk"]) if p else None
def job(n):
    c = rebind(ss._prepare_case(Gd.CASES/n)); f = np.asarray(c["inst"]["freqs"], float); o = []
    for fc in (800., 900.):
        r = pick(c, fc)
        if r is None: o.append(dict(case=n, fc=fc, base=False)); continue
        ce = Rb.sub(c, np.arange(f.size) % 2 == 0); re = pick(ce, fc)
        tol = {(dd, dg): Gd.drop(c, fc, dict(r, woofer_delay_ms=r["woofer_delay_ms"]+dd, horn_gain_db=r["horn_gain_db"]+dg)) for dd in (-.05, 0, .05) for dg in (-.5, 0, .5)}
        o.append(dict(case=n, fc=fc, base=True, drop=tol[(0, 0)], slope=r["slope"], held_freqs=None if re is None else Gd.drop(c, fc, re), tol_worst=max(tol.values()), tol_delay=max(tol[(d, 0)] for d in (-.05, .05)), tol_gain=max(tol[(0, g)] for g in (-.5, .5))))
    return o
if __name__ == "__main__":
    L = sorted(p.parent.name for p in Gd.CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p))
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    d.to_csv(Path(__file__).resolve().parents[1]/"data/robustness_official.csv", index=False)
    for fc, q in d.groupby("fc"):
        b = q[q.base == True]; print(f"{fc:.0f} Hz guarded pass {len(b)}/{len(q)} (median drop {b['drop'].median():.2f}) | chosen on half the frequencies, still passes on all: {(b.held_freqs <= 6).sum()} | survives delay +/-0.05 ms: {(b.tol_delay <= 6).sum()} | gain +/-0.5 dB: {(b.tol_gain <= 6).sum()} | both: {(b.tol_worst <= 6).sum()} (median worst {b.tol_worst.median():.2f}) | slopes {b.slope.value_counts().to_dict()}")
