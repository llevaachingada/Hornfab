"""Print the driver-exit factorial (runs named exit_<host>_<tag>). Reads stored responses only."""
import glob, json, sys
from pathlib import Path
import numpy as np, yaml
sys.path.insert(0, str(Path(__file__).resolve().parent)); from score_12k7 import ROOT, load, widths, hf
for p in sorted(glob.glob(str(ROOT / "runs/2026121*/config.yaml"))):
    if "name: exit_" not in open(p, encoding="utf8").read(200): continue
    c = yaml.safe_load(open(p, encoding="utf8")); d = glob.glob(str(Path(p).parent / "designs/*/response.npz"))
    if not d: print(c["name"], "no response yet"); continue
    r = load(d[0]); f, t = hf.home_w1_fitness(r, fitness_id=hf.FITNESS_ID_12K7); h, v = widths(r)
    ax = r.spl_h_db[:, len(r.h_angles_deg) // 2]; s = (r.freqs_hz >= 7900); z = lambda q: float(np.interp(np.log(q), np.log(r.freqs_hz), r.z_throat.real))
    print(f"{c['name']:22s} F12.7 {f:.3f} H {t['w1_h_mean_deg']:.1f}/{t['w1_h_rms_deg']:.2f} V {t['w1_v_mean_deg']:.1f}/{t['w1_v_rms_deg']:.2f} HFhold {t.get('hf_hold_h_rms_deg',0):.1f}x{t.get('hf_hold_v_rms_deg',0):.1f} Re z 800/900/1200 {z(800):.2f}/{z(900):.2f}/{z(1200):.2f} |",
          " ".join(f"{b/1000:.1f}k:{h[b]:.0f}x{v[b]:.0f}" for b in h if b >= 5000), "| axis re 8k", np.round(ax[s] - ax[s][0], 1).tolist())
