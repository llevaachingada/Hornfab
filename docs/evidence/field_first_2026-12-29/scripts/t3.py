"""Does the 'send the wave back' wall map predict what a real wall move does? Two pressures only, no solver derivatives."""
from axi2 import *
def flare(a, L, b, n=40):                               # smooth flared wall that ends flush with the baffle
    t = np.linspace(0, 1, n); P = np.array([[a, -L], [a + .06 * (b - a), -L * .62], [a + .35 * (b - a), -L * .22], [a + .6 * (b - a), 0], [b, 0]])
    B = np.array([(1 - t) ** 4, 4 * t * (1 - t) ** 3, 6 * t ** 2 * (1 - t) ** 2, 4 * t ** 3 * (1 - t), t ** 4]); return B.T @ P
W = flare(.018, .1, .15); h = Horn(W, h_lam=.6, nwall=401); h2 = Horn(W, h_lam=.45, nwall=401)
s = h.s / h.s[-1]
for f in (1000, 4000, 12699):
    o = h.solve(f, jac=True)
    for c, wd in ((.12, .08), (.35, .1), (.7, .12)):
        bump = np.exp(-((s - c) / wd) ** 2) * (s * (1 - s)) ** .25 * 0 + np.where(abs(s - c) < 2 * wd, np.cos(np.pi * (s - c) / (4 * wd)) ** 4, 0)
        e = 2e-4; dD = []
        for sg in (1, -1):
            w = h.wp + sg * e * bump[:, None] * h.nrm; dD.append(Horn(w[::4], h_lam=.6).solve(f))
        fd = (dD[0]['D'] - dD[1]['D']) / (2 * e); ad = o['JD'] @ (bump * h.ds); m = TH <= np.radians(60)
        fz = (dD[0]['Z'] - dD[1]['Z']) / (2 * e); az = o['JZ'] @ (bump * h.ds)
        print(f"{f:6d} Hz bump at {c:.2f}: beam map error {np.linalg.norm((ad-fd)[m])/np.linalg.norm(fd[m]):.4f}   loading map error {abs(az-fz)/abs(fz):.4f}   (dZ per mm {az.real/1000:+.4f})")
