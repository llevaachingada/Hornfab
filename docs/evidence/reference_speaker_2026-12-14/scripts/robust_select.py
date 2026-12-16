"""Robust selection: a setting passes only if SYS-18 (+/-20 deg, official detector) passes at all 9 corners of delay +/-0.05 ms x gain +/-0.5 dB,
seated >= -3 dB and ripple <= 3 dB at the nominal. Among robust settings choose the lowest L_spk. Also run on the frozen R1 pose estimate."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
from modes import *; import guarded as Gd; from concurrent.futures import ProcessPoolExecutor; import pandas as pd
def robust(c, fc):
    c = rebind(c); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], fc)["tau_ms"]
    ok = [r for r in (A._fast(c, fc, s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in A.HORN_GAINS_DB for d in STEPS) if r["cancellation_floor_db"]["seated"] >= -3 and r["on_axis_ripple_db"] <= 3 and r["cancellation_floor_db"]["sys18_contract"] >= -6.0]
    ok.sort(key=lambda r: r["l_spk"]); best = None; margin = None
    for r in ok:
        w = max(Gd.drop(c, fc, dict(r, woofer_delay_ms=r["woofer_delay_ms"]+dd, horn_gain_db=r["horn_gain_db"]+dg)) for dd in (-.05, 0, .05) for dg in (-.5, 0, .5))
        if margin is None or w < margin: margin = w
        if w <= 6: best = (r, w); break
    return best, margin, len(ok)
def job(n):
    import estimate as E
    if n.startswith("POSE:"):
        c = E.swapped(Gd.CASES/"7432736f593c__12in", E.horn_of(Gd.CASES/"7432736f593c__12in"), .508184326301248-.103, -.21112704565019622+.080)
    else: c = ss._prepare_case(Gd.CASES/n)
    o = []
    for fc in (800., 900., 1000.):
        b, m, k = robust(c, fc); o.append(dict(case=n, fc=fc, robust_pass=b is not None, l_spk=None if b is None else b[0]["l_spk"], slope=None if b is None else b[0]["slope"], worst_in_band=None if b is None else b[1], best_worst=m, candidates=k))
    return o
if __name__ == "__main__":
    L = sorted(p.parent.name for p in Gd.CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p)) + ["POSE:7432 (-103,+80) estimate"]
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    d.to_csv(Path(__file__).resolve().parents[1]/"data/robust_select.csv", index=False); s = d[~d.case.str.startswith("POSE")]
    print(s.groupby("fc").agg(robust_pass=("robust_pass", "sum"), n=("case", "count"), L=("l_spk", "median"), best_worst_median=("best_worst", "median")).round(2).to_string())
    print(s[s.robust_pass].groupby("fc").slope.value_counts().to_dict())
    print(d[d.case.isin(["7432736f593c__12in", "dd78be3866b6__10in"]) | d.case.str.startswith("POSE")].round(2).to_string())
