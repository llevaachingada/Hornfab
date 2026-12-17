import sys, json
import numpy as np
from scipy.special import j1
sys.path.insert(0, '.')
from hornlab_search.system import angular_match as am
from hornlab_search.system import piston

def rec(D, plane):
    r = np.load(D + '/response.npz', allow_pickle=True)
    f = r['freqs_hz']; a = r[f'{plane.lower()}_angles_deg']; s = r[f'spl_{plane.lower()}_db']
    keep = (a >= -90) & (a <= 90)
    a = a[keep]; s = s[:, keep]
    i0 = int(np.argmin(np.abs(a)))
    rel = s - s[:, [i0]]
    return am.PatternRecord(plane=plane, freqs_hz=f, angles_deg=a, levels_db=rel,
                            null_mask=np.zeros_like(rel, bool), reference='on_axis_0deg',
                            source='bem_verify', fidelity='SCREEN_MAGNITUDE level-only'), r

def pdi(fr, a):
    x = 2*np.pi*fr/343*a; return 10*np.log10(x**2/(1-j1(2*x)/x))

rows = [('4086 hyb_ba W1-best', 'runs/20261211T144842Z-screen-f95f7c/verify/designs/4086770a3c43'),
        ('5f97 hyb_ba screen-best', 'runs/20261211T144842Z-screen-f95f7c/verify/designs/5f97d52b0b2d'),
        ('7b8c hyb_ba J-best', 'runs/20261211T144842Z-screen-f95f7c/verify/designs/7b8c0a55d1f3'),
        ('d186 r2 W1-best', 'runs/20261211T022459Z-screen-c0ec91/verify/designs/d18619ed243c'),
        ('c0c6 r2 v11 control', 'runs/20261211T011003Z-screen-24eb2d/verify/designs/c0c68e441525'),
        ('31fa r2', 'runs/20261211T003653Z-screen-b5551e/verify/designs/31fa70323106')]
bands = [(700, 1150), (780, 1400)]
print('E_level dB (horn vs ideal piston, +/-90 deg, log-f weights); DI step at 896 = horn DI - piston DI')
print('%-26s' % 'design', *['%s %s %s' % (p, w, b) for b in ['700-1150','780-1400'] for w in ['10in','12in'] for p in ['H','V']], ' bwH896 bwV896 DI896 dDI10 dDI12 Rez782 Rez896')
for name, D in rows:
    out = []
    for b in bands:
        for a_m in (0.10525, 0.1304):
            for plane in ('H', 'V'):
                R, r = rec(D, plane)
                lm = am.level_mismatch(R, a_m=a_m, f_band_hz=b,
                                       freq_weights=None, dir_weights=None)
                out.append('%5.2f' % lm.e_level_db if lm.accepted else 'REF:' + ','.join(lm.reasons)[:10])
    m = json.load(open(D + '/metrics.json'))
    f = np.array(m['freqs_hz']); i = int(np.argmin(abs(f - 896.3))); j = int(np.argmin(abs(f - 781.7)))
    di = m['di_db'][i]
    print('%-26s' % name, *out, ' %5.1f %5.1f %5.2f %5.2f %5.2f %5.2f %5.2f' % (m['bw_h_deg'][i], m['bw_v_deg'][i], di, di - pdi(896.3, .10525), di - pdi(896.3, .1304), m['z_throat_real'][j], m['z_throat_real'][i]))
