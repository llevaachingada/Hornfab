import sys, json, math
import numpy as np
from scipy.special import j1
sys.path.insert(0, '.')
from hornlab_search.system import piston
from hornlab_search.search import home_fitness as hf
from types import SimpleNamespace

D = sys.argv[1]
r = np.load(D + '/response.npz', allow_pickle=True)
m = json.load(open(D + '/metrics.json'))
meta = json.loads(str(r['meta']))
print('spl_reference:', meta.get('spl_reference'), '| source_motion:', meta.get('source_motion'))
f = r['freqs_hz']; bwh = np.array(m['bw_h_deg'], float); bwv = np.array(m['bw_v_deg'], float)
di = np.array(m['di_db'], float); rez = np.array(m['z_throat_real'], float)
print('di_source', m['di_source'])
resp = SimpleNamespace(freqs_hz=f, h_angles_deg=r['h_angles_deg'], v_angles_deg=r['v_angles_deg'],
                       spl_h_db=r['spl_h_db'], spl_v_db=r['spl_v_db'], z_throat=r['z_throat'])
F, t = hf.home_w1_fitness(resp)
print('recomputed F=%.4f  Hmean %.2f rms %.3f  Vmean %.2f rms %.3f  worst %.3f' % (
    F, t['w1_h_mean_deg'], t['w1_h_rms_deg'], t['w1_v_mean_deg'], t['w1_v_rms_deg'], t['w1_worst_rms_deg']))

def pist_di(fr, a):
    k = 2*np.pi*fr/343.0; x = k*a
    return 10*np.log10(x**2/(1 - j1(2*x)/x))
def molloy_di(h, v):
    q = 180.0/np.degrees(np.arcsin(np.sin(np.radians(h/2))*np.sin(np.radians(v/2))))
    return 10*np.log10(q)
print('\n  f      bwH    bwV   Keele_V(313.8)  DI_horn  DI_molloy  Re_z | 10in a=.1053: bw  DI | 12in a=.1304: bw  DI')
for i, fr in enumerate(f):
    if fr > 2400: continue
    kv = 25e6/(313.8*fr); kh = 25e6/(456.8*fr)
    w10 = piston.first_minus6db_angle(fr, 0.10525); w12 = piston.first_minus6db_angle(fr, 0.1304)
    s = lambda w: ' cens' if (w is None or not np.isfinite(w)) else '%5.0f' % (2*w)
    print('%6.0f %6.1f %6.1f   %6.1f          %5.2f    %5.2f    %5.2f |  %s %5.2f |  %s %5.2f' % (
        fr, bwh[i], bwv[i], kv, di[i], molloy_di(bwh[i], bwv[i]), rez[i], s(w10), pist_di(fr, .10525), s(w12), pist_di(fr, .1304)))
