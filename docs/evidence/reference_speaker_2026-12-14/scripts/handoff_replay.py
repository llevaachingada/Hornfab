"""CPU replay of home_handoff_12k7_r1 over every stored standalone response that reaches 12.7 kHz. Output data/handoff/replay.csv (best row per design hash)."""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from handoff_cma import *; import json, pandas as pd; from concurrent.futures import ProcessPoolExecutor
def one(p):
    try:
        z = np.load(p); f = z["freqs_hz"]
        if f[-1] < 12600 or f[0] > 800 or len(f) < 18: return None
        (n, t), (o, _) = rescore(p.parent)
        if n >= 500: return None
        d = {}
        try: j = json.loads((p.parent/"design.json").read_text(encoding="utf8")); g = (j.get("params") or {}); g = g.get("grid", g); d = dict(family=str(j.get("family")), rows=str((g.get("rows") or {}).get("type") or g.get("name") or ""), g=json.dumps({k: v for k, v in g.items() if isinstance(v, (int, float))}))
        except Exception: pass
        return dict(hash=p.parent.name, run=p.parents[2].name, new=n, old=o, H=t["w1_h_mean_deg"], Hr=t["w1_h_rms_deg"], V=t["w1_v_mean_deg"], Vr=t["w1_v_rms_deg"], load=t["fit_load"], hand=t["fit_handoff"], H900=t["handoff_h900_deg"], H1200=t["handoff_h1200_deg"], **d)
    except Exception: return None
if __name__ == "__main__":
    P = [p for r in os.scandir(ROOT/"runs") if r.name.startswith("202612") and (Path(r.path)/"designs").is_dir() for p in (Path(r.path)/"designs").glob("*/response.npz")]; print(len(P), "responses")
    with ProcessPoolExecutor(14) as ex: rows = [r for r in ex.map(one, P, chunksize=20) if r]
    D = pd.DataFrame(rows).sort_values("new").drop_duplicates("hash"); O = ROOT/"docs/evidence/reference_speaker_2026-12-14/data/handoff"; O.mkdir(exist_ok=True); D.to_csv(O/"replay.csv", index=False); pd.set_option("display.width", 250); print(len(D), "horns"); print(D.drop(columns="g", errors="ignore").head(40).round(2).to_string(index=False))
    print("\nwide handoff (H900 >= 95) and 75-85 x 45-57:"); print(D[(D.H900 >= 95) & D.H.between(74, 86) & D.V.between(44, 57)].drop(columns="g", errors="ignore").head(20).round(2).to_string(index=False))
