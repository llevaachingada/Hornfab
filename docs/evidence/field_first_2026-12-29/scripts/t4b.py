from wavefit import *
p = np.r_[.17, np.radians([5, 18, 28, 36, 48, 66])]; W, ang = wall_from(p); fs = [1000, 2000, 4000, 8000, 12699]
h, O, bw, Z = check(W, fs)
for extra in (12, 26, 40, 60):
  for zc in (-.045, -.02):
    F = Fit(fs, 40, w_beam=1e-6, w_wall=8, extra=extra, zc=zc); r = []; t = time.time()
    for i in range(5):
        e, o = F.inner(W, ang, i); D = o['beam']; t2 = np.interp(np.degrees(F.th), np.degrees(TH), 20*np.log10(np.abs(O[i]['D']/O[i]['D'][0])))
        r.append((round(100 * o['leak'], 2), round(100 * o['hard'], 2), round(np.abs(20*np.log10(np.abs(D/D[0])) - t2).max(), 2)))
    print(extra, zc, 'leak%, join%, dB diff:', r, round(time.time() - t, 2))
