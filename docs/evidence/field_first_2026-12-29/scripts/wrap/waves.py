"""waves.py NAME...: how wavy is the wall along its length? Greatest distance (mm) from its own 60 mm running curve, per line, from 15 mm after the driver to 15 mm before the front edge."""
import sys; from hstep import *
def line(P, r): j = P[r, :, 2].argmax(); c = np.c_[P[r, :j + 1, 2], np.hypot(P[r, :j + 1, 0], P[r, :j + 1, 1])]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.arange(0, s[-1], 1.); return np.c_[np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]
def wave(P, r, win=60):
    q = line(P, r); n = len(q); h = win // 2; o = np.zeros(n); x = np.arange(-h, h + 1); A = np.c_[np.ones(len(x)), x, x ** 2]; M = np.linalg.pinv(A)[0]
    for i in range(h, n - h): m = np.array([M @ q[i - h:i + h + 1, 0], M @ q[i - h:i + h + 1, 1]]); d = q[i + 1] - q[i - 1]; d /= np.linalg.norm(d); e = q[i] - m; o[i] = d[0] * e[1] - d[1] * e[0]
    return o[15:-15]
if __name__ == "__main__":
    for n in sys.argv[1:]: P = np.load(W / f'{n}_wall.npy'); print(f'{n:8s}', '  '.join(f'{l} {np.abs(wave(P, r)).max():.2f}' for l, r in (('bottom', 0), ('low corner', 18), ('side', 30), ('high corner', 42), ('top', 60))), 'mm')
