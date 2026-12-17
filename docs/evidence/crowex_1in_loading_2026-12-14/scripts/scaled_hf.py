"""Full 900 Hz-12.7 kHz (and 16 kHz diagnostic) W1 of stored 36 mm horns shrunk to a chosen exit, joining their stored HF band."""
import sys, glob; from dataclasses import replace; from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT/"docs/evidence/acoustic_audit_senior_review_2026-12-14/scripts")); sys.path.insert(0, str(ROOT))
from score_12k7 import load
from types import SimpleNamespace as NS
from hornlab_search.metrics import home_measurement as hm
F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False); F["id"] = F.path.str[-12:]
def m(r, s, lo=(900,1600), hi=12699.2):
    f = r.freqs_hz/s; b = hm.HOME_POLICY_V1; p = replace(b, h=replace(b.h, band_lo_hz=lo[0], band_hi_hz=hi), v=replace(b.v, band_lo_hz=lo[1], band_hi_hz=hi))
    return hm.measure_home(h_freqs_hz=f, h_angles_deg=r.h_angles_deg, h_spl_db=r.spl_h_db, v_freqs_hz=f, v_angles_deg=r.v_angles_deg, v_spl_db=r.spl_v_db, policy=p)
def joined(h):
    x = F[(F.id == h) & (F.tier == "screen") & (F.fmax > 7900) & (F.fmin < 600)].iloc[-1]; parts = [load(ROOT/x.path/"response.npz")]; edge = 8000.01
    for b in "AB":
        for q in glob.glob(str(ROOT/f"runs/analysis/senior_review_2026-12-14/hf/**/{h}/bands/{b}/response.npz"), recursive=True)[:1]: parts.append(load(q))
    out = {k: [] for k in ("freqs_hz","spl_h_db","spl_v_db","z_throat")}
    for p in parts:
        s = p.freqs_hz <= edge if p is parts[0] else p.freqs_hz > edge
        for k in out: out[k].append(getattr(p, k)[s])
        if s.any(): edge = max(edge, p.freqs_hz[s].max()*1.0001)
    return NS(h_angles_deg=parts[0].h_angles_deg, v_angles_deg=parts[0].v_angles_deg, **{k: np.concatenate(v) for k, v in out.items()}), x
if __name__ == "__main__":
    for h in sorted({Path(p).parents[2].name for p in glob.glob(str(ROOT/"runs/analysis/senior_review_2026-12-14/hf/**/bands/A/response.npz"), recursive=True)}):
        try: r, x = joined(h)
        except Exception as e: print(h, "no join", repr(e)[:60]); continue
        for rt in (18.0, 15.0, 12.7):
            s = rt/18; a = m(r, s); f = r.freqs_hz/s; z = lambda q: np.interp(np.log(q), np.log(f), r.z_throat.real)
            g = {round(q): w for q, w in zip(a.h.bin_freqs_hz, a.h.bin_widths_deg)}; gv = {round(q): w for q, w in zip(a.v.bin_freqs_hz, a.v.bin_widths_deg)}
            if a.status != "valid": print(h, rt, a.reason[:100]); continue
            print(f"{h} exit {2*rt:.1f} H {a.h.mean.value:.1f}/{a.h.rms.value:.2f} V {a.v.mean.value:.1f}/{a.v.rms.value:.2f} Rez900/1000/1200 {z(900):.2f}/{z(1000):.2f}/{z(1200):.2f} size {float(x.w or 0)*s:.0f}x{float(x.h or 0)*s:.0f}x{float(x.d or 0)*s:.0f} |", " ".join(f"{q/1000:.1f}:{w:.0f}x{gv.get(q,0):.0f}" for q, w in g.items() if q > 800))
