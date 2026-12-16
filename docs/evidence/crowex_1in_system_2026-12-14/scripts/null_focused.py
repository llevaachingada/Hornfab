"""Solved fields only: does choosing the alignment for the +/-20 deg null (instead of for L_spk) change the crossover verdict?"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from estimate import *; from concurrent.futures import ProcessPoolExecutor; import pandas as pd
def job(n):
    c = ctx(CASES/n); o = []
    for fc in FC:
        r, _ = best(c, fc)
        if r is None: o.append((n, int(fc), None, None, None, None, None, None)); continue
        q = A.evaluate(c, fc, r["slope"], r["woofer_delay_ms"], r["horn_gain_db"]); o.append((n, int(fc), q["l_spk"], val(q), val(q, "reflection"), q["sys18_20"]["status"], q["sys18_20"]["worst_drop_db"], q["slope"]))
    return o
if __name__ == "__main__":
    L = [p.parent.name for p in CASES.glob("*/fields.npz") if "pose" not in str(p) and "bc883f" not in str(p)]
    with ProcessPoolExecutor(6) as ex: d = pd.DataFrame([x for r in ex.map(job, L) for x in r], columns="case fc l_spk floor20 refl sys18 drop slope".split())
    d.to_csv(Path(__file__).resolve().parents[1]/"data/null_focused_solved.csv", index=False); X = {x["case"]: x for x in json.load(open(ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/data/xo_sweep.json"))}
    d["l_min"] = [((X.get(c) or {}).get(str(f), {}).get("constrained") or {}).get("l_spk") for c, f in zip(d.case, d.fc)]
    for f, q in d.groupby("fc"): m = q.dropna(subset=["l_spk"]); print(f, "n", len(q), "feasible", len(m), "SYS18@20 PASS", int((m.sys18 == "PASS").sum()), "median drop %.1f floor %.1f refl %.1f"%(m["drop"].median(), m.floor20.median(), m.refl.median()), "L_spk %.2f vs L-optimal %.2f"%(m.l_spk.median(), m.l_min.astype(float).median()), m.slope.value_counts().to_dict())
    print(d[d.case.isin(["7432736f593c__12in","dd78be3866b6__10in"])].round(2).to_string())
