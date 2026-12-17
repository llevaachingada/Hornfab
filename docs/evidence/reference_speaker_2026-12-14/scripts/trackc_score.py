"""Track C (native signed-a0 H pinch + H flare delay, 1-2 Dec) at a 1-inch exit: merge its 300-8000 and 4-16 kHz solves, scale exactly, score with r4 (no GPU)."""
from handoff_cma import *; import glob, json
L = {"c2_p75h25": ("6ad95d", "20261202T010330", "20261201T215300"), "c5_p65h25": ("16a81e", "20261202T001825", "20261201T222615"), "c6_p60h25": ("8c7c56", "20261202T001923", "20261201T234231"), "n (no pinch)": ("95cdf2", "20261202T002022", "20261201T205748")}
def merged(h, lo, hi):
    a, b = (np.load(glob.glob(str(ROOT/f"runs/{r}*/designs/{h}*/response.npz"))[0]) for r in (lo, hi)); k = b["freqs_hz"] > a["freqs_hz"][-1]+1; o = {q: np.concatenate([a[q], b[q][k]]) for q in ("freqs_hz", "spl_h_db", "spl_v_db", "z_throat")}; return types.SimpleNamespace(**o, h_angles_deg=a["h_angles_deg"], v_angles_deg=a["v_angles_deg"])
if __name__ == "__main__":
    for n, (h, lo, hi) in L.items():
        r = merged(h, lo, hi); k = r.freqs_hz <= 11300; q = types.SimpleNamespace(freqs_hz=r.freqs_hz[k], spl_h_db=r.spl_h_db[k], spl_v_db=r.spl_v_db[k], z_throat=r.z_throat[k], h_angles_deg=r.h_angles_deg, v_angles_deg=r.v_angles_deg)
        for i in R4: v, t = fitness(q, 0., fitness_id=i+"_x18"); print(n, i[-3:], round(v, 2), {a: round(t[a], 2) for a in ("w1_h_mean_deg", "w1_h_rms_deg", "w1_v_mean_deg", "w1_v_rms_deg", "handoff_rms_db", "fit_load", "fit_resonance", "rez_830", "rez_max", "top_hold_h_deg", "top_hold_v_deg", "top_h_deg", "top_v_deg")})
