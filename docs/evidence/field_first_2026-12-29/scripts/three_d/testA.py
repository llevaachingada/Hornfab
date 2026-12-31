"""Blind test: predict the 12 archived +2 mm handle probes (GPU solver, freshly meshed horns) from ONE solve on the other solver."""
import json, sys; from model3 import *
m = Model(sys.argv[1]); F0, t0 = m.score(); print('base: F here %.3f' % F0, {k: round(t0[k], 2) for k in ('w1_h_mean_deg', 'w1_h_rms_deg', 'w1_v_mean_deg', 'w1_v_rms_deg', 'fit_load')}, 'reciprocity worst %.1e' % m.rec.max()); R0 = [json.loads(l) for l in open('/home/user/Hornfab/docs/evidence/spline_handles_2026-12-26/data/h12_fav13.jsonl')]; print('archive host F %.3f' % R0[0]['F'])
m.fields(archive_fields(m.h)); K = ('w1_h_mean_deg', 'w1_h_rms_deg', 'w1_v_mean_deg', 'w1_v_rms_deg'); rows = []
for r in R0[1:]:
    if r['base'] != 0 and not r['kind'].startswith('step'): continue
    x = np.array(r['x']); out = []
    for log in (True, False): F, t = m.score(x, log); out.append([F] + [t[k] for k in K])
    rows.append(([r['F']] + [r[k] for k in K], out)); a = rows[-1][0]; print(f"{r['kind']:12s} largest handle {np.abs(x).max():.1f} mm | dF archive {a[0] - R0[0]['F']:+.3f} predicted {out[0][0] - F0:+.3f} (re/im {out[1][0] - F0:+.3f}) | H wobble archive {a[2] - R0[0][K[1]]:+.2f} predicted {out[0][2] - t0[K[1]]:+.2f} | V wobble {a[4] - R0[0][K[3]]:+.2f} {out[0][4] - t0[K[3]]:+.2f}")
A = np.array([r[0][0] - R0[0]['F'] for r in rows[:12]]); B = np.array([r[1][0][0] - F0 for r in rows[:12]]); print('12 probes: correlation %.3f, slope %.2f, rms miss %.3f (rms change %.3f)' % (np.corrcoef(A, B)[0, 1], (A @ B) / (A @ A), np.sqrt(np.mean((A - B) ** 2)), np.sqrt(np.mean(A ** 2))))
