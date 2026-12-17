"""Proposed selection rule, tested on the same 33 solved cases: GUARDED = admissible (seated >= -3, ripple <= 3) AND SYS-18 +/-20 drop <= 6 dB,
then lowest L_spk. Variant GUARDED_LR4 forbids LR8. If nothing passes, report the window-best as FAIL (never a silent pass)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
CASES = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"
def drop(c, fc, r):
    i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(r["horn_gain_db"]/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, r["slope"], r["woofer_delay_ms"])), lh, lw); s = A.sys18(c, h+w, fc, 20.); return s["worst_drop_db"] if s["status"] != "SCREEN_ONLY" else 99.
def job(n):
    c = rebind(ss._prepare_case(CASES/n)); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"]); o = []
    for fc in (800., 900., 1000.):
        tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], fc)["tau_ms"]
        ok = [r for r in (A._fast(c, fc, s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in A.HORN_GAINS_DB for d in STEPS) if r["cancellation_floor_db"]["seated"] >= -3 and r["on_axis_ripple_db"] <= 3 and r["cancellation_floor_db"]["sys18_contract"] >= -7.5]
        for r in ok: r["drop"] = drop(c, fc, r)
        for name, allow in (("guarded", ("LR2","LR4","LR8")), ("guarded_LR4", ("LR2","LR4"))):
            p = [r for r in ok if r["drop"] <= 6 and r["slope"] in allow]; b = min(p, key=lambda r: r["l_spk"]) if p else None
            o.append(dict(case=n, fc=fc, rule=name, passed=b is not None, l_spk=None if b is None else b["l_spk"], slope=None if b is None else b["slope"], drop=None if b is None else b["drop"], seated=None if b is None else b["cancellation_floor_db"]["seated"], refl=None if b is None else b["cancellation_floor_db"]["reflection"], gain=None if b is None else b["horn_gain_db"]))
    return o
if __name__ == "__main__":
    L = sorted(p.parent.name for p in CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p))
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    d.to_csv(Path(__file__).resolve().parents[1]/"data/guarded.csv", index=False)
    print(d.groupby(["fc","rule"]).agg(PASS=("passed","sum"), L=("l_spk","median"), drop=("drop","median"), refl=("refl","median")).round(2).to_string()); print(d[d.passed].groupby(["fc","rule"]).slope.value_counts().unstack(fill_value=0))
