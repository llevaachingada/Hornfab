"""How much delay between horn and woofer, and what a wrong one does.   python delay_check.py R97 [OUT.csv]       (needs numpy, scipy, pandas and the PR 97 branch unpacked at R97 with its solves restored)
1. Five solved speakers: each channel is first made flat on the axis (minimum phase, as a DSP does it). What is left between them is pure delay. It is compared with the drawing: driver exit to box front, divided by the speed of sound.
2. B1 over the 12-inch at 330 mm: the horn is moved to and fro. With the delay corrected, and with the old delay left in.
3. The delay for our own assembly from its sound path. Simulation and geometry, no real driver."""
import os, sys, json, csv, pathlib, numpy as np
R97 = os.path.abspath(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); C = 343.; sys.path.insert(0, R97 + '/docs/handoffs/two_way_six_2026-12-29/scripts'); import system_best as B
SP, rows = B.speakers(), []; print('1. Woofer delay that puts both in step on the axis, ms'); res = []
for n in ('B1_12p@12/280/+0/full', 'spk_lt_load@12/280/+0/full', 'tune_w2_1@12/250/+0/full', 'B1_12p', 'W3_12p'):
    v = SP[n]; c = B.engine(v['case'], v['standalone']); f = c.f; d = np.unwrap(np.angle(c.W[:, c.on] * np.conj(c.H[:, c.on]))); m = int(np.argmin(abs(f - 700))); back = -1e3 * json.loads((pathlib.Path(v['case']) / 'case.json').read_text())['horn_translation_m'][2]; geo = back / C
    d -= 2 * np.pi * np.round(d[m] / (2 * np.pi) - geo * f[m] / 1e3); t = d / (2 * np.pi * f) * 1e3; k = (f >= 590) & (f <= 1010); res.append(t[k].mean() - geo); rows.append((n, round(back, 1), round(geo, 3), round(float(t[k].min()), 3), round(float(t[k].max()), 3))); print('   %-28s driver exit %3.0f mm behind the box front = %.2f ms | solved, 600 to 1000 Hz: %.2f to %.2f ms' % (n, back, geo, t[k].min(), t[k].max()))
print('   solved minus drawing: %.3f ms on average, %.3f to %.3f' % (np.mean(res), min(res), max(res))); K = float(np.mean(res))
sys.argv = ['x', R97 + '/docs/evidence/two_way_solves_2026-12-29']; sys.path.insert(0, HERE); import spacing_sweep as X
fx, S, o = 700., 330., 8; f, a = X.f, X.a; sel = (f >= 600) & (f <= 2017); print('2. B1 over the 12-inch, %.0f mm, crossed at %.0f Hz, 48 dB per octave. Delay set for the flush horn, then the horn is moved' % (S, fx))
for mv in (-60, -30, 0, 30, 60):
    H, V = X.fields(S, 60. - mv); lost = []; txt = '   horn %+3d mm ' % mv + ('ahead' if mv > 0 else 'behind' if mv < 0 else 'flush ')
    for name, d in (('delay corrected', 0.), ('delay left as it was', mv / C)):                                                   # moving the horn forward makes it early, so the woofer is late by mv/c
        P = X.total(V, fx, o, d); j = int(np.argmin(abs(f - fx))); q = P[j]; g = np.interp(np.arange(-40, 40.1, .5), a, abs(q)); lost.append(20 * np.log10(abs(q[X.i0]))); w = X.beam(P)[sel]; txt += ' | %s: on axis at 700 Hz %+.1f dB, strongest %+.0f deg, error %.2f dB' % (name, lost[-1], np.arange(-40, 40.1, .5)[g.argmax()], X.err(P, X.rV))
    print(txt)
P = X.total(X.fields(S, 60.)[1], fx, o, -.65); print('   no delay at all (0.65 ms wrong): on axis at 700 Hz %.1f dB' % (20 * np.log10(abs(P[int(np.argmin(abs(f - fx)))][X.i0]))))
I = json.load(open(HERE + '/../data/assembly.json')); path = 20. + 88.4 + (I['front_edge_x']['top'] - I['depth']); print('3. Our assembly: sound path from driver exit to box front 20 + 88.4 + %.1f = %.0f mm = %.2f ms. Woofer delay to start with, horn flush: %.2f ms, plus the path inside the real driver. Every 10 mm the horn moves back adds %.3f ms, forward takes it off' % (I['front_edge_x']['top'] - I['depth'], path, path / C, path / C + K, 10 / C))
print('   Listening distance, ears level with the horn: ' + ', '.join('%.0f m %.2f ms' % (D, ((D * D + (S / 1e3) ** 2) ** .5 - D) / C * 1e3) for D in (2., 3., 4., 10.)) + ' less woofer delay, 10 m is already in the numbers above')
if len(sys.argv) and len(rows) and os.environ.get('OUT'):
    with open(os.environ['OUT'], 'w', newline='') as h: w = csv.writer(h, lineterminator='\n'); w.writerow('speaker driver_exit_behind_box_front_mm drawing_ms solved_min_ms solved_max_ms'.split()); w.writerows(rows)
