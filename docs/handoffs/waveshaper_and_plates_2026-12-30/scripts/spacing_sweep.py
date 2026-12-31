"""How far apart may horn and 12-inch be?   python spacing_sweep.py ZIPS_DIR [OUT.csv]
Moves the woofer (and the horn front to back) in a stored, solved speaker and adds an ideal crossover. Arithmetic only, no solver. ZIPS_DIR = docs/evidence/two_way_solves_2026-12-29 of pull request 97.
Source: horn B1 over the 12-inch, solved at 280 mm with the front edge 60 mm ahead of the box. Same method and same measure as crossover_replay.py of pull request 99, plus the front to back shift.
Error: dB off one steady beam (B1's own mean from 2 to 4 kHz), up and down within 60 degrees, 800 to 2000 Hz, best of 24 and 48 dB per octave and a small delay. Beam: full angle, 6 dB down, 600 to 2000 Hz."""
import io, json, sys, zipfile, csv, numpy as np
C = 343.; z = zipfile.ZipFile(sys.argv[1] + '/place/B1_12p_12_280__0_full.zip'); at = lambda e: z.read(next(i for i in z.namelist() if i.endswith('case/' + e))); q = np.load(io.BytesIO(at('fields.npz'))); f, a = q['freqs_hz'].astype(float), q['angles_deg'].astype(float); p = q['pressure'].astype(complex); i0 = int(np.argmin(abs(a))); S0 = 280.; th = np.radians(a); k = 2 * np.pi * f[:, None] / C
def fields(S, back):                                     # woofer S mm below the horn, horn moved `back` mm toward the box
    V = p[:, 0, 1] * np.exp(1j * k * back / 1e3 * (np.cos(th) - 1)), p[:, 1, 1] * np.exp(1j * k * (S - S0) / 1e3 * np.sin(th)); H = p[:, 0, 0] * np.exp(1j * k * back / 1e3 * (np.cos(th) - 1)), p[:, 1, 0]; return [[x / x[:, [i0]] for x in w] for w in (H, V)]
def total(w, fx, o, d): x = ((f / fx) ** o)[:, None]; return w[0] * x / (1 + x) + w[1] * np.exp(2j * np.pi * f * d / 1e3)[:, None] / (1 + x)
lev = lambda P: 20 * np.log10(abs(P) / abs(P[:, [i0]]) + 1e-9)
def beam(P): t = np.arange(0, 90.1, .5); return np.array([sum(next((x for x, v in zip(t, np.interp(m * t, a, l)) if v <= -6), 90.) for m in (1, -1)) for l in lev(P)])
def err(P, ref, lo=800., hi=2000.): j = (f >= lo * .999) & (f <= hi * 1.001); y = abs(a) <= 60.01; return float(np.sqrt(((np.maximum(lev(P), -15.) - ref)[:, y][j] ** 2).mean(1)).mean())
def ref(s): g = lev(p[:, 0, s])[(f >= 2000) & (f <= 4040)].mean(0); return np.maximum((g + np.interp(-a, a, g)) / 2, -15.)
rV, rH = ref(1), ref(0); rows = []
if __name__ == '__main__':
    print('horn flush with the box. error up and down in dB | beam up and down 600 to 2000 Hz, smallest to largest, degrees'); FX = (650, 700, 750, 800, 850); print('spacing  ' + ''.join('%-24s' % ('%d Hz' % x) for x in FX))
    for S in (280, 295, 310, 320, 330, 340, 350, 365, 380):
        H, V = fields(S, 60.); line = '%4d mm  ' % S
        for fx in FX:
            e, o, d = min((err(total(V, fx, o, d), rV), o, d) for o in (4, 8) for d in np.arange(-.08, .081, .02)); w = beam(total(V, fx, o, d))[(f >= 600) & (f <= 2017)]; line += '%-24s' % ('%.2f  %3.0f-%3.0f  %.2f wl' % (e, w.min(), w.max(), S * fx / C / 1e3)); rows.append((S, fx, round(S * fx / C / 1e3, 3), round(e, 2), o * 6, round(float(d), 2), w.min(), w.max(), round(err(total(H, fx, o, d), rH), 2)))
        print(line)
    if len(sys.argv) > 2:
        with open(sys.argv[2], 'w', newline='') as h: w = csv.writer(h, lineterminator='\n'); w.writerow('spacing_mm crossover_hz spacing_in_wavelengths error_up_down_db slope_db_per_octave delay_ms narrowest_deg widest_deg error_side_db'.split()); w.writerows(rows)
