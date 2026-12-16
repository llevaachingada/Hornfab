"""How big must the mouth be? Archive evidence (stored solves; size from status/mesh records): smallest mouth height whose V width
is <= 55 deg at a given frequency, and smallest width whose H width is <= 85 deg, expressed as size*frequency (similarity-invariant)."""
import sys, csv; from pathlib import Path; import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
def one(a):
    p, w, h = a
    try:
        z = np.load(ROOT/p/"response.npz"); f = z["freqs_hz"]; ang = z["h_angles_deg"]; out = []
        for key in ("spl_h_db", "spl_v_db"):
            L = z[key]; L = L-L[:, [np.argmin(abs(ang))]]; m = np.argmin(abs(ang)); wd = []
            for row in L:
                r = m
                while r < len(ang)-1 and row[r] > -6: r += 1
                l = m
                while l > 0 and row[l] > -6: l -= 1
                wd.append(ang[r]-ang[l])
            out.append(np.array(wd))
        return [(w, h, float(fi), float(hw), float(vw)) for fi, hw, vw in zip(f, *out) if 500 <= fi <= 3000]
    except Exception: return []
if __name__ == "__main__":
    F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False); F = F[F.w.notna() & F.h.notna() & (F.tier == "screen")]
    F["id"] = F.path.str[-12:]; F = F.drop_duplicates("id"); print("responses with sizes", len(F))
    with ProcessPoolExecutor(6) as ex: rows = [x for r in ex.map(one, zip(F.path, F.w, F.h), chunksize=64) for x in r]
    d = pd.DataFrame(rows, columns=["w", "h", "f", "hw", "vw"]); d["hf"] = d.h*d.f/1e3; d["wf"] = d.w*d.f/1e3     # mm*kHz
    out = []
    for lim, col, prod, name in ((55, "vw", "hf", "V <= 55"), (60, "vw", "hf", "V <= 60"), (85, "hw", "wf", "H <= 85"), (90, "hw", "wf", "H <= 90")):
        ok = d[d[col] <= lim]; q = [np.quantile(ok[prod], x) for x in (.01, .05, .25)]; out.append((name, *q))
        print(f"{name}: size x frequency (mm*kHz) achieving it: 1st pct {q[0]:.0f}, 5th {q[1]:.0f}, quartile {q[2]:.0f}  (n {len(ok)})")
    for f in (800, 900, 1000, 1200, 1600, 2000):
        print(f"  at {f} Hz: V<=55 needs height >= {out[0][2]/f*1e3:.0f} mm (5th pct), H<=85 needs width >= {out[2][2]/f*1e3:.0f} mm (5th pct)")
