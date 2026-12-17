"""r2 replay on every full-band X-family row of 12-16 December plus the live r1 search; prints the best seeds and the term split."""
from handoff_cma import *; import json, pandas as pd, glob
def size(h, w, d): u = max(h/200., w/500., d/300.); return .6*(max(0., u-1)/.3)**2
S = {}
for p in glob.glob(str(ROOT/"runs/2026121[4-6]T*-screen-*/search.ndjson")):
    for l in open(p, encoding="utf8", errors="ignore"):
        try: r = json.loads(l); z = r["size_feasibility"]; d = Path(p).parent/"designs"/r["design_hash"]
        except Exception: continue
        if (r["params"].get("grid") or {}).get("rows", {}).get("type") != "osse_rollback" or not z.get("height_mm") or r["design_hash"] in S or not (d/"response.npz").exists(): continue
        try: c = size(z["height_mm"], z["width_mm"], z["depth_mm"]); (n, t), _ = rescore(d, ID2, c)
        except Exception: continue
        if n < 500 and t.get("handoff_rms_db"): S[r["design_hash"]] = dict(hash=r["design_hash"], run=Path(p).parent.name[:15], r2=n, angle=t["fit_A1"], miss=t["fit_angle_miss"], load=t["fit_load"]/3, woofer=t["fit_handoff"], size=c, dB=t["handoff_rms_db"], H=t["w1_h_mean_deg"], Hr=t["w1_h_rms_deg"], V=t["w1_v_mean_deg"], Vr=t["w1_v_rms_deg"], H900=t["handoff_h900_deg"], w=z["width_mm"], h=z["height_mm"])
D = pd.DataFrame(S.values()).sort_values("r2"); D.to_csv(ROOT/"docs/evidence/reference_speaker_2026-12-14/data/handoff/replay_r2.csv", index=False); pd.set_option("display.width", 250); print(len(D)); print(D.head(14).round(2).to_string(index=False)); print(D.sort_values("h").head(6).round(2).to_string(index=False)); print(D.sort_values("dB").head(6).round(2).to_string(index=False)); print(D[["h", "w", "dB", "Vr", "Hr"]].corr().round(2))
