"""ripples.py NAME...: around each slice, how many dips the outline has (places where it lies more than 0.3 mm inside a string), the deepest, and the tightest bends: along the wall and around the slice."""
import sys; from flex import *; from scipy.spatial import ConvexHull
from tools.horn_sections import as_half, section
def outline(P, z, n=720):
    s = section(as_half(P), z); s = s[~np.isnan(s).any(1)]; full = np.r_[s, s[-2:0:-1] * [-1, 1]]; full = full if np.hypot(*(full[0]-full[-1])) > 1e-6 else full[:-1]
    a = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[full, full[:1]], axis=0).T))]; t = np.linspace(0, a[-1], n, endpoint=False); c = np.r_[full, full[:1]]; return np.c_[np.interp(t, a, c[:, 0]), np.interp(t, a, c[:, 1])], a[-1]
def info(P, z):
    q, L = outline(P, z); h = ConvexHull(q); d = -(h.equations[:, :2] @ q.T + h.equations[:, 2:]).max(0); inn = d > .3; runs = int((inn & ~np.roll(inn, 1)).sum()); return runs, d.max()
if __name__ == "__main__":
  for n in sys.argv[1:]:
      P = np.load(SW / f'{n}_wall.npy'); print(n, 'shape', P.shape); print('   slice mm: dips around the full slice / deepest mm:', '  '.join(f'{z}: {a} / {b:.1f}' for z in (30, 38, 50, 58, 66, 74, 82, 94, 108, 122, 136, 150, 165, 175) for a, b in [info(P, z)]))
