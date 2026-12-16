"""Directivity diminishing returns, v2 (bounded closeout of the independent v4 review; replaces v1, see ../superseded/README.md). CPU, stored responses.
Sample: as v1 -- W1-valid horns inside both angle windows (runs/analysis/senior_review_2026-12-14/full.csv), 24-point grids, one row per design hash,
up to 160 per W1 worst-RMS bin (random_state 1). Horn-only, ideal source (unit normal acceleration), quarter-symmetric solves.
Curves per frequency (CTA-2034-A definitions, energy = mean of |p|^2 i.e. of 10^(SPL/10)):
  LW  = 0, H +-10/+-20/+-30, V +-10 (9 curves)
  ER  = mean of 5 group curves: floor V -20/-30/-40; ceiling V +40/+50/+60; front wall H 0/+-10/+-20/+-30; side wall H +-40..+-80 (10 deg);
        rear wall H +-90 and 180. H/V cuts read from the stored polars (-90..+90, 2.5 deg). 180 deg and sound power from the stored 16 x 32 balloon
        (theta-major from +Z, not equal-area: weighted by sin theta; dimensions taken from each file). Angle convention: +V = +Y (up); quarter symmetry makes +-V identical anyway.
  SP  = sin-theta weighted energy mean of the stored balloon (grid size read per file, e.g. 16 x 32 or 23 x 45).  ERDI = LW - ER, SPDI = LW - SP.
Per curve: tilt (dB/oct, linear fit in log2 f), ripple (RMS of residual after a quadratic in log2 f), peak (max |residual|).
Band 900-8000 Hz for DI curves and H; V beamwidth from 1600 Hz as W1. Beamwidth: -6 dB, average of both sides, linear interpolation; a side with no
crossing inside +-90 deg is censored at 90 and counted. Self-test: a random frequency-dependent common gain applied to every direction must leave all DI
metrics unchanged (checked on the first horn before the run)."""
import sys, numpy as np, pandas as pd; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(__file__).resolve().parents[1]/"data"
def detrend(x, y, deg=2):
    c = np.polyfit(x, y, deg); return y - np.polyval(c, x)
def bw(spl, ang):
    out, cens = [], 0
    for row in spl:
        n = row - row[np.argmin(abs(ang))]; w = []
        for side in (ang >= 0, ang <= 0):
            a, v = np.abs(ang[side]), n[side]; o = np.argsort(a); a, v = a[o], v[o]; k = np.where(v < -6)[0]
            if len(k) == 0: w.append(90.); cens += 1; continue
            k = k[0]; w.append(a[k-1] + (a[k]-a[k-1])*(-6-v[k-1])/(v[k]-v[k-1]))
        out.append(sum(w))
    return np.array(out), cens
def curves(z, gain_db=None):
    H, V, B = z["spl_h_db"].copy(), z["spl_v_db"].copy(), z["spl_balloon_db"].copy()
    if gain_db is not None: H += gain_db[:, None]; V += gain_db[:, None]; B += gain_db[:, None]
    ha, va, d = z["h_angles_deg"], z["v_angles_deg"], z["balloon_dirs"]
    E = lambda S, a, sel: np.stack([10**(S[:, int(np.argmin(abs(a - s)))]/10) for s in sel], 1)
    assert all(min(abs(ha - s)) < 1e-6 for s in (-90, 90, 30, -80)), "angle support"
    rear180 = 10**(B[:, int(np.argmax(-d[:, 2]))]/10)[:, None]
    lw = np.concatenate([E(H, ha, [0, 10, -10, 20, -20, 30, -30]), E(V, va, [10, -10])], 1).mean(1)
    groups = [E(V, va, [-20, -30, -40]).mean(1), E(V, va, [40, 50, 60]).mean(1), E(H, ha, [0, 10, -10, 20, -20, 30, -30]).mean(1),
              E(H, ha, [40, -40, 50, -50, 60, -60, 70, -70, 80, -80]).mean(1), np.concatenate([E(H, ha, [90, -90]), rear180], 1).mean(1)]
    er = np.mean(groups, 0); th = np.arccos(np.clip(d[:, 2], -1, 1)); wt = np.sin(th); sp = (10**(B/10) * wt).sum(1) / wt.sum()
    on = 10**(H[:, int(np.argmin(abs(ha)))]/10)
    db = lambda x: 10*np.log10(x); return dict(lw=db(lw), er=db(er), sp=db(sp), on=db(on), erdi=db(lw/er), spdi=db(lw/sp), lw_on=db(lw/on))
def stats(x, y):
    r = detrend(x, y); return np.polyfit(x, y, 1)[0], np.sqrt(np.mean(r**2)), np.max(np.abs(r))
def one(path):
    z = np.load(ROOT/path/"response.npz"); f = z["freqs_hz"]; r = {}
    for pl, S_, a, lo in (("h", z["spl_h_db"], z["h_angles_deg"], 900), ("v", z["spl_v_db"], z["v_angles_deg"], 1600)):
        m = (f >= lo) & (f <= 8000); x = np.log2(f[m]); b, cens = bw(S_[m], a); res = detrend(x, b)
        r[pl+"_bw_rms"] = np.sqrt(np.mean((b-b.mean())**2)); r[pl+"_fast"] = np.sqrt(np.mean(res**2)); r[pl+"_censored"] = cens
        r[pl+"_max_step"] = np.max(np.abs(np.diff(b)) / (np.diff(x)*3)); med = pd.Series(b).rolling(3, center=True).median().values; r[pl+"_pinch"] = np.nanmax(med - b)
        on = S_[m][:, int(np.argmin(abs(a)))]; cols = []
        for g in ((10, 20, 30, 40, 50, 60) if pl == "h" else (10, 20, 30, 40)):
            for s in (g, -g): cols.append(np.sqrt(np.mean(detrend(x, S_[m][:, int(np.argmin(abs(a - s)))] - on)**2)))
        r["color_"+pl] = np.mean(cols)
    m = (f >= 900) & (f <= 8000); x = np.log2(f[m]); C = curves(z)
    for k in ("erdi", "spdi", "lw_on"):
        t, rip, pk = stats(x, C[k][m]); r[k+"_tilt"], r[k+"_ripple"], r[k+"_peak"] = t, rip, pk
    r["erdi_mean"] = C["erdi"][m].mean(); r["finite"] = bool(np.all(np.isfinite(np.concatenate([C[k][m] for k in C])))); return r
def selftest(path):
    z = dict(np.load(ROOT/path/"response.npz")); n = len(z["freqs_hz"]); g = np.random.default_rng(0).normal(0, 6, n)
    a, b = curves(z), curves(z, g)
    assert a["lw"].shape == (n,) and np.ptp(a["lw"]) > 0, "LW must be a frequency vector"
    for k in ("erdi", "spdi", "lw_on"): assert np.allclose(a[k], b[k], atol=1e-9), k
    assert np.allclose(b["lw"] - a["lw"], g), "LW follows a common gain exactly"
    return f"self-test passed on {path}: LW shape {a['lw'].shape}, DI curves invariant to a random common gain (sd 6 dB)"
if __name__ == "__main__":
    F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False); F = F[F.status == "valid"].copy()
    F["miss"] = np.maximum.reduce([75-F.h_mean, F.h_mean-85, 45-F.v_mean, F.v_mean-55, 0*F.h_mean]); F = F[(F.miss <= 0) & (F.n_f == 24)]
    F["id"] = F.path.str.split("/").str[-1]; F = F.drop_duplicates("id"); F["bin"] = pd.cut(F.worst, [0, 2, 3, 4, 5, 6, 8, 99]).astype(str)
    S = pd.concat([g.sample(min(len(g), 160), random_state=1) for _, g in F.groupby("bin")])
    print(selftest(S.path.iloc[0]))
    rows = []
    for _, s in S.iterrows():
        try: rows.append(dict(id=s.id, run=s.path.split("/")[1], w1_worst=s.worst, w=s.w, bin=s.bin, **one(s.path)))
        except Exception as e: print("skip", s.path, repr(e), file=sys.stderr)
    D = pd.DataFrame(rows); D["max_step"] = D[["h_max_step", "v_max_step"]].max(1); D["pinch"] = D[["h_pinch", "v_pinch"]].max(1); D["color"] = (D.color_h + D.color_v)/2
    D.to_csv(OUT/"directivity_returns_v2.csv", index=False)
    print(f"horns {len(D)} (runs {D.run.nunique()}); all curves finite: {bool(D.finite.all())}; beamwidth sides censored at 90 deg: H {int(D.h_censored.sum())}, V {int(D.v_censored.sum())}")
    K = ["erdi_ripple", "erdi_peak", "erdi_tilt", "spdi_ripple", "spdi_peak", "lw_on_ripple", "color", "max_step", "pinch"]
    order = ["(0, 2]", "(2, 3]", "(3, 4]", "(4, 5]", "(5, 6]", "(6, 8]", "(8, 99]"]
    print("\nmedians by W1 worst-RMS bin:"); print(D.groupby("bin")[K].median().join(D.groupby("bin").size().rename("n")).reindex(order).round(2).to_string())
    print("\n90th percentiles by bin:"); print(D.groupby("bin")[K].quantile(.9).reindex(order).round(2).to_string())
    print("\nSpearman rho with ERDI ripple / SPDI ripple / ERDI peak, within W1-worst ranges:")
    for lo, hi in ((0, 3), (3, 5), (5, 8), (0, 8)):
        d = D[(D.w1_worst > lo) & (D.w1_worst <= hi)]
        print(f"  {lo}-{hi} deg n={len(d)}: " + "; ".join(f"{k}: {d[k].corr(d.erdi_ripple, method='spearman'):+.2f} / {d[k].corr(d.spdi_ripple, method='spearman'):+.2f} / {d[k].corr(d.erdi_peak, method='spearman'):+.2f}" for k in ("w1_worst", "max_step", "pinch", "color")))
