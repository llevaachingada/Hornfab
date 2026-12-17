"""FROZEN PREDICTION before any solve. Screening estimate = stored 7432 standalone field moved by the pose, on the stored 7432 12-inch woofer field.
Reported as delta on top of the solved nominal (est_pose - est_nominal), plus the raw estimate. Height-only and depth-only are model decompositions."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
from modes import *; import estimate as E; import pandas as pd
CASE = E.CASES/"7432736f593c__12in"; Y0, Z0 = .508184326301248, -.21112704565019622; Y1, Z1 = Y0-.1030, Z0+.0800
SETS = {"solved nominal": None, "est nominal": (Y0, Z0), "est pose (-103, +80)": (Y1, Z1), "est height only (-103, 0)": (Y1, Z0), "est depth only (0, +80)": (Y0, Z1)}
rows = []
for name, p in SETS.items():
    c = ss._prepare_case(CASE) if p is None else E.swapped(CASE, E.horn_of(CASE), *p)
    for fc in (800., 900., 1000., 1100., 1200.):
        m = modes(c, fc)
        for k in ("fixed", "frozen_L", "window", "free"):
            r = m[k]
            if r is None: rows.append(dict(set=name, fc=fc, rule=k)); continue
            rows.append(dict(set=name, fc=fc, rule=k, l_spk=r["l_spk"], drop20=r["sys18_20_drop"], status=r["sys18_20_status"], floor20=r["cancellation_floor_db"]["sys18_contract"], seated=r["cancellation_floor_db"]["seated"], refl=r["cancellation_floor_db"]["reflection"], ripple=r["on_axis_ripple_db"], slope=r["slope"], delay=r["woofer_delay_ms"], gain=r["horn_gain_db"], vm40=r["vert_signed"].get(-40), vp40=r["vert_signed"].get(40)))
d = pd.DataFrame(rows); out = Path(__file__).resolve().parents[1]/"data"
# GUARD (2026-12-14 23:50): the frozen file (sha256 eeb348d0...a37b) must never be rewritten. Re-runs go to a separate file.
tgt = out/"pose_prediction_frozen.csv"
if tgt.exists(): tgt = out/"pose_prediction_rerun_NOT_FROZEN.csv"
d.to_csv(tgt, index=False); print("wrote", tgt)
pd.set_option("display.width", 250); print(d[d.fc == 900].round(2).to_string()); print()
for k in ("fixed", "frozen_L", "window"):
    piv = d[d.rule == k].pivot(index="set", columns="fc", values="drop20").reindex(list(SETS)); print(k, "SYS-18 worst drop within +/-20 deg (dB)"); print(piv.round(1).to_string())
    s = d[(d.rule == k)].pivot(index="set", columns="fc", values="drop20"); print("  PREDICTED pose = solved + (est pose - est nominal):", (s.loc["solved nominal"]+s.loc["est pose (-103, +80)"]-s.loc["est nominal"]).round(1).to_dict())
