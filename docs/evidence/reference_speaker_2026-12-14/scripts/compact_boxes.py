"""Compact main-speaker boxes with an 80 Hz subwoofer: lumped model, LR4 80 Hz acoustic high-pass applied as a DSP block. Screening only; Components owns the catalogue trade study."""
import sys, math; from pathlib import Path; import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"tools")); import bassbox as B
from hornlab_search.meh.drivers import ConeDriver
def cone(p): return ConeDriver.from_dict(yaml.safe_load(open(ROOT/p)))
f = np.geomspace(30, 400, 300); hp = 20*np.log10(abs(B.dsp_response(f, hp_hz=80.0))) if "hp_hz" in B.dsp_response.__code__.co_varnames else None
D = [("FaitalPRO 10PR320", "examples/systems/driver_ts/faitalpro_10pr320.yaml"), ("18 Sound 10NW650", "examples/systems/driver_ts/eighteensound_10nw650.yaml"), ("FaitalPRO 12PR300", "examples/systems/driver_ts/faitalpro_12pr300.yaml"), ("B&C 12NDL88", "examples/systems/driver_ts/bc_12ndl88.yaml"), ("B&C 8MBX51", "examples/drivers/bc_8mbx51.yaml")]
for n, p in D:
    try: c = cone(p)
    except Exception as e: print(n, "load failed", repr(e)[:80]); continue
    for kind, vb in (("sealed", None), ("vented", None)):
        for v in (12, 18, 25, 35, 45):
            best = None
            if kind == "sealed": bx = [B.Box("sealed", v)]
            else:
                bx = []
                for fb in range(45, 75, 2):
                    a = 0.18*c.sd_m2*1e4; le = B.port_effective_length(v*1e-3, fb, a*1e-4); L = (le-2*0.85*math.sqrt(a*1e-4/math.pi))*1e3
                    if L > 25: bx.append(B.Box("vented", v, fb, a, L))
            for b in bx:
                st = B.evaluate(f, c, b, 2.83); spl = st.spl_db; ms = B.max_spl(f, c, b)["spl_max_db"]
                k = (f >= 80)&(f <= 200); ripple = float(np.ptp(spl[k])); i80 = np.argmin(abs(f-80))
                row = (ripple, float(spl[i80]-np.mean(spl[(f > 150)&(f < 300)])), float(ms[i80]), float(np.interp(100, f, ms)), b.fb_hz)
                if best is None or row[0] < best[0]: best = row
            if best: print(f"{n:18s} {kind:6s} {v:3d} L | 80-200 Hz natural ripple {best[0]:4.1f} dB, level at 80 re 150-300 {best[1]:+5.1f} dB | max SPL 80/100 Hz {best[2]:5.1f}/{best[3]:5.1f} dB | fb {best[4]}")
