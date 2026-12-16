"""Wide, short horns from the archive, brought to exact 1-inch size: wall shape, lip depth per azimuth, beam widths at real Hz."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, handoff_cma as HC; from pull_up import quarter; from shape_rule import wall
OUT = Path(__file__).resolve().parents[1]/"geometry_pinch/land"
P = {"P1": ("20261211T144842Z-screen-f95f7c", "088231143735"), "P2": ("20261203T021402Z-screen-b6ab55", "dbacccabc687"), "P3": ("20261130T230033Z-screen-f3f406", "2376a1d5e4c5"), "P4": ("20261126T053226Z-screen-8e286d", "e3225da2241d"), "P5": ("20261126T021745Z-screen-0a04fa", "d73d24aace2b"), "P6": ("20261212T031637Z-screen-c326f5", "f0e94b94d6cf"), "P7": ("20261211T142129Z-screen-fcaaa2", "a184d65832d5")}
if __name__ == "__main__":
    for k, (r, h) in P.items():
        try:
            Q, _ = quarter(r, h); s = 12.7/float(np.hypot(*Q[0, 0, :2])); Q = np.asarray(Q)*s; z = np.load(HC.ROOT/"runs"/r/"designs"/h/"response.npz"); f = np.asarray(z["freqs_hz"], float)/s; w = [HC.width(f, np.asarray(z[a], float), z[b]) for a, b in (("h_angles_deg", "spl_h_db"), ("v_angles_deg", "spl_v_db"))]; np.savez_compressed(OUT/f"{k}.npz", inner=Q, run=r, hash=h)
            a = np.degrees(np.arctan2(Q[:, -30, 1], Q[:, -30, 0])); lip = Q[..., 2].max(1)-Q[0, 0, 2]; th = lambda i: np.interp([10, 20, 40, 60, 80, 100], *wall(np.c_[Q[i, :, 2]-Q[i, 0, 2], np.hypot(Q[i, :, 0], Q[i, :, 1])])[::2]).round().astype(int)
            g = [1000, 1250, 1600, 2000, 3150, 5000, 8000, 10000, f[-1]]; print(k, h, "scale", round(s, 3), "size", [round(2*float(Q[..., 0].max())), round(2*float(Q[..., 1].max())), round(float(np.ptp(Q[..., 2])))], "lip at 0/22/45/67/90", np.interp([0, 22, 45, 67, 90], a, lip).round().astype(int), "side angles", th(0), "top", th(-1)); print("   H", np.interp(g, f, w[0]).round().astype(int), "V", np.interp(g, f, w[1]).round().astype(int), "top Hz", round(f[-1]))
        except Exception as e: print(k, h, "FAILED", repr(e)[:200])
