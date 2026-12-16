"""Shape checks for directional_wall_v1 (real mm)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, wall_law_family as WL; WL.register()
def radii(I, z): return np.array([np.interp(z, r[:(k := int(r[:, 2].argmax()))+1, 2], np.hypot(r[:k+1, 0], r[:k+1, 1])) for r in I])
def check(p):
    I, info, b = WL.inner(p); A = np.linspace(0, np.pi/2, len(I)); q = I[0]; k = int(q[:, 2].argmax()); z, w = q[:k, 2], np.hypot(q[:k, 0], q[:k, 1]); g = np.arange(2, 75, 1.); steep = 0.
    for i in (0, 12, 24, 36, 48): r = I[i]; n = int(r[:, 2].argmax()); th = np.degrees(np.arctan2(np.diff(np.hypot(r[:n, 0], r[:n, 1])), np.diff(r[:n, 2]))); s = np.r_[0, np.cumsum(np.hypot(np.diff(np.hypot(r[:n, 0], r[:n, 1])), np.diff(r[:n, 2])))]; m = (s[1:-1] < 80); steep = max(steep, float(np.abs(np.diff(th)/np.diff(s)[:-1])[m].max()))
    area = [2*np.trapezoid(radii(I, t)**2, A)/(np.pi*12.7**2) for t in np.arange(1, 60, 2.)]; lip = I[..., 2].max(1); reach = 0.
    for t in np.linspace(5, lip[0]*.97, 50):
        r = radii(I, t); x = r*np.cos(A)
        if x.max()-x[0] > .7: reach = t/lip[0]
    j = int(np.argmin(abs(q[:, 2]-.5*lip[0]))); R = np.hypot(I[:, j, 0], I[:, j, 1]); d = R[2]-R[1]
    return dict(waist=round(float(w[(z > 1) & (z < 90)].min()), 1), at=round(float(z[(z > 1) & (z < 90)][w[(z > 1) & (z < 90)].argmin()]), 0), pinch=round(b, 0), steepest=round(steep, 2), area=round(float(min(area)), 2), lip=[round(float(v)) for v in (lip[0], lip[18], lip[24], lip[30], lip[-1])], lead=round(float(lip[-1]-lip[0]), 1), short=[round(float(info[i, 3]), 1) for i in (0, 24, 48)], reach=round(reach, 2), crease=round(float((R[1]-R[0])/d), 2) if abs(d) > .02 else 0., straight=[round(float(info[i, 0])) for i in (0, 24, 48)], flare=[round(float(info[i, 1])) for i in (0, 24, 48)], size=[round(2*float(I[..., 0].max())+6), round(2*float(I[..., 1].max())+6), round(float(np.ptp(I[..., 2])))])
if __name__ == "__main__":
    print(check(WL.BASE))
    for k, v in dict(waist=8., depth=160., lead=30., a_h=36., n=7., sweep=25., h=240.).items():
        try: print(k, v, check(dict(WL.BASE, **{k: v})))
        except Exception as e: print(k, v, e)
