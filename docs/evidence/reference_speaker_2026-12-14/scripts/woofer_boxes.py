"""Woofer enclosure screening for the reference speaker (lumped model, tools/bassbox.py). Natural response, no EQ, 1 m half space."""
import sys, math; from pathlib import Path; import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"tools")); import bassbox as B
from hornlab_search.meh.drivers import ConeDriver, load_cone; B.load_cone = load_cone
import inspect; P = set(inspect.signature(ConeDriver).parameters)
def cone(stem):
    p = ROOT/f"examples/systems/driver_ts/{stem}.yaml"; d = yaml.safe_load(open(p)); return B.load_cone(p), d
f = np.geomspace(20, 400, 400)
for stem, boxes in (("faitalpro_12pr300", (55, 70, 85)), ("faitalpro_10pr320", (30, 40, 55, 70))):
    c, d = cone(stem); print(f"\n{d['name']}: Fs {d['fs_hz']} Qts {d.get('notes','').split('Qts ')[1][:4] if 'Qts ' in d.get('notes','') else '?'} Vas {d['vas_l']} L Xmax {d['xmax_mm']} Sd {d['sd_cm2']} sens {d['sens_db_2v83']}")
    for vb in boxes:
        best = None
        for fb in np.arange(30, 62, 1.0):
            area = 0.22*d["sd_cm2"]                # port area 22 % of Sd [practitioner range 15-30 %]
            l_eff = B.port_effective_length(vb*1e-3, fb, area*1e-4); L = (l_eff-2*0.85*math.sqrt(area*1e-4/math.pi))*1e3
            if L < 30: continue
            bx = B.Box("vented", vb, fb, area, L); st = B.evaluate(f, c, bx, 2.83); spl = st.spl_db; ref = np.mean(spl[(f >= 100)&(f <= 300)])
            f3 = float(f[np.argmax(spl >= ref-3)]); pk = float((spl[(f >= 30)&(f <= 300)]-ref).max()); ms = B.max_spl(f, c, bx)
            row = (f3, pk, fb, L, area, ms["spl_max_db"][np.argmin(abs(f-40))], ms["spl_max_db"][np.argmin(abs(f-63))], ms["limiting"][np.argmin(abs(f-40))])
            if pk <= 1.0 and (best is None or f3 < best[0]): best = row
        if best: print(f"  net {vb:3d} L: F3 {best[0]:5.1f} Hz (peak {best[1]:+.1f} dB) fb {best[2]:.0f} Hz port {best[4]:.0f} cm2 x {best[3]:.0f} mm | max SPL 40 Hz {best[5]:.1f} 63 Hz {best[6]:.1f} dB (limit {best[7]}) | sens(100-300) {ref:.1f}")
