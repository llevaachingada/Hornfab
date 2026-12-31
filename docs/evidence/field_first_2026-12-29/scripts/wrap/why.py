"""why.py NAME...: where does the speaker loss come from? Curves before and after the shared EQ, by frequency."""
import warnings; warnings.filterwarnings('ignore'); import sys; sys.path.insert(0, 'stubs'); from sopt import *
z0 = np.zeros(1)
for n in sys.argv[1:]:
    s = Speaker(n); c = s.c; st = settings(n)
    for k in (850, 1000):
        p = st[k]; C = c.curves(p, z0, z0); e = c.eq(C['lw']); on = C['on'] + e; pir = 10 * np.log10(.12 * 10 ** (C['lw'] / 10) + .44 * 10 ** (C['er'] / 10) + .44 * 10 ** (C['sp'] / 10)) + e; A, B = (on @ c.S)[0], (pir @ c.S)[0]; nb = lambda v: np.abs(v.reshape(c.nb, 10) - v.reshape(c.nb, 10).mean(1, keepdims=True)).mean(1); P3 = (2.49 * nb(A).mean(), 2.99 * nb(B).mean(), 2.32 * np.sqrt(((B @ c.P.T) ** 2).mean()))
        print(f"{n} {k}: loss {sum(P3):.2f} = on-axis ripple {P3[0]:.2f} + in-room ripple {P3[1]:.2f} + in-room trend {P3[2]:.2f} | gain {p['gain']:.1f} dB, horn from {p['fh']:.0f} Hz")
        if k == 850:
            F = c.F; m = (F >= 300) & (F <= 9000); r = lambda v, d=1: ' '.join(f'{x:6.{d}f}' for x in np.asarray(v).ravel()[m]); print('   Hz       ', r(F, 0)); print('   on axis  ', r(C['on'][0] - C['on'][0][m].mean())); print('   EQ       ', r(e[0])); print('   on + EQ  ', r(on[0] - on[0][m].mean())); print('   room + EQ', r(pir[0] - pir[0][m].mean()))
