"""dents.py NAME...: how dented are the slices? Depth of the dent (distance from the convex hull of the slice to the wall, mm) at the top centre, the side centre and anywhere, and centre height over greatest height."""
import sys; from flex import *; from scipy.spatial import ConvexHull
from tools.horn_sections import as_half, section
def dents(P, z):
    s = section(as_half(P), z); s = s[~np.isnan(s).any(1)]; full = np.r_[s, s[::-1] * [-1, 1]]; h = ConvexHull(full); d = -(h.equations[:, :2] @ full.T + h.equations[:, 2:]).max(0)      # inside distance to the hull
    d = d[:len(s)]; r = np.hypot(*s.T); ang = np.degrees(np.arctan2(s[:, 1], s[:, 0])); top, side = d[np.argmin(np.abs(ang - 90))], d[np.argmin(np.abs(ang))]; return top, side, d.max(), ang[d.argmax()], np.interp(90, ang, r) / s[:, 1].max(), 100 * d.max() / r.mean()
if __name__ == "__main__":
    for n in sys.argv[1:]:
        P = np.load(SW / f'{n}_wall.npy') if (SW / f'{n}_wall.npy').exists() else Horn().host
        print(n); [print(f'   {z:4.0f} mm: dent at top centre {a:4.1f} mm, side centre {b_:4.1f} mm, deepest {c:4.1f} mm at {e:.0f} deg ({q:.0f} % of the radius) | centre height / greatest height {g:.2f}') for z in (30, 38, 50, 66, 80, 94, 122) for a, b_, c, e, g, q in [dents(P, z)]]
