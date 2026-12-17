"""Section 3.1 re-run through Engineering's support gate (alignment_study.sys18_with_gate): verdict for each rule's pick at 800/900/1000 Hz."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *; import guarded as Gd
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
def verdict(c, fc, r):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(r["horn_gain_db"]/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, r["slope"], r["woofer_delay_ms"])), lh, lw); g = A.sys18_with_gate(c, h+w, fc, 20.)
    v = g["verdict"]; return v.get("status") if isinstance(v, dict) else str(v)
def job(n):
    c = rebind(ss._prepare_case(Gd.CASES/n)); o = []
    for fc in (800., 900., 1000.):
        m = modes(c, fc); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], fc)["tau_ms"]
        ok = [r for r in (A._fast(c, fc, s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in A.HORN_GAINS_DB for d in STEPS) if r["cancellation_floor_db"]["seated"] >= -3 and r["on_axis_ripple_db"] <= 3 and r["cancellation_floor_db"]["sys18_contract"] >= -7.5]
        p = [r for r in ok if Gd.drop(c, fc, r) <= 6]; m["guarded"] = min(p, key=lambda r: r["l_spk"]) if p else None
        for k in ("fixed", "frozen_L", "window", "guarded"): o.append(dict(case=n, fc=fc, rule=k, verdict=None if m[k] is None else verdict(c, fc, m[k])))
    return o
if __name__ == "__main__":
    L = sorted(p.parent.name for p in Gd.CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p))
    with ProcessPoolExecutor(3) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    d.to_csv(Path(__file__).resolve().parents[1]/"data/gated_verdicts.csv", index=False)
    print(d.assign(v=d.verdict.fillna("no admissible setting").astype(str).str[:28]).groupby(["fc", "rule"]).v.value_counts().unstack(fill_value=0).to_string())
