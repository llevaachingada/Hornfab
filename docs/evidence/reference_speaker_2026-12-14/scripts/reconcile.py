"""Same 33 solved cases, same 51-point grid and angles, same delay/gain grid: the four rules side by side at 800-1200 Hz."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import *
from concurrent.futures import ProcessPoolExecutor; import pandas as pd
CASES = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"; FC = (800., 900., 1000., 1100., 1200.)
def job(n):
    c = ss._prepare_case(CASES/n); o = []
    for fc in FC:
        m = modes(c, fc)
        for k in ("fixed", "frozen_L", "window", "free"):
            r = m[k]; o.append(dict(case=n, fc=fc, rule=k, n_adm=m["n_admissible"], **({} if r is None else dict(l_spk=r["l_spk"], slope=r["slope"], delay=r["woofer_delay_ms"], gain=r["horn_gain_db"], seated=r["cancellation_floor_db"]["seated"], floor20=r["cancellation_floor_db"]["sys18_contract"], edge25=r["cancellation_floor_db"]["coverage_edge"], refl=r["cancellation_floor_db"]["reflection"], ripple=r["on_axis_ripple_db"], drop20=r["sys18_20_drop"], status=r["sys18_20_status"], **{f"v{a}": b for a, b in r["vert_signed"].items()}))))
    return o
if __name__ == "__main__":
    L = sorted(p.parent.name for p in CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p))
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r])
    out = Path(__file__).resolve().parents[1]/"data"; d.to_csv(out/"reconcile_4rules.csv", index=False)
    print("cases", d.case.nunique(), "(same set for every rule and fc)")
    t = d.assign(p=d.status == "PASS", s=d.status == "SCREEN_ONLY").groupby(["fc", "rule"]).agg(feasible=("l_spk", "count"), PASS=("p", "sum"), SCREEN_ONLY=("s", "sum"), L=("l_spk", "median"), drop20=("drop20", "median"), floor20=("floor20", "median"), seated=("seated", "median"), refl=("refl", "median"), ripple=("ripple", "median"))
    print(t.round(2).to_string())
    print(d[d.rule.isin(["frozen_L","window"])].groupby(["fc","rule"]).slope.value_counts().unstack(fill_value=0).to_string())
