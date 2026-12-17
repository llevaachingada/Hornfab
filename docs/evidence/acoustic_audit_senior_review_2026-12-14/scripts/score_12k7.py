"""CPU: F home_w1_12k7_v1 and home_w1_v1 from a stored <=8 kHz response joined to an HF band-A solve.

Usage: score_12k7.py COHORT.json HF_OUT_DIR [more HF_OUT_DIRs]   (joins at 8 kHz; low band wins the tie)
The join uses two meshes, so each row also prints the seam mismatch at 8 kHz.
"""
import json, sys
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from hornlab_search.metrics.home_measurement import measure_home
from hornlab_search.search import home_fitness as hf

def load(p):
    z = np.load(p); return NS(**{k: z[k] for k in ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db", "z_throat")})
def join(lo, hi):
    assert np.array_equal(lo.h_angles_deg, hi.h_angles_deg)
    a = lo.freqs_hz <= 8000.01; b = (hi.freqs_hz > 8000.01) & (hi.freqs_hz <= 12699.3)
    c = lambda k: np.concatenate([getattr(lo, k)[a], getattr(hi, k)[b]])
    return NS(h_angles_deg=lo.h_angles_deg, v_angles_deg=lo.v_angles_deg, **{k: c(k) for k in ("freqs_hz", "spl_h_db", "spl_v_db", "z_throat")})
def widths(r):
    m = measure_home(h_freqs_hz=r.freqs_hz, h_angles_deg=r.h_angles_deg, h_spl_db=r.spl_h_db, v_freqs_hz=r.freqs_hz, v_angles_deg=r.v_angles_deg, v_spl_db=r.spl_v_db, policy=hf.HOME_POLICY_12K7)
    g = lambda p: {round(f): w for f, w in zip(p.bin_freqs_hz, p.bin_widths_deg)}
    return g(m.h), g(m.v)
if __name__ == "__main__":
    runs = {d["design_hash"]: d["source_run"] for d in json.load(open(sys.argv[1]))["designs"]}
    for h, run in runs.items():
        hit = [Path(d) / h / "bands/A/response.npz" for d in sys.argv[2:]]; hit = [p for p in hit if p.is_file()]
        if not hit: print(h, "no band A yet"); continue
        lo, hi = load(ROOT / "runs" / run / "designs" / h / "response.npz"), load(hit[0])
        f8, t8 = hf.home_w1_fitness(lo); f12, t = hf.home_w1_fitness(join(lo, hi), fitness_id=hf.FITNESS_ID_12K7)
        i, j = np.argmin(abs(lo.freqs_hz - 8000)), np.argmin(abs(hi.freqs_hz - 8000))
        core = abs(lo.h_angles_deg) <= 30
        n = lambda a: a - a[len(a) // 2]
        seam = max(np.max(abs(n(lo.spl_h_db[i]) - n(hi.spl_h_db[j]))[core]), np.max(abs(n(lo.spl_v_db[i]) - n(hi.spl_v_db[j]))[core]))
        wh, wv = widths(join(lo, hi)); hf_bins = [b for b in wh if b >= 7900]
        print(f"{h} F8 {f8:.3f} F12.7 {f12:.3f} | H {t['w1_h_mean_deg']:.1f}/{t['w1_h_rms_deg']:.2f} V {t['w1_v_mean_deg']:.1f}/{t['w1_v_rms_deg']:.2f} minReZ {t['fit_min_re_z']:.2f} HFhold {t['hf_hold_h_rms_deg']:.1f}x{t['hf_hold_v_rms_deg']:.1f} seam {seam:.2f} dB |",
              " ".join(f"{b/1000:.1f}k:{wh[b]:.0f}x{wv[b]:.0f}" for b in hf_bins))
