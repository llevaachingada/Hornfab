from back import *
import sys
which = sys.argv[1]
p = dict(a=np.r_[.17, np.radians([5, 18, 28, 36, 48, 66])], b=np.r_[.19, np.radians([-12, 10, 30, 34, 46, 70])], c=np.r_[.19, np.radians([40, 40, 40, 40, 44, 66])])[which]
for wz in (0., .5):
    B = Back(40, freqs=FREQS[[2, 6, 10]], wz=wz, zmin=2.); r, J, bw, Z = B.res(p, True); out = []
    for j in range(len(p)):
        e = 3e-4 if j == 0 else 3e-3; q, m = p.copy(), p.copy(); q[j] += e; m[j] -= e; fd = (B.res(q)[0] - B.res(m)[0]) / (2 * e); out.append(round(float(np.linalg.norm(fd - J[:, j]) / np.linalg.norm(fd)), 4))
    print(which, 'wz', wz, 'relative gradient error per knob', out)
