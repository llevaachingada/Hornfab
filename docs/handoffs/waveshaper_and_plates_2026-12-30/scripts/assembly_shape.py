"""The whole assembly as one set of surfaces, driver to mouth. Step 1 of 2 (needs scikit-fem), then assembly_draw.py (needs pyvista).
    python assembly_shape.py OUT.npz
Waveshaper: the first pass of docs/evidence/macdonald_method_checks_2026-12-30 (ring 40, slot 95 on a 50 degree arc, depth 85, 5 ripples, 4 mm gap).
Plates: his channel-to-wedge step on one channel, 9 mm slot opening to 80 degrees. The ripple heights come out of the method (no extra height on the centre line, so the cut edge is straight as on Celestion's plates). Count and length are starting values.
Walls and mouth: plain 80 x 50 walls with a rolled lip, outer mouth about as horn B1. The large side roll keeps top and bottom ahead of the sides (owner's shape rule). A drawing to check the idea, NOT an optimized design. mm, x forward from the ring, y up, z to the side."""
import os, sys, json, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); EV = os.path.join(HERE, '../../../evidence/macdonald_method_checks_2026-12-30/scripts'); sys.path.insert(0, EV); from sheet import *
P = dict(ring=40., slot=95., half_v=25., half_h=40., depth=85., gap=4., core_edge=1., channels=17, ripples=3, corner=12.5, lead=3., plate_end=54., mouth_w=466., mouth_h=302., roll_h=105., roll_v=28., roll_end=150., wall=3., shell=4.)
Ra = P['slot'] / 2 / np.radians(P['half_v']); AX = P['depth'] - Ra; W0 = 2 * P['gap'] + P['core_edge']                       # arc radius of the slot, its centre on the x axis, slot width


def plate():
    """one plate as a flat map: u forward from the slot, v to the side, h ripple height (half, side >= 0)"""
    S = Sheet(channel_wedge(half=W0 / 2e3, lead=P['lead'] / 1e3, rad=P['corner'] / 1e3, ang=P['half_h'], out=.056)); R, i = S.ripple(P['ripples'], offset=0., gap='smooth'); a, b = np.linspace(0, 1, 181), np.linspace(0, 1, 49)
    F = [4000, 8000, 12700, 16000]; X = np.array([q(a, b) for q in R.S]) * 1e3; w = lambda s: [round(float(q), 2) for q in s.wave(F, curv=.5 / .056)[:, 0]]; return X, i, dict(hz=F, smooth_db=w(S), rippled_db=w(R))


def walls(nphi=61, ns=161, n=8., frac=.68):
    """(nphi, ns, 3) inner wall, first row = side, last row = top, quarter y, z >= 0"""
    a, T, V, E, c, l = W0 / 2, *np.radians([P['half_h'], P['half_v'], P['roll_end']]), P['corner'], P['lead']; tt = np.linspace(0, np.pi / 2, 6001); u, v = np.cos(tt) ** (2 / n), np.sin(tt) ** (2 / n); u[-1] = v[0] = 0
    def half(r): s = np.maximum(r - Ra - l, 0.); q = c * np.sin(T); return a + np.where(s < q, c - np.sqrt(np.maximum(c * c - np.minimum(s, q) ** 2, 0)), c * (1 - np.cos(T)) + (s - q) * np.tan(T))
    g = np.linspace(Ra, 900, 20000); rh, rv = P['roll_h'], P['roll_v']; R1h = np.interp(P['mouth_w'] / 2 - rh * (np.cos(T) - np.cos(E)), half(g), g); R1v = (P['mouth_h'] / 2 - rv * (np.cos(V) - np.cos(E))) / np.sin(V)
    xm, ym = half(R1h), R1v * np.sin(V); s = np.r_[0, np.cumsum(np.hypot(np.diff(u * xm), np.diff(v * ym)))]; q = np.linspace(0, s[-1], nphi); U, Q = np.interp(q, s, u), np.interp(q, s, v); U[-1] = Q[0] = 0; ph = np.arctan2(Q * ym, U * xm); m = np.sin(ph) ** 2; R1 = R1h * (1 - m) + R1v * m; rho = rh * (1 - m) + rv * m; k = int(frac * (ns - 1)); O = []
    for i in range(nphi):
        r = Ra + (R1[i] - Ra) * np.linspace(0, 1, k + 1) ** 1.6; A = np.c_[AX + r * np.cos(Q[i] * V), r * np.sin(Q[i] * V), U[i] * half(r)]; t = A[-1] - A[-2]; t /= np.linalg.norm(t); o = np.array([0., np.sin(ph[i]), np.cos(ph[i])]); o -= (o @ t) * t; o /= np.linalg.norm(o); g2 = np.linspace(0, E - np.arccos(np.clip(t[0], -1, 1)), ns - k)[1:, None]; O.append(np.r_[A, A[-1] + rho[i] * (np.sin(g2) * t + (1 - np.cos(g2)) * o)])
    O = np.array(O); O[0, :, 1] = 0; O[-1, :, 2] = 0; return O


if __name__ == '__main__':
    out = sys.argv[1]; tmp = out + '.ws.npz'; print(subprocess.run([sys.executable, '-B', os.path.join(EV, 'export_waveshaper.py'), tmp], capture_output=True, text=True).stdout.strip()); D = dict(np.load(tmp)); os.remove(tmp); X, i, e = plate(); W = walls()
    r = np.linspace(Ra, Ra + P['plate_end'], 63); pitch = r * np.radians(2 * P['half_v']) / P['channels']; want = np.interp(r, [Ra, Ra + 40, Ra + P['plate_end']], [4.6, 5.4, 7.6]); t = np.maximum(pitch - want, .8) * np.clip((Ra + P['plate_end'] - r) / 6 + .4, 0, 1) * np.clip((r - Ra) / 6 + .5, 0, 1); gap = pitch - t       # plates swell in the middle so that the gap stays small where the ripples are
    info = dict(P, slot_arc_radius=round(float(Ra), 1), slot_width=W0, plate_ripple_height=round(float(i['height_mm']), 2), plate_ripple_length=[round(float(q), 1) for q in i['period_mm']], plate_ripple_slope_deg=round(float(i['slope_deg'])), plate_ripple_radius=round(float(i['tightest_radius_mm']), 1), channel_gap=[round(float(gap.min()), 1), round(float(gap.max()), 1)], plate_thickness=[round(float(t.min()), 1), round(float(t.max()), 1)], one_channel_evenness=e, mouth_front_x=round(float(W[..., 0].max()), 1))
    np.savez_compressed(out, plate=X, walls=W, r=r, thick=t, gap=gap, info=json.dumps(info), **{'ws_' + k: D[k] for k in D}); print(json.dumps(info, indent=1))
