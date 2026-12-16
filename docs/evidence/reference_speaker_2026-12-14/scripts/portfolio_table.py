"""Portfolio candidates across sizes: acoustic-only metrics, size, HF hold where solved, installed cases where stored. Read-only."""
import sys, glob, json; from pathlib import Path; import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT/"docs/evidence/crowex_1in_loading_2026-12-14/scripts")); import scaled_hf as S
C = {"9dbd798a252a": "<=14 in leader", "b8675f98dee6": "<=14 in, best loading", "c9c87b86c8b7": "14-15 in leader", "f9e06f122c15": "15-16 in leader", "cc281ea5e199": "16-18 in leader",
     "4086770a3c43": "16-18 in, installed", "e914a2d42736": ">18 in leader, installed", "dd78be3866b6": "installed 10-in best", "7432736f593c": "Crowe-X, best 36 mm HF hold", "9d499c9cbb71": "Crowe-X sibling"}
F = S.F; rows = []
for h, why in C.items():
    q = F[(F.id == h) & (F.status == "valid")].sort_values(["tier", "n_f"], ascending=[False, False])
    if not len(q): rows.append(dict(id=h, role=why, note="no W1-valid row")); continue
    x = q.iloc[0]; hf = glob.glob(str(ROOT/f"runs/analysis/senior_review_2026-12-14/hf/**/{h}/bands/A/response.npz"), recursive=True)
    hold = None
    if hf:
        try:
            r, _ = S.joined(h); m = S.m(r, 1.0); lo = S.m(r, 1.0, hi=8000.)
            g = lambda pl, a: np.sqrt(np.mean([(w-a)**2 for f, w in zip(pl.bin_freqs_hz, pl.bin_widths_deg) if f >= 8000]))
            hb = dict(zip(m.h.bin_freqs_hz, m.h.bin_widths_deg)); hold = f"H {g(m.h, lo.h.mean.value):.1f} / V {g(m.v, lo.v.mean.value):.1f} deg; H at 12.7k {hb.get(max(hb), float('nan')):.0f}"
        except Exception as e: hold = "join failed"
    inst = sorted(Path(p).parent.parent.name for p in glob.glob(str(ROOT/f"system_runs/*/cases/{h}__*/fields.npz")) if "pose" not in p)
    rows.append(dict(id=h, role=why, W=round(x.w), H=round(x.h), D=round(x.d), in_=round(x.w/25.4, 1), H_mean=round(x.h_mean, 1), H_rms=round(x.h_rms, 2), V_mean=round(x.v_mean, 1), V_rms=round(x.v_rms, 2),
                     min_Re_z=round(x.re900_5600, 2), n_f=int(x.n_f), tier=x.tier, hf_hold=hold or "not solved", installed=",".join(sorted({Path(p).parent.name.split("__")[1] for p in glob.glob(str(ROOT/f"system_runs/*/cases/{h}__*/fields.npz")) if "pose" not in p})) or "none", run=x.run if "run" in x else x.path.split("/")[1]))
d = pd.DataFrame(rows); d.to_csv(Path(__file__).resolve().parents[1]/"data/portfolio_candidates.csv", index=False); pd.set_option("display.width", 250); print(d.drop(columns=["run"]).to_string())
