"""Read-only helpers for the 2026-12-08 Explorer alignment audit. No solver, no writes outside this folder.

Descriptors are computed from the curves the live snapshot already stores (outermost -6 dB width `bw_*`,
the width v11 scores; first-crossing width `ml_*`; production DI `di`; Re z). Log-frequency trapezoid
weights on stored bins, nothing interpolated. Bands: H 700-8000 Hz, V 1000-8000 Hz (Home700 brief).
"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import yaml
from hornlab_search.explorer import query as Q

GEN = "20261208T232653Z-d7439f7996"


def snap():
    return Q.load_snapshot(ROOT, generation=GEN)


def lw(f):
    x = np.log2(f); w = np.zeros(len(f))
    if len(f) > 1:
        d = np.diff(x); w[:-1] += d / 2; w[1:] += d / 2
    return w


def descriptors(s):
    n = len(s.obs)
    keys = ("h_mean", "h_std", "h_min", "h_max", "h_in", "v_mean", "v_std", "v_min", "v_max", "v_in",
            "mlh_in", "mlv_in", "di_std", "di_slope", "rez_min_700_1000", "lfp50", "f_lo", "f_hi", "nbins")
    c = {k: np.full(n, np.nan) for k in keys}
    for g in s.grids.values():
        f, rows = np.asarray(g["freqs"], float), g["rows"].astype(int)
        c["f_lo"][rows], c["f_hi"][rows] = f.min(), f.max()
        mh, mv = (f >= 680) & (f <= 8100), (f >= 980) & (f <= 8100)
        c["nbins"][rows] = mh.sum()
        if f.min() > 760 or f.max() < 7500 or mh.sum() < 5:
            continue          # grid does not support 700-8000 Hz: descriptors stay NaN (unknown)
        for ax, m, lo, hi in (("h", mh, 60, 90), ("v", mv, 40, 60)):
            w = lw(f[m]); w = w / w.sum()
            B = g[f"bw_{ax}"][:, m].astype(float)
            mu = B @ w
            c[f"{ax}_mean"][rows] = mu
            c[f"{ax}_std"][rows] = np.sqrt(((B - mu[:, None]) ** 2) @ w)
            c[f"{ax}_min"][rows], c[f"{ax}_max"][rows] = B.min(1), B.max(1)
            c[f"{ax}_in"][rows] = ((B >= lo) & (B <= hi)) @ w
            if f"ml_{ax}" in g:
                M = g[f"ml_{ax}"][:, m].astype(float)
                v = ((M >= lo) & (M <= hi)) @ w
                c[f"ml{ax}_in"][rows] = np.where(np.isfinite(M).all(1), v, np.nan)
        w = lw(f[mh]); w = w / w.sum(); x = np.log10(f[mh])
        D = g["di"][:, mh].astype(float); mu = D @ w
        c["di_std"][rows] = np.sqrt(((D - mu[:, None]) ** 2) @ w)
        xm = x @ w
        c["di_slope"][rows] = (D @ (w * (x - xm))) / (w @ (x - xm) ** 2)
        if "re_z" in g:
            Z = g["re_z"].astype(float); m = (f >= 680) & (f <= 1060)
            c["rez_min_700_1000"][rows] = Z[:, m].min(1)
    return c


def favorites():
    d = yaml.safe_load((ROOT / "docs/favorites/FAVORITES.yaml").read_text(encoding="utf-8"))
    return [(x["id"], x["design_hash"], x["title"], x["runs"]["screen"]["run_dir"]) for x in d["favorites"]]


def fav_key(s, run, h):
    """Snapshot key of the starred screen artifact, resolved through dup_of when it was folded."""
    i = s.by_key.get(f"{run}/designs/{h}")
    if i is None:
        return None
    seen = set()
    while s.obs[i].get("dup_of") and i not in seen:
        seen.add(i); i = s.by_key[s.obs[i]["dup_of"]]
    return s.obs[i]["key"]


def fmt_row(s, c, i):
    d = s.obs[i].get("dims_mm") or [np.nan] * 3
    g = lambda k, p=0: f"{c[k][i]:.{p}f}"
    return (f"{s.obs[i]['design_hash']} {str(s.obs[i].get('family'))[:8]:8s} "
            f"{d[0]:4.0f}x{d[1]:3.0f}x{d[2]:3.0f} | H {g('h_mean')} ({g('h_min')}-{g('h_max')}) in {g('h_in',2)} "
            f"| V {g('v_mean')} ({g('v_min')}-{g('v_max')}) in {g('v_in',2)} | DIsd {g('di_std',2)} sl {g('di_slope',1)} "
            f"| Rez {g('rez_min_700_1000',2)}")
