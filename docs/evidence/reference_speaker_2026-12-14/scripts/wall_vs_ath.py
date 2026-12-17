"""Can directional_wall_v1 reproduce the real ATH throat (ST260-BLD) and the way it blends into the mouth? Per row: wall angle against wall length, law fitted to the R-OSSE formula that matches the CAD."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, math, wall_law_family as W; from scipy.optimize import least_squares; from hornlab_mesher.profile_formulas import calculate_rosse_curve
R_ = Path(__file__).resolve().parents[1]; B = np.load(R_/"data/handoff/bld_sections.npz")
def ath(psi, R=130., a=39.5, a0=None, k=3., q=4.5, r=.25, m=.82, b=.29, n=6001):
    a0 = 8-35*np.cos(psi)**4 if a0 is None else a0; t = np.linspace(0, 1, n); z, y = calculate_rosse_curve(t, 0., dict(type="R-OSSE", R=R, a=a, a0=a0, k=k, q=q, r=r, m=m, b=b, r0=12.7)); return np.asarray(z, float), np.asarray(y, float)
def theta(z, r): s = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(r)))]; return s, np.degrees(np.unwrap(np.arctan2(np.gradient(r, s), np.gradient(z, s))))
def err(z, r, z2, r2):
    """distance (mm) from points of curve 1 to curve 2"""
    from scipy.spatial import cKDTree; s = np.r_[0, np.cumsum(np.hypot(np.diff(z2), np.diff(r2)))]; u = np.arange(0, s[-1], .05); T = cKDTree(np.c_[np.interp(u, s, z2), np.interp(u, s, r2)]); return T.query(np.c_[z, r])[0]
if __name__ == "__main__":
    for R in (125, 128, 130, 132): print("R", R, "rms to CAD side/45/top", [round(float(np.sqrt(np.nanmean((np.interp(B["z"], *[c[:int(np.argmax(ath(p, R)[0]))] for c in ath(p, R)])-B["r"][:, j])**2))), 3) for j, p in ((0, 0.), (23, math.radians(46)), (45, math.pi/2))])
    for nm, p in (("side", 0.), ("45", math.pi/4), ("top", math.pi/2)):
        z, r = ath(p); s, th = theta(z, r); i = np.searchsorted(s, np.arange(0, s[-1], 10)); print(nm, "lip z", round(z.max(), 1), "r max", round(r.max(), 1), "angle every 10 mm of wall:", th[np.minimum(i, len(th)-1)].round().astype(int), "steepest deg/mm beyond 2 mm, first 100", round(float(np.abs(np.gradient(th, s))[(s > 2) & (s < 100)].max()), 2))
