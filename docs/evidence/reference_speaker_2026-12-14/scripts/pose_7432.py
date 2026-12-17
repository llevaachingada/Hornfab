"""Pose design for the first matched placement solve: 7432736f593c on the 12-inch campaign box.
Frame = installed case frame (metres in files, mm here): x lateral, y up, z forward; baffle z=0; cabinet 420 W x 620 H x 420 D, top y=310.
Horn local mesh: throat plane z=0, mouth front z=+211.13. Installed translation t puts throat at t_z, mouth at t_z+211.13.
installed offset_mm (speaker_solve) = t - t_nominal, t_nominal = (0, 508.184, -211.127)."""
import json, sys; from pathlib import Path
import numpy as np, meshio
ROOT = Path(__file__).resolve().parents[4]; CASE = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in"
c = json.load(open(CASE/"case.json")); TN = np.array(c["horn_translation_m"])*1e3
X = meshio.read(c["horn_mesh_path"]).points*1e3; X = np.concatenate([X*[a, b, 1] for a in (1,-1) for b in (1,-1)]); DEPTH = X[:, 2].max()
# HF1440: 124 mm OD x 75 mm deep (maker page); +30 mm terminals and cable bend [assumed]; cradle 5 mm under it [assumed]
th = np.linspace(0, 2*np.pi, 90); DRV = np.concatenate([np.c_[62*np.cos(th), 62*np.sin(th), np.full(90, z)] for z in np.linspace(-105, 0, 15)])
CL = 10.; TOP = 310.; HALFW = 210.; CONE_Y = 140.; FRAME_R = 315.2/2; SWEEP = 20.          # 12PR300 frame OD 315.2 (maker); 20 mm = xmax 4.9 + surround + margin [assumed]
def legal(y, mouth_fwd):
    """Minimum clearances (mm) for horn axis height y (above floor-of-frame: y in case frame) and mouth z = mouth_fwd."""
    tz = mouth_fwd-DEPTH; P = X+[0, y, tz]; D = DRV+[0, y, tz]; out = {}
    for n, Q in (("horn", P), ("driver", D)):
        inside_x = abs(Q[:, 0]) <= HALFW+CL; behind = Q[:, 2] <= CL
        out[f"{n}_over_cabinet"] = float((Q[inside_x&behind, 1]-TOP).min()) if (inside_x&behind).any() else 999.
        r = np.hypot(Q[:, 0], Q[:, 1]-CONE_Y); front = (Q[:, 2] > 0)&(Q[:, 2] < SWEEP+CL)&(r <= FRAME_R+CL)
        out[f"{n}_in_cone_zone"] = int(front.sum())
    return out
def lowest(mouth_fwd, step=0.5):
    y = TN[1]
    while True:
        o = legal(y-step, mouth_fwd)
        if min(o["horn_over_cabinet"], o["driver_over_cabinet"]) < CL or o["horn_in_cone_zone"] or o["driver_in_cone_zone"] or y-step < CONE_Y: return y
        y -= step
if __name__ == "__main__":
    print("nominal: throat z %.2f, mouth z %.2f, axis y %.2f, spacing %.2f" % (TN[2], TN[2]+DEPTH, TN[1], TN[1]-CONE_Y), legal(TN[1], TN[2]+DEPTH))
    rows = []
    for F in (0, 40, 60, 70, 80, 90, 100, 120):
        y = lowest(F); o = legal(y, F); off = (0., y-TN[1], F-(TN[2]+DEPTH)); rows.append((F, y, off))
        print(f"mouth {F:4d} mm ahead | axis y {y:6.1f} spacing {y-CONE_Y:6.1f} | throat z {F-DEPTH:7.1f} | offset_mm {tuple(round(v,1) for v in off)} | horn-top gap {o['horn_over_cabinet']:.1f} driver-top gap {o['driver_over_cabinet']:.1f}")
    json.dump({"rows": rows, "nominal_translation_mm": TN.tolist(), "depth_mm": DEPTH}, open(Path(__file__).resolve().parents[1]/"data/pose_7432_frontier.json", "w"), indent=1)
